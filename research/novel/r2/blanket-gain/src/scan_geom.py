"""Geometry scan: the same blanket stacks in a full-coverage sphere (1-D
slab-equivalent), a 4 m SFS-pinch cylinder (electrode ends or blanket-closed
ends), a 20 m centrifugal-mirror cylinder (open ends, with/without the Cu
centre rod) and an ARC-size torus.
Writes results/geom_scan.csv and results/geom_scan.json.
Usage: scan_geom.py PARTS BATCH [geometry ...]
Env GEOM_STACKS=a,b limits the stacks; any filter merges into the old CSV."""
import csv
import json
import os
import sys

import blanket as b

PARTS = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
BATCH = int(sys.argv[2]) if len(sys.argv) > 2 else 5
ONLY = set(sys.argv[3:])
STK = set(x for x in os.environ.get("GEOM_STACKS", "").split(",") if x)

STACKS = {
    "FLiBe90+Be5_t100": dict(kind="flibe", li6=90, t_bz=100, mult="Be", t_mult=5),
    "FLiBe90+Pb10_t100": dict(kind="flibe", li6=90, t_bz=100, mult="Pb", t_mult=10),
    "FLiBe7.5_t100": dict(kind="flibe", li6=7.5, t_bz=100),
    "PbLi90_t80": dict(kind="pbli", li6=90, t_bz=80),
    "HCPB60_x3_t50": dict(kind="hcpb", li6=60, t_bz=50, x_be=3),
    # the best sphere case of each family (results/pareto.csv), carried to every geometry
    "FLiBe7.5+Be10_t100": dict(kind="flibe", li6=7.5, t_bz=100, mult="Be", t_mult=10),
    "PbLi30+Be5_t80": dict(kind="pbli", li6=30, t_bz=80, mult="Be", t_mult=5),
    "HCPB60_x3_t80": dict(kind="hcpb", li6=60, t_bz=80, x_be=3),
    # thick-Be upside (sphere scan: M rises with Be thickness while TBR falls)
    "FLiBe90+Be15_t100": dict(kind="flibe", li6=90, t_bz=100, mult="Be", t_mult=15),
    "FLiBe90+Be20_t100": dict(kind="flibe", li6=90, t_bz=100, mult="Be", t_mult=20),
}

# pinch: column 3-5 m (r1 SUMMARY row 1); bore radius 25 cm [A, scanned 15-40]
PINCH = dict(r_in=25.0, half_len=200.0)
# mirror: MCTrans++ reactor point 2a = 25 cm, L = 20 m; plasma annulus 12-37 cm
# around a 10 cm Cu rod [A]; first wall at 45 cm [A]
MIRROR = dict(r_in=45.0, half_len=1000.0, source="annulus", src_r=(12.0, 37.0), ends="open")


def end_stack():
    return [("electrode", b.copper_rod(), 10.0, "end"), ("end_shield", b.shield(), 30.0, "shield")]


def geoms(st):
    s = b.stack(**st)
    yield "sphere", lambda: b.build_sphere(s, particles=PARTS, batches=BATCH)
    yield "pinch_electrode", lambda: b.build_cyl(s, ends="electrode", end_stack=end_stack(),
                                                 particles=PARTS, batches=BATCH, **PINCH)
    yield "pinch_blanket", lambda: b.build_cyl(s, ends="blanket", particles=PARTS,
                                               batches=BATCH, **PINCH)
    yield "mirror_rod", lambda: b.build_cyl(s, rod_r=10.0, particles=PARTS, batches=BATCH, **MIRROR)
    yield "mirror_norod", lambda: b.build_cyl(s, rod_r=0.0, particles=PARTS, batches=BATCH, **MIRROR)
    # torus: outboard = the stack; inboard BZ = min(0.5 t_bz, 45) cm [A]
    s_in = [(n, m, (min(0.5 * t, 45.0) if r == "bz" else t), r) for n, m, t, r in s]
    yield "torus", lambda: b.build_torus(s_in, s, particles=PARTS, batches=BATCH)


def extra():
    """Pinch length and bore sensitivity for the lead stack."""
    st = STACKS["FLiBe90+Be5_t100"]
    s = b.stack(**st)
    for hl in (75.0, 150.0, 250.0):
        yield f"pinch_electrode_L{int(2*hl)}", "FLiBe90+Be5_t100", lambda hl=hl: b.build_cyl(
            s, r_in=25.0, half_len=hl, ends="electrode", end_stack=end_stack(),
            particles=PARTS, batches=BATCH)
    for r_in in (15.0, 40.0):
        yield f"pinch_electrode_r{int(r_in)}", "FLiBe90+Be5_t100", lambda r_in=r_in: b.build_cyl(
            s, r_in=r_in, half_len=200.0, ends="electrode", end_stack=end_stack(),
            particles=PARTS, batches=BATCH)


if __name__ == "__main__":
    rows, full = [], {}
    jobs = []
    for sname, st in STACKS.items():
        for g, f in geoms(st):
            jobs.append((g, sname, f))
    jobs += list(extra())
    for g, sname, f in jobs:
        if (ONLY and g not in ONLY) or (STK and sname not in STK):
            continue
        model, roles = f()
        tag = f"{g}__{sname}"
        r = b.run(model, "geo_" + tag, roles)
        h = r["heat_MeV_by_cell"]
        row = {"geometry": g, "stack": sname, "TBR": round(r["TBR"][0], 4),
               "TBR_sd": round(r["TBR"][1], 4), "M_all": round(r["M_all"][0], 4),
               "M_sd": round(r["M_all"][1], 4), "M_bb": round(r["M_bb"][0], 4),
               "heat_rod_end_MeV": round(sum(v for k, v in h.items()
                                             if roles.get(k) in ("rod", "end")), 3),
               "heat_shield_MeV": round(sum(v for k, v in h.items()
                                            if roles.get(k) in ("shield", "coil")), 3),
               "leakage": r["leakage"], "wall_s": round(r["wall_s"], 1)}
        rows.append(row)
        full[tag] = {k: v for k, v in r.items() if k != "cells"}
        print(row, flush=True)
    out = b.TRACK / "results" / "geom_scan.csv"
    if (ONLY or STK) and out.exists():   # merge partial reruns
        old = list(csv.DictReader(open(out)))
        new = {(r["geometry"], r["stack"]) for r in rows}
        keep = [o for o in old if (o["geometry"], o["stack"]) not in new]
        rows = keep + rows
        oldj = json.loads((b.TRACK / "results" / "geom_scan.json").read_text())
        oldj.update(full)
        full = oldj
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[-1]))
        w.writeheader()
        w.writerows(rows)
    b.save(full, "geom_scan.json")
