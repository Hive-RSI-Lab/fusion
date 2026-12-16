"""OpenMC 3-D CSG model of one 20-degree ARC sector with reflecting side planes (W6 deep simulation).

Geometry (all [invented] layout choices unless cited):
  * Plasma chamber, layer shapes and ARC radial build from reactor/neutronics/tokamak.py (Miller D,
    R0 330 cm, a 113 cm, kappa 1.84, delta 0.33; ARC build after Bae, Peterson & Shimwell, Nucl. Fusion
    62 (2022) 066016, Table 1, with ARC's 1 cm Be multiplier, Sorbom et al. FED 100 (2015) 378).
  * Inboard (R < R_CUT): ARC stack, FLiBe 90 % Li-6 tank.
  * Outboard (R > R_CUT): heat-pipe bank.  W 0.2 cm, TZM 0.4 cm, Li-90/TZM/He zone (1.0 or 1.3 m; split
    5/5/10/20/30/30(/30) cm so the front 20 cm and the depth profile are tallied), 5 cm back plate
    (EUROFER 50 %), 3 cm gap, shield filling to ARC's outboard shield outer surface, coil.
  * One port gap, toroidal width 43 cm (parallel planes y = +-21.5 cm, centred on the sector
    mid-plane, so the reflecting planes at +-10 deg repeat it every 20 deg = 18 gaps).  Inside the bank
    depth it holds, per side: an adiabatic pipe section 10 cm (TZM 0.10 + Li 0.10), a TZM condenser
    10 cm (TZM 0.25 + Li 0.05 + He), and a 3 cm central He manifold (Inconel 0.30 + He).  Variant
    'flibe': condensers and manifold only in the front 40 cm, FLiBe 90 % Li-6 behind (40 cm to the
    back plate).  Variant 'none': gap filled with the heat-pipe zone (no condenser penalty).
  * Divertor slot top and bottom: |Z| > 195 cm, 250 < R < 330 cm, from the first wall to the back of
    the FLiBe tank, filled with W 0.15 + Inconel 0.25 + FLiBe 0.30 + void [invented].
Source: D-T rings over the Miller cross-section, (1 - rho^2)^2 peaking (tokamak.py), phi restricted to
the sector.  Validation mode 'bae' reproduces the Bae 2022 ring-source benchmark in the sector.
Run from the repo root:
  source research/novel/r2/blanket-gain/src/env.sh
  BG_THREADS=20 heavy timeout 900 .envs/openmc/bin/python research/invent/w6-field-aligned-heatpipe/deep/sector.py CASE [particles]
"""
import argparse
import importlib.util
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
W6 = HERE.parent
REPO = W6.parents[2]
sys.path.insert(0, str(REPO / "reactor" / "neutronics"))
sys.path.insert(0, str(REPO / "research" / "novel" / "r2" / "blanket-gain" / "src"))
import openmc  # noqa: E402
import tokamak as tk  # noqa: E402
import blanket as b  # noqa: E402

_spec = importlib.util.spec_from_file_location("w6n", str(W6 / "neutronics.py"))
w6n = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(w6n)

SECTOR = np.radians(20.0)
GAP_HALF = 21.5          # cm, 0.43 m port gap (model.py F_PORT 0.25 at R 4.98 m)
Y_ADIA = 11.5            # |y| 11.5-21.5 adiabatic, 1.5-11.5 condenser, <1.5 manifold
Y_MAN = 1.5
DIV_Z, DIV_R1, DIV_R2 = 195.0, 250.0, 330.0
ARC_OUT_TO_SHIELD = 0.1 + 1 + 2 + 1 + 3 + 116.32 + 3 + 3 + 25.0   # cm, ARC outboard FW..shield outer
SCRATCH = Path(os.environ.get("TMPDIR", "/tmp")) / "w6deep-openmc"
THREADS = int(os.environ.get("BG_THREADS", "20"))

