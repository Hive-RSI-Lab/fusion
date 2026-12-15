"""1-D (slab-equivalent, full-coverage sphere) scan of non-fissile blankets.
Writes results/sphere_scan.csv and results/sphere_scan.json."""
import csv
import json
import os
import sys

import blanket as b

PARTS = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
BATCH = int(sys.argv[2]) if len(sys.argv) > 2 else 5


def cases():
    for li6 in (7.5, 30, 60, 90):
        for t in (50, 100):
            for tbe in (0, 2, 5, 10):
                yield dict(kind="flibe", li6=li6, t_bz=t, mult="Be" if tbe else None, t_mult=tbe)
    for li6 in (7.5, 90):
        for tpb in (5, 10):
            yield dict(kind="flibe", li6=li6, t_bz=100, mult="Pb", t_mult=tpb)
    for li6 in (7.5, 30, 60, 90):
        for t in (50, 80, 100):
            yield dict(kind="pbli", li6=li6, t_bz=t)
    for li6 in (30, 90):
        yield dict(kind="pbli", li6=li6, t_bz=80, mult="Be", t_mult=5)
    for li6 in (30, 60, 90):
        for x in (0, 1, 2, 3, 4):
            yield dict(kind="hcpb", li6=li6, t_bz=50, x_be=x)
    for x in (2, 3):
        yield dict(kind="hcpb", li6=60, t_bz=80, x_be=x)
    yield dict(kind="hcpb", li6=60, t_bz=50, x_be=3, rho_cer=2.2)
    for li6 in (7.5, 90):
        for mult, tm in ((None, 0), ("Be", 5), ("Pb", 5), ("Pb", 10)):
            yield dict(kind="li", li6=li6, t_bz=80, mult=mult, t_mult=tm)
    # how far does a thicker Be front layer push M (Be tonnage aside)?
    for li6 in (7.5, 90):
        for tbe in (15, 20, 30):
            yield dict(kind="flibe", li6=li6, t_bz=100, mult="Be", t_mult=tbe)


def label(c):
    s = f"{c['kind']}{c['li6']}_bz{c['t_bz']}"
    if c.get("mult"):
        s += f"_{c['mult']}{c['t_mult']}"
    if c["kind"] == "hcpb":
        s += f"_x{c['x_be']}"
    if c.get("rho_cer"):
        s += f"_rho{c['rho_cer']}"
    return s


def write(rows, full):
    with open(b.TRACK / "results" / "sphere_scan.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    b.save(full, "sphere_scan.json")


if __name__ == "__main__":
    # Results are written after every case. RESUME=1 keeps the rows already in
    # results/sphere_scan.csv and runs only the missing cases.
    rows, full = [], {}
    done = set()
    if os.environ.get("RESUME") == "1" and (b.TRACK / "results" / "sphere_scan.csv").exists():
        rows = list(csv.DictReader(open(b.TRACK / "results" / "sphere_scan.csv")))
        done = {r["case"] for r in rows}
        pj = b.TRACK / "results" / "sphere_scan.json"
        if pj.exists():
            full = json.loads(pj.read_text())
    for c in cases():
        tag = label(c)
        if tag in done:
            continue
        m, roles = b.build_sphere(b.stack(**c), particles=PARTS, batches=BATCH)
        r = b.run(m, "sph_" + tag, roles)
        row = {"case": tag, "kind": c["kind"], "li6_pct": c["li6"], "t_bz_cm": c["t_bz"],
               "mult": c.get("mult") or "", "t_mult_cm": c.get("t_mult", 0),
               "x_be": c.get("x_be", ""), "TBR": round(r["TBR"][0], 4),
               "TBR_sd": round(r["TBR"][1], 4), "M_all": round(r["M_all"][0], 4),
               "M_sd": round(r["M_all"][1], 4), "M_bb": round(r["M_bb"][0], 4),
               "T6": round(r["T6"], 4), "T7": round(r["T7"], 4),
               "n2n_Be": round(r["n2n_Be"], 4), "n2n_Pb": round(r["n2n_Pb"], 4),
               "capture": round(r["capture_total"], 4), "leakage": r["leakage"]}
        rows.append(row)
        full[tag] = {k: v for k, v in r.items() if k != "cells"}
        print(row, flush=True)
        write(rows, full)
