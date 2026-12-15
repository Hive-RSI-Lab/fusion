"""Electron-cool D-He3 spherical tokamak with passive-wall SyCD: the decision scan.

Writes results/dhe3_scan.csv (baseline closure, every state x R_w) and
results/dhe3_summary.json (minimum f_ch, best Q_eng, coexistence, sensitivities).
"""
import csv
import json
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from plasma import dhe3_fractions
from scan import (GEOM, RW, BASE, SENS, run_states, post, best, min_fch, describe, h_threshold,
                  he3_kg_per_yr, rho_star_implied, DHE3_TI as TI, DHE3_RR as RR, DHE3_BETA as BETA,
                  DHE3_XS as XS)

ASH = {"low": (0.01, 0.01, 0.0), "base": (0.03, 0.03, 0.005), "high": (0.057, 0.057, 0.02)}

states = [dict(Ti0=t, r=r, beta=b, x=x, ash=a) for t in TI for r in RR for b in BETA for x in XS for a in ASH]
frac = lambda st: dhe3_fractions(st["x"], *ASH[st["ash"]])
S = run_states(states, frac, brems="rider")
S_st = run_states([s for s in states if s["ash"] == "base" and s["x"] == 1.0 and s["beta"] == 0.3],
                  frac, brems="stott")

summary = {"geometry": {k: float(v) for k, v in GEOM.items()}, "baseline_closure": BASE,
           "scan": {"Ti0_keV": TI.tolist(), "Te_over_Ti": RR.tolist(), "beta_t": BETA, "x_He3_over_D": XS,
                    "ash(f_alpha,f_p,f_Be)": ASH, "R_w": RW.tolist()}}

# ---------------- baseline closure
R0 = post(S, BASE)
with open("results/dhe3_scan.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ti0_keV", "Te_over_Ti", "beta_t", "x", "ash", "R_w", "ne0_1e20", "Zeff", "P_fus_MW", "P_n_MW",
                "P_br_MW", "P_syn_MW", "P_ie_MW", "P_CD_MW", "P_xheat_MW", "I_SyCD_MA", "H_req", "f_ch_req", "Q_eng"])
    for i in range(len(states)):
        for j, rw in enumerate(RW):
            w.writerow([S["Ti0"][i], S["r"][i], S["beta"][i], S["x"][i], S["ash"][i], rw,
                        round(S["ne0"][i] / 1e20, 4), round(S["Zeff"][i], 3), round(S["P_fus"][i] / 1e6, 2),
                        round(S["P_n"][i] / 1e6, 2), round(S["P_br"][i] / 1e6, 2),
                        round(S["P_syn"][i, j] / 1e6, 2), round(S["P_ie"][i] / 1e6, 2),
                        round(R0["P_CD"][i, j] / 1e6, 2), round(R0["P_x"][i, j] / 1e6, 2), round(R0["I_sy"][i, j], 2),
                        round(R0["H"][i, j], 3), round(R0["f_ch"][i, j], 3), round(R0["Q_eng"][i, j], 3)])

base_ash = (S["ash"] == "base")
res = {}
# no extra heating: H the plasma itself needs (CD power is the only external input)
Rn = post(S, dict(BASE, extra_heat=False))
m = Rn["ok"] & (S["r"] == 1.0)[:, None] & base_ash[:, None]
res["Te_eq_Ti_min_H_noextraheat"] = float(np.nanmin(np.where(m, Rn["H"], np.nan)))
res["Te_eq_Ti_best_H<=1.5"] = describe(S, R0, best(S, R0, H_max=1.5, mask_extra=(S["r"] == 1.0)[:, None] & base_ash[:, None]))
m = Rn["ok"] & base_ash[:, None]
res["min_H_noextraheat_any_r"] = describe(S, Rn, min_fch(S, Rn, H_max=np.nanmin(np.where(m, Rn["H"], np.nan)) + 1e-9, mask_extra=base_ash[:, None]))
res["min_fch_H1.5"] = describe(S, R0, min_fch(S, R0, H_max=1.5, mask_extra=base_ash[:, None]))
res["min_fch_H1.5_Qeng1"] = describe(S, R0, min_fch(S, R0, H_max=1.5, Q_min=1.0, mask_extra=base_ash[:, None]))
res["min_fch_H1.5_Qeng1.5"] = describe(S, R0, min_fch(S, R0, H_max=1.5, Q_min=1.5, mask_extra=base_ash[:, None]))
for fc in (0.0, 0.2, 0.35, 0.5, 0.6, 0.8, 1.0):
    res[f"best_Qeng_H1.5_fch<={fc}"] = describe(S, R0, best(S, R0, H_max=1.5, fch_max=fc, mask_extra=base_ash[:, None]))
