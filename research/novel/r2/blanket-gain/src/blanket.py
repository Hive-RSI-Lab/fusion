"""Blanket energy multiplication M and TBR with OpenMC (track r2/blanket-gain).

M = total nuclear heating (neutron + photon, coupled transport) per 14.06 MeV
source neutron, divided by 14.06 MeV. Reported two ways:
  M_all : every material cell in the model (armour, FW, multiplier, breeding
          zone, back plate, shield, rod/end structures)
  M_bb  : armour + FW + multiplier + breeding zone + back plate (roles fw,
          mult, bz, back, fission) -- the heat a blanket coolant collects at
          high grade.
TBR = H3-production summed over all cells per source neutron.

Geometries: 'sphere' (1-D slab-equivalent, full coverage, point source),
'cyl' (finite nested cylinders: line or annular source, end treatment
open / electrode / blanket), 'torus' (reactor/neutronics/tokamak.py Miller
geometry with the fills swapped; that module is imported, not edited).
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import openmc

HERE = Path(__file__).resolve().parent
TRACK = HERE.parent
REPO = TRACK.parents[3]
sys.path.insert(0, str(REPO / "reactor" / "neutronics"))

E_N = 14.06          # MeV, D-T neutron
E_DT = 17.59         # MeV per D-T reaction
SCRATCH = Path(os.environ.get("BG_SCRATCH",
                              os.path.join(os.environ.get("TMPDIR", "/tmp"),
                                           "a8917-r2-blanket-gain")))
THREADS = int(os.environ.get("BG_THREADS", "4"))
HB_ROLES = ("fw", "mult", "bz", "back", "fission")
LAST_TORUS_INFO = None

# --------------------------------------------------------------------------
# Materials. Densities: cited in README (footnotes) or marked [A] with range.
# --------------------------------------------------------------------------
_cache: dict = {}


def _mat(name, build):
    if name not in _cache:
        _cache[name] = build()
    return _cache[name]


def tungsten():
    def b():
        m = openmc.Material(name="W")
        m.add_element("W", 1.0)
        m.set_density("g/cm3", 19.3)
        return m
    return _mat("W", b)


def eurofer(frac=1.0):
    """EUROFER97 nominal wt% [A]: Cr 9, W 1.1, Mn 0.4, V 0.2, Ta 0.12, C 0.11,
    Fe balance; 7.8 g/cc. frac = steel volume fraction (rest He, ~void)."""
    def b():
        m = openmc.Material(name=f"eurofer_{frac:.2f}")
        for el, wt in [("Fe", 88.97), ("Cr", 9.0), ("W", 1.1), ("Mn", 0.4),
                       ("V", 0.2), ("Ta", 0.12), ("C", 0.11), ("N", 0.03),
                       ("Si", 0.05), ("O", 0.02)]:
            m.add_element(el, wt, "wo")
        m.set_density("g/cm3", 7.8 * frac)
        return m
    return _mat(f"eurofer{frac:.3f}", b)


def water():
    def b():
        m = openmc.Material(name="water")
        m.add_element("H", 2.0)
        m.add_element("O", 1.0)
        m.set_density("g/cm3", 0.75)  # pressurised ~570 K [A]
        return m
    return _mat("water", b)


def shield():
    """60 vol% EUROFER / 40 vol% water [A] (ITER-like VV shield fill)."""
    def b():
        m = openmc.Material.mix_materials([eurofer(), water()], [0.6, 0.4], "vo",
                                          name="shield_steel_water")
        return m
    return _mat("shield", b)


def flibe(li6):
    """Li2BeF4, Janz rho = 2.413 - 4.884e-4 T at 900 K -> 1.973 g/cc
    (same correlation as reactor/neutronics/tokamak.py)."""
    def b():
        m = openmc.Material(name=f"flibe_{li6}")
        m.add_element("Li", 2.0, "ao", enrichment=li6, enrichment_target="Li6",
                      enrichment_type="ao")
        m.add_element("Be", 1.0)
        m.add_element("F", 4.0)
        m.set_density("g/cm3", 2.413 - 4.884e-4 * 900.0)
        return m
    return _mat(f"flibe{li6}", b)


def pbli(li6, T=700.0):
    """Pb84.3Li15.7 (at%), rho = 10.5818 - 1.229e-3 T g/cc (Khairulin, quoted in
    the ENEA 2024 review) -> 9.72 g/cc at 700 K."""
    def b():
        m = openmc.Material(name=f"pbli_{li6}")
        m.add_element("Pb", 84.3, "ao")
        m.add_element("Li", 15.7, "ao", enrichment=li6, enrichment_target="Li6",
                      enrichment_type="ao")
        m.set_density("g/cm3", 10.5818 - 1.229e-3 * T)
        return m
    return _mat(f"pbli{li6}", b)


def li4sio4(li6, rho=2.40):
    """Li4SiO4 ceramic, theoretical density 2.40 g/cc [A; scanned 2.2-2.4]."""
    def b():
        m = openmc.Material(name=f"li4sio4_{li6}")
        m.add_element("Li", 4.0, "ao", enrichment=li6, enrichment_target="Li6",
                      enrichment_type="ao")
        m.add_element("Si", 1.0)
        m.add_element("O", 4.0)
        m.set_density("g/cm3", rho)
        return m
    return _mat(f"li4sio4{li6}_{rho}", b)


def beryllium(frac=1.0):
    def b():
        m = openmc.Material(name=f"Be_{frac:.2f}")
        m.add_element("Be", 1.0)
        m.set_density("g/cm3", 1.85 * frac)
        return m
    return _mat(f"Be{frac:.3f}", b)


def lead(frac=1.0):
    """Liquid/solid Pb 10.5 g/cc (liquid near 700 K) [A]."""
    def b():
        m = openmc.Material(name=f"Pb_{frac:.2f}")
        m.add_element("Pb", 1.0)
        m.set_density("g/cm3", 10.5 * frac)
        return m
    return _mat(f"Pb{frac:.3f}", b)


def lithium(li6):
    """Liquid Li 0.49 g/cc near 600 K [A; 0.48-0.51]."""
    def b():
        m = openmc.Material(name=f"Li_{li6}")
        m.add_element("Li", 1.0, "ao", enrichment=li6, enrichment_target="Li6",
                      enrichment_type="ao")
        m.set_density("g/cm3", 0.49)
        return m
    return _mat(f"Li{li6}", b)


def copper_rod():
    """Water-cooled Cu centre electrode: 70 vol% Cu (8.96) + 30% water [A]."""
    def b():
        cu = openmc.Material(name="Cu")
        cu.add_element("Cu", 1.0)
        cu.set_density("g/cm3", 8.96)
        return openmc.Material.mix_materials([cu, water()], [0.7, 0.3], "vo",
                                             name="cu_rod")
    return _mat("curod", b)


def mix(name, parts):
    """parts: list of (material, volume fraction); remainder is void/He."""
    key = "mix:" + name
    if key not in _cache:
        mats = [p[0] for p in parts]
        fr = [p[1] for p in parts]
        void = 1.0 - sum(fr)
        if void > 1e-9:
            he = openmc.Material(name="he_void")
            he.add_element("He", 1.0)
            he.set_density("g/cm3", 1e-6)
            mats.append(he)
            fr.append(void)
        _cache[key] = openmc.Material.mix_materials(mats, fr, "vo", name=name)
    return _cache[key]


def hcpb_bz(li6, x_be, steel=0.10, coolant=0.15, packing=0.64, rho_cer=2.40):
    """Homogenised HCPB breeding zone: steel fraction, He coolant/purge void,
    remainder pebble beds split Be:ceramic = x_be:1 by bed volume, each bed at
    the packing fraction."""
    beds = 1.0 - steel - coolant
    f_cer = beds / (1.0 + x_be)
    f_be = beds - f_cer
    parts = [(eurofer(), steel), (li4sio4(li6, rho_cer), f_cer * packing)]
    if f_be > 0:
        parts.append((beryllium(), f_be * packing))
    return mix(f"hcpb_{li6}_{x_be}_{rho_cer}", parts)


def pbli_bz(li6, steel=0.10):
    """WCLL/HCLL-like breeding zone: 90 vol% PbLi + 10% EUROFER [A 8-15%]."""
    return mix(f"pblibz_{li6}_{steel}", [(pbli(li6), 1 - steel), (eurofer(), steel)])


def flibe_bz(li6, steel=0.05):
    """FLiBe tank (ARC-like immersion blanket), 5 vol% structure [A]."""
    return mix(f"flibebz_{li6}_{steel}", [(flibe(li6), 1 - steel), (eurofer(), steel)])


def li_bz(li6, steel=0.08):
    return mix(f"libz_{li6}_{steel}", [(lithium(li6), 1 - steel), (eurofer(), steel)])


def fw_mat():
    """First wall: 2 cm EUROFER with He channels, 75 vol% steel [A]."""
    return eurofer(0.75)


def back_mat():
    """Back plate / manifold: 50 vol% EUROFER, rest He [A]."""
    return eurofer(0.5)


# --------------------------------------------------------------------------
# Stacks: list of (name, material, thickness_cm, role), plasma side first
# --------------------------------------------------------------------------

def stack(kind, li6, t_bz, mult=None, t_mult=0.0, x_be=0.0, t_back=5.0,
          t_shield=30.0, rho_cer=2.40):
    s = [("armour", tungsten(), 0.2, "fw"), ("fw", fw_mat(), 2.0, "fw")]
    if mult and t_mult > 0:
        mm = {"Be": beryllium(0.9), "Pb": lead(0.9)}[mult]  # 10 vol% coolant
        s.append(("mult", mm, t_mult, "mult"))
    bz = {"flibe": lambda: flibe_bz(li6),
          "pbli": lambda: pbli_bz(li6),
          "hcpb": lambda: hcpb_bz(li6, x_be, rho_cer=rho_cer),
          "li": lambda: li_bz(li6)}[kind]()
    s.append(("bz", bz, t_bz, "bz"))
    s.append(("back", back_mat(), t_back, "back"))
    if t_shield > 0:
        s.append(("shield", shield(), t_shield, "shield"))
    return s


# --------------------------------------------------------------------------
# Geometry builders
# --------------------------------------------------------------------------

def _settings(particles, batches, source, photons=True, mode="fixed source"):
    s = openmc.Settings()
    s.run_mode = mode
    s.particles = int(particles)
    s.batches = int(batches)
    if mode == "eigenvalue":
        s.inactive = max(5, batches // 4)
    s.source = source
    s.photon_transport = photons
    s.temperature = {"method": "nearest", "tolerance": 1000.0, "default": 600.0}
    s.output = {"tallies": False, "summary": False}
    return s


def _src_point():
    return openmc.IndependentSource(space=openmc.stats.Point((0, 0, 0)),
                                    angle=openmc.stats.Isotropic(),
                                    energy=openmc.stats.Discrete([E_N * 1e6], [1.0]))


def build_sphere(stk, r0=500.0, particles=20000, batches=5, photons=True):
    r = r0
    surfs = [openmc.Sphere(r=r)]
    for _, _, t, _ in stk:
        r += t
        surfs.append(openmc.Sphere(r=r))
    surfs[-1].boundary_type = "vacuum"
    cells = [openmc.Cell(name="plasma", region=-surfs[0])]
    roles = {}
    for k, (name, mat, t, role) in enumerate(stk):
        c = openmc.Cell(name=name, fill=mat, region=+surfs[k] & -surfs[k + 1])
        cells.append(c)
        roles[name] = role
    geom = openmc.Geometry(openmc.Universe(cells=cells))
    model = openmc.Model(geometry=geom)
    model.settings = _settings(particles, batches, _src_point(), photons)
    return model, roles


def build_cyl(stk, r_in, half_len, ends="blanket", end_stack=None, source="line",
              src_r=(0.0, 0.0), src_half_len=None, rod_r=0.0, particles=20000,
              batches=5, photons=True, mode="fixed source"):
    """Nested finite cylinders. Layer k occupies {r<R_{k+1}, |z|<H_{k+1}} minus
    {r<R_k, |z|<H_k}.
    ends='blanket'  : the same stack closes both ends (H grows with R).
    ends='open'     : the bore (r<r_in) is a hole through all layers out to the
                      model boundary: what leaves the bore axially is lost
                      (mirror expanders / direct converters, no blanket).
    ends='electrode': bore ends closed by end_stack slabs (e.g. Cu electrode +
                      shield, no breeding); radial stack is cut at |z|<H0.
    rod_r>0: a water-cooled Cu centre rod (centrifugal-mirror electrode) runs
    along the whole axis."""
    roles = {}
    R = [r_in]
    for _, _, t, _ in stk:
        R.append(R[-1] + t)
    if ends == "blanket":
        H = [half_len + (x - r_in) for x in R]
    else:
        H = [half_len] * len(R)
    cyls = [openmc.ZCylinder(r=x) for x in R]
    cells = []
    zt = {}

    def zpl(z):
        if z not in zt:
            zt[z] = (openmc.ZPlane(z0=-z), openmc.ZPlane(z0=z))
        return zt[z]

    def can(k):
        lo, hi = zpl(H[k])
        return -cyls[k] & +lo & -hi

    rod = None
    if rod_r > 0:
        rodc = openmc.ZCylinder(r=rod_r)
        rod = rodc
    # end slabs for electrode mode
    end_layers = []
    z_end = half_len
    if ends == "electrode":
        es = end_stack or []
        zb = [half_len]
        for _, _, t, _ in es:
            zb.append(zb[-1] + t)
        z_end = zb[-1]
        for j, (name, mat, t, role) in enumerate(es):
            a_lo, a_hi = zpl(zb[j])
            b_lo, b_hi = zpl(zb[j + 1])
            reg = -cyls[-1] & ((+a_hi & -b_hi) | (-a_lo & +b_lo))
            end_layers.append((name, mat, reg, role))
    zmax = max(H[-1], z_end) + 1.0
    if ends == "open":
        zmax = H[-1] + 1.0
    outer = openmc.model.RightCircularCylinder((0, 0, -zmax), 2 * zmax, R[-1] + 1.0,
                                               boundary_type="vacuum")
    bore = can(0)
    hole = None
    if ends == "open":
        lo, hi = zpl(zmax - 0.5)
        hole = -cyls[0] & +lo & -hi
        bore = hole
    plasma_reg = bore
    if rod is not None:
        plasma_reg = plasma_reg & +rod
        cells.append(openmc.Cell(name="rod", fill=copper_rod(), region=-rod & -outer))
        roles["rod"] = "rod"
    cells.append(openmc.Cell(name="plasma", region=plasma_reg))
    for k, (name, mat, t, role) in enumerate(stk):
        reg = can(k + 1) & ~can(k)
        if ends == "open":
            reg = reg & +cyls[0]
        if rod is not None:
            reg = reg & +rod
        cells.append(openmc.Cell(name=name, fill=mat, region=reg))
        roles[name] = role
    used = can(len(stk))
    for name, mat, reg, role in end_layers:
        if rod is not None:
            reg = reg & +rod
        cells.append(openmc.Cell(name=name, fill=mat, region=reg))
        roles[name] = role
        used = used | reg
    rest = -outer & ~used
    if ends == "open":
        rest = rest & ~hole
    if rod is not None:
        rest = rest & +rod
    cells.append(openmc.Cell(name="outside", region=rest))
    geom = openmc.Geometry(openmc.Universe(cells=cells))
    model = openmc.Model(geometry=geom)
    shl = src_half_len or half_len
    if source == "line":
        sp = openmc.stats.CartesianIndependent(openmc.stats.Discrete([0.0], [1.0]),
                                               openmc.stats.Discrete([0.0], [1.0]),
                                               openmc.stats.Uniform(-shl, shl))
    else:  # annulus uniform in area
        sp = openmc.stats.CylindricalIndependent(
            r=openmc.stats.PowerLaw(src_r[0], src_r[1], 1),
            phi=openmc.stats.Uniform(0, 2 * np.pi),
            z=openmc.stats.Uniform(-shl, shl))
    src = openmc.IndependentSource(space=sp, angle=openmc.stats.Isotropic(),
                                   energy=openmc.stats.Discrete([E_N * 1e6], [1.0]))
    if mode == "eigenvalue":
        # start from the fission zone, uniform box
        src = openmc.IndependentSource(space=openmc.stats.CylindricalIndependent(
            r=openmc.stats.PowerLaw(R[0], R[-1], 1), phi=openmc.stats.Uniform(0, 2 * np.pi),
            z=openmc.stats.Uniform(-half_len, half_len)), constraints={"fissionable": True})
    model.settings = _settings(particles, batches, src, photons, mode)
    return model, roles


def build_torus(stk_in, stk_out, particles=20000, batches=5, photons=True,
                source="profile", design_kw=None):
    """Toroidal (ARC-size Miller shape) version of a stack, via
    reactor/neutronics/tokamak.build_model with the fills swapped. stk_in and
    stk_out give inboard and outboard midplane thicknesses for the same
    layer list (thicknesses may differ)."""
    import tokamak as tk
    keys = {"fw": "tungsten", "mult": "beryllium", "bz": "flibe", "back": "inconel718",
            "shield": "shield"}
    layers = []
    names = []
    for (n, m, ti, r), (_, _, to, _) in zip(stk_in, stk_out):
        layers.append(tk.Layer(n, keys.get(r, "inconel718"), ti, to, role=r))
        names.append((n, m, r))
    layers += [tk.Layer("coil_gap", "void", 1.0, 1.0, role="gap"),
               tk.Layer("coil_front", "coil", 3.0, 3.0, role="coil"),
               tk.Layer("coil", "coil", 61.0, 61.0, role="coil")]
    kw = dict(name="bg-torus", li6_pct=90, mono_energy=True, source=source)
    kw.update(design_kw or {})
    d = tk.Design(**kw)
    d.layers = layers
    model, info = tk.build_model(d, particles=particles, batches=batches,
                                 photons=photons, n_poly=48)
    global LAST_TORUS_INFO
    LAST_TORUS_INFO = info   # volumes / first-wall area (review C2, C5)
    roles = {}
    allc = model.geometry.get_all_cells()
    byname = {c.name: c for c in allc.values()}
    for n, m, r in names:
        byname[n].fill = m
        roles[n] = r
    for c in allc.values():
        if c.name.startswith("coil"):
            roles[c.name] = "coil"
    model.materials = openmc.Materials(list(model.geometry.get_all_materials().values()))
    model.tallies = openmc.Tallies()
    model.settings.output = {"tallies": False, "summary": False}
    return model, roles


# --------------------------------------------------------------------------
# Tallies, running, post-processing
# --------------------------------------------------------------------------
KEY_NUC = ["Li6", "Li7", "Be9", "Pb204", "Pb206", "Pb207", "Pb208", "F19",
           "U238", "U235", "Th232", "Pu239", "U233"]


def add_tallies(model, fission=False):
    cells = [c for c in model.geometry.get_all_cells().values() if c.fill is not None]
    cf = openmc.CellFilter(cells)
    tl = openmc.Tallies()
    t = openmc.Tally(name="cells")
    t.filters = [cf]
    sc = ["H3-production", "heating", "(n,2n)", "(n,gamma)"]
    if fission:
        sc += ["fission", "fission-q-recoverable", "nu-fission"]
    t.scores = sc
    tl.append(t)
    # review C6: one unfiltered tally so TBR / M_all get a std that includes the
    # cell-to-cell correlation (the quadrature sum of per-cell stds ignores it)
    t = openmc.Tally(name="total")
    t.scores = ["H3-production", "heating"]
    tl.append(t)
    present = set()
    for m in model.geometry.get_all_materials().values():
        present |= set(m.get_nuclides())
    nucs = [n for n in KEY_NUC if n in present]
    if nucs:
        t = openmc.Tally(name="nuc")
        t.nuclides = nucs
        t.scores = ["H3-production", "(n,2n)", "(n,gamma)"] + (["fission"] if fission else [])
        tl.append(t)
    if fission:
        # neutron-only local heating (fission energy deposited locally incl. gammas)
        t = openmc.Tally(name="hl")
        t.filters = [cf, openmc.ParticleFilter(["neutron"])]
        t.scores = ["heating-local"]
        tl.append(t)
    model.tallies = tl
    return model


def run(model, tag, roles, fission=False, keep=False):
    add_tallies(model, fission=fission)
    wd = SCRATCH / "runs" / tag
    if wd.exists():
        shutil.rmtree(wd)
    wd.mkdir(parents=True)
    t0 = time.time()
    sp_path = model.run(cwd=str(wd), threads=THREADS, output=False)
    wall = time.time() - t0
    res = parse(sp_path, roles, model)
    res["wall_s"] = wall
    res["tag"] = tag
    if not keep:
        shutil.rmtree(wd, ignore_errors=True)
    return res


def parse(sp_path, roles, model):
    out = {}
    with openmc.StatePoint(str(sp_path)) as sp:
        id2name = {c.id: c.name for c in model.geometry.get_all_cells().values()}
        t = sp.get_tally(name="cells")
        df = t.get_pandas_dataframe()
        cells = {}
        for _, row in df.iterrows():
            n = id2name[int(row["cell"])]
            sc = {"(n,Xt)": "H3-production"}.get(row["score"], row["score"])
            scale = 1e-6 if sc in ("heating", "fission-q-recoverable") else 1.0
            cells.setdefault(n, {})[sc] = [float(row["mean"]) * scale,
                                           float(row["std. dev."]) * scale]
        out["cells"] = cells
        try:
            tn = sp.get_tally(name="nuc").get_pandas_dataframe()
            nuc = {}
            for _, row in tn.iterrows():
                sc = {"(n,Xt)": "H3-production"}.get(row["score"], row["score"])
                nuc.setdefault(row["nuclide"], {})[sc] = float(row["mean"])
            out["nuclide"] = nuc
        except LookupError:
            out["nuclide"] = {}
        try:
            tt = sp.get_tally(name="total").get_pandas_dataframe()
            tot = {}
            for _, row in tt.iterrows():
                sc = {"(n,Xt)": "H3-production"}.get(row["score"], row["score"])
                scale = 1e-6 if sc == "heating" else 1.0
                tot[sc] = [float(row["mean"]) * scale, float(row["std. dev."]) * scale]
            out["total_tally"] = tot
        except LookupError:
            pass
        try:
            th = sp.get_tally(name="hl").get_pandas_dataframe()
            out["heating_local_n"] = {id2name[int(r["cell"])]: float(r["mean"]) * 1e-6
                                      for _, r in th.iterrows()}
        except LookupError:
            pass
        g = sp.global_tallies
        gl = {(r["name"].decode() if isinstance(r["name"], bytes) else str(r["name"])):
              float(r["mean"]) for r in g}
        out["leakage"] = gl.get("leakage")
        if sp.run_mode == "eigenvalue":
            k = sp.keff
            out["keff"] = [float(k.nominal_value), float(k.std_dev)]
        out["particles"] = int(sp.n_particles * sp.n_batches)

    def ssum(score, rolesel=None):
        m = v = 0.0
        for n, d in cells.items():
            if rolesel and roles.get(n) not in rolesel:
                continue
            if score in d:
                m += d[score][0]
                v += d[score][1] ** 2
        return m, v ** 0.5

    tbr = ssum("H3-production")
    h = ssum("heating")
    hb = ssum("heating", HB_ROLES)
    out["TBR"] = list(tbr)
    if "total_tally" in out:
        tt = out.pop("total_tally")
        out["TBR_total"] = tt["H3-production"]
        out["M_all_total"] = [tt["heating"][0] / E_N, tt["heating"][1] / E_N]
    out["M_all"] = [h[0] / E_N, h[1] / E_N]
    out["M_bb"] = [hb[0] / E_N, hb[1] / E_N]
    out["heat_MeV_by_cell"] = {n: d.get("heating", [0, 0])[0] for n, d in cells.items()}
    nuc = out["nuclide"]
    out["T6"] = nuc.get("Li6", {}).get("H3-production", 0.0)
    out["T7"] = nuc.get("Li7", {}).get("H3-production", 0.0)
    out["n2n_Be"] = nuc.get("Be9", {}).get("(n,2n)", 0.0)
    out["n2n_Pb"] = sum(nuc.get(p, {}).get("(n,2n)", 0.0)
                        for p in ("Pb204", "Pb206", "Pb207", "Pb208"))
    out["n2n_total"] = ssum("(n,2n)")[0]
    out["capture_total"] = ssum("(n,gamma)")[0]
    if "fission" in next(iter(cells.values()), {}):
        out["fission_rate"] = ssum("fission")[0]
        out["fission_Q_rec_MeV"] = ssum("fission-q-recoverable")[0]
    return out


def save(obj, name):
    p = TRACK / "results" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1))
    return p
