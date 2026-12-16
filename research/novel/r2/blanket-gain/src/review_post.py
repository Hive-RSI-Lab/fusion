"""Post-processing for the response to REVIEW.md (light, no transport).
Reads results/review_{be_bench,be_lib,ports,seeds,torus_fit}.json written by
review_runs.py and writes one CSV per check:
  review_be_bench.csv   C1  Kurchatov Be spheres: C/E per library and thickness
  review_be_lib.csv     C1  FLiBe90+Be stacks: Be-9 from ENDF/B-VIII.0 vs VII.1
  review_ports.csv      C4  void-port spheres: M and TBR, their ratio to f = 0, and
                            the required-gain change vs M = 1.1 (1 - F(1.1)/F(M))
  review_seeds.csv      C6  seed-to-seed scatter (mean, sample SD, max-min)
  review_b1_seeds.csv   C6  B1 (Bae 2022 ARC) table again from the four seeded
                            runs, on the corrected shared tokamak geometry
  review_torus_fit.csv  C3  torus with the inboard fitted to ARC's radial space
Pure formatting and ratios: no new transport numbers."""
import csv
import json
import statistics as st
from pathlib import Path

RES = Path(__file__).resolve().parent.parent / "results"


def load(name):
    p = RES / name
    return json.loads(p.read_text()) if p.exists() else None