CASES = {
    # name: (mode, bank depth cm, gap variant, R_cut cm, extra front TZM fraction)
    "bae_sector":        ("bae", 0, None, 0, 0.0),
    "arc_ref":           ("arc", 0, None, 0, 0.0),
    "hp100_gapHe":       ("hp", 100, "he", 330.0, 0.0),
    "hp100_gapFLiBe":    ("hp", 100, "flibe", 330.0, 0.0),
    "hp100_nogap":       ("hp", 100, "none", 330.0, 0.0),
    "hp130_gapHe":       ("hp", 130, "he", 330.0, 0.0),
    "hp130_gapFLiBe":    ("hp", 130, "flibe", 330.0, 0.0),
    "hp130_gapFLiBe_r300": ("hp", 130, "flibe", 300.0, 0.0),
    "hp100_gapFLiBe_graded": ("hp", 100, "flibe", 330.0, None),   # front TZM from wick2d result
    "hp130_gapFLiBe_graded": ("hp", 130, "flibe", 330.0, None),
}


def materials(mode, front_tzm_extra):
    if mode == "bae":
        T = 293.6
        flibe = tk.flibe(90, T)
        flibe.set_density("g/cm3", 1.924)
    else:
        T = None
        flibe = tk.flibe(90, 900.0)
    m = {"tungsten": tk.tungsten(), "inconel718": tk.inconel718(), "flibe": flibe,
         "beryllium": tk.beryllium(), "shield": tk.shield_material("tih2"), "coil": tk.hts_winding_pack()}
    if T:
        for x in m.values():
            x.temperature = T
    hot = 1400.0
    li = w6n.li_hot(90)
    tz = w6n.tzm()
    m["W_hp"] = b.tungsten()
    m["TZM"] = tz
    m["hp_zone"] = w6n.hp_zone(90, 0.5, 0.08)            # proposer's li90_hp100_f50 zone
    if front_tzm_extra:
        # graded front wick: extra screen wick of solid fraction front_tzm_extra (Li in its pores
        # replaces pool Li, total Li fraction kept at 0.5) [invented layout]
        m["hp_front"] = b.mix(f"hp_front_{front_tzm_extra:.3f}", [(li, 0.5), (tz, 0.08 + front_tzm_extra)])
    else:
        m["hp_front"] = m["hp_zone"]
    m["back"] = b.back_mat() if hasattr(b, "back_mat") else b.eurofer(0.5)
    m["adia"] = b.mix("gap_adiabatic", [(tz, 0.10), (li, 0.10)])
    m["cond"] = b.mix("gap_condenser", [(tz, 0.25), (li, 0.05)])
    m["manif"] = b.mix("gap_manifold", [(tk.inconel718(), 0.30)])
    m["divertor"] = b.mix("divertor_slot", [(tk.tungsten(), 0.15), (tk.inconel718(), 0.25), (flibe, 0.30)])
    for k in ("W_hp", "TZM", "hp_zone", "hp_front", "adia", "cond"):
        m[k].temperature = hot
    for k in ("back", "manif", "divertor"):
        m[k].temperature = 900.0
    return m


def hp_layers(depth):
    bz = [5, 5, 10, 20, 30, 30] + ([30] if depth > 100 else [])
    assert abs(sum(bz) - depth) < 1e-9
    L = [tk.Layer("hp_w", "W_hp", 0.2, 0.2, 0.2, "fw"), tk.Layer("hp_tzm", "TZM", 0.4, 0.4, 0.4, "fw")]
    x = 0
    for t in bz:
        mat = "hp_front" if x < 20 else "hp_zone"
        L.append(tk.Layer(f"bz_{x:03d}_{x + t:03d}", mat, t, t, t, "bz"))
        x += t
    shield = ARC_OUT_TO_SHIELD - 0.6 - depth - 5.0 - 3.0
    L += [tk.Layer("hp_back", "back", 5.0, 5.0, 5.0, "back"),
          tk.Layer("hp_gap", "void", 3.0, 3.0, 3.0, "gap"),
          tk.Layer("hp_shield", "shield", shield, shield, shield, "shield"),
          tk.Layer("hp_coil_gap", "void", 1.0, 1.0, 1.0, "gap"),
          tk.Layer("hp_coil", "coil", 64.0, 64.0, 64.0, "coil")]
    return L


