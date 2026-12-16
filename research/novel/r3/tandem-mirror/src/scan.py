"""Design scan: choke field x central-cell length x central field, nominal and adverse plasma, lab ledger cases.
Writes results/scan_points.csv (every physics point with its ledger cases), results/scan.json (summary, decisive points).
Usage: python scan.py [nproc] [budget_s]   (nproc at most 4). Every solved point is cached in results/scan_cache.json; with a
time budget the run stops early, saves the cache and exits 3, so it can be repeated in short queue slots until it finishes."""
import sys, os, json, math, csv, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

B_CH = [17.0, 20.0, 25.0]                     # HTS choke, T (WHAM 17 T measured; 20, 25 T extrapolated)
L_CS = [20.0, 30.0, 45.0, 60.0, 75.0, 90.0, 120.0]
B_CS = [2.0, 2.5, 3.16]
NOM = dict(RB=6.32, F=1.0, k_perp=0.0)        # MINIMARS barrier depth, classical plug losses, no radial loss
ADV = dict(RB=6.32, F=2.0, k_perp=0.5)        # adverse plasma corner: plug losses x2, radial loss half the axial
BB24 = [17.0, 20.0]                           # variant: barrier field held at 2.4 T at these choke fields
SENS = [dict(RB=5.0), dict(RB=5.5), dict(RB=6.0), dict(RB=7.0), dict(F=3.0), dict(F=5.0), dict(k_perp=0.25), dict(k_perp=1.0),
        dict(k_perp=3.0), dict(k_perp=10.0)]           # RB 5-6 measured on GAMMA-10; k_perp 2.5-20 measured on TMX-U, <0.25 GAMMA-10
CASES = {                                      # ledger cases on a nominal-plasma point
    "nom": dict(),                                                 # eta_heat 0.5, eta_dc 0.6, f_ec 0.95, drift pump, mantle
    "nom_dc05": dict(eta_dc=0.5), "nom_dc07": dict(eta_dc=0.7),
    "nom_nodrift": dict(drift=False),
    "nom_fec054": dict(f_ec=0.54), "nom_fec037": dict(f_ec=0.37),  # TMX-U UCRL-89286 Table III: hot-electron storage + losses
                                                                   # = 37-54% of incident ECRH (a lower bound: 1/3-1/2 unaccounted)
    "nom_fec020": dict(f_ec=0.20),                                 # risk scan only: below anything measured (the build-up
                                                                   # storage rate alone is 15-22%, not the absorbed fraction)
    "nom_nodecheat": dict(dec_heat=False),                         # pre-review ledger: DEC reject heat not recovered
    "nom_eta035": dict(eta_heat=0.35),                             # round-2 ledger: ECRH wall-plug 0.35 (plant.py), for comparison
}
ADV_LED = dict(eta_heat=0.40, cryo_x=2.0, eta_dc=0.5)              # plant.md adverse corner + DEC 0.5, on the adverse plasma


CACHE_F = os.path.join(D.RES, "scan_cache.json")
CACHE = json.load(open(CACHE_F)) if os.path.exists(CACHE_F) else {}
_CAL = json.dumps(D.CAL, sort_keys=True)          # cached points are only valid for the calibration they were made with
if CACHE.get("_cal", _CAL) != _CAL:
    CACHE = {}
CACHE["_cal"] = _CAL
DEADLINE = [float("inf")]


class OutOfTime(Exception):
    pass


def ck(kw):
    return json.dumps({k: round(float(v), 6) for k, v in sorted(kw.items())})


def save_cache():
    tmp = CACHE_F + ".tmp"
    json.dump(CACHE, open(tmp, "w"), default=float); os.replace(tmp, CACHE_F)


def run_point(kw):
    """cached physics point; raises OutOfTime (in the main process) past the deadline"""
    k = ck(kw)
    if k in CACHE:
        return CACHE[k]
    if time.time() > DEADLINE[0]:
        raise OutOfTime()
    r = _run_point(kw); CACHE[k] = r
    return r


