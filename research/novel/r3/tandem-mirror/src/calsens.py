"""Calibration sensitivity (added in attempt 6 after REVIEW.md issue 6).
Each plug channel and the two central-cell closing factors were calibrated once to MINIMARS (bench.py): hot, warm, nb, trap,
ax (C_ax, axial confinement) and x_al (fraction of alpha power that leaves to the wall). The model therefore measures change
relative to MINIMARS. This script perturbs one factor at a time (hot/warm/nb/trap x0.5 and x2, C_ax x0.7 and x1.4, x_al 0.5
and 0.7 around 0.607) and reports, at the decisive point (25 T, window-edge L_c, B_c 3.16, RB 6.32 and 6.0):
  kappa      the kill ratio (plug power per MW fusion over MINIMARS's 16.55/1237) with the perturbed factor
  kappa_rel  kappa(point) / kappa(MINIMARS geometry) with the same perturbed factor, i.e. what the kill ratio would be if the
             factor were re-fitted to MINIMARS: the part of the verdict that does not depend on the calibration
  Q_eng, P_net (nominal ledger) with the perturbed factor, unrenormalised.
Writes results/calsens.json."""
import sys, os, json, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
import window as W

MM_GEOM = dict(B_ch=24.0, L_c=90.0, B_c=3.16, a=0.361, RB=6.32)          # MINIMARS (UCID-20559 Table 3-1)
L_E = W.L_edge(25.0, 10.0)
POINTS = {"RB6.32": dict(B_ch=25.0, L_c=L_E, B_c=3.16, RB=6.32), "RB6.0": dict(B_ch=25.0, L_c=L_E, B_c=3.16, RB=6.0)}
PERT = [("base", None, None)]
for k in ("hot", "warm", "nb", "trap"):
    PERT += [(f"{k}x0.5", k, 0.5), (f"{k}x2", k, 2.0)]
PERT += [("axx0.7", "ax", 0.7), ("axx1.4", "ax", 1.4), ("x_al=0.5", "x_al", "0.5"), ("x_al=0.7", "x_al", "0.7")]


def cal_for(k, f):
    c = dict(D.CAL)
    if k is None:
        return c
    c[k] = float(f) if isinstance(f, str) else c[k] * f
    return c


def job(args):
    tag, pname, kw = args
    _, k, f = next(p for p in PERT if p[0] == tag)
    t = time.time()
    try:
        ph = D.physics(cal=cal_for(k, f), **kw)
    except Exception as e:          # noqa: BLE001
        ph = dict(ok=False, why=repr(e))
    if not ph.get("ok"):
        return tag, pname, dict(ok=False, why=ph.get("why"))
    led = D.ledger(ph)
    return tag, pname, dict(ok=True, valid=bool(ph["beta_ok"] and ph["conv"] < 0.05), P_fus=round(ph["P_fus"], 1),
                            kappa=round(ph["kill_ratio"], 4), Q_eng=round(led["Q_eng"], 4), P_net=round(led["P_net"], 1),
                            wall=round(ph["wall_MW_m2"], 2), t_s=round(time.time() - t, 1))


def main(nproc=4):
    jobs = [(t, p, kw) for t, _, _ in PERT for p, kw in [("MINIMARS", MM_GEOM)] + list(POINTS.items())]
    with Pool(min(nproc, 4)) as pool:
        res = pool.map(job, jobs, chunksize=1)
    R = {}
    for tag, p, r in res:
        R.setdefault(tag, {})[p] = r
    for tag, d in R.items():
        m = d["MINIMARS"]
        for p in POINTS:
            if d[p].get("ok") and m.get("ok"):
                d[p]["kappa_rel"] = round(d[p]["kappa"] / m["kappa"], 4)
    rng = {}
    for p in POINTS:
        for q in ("kappa", "kappa_rel", "Q_eng"):
            v = [d[p][q] for d in R.values() if d[p].get("ok") and q in d[p]]
            rng[f"{p}_{q}"] = [min(v), max(v)] if v else None
    out = dict(cal=D.CAL, perturbations=[dict(tag=t, factor=k, value=f) for t, k, f in PERT], L_c_edge=L_E, points=POINTS,
               results=R, ranges=rng,
               kill_crossed_rel_RB6p0=[t for t, d in R.items() if d["RB6.0"].get("kappa_rel", 0) > 2.0],
               kill_crossed_rel_RB6p32=[t for t, d in R.items() if d["RB6.32"].get("kappa_rel", 0) > 2.0])
    json.dump(out, open(os.path.join(D.RES, "calsens.json"), "w"), indent=1)
    for t, d in R.items():
        print(t, {p: (d[p].get("kappa"), d[p].get("kappa_rel"), d[p].get("Q_eng")) for p in d})
    print(json.dumps(rng))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)
