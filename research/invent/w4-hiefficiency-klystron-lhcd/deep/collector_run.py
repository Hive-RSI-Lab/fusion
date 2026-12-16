"""Couple the 1-D klystron spent beam to the 2-D collector solver: total tube efficiency at the run point.

Input: deep/results_kly.json (optimised designs), deep/scan_kly.json (drive scans, N = 64 disks).
For the best design at each perveance:
  * run points: saturation (max eta_out over the drive scan), 0.5 and 1.0 dB OUTPUT back-off (drive
    reduced until P_out = 10^-0.05 / 10^-0.1 of P_sat, linear interpolation between the two bracketing
    scan points), and 1 / 2 dB DRIVE back-off from the saturating drive.
  * spent-beam rays: 64 disks x 6 radii (equal-current rings).  The 1-D code gives one energy per disk;
    the radial spread is put back with the gap-coupling profile: W(r) = V0 + (W_disk - V0) M(r)/<M>,
    M(r) = I0(tau r), tau = w/(v0 gamma0)  (outer electrons couple harder to every gap)  [extrapolated:
    laminar flow, no radial mixing].
  * collector: S = 2, 3, 4 depressed stages.  Ideal bound (perfect energy sorting, deep/collector2d.ideal_bound)
    and 2-D trajectory recovery with self-consistent DC space charge.  Geometry search (random, 10 per
    design and S) over stage plate positions, hole radii and a common scale f on the ideal stage voltages,
    at the 1 dB output back-off point; the constraint is back-streaming <= 0.5 % of the beam current
    (two rays of 384) at every run point from +1 dB overdrive down to 3 dB drive back-off.
  * total tube efficiency  eta_tube = P_out / (P_beam - P_rec)  (collector supplies taken as lossless here;
    the 0.95 power-supply efficiency is applied once to the whole HV input in ledger_deep.py).
Writes deep/collector_results.json.  Run from the repo root (5 workers, ~170 MB each, under 1 GB in total):
  .envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/collector_run.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
from scipy.special import i0

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import collector2d as CL  # noqa: E402
import kly1d as K  # noqa: E402

NPROC = int(os.environ.get("COL_NPROC", "5"))     # ~170 MB per worker at 101 x 501: 5 stay under 1 GB
NRAD = 6
GRID = dict(R=0.05, L=0.25, nr=101, nz=501)      # 0.5 mm cells (grid check in main: 161 x 801)
FBACK_MAX = 0.005
NTRY = int(os.environ.get("COL_NTRY", "10"))
D_MAX = 0.95      # deepest stage kept shallower than the cathode so an undriven beam is collected
#                   (practice described by Kosmahl 1982, Proc. IEEE 70, 1325; margin 0.95 [invented])


def rays(tube, KE_disk, stress=0.0):
    """Per-ray energy, current and entrance radius.  stress: extra +-fraction of the extracted energy
    across the radius (inner -> outer), [invented] sensitivity case."""
    KE_disk = np.asarray(KE_disk, float)
    u = (np.arange(NRAD) + 0.5) / NRAD
    r = tube.b * np.sqrt(u)
    g0 = tube.g0
    tau = tube.w / (tube.v0 * g0)
    M = i0(tau * r)
    M = M / M.mean()
    M = M * (1 + stress * (2 * (np.arange(NRAD) / (NRAD - 1)) - 1))
    W = tube.V0 + (KE_disk[:, None] - tube.V0) * M[None, :]
    W = np.maximum(W, 0.01 * tube.V0)
    I = np.full(W.size, tube.I0 / W.size)
    return W.ravel(), I, np.tile(r, len(KE_disk))


def brillouin(tube):
    """Brillouin field of the beam (non-relativistic form with the gamma of the mass) [standard; e.g.
    Gilmour, Klystrons, TWTs, Magnetrons..., Artech 2011, ch. 9]."""
    return math.sqrt(2 * tube.g0 * CL.ME * tube.I0 / (math.pi * CL.EPS0 * CL.QE * tube.v0)) / tube.b


def run_col(tube, Dv, zfrac, holes, W, I, r, grid=GRID, space_charge=True):
    col = CL.Collector(tube.V0, Dv, a_t=tube.a, R=grid["R"], L=grid["L"], zfrac=zfrac,
                       holes=holes, nr=grid["nr"], nz=grid["nz"])
    res = col.run(W, I, r, B0=1.5 * brillouin(tube), Lb=0.01, z_end_B=0.0, space_charge=space_charge)
    return dict(P_rec=float(res["P_rec"]), f_back=float(res["f_back"]), f_lost=float(res["f_lost"]),
                stage_I=[float(s) for s in res["stage_I_frac"]], dW=float(res["dW_rel_max"]),
                P_spent=float(res["P_spent"]))


def pick_points(sc):
    pts = [p for p in sc["pts"] if p["ok"]]
    pts.sort(key=lambda p: -p["dB"])
    isat = int(np.argmax([p["eta_out"] for p in pts]))
    sat = pts[isat]
    out = dict(sat=dict(kind="point", p=[sat], w=[1.0]))
    for lab, dbo in (("out0.5", 0.5), ("out1.0", 1.0)):
        target = sat["Pout"] * 10 ** (-dbo / 10)
        for j in range(isat, len(pts) - 1):
            a, b = pts[j], pts[j + 1]
            if a["Pout"] >= target > b["Pout"]:
                w = (a["Pout"] - target) / (a["Pout"] - b["Pout"])
                out[lab] = dict(kind="interp", p=[a, b], w=[1 - w, w])
                break
    for lab, dbd in (("drv-1", -1.0), ("drv-2", -2.0), ("drv-3", -3.0), ("drv+1", 1.0)):
        cand = [p for p in pts if abs(p["dB"] - (sat["dB"] + dbd)) < 1e-6]
        if cand:
            out[lab] = dict(kind="point", p=cand, w=[1.0])
    # undriven beam (drive trip): every disk at V0, no RF output
    n = len(sat["KE_eV"])
    dc = dict(dB=-99.0, Pout=0.0, eta_out=0.0, eta_e=0.0, Pwall_sum=0.0, KE_eV=[float(K.Tube(K_uP=sc["K_uP"]).V0)] * n)
    out["dc"] = dict(kind="point", p=[dc], w=[1.0])
    return out


def search_job(args):
    """Random geometry search for one design, S, at the 1 dB output back-off point."""
    d, sc, S, seed = args
    tube = K.Tube(K_uP=d["K_uP"], N=64)
    pts = pick_points(sc)
    rp = pts["out1.0"]
    j = int(np.argmax(rp["w"]))                  # search on the nearer bracketing point
    rp = dict(p=[rp["p"][j]], w=[1.0])
    rng = np.random.default_rng(seed)
    # ideal stage voltages from the mixture of the two bracketing points
    Wl, wl = [], []
    for p, w in zip(rp["p"], rp["w"]):
        W, I, _ = rays(tube, p["KE_eV"])
        Wl.append(W); wl.append(I * w)
    frac_id, D_id = CL.ideal_bound(np.concatenate(Wl), np.concatenate(wl), S, tube.V0)
    tries = []
    for t in range(NTRY):
        if t == 0:
            f, zf, ho = 0.92, list(np.linspace(0.35, 1.0, S)), [0.45 * GRID["R"]] * (S - 1)
        else:
            f = rng.uniform(0.80, 1.0)
            zf = sorted(rng.uniform(0.12, 0.92, S - 1)) + [1.0]
            ho = list(rng.uniform(0.15, 0.75, S - 1) * GRID["R"])
        Dv = [min(f * x, D_MAX - 0.02 * (S - 1 - k)) for k, x in enumerate(D_id)]
        P_rec, fb = 0.0, 0.0
        for p, w in zip(rp["p"], rp["w"]):
            W, I, r = rays(tube, p["KE_eV"])
            res = run_col(tube, Dv, zf, ho, W, I, r)
            P_rec += w * res["P_rec"]
            fb = max(fb, res["f_back"])
        tries.append(dict(f=f, zfrac=list(map(float, zf)), holes=list(map(float, ho)), D=list(map(float, Dv)),
                          P_rec=P_rec, f_back=fb))
    return dict(K_uP=d["K_uP"], n=d["n"], S=S, ideal_frac=frac_id, D_ideal=list(map(float, D_id)), tries=tries)


def eval_job(args):
    """Evaluate one fixed collector (geometry + voltages) at every run point of one design."""
    d, sc, S, cfg, grid, stress, labels = args
    tube = K.Tube(K_uP=d["K_uP"], N=64)
    pts = pick_points(sc)
    out = {}
    for lab, rp in pts.items():
        if labels is not None and lab not in labels:
            continue
        acc = dict(P_rec=0.0, f_back=0.0, f_lost=0.0, Pout=0.0, P_beam=tube.P_beam, eta_out=0.0, eta_e=0.0,
                   Pwall=0.0, dW=0.0, ideal=0.0, dB=0.0)
        for p, w in zip(rp["p"], rp["w"]):
            W, I, r = rays(tube, p["KE_eV"], stress)
            res = run_col(tube, cfg["D"], cfg["zfrac"], cfg["holes"], W, I, r, grid)
            fid, _ = CL.ideal_bound(W, I, S, tube.V0)
            acc["P_rec"] += w * res["P_rec"]
            acc["f_back"] = max(acc["f_back"], res["f_back"])
            acc["f_lost"] = max(acc["f_lost"], res["f_lost"])
            acc["dW"] = max(acc["dW"], res["dW"])
            acc["ideal"] += w * fid * tube.I0 * tube.V0
            for k in ("Pout", "eta_out", "eta_e", "dB"):
                acc[k] += w * p[k]
            acc["Pwall"] += w * p["Pwall_sum"]
        acc["eta_tube"] = acc["Pout"] / (tube.P_beam - acc["P_rec"])
        acc["eta_tube_ideal"] = acc["Pout"] / (tube.P_beam - acc["ideal"])
        acc["rec_frac_spent"] = acc["P_rec"] / (tube.P_beam - acc["Pout"] - acc["Pwall"])
        out[lab] = acc
    return dict(K_uP=d["K_uP"], n=d["n"], S=S, grid=grid, stress=stress, cfg=cfg, pts=out)


def main():
    des = json.load(open(os.path.join(HERE, "results_kly.json")))
    scs = json.load(open(os.path.join(HERE, "scan_kly.json")))
    key = lambda o: (o["K_uP"], o["n"])
    scd = {key(s): s for s in scs}
    # best n per perveance, judged by eta_out at the 1 dB output back-off point
    best = {}
    for d in des:
        sc = scd[key(d)]
        pts = pick_points(sc)
        if "out1.0" not in pts:
            continue
        rp = pts["out1.0"]
        eta = sum(w * p["eta_out"] for p, w in zip(rp["p"], rp["w"]))
        if d["K_uP"] not in best or eta > best[d["K_uP"]][0]:
            best[d["K_uP"]] = (eta, d)
    sel = [v[1] for v in best.values()]
    print("designs:", [(d["K_uP"], d["n"], round(best[d["K_uP"]][0], 4)) for d in sel])
    t0 = time.time()
    jobs = [(d, scd[key(d)], S, 100 * i + S) for i, d in enumerate(sel) for S in (2, 3, 4)]
    with Pool(min(NPROC, len(jobs))) as pool:
        srch = pool.map(search_job, jobs, chunksize=1)
    print(f"search {time.time()-t0:.0f} s")
    # candidate: best try per (design, S) by P_rec with run-point back-streaming <= FBACK_MAX
    ev_jobs = []
    for s in srch:
        ok = sorted([t for t in s["tries"] if t["f_back"] <= FBACK_MAX], key=lambda t: -t["P_rec"])[:1]
        if not ok:                                # none meets the limit: keep the least back-streaming try
            ok = sorted(s["tries"], key=lambda t: t["f_back"])[:1]
        d = next(dd for dd in sel if key(dd) == (s["K_uP"], s["n"]))
        for t in ok:
            ev_jobs.append((d, scd[key(d)], s["S"], t, GRID, 0.0, None))
    t1 = time.time()
    with Pool(NPROC) as pool:
        ev = pool.map(eval_job, ev_jobs, chunksize=1)
    print(f"eval {time.time()-t1:.0f} s")
    # choose per (design, S) the candidate with the highest run-point eta_tube whose back-streaming is
    # within FBACK_MAX at every run point
    chosen = {}
    for e in ev:
        fbm = max(p["f_back"] for p in e["pts"].values())
        e["f_back_all"] = fbm
        k = (e["K_uP"], e["n"], e["S"])
        if fbm <= FBACK_MAX and (k not in chosen or e["pts"]["out1.0"]["eta_tube"]
                                 > chosen[k]["pts"]["out1.0"]["eta_tube"]):
            chosen[k] = e
    # (design, S) with no candidate inside FBACK_MAX at every point: keep the least back-streaming one,
    # flagged, so the table shows it rather than silently dropping it
    for e in ev:
        k = (e["K_uP"], e["n"], e["S"])
        e["within_limit"] = e["f_back_all"] <= FBACK_MAX
        if k not in chosen or (not chosen[k]["within_limit"] and e["f_back_all"] < chosen[k]["f_back_all"]):
            if k not in chosen or not chosen[k]["within_limit"]:
                chosen[k] = e
    # grid check and radial-spread stress case on each chosen collector
    t2 = time.time()
    fine = dict(R=0.05, L=0.25, nr=161, nz=801)
    chk_jobs = []
    top = sorted(chosen, key=lambda k: (not chosen[k]["within_limit"], -chosen[k]["pts"]["out1.0"]["eta_tube"]))
    for k in top:
        e = chosen[k]
        d = next(dd for dd in sel if key(dd) == (k[0], k[1]))
        chk_jobs.append((d, scd[key(d)], k[2], e["cfg"], GRID, 0.10, ("out1.0",)))
    for k in top[:3]:
        e = chosen[k]
        d = next(dd for dd in sel if key(dd) == (k[0], k[1]))
        chk_jobs.append((d, scd[key(d)], k[2], e["cfg"], fine, 0.0, ("out1.0", "sat")))
    with Pool(min(NPROC, 3)) as pool:          # the fine grid needs ~2x the memory per worker (325 MB)
        chk = pool.map(eval_job, chk_jobs, chunksize=1)
    print(f"checks {time.time()-t2:.0f} s")
    json.dump(dict(search=srch, eval=ev, chosen=[chosen[k] for k in sorted(chosen)], checks=chk),
              open(os.path.join(HERE, "collector_results.json"), "w"), indent=1)
    for k in sorted(chosen):
        e = chosen[k]
        c = e["pts"]
        print(f"K={k[0]} n={k[1]} S={k[2]} ok={e['within_limit']}: " + "  ".join(
            f"{lab}: eta_out {c[lab]['eta_out']:.3f} eta_tube {c[lab]['eta_tube']:.3f} (ideal "
            f"{c[lab]['eta_tube_ideal']:.3f}) back {c[lab]['f_back']:.3f}" for lab in ("sat", "out1.0", "drv-2")))


if __name__ == "__main__":
    main()
