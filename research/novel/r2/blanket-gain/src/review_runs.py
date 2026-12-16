"""Transport runs added in response to REVIEW.md (round-2 verifier).
Usage: review_runs.py SUB PARTS BATCH [B1_PARTS B1_BATCH]
  be_bench   C1: Kurchatov combined Be spheres (INDC(CCP)-401, 1996), total
             neutron leakage multiplication, ENDF/B-VIII.0 vs Be-9 from VII.1
  be_lib     C1: FLiBe90+Be5/15/20 spheres with Be-9 from VIII.0 and VII.1
  ports      C4: spheres with a double-cone void port of solid-angle fraction f
  torus_fit  C3: ARC-size torus with the inboard stack fitted into ARC's
             inboard radial space (computed from tokamak.arc_like_layers)
  seeds      C6: B1 ARC, sphere Be20 and electrode pinch Be20 at 4 new seeds
Writes results/review_<SUB>.json."""
import json
import math
import os
import shutil
import sys
import time

import openmc
import openmc.data

import blanket as b

SUB = sys.argv[1]
PARTS = int(sys.argv[2]) if len(sys.argv) > 2 else 20000
BATCH = int(sys.argv[3]) if len(sys.argv) > 3 else 5
LIB8 = os.environ["OPENMC_CROSS_SECTIONS"]
LIB71 = b.REPO / ".envs/nucdata/endfb-vii.1-hdf5"


def be71_xml():
    """The VIII.0 library with only the Be-9 neutron file swapped to VII.1."""
    l8 = openmc.data.DataLibrary.from_xml(LIB8)
    new = openmc.data.DataLibrary()
    for e in l8.libraries:
        e = dict(e)
        if e["type"] == "neutron" and e["materials"] == ["Be9"]:
            e["path"] = str(LIB71 / "neutron" / "Be9.h5")
        new.append(e)
    p = b.SCRATCH / "xs_be9_vii1.xml"
    p.parent.mkdir(parents=True, exist_ok=True)
    new.export_to_xml(str(p))
    return str(p)


LIBS = {"VIII.0": LIB8}


def libs():
    if "VII.1-Be9" not in LIBS:
        LIBS["VII.1-Be9"] = be71_xml()
    return LIBS


def short(r, extra=()):
    keys = ["TBR", "TBR_total", "M_all", "M_all_total", "M_bb", "n2n_Be", "leakage",
            "particles", "wall_s", "heat_MeV_by_cell"] + list(extra)
    return {k: r[k] for k in keys if k in r}


# ------------------------------------------------------------------ C1 bench
# INDC(CCP)-401 (Chuvilin et al. 1996), Table 1-3: shells (cm), origin, density
SHELLS = [(2.5, 5.7, "USA"), (5.7, 6.9, "PRC"), (6.9, 9.7, "PRC"), (9.7, 12.8, "PRC"),
          (12.8, 15.25, "USA"), (15.25, 17.35, "USA"), (17.35, 22.3, "RF")]
COMP = {"USA": (1.84, {"Be": 98.82, "O": 0.72, "Fe": 0.13, "C": 0.11}),
        "PRC": (1.82, {"Be": 98.9, "O": 0.5, "Fe": 0.6}),
        "RF": (1.76, {"Be": 99.6, "C": 0.1, "O": 0.1, "Fe": 0.09})}
# N: (M_exp, sd, MCNP-4A/FENDL-1 3-D, 1-D) [M]/[X], Table 3
MEXP = {1: (1.226, 0.038, 1.186, 1.198), 2: (1.305, 0.041, 1.261, 1.274),
        3: (1.450, 0.044, 1.435, 1.447), 4: (1.615, 0.045, 1.613, 1.626),
        5: (1.715, 0.043, 1.740, 1.752), 6: (1.827, 0.057, 1.833, 1.844),
        7: (1.940, 0.062, 1.986, 1.993)}


def be_sphere(n, particles, batches):
    mats = {}
    for k, (rho, wt) in COMP.items():
        m = openmc.Material(name=f"Be_{k}")
        for el, w in wt.items():
            m.add_element(el, w, "wo")
        m.set_density("g/cm3", rho)
        mats[k] = m
    surf = [openmc.Sphere(r=SHELLS[0][0])] + [openmc.Sphere(r=s[1]) for s in SHELLS[:n]]
    surf[-1].boundary_type = "vacuum"
    cells = [openmc.Cell(name="cavity", region=-surf[0])]
    for k in range(n):
        cells.append(openmc.Cell(name=f"shell{k+1}", fill=mats[SHELLS[k][2]],
                                 region=+surf[k] & -surf[k + 1]))
    model = openmc.Model(geometry=openmc.Geometry(openmc.Universe(cells=cells)))
    s = openmc.Settings()
    s.run_mode = "fixed source"
    s.particles, s.batches = particles, batches
    # T(d,n) on a TiT target: 14.7-15.3 MeV, linear, end-to-end density ratio 0.9
    s.source = openmc.IndependentSource(
        space=openmc.stats.Point((0, 0, 0)), angle=openmc.stats.Isotropic(),
        energy=openmc.stats.Tabular([14.7e6, 15.3e6], [1.0, 0.9], "linear-linear"))
    s.photon_transport = False
    s.temperature = {"method": "nearest", "tolerance": 1000.0, "default": 294.0}
    s.output = {"tallies": False, "summary": False}
    model.settings = s
    t = openmc.Tally(name="leak")
    t.filters = [openmc.SurfaceFilter([surf[-1]])]
    t.scores = ["current"]
    model.tallies = openmc.Tallies([t])
    return model