def write(name, rows):
    if not rows:
        print(f"skip {name}: no input")
        return
    cols = list(rows[0])
    with open(RES / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote results/{name} ({len(rows)} rows)")


def val(x):
    return x[0] if isinstance(x, list) else x


def sd(x):
    return x[1] if isinstance(x, list) and len(x) > 1 else ""


def be_bench():
    d = load("review_be_bench.json")
    if d is None:
        return []
    rows = []
    for r in d:
        ce = r["M_leak"] / r["M_exp"]
        rows.append({
            "lib": r["lib"], "sphere": r["N"], "t_Be_cm": round(r["t_Be"], 2),
            "M_calc": r["M_leak"], "M_calc_sd": r["M_leak_sd"],
            "M_exp": r["M_exp"], "M_exp_sd": r["M_exp_sd"],
            "C_over_E": ce, "C_over_E_sd_exp": ce * r["M_exp_sd"] / r["M_exp"],
            "within_1sd_exp": abs(ce - 1) <= r["M_exp_sd"] / r["M_exp"],
            "MCNP_FENDL1_3D_C_over_E": r["MCNP_FENDL1_3D"] / r["M_exp"],
        })
    return rows


def be_lib():
    d = load("review_be_lib.json")
    if d is None:
        return []
    base = {v["stack"]: v for v in d.values() if v["lib"] == "VIII.0"}
    rows = []
    for v in d.values():
        b0 = base.get(v["stack"])
        rows.append({
            "lib": v["lib"], "stack": v["stack"],
            "TBR": val(v["TBR"]), "TBR_sd": sd(v["TBR"]),
            "M_bb": val(v["M_bb"]), "M_all": val(v["M_all"]), "M_sd": sd(v["M_bb"]),
            "M_bb_vs_VIII0": val(v["M_bb"]) / val(b0["M_bb"]) if b0 else "",
            "TBR_vs_VIII0": val(v["TBR"]) / val(b0["TBR"]) if b0 else "",
        })
    return rows


def F(m):
    """Neutron-bearing share of the round-1 ledgers (README, Verdicts)."""
    return 0.8 * m + 0.2


def ports():
    d = load("review_ports.json")
    if d is None:
        return []
    base = {v["stack"]: v for v in d.values() if v["f"] == 0}
    rows = []
    for v in d.values():
        b0 = base[v["stack"]]
        rows.append({
            "stack": v["stack"], "port_fraction": v["f"],
            "TBR": val(v["TBR"]), "TBR_sd": sd(v["TBR"]),
            "M_bb": val(v["M_bb"]), "M_all": val(v["M_all"]), "M_sd": sd(v["M_bb"]),
            "leakage": v["leakage"],
            "M_bb_factor": val(v["M_bb"]) / val(b0["M_bb"]),
            "TBR_factor": val(v["TBR"]) / val(b0["TBR"]),
            # same ledger rule as src/plant.py: F(M) = 0.8 M + 0.2
            "req_gain_change_vs_M1.1": 1 - F(1.1) / F(val(v["M_bb"])),
        })
    return rows


def seeds():
    d = load("review_seeds.json")
    if d is None:
        return []
    by = {}
    for r in d:
        by.setdefault(r["case"], []).append(r)
    rows = []
    for case, rs in by.items():
        for q in ("TBR", "M_bb", "M_all"):
            xs = [val(r[q]) for r in rs]
            rows.append({
                "case": case, "quantity": q, "seeds": " ".join(str(r["seed"]) for r in rs),
                "particles_per_batch": rs[0]["particles"],
                "mean": st.mean(xs), "sample_sd": st.stdev(xs) if len(xs) > 1 else "",
                "max_minus_min": max(xs) - min(xs),
                "mean_tally_sd": st.mean(sd(r[q]) or 0 for r in rs),
                "values": " ".join(f"{x:.4f}" for x in xs),
            })
    return rows


# B1 published values, as in src/bench.py (Bae 2022, 525 MW fusion)
BAE_HEAT = {"fw": 7.96, "vv_inner": 35.59, "cool_channel": 72.39, "multiplier": 21.51,
            "vv_outer": 75.22, "tank": 252.84}
BAE_TBR, BAE_P_FUS, E_N, E_DT = 1.05367, 525.0, 14.06, 17.59


def b1_seeds():
    d = load("review_seeds.json")
    if d is None:
        return []
    rs = [r for r in d if r["case"].startswith("B1")]
    if not rs:
        return []
    mw = BAE_P_FUS / E_DT          # MW per (MeV per source neutron)
    rows = []

    def add(q, xs, pub):
        m = st.mean(xs)
        rows.append({"quantity": q, "ours_mean": m,
                     "ours_sample_sd": st.stdev(xs) if len(xs) > 1 else "",
                     "published": pub, "ratio": m / pub,
                     "seeds": " ".join(str(r["seed"]) for r in rs)})
    tot = [0.0] * len(rs)
    for n, pub in BAE_HEAT.items():
        xs = [r["heat_MeV_by_cell"][n] * mw for r in rs]
        tot = [a + x for a, x in zip(tot, xs)]
        add(f"heating {n} (MW)", xs, pub)
    pub6 = sum(BAE_HEAT.values())
    add("heating six regions (MW)", tot, pub6)
    p_n = BAE_P_FUS * E_N / E_DT
    add("M six regions", [t / p_n for t in tot], pub6 / p_n)
    add("TBR", [val(r["TBR"]) for r in rs], BAE_TBR)
    return rows


def torus_fit():
    d = load("review_torus_fit.json")
    if d is None:
        return []
    rows = []
    for name, c in d["cases"].items():
        rows.append({
            "case": name, "stack": c["stack"],
            "inboard": " ".join(f"{k}:{t:g}" for k, t in c["inboard"]),
            "inboard_total_cm": c["inboard_total_cm"],
            "TBR": val(c["TBR"]), "TBR_sd": sd(c["TBR"]),
            "M_bb": val(c["M_bb"]), "M_all": val(c["M_all"]), "M_sd": sd(c["M_bb"]),
            "coil_heat_MeV_per_n": c["coil_heat_MeV"],
            "coil_inboard_heat_MeV_per_n": c["coil_inboard_heat_MeV"],
        })
    return rows


if __name__ == "__main__":
    write("review_be_bench.csv", be_bench())
    write("review_be_lib.csv", be_lib())
    write("review_ports.csv", ports())
    write("review_seeds.csv", seeds())
    write("review_b1_seeds.csv", b1_seeds())
    write("review_torus_fit.csv", torus_fit())