summary["baseline"] = res
htab = []
for Hm in (1.0, 1.25, 1.5, 1.6, 1.7, 1.75, 1.8, 1.9, 2.0, 2.25, 2.5, 3.0):
    Rh = post(S, dict(BASE, H_max=Hm))
    row = {"H_max": Hm}
    for lab, fc, mk in (("fch<=0", 0.0, base_ash), ("fch<=0.35", 0.35, base_ash), ("fch<=0.6", 0.6, base_ash),
                        ("any", 1.0, base_ash), ("Te=Ti", 1.0, base_ash & (S["r"] == 1.0)),
                        ("Te/Ti>=0.95", 1.0, base_ash & (S["r"] >= 0.95))):
        d = describe(S, Rh, best(S, Rh, H_max=Hm, fch_max=fc, mask_extra=mk[:, None]))
        row[lab] = None if d is None else {q: d[q] for q in ("Q_eng", "Q_sci", "Ti0", "r", "beta", "x", "Rw", "f_ch", "P_fus", "P_CD", "P_x", "I_sy")}
    d = describe(S, Rh, min_fch(S, Rh, H_max=Hm, mask_extra=base_ash[:, None]))
    row["min_fch"] = None if d is None else d["f_ch"]
    d = describe(S, Rh, min_fch(S, Rh, H_max=Hm, Q_min=1.0, mask_extra=base_ash[:, None]))
    row["min_fch_Qeng>=1"] = None if d is None else d["f_ch"]
    htab.append(row)
summary["by_H_max"] = htab

# ---------------- table: best Q_eng (H<=1.5, f_ch<=0.6, base ash) vs Te/Ti, and vs R_w
tab_r = []
for r in RR:
    mk = ((S["r"] == r) & base_ash)[:, None]
    d = describe(S, R0, best(S, R0, H_max=1.5, fch_max=1.0, mask_extra=mk))
    dmin = describe(S, R0, min_fch(S, R0, H_max=1.5, mask_extra=mk))
    tab_r.append({"Te_over_Ti": float(r), "best_Qeng_any_fch": d,
                  "min_fch_H1.5": None if dmin is None else dmin["f_ch"]})
summary["by_Te_over_Ti"] = tab_r

# ---------------- coexistence: SyCD on vs off, and where the optimum sits
coex = {}
for name, gsy in (("SyCD_off", 0.0), ("SyCD_base", BASE["gam_sy"]), ("SyCD_optimistic", 1.0)):
    p = dict(BASE, gam_sy=gsy)
    Rx = post(S, p)
    for fc in (0.35, 0.6, 1.0):
        coex[f"{name}_fch<={fc}"] = describe(S, Rx, best(S, Rx, H_max=1.5, fch_max=fc, mask_extra=base_ash[:, None]))
# SyCD current available vs needed along Te/Ti at Ti0=90, beta 0.4, x=0.6 (near the optimum), base ash
trade = []
for r in RR:
    i = np.where((S["Ti0"] == 90) & (S["r"] == r) & (S["beta"] == 0.4) & (S["x"] == 0.6) & base_ash)[0][0]
    for j, rw in enumerate(RW):
        trade.append({"Te_over_Ti": float(r), "R_w": float(rw), "P_syn_MW": S["P_syn"][i, j] / 1e6,
                      "I_SyCD_MA": float(R0["I_sy"][i, j]), "I_need_MA": float(R0["I_need"]),
                      "H_req": float(R0["H"][i, j]), "f_ch": float(R0["f_ch"][i, j]),
                      "Q_eng": float(R0["Q_eng"][i, j])})
coex["trade_Ti90_beta0.4_x0.6"] = trade
summary["coexistence"] = coex