def sector_source(d, energy, n_rho=16, n_theta=32):
    if d.source == "ring":
        sp = openmc.stats.CylindricalIndependent(
            r=openmc.stats.Discrete([d.ring_r_cm], [1.0]),
            phi=openmc.stats.Uniform(-SECTOR / 2, SECTOR / 2),
            z=openmc.stats.Discrete([0.0], [1.0]))
        return [openmc.IndependentSource(space=sp, angle=openmc.stats.Isotropic(), energy=energy)]
    srcs = tk._profile_source(d, energy, n_rho, n_theta)
    for s in srcs:
        s.space.phi = openmc.stats.Uniform(-SECTOR / 2, SECTOR / 2)
    return srcs


def polys(curves, n_poly=72):
    out = []
    for R, Z in curves:
        Rd, Zd = tk._decimate(np.asarray(R), np.asarray(Z), n_poly)
        out.append(openmc.model.Polygon(np.column_stack([Rd, Zd]), basis="rz"))
    return out


def build(case, particles, batches=10):
    mode, depth, gapv, rcut, front_extra = CASES[case]
    if front_extra is None:
        front_extra = json.loads((HERE / "results" / "wick2d.json").read_text())["front_tzm_extra"]
    mats = materials(mode, front_extra)
    if mode == "bae":
        d = tk.Design(li6_pct=90, source="ring", ring_r_cm=325.0, mono_energy=True, flibe_density=1.924,
                      temp_all_k=293.6, delta=0.45)
    else:
        d = tk.Design(li6_pct=90)
    d.layers = tk.arc_like_layers()
    ca, _ = tk.layer_curves(d)
    PA = polys(ca)

    p_lo = openmc.Plane(a=np.sin(SECTOR / 2), b=np.cos(SECTOR / 2), d=0.0, boundary_type="reflective")
    p_hi = openmc.Plane(a=-np.sin(SECTOR / 2), b=np.cos(SECTOR / 2), d=0.0, boundary_type="reflective")
    sector = +p_lo & -p_hi
    cells = [openmc.Cell(name="plasma", region=-PA[0] & sector)]
    roles = {}
    hp = mode == "hp"
    cyl = openmc.ZCylinder(r=rcut) if hp else None
    inb = (-cyl) if hp else None
    div = None
    k_tank = [L.name for L in d.layers].index("tank")
    if mode == "arc" or hp:
        c1, c2 = openmc.ZCylinder(r=DIV_R1), openmc.ZCylinder(r=DIV_R2)
        zp, zm = openmc.ZPlane(z0=DIV_Z), openmc.ZPlane(z0=-DIV_Z)
        div = +c1 & -c2 & (+zp | -zm)
        ndiv = -c1 | +c2 | (-zp & +zm)
        reg = +PA[0] & -PA[k_tank + 1] & div & sector
        if hp:
            reg = reg & inb
        cells.append(openmc.Cell(name="divertor", fill=mats["divertor"], region=reg))
        roles["divertor"] = "div"
    for k, L in enumerate(d.layers):
        reg = +PA[k] & -PA[k + 1] & sector
        if inb is not None:
            reg = reg & inb
        if div is not None and k <= k_tank:
            reg = reg & ndiv
        fill = None if L.material == "void" else mats[L.material]
        cells.append(openmc.Cell(name="arc_" + L.name, fill=fill, region=reg))
        roles["arc_" + L.name] = {"tank": "tank", "cool_channel": "tank", "multiplier": "arc_fw",
                                  "fw": "arc_fw", "vv_inner": "arc_fw", "vv_outer": "arc_fw",
                                  "tank_wall": "arc_back"}.get(L.name, L.role)
    outer = +PA[-1]
    if hp:
        dh = tk.Design(li6_pct=90)
        dh.layers = hp_layers(depth)
        ch, _ = tk.layer_curves(dh)
        PH = polys(ch)
        PH[0] = PA[0]
        gy = [openmc.YPlane(y0=v) for v in (-GAP_HALF, -Y_ADIA, -Y_MAN, Y_MAN, Y_ADIA, GAP_HALF)]
        gap = +gy[0] & -gy[5]
        ngap = -gy[0] | +gy[5]
        z_adia = (+gy[0] & -gy[1]) | (+gy[4] & -gy[5])
        z_cond = (+gy[1] & -gy[2]) | (+gy[3] & -gy[4])
        z_man = +gy[2] & -gy[3]
        bz_idx = [k for k, L in enumerate(dh.layers) if L.role == "bz"]
        for k, L in enumerate(dh.layers):
            reg = +PH[k] & -PH[k + 1] & sector & +cyl
            fill = None if L.material == "void" else mats[L.material]
            if k in bz_idx and gapv != "none":
                x0 = int(L.name.split("_")[1])
                cells.append(openmc.Cell(name="hp_" + L.name, fill=fill, region=reg & ngap))
                roles["hp_" + L.name] = "hp_front" if x0 < 20 else "hp_rest"
                if gapv == "flibe" and x0 >= 40:
                    cells.append(openmc.Cell(name="gap_flibe_" + L.name, fill=mats["flibe"], region=reg & gap))
                    roles["gap_flibe_" + L.name] = "gap_flibe"
                else:
                    for zn, zr, mk in (("adia", z_adia, "adia"), ("cond", z_cond, "cond"), ("man", z_man, "manif")):
                        cells.append(openmc.Cell(name=f"gap_{zn}_{L.name}", fill=mats[mk], region=reg & zr))
                        roles[f"gap_{zn}_{L.name}"] = "gap_" + zn
            elif L.role == "coil" and gapv is not None:
                # coil shell split: the part straight behind the port gap (|y| < GAP_HALF) is where a real
                # ARC port sits between TF legs; tallied apart so gap streaming can be read separately
                cells.append(openmc.Cell(name="hp_" + L.name, fill=fill, region=reg & ngap))
                roles["hp_" + L.name] = "coil"
                cells.append(openmc.Cell(name="hp_" + L.name + "_gapzone", fill=fill, region=reg & gap))
                roles["hp_" + L.name + "_gapzone"] = "coil_gapzone"
            else:
                cells.append(openmc.Cell(name="hp_" + L.name, fill=fill, region=reg))
                roles["hp_" + L.name] = ({"fw": "hp_fw", "back": "hp_back", "shield": "shield",
                                          "coil": "coil", "gap": "void"}.get(L.role)
                                         or ("hp_front" if int(L.name.split("_")[1]) < 20 else "hp_rest"))
        outer = (+PA[-1] & -cyl) | (+PH[-1] & +cyl)
        allc = ca + ch
    else:
        allc = ca
    Rmax = max(np.max(c[0]) for c in allc) + 30.0
    Zmax = max(np.max(np.abs(c[1])) for c in allc) + 30.0
    bc = openmc.ZCylinder(r=Rmax, boundary_type="vacuum")
    bt = openmc.ZPlane(z0=Zmax, boundary_type="vacuum")
    bb = openmc.ZPlane(z0=-Zmax, boundary_type="vacuum")
    cells.append(openmc.Cell(name="outside", region=outer & -bc & -bt & +bb & sector))
    geom = openmc.Geometry(openmc.Universe(cells=cells), merge_surfaces=True)
    used = {id(c.fill): c.fill for c in cells if c.fill is not None}
    model = openmc.Model(geometry=geom, materials=openmc.Materials(list(used.values())))
    s = openmc.Settings()
    s.run_mode = "fixed source"
    s.particles = particles // batches
    s.batches = batches
    energy = (openmc.stats.Discrete([tk.E_DT_NEUTRON_MEV * 1e6], [1.0]) if d.mono_energy
              else openmc.stats.fusion_neutron_spectrum(d.ion_temp_kev * 1e3, "DT"))
    s.source = sector_source(d, energy)
    s.photon_transport = True
    s.temperature = {"method": "nearest", "tolerance": 400.0, "default": 600.0}
    s.output = {"tallies": False, "summary": False}
    model.settings = s
    tcells = [c for c in cells if c.fill is not None]
    t = openmc.Tally(name="cells")
    t.filters = [openmc.CellFilter(tcells)]
    t.scores = ["H3-production", "heating"]
    model.tallies = openmc.Tallies([t])
    return model, roles, dict(mode=mode, depth=depth, gap=gapv, r_cut=rcut, front_tzm_extra=front_extra)


