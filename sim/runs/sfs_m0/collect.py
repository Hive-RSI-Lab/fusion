#!/usr/bin/env python3
"""Collect sfs_m0.py result files into results.json and print the hybrid-PIC against ideal-MHD table.

    ../../../.envs/warpx/bin/python collect.py RUN1.json RUN2.json ... > table.md

The MHD rates come from linear_m0.py with the same wall radius, background density and shear as each run.
The time series kept are the mean radius and the mode amplitudes m = 1..8, rounded to 4 digits.
"""
import functools, json, sys
import numpy as np
import linear_m0

M = range(1, 9)


@functools.lru_cache(None)
def mhd(ka, R, fbg, Vs, g):
    return linear_m0.growth(ka, N=240, R=R, fbg=fbg, Vs=Vs, g=g)[0]


def sig(v, n=4):
    return [float(f"{x:.{n}g}") for x in v]


runs = []
for p in sys.argv[1:]:
    r = json.load(open(p))
    R = r["nr"] * r["dr"] / r["a"]
    modes = []
    for f in r["fits"]:
        if f["m"] not in M:
            continue
        modes.append(dict({k: f[k] for k in ("m", "ka", "gamma_tA", "r2", "efolds", "A_start", "A_max",
                                             "seeded", "resolved")},
                          mhd_g53=mhd(f["ka"], R, r["nbg_rel"], r["Vs"], 5 / 3),
                          mhd_g1=mhd(f["ka"], R, r["nbg_rel"], r["Vs"], 1.0)))
    keep = ("I_B", "a", "T_eV", "nbg_rel", "Vs", "tA", "a_rho_i", "nr", "nz", "ppc", "dt", "substeps", "nsteps",
            "eps", "wall_s", "limits", "note")
    runs.append(dict({k: r[k] for k in keep}, seed=r.get("seed", 1), wall_radius_a=R, drift=r["drift"], modes=modes,
                     t=sig(np.array(r["t"])), a_mean=sig(r["a_mean"]), A_m={str(m): sig(r["A_m"][str(m)]) for m in M}))
    print(f"\nI_B {r['I_B']/1e3:g} kA, Vs {r['Vs']:g}, seed {runs[-1]['seed']}, a/dr {r['a']/r['dr']:g}, "
          f"{r['nsteps']*r['dt']/r['tA']:.0f} t_A: "
          f"radius drift {100*r['drift']['a_mean_max']:.1f} %, core density {100*r['drift']['n_core_max']:.1f} %\n")
    print("| m | ka | hybrid γ t_A | r² | fit | amplitude start → max | MHD γ=5/3 | MHD γ=1 |\n|---|---|---|---|---|---|---|---|")
    for d in modes:
        print(f"| {d['m']}{'' if d['seeded'] else ' (noise)'} | {d['ka']:.2f} | {d['gamma_tA']:.3f} | {d['r2']:.2f} | "
              f"{'resolved' if d['resolved'] else 'not resolved'} | {d['A_start']:.1e} → {d['A_max']:.1e} | "
              f"{d['mhd_g53']:.3f} | {d['mhd_g1']:.3f} |")
# Across seeds: each run listed, no averaging (two or three seeds give a range, not a spread)
groups = {}
for r in runs:
    groups.setdefault((r["I_B"], r["Vs"]), []).append(r)
T_CMP = min(r["t"][-1] for r in runs)  # one run (blow-up) is shorter: compare all runs up to its end too
print(f"\n| I_B | Vs | seeds | largest m=1 amplitude, per seed | same, up to {T_CMP:.0f} t_A "
      "| largest seeded amplitude (m 1-4), per seed | radius drift, per seed | runs with m=1 resolved |"
      "\n|---|---|---|---|---|---|---|---|")
for (I, Vs), rs in sorted(groups.items()):
    rs = sorted(rs, key=lambda r: r["seed"])
    seeds = " / ".join(str(r["seed"]) + ("" if abs(r["nsteps"] * r["dt"] / r["tA"] - 15) < 0.5 else
                                         " (%.0f t_A)" % (r["nsteps"] * r["dt"] / r["tA"])) for r in rs)
    m1 = [next(d for d in r["modes"] if d["m"] == 1) for r in rs]
    a1 = " / ".join("%.3f" % d["A_max"] for d in m1)
    a1c = " / ".join("%.3f" % max(A for t, A in zip(r["t"], r["A_m"]["1"]) if t <= T_CMP + 1e-3) for r in rs)
    a14 = " / ".join("%.3f" % max(d["A_max"] for d in r["modes"] if d["seeded"]) for r in rs)
    dr = " / ".join("%.1f %%" % (100 * r["drift"]["a_mean_max"]) for r in rs)
    print(f"| {I/1e3:g} kA | {Vs:g} | {seeds} | {a1} | {a1c} | {a14} | {dr} | {sum(d['resolved'] for d in m1)} of {len(rs)} |")
json.dump(runs, open("results.json", "w"), separators=(",", ":"))