# ---------------- one-at-a-time sensitivities
sens = {}
for k, vals in SENS.items():
    for v in vals:
        p = dict(BASE, **{k: v})
        Rx = post(S, p)
        Hm = p["H_max"]
        d1 = describe(S, Rx, min_fch(S, Rx, H_max=Hm, mask_extra=base_ash[:, None]))
        d2 = describe(S, Rx, min_fch(S, Rx, H_max=Hm, Q_min=1.0, mask_extra=base_ash[:, None]))
        d3 = describe(S, Rx, best(S, Rx, H_max=Hm, fch_max=0.35, mask_extra=base_ash[:, None]))
        d4 = describe(S, Rx, best(S, Rx, H_max=Hm, fch_max=0.6, mask_extra=base_ash[:, None]))
        d5 = describe(S, Rx, best(S, Rx, H_max=Hm, fch_max=1.0, mask_extra=base_ash[:, None]))
        g = lambda d, key: None if d is None else d[key]
        sens[f"{k}={v}"] = {"min_fch": g(d1, "f_ch"), "min_fch_Qeng>=1": g(d2, "f_ch"),
                            "best_Qeng_fch<=0.35": g(d3, "Q_eng"), "best_Qeng_fch<=0.6": g(d4, "Q_eng"),
                            "best_Qeng_any_fch": g(d5, "Q_eng"),
                            "best_any_at": None if d5 is None else {q: d5[q] for q in ("Ti0", "r", "beta", "Rw", "f_ch", "H")}}
# composition sensitivity (ash level) at baseline closure
for a in ASH:
    mk = (S["ash"] == a)[:, None]
    d1 = describe(S, R0, min_fch(S, R0, H_max=1.5, mask_extra=mk))
    d5 = describe(S, R0, best(S, R0, H_max=1.5, fch_max=1.0, mask_extra=mk))
    sens[f"ash={a}"] = {"min_fch": None if d1 is None else d1["f_ch"],
                        "best_Qeng_any_fch": None if d5 is None else d5["Q_eng"]}
# brems form: Stott vs Rider on the beta=0.3, x=1, base-ash subset
mk = ((S["beta"] == 0.3) & (S["x"] == 1.0) & base_ash)
Ssub = {k: (v[mk] if isinstance(v, np.ndarray) and v.shape[0] == len(states) else v) for k, v in S.items()}
Rr = post(Ssub, BASE)
Rs = post(S_st, BASE)
for name, SS, RRx in (("brems=rider(subset)", Ssub, Rr), ("brems=stott(subset)", S_st, Rs)):
    d1 = describe(SS, RRx, min_fch(SS, RRx, H_max=1.5))
    d5 = describe(SS, RRx, best(SS, RRx, H_max=1.5, fch_max=1.0))
    sens[name] = {"min_fch": None if d1 is None else d1["f_ch"],
                  "best_Qeng_any_fch": None if d5 is None else d5["Q_eng"]}
summary["sensitivity"] = sens

# ---------------- envelope: most favourable corner of all closure ranges at once
fav = dict(BASE, fNES=0.5, g=2.0, f_bs=0.9, gam_sy=1.0, eta_A=1.0, gam_ext=0.5, eta_th=0.6, P_aux0=12e6)
Rf = post(S, fav)
summary["favourable_corner"] = {"closure": fav,
    "min_fch_H1.5": describe(S, Rf, min_fch(S, Rf, H_max=1.5)),
    "best_Qeng_H1.5_fch<=0.35": describe(S, Rf, best(S, Rf, H_max=1.5, fch_max=0.35)),
    "best_Qeng_H1.5_any": describe(S, Rf, best(S, Rf, H_max=1.5, fch_max=1.0)),
    "best_Qeng_H2.0_any": describe(S, post(S, dict(fav, H_max=2.0)), best(S, post(S, dict(fav, H_max=2.0)), H_max=2.0, fch_max=1.0))}

# ---------------- review response 1: H_98 needed for Q_eng >= 1 (and 1.5, 2) by constraint set,
# with the synchrotron loss x1, x1.5, x2 (review response 3). Bisection on a 0.01 grid.
SETS = {"strict Te=Ti": (base_ash & (S["r"] == 1.0), 1.0),
        "Te/Ti>=0.95, any f_ch": (base_ash & (S["r"] >= 0.95), 1.0),
        "f_ch<=0 (any Te/Ti)": (base_ash, 0.0),
        "f_ch<=0.35": (base_ash, 0.35),
        "f_ch<=0.6": (base_ash, 0.6),
        "any f_ch<=1": (base_ash, 1.0)}
keep = ("Ti0", "r", "beta", "x", "Rw", "H", "f_ch", "Q_eng", "Q_sci", "P_fus", "P_DHe3", "P_n", "neutron_frac",
        "P_syn", "P_CD", "P_x", "I_sy")
thr = []
for csyn in (1.0, 1.5, 2.0):
    for lab, (mk, fc) in SETS.items():
        for qt in (1.0, 1.5, 2.0):
            if csyn != 1.0 and qt != 1.0:
                continue
            Hq, d = h_threshold(S, dict(BASE, C_syn=csyn), mk[:, None], fch_max=fc, Q_target=qt)
            row = {"C_syn": csyn, "set": lab, "Q_target": qt, "H_needed": Hq,
                   "at": None if d is None else {**{q: d[q] for q in keep}, **he3_kg_per_yr(d)}}
            thr.append(row)
