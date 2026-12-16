"""Full search of the < 100 m window (added in attempt 6 after REVIEW.md issues 1, 2, 4, 5).
The first scan (scan.py) took the barrier-depth minimum at one point only and its L_c grid jumped from 60 to 75 m, so the
95-110 m range was never evaluated. Kappa (plug power per MW of fusion, relative to MINIMARS) falls about as 1/L_c, so the
window edge matters. This script, per choke group, searches L_c in {45, 55, window edge} x B_c (9 values) x barrier depth
RB = phi_b/T_e (9 values) at classical plug losses (F 1, k_perp 0), with the wall-load cap D.WALL_MAX (3.3 MW/m^2) and the
5.0 MW/m^2 sensitivity, then runs the adverse plasma (F 2, k_perp 0.5, same RB, house loads held) at the decisive points,
and the ECRH-coupling thresholds (f_ec for Q_eng 1 and 1.5) from the ledger.
Usage: python window.py [nproc] [budget_s]; caches every point in results/window_cache.json, exits 3 when the budget runs
out so it can be repeated in short queue slots. Writes results/window.json and results/window_points.csv."""
import sys, os, json, math, csv, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
from scipy.optimize import brentq

L_MAX = 100.0
GROUPS = [(25.0, 10.0), (20.0, 10.0), (17.0, 10.0), (20.0, 20.0 / 2.4), (17.0, 17.0 / 2.4)]   # (B_ch, R_mb0 = B_ch/B_b)
B_CS = [2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.16, 3.3, 3.5]
RBS = [5.5, 5.7, 5.8, 5.9, 6.0, 6.1, 6.2, 6.32, 7.0]     # GAMMA-10 measured 5-6 [M]; MINIMARS 6.32 [X]
ADV = dict(F=2.0, k_perp=0.5)
ADV_LED = dict(eta_heat=0.40, cryo_x=2.0, eta_dc=0.5)
KILL, PROM_Q = 2.0, 1.5
F_EC_MEAS = (0.37, 0.54)       # TMX-U UCRL-89286 Table III: hot-electron storage + losses over incident ECRH (lower bound)

CACHE_F = os.path.join(D.RES, "window_cache.json")
CACHE = json.load(open(CACHE_F)) if os.path.exists(CACHE_F) else {}
_CAL = json.dumps(D.CAL, sort_keys=True)
if CACHE.get("_cal", _CAL) != _CAL:
    CACHE = {}
CACHE["_cal"] = _CAL
DEADLINE = [float("inf")]


class OutOfTime(Exception):
    pass


def L_p(B_ch, R_mb0):
    return float(min(max(8.0 * 2.4 / (B_ch / R_mb0), 6.0), 16.0))


def L_edge(B_ch, R_mb0):
    """longest central cell with L_tot < 100 m (L_tot = L_c + 2 (L_p + 10), design.lengths), 0.04 m inside the edge"""
    return round(L_MAX - 2 * (L_p(B_ch, R_mb0) + 10.0) - 0.04, 2)


def ck(kw):
    return json.dumps({k: round(float(v), 6) for k, v in sorted(kw.items())})


def save_cache():
    tmp = CACHE_F + ".tmp"
    json.dump(CACHE, open(tmp, "w"), default=float); os.replace(tmp, CACHE_F)


def _run(kw):
    t = time.time()
    try:
        ph = D.physics(**kw)
    except Exception as e:          # noqa: BLE001
        ph = dict(ok=False, why=f"{type(e).__name__}: {e}")
    ph.update({k: v for k, v in kw.items() if k not in ph})
    ph["t_s"] = time.time() - t
    return kw, {k: (float(v) if hasattr(v, "dtype") or isinstance(v, bool) else v) for k, v in ph.items()}