def run_leak(model, tag, xs):
    os.environ["OPENMC_CROSS_SECTIONS"] = xs
    wd = b.SCRATCH / "runs" / tag
    shutil.rmtree(wd, ignore_errors=True)
    wd.mkdir(parents=True)
    t0 = time.time()
    sp = model.run(cwd=str(wd), threads=b.THREADS, output=False)
    with openmc.StatePoint(str(sp)) as s:
        t = s.get_tally(name="leak")
        m, sd = float(t.mean.ravel()[0]), float(t.std_dev.ravel()[0])
        g = {(r["name"].decode() if isinstance(r["name"], bytes) else str(r["name"])):
             float(r["mean"]) for r in s.global_tallies}
    shutil.rmtree(wd, ignore_errors=True)
    os.environ["OPENMC_CROSS_SECTIONS"] = LIB8
    return {"M_leak": m, "M_leak_sd": sd, "global_leakage": g.get("leakage"),
            "wall_s": time.time() - t0}


def do_be_bench():
    out = []
    for lib, xs in libs().items():
        for n in range(1, 8):
            r = run_leak(be_sphere(n, PARTS, BATCH), f"bebench_{lib}_{n}", xs)
            e = MEXP[n]
            r.update(N=n, lib=lib, R_out=SHELLS[n - 1][1], t_Be=SHELLS[n - 1][1] - 2.5,
                     M_exp=e[0], M_exp_sd=e[1], MCNP_FENDL1_3D=e[2], MCNP_FENDL1_1D=e[3],
                     C_over_E=r["M_leak"] / e[0])
            print(r, flush=True)
            out.append(r)
    b.save(out, "review_be_bench.json")


# ------------------------------------------------------------------ stacks
STK = {
    "FLiBe90+Be5_t100": dict(kind="flibe", li6=90, t_bz=100, mult="Be", t_mult=5),
    "FLiBe90+Be15_t100": dict(kind="flibe", li6=90, t_bz=100, mult="Be", t_mult=15),
    "FLiBe90+Be20_t100": dict(kind="flibe", li6=90, t_bz=100, mult="Be", t_mult=20),
    "HCPB60_x3_t80": dict(kind="hcpb", li6=60, t_bz=80, x_be=3),
}


def do_be_lib():
    out = {}
    for lib, xs in libs().items():
        for name in ("FLiBe90+Be5_t100", "FLiBe90+Be15_t100", "FLiBe90+Be20_t100"):
            model, roles = b.build_sphere(b.stack(**STK[name]), particles=PARTS, batches=BATCH)
            os.environ["OPENMC_CROSS_SECTIONS"] = xs
            r = b.run(model, f"belib_{lib}_{name}", roles)
            os.environ["OPENMC_CROSS_SECTIONS"] = LIB8
            out[f"{lib}__{name}"] = dict(lib=lib, stack=name, **short(r))
            print(lib, name, r["TBR"], r["M_bb"], flush=True)
    b.save(out, "review_be_lib.json")


# ------------------------------------------------------------------ C4 ports
def port_sphere(stk, f, r0=500.0):
    """Sphere of the stack with two polar cone voids of total solid-angle
    fraction f (half-angle acos(1-f)); the voids run from the first wall to the
    vacuum boundary, so neutrons that enter them stream out (no port plug)."""
    model, roles = b.build_sphere(stk, r0=r0, particles=PARTS, batches=BATCH)
    if f <= 0:
        return model, roles
    th = math.acos(1.0 - f)
    cone = openmc.ZCone(r2=math.tan(th) ** 2)
    root = model.geometry.root_universe
    r_out = r0 + sum(t for _, _, t, _ in stk)
    s0 = openmc.Sphere(r=r0)
    s1 = openmc.Sphere(r=r_out, boundary_type="vacuum")
    for c in list(root.cells.values()):
        if c.name != "plasma":
            c.region = c.region & +cone
        else:
            s0 = c.region.surface  # reuse the inner sphere
    for c in root.cells.values():
        for s in c.region.get_surfaces().values():
            if isinstance(s, openmc.Sphere) and abs(s.r - r_out) < 1e-9:
                s1 = s
    root.add_cell(openmc.Cell(name="port", region=-cone & +s0 & -s1))
    return model, roles


FS = (0.0, 0.04, 0.08, 0.12, 0.16)


def do_ports():
    out = {}
    for name in ("HCPB60_x3_t80", "FLiBe90+Be20_t100", "FLiBe90+Be15_t100", "FLiBe90+Be5_t100"):
        for f in FS:
            model, roles = port_sphere(b.stack(**STK[name]), f)
            r = b.run(model, f"port_{name}_{f}", roles)
            out[f"{name}__{f}"] = dict(stack=name, f=f, **short(r))
            print(name, f, r["TBR"], r["M_bb"], r["M_all"], flush=True)
    b.save(out, "review_ports.json")