# loss-only variant: synchrotron loss x1.5 / x2 but the SyCD drive kept at the x1 Albajar value
for csyn in (1.5, 2.0):
    for lab, (mk, fc) in SETS.items():
        Hq, d = h_threshold(S, dict(BASE, C_syn=csyn, C_syn_cd=1.0), mk[:, None], fch_max=fc, Q_target=1.0)
        thr.append({"C_syn": csyn, "C_syn_cd": 1.0, "set": lab, "Q_target": 1.0, "H_needed": Hq,
                    "at": None if d is None else {**{q: d[q] for q in keep}, **he3_kg_per_yr(d)}})
summary["H_for_Qeng_target"] = thr
# best Q_eng of the strict Te = Ti and f_ch <= 0.35 sets on a fine H grid (for the README table)
fine = []
for Hm in np.round(np.arange(1.5, 2.51, 0.05), 2):
    rr = {"H_max": float(Hm)}
    for csyn in (1.0, 2.0):
        Rh = post(S, dict(BASE, H_max=Hm, C_syn=csyn))
        for lab in ("strict Te=Ti", "f_ch<=0.35", "any f_ch<=1"):
            mk, fc = SETS[lab]
            d = describe(S, Rh, best(S, Rh, H_max=Hm, fch_max=fc, mask_extra=mk[:, None]))
            rr[f"{lab} | C_syn={csyn}"] = None if d is None else {q: d[q] for q in ("Q_eng", "Ti0", "r", "Rw", "f_ch", "P_fus")}
    fine.append(rr)
summary["fine_H_scan"] = fine
# synchrotron x2 at the decisive points (H 1.5)
syn2 = {}
for csyn in (1.0, 1.5, 2.0):
    Rx = post(S, dict(BASE, C_syn=csyn))
    syn2[f"C_syn={csyn}"] = {
        "best_Qeng_H1.5_any": describe(S, Rx, best(S, Rx, H_max=1.5, fch_max=1.0, mask_extra=base_ash[:, None])),
        "best_Qeng_H1.5_TeTi": describe(S, Rx, best(S, Rx, H_max=1.5, fch_max=1.0,
                                                    mask_extra=(base_ash & (S["r"] == 1.0))[:, None])),
        "min_fch_H1.5": describe(S, Rx, min_fch(S, Rx, H_max=1.5, mask_extra=base_ash[:, None]))}
for csyn in (1.5, 2.0):
    Rx = post(S, dict(BASE, C_syn=csyn, C_syn_cd=1.0))
    syn2[f"C_syn={csyn}, loss only (SyCD x1)"] = {
        "best_Qeng_H1.5_any": describe(S, Rx, best(S, Rx, H_max=1.5, fch_max=1.0, mask_extra=base_ash[:, None])),
        "best_Qeng_H1.5_TeTi": describe(S, Rx, best(S, Rx, H_max=1.5, fch_max=1.0,
                                                    mask_extra=(base_ash & (S["r"] == 1.0))[:, None])),
        "min_fch_H1.5": describe(S, Rx, min_fch(S, Rx, H_max=1.5, mask_extra=base_ash[:, None]))}
summary["synchrotron_multiplier"] = syn2