def _run_point(kw):
    t = time.time()
    try:
        ph = D.physics(**kw)
    except Exception as e:          # noqa: BLE001  a failed solve is a result, not a crash
        ph = dict(ok=False, why=f"{type(e).__name__}: {e}")
    ph.update({k: v for k, v in kw.items() if k not in ph})
    ph["t_s"] = time.time() - t
    return {k: (float(v) if hasattr(v, "dtype") or isinstance(v, bool) else v) for k, v in ph.items()}


def flat(ph, led, tag):
    return {f"{tag}_Q_eng": led["Q_eng"], f"{tag}_P_net": led["P_net"], f"{tag}_P_recirc": led["P_recirc"],
            f"{tag}_P_gross": led["P_gross"]}


def ledgers(ph_nom, ph_adv):
    """all ledger cases for one geometry; adverse holds the nominal design's house loads"""
    out = {}
    if ph_nom and ph_nom["ok"]:
        base = D.ledger(ph_nom)
        out["house"] = base["house"]
        for tag, kw in CASES.items():
            led = D.ledger(ph_nom, **kw)
            out[tag] = {k: led[k] for k in ("Q_eng", "P_net", "P_recirc", "P_gross", "P_th", "P_hcd_el", "P_inj", "P_dc",
                                            "P_cryo", "P_site", "L_tot")}
        if ph_adv and ph_adv["ok"]:
            led = D.ledger(ph_adv, house=base["house"], **ADV_LED)
            out["adv"] = {k: led[k] for k in ("Q_eng", "P_net", "P_recirc", "P_gross", "P_th", "P_hcd_el", "P_dc", "P_cryo")}
            led = D.ledger(ph_nom, house=base["house"], **ADV_LED)          # plant corner only, nominal plasma
            out["adv_plant"] = {k: led[k] for k in ("Q_eng", "P_net")}
    return out


def pmap(pool, jobs):
    todo = [j for j in jobs if ck(j) not in CACHE]
    try:
        for kw, r in pool.imap_unordered(_pair, todo, chunksize=1):
            CACHE[ck(kw)] = r
            if time.time() > DEADLINE[0]:
                raise OutOfTime()
    finally:
        save_cache()
    return [CACHE[ck(j)] for j in jobs]


def _pair(kw):
    return kw, _run_point(kw)


def key(d):
    return (d["B_ch"], d["L_c"], d["B_c"], d.get("RB", 6.32), d.get("F", 1.0), d.get("k_perp", 0.0), round(d.get("R_mb0", 10.0), 4))


def valid(ph, wall_max=None):
    """a usable design point: solved, plug beta within 0.7, plug iteration settled to 5%, neutron wall load at most
    D.WALL_MAX (MINIMARS design value 3.28 MW/m^2; added after review)"""
    wm = D.WALL_MAX if wall_max is None else wall_max
    return bool(ph["ok"] and ph.get("beta_ok", True) and ph.get("conv", 0) < 0.05 and ph.get("wall_MW_m2", 0.0) <= wm)


def solve_L(pool, B_ch, B_c, target=1.0, lo=20.0, hi=200.0, R_mb0=10.0):
    """shortest central cell with nominal Q_eng = target (bisection on L_c), and its adverse corner"""
    xb = {} if R_mb0 == 10.0 else dict(R_mb0=R_mb0)
    def q(L):
        ph = run_point(dict(B_ch=B_ch, L_c=L, B_c=B_c, **NOM, **xb))
        return (D.ledger(ph)["Q_eng"] if valid(ph) else float("nan")), ph
    qlo, _ = q(lo); qhi, phhi = q(hi)
    if not (qhi >= target):
        return dict(ok=False, why=f"Q_eng {qhi:.2f} < {target} at L_c {hi} m", B_ch=B_ch, B_c=B_c)
    if qlo >= target:
        hi, phhi = lo, _
    else:
        for _i in range(9):
            mid = 0.5 * (lo + hi)
            qm, phm = q(mid)
            if qm >= target:
                hi, phhi = mid, phm
            else:
                lo = mid
    ph = phhi
    pa = run_point(dict(B_ch=B_ch, L_c=ph["L_c"], B_c=B_c, **ADV, **xb))
    return dict(ok=True, phys=ph, phys_adv=pa, led=ledgers(ph, pa if valid(pa) else None), R_mb0=R_mb0)


