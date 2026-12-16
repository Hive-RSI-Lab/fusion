"""Benchmark report for the two own codes (jet3d, lh17) against published results.
Reads results/bench_sam.json, results/bench_yates.json, results/bench_lh17.json (any may be missing)
and writes results/bench_jet3d.json.  usage: bench_report.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results")
def load(n):
    f = os.path.join(RES, n + ".json")
    return json.load(open(f)) if os.path.exists(f) else None

out = {}
# --- Samulyak et al. 2015 (arXiv 1512.01518): 90 Ar jets, 100 km/s, M60, Rw 137.2 cm.
# Published: stagnation pressure of the 1-D uniform liner / 90-jet 3-D liner, self-implosion (no target) "about 50";
# with target, average target pressure 6.3e6 bar (1-D) vs 7.5e4 bar (90 jets), "almost 80".
PUB_SAM = dict(ratio_no_target=50.0, ratio_with_target=6.3e6 / 7.5e4)
s = load("bench_sam")
if s:
    u = s.get("uniform1d", {}).get("Ppk_rs_Mbar")
    r = dict(published=PUB_SAM, P_uniform1d_Mbar=u, cases={})
    for k, v in s.items():
        if k == "uniform1d": continue
        p = v.get("Ppk_rs_Mbar")
        r["cases"][k] = dict(Ppk_rs_Mbar=p, ratio_uniform_over_jets=(u / p if (u and p) else None), error=v.get("error"))
    rr = [c["ratio_uniform_over_jets"] for c in r["cases"].values() if c["ratio_uniform_over_jets"]]
    r["model_ratio_range"] = [min(rr), max(rr)] if rr else None
    r["reading"] = ("jet3d degrades the stagnation pressure of a jet-formed liner far less than FronTier (ratio well below 50): "
                    "the own code is optimistic about jet merging, so asymmetries it reports are lower bounds") if rr and max(rr) < 10 else \
                   ("jet3d ratio within a factor 3 of the published 50" if rr and 50 / 3 <= max(rr) <= 150 else "see numbers")
    out["samulyak2015"] = r
else:
    out["samulyak2015"] = dict(published=PUB_SAM, status="pending: results/bench_sam.json not yet made")

# --- Yates et al. 2020 (arXiv 2002.03006) Table I: three-jet merging, max/min line-integrated density across the
# merged jet. Ar 4.2 +- 1.1 (max 6.4); Xe 6.6 +- 3.1 (max 13.6); shockless two-jet merging < 2.
PUB_Y = dict(Ar=dict(mean=4.2, sd=1.1, max=6.4), Xe=dict(mean=6.6, sd=3.1, max=13.6), N=dict(mean=2.9, sd=0.8, max=4.6), Kr=dict(mean=6.1, sd=1.4, max=8.9))
y = load("bench_yates")
if y:
    r = dict(published=PUB_Y, cases={k: dict(jump_mass=v.get("jump_mass"), error=v.get("error")) for k, v in y.items()})
    ar = [v["jump_mass"] for k, v in y.items() if k.startswith("Ar") and v.get("jump_mass")]
    xe = [v["jump_mass"] for k, v in y.items() if k.startswith("Xe") and v.get("jump_mass")]
    r["Ar_model_range"] = [min(ar), max(ar)] if ar else None
    r["Xe_model_range"] = [min(xe), max(xe)] if xe else None
    if ar:
        lo, hi = PUB_Y["Ar"]["mean"] - 2 * PUB_Y["Ar"]["sd"], PUB_Y["Ar"]["mean"] + 2 * PUB_Y["Ar"]["sd"]
        r["Ar_within_2sd"] = [lo <= a <= hi for a in ar]
    out["yates2020"] = r
else:
    out["yates2020"] = dict(published=PUB_Y, status="pending: results/bench_yates.json not yet made")

# --- LH17 (arXiv 1612.07368) Table II/III gains vs own 1-D lh17 model
b = load("bench_lh17")
out["lh17"] = b if b else dict(status="pending")
json.dump(out, open(os.path.join(RES, "bench_jet3d.json"), "w"), indent=1)
for k, v in out.items():
    print(k, {a: v[a] for a in v if a in ("model_ratio_range", "Ar_model_range", "Xe_model_range", "status", "reading")})