# ---------------- review response 5 (ash): ash fractions tied to ash confinement.
# Family: f_alpha = f_p = s, f_Be = 0.005; rho* = tau_p*/tau_E implied by s is computed from the
# ash source rate and tau_E of every (state, R_w) and closure; states whose implied rho* is
# below rho*_min (i.e. that would need faster ash removal than assumed) are excluded.
# Mitarai 2005 uses tau_alpha*/tau_E = tau_p*/tau_E = 2 (design), "2 ~ 4" range [X]; 5-10 [N] scan.
SVALS = [0.005, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08]
st_a = [dict(Ti0=t, r=r, beta=b, x=x, s=sv) for t in TI for r in RR for b in BETA for x in XS for sv in SVALS]
Sa = run_states(st_a, lambda st: dhe3_fractions(st["x"], st["s"], st["s"], 0.005), brems="rider")
allm = np.ones(len(st_a), bool)
ashsc = {"s_values(f_alpha=f_p)": SVALS, "f_Be": 0.005, "rows": []}
Ra = post(Sa, BASE)
rho0 = rho_star_implied(Sa, Ra)
for rmin in (2.0, 3.0, 4.0, 5.0, 10.0):
    row = {"rho_star_min": rmin}
    mk = (rho0 >= rmin)
    d = describe(Sa, Ra, best(Sa, Ra, H_max=1.5, fch_max=1.0, mask_extra=mk))
    row["best_Qeng_H1.5_any"] = None if d is None else {**{q: d[q] for q in ("Q_eng", "Ti0", "r", "beta", "x", "Rw", "f_ch")},
                                                         "s": float(Sa["s"][best(Sa, Ra, H_max=1.5, fch_max=1.0, mask_extra=mk)[0]]),
                                                         "rho_implied": float(rho0[best(Sa, Ra, H_max=1.5, fch_max=1.0, mask_extra=mk)])}
    for lab, mk2, fc in (("strict Te=Ti", (Sa["r"] == 1.0), 1.0), ("f_ch<=0.35", allm, 0.35), ("any f_ch<=1", allm, 1.0)):
        Hq, dd = h_threshold(Sa, BASE, mk2[:, None], fch_max=fc, Q_target=1.0, rho_min=rmin, rho_fn=rho_star_implied)
        row[f"H_for_Qeng1 | {lab}"] = Hq
        if dd is not None:
            row[f"at | {lab}"] = {**{q: dd[q] for q in ("Ti0", "r", "beta", "x", "Rw", "f_ch", "Q_eng", "P_fus")},
                                  **he3_kg_per_yr(dd)}
    ashsc["rows"].append(row)
# fixed-ash reference: the same family evaluated as if ash removal were free (any s allowed)
for lab, mk2, fc in (("strict Te=Ti", (Sa["r"] == 1.0), 1.0), ("any f_ch<=1", allm, 1.0)):
    ashsc[f"no_rho_constraint_H_for_Qeng1 | {lab}"] = h_threshold(Sa, BASE, mk2[:, None], fch_max=fc, Q_target=1.0)[0]
summary["ash_selfconsistent"] = ashsc


def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 4)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.str_):
        return str(o)
    return o


with open("results/dhe3_summary.json", "w") as f:
    json.dump(clean(summary), f, indent=1)

b = summary["baseline"]
print("Ip", GEOM["Ip"])
for k, v in b.items():
    if isinstance(v, dict):
        print(k, {q: (round(v[q], 3) if isinstance(v[q], float) else v[q]) for q in
                  ("Ti0", "r", "beta", "x", "Rw", "H", "f_ch", "Q_eng", "Q_sci", "P_fus", "P_CD", "P_x", "I_sy")})
    else:
        print(k, v)
for k, v in summary["sensitivity"].items():
    print(k, {q: (round(x, 3) if isinstance(x, float) else x) for q, x in v.items() if q != "best_any_at"})
for k, v in summary["favourable_corner"].items():
    if k != "closure":
        print("FAV", k, None if v is None else {q: round(v[q], 3) for q in ("Ti0", "r", "beta", "Rw", "H", "f_ch", "Q_eng", "P_fus", "P_CD", "P_x")})
for row in htab:
    print("HTAB", row["H_max"], "minfch", row["min_fch"], "minfchQ1", row["min_fch_Qeng>=1"],
          {l: (None if row[l] is None else (round(row[l]["Q_eng"], 2), row[l]["Ti0"], row[l]["r"], row[l]["Rw"], round(row[l]["f_ch"], 2))) for l in ("fch<=0", "fch<=0.35", "fch<=0.6", "any", "Te=Ti")})
for k, v in coex.items():
    if isinstance(v, dict):
        print("COEX", k, {q: round(v[q], 3) for q in ("Ti0", "r", "beta", "Rw", "H", "f_ch", "Q_eng", "P_CD", "P_x", "I_sy", "P_syn")})
for r in thr:
    a = r["at"]
    print("THR", r["C_syn"], r.get("C_syn_cd", "="), r["set"], r["Q_target"], r["H_needed"],
          None if a is None else {q: round(a[q], 3) for q in ("Ti0", "r", "Rw", "f_ch", "Q_eng", "P_fus", "He3_burn_kg_yr", "He3_net_kg_yr_DDn_credit")})
for k, v in syn2.items():
    print("SYN", k, {q: (None if d is None else round(d["Q_eng"] if q != "min_fch_H1.5" else d["f_ch"], 3)) for q, d in v.items()})
for r in ashsc["rows"]:
    print("ASH", {k: v for k, v in r.items() if not k.startswith("at")})
print("ASH free", {k: v for k, v in ashsc.items() if k.startswith("no_rho")})