def run(case, particles, reparse=False):
    model, roles, meta = build(case, particles)
    wd = SCRATCH / case
    t0 = time.time()
    if reparse:
        sp_path = sorted(wd.glob("statepoint.*.h5"))[-1]
        model = openmc.Model.from_model_xml(str(wd / "model.xml"))   # cell ids of the run
    else:
        shutil.rmtree(wd, ignore_errors=True)
        wd.mkdir(parents=True)
        sp_path = model.run(cwd=str(wd), threads=THREADS, output=False)
    wall = time.time() - t0
    id2 = {c.id: c.name for c in model.geometry.get_all_cells().values()}
    cells = {}
    with openmc.StatePoint(str(sp_path)) as sp:
        t = sp.get_tally(name="cells")
        bins = t.filters[0].bins
        sc = [x if x != "(n,Xt)" else "H3-production" for x in t.scores]
        jt, jq = sc.index("H3-production"), sc.index("heating")
        mean, sd = t.mean.reshape(len(bins), -1), t.std_dev.reshape(len(bins), -1)
        for i, cid in enumerate(bins):
            cells[id2[int(cid)]] = {"H3": [float(mean[i, jt]), float(sd[i, jt])],
                                    "heating": [float(mean[i, jq]) * 1e-6, float(sd[i, jq]) * 1e-6]}  # eV -> MeV
        nsrc = sp.n_particles * sp.n_batches
    tbr = sum(v["H3"][0] for v in cells.values())
    tbr_sd = float(np.sqrt(sum(v["H3"][1] ** 2 for v in cells.values())))
    groups = {}
    for n, v in cells.items():
        g = roles.get(n, "other")
        G = groups.setdefault(g, {"heat_MeV": 0.0, "H3": 0.0})
        G["heat_MeV"] += v["heating"][0]
        G["H3"] += v["H3"][0]
    out = dict(case=case, meta=meta, particles=int(nsrc), wall_s=wall, TBR=[tbr, tbr_sd],
               E_all_MeV=sum(v["heating"][0] for v in cells.values()), groups=groups, cells=cells)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{case}.json").write_text(json.dumps(out, indent=1))
    for f in wd.glob("*.h5"):
        f.unlink()
    print(f"{case}: TBR {tbr:.4f} +- {tbr_sd:.4f}, E_all {out['E_all_MeV']:.3f} MeV/n, wall {wall:.0f} s")
    for g, G in sorted(groups.items()):
        print(f"   {g:12s} heat {G['heat_MeV']:7.3f} MeV  T {G['H3']:.4f}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("case", choices=list(CASES))
    ap.add_argument("particles", nargs="?", type=int, default=300000)
    ap.add_argument("--plot", action="store_true")
    ap.add_argument("--reparse", action="store_true")
    a = ap.parse_args()
    if a.plot:
        model, roles, meta = build(a.case, 1000)
        wd = SCRATCH / ("plot_" + a.case)
        wd.mkdir(parents=True, exist_ok=True)
        model.export_to_model_xml(str(wd / "model.xml"))
        print(wd)
    else:
        run(a.case, a.particles, a.reparse)
