#!/usr/bin/env python3
"""AthenaK MHD linear-wave convergence (Stone et al. 2008, ApJS 178, 137, sect. 8.2).

An oblique 3-D small-amplitude (1e-6) eigenmode of each MHD family is advected one wave period on a
2:1:1 periodic grid; AthenaK writes the RMS L1 error against the initial state. The finite-volume
scheme is second-order, so the error should fall as N^-2. The check is the least-squares slope of
log(error) vs log(N) over the three finest grids, for the fast, Alfven, slow and entropy waves, under
two schemes:

  ppmx + rk3 (extremum-preserving PPM): the clean test. The limiter leaves smooth extrema alone, so
      the order should be 2; it must be >= 1.8. This threshold was set before the run.
  plm + rk2 (van Leer harmonic slope limiter on primitives): AthenaK's default scheme. The limiter
      zeroes the slope at every extremum of the sine wave, a known loss of order there, so the
      measured order sits below 2 (pairwise 1.4-1.9 in a first run). Its threshold, 1.5 (well above
      first order), was set AFTER seeing that run, and is labelled so in the result.
  wenoz + rk3: added AFTER ppmx failed on the slow wave (below); threshold 1.8, labelled post.

Known result (2026-12-14, this build): ppmx (and ppm4) do NOT converge on the oblique slow wave;
the RMS error stays near 0.02-0.1 x amp from nx1 = 32 to 128 and rises at 128. The error scales
linearly with amp (1e-6 vs 1e-4 tested), so it is a property of the PPM reconstruction on this
mode, not roundoff. wenoz converges at order 2.0 on the same wave and plm at ~1.5-2. AthenaK
ships no Newtonian MHD linear-wave regression test, so nothing upstream catches this. The ppmx
slow-wave check is kept and reported as FAIL; service runs should use plm or wenoz for MHD.

The entropy wave needs a background flow to move (its speed is vx); with vx0 = 0 AthenaK sets
tlim = infinity. As in Stone et al. it is run with vx0 = 1 along the wave vector.
"""
import argparse, math, os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(HERE, "..", "lib")))
import simlab

ap = argparse.ArgumentParser()
ap.add_argument("--nx", default="16,32,64,128", help="nx1 values (nx2 = nx3 = nx1/2)")
ap.add_argument("--waves", default="0,1,2,3", help="wave_flag: 0 fast, 1 Alfven, 2 slow, 3 entropy")
ap.add_argument("--schemes", default="ppmx:rk3:1.8:pre,plm:rk2:1.5:post,wenoz:rk3:1.8:post",
                help="recon:integrator:min_order:(pre|post = threshold set before/after seeing data)")
ap.add_argument("--rsolver", default="hlld")
ap.add_argument("--out", default="result.json")
a = ap.parse_args()

NAMES = {0: "fast", 1: "Alfven", 2: "slow", 3: "entropy", 4: "slow (right)", 5: "Alfven (right)", 6: "fast (right)"}
deck = os.path.join(HERE, "athenak", "linear_wave_mhd.athinput")
work = os.path.abspath(os.path.dirname(a.out) or ".")
nxs = [int(x) for x in a.nx.split(",")]
rows, checks, wall = {}, [], 0.0
for sch in a.schemes.split(","):
    recon, integ, min_order, when = sch.split(":")
    min_order = float(min_order)
    ng = 2 if recon == "plm" else 3
    for w in (int(x) for x in a.waves.split(",")):
        d = os.path.join(work, f"linwave_{recon}_w{w}")
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        for n in nxs:
            ov = {"mesh/nx1": n, "mesh/nx2": n // 2, "mesh/nx3": n // 2, "mesh/nghost": ng,
                  "meshblock/nx1": n, "meshblock/nx2": n // 2, "meshblock/nx3": n // 2,
                  "problem/wave_flag": w, "mhd/rsolver": a.rsolver,
                  "mhd/reconstruct": recon, "time/integrator": integ}
            if w == 3:   # entropy mode is advected by the flow; vx0 = 1 (Stone et al. 2008)
                ov["problem/vx0"] = 1.0
            wall += simlab.run_athena(deck, ov, d, log=os.path.join(d, "athena.log"))
        e = np.loadtxt(os.path.join(d, "LinWave-errs.dat"), ndmin=2)
        err = e[:, 4]
        order = [math.log(err[i] / err[i + 1]) / math.log(nxs[i + 1] / nxs[i]) for i in range(len(nxs) - 1)]
        k = min(3, len(nxs))
        slope = float(-np.polyfit(np.log(nxs[-k:]), np.log(err[-k:]), 1)[0])
        rows[f"{recon}/{integ} {NAMES[w]}"] = dict(nx=nxs, rms_l1=err.tolist(), order_pairs=order, order_fit=slope)
        c = simlab.check(f"{recon}+{integ} {NAMES[w]} wave: order (fit, nx1 {nxs[-k]}-{nxs[-1]}) >= {min_order}"
                         + ("" if when == "pre" else " [threshold set after first look]"),
                         slope, 2.0, abs_tol=2.0 - min_order)
        c["passed"] = bool(slope >= min_order)
        checks.append(c)
        print(recon, NAMES[w], ["%.3e" % x for x in err], ["%.2f" % x for x in order], "fit %.2f" % slope, flush=True)

simlab.write_result(a.out, dict(test="mhd_linear_wave", code="AthenaK", rsolver=a.rsolver, amp=1e-6,
                                schemes=a.schemes, waves=rows, checks=checks,
                                passed=all(c["passed"] for c in checks), wall_s=wall,
                                note="second-order scheme; ppmx threshold pre-declared, plm and wenoz thresholds set after a first look; ppmx/ppm4 known not to converge on the slow wave (see module doc)"))
for c in checks:
    print(("PASS " if c["passed"] else "FAIL ") + c["name"], round(c["measured"], 3))
sys.exit(0 if all(c["passed"] for c in checks) else 1)