def pmap(pool, jobs):
    todo = [j for j in jobs if ck(j) not in CACHE]
    try:
        for kw, r in pool.imap_unordered(_run, todo, chunksize=2):
            CACHE[ck(kw)] = r
            if time.time() > DEADLINE[0]:
                raise OutOfTime()
    finally:
        save_cache()
    return [CACHE[ck(j)] for j in jobs]


def valid(ph, wall_max):
    return bool(ph.get("ok") and ph.get("beta_ok", True) and ph.get("conv", 0) < 0.05 and ph.get("wall_MW_m2", 0.0) <= wall_max)


def gname(B_ch, R_mb0):
    return f"{B_ch:.0f} T" + ("" if abs(R_mb0 - 10.0) < 1e-3 else " (barrier 2.4 T)")


def nom_kw(B_ch, R_mb0, L_c, B_c, RB):
    return dict(B_ch=B_ch, L_c=L_c, B_c=B_c, RB=RB, R_mb0=R_mb0, F=1.0, k_perp=0.0)


def f_ec_for(ph, Q):
    """ECRH absorbed fraction f_ec at which the nominal ledger gives Q_eng = Q (None if out of 0.05-0.95)"""
    g = lambda f: D.ledger(ph, f_ec=f)["Q_eng"] - Q
    if g(0.95) < 0:
        return None
    if g(0.05) > 0:
        return 0.05
    return round(brentq(g, 0.05, 0.95, xtol=1e-4), 4)


def crossing(xs, ys, level, rising):
    """first x (ascending) where y crosses level, linear interpolation; rising: y goes from below to above"""
    pts = [(x, y) for x, y in zip(xs, ys) if y is not None]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if (y0 < level <= y1) if rising else (y0 > level >= y1):
            return round(x0 + (level - y0) * (x1 - x0) / (y1 - y0), 3)
    return None


def r4(v):
    return round(v, 4) if isinstance(v, float) else v


