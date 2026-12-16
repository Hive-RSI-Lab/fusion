"""Deep simulation (W6 r1), part A: 3-D OpenMC CSG model of the ARC torus with an outboard-only bed.

Geometry (all lengths cm).  Plasma: Miller D, R0 330, a 113, kappa 1.84, delta 0.33 (Sorbom et al.,
Fusion Eng. Des. 100 (2015) 378, Table 1), D-T source = peaked profile rings (1-rho^2)^2, D-T spectrum
at 14 keV (reactor/neutronics/tokamak.py, reused).  First wall = plasma boundary + scrape-off gap
(2 cm inboard, 5 cm outboard, 15 cm top; tokamak.py defaults).  Space is cut into three sectors:

  OUT  R > R_CUT (330) and |Z| < Z_CUT : the variant's outboard module + FLiBe tank
  IN   R < R_CUT and |Z| < Z_CUT       : ARC inboard: W 0.2 | FW 2 | Be 1 | FLiBe 19 | back 3 | shield 51
                                         (tank 18.87 cm and 51 cm shield after Bae, Peterson & Shimwell,
                                         Nucl. Fusion 62 (2022) 066016, Table 1)
  DIV  |Z| > Z_CUT                     : divertor / top: W 0.2 | FW 2 | divertor body 20 (W 15 %, EUROFER
                                         25 %, FLiBe 30 %, He) | FLiBe 60 | back 5 | shield 30  [invented]

Outboard variants (OUT sector):
  hot  : refuter's engineered eng_br05 stack (refute_neutronics.stack_eng(0.64, 0.05)): W 0.2 | FW 2 |
         He plenum 2 | bed 30 (Be12Ti + 5 % Li4SiO4 pebbles, 8 % EUROFER plates, 4 % SiC) | pressure
         wall 2 | outlet plenum 5 | FLiBe-90 100 | back 5 | shield 30.  Bed split in 6 depth layers.
  cold : W 0.2 | FW 2 | Be (90 %) 20 cm, FLiBe-cooled, split in 4 | FLiBe-90 100 | back 5 | shield 30
  ref  : W 0.2 | FW 2 | Be (90 %) 1 cm | FLiBe-90 100 | back 5 | shield 30  (ARC-like, anchors M_n 1.2)
Openings (hot and cold; ref is ARC's continuous vacuum vessel):
  18 port slots, 10 cm wide, through the module layers (between FW and tank), filled with module side
  walls/manifold (EUROFER 30 vol %, rest He) [invented: 18 = ARC TF count, width = 2 side walls + gap].
  4 ICRF ports (all variants), 100 cm toroidal x 100 cm poloidal at the outboard midplane, replacing
  armour, FW and module layers with antenna/port plug (EUROFER 30 vol %, rest void) [invented size].
Materials: r2 blanket.py builders (FLiBe Li-6 90 %, EUROFER, W, Be, shield 60/40 EUROFER/water).

Tallies per source neutron: heating (MeV) and H3-production per cell, Li-6 (n,t) per bed cell,
(R,Z) mesh x bed cells for the heating and Li-6 (n,t) maps.  Output: deep/results/torus3d_<variant>.json

Run from the repo root (one variant per call, inside heavy):
  source research/novel/r2/blanket-gain/src/env.sh
  BG_THREADS=16 heavy timeout 2400 .envs/openmc/bin/python \
      research/invent/w6-hot-beryllide-multiplier/deep/torus3d.py hot 1000000
"""
import importlib.util
import json
import os
import shutil
import sys
import time

import numpy as np
import openmc

HERE = os.path.dirname(os.path.abspath(__file__))
W6 = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(W6, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "research", "novel", "r2", "blanket-gain", "src"))
sys.path.insert(0, os.path.join(REPO, "reactor", "neutronics"))
import blanket as b  # noqa: E402
import tokamak as tk  # noqa: E402

_spec = importlib.util.spec_from_file_location("w6_refn", os.path.join(W6, "refute_neutronics.py"))
rn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rn)

