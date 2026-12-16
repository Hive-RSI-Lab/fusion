"""Optimise and scan 8 GHz, 0.8 MW-beam (0.5 MW RF) CW klystron designs with the 1-D disk code.

Stage A (optimise): for each perveance K in {0.2..0.6} uA/V^1.5 and n in {6, 8, 10} cavities, maximise
  eta_out = P_RF,out / P_beam at the saturating drive (P_in is a free variable, so the optimum sits at
  the top of the P_out(P_in) curve).  Bounded Powell from two stagger-tuned starts on a coarse grid, then a
  polish on the validated grid, N = 32 disks.
  Penalties: any reflected disk (fail), spent energy below KEMIN * V0, gap field above the Kilpatrick
  field.
Stage B (scan): for each optimised design, drive scan from +1 dB to -6 dB around the optimiser's P_in in
  0.25 dB steps (N = 64): eta_e, eta_out, wall losses, spent-beam energies.  The 0-2 dB drive back-off
  points and the drive giving 0.5 and 1.0 dB output back-off are picked from it.
Results go to deep/results_kly.json (designs) and deep/scan_kly.json (scans).

Each (K, n) job runs A then B and saves deep/parts/K*_n*.json at once (a rerun resumes).
Run from the repo root (15 worker processes, under 1 GB in total; 1149 s wall measured on a loaded 20-core host):
  .envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/scan_kly.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import designs as D  # noqa: E402
import kly1d as K  # noqa: E402

KEMIN = 0.02            # minimum spent-beam energy / V0 allowed [invented design margin]
E_KP_8GHZ = 74e6         # Kilpatrick field at 8 GHz, V/m (computed in deep.md from Kilpatrick 1957)
MAXFEV = int(os.environ.get("KLY_MAXFEV", "1000"))
NPROC = int(os.environ.get("KLY_NPROC", "15"))      # one wave; ~50 MB per worker, under 1 GB in total


def objective(x, tube, n, h2=None):
    cavs, drifts, Pin = D.unpack(tube, x, n, h2)
    try:
        r = K.simulate(tube, cavs, drifts, Pin)
    except Exception:
        return 1.0
    if not r["ok"]:
        return 0.5
    pen = 0.0
    if r["minKE_over_V0"] < KEMIN:
        pen += 5 * (KEMIN - r["minKE_over_V0"])
    Emax = max(abs(v) for v in r["V"]) / tube.d
    if Emax > E_KP_8GHZ:
        pen += 0.5 * (Emax / E_KP_8GHZ - 1)
    return -r["eta_out"] + pen


def optimise(args):
    KuP, n, h2, seed = args
    t0 = time.time()
    tube = K.Tube(K_uP=KuP, N=32, gap_win=6, gap_nd=8, dz_frac=80)     # coarse grid for the search
    bnd = D.bounds(tube, n)
    best = None
    rng = np.random.default_rng(seed)
    starts = []
    for ell in (0.10, 0.14):
        x = D.x_default(tube, n)
        x[n + 2:] = np.clip(ell, bnd[n + 2][0], bnd[n + 2][1])
        # pick the drive with the best efficiency for this start
        xs = []
        for lp in np.arange(-3.0, 2.51, 0.5):
            x[0] = lp
            xs.append((objective(x, tube, n, h2), lp))
        x[0] = min(xs)[1]
        starts.append(x.copy())
    for x0 in starts:
        res = minimize(objective, x0, args=(tube, n, h2), method="Powell", bounds=bnd,
                       options=dict(maxfev=MAXFEV // len(starts), xtol=1e-3, ftol=1e-5))
        if best is None or res.fun < best.fun:
            best = res
    # polish on the standard grid (validated settings) with a second Powell pass
    tube = K.Tube(K_uP=KuP, N=32)
    f0 = objective(best.x, tube, n, h2)
    res = minimize(objective, best.x, args=(tube, n, h2), method="Powell", bounds=bnd,
                   options=dict(maxfev=MAXFEV // 5, xtol=1e-4, ftol=1e-6))
    if res.fun < f0:
        best = res
    else:
        best.fun = f0
    return dict(K_uP=KuP, n=n, h2=h2, x=list(map(float, best.x)), f=float(best.fun),
                eta_opt=float(-best.fun), secs=time.time() - t0, V0=tube.V0, I0=tube.I0,
                lam_q=tube.lam_q, a=tube.a, b=tube.b, d=tube.d)


def run_point(tube, x, n, h2, dB):
    xx = np.array(x, float)
    xx[0] += dB / 10.0
    cavs, drifts, Pin = D.unpack(tube, xx, n, h2)
    r = K.simulate(tube, cavs, drifts, Pin)
    if not r["ok"]:
        return dict(dB=dB, ok=False, why=r["why"])
    return dict(dB=dB, ok=True, Pin=Pin, Pout=r["Pout"], eta_e=r["eta_e"], eta_out=r["eta_out"],
                Pwall=r["Pwall"], Pwall_sum=sum(r["Pwall"]), V_over_V0=[abs(v) / tube.V0 for v in r["V"]],
                minKE=r["minKE_over_V0"], dE=r["dE_balance"],
                KE_eV=list(map(float, r["KE_eV"])), Emax_MVm=max(abs(v) for v in r["V"]) / tube.d / 1e6)


def scan(args):
    d, N, Q0 = args
    tube = K.Tube(K_uP=d["K_uP"], N=N, Q0=Q0)
    pts = [run_point(tube, d["x"], d["n"], d["h2"], dB) for dB in np.arange(1.0, -6.01, -0.25)]
    return dict(K_uP=d["K_uP"], n=d["n"], h2=d["h2"], N=N, Q0=Q0, pts=pts)


PARTS = os.environ.get("KLY_PARTS", os.path.join(HERE, "parts"))


def job(args):
    """Optimise one (K, n) and scan its drive at once; the result is saved as soon as it is done, so a
    stopped run keeps its finished designs (rerun resumes)."""
    KuP, n, h2, seed = args
    fn = os.path.join(PARTS, f"K{KuP}_n{n}.json")
    if os.path.exists(fn):
        return json.load(open(fn))
    d = optimise(args)
    t0 = time.time()
    sc = scan((d, 64, 3500.0))
    sc["secs"] = time.time() - t0
    out = dict(design=d, scan=sc)
    json.dump(out, open(fn + ".tmp", "w"))
    os.replace(fn + ".tmp", fn)
    return out


def main():
    os.makedirs(PARTS, exist_ok=True)
    jobs = [(KuP, n, None, i) for i, (KuP, n) in enumerate(
        (k, n) for k in (0.2, 0.3, 0.4, 0.5, 0.6) for n in (6, 8, 10))]
    t0 = time.time()
    res = []
    with Pool(min(len(jobs), NPROC)) as pool:
        for r in pool.imap_unordered(job, jobs, chunksize=1):
            d = r["design"]
            print(f"{time.time()-t0:.0f} s  K={d['K_uP']} n={d['n']}: eta_out(opt) {d['eta_opt']:.4f}"
                  f"  ({d['secs']:.0f} s)", flush=True)
            res.append(r)
    res.sort(key=lambda r: (r["design"]["K_uP"], r["design"]["n"]))
    json.dump([r["design"] for r in res], open(os.path.join(HERE, "results_kly.json"), "w"), indent=1)
    json.dump([r["scan"] for r in res], open(os.path.join(HERE, "scan_kly.json"), "w"))
    print(f"total {time.time()-t0:.0f} s")


if __name__ == "__main__":
    main()
