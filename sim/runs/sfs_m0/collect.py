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
    print(f"\nI_B {r['I_B']/1e3:g} kA, Vs {r['Vs']:g}, seed {runs[-1]['seed']}, a/dr {r['a']/r['dr']:g}: "
          f"radius drift {100*r['drift']['a_mean_max']:.1f} %, core density {100*r['drift']['n_core_max']:.1f} %\n")
    print("| m | ka | hybrid γ t_A | r² | fit | amplitude start → max | MHD γ=5/3 | MHD γ=1 |\n|---|---|---|---|---|---|---|---|")
    for d in modes:
        print(f"| {d['m']}{'' if d['seeded'] else ' (noise)'} | {d['ka']:.2f} | {d['gamma_tA']:.3f} | {d['r2']:.2f} | "
              f"{'resolved' if d['resolved'] else 'not resolved'} | {d['A_start']:.1e} → {d['A_max']:.1e} | "
              f"{d['mhd_g53']:.3f} | {d['mhd_g1']:.3f} |")
json.dump(runs, open("results.json", "w"), separators=(",", ":"))