R_CUT = 330.0
Z_CUT = float(os.environ.get("W6_ZCUT", "156.0"))   # 0.75 kappa a  [invented divertor boundary]
N_SLOT, W_SLOT = 18, 10.0
ICRF_PHI = (45.0, 135.0, 225.0, 315.0)
ICRF_W, ICRF_H = 100.0, 50.0                         # full toroidal width, half height
N_POLY = 64
P_FUS = 525.0


def mats():
    he = rn.he_gap()
    return dict(
        W=b.tungsten(), fw=b.fw_mat(), he=he, bed=rn.bed_eng(0.64, 0.05), be=b.beryllium(0.9),
        flibe=b.flibe_bz(90), back=b.back_mat(), shield=b.shield(),
        slot=b.mix("slotwall", [(b.eurofer(), 0.30)]),
        port=b.mix("icrfport", [(b.eurofer(), 0.30)]),
        div=b.mix("divbody", [(b.tungsten(), 0.15), (b.eurofer(), 0.25), (b.flibe(90), 0.30)]))


def stacks(variant, M):
    """(name, material, thickness, role, module?) lists per sector; module layers get slots."""
    inb = [("in_armour", M["W"], 0.2, "fw", 0), ("in_fw", M["fw"], 2.0, "fw", 0),
           ("in_be", M["be"], 1.0, "mult", 0), ("in_bz", M["flibe"], 19.0, "bz", 0),
           ("in_back", M["back"], 3.0, "back", 0), ("in_shield", M["shield"], 51.0, "shield", 0)]
    div = [("dv_armour", M["W"], 0.2, "fw", 0), ("dv_fw", M["fw"], 2.0, "fw", 0),
           ("dv_body", M["div"], 20.0, "bz", 0), ("dv_bz", M["flibe"], 60.0, "bz", 0),
           ("dv_back", M["back"], 5.0, "back", 0), ("dv_shield", M["shield"], 30.0, "shield", 0)]
    out = [("armour", M["W"], 0.2, "fw", 0), ("fw", M["fw"], 2.0, "fw", 0)]
    if variant == "hot":
        out += [("plen_in", M["he"], 2.0, "fw", 1)]
        out += [(f"bed{k}", M["bed"], 5.0, "mult", 1) for k in range(6)]
        out += [("pwall", M["fw"], 2.0, "back", 1), ("plen_out", M["he"], 5.0, "back", 1)]
    elif variant == "cold":
        out += [(f"bed{k}", M["be"], 5.0, "mult", 1) for k in range(4)]
    elif variant == "ref":
        out += [("bed0", M["be"], 1.0, "mult", 0)]
    else:
        raise ValueError(variant)
    out += [("bz", M["flibe"], 100.0, "bz", 0), ("back", M["back"], 5.0, "back", 0),
            ("shield", M["shield"], 30.0, "shield", 0)]
    return {"IN": inb, "DIV": div, "OUT": out}


def design():
    return tk.Design(name="w6-deep", li6_pct=90, mono_energy=False, source="profile")


def curves_for(stk):
    d = design()
    d.layers = [tk.Layer(n, "void", t, t, t, role=r) for n, _, t, r, _ in stk]
    curves, plasma = tk.layer_curves(d)
    return [tk._decimate(R, Z, N_POLY) for R, Z in curves], plasma


def _slab(phi_deg, half_w):
    """Region of points within half_w of the half-plane through the z axis at angle phi (R > 0 side)."""
    p = np.radians(phi_deg)
    c, s = np.cos(p), np.sin(p)
    p1 = openmc.Plane(a=-s, b=c, c=0.0, d=half_w)
    p2 = openmc.Plane(a=-s, b=c, c=0.0, d=-half_w)
    p3 = openmc.Plane(a=c, b=s, c=0.0, d=0.0)
    return -p1 & +p2 & +p3


