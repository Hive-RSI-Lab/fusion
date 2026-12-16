"""Parametric scan of the ARC-like FLiBe tokamak.

Each case is the arc_like base (profile source, 900 K, ENDF/B-VIII.0) with one
group of inputs changed. Cases run one after another through run_case.py; the
OpenMC run directories go to a scratch folder (statepoints are large) and only
results.json comes back into runs/scan/<case>/. The coil fluence in the summary
comes from coil_fast.py (run_coil_fast.sh), where that run exists.

  python scan.py --list
  python scan.py SCRATCH [--only GROUP ...] [--particles N] [--coil-particles N]

Defaults (1e6 analog histories, 3e4 weight-window coil histories per case) are
set by the tower's throughput: about 5,000 analog and 70 coil-run particles a
second on 18 threads, so a coil case takes about 15 minutes.
  python scan.py --summarise        # rebuild runs/scan/summary.csv and .md

A case whose results.json is already in runs/scan is skipped, so a killed scan
resumes where it stopped.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "runs" / "scan"

BASE = {"li6_pct": 90.0}
BASE_LAYERS = {}


def case(group, name, coil=True, layers=None, **kw):
    c = dict(BASE, **kw)
    c["name"] = name
    c["layers_kw"] = dict(BASE_LAYERS, **(layers or {}))
    return {"group": group, "name": name, "coil": coil, "case": c}


def scan_cases():
    cs = [case("base", "base")]
    # candidate design point: thicker Be and the dense WC+B4C shield
    cs.append(case("design", "design_be3_wcb4c", shield_kind="wc_b4c",
                   layers={"multiplier_cm": 3}))
    # the same with a 60 cm inboard shield, for a coil life past 10 FPY
    cs.append(case("design", "design_be3_wcb4c_60", shield_kind="wc_b4c",
                   layers={"multiplier_cm": 3, "shield_in": 60}))
    # blanket-gain variant: 20 cm Be in front of the tank (energy multiplication)
    cs.append(case("blanket_gain", "be20_wcb4c", shield_kind="wc_b4c",
                   layers={"multiplier_cm": 20}))
    # the same with the inboard Be kept at 3 cm, so the inboard build is the design's
    cs.append(case("blanket_gain", "be20out_wcb4c", shield_kind="wc_b4c",
                   layers={"multiplier_cm": 20, "multiplier_in_cm": 3}))
    # Li-6 enrichment: TBR only (the coil sees no change worth a coil run)
    for e in (7.5, 20, 40, 60):
        cs.append(case("li6", f"li6_{e:g}", coil=False, li6_pct=e))
    # outboard tank thickness: TBR only
    for t in (40, 60, 80, 100):
        cs.append(case("blanket_out", f"blanket_out_{t}", coil=False,
                       layers={"blanket_out": t}))
    cs.append(case("blanket_out", "blanket_out_140", coil=False,
                   layers={"blanket_out": 140}))
    # beryllium multiplier behind the first wall: the cheap lever on TBR
    for m in (2, 3, 5):
        cs.append(case("multiplier", f"multiplier_{m}", coil=False,
                       layers={"multiplier_cm": m}))
    # inboard tank thickness: TBR and coil (trades blanket for shield room)
    for t in (10, 30):
        cs.append(case("blanket_in", f"blanket_in_{t}", layers={"blanket_in": t}))
    # shield material at the ARC thickness (51 cm inboard)
    for k in ("zrh2", "wc", "b4c", "wc_b4c", "wc_water"):
        cs.append(case("shield_kind", f"shield_{k}", shield_kind=k))
    # shield thickness for the two leading materials
    for k in ("tih2", "wc_b4c"):
        for t in (30, 70):
            cs.append(case("shield_in", f"shield_{k}_{t}", shield_kind=k,
                           layers={"shield_in": t}))
    # machine size and shape at fixed fusion power and radial build
    for R0, a in ((280, 96), (400, 137)):
        cs.append(case("size", f"size_R{R0}", R0=R0, a=a))
    for k in (1.6, 2.0):
        cs.append(case("kappa", f"kappa_{k:g}", kappa=k))
    return cs


SUMMARY_COLS = [
    ("group", "group"), ("name", "case"),
    ("TBR", "TBR"), ("TBR_err", "TBR sd"),
    ("M", "M"), ("heating_total_MW", "heating MW"),
    ("wall_load", "NWL MW/m2"),
    ("coil_fluence_FPY", "coil fast fluence /FPY"), ("coil_rel_err", "coil rel err"),
    ("coil_fluence_10FPY", "10-FPY fluence"), ("coil_life_FPY", "FPY to 3e18"),
    ("coil_front_rest_FPY", "front layer |z|>50 cm /FPY"),
    ("coil_leg_FPY", "inboard leg avg /FPY"),
    ("coil_heat_in_kW", "inboard coil heat kW"),
    ("coil_peak_mW_cm3", "peak coil heat mW/cm3"),
    ("coil_source", "coil fluence from"),
]


def load_results(d):
    """results.json of a run directory, with the coil fluence taken from
    coil_fast.json. Without a coil_fast.json the fluence fields are left
    blank, so no table mixes two methods: the coupled runs' coil fluence is
    a handful of particles (analog) or noisy (weight windows). Coil heating
    always comes from the coupled run."""
    d = Path(d)
    r = json.loads((d / "results.json").read_text())
    r["coupled_coil_source"] = r.get("coil_source")
    for k in ("coil_fast_flux_n_cm2_s", "coil_fast_fluence_per_FPY", "coil_rel_err",
              "coil_fast_fluence_10FPY", "coil_life_FPY_to_limit", "coil_source"):
        r[k] = None
    if r["coupled_coil_source"] == "analog run":
        r["coil_heating_W_per_cm3_peak"] = None
    p = d / "coil_fast.json"
    if p.exists():
        c = json.loads(p.read_text())
        f, sd = c["coil_fast_fluence_per_FPY"]
        r["coil_fast_fluence_per_FPY"] = (f, sd)
        r["coil_fast_fluence_10FPY"] = (10 * f, 10 * sd)
        r["coil_rel_err"] = c["coil_rel_err"]
        r["coil_life_FPY_to_limit"] = c["coil_life_FPY_to_limit"]
        r["coil_halves"] = c.get("first_half_second_half")
        r["coil_cells_fluence_per_FPY"] = c.get("cells", {})
        r["coil_source"] = "fast-neutron run"
        r["coil_histories"] = c["particles"] * c["batches"]
    return r


def row_from(group, name, r):
    def v(key):
        x = r.get(key)
        return x[0] if isinstance(x, (list, tuple)) else x
    def kilo(key):
        x = v(key)
        return None if x is None else 1e3 * x
    def cell(name):
        x = (r.get("coil_cells_fluence_per_FPY") or {}).get(name)
        return x[0] if isinstance(x, (list, tuple)) else x
    tbr = r.get("TBR")
    return {
        "group": group, "name": name,
        "TBR": v("TBR"), "TBR_err": tbr[1] if isinstance(tbr, (list, tuple)) else None,
        "M": v("energy_multiplication"),
        "heating_total_MW": v("heating_total_MW"),
        "wall_load": v("neutron_wall_load_MW_m2"),
        "coil_fluence_FPY": v("coil_fast_fluence_per_FPY"),
        "coil_rel_err": r.get("coil_rel_err"),
        "coil_fluence_10FPY": v("coil_fast_fluence_10FPY"),
        "coil_life_FPY": v("coil_life_FPY_to_limit"),
        "coil_front_rest_FPY": cell("coil_front_inboard_rest"),
        "coil_leg_FPY": cell("coil_inboard"),
        "coil_heat_in_kW": kilo("coil_heating_inboard_MW"),
        "coil_peak_mW_cm3": kilo("coil_heating_W_per_cm3_peak"),
        "coil_source": r.get("coil_source"),
    }


def fmt(x):
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if x == float("inf"):
        return "inf"
    if abs(x) >= 1e4 or (x != 0 and abs(x) < 1e-2):
        return f"{x:.2e}"
    return f"{x:.3g}" if abs(x) < 100 else f"{x:.0f}"


def summarise():
    rows = []
    for c in scan_cases():
        p = OUT / c["name"] / "results.json"
        if p.exists():
            rows.append(row_from(c["group"], c["name"], load_results(p.parent)))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([k for k, _ in SUMMARY_COLS])
        for r in rows:
            w.writerow([r[k] for k, _ in SUMMARY_COLS])
    lines = ["| " + " | ".join(h for _, h in SUMMARY_COLS) + " |",
             "|" + "---|" * len(SUMMARY_COLS)]
    for r in rows:
        lines.append("| " + " | ".join(fmt(r[k]) for k, _ in SUMMARY_COLS) + " |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} cases in {OUT/'summary.csv'}")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scratch", nargs="?")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--summarise", action="store_true")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--particles", type=int, default=100_000)
    ap.add_argument("--batches", type=int, default=10)
    ap.add_argument("--coil-particles", type=int, default=3_000)
    ap.add_argument("--threads", type=int, default=18)
    args = ap.parse_args()

    cs = scan_cases()
    if args.only:
        cs = [c for c in cs if c["group"] in args.only or c["name"] in args.only]
    if args.list:
        for c in cs:
            print(c["group"], c["name"], "coil" if c["coil"] else "", json.dumps(c["case"]))
        return
    if args.summarise:
        summarise()
        return
    if not args.scratch:
        ap.error("give a scratch directory")
    scratch = Path(args.scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    for c in cs:
        dest = OUT / c["name"]
        if (dest / "results.json").exists():
            print("skip", c["name"], flush=True)
            continue
        work = scratch / c["name"]
        work.mkdir(parents=True, exist_ok=True)
        cf = work / "case.json"
        cf.write_text(json.dumps(c["case"], indent=1))
        cmd = [sys.executable, str(HERE / "run_case.py"), str(cf), str(work),
               "--particles", str(args.particles), "--batches", str(args.batches),
               "--threads", str(args.threads)]
        if c["coil"]:
            cmd += ["--coil-particles", str(args.coil_particles)]
        t0 = time.time()
        print("run", c["name"], flush=True)
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode != 0:
            print(f"FAIL {c['name']} rc={p.returncode}\n{p.stderr[-2000:]}", flush=True)
            continue
        dest.mkdir(parents=True, exist_ok=True)
        r = json.loads((work / "results.json").read_text())
        r.pop("volumes_cm3", None)
        (dest / "results.json").write_text(json.dumps(r, indent=1))
        (dest / "case.json").write_text(json.dumps(c["case"], indent=1))
        print(f"done {c['name']} {time.time()-t0:.0f}s TBR={r['TBR'][0]:.4f} "
              f"coil/FPY={r['coil_fast_fluence_per_FPY'][0]:.3e}", flush=True)
        summarise()


if __name__ == "__main__":
    main()