# ------------------------------------------------------------------ C3 torus fit
def arc_inboard_space():
    import tokamak as tk
    t = 0.0
    for L in tk.arc_like_layers():
        if L.name == "coil_gap":
            break
        t += L.t_in
    return t   # plasma-side first wall to the coil gap, inboard midplane (cm)


def do_torus_fit():
    space = arc_inboard_space()
    out = {"arc_inboard_space_cm": space, "cases": {}}
    cases = [  # label, outboard stack, inboard stack (mult changed), fit inboard?
        ("Be20 unfitted (as geom_scan)", "FLiBe90+Be20_t100", None, False),
        ("Be20 fitted", "FLiBe90+Be20_t100", None, True),
        ("Be20 out / Be10 in, fitted", "FLiBe90+Be20_t100", 10.0, True),
        ("Be15 fitted", "FLiBe90+Be15_t100", None, True),
        ("Be5 fitted", "FLiBe90+Be5_t100", None, True),
        ("HCPB60_x3_t80 fitted", "HCPB60_x3_t80", None, True),
    ]
    for lab, name, be_in, fit in cases:
        s = b.stack(**STK[name])
        s_in = []
        for n, m, t, r in s:
            if r == "mult" and be_in is not None:
                t = be_in
            if r == "bz":
                t = min(0.5 * t, 45.0)
            s_in.append([n, m, t, r])
        if fit:
            other = sum(t for n, m, t, r in s_in if r != "bz")
            for x in s_in:
                if x[3] == "bz":
                    x[2] = min(x[2], space - other)
        s_in = [tuple(x) for x in s_in]
        model, roles = b.build_torus(s_in, s, particles=PARTS, batches=BATCH)
        info = b.LAST_TORUS_INFO
        r = b.run(model, f"torusfit_{lab.split()[0]}_{len(out['cases'])}", roles)
        coil = sum(v for k, v in r["heat_MeV_by_cell"].items() if roles.get(k) == "coil")
        coil_in = sum(v for k, v in r["heat_MeV_by_cell"].items()
                      if roles.get(k) == "coil" and "inboard" in k)
        out["cases"][lab] = dict(stack=name, inboard=[(n, t) for n, _, t, _ in s_in],
                                 inboard_total_cm=sum(t for _, _, t, _ in s_in),
                                 coil_heat_MeV=coil, coil_inboard_heat_MeV=coil_in,
                                 volumes_cm3=info["volumes_cm3"],
                                 first_wall_area_cm2=info["first_wall_area_cm2"], **short(r))
        print(lab, r["TBR"], r["M_bb"], coil, flush=True)
    b.save(out, "review_torus_fit.json")


# ------------------------------------------------------------------ C6 seeds
def bae_model(particles, batches):
    import tokamak as tk
    import run_case as rc
    case = json.loads((b.REPO / "reactor/neutronics/cases/bae2022.json").read_text())
    d = rc.design_from_case(case)
    model, info = tk.build_model(d, particles=particles, batches=batches, photons=True)
    model.settings.output = {"tallies": False, "summary": False}
    roles = {c.name: ("bz" if c.name in ("cool_channel", "tank") else
                      "mult" if c.name == "multiplier" else
                      "fw" if c.name in ("fw", "vv_inner", "vv_outer") else "other")
             for c in model.geometry.get_all_cells().values()}
    return model, roles


def do_seeds():
    # same pinch as scan_geom.py (PINCH, end_stack)
    pinch = dict(r_in=25.0, half_len=200.0)
    ends = [("electrode", b.copper_rod(), 10.0, "end"), ("end_shield", b.shield(), 30.0, "shield")]
    out = []
    bp = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (30000, 8)
    jobs = [("B1 ARC (Bae 2022)", lambda: bae_model(*bp)),
            ("sphere FLiBe90+Be20", lambda: b.build_sphere(b.stack(**STK["FLiBe90+Be20_t100"]),
                                                           particles=PARTS, batches=BATCH)),
            ("pinch_electrode FLiBe90+Be20", lambda: b.build_cyl(
                b.stack(**STK["FLiBe90+Be20_t100"]), ends="electrode", end_stack=ends,
                particles=PARTS, batches=BATCH, **pinch))]
    for lab, mk in jobs:
        for seed in (11, 12, 13, 14):
            model, roles = mk()
            model.settings.seed = seed
            r = b.run(model, f"seed_{lab.split()[0]}_{seed}", roles)
            out.append(dict(case=lab, seed=seed, **short(r)))
            print(lab, seed, r["TBR"], r.get("TBR_total"), r["M_bb"], flush=True)
    b.save(out, "review_seeds.json")


if __name__ == "__main__":
    {"be_bench": do_be_bench, "be_lib": do_be_lib, "ports": do_ports,
     "torus_fit": do_torus_fit, "seeds": do_seeds}[SUB]()