def build(variant, particles, batches=10, photons=True):
    b._cache.clear()
    M = mats()
    S = stacks(variant, M)
    cyl = openmc.ZCylinder(r=R_CUT)
    zt, zb = openmc.ZPlane(z0=Z_CUT), openmc.ZPlane(z0=-Z_CUT)
    sector = {"OUT": +cyl & -zt & +zb, "IN": -cyl & -zt & +zb, "DIV": +zt | -zb}
    zi_t, zi_b = openmc.ZPlane(z0=ICRF_H), openmc.ZPlane(z0=-ICRF_H)
    icrf = openmc.Union([_slab(p, 0.5 * ICRF_W) & -zi_t & +zi_b for p in ICRF_PHI])
    slots = openmc.Union([_slab(10.0 + 20.0 * k, 0.5 * W_SLOT) for k in range(N_SLOT)])
    openings = variant in ("hot", "cold")

    polys, curv = {}, {}
    plasma = None
    for sec, stk in S.items():
        cs, plasma = curves_for(stk)
        curv[sec] = cs
        polys[sec] = [openmc.model.Polygon(np.column_stack(c), basis="rz") for c in cs]
    cells, roles = [], {}
    cells.append(openmc.Cell(name="plasma_chamber", region=-polys["OUT"][0]))
    for sec, stk in S.items():
        P = polys[sec]
        modk = [k for k, l in enumerate(stk) if l[4]]
        for k, (name, mat, t, role, mod) in enumerate(stk):
            reg = +P[k] & -P[k + 1] & sector[sec]
            if sec == "OUT":
                if mod and openings:
                    reg = reg & ~slots
                if k <= (max(modk) if modk else 1):
                    reg = reg & ~icrf
            cells.append(openmc.Cell(name=name, fill=mat, region=reg))
            roles[name] = role
        if sec == "OUT":
            kmax = max(modk) if modk else 1
            cells.append(openmc.Cell(name="icrf_port", fill=M["port"],
                                     region=+P[0] & -P[kmax + 1] & sector[sec] & icrf))
            roles["icrf_port"] = "back"     # antenna/port heat: recovered at the cold cycle
            if modk and openings:
                cells.append(openmc.Cell(name="slot_walls", fill=M["slot"],
                                         region=+P[modk[0]] & -P[kmax + 1] & sector[sec] & slots & ~icrf))
                roles["slot_walls"] = "back"
    Rout = max(max(c[-1][0]) for c in curv.values()) + 30.0
    Zout = max(max(abs(c[-1][1])) for c in curv.values()) + 30.0
    bound = openmc.model.RectangularParallelepiped(-Rout, Rout, -Rout, Rout, -Zout, Zout,
                                                   boundary_type="vacuum")
    for sec in S:
        cells.append(openmc.Cell(name=f"outside_{sec}", region=-bound & +polys[sec][-1] & sector[sec]))
    geom = openmc.Geometry(openmc.Universe(cells=cells), merge_surfaces=True)
    model = openmc.Model(geometry=geom,
                         materials=openmc.Materials(list(geom.get_all_materials().values())))
    d = design()
    s = b._settings(particles, batches, tk.plasma_source(d), photons)
    model.settings = s

    fill_cells = [c for c in cells if c.fill is not None]
    bed_cells = [c for c in cells if c.name.startswith("bed")]
    tl = openmc.Tallies()
    t = openmc.Tally(name="cells")
    t.filters = [openmc.CellFilter(fill_cells)]
    t.scores = ["H3-production", "heating", "(n,2n)", "(n,gamma)"]
    tl.append(t)
    t = openmc.Tally(name="bed_li6")
    t.filters = [openmc.CellFilter(bed_cells)]
    t.nuclides = ["Li6"] if variant == "hot" else ["total"]
    t.scores = ["H3-production"]
    tl.append(t)
    # (R, Z) map over the bed; grid offset by 0.123 cm so no source ring sits on a bin edge
    rmax = max(curv["OUT"][[l[0] for l in S["OUT"]].index(bed_cells[-1].name) + 1][0]) + 3.0
    mesh = openmc.CylindricalMesh(r_grid=np.arange(R_CUT + 0.123, rmax, 2.5),
                                  z_grid=np.linspace(-Z_CUT, Z_CUT, 27), phi_grid=[0.0, 2 * np.pi])
    t = openmc.Tally(name="bed_map")
    t.filters = [openmc.MeshFilter(mesh), openmc.CellFilter(bed_cells)]
    t.nuclides = ["Li6", "total"] if variant == "hot" else ["total"]
    t.scores = ["heating", "H3-production"]
    tl.append(t)
    model.tallies = tl
    info = dict(variant=variant, R_CUT=R_CUT, Z_CUT=Z_CUT, N_SLOT=N_SLOT, W_SLOT=W_SLOT,
                ICRF=dict(phi=ICRF_PHI, w=ICRF_W, half_h=ICRF_H),
                stacks={k: [(n, t, r, m) for n, _, t, r, m in v] for k, v in S.items()},
                curves={k: [(c[0].tolist(), c[1].tolist()) for c in v] for k, v in curv.items()},
                plasma=(plasma[0].tolist(), plasma[1].tolist()),
                mesh=dict(r=mesh.r_grid.tolist(), z=mesh.z_grid.tolist()))
    return model, roles, info