def main(nproc=4, budget=None):
    t0 = time.time()
    if budget:
        DEADLINE[0] = t0 + budget
    jobs = []
    for b, rm in GROUPS:
        for L in (45.0, 55.0, L_edge(b, rm)):
            for bc in B_CS:
                for RB in RBS:
                    jobs.append(nom_kw(b, rm, L, bc, RB))
    with Pool(min(nproc, 4)) as pool:
        res = pmap(pool, jobs)
        rows = []
        for kw, ph in zip(jobs, res):
            row = dict(group=gname(kw["B_ch"], kw["R_mb0"]), **{k: kw[k] for k in ("B_ch", "R_mb0", "L_c", "B_c", "RB")},
                       ok=ph.get("ok"), why=ph.get("why", ""))
            if ph.get("ok"):
                led = D.ledger(ph)
                row.update(L_tot=led["L_tot"], P_fus=ph["P_fus"], Te=ph["Te"], phi_c=ph["phi_c"], beta_p=ph["beta_p"],
                           conv=ph["conv"], beta_ok=ph["beta_ok"], wall_MW_m2=ph["wall_MW_m2"], kill_ratio=ph["kill_ratio"],
                           Q_p=ph["Q_p"], Q_eng=led["Q_eng"], P_net=led["P_net"],
                           valid33=valid(ph, D.WALL_MAX), valid50=valid(ph, D.WALL_MAX_HI))
            else:
                row.update(valid33=False, valid50=False)
            row["_ph"] = ph
            rows.append(row)
        # decisive points per group, RB and wall cap: best nominal Q_eng, and the smallest kappa among designs with Q_eng >= 1
        sel = {}
        for wtag in ("valid33", "valid50"):
            for b, rm in GROUPS:
                g = gname(b, rm)
                for RB in RBS:
                    c = [r for r in rows if r["group"] == g and r["RB"] == RB and r[wtag] and r["L_tot"] < L_MAX]
                    if not c:
                        continue
                    bq = max(c, key=lambda r: r["Q_eng"])
                    k1 = [r for r in c if r["Q_eng"] >= 1.0]
                    sel[(wtag, g, RB)] = dict(best=bq, kmin_any=min(c, key=lambda r: r["kill_ratio"]),
                                              kmin_q1=min(k1, key=lambda r: r["kill_ratio"]) if k1 else None)
        adv_jobs = []
        for v in sel.values():
            for r in (v["best"], v["kmin_q1"]):
                if r is not None:
                    kw = nom_kw(r["B_ch"], r["R_mb0"], r["L_c"], r["B_c"], r["RB"]); kw.update(ADV); adv_jobs.append(kw)
        adv_jobs = list({ck(j): j for j in adv_jobs}.values())
        ares = pmap(pool, adv_jobs)
    if time.time() > DEADLINE[0]:
        raise OutOfTime()
    A = {ck(j): r for j, r in zip(adv_jobs, ares)}

    def adverse(r):
        kw = nom_kw(r["B_ch"], r["R_mb0"], r["L_c"], r["B_c"], r["RB"]); kw.update(ADV)
        pa = A.get(ck(kw))
        if not pa or not pa.get("ok") or not pa.get("beta_ok", True) or pa.get("conv", 0) >= 0.05:
            return dict(adv_Q_eng=None, adv_P_net=None, adv_why=(pa or {}).get("why", "adverse plasma not converged"))
        base = D.ledger(r["_ph"])
        la = D.ledger(pa, house=base["house"], **ADV_LED)
        return dict(adv_Q_eng=round(la["Q_eng"], 4), adv_P_net=round(la["P_net"], 1))

    KEYS = ["group", "B_ch", "R_mb0", "L_c", "L_tot", "B_c", "RB", "P_fus", "wall_MW_m2", "kill_ratio", "Q_p", "Q_eng", "P_net"]
    pick = lambda r: dict({k: r4(r[k]) for k in KEYS}, **adverse(r)) if r is not None else None
    out = dict(rules=dict(kill_ratio_max=KILL, promote_Q=PROM_Q, promote_L_tot=L_MAX, wall_max=D.WALL_MAX,
                          wall_max_hi=D.WALL_MAX_HI, groups=[gname(*g) for g in GROUPS], B_c=B_CS, RB=RBS,
                          L_c={gname(*g): [45.0, 55.0, L_edge(*g)] for g in GROUPS}, adverse_plasma=ADV, adverse_plant=ADV_LED),
               by_wall={})
    for wtag, wl in (("valid33", D.WALL_MAX), ("valid50", D.WALL_MAX_HI)):
        W = {}
        for RB in RBS:
            per = {g: dict(best=pick(v["best"]), kmin_any=pick(v["kmin_any"]), kmin_q1=pick(v["kmin_q1"]))
                   for (wt, g, rb), v in sel.items() if wt == wtag and rb == RB}
            allc = [v for (wt, g, rb), v in sel.items() if wt == wtag and rb == RB]
            if not allc:
                W[str(RB)] = dict(note="no valid design under 100 m"); continue
            best = max((v["best"] for v in allc), key=lambda r: r["Q_eng"])
            kany = min((v["kmin_any"] for v in allc), key=lambda r: r["kill_ratio"])
            kq1 = [v["kmin_q1"] for v in allc if v["kmin_q1"] is not None]
            kq1 = min(kq1, key=lambda r: r["kill_ratio"]) if kq1 else None
            pb = pick(best)
            W[str(RB)] = dict(best=pb, kmin_any=pick(kany), kmin_q1=pick(kq1), by_group=per,
                              promote=bool(pb["Q_eng"] >= PROM_Q and (pb["adv_Q_eng"] or 0) > 1.0),
                              kill=bool(kq1 is None or kq1["kill_ratio"] > KILL),
                              kill_any=bool(kany["kill_ratio"] > KILL),
                              f_ec_for_Q1=f_ec_for(best["_ph"], 1.0), f_ec_for_Q15=f_ec_for(best["_ph"], 1.5),
                              Q_eng_at_f_ec_meas=[round(D.ledger(best["_ph"], f_ec=f)["Q_eng"], 4) for f in F_EC_MEAS],
                              P_net_at_f_ec_meas=[round(D.ledger(best["_ph"], f_ec=f)["P_net"], 1) for f in F_EC_MEAS])
        rb = [RB for RB in RBS if "best" in W[str(RB)]]
        out["by_wall"][f"wall_{wl}"] = dict(
            by_RB=W,
            RB_kill_threshold_q1=crossing(rb, [W[str(x)]["kmin_q1"]["kill_ratio"] if W[str(x)]["kmin_q1"] else 99 for x in rb], KILL, False),
            RB_kill_threshold_any=crossing(rb, [W[str(x)]["kmin_any"]["kill_ratio"] for x in rb], KILL, False),
            RB_promote_threshold=crossing(rb, [W[str(x)]["best"]["Q_eng"] for x in rb], PROM_Q, True),
            RB_Q1_threshold=crossing(rb, [W[str(x)]["best"]["Q_eng"] for x in rb], 1.0, True),
            max_Q_eng_under_100m=max(W[str(x)]["best"]["Q_eng"] for x in rb))
    # physics + nominal ledger of the best design under 100 m at the design and measured barrier depths (wall cap 3.3), for
    # costs.py (which runs in the costingfe venv and cannot import the physics)
    out["cost_points"] = {}
    for RB in (6.32, 6.0):
        c = [v["best"] for (wt, g, rb), v in sel.items() if wt == "valid33" and rb == RB]
        if c:
            b = max(c, key=lambda r: r["Q_eng"])
            led = D.ledger(b["_ph"])
            out["cost_points"][f"window_best_RB{RB}"] = dict(
                phys={k: v for k, v in b["_ph"].items() if isinstance(v, (int, float))},
                led={k: v for k, v in led.items() if isinstance(v, (int, float))})
    out["n_points"] = len(rows); out["n_adverse"] = len(adv_jobs); out["wall_s"] = round(time.time() - t0, 1)
    with open(os.path.join(D.RES, "window.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    cols = [c for c in rows[0] if c != "_ph"]
    cols += [c for c in ("L_tot", "P_fus", "Te", "phi_c", "beta_p", "conv", "beta_ok", "wall_MW_m2", "kill_ratio", "Q_p",
                         "Q_eng", "P_net") if c not in cols]
    with open(os.path.join(D.RES, "window_points.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader()
        for r in rows:
            w.writerow({k: r4(v) for k, v in r.items() if k != "_ph"})
    for wk, v in out["by_wall"].items():
        print(wk, "kill RB<", v["RB_kill_threshold_q1"], "(any:", v["RB_kill_threshold_any"], ") promote RB>=",
              v["RB_promote_threshold"], "Q1 RB>=", v["RB_Q1_threshold"], "maxQ", round(v["max_Q_eng_under_100m"], 3))
        for RB in ("6.0", "6.32"):
            d = v["by_RB"][RB]
            print("  RB", RB, "best", {k: d["best"][k] for k in ("group", "L_c", "B_c", "L_tot", "Q_eng", "P_net", "adv_Q_eng",
                                                              "adv_P_net", "kill_ratio", "wall_MW_m2")},
                  "kmin_q1", d["kmin_q1"]["kill_ratio"] if d["kmin_q1"] else None, "kmin_any", d["kmin_any"]["kill_ratio"],
                  "f_ec Q1/Q1.5", d["f_ec_for_Q1"], d["f_ec_for_Q15"], "Q at f_ec meas", d["Q_eng_at_f_ec_meas"])


if __name__ == "__main__":
    try:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 4, float(sys.argv[2]) if len(sys.argv) > 2 else None)
    except OutOfTime:
        print(f"out of time; {len(CACHE)} points cached in results/window_cache.json; run again"); sys.exit(3)
