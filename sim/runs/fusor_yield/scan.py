#!/usr/bin/env python3
"""Sensitivity scan for the fusor yield model; writes results.json and prints a markdown table."""
import json, sys, time
import numpy as np
from fusor_yield import run, yield_ns

BASE = dict(V=40e3, p_mTorr=10, a=0.019, b=0.049, T=0.9, mix=(0, 1, 0), birth="lotz")
CASES = [("baseline", {}),
         ("p 5 mTorr", dict(p_mTorr=5)), ("p 20 mTorr", dict(p_mTorr=20)),
         ("b 75 mm", dict(b=0.075)), ("b 100 mm", dict(b=0.100)),
         ("T 0.95", dict(T=0.95)), ("T 0.80", dict(T=0.80)),
         ("slow ions D+", dict(mix=(1, 0, 0))), ("slow ions D3+", dict(mix=(0, 0, 1))),
         ("slow ions 20/30/50 %", dict(mix=(0.2, 0.3, 0.5))),
         ("birth volume", dict(birth="volume")),
         ("V 30 kV", dict(V=30e3)), ("V 44 kV (trip)", dict(V=44e3)),
         ("ds 0.1 mm (resolution)", dict(ds=1e-4)), ("seed 2 (statistics)", dict(seed=2))]
LIT = [  # literature points quoted in fusor/safety.md: (V kV, I mA, p mTorr, measured n/s); other fusors, other geometries
    (34, 30, 2, 1.2e6), (30, 30, 1, 7.2e4), (38, 8, 5.9, 1.25e4)]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
out = []
for name, ch in CASES:
    kw = dict(BASE, N=N, seed=1, ds=2.5e-4, max_steps=60000); kw.update(ch)
    kw["mix"] = np.array(kw["mix"], float)
    t0 = time.time(); r = run(**kw); r["case"] = name; r["wall_s"] = time.time() - t0
    r["yield_15mA_g1.5"] = yield_ns(r["F_per_hit"], 15, 1.5)
    r["yield_band_10-20mA_g1-2"] = [yield_ns(r["F_per_hit"], 10, 2), yield_ns(r["F_per_hit"], 20, 1)]
    out.append(r); print(name, f"{r['yield_15mA_g1.5']:.3g}", f"{r['wall_s']:.0f}s", flush=True)
for V, I, p, meas in LIT:
    kw = dict(BASE, N=N, seed=1, ds=2.5e-4, max_steps=60000, V=V * 1e3, p_mTorr=p); kw["mix"] = np.array(kw["mix"], float)
    r = run(**kw); r["case"] = f"lit {V} kV {I} mA {p} mTorr"; r["measured_n_s"] = meas
    r["yield_g1.5"] = yield_ns(r["F_per_hit"], I, 1.5); r["I_mA"] = I
    out.append(r); print(r["case"], f"{r['yield_g1.5']:.3g} vs {meas:.3g}", flush=True)
json.dump(out, open("results.json", "w"), indent=1)
print("\n| case | fusions / cathode ion | yield n/s, 15 mA, gamma 1.5 | band 10-20 mA, gamma 1-2 | fusion by fast neutrals |")
print("|---|---|---|---|---|")
for r in out:
    if "measured_n_s" in r:
        continue
    lo, hi = r["yield_band_10-20mA_g1-2"]
    print(f"| {r['case']} | {r['F_per_hit']:.3g} | {r['yield_15mA_g1.5']:.3g} | {lo:.2g} - {hi:.2g} | {1 - r['frac_fus_ions']:.0%} |")
print("\n| literature point (other fusors) | model, gamma 1.5, our grid | measured |\n|---|---|---|")
for r in out:
    if "measured_n_s" in r:
        print(f"| {r['case']} | {r['yield_g1.5']:.3g} | {r['measured_n_s']:.3g} |")