def run(variant, particles, batches=10):
    model, roles, info = build(variant, particles, batches)
    wd = b.SCRATCH / "runs" / f"w6deep_{variant}{os.environ.get('W6_TAG', '')}"
    if wd.exists():
        shutil.rmtree(wd)
    wd.mkdir(parents=True)
    t0 = time.time()
    sp_path = model.run(cwd=str(wd), threads=b.THREADS, output=False)
    wall = time.time() - t0
    out = dict(info=info, roles=roles, wall_s=wall)
    id2name = {c.id: c.name for c in model.geometry.get_all_cells().values()}
    with openmc.StatePoint(str(sp_path)) as sp:
        df = sp.get_tally(name="cells").get_pandas_dataframe()
        cells = {}
        for _, row in df.iterrows():
            sc = {"(n,Xt)": "H3-production"}.get(row["score"], row["score"])
            k = 1e-6 if sc == "heating" else 1.0
            cells.setdefault(id2name[int(row["cell"])], {})[sc] = [float(row["mean"]) * k,
                                                                   float(row["std. dev."]) * k]
        out["cells"] = cells
        df = sp.get_tally(name="bed_li6").get_pandas_dataframe()
        out["bed_li6_nt"] = {id2name[int(r["cell"])]: [float(r["mean"]), float(r["std. dev."])]
                             for _, r in df.iterrows()}
        t = sp.get_tally(name="bed_map")
        nr, nz = len(info["mesh"]["r"]) - 1, len(info["mesh"]["z"]) - 1
        ncell = len(out["bed_li6_nt"])
        # MeshFilter x CellFilter: filter-bin order is mesh-major; mesh bins r fastest then phi then z
        m4 = t.mean.reshape(nz, 1, nr, ncell, len(t.nuclides), 2)[:, 0]
        out["map_nuclides"] = list(t.nuclides)
        out["map_heating_MeV"] = (m4[..., -1, 0].sum(axis=2) * 1e-6).tolist()   # [z][r] total heating
        out["map_nt"] = {nuc: m4[..., i, 1].sum(axis=2).tolist() for i, nuc in enumerate(t.nuclides)}
        g = {(r["name"].decode() if isinstance(r["name"], bytes) else str(r["name"])): float(r["mean"])
             for r in sp.global_tallies}
        out["leakage"] = g.get("leakage")
        out["particles"] = int(sp.n_particles * sp.n_batches)
    E_N = 14.06
    hb = sum(v["heating"][0] for n, v in cells.items() if roles.get(n) in b.HB_ROLES)
    out["M_bb"] = hb / E_N
    out["M_all"] = sum(v["heating"][0] for v in cells.values()) / E_N
    out["TBR"] = sum(v["H3-production"][0] for v in cells.values())
    out["TBR_sd"] = sum(v["H3-production"][1] ** 2 for v in cells.values()) ** 0.5
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    tag = os.environ.get("W6_TAG", "")
    with open(os.path.join(HERE, "results", f"torus3d_{variant}{tag}.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    shutil.rmtree(wd, ignore_errors=True)
    bed = sum(v["heating"][0] for n, v in cells.items() if n.startswith("bed"))
    print(f"{variant}: M_bb {out['M_bb']:.4f} M_all {out['M_all']:.4f} TBR {out['TBR']:.4f}+-{out['TBR_sd']:.4f} "
          f"bed heat {bed:.3f} MeV  leak {out['leakage']:.4f}  wall {wall:.0f} s", flush=True)
    return out


if __name__ == "__main__":
    v = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    nb_ = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    run(v, n // nb_, nb_)