def _solve_task(task):
    b, bc, t, rm = task
    before = set(CACHE)
    try:
        res = solve_L(None, b, bc, target=t, R_mb0=rm)
    except OutOfTime:
        res = None
    return res, {k: v for k, v in CACHE.items() if k not in before}


def main(nproc=4, budget=None):
    t0 = time.time()
    if budget:
        DEADLINE[0] = t0 + budget
    jobs = []
    for b in B_CH:
        for L in L_CS:
            for bc in B_CS:
                jobs.append(dict(B_ch=b, L_c=L, B_c=bc, **NOM))
                jobs.append(dict(B_ch=b, L_c=L, B_c=bc, **ADV))
    for b in BB24:                 # barrier field held at MINIMARS's 2.4 T (choke-to-barrier ratio B_ch/2.4 instead of 10)
        for L in L_CS:
            for pl in (NOM, ADV):
                jobs.append(dict(B_ch=b, L_c=L, B_c=3.16, R_mb0=b / 2.4, **pl))
    with Pool(min(nproc, 4)) as pool:
        res = pmap(pool, jobs)
        P = {key(r): r for r in res}
        # best central field per choke field (highest nominal Q_eng at L_c 60 m, the round-2 length)
        best_bc = {}
        for b in B_CH:
            qs = []
            for bc in B_CS:
                ph = P[key(dict(B_ch=b, L_c=60.0, B_c=bc, **NOM))]
                qs.append((D.ledger(ph)["Q_eng"] if valid(ph) else -1, bc))
            best_bc[b] = max(qs)[1]
        sj = []
        for b in B_CH:
            for L in L_CS:
                for s in SENS:
                    kw = dict(B_ch=b, L_c=L, B_c=best_bc[b], **NOM); kw.update(s); sj.append(kw)
        for b in BB24:             # same sensitivities on the 2.4 T-barrier variant (the valid 17-20 T designs)
            for L in (45.0, 60.0, 75.0, 90.0):
                for s in SENS:
                    kw = dict(B_ch=b, L_c=L, B_c=3.16, R_mb0=b / 2.4, **NOM); kw.update(s); sj.append(kw)
        for r in pmap(pool, sj):
            P[key(r)] = r
        # the six bisections run in parallel; each worker returns the points it solved so they are cached
        tasks = [(b, best_bc[b], t, 10.0) for t in (1.0, 1.5) for b in B_CH] + [(b, 3.16, t, b / 2.4) for t in (1.0, 1.5) for b in BB24]
        out = pool.map(_solve_task, tasks, chunksize=1)
    for _t, (res, new) in zip(tasks, out):
        CACHE.update(new)
    save_cache()
    if any(res is None for res, _ in out):
        raise OutOfTime()
    q1 = {(b if rm == 10.0 else f"{b}_Bb2.4"): res for (b, bc, t, rm), (res, _) in zip(tasks, out) if t == 1.0}
    q15 = {(b if rm == 10.0 else f"{b}_Bb2.4"): res for (b, bc, t, rm), (res, _) in zip(tasks, out) if t == 1.5}
    rows = []
    for k, ph in sorted(P.items()):
        B_ch, L_c, B_c, RB, F, kp, rm = k
        row = dict(B_ch=B_ch, L_c=L_c, B_c=B_c, RB=RB, F=F, k_perp=kp, R_mb0=rm, ok=ph["ok"], valid=valid(ph),
                   why=ph.get("why", "") or ("" if valid(ph) else ("wall load above %.1f MW/m2" % D.WALL_MAX
                                                             if ph.get("wall_MW_m2", 0) > D.WALL_MAX else
                                                             "plug beta above 0.7 or plug iteration not settled")))
        if ph["ok"]:
            for c in ("L_p", "a", "Te", "phi_c", "phi_b", "phi_e", "n_c", "np_nc", "beta_p", "P_fus", "P_plug", "P_hot_coll",
                      "P_hot_sync", "P_warm", "P_nb", "P_mantle", "P_dp", "P_end", "P_rad", "kill_ratio",
                      "kill_ratio_mantle", "Q_p", "Q_p_plug", "wall_MW_m2", "conv", "beta_ok", "B_b", "t_s"):
                row[c] = ph[c]
            led = D.ledger(ph)
            row.update(L_tot=led["L_tot"], Q_eng_nom=led["Q_eng"], P_net_nom=led["P_net"])
            if (F, kp) == (1.0, 0.0) and RB == 6.32:
                pa = P.get((B_ch, L_c, B_c, RB, 2.0, 0.5, rm))
                L = ledgers(ph, pa if pa and valid(pa) else None)
                for tag in list(CASES) + ["adv", "adv_plant"]:
                    if tag in L:
                        row.update(flat(ph, L[tag], tag) if tag != "adv_plant" else
                                   {"adv_plant_Q_eng": L[tag]["Q_eng"], "adv_plant_P_net": L[tag]["P_net"]})
        rows.append(row)
    cols = sorted({c for r in rows for c in r}, key=lambda c: list(rows[0]).index(c) if c in rows[0] else 999)
    res_dir = D.RES
    with open(os.path.join(res_dir, "scan_points.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    # decisive numbers
    nomrows = [r for r in rows if r["valid"] and (r["RB"], r["F"], r["k_perp"]) == (6.32, 1.0, 0.0)]
    under100 = [r for r in nomrows if r["L_tot"] < 100.0]
    best100 = max(under100, key=lambda r: r["nom_Q_eng"]) if under100 else None
    best100_adv = max((r for r in under100 if "adv_Q_eng" in r), key=lambda r: r["adv_Q_eng"], default=None)
    out = dict(best_B_c=best_bc, best_under_100m=best100, best_adverse_under_100m=best100_adv,
               shortest_Q1=q1, shortest_Q15=q15, kill_ref=D.KILL_REF, kill_ref_mantle=D.KILL_REF_M,
               kill_ratio_range_nominal=[min(r["kill_ratio"] for r in nomrows), max(r["kill_ratio"] for r in nomrows)],
               cryo_check=[dict(P_f=P, L=L, ours=D.mirror_cryo(P, L)) for P, L in [(300, 80), (1237, 106)]],
               n_points=len(rows), n_failed=sum(not r["ok"] for r in rows), wall_s=time.time() - t0,
               cases=dict(nominal=NOM, adverse_plasma=ADV, adverse_plant=ADV_LED, ledger_cases=CASES))
    with open(os.path.join(res_dir, "scan.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    print("scan done", len(rows), "points in", round(time.time() - t0), "s; best B_c", best_bc)
    for b in q1:
        s = q1[b]
        if s["ok"]:
            print(f"B_ch {b}: Q_eng=1 at L_c {s['phys']['L_c']:.1f} m, L_tot {s['led']['nom']['L_tot']:.1f} m, "
                  f"P_fus {s['phys']['P_fus']:.0f} MW, adverse Q {s['led'].get('adv', {}).get('Q_eng', float('nan')):.2f}")
        else:
            print(f"B_ch {b}: {s['why']}")
    if best100:
        print("best under 100 m:", {k: best100[k] for k in ("B_ch", "L_c", "B_c", "L_tot", "P_fus", "nom_Q_eng", "nom_P_net",
                                                         "adv_Q_eng", "adv_P_net", "kill_ratio")})


if __name__ == "__main__":
    try:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 4, float(sys.argv[2]) if len(sys.argv) > 2 else None)
    except OutOfTime:
        print(f"out of time; {len(CACHE)} points cached in results/scan_cache.json; run again"); sys.exit(3)
