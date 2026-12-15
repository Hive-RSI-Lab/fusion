"""Catalysed D-D in the same ST host and the He-3 supply arithmetic for D-He3.

Writes results/fuels.json and results/catdd_scan.csv.
"""
import csv
import json
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from physics import sigv_bh, Q, MEV, AMU
from scan import (GEOM, RW, BASE, AN, AT, run_states, post, best, min_fch, describe, he3_kg_per_yr,
                  DHE3_TI, DHE3_RR, DHE3_BETA, DHE3_XS)
from plasma import dhe3_fractions

YEAR = 3.156e7
M_HE3 = 3.01603 * AMU       # kg
M_T = 3.01605 * AMU
L_PER_MOL = 22.414          # L at STP
G_PER_L = 3.01603 / L_PER_MOL
T_HALF_T = 12.32            # yr, tritium half-life


# ---------------- catalysed D-D: He3 and T held at their burn-equilibrium fractions
def catdd_x(Ti0, an=AN, aT=AT, n=201):
    """Global steady state: every bred He3 (T) burns with D before leaving (fully catalysed).
    n_He3/n_D = (1/2) int s^2an sv_DDn dV / int s^2an sv_DHe3 dV, same for T with DDp, DT."""
    rho = np.linspace(0, 1, n)
    s = np.clip(1 - rho ** 2, 0, None)
    w = s ** (2 * an) * 2 * rho
    T = Ti0 * s ** aT + 1e-3
    I = lambda r: np.trapezoid(w * sigv_bh(r, T), rho)
    return 0.5 * I("DDn") / I("DHe3"), 0.5 * I("DDp") / I("DT")


ASH = (0.03, 0.03, 0.005)


def catdd_frac(st, ash=None):
    x, xT = st["x"], st["xT"]
    fa, fp, fBe = ASH if ash is None else ash
    rest = 1 - 2 * fa - fp - 4 * fBe
    fD = rest / (1 + 2 * x + xT)
    return {"D": fD, "He3": x * fD, "T": xT * fD, "a": fa, "p": fp, "Be": fBe}


TI = np.arange(30, 201, 10.0)
RR = np.round(np.arange(0.5, 1.001, 0.05), 2)
BETA = [0.2, 0.3, 0.4]
states = []
for t in TI:
    x, xT = catdd_x(t)
    for r in RR:
        for b in BETA:
            states.append(dict(Ti0=t, r=r, beta=b, x=x, xT=xT))
S = run_states(states, catdd_frac, brems="rider")
S["ash"] = np.array(["base"] * len(states))
out = {"catalysed_DD": {"scan": {"Ti0_keV": TI.tolist(), "Te_over_Ti": RR.tolist(), "beta_t": BETA,
                                 "ash(f_alpha,f_p,f_Be)": ASH, "R_w": RW.tolist()},
                        "x_He3_T_vs_Ti0": [{"Ti0": float(t), "x_He3": catdd_x(t)[0], "x_T": catdd_x(t)[1]} for t in TI]}}
rows = []
for Hm in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0):
    Rh = post(S, dict(BASE, H_max=Hm))
    row = {"H_max": Hm}
    for lab, fc in (("fch<=0.35", 0.35), ("any", 1.0)):
        d = describe(S, Rh, best(S, Rh, H_max=Hm, fch_max=fc))
        row[lab] = None if d is None else {q: d[q] for q in ("Q_eng", "Q_sci", "Ti0", "r", "beta", "x", "Rw", "f_ch",
                                                             "P_fus", "P_n", "neutron_frac", "P_CD", "P_x", "P_syn", "P_br")}
    rows.append(row)
out["catalysed_DD"]["by_H_max"] = rows
# same state set without the extra-heating option: smallest H the plasma needs on its own
Rn = post(S, dict(BASE, extra_heat=False))
m = Rn["ok"]
Hmin = float(np.nanmin(np.where(m, Rn["H"], np.nan)))
out["catalysed_DD"]["min_H_noextraheat"] = describe(S, Rn, min_fch(S, Rn, H_max=Hmin + 1e-9))
# ignition margin: H needed for Q_eng >= 1 (scan on fine grid)
Hq = None
for Hm in np.arange(1.0, 5.01, 0.05):
    Rh = post(S, dict(BASE, H_max=Hm))
    if best(S, Rh, H_max=Hm, fch_max=1.0) is not None:
        d = describe(S, Rh, best(S, Rh, H_max=Hm, fch_max=1.0))
        if d["Q_eng"] >= 1.0:
            Hq = {"H_for_Qeng1": round(float(Hm), 2), "at": {q: d[q] for q in ("Q_eng", "Ti0", "r", "beta", "Rw", "f_ch", "P_fus", "neutron_frac")}}
            break
out["catalysed_DD"]["H_for_Qeng>=1"] = Hq
R0 = post(S, BASE)
with open("results/catdd_scan.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ti0_keV", "Te_over_Ti", "beta_t", "x_He3", "x_T", "R_w", "P_fus_MW", "P_n_MW", "P_br_MW", "P_syn_MW",
                "P_CD_MW", "P_xheat_MW", "f_ch_req", "Q_eng_at_H1.5"])
    for i in range(len(states)):
        for j, rw in enumerate(RW):
            w.writerow([S["Ti0"][i], S["r"][i], S["beta"][i], round(S["x"][i], 4), round(S["xT"][i], 5), rw,
                        round(S["P_fus"][i] / 1e6, 2), round(S["P_n"][i] / 1e6, 2), round(S["P_br"][i] / 1e6, 2),
                        round(S["P_syn"][i, j] / 1e6, 2), round(R0["P_CD"][i, j] / 1e6, 2), round(R0["P_x"][i, j] / 1e6, 2),
                        round(R0["f_ch"][i, j], 3), round(R0["Q_eng"][i, j], 3)])

# ---------------- He-3 demand and supply
E_DHE3 = Q["DHe3"] * MEV
kg_per_GWfus_yr = 1e9 * YEAR / E_DHE3 * M_HE3
# D-He3 plant near the scan optimum: P_fus share in D-He3 and net-electric fraction come from dhe3_summary.json
dh = json.load(open("results/dhe3_summary.json"))
ref = dh["by_H_max"][[r["H_max"] for r in dh["by_H_max"]].index(2.0)]["fch<=0.35"]
eta_th, eta_cd, Paux0 = BASE["eta_th"], BASE["eta_CD"], BASE["P_aux0"] / 1e6
P_in = ref["P_CD"] + ref["P_x"]
P_e_gross = eta_th * (ref["P_fus"] + P_in)
P_e_net = P_e_gross - P_in / eta_cd - Paux0
kg_per_GWe_yr = kg_per_GWfus_yr * (ref["P_fus"] / P_e_net) if P_e_net > 0 else None
supply = {  # reported quantities (sources in README), converted to kg/yr with 0.1346 g/L.
    # 8000 L/yr decay: CRS R41419 (Shea & Morgan 2010) [M]; OPG 130,000 L over 10 yr [M, company];
    # 26,000 L/yr natural-gas separation is a POTENTIAL (CRS estimate, not current production) [X]
    "US_tritium_decay_L_per_yr": 8000, "US_stockpile_2010_L": 50000, "extra_TPBAR_L_per_yr": 25000,
    "OPG_Canada_L_over_10yr": 130000, "US_natural_gas_separation_L_per_yr": 26000,
    "Interlune_Bluefors_contract_L_per_yr_max": 10000, "terrestrial_reserve_kg_Wittenberg": 700,
}
sup_kg = {k.replace("_L", "_kg").replace("_per_yr", "_per_yr"): (v * G_PER_L / 1000 if "_L" in k else v) for k, v in supply.items()}
annual_now_kg = (8000 + 130000 / 10) * G_PER_L / 1000                 # current: US decay + OPG average
annual_potential_kg = (8000 + 26000 + 130000 / 10) * G_PER_L / 1000    # + gas separation (not built)
lam_T = np.log(2) / T_HALF_T
T_inventory_for_1GWfus = kg_per_GWfus_yr / lam_T * (M_T / M_HE3)
# self-breeding: a D-D (or catalysed) side burner supplies the He3
# route A: DDn gives He3 directly, DDp gives T which is stored to decay to He3 (1 He3 each branch)
eA = (Q["DDn"] + Q["DDp"]) / 2            # MeV of DD fusion per bred He3 (both branches -> He3)
fracA = eA / (eA + Q["DHe3"])
# route B: the T is burned at once (D-T), only the DDn branch yields He3 -> catalysed-DD side plant
eB = (Q["DDn"] + Q["DDp"] + Q["DT"])      # per He3 from one DDn + one DDp + one DT
fracB = eB / (eB + Q["DHe3"])
# neutron energy share of the combined plant for route A and B
nA = (2.45 / 2) / (eA + Q["DHe3"])
nB = (2.45 + 14.07) / (eB + Q["DHe3"])
out["He3"] = {
    "kg_He3_per_GW_fusion_yr": kg_per_GWfus_yr, "g_per_L_STP": G_PER_L,
    "reference_DHe3_point": ref, "P_e_net_MW": P_e_net, "kg_He3_per_GWe_net_yr": kg_per_GWe_yr,
    "supply_reported": supply, "supply_kg": sup_kg,
    "terrestrial_annual_kg_now_est": annual_now_kg,
    "GW_fusion_supported_by_annual_terrestrial": annual_now_kg / kg_per_GWfus_yr,
    "terrestrial_annual_kg_potential_with_gas_separation": annual_potential_kg,
    "GW_fusion_supported_by_potential": annual_potential_kg / kg_per_GWfus_yr,
    "GW_fusion_yr_in_700kg_reserve": 700 / kg_per_GWfus_yr,
    "tritium_inventory_kg_to_decay_feed_1GWfus": T_inventory_for_1GWfus,
    "NASA_M3_miners_per_GWfus": kg_per_GWfus_yr / 33,
    "self_breeding": {"routeA_DD_power_fraction(store T to decay)": fracA, "routeA_neutron_energy_fraction": nA,
                      "routeA_T_stored_kg_per_GWfus_total": None,
                      "routeB_DD+DT_power_fraction(burn T)": fracB, "routeB_neutron_energy_fraction": nB},
}
# route A needs a standing T stock to feed half the He3 by decay
P_DHe3_share = 1 - fracA
he3_rate = kg_per_GWfus_yr * P_DHe3_share                         # kg He3/yr burned per GW total fusion
out["He3"]["self_breeding"]["routeA_T_stored_kg_per_GWfus_total"] = 0.5 * he3_rate / lam_T * (M_T / M_HE3)


# ---------------- review issue 2: per-plant He-3 demand vs supply, and the combined Q_eng of a
# D-He3 plant fed by D-D breeder plants in the same ST host (same H_98 and closure).
dh_thr = [r for r in dh["H_for_Qeng_target"] if r["C_syn"] == 1.0 and r["Q_target"] == 1.0]
out["He3"]["per_plant_at_Qeng1_threshold"] = [
    {"set": r["set"], "H": r["H_needed"], "P_fus_MW": r["at"]["P_fus"], "He3_burn_kg_yr": r["at"]["He3_burn_kg_yr"],
     "He3_net_kg_yr_DDn_credit": r["at"]["He3_net_kg_yr_DDn_credit"],
     "plants_supported_now": annual_now_kg / r["at"]["He3_net_kg_yr_DDn_credit"],
     "plants_supported_potential": annual_potential_kg / r["at"]["He3_net_kg_yr_DDn_credit"]}
    for r in dh_thr if r["at"] is not None]

# D-He3 plant states (base ash only), identical grid to dhe3_st.py
ASH_BASE = (0.03, 0.03, 0.005)
st_d = [dict(Ti0=t, r=r, beta=b, x=x) for t in DHE3_TI for r in DHE3_RR for b in DHE3_BETA for x in DHE3_XS]
Sd = run_states(st_d, lambda st: dhe3_fractions(st["x"], *ASH_BASE), brems="rider")
rate = lambda S, k: S["P_" + k] / (Q[k] * MEV)                    # reactions / s
# breeder: route A = pure D, bred He-3 pumped out (x=0), D-D(p) tritium pumped out and stored to decay
#          -> every D-D reaction yields one He-3; route B = T kept at its burn equilibrium (catalysed in T
#          only), He-3 pumped out -> only D-D(n) yields He-3.  Breeder ash [N] assumption, generous:
#          route A (f_alpha, f_p, f_Be) = (0, 0.02, 0.005), route B (0.005, 0.02, 0.005).
ASH_BR = {"A": (0.0, 0.02, 0.005), "B": (0.005, 0.02, 0.005)}
TI_BR = np.arange(30, 201, 10.0)
RR_BR = np.round(np.arange(0.5, 1.001, 0.05), 2)
br = {}
for route in ("A", "B"):
    sts = [dict(Ti0=t, r=r, beta=b, x=0.0, xT=(0.0 if route == "A" else catdd_x(t)[1]))
           for t in TI_BR for r in RR_BR for b in BETA]
    Sb = run_states(sts, lambda st, a=ASH_BR[route]: catdd_frac(st, a), brems="rider")
    Nb = rate(Sb, "DDn") + (rate(Sb, "DDp") if route == "A" else 0.0)    # He-3 atoms/s bred
    br[route] = (Sb, Nb)


def pareto(a, b):
    """indices of points with no other point having a>= and b<= (one strictly)."""
    o = np.lexsort((-a, b))               # by b ascending, then a descending
    keep, amax = [], -np.inf
    for i in o:
        if a[i] > amax:
            keep.append(i)
            amax = a[i]
    return np.array(keep, int)


def combined(Hm, route, dmask, fch_d, bmask_fn, fch_b, csyn=1.0):
    """max over (D-He3 state, breeder state) of Q_c = (A1 + D1 a2)/(B1 + D1 b2)."""
    p = dict(BASE, H_max=Hm, C_syn=csyn)
    Rd = post(Sd, p)
    md = Rd["ok"] & (Rd["H"] <= Hm) & (Rd["f_ch"] <= fch_d) & dmask[:, None]
    if not md.any():
        return None
    Sb, Nb = br[route]
    Rb = post(Sb, dict(p, ion_aux=True))         # breeder may heat its ions with auxiliary power
    mb = Rb["ok"] & (Rb["H"] <= Hm) & (Rb["f_ch"] <= fch_b) & bmask_fn(Sb)[:, None]
    if not mb.any():
        return None
    a2 = (Rb["P_gross"] / Nb[:, None])[mb]
    b2 = (Rb["P_rec"] / Nb[:, None])[mb]
    ib = np.argwhere(mb)
    k = pareto(a2, b2)
    a2, b2, ib = a2[k], b2[k], ib[k]
    cred = rate(Sd, "DDn") + (rate(Sd, "DDp") if route == "A" else 0.0)
    D1 = np.maximum(rate(Sd, "DHe3") - cred, 0.0)[:, None] * np.ones_like(Rd["H"])
    A1, B1 = Rd["P_gross"][md], Rd["P_rec"][md]
    D1 = D1[md]
    Qc = (A1[:, None] + D1[:, None] * a2[None, :]) / (B1[:, None] + D1[:, None] * b2[None, :])
    i, j = np.unravel_index(np.argmax(Qc), Qc.shape)
    idd = np.argwhere(md)[i]
    bi, bj = ib[j]
    Pd = Sd["P_fus"][idd[0]]
    Pb_per = Sb["P_fus"][bi] / Nb[bi]                 # breeder fusion W per He-3 atom/s
    n_br = D1[i] * Pb_per / Sb["P_fus"][bi]           # number of breeder plants of this size
    res = {"Q_eng_combined": float(Qc[i, j]),
           "DHe3_alone_Q_eng": float(Rd["Q_eng"][tuple(idd)]),
           "DHe3": {"Ti0": float(Sd["Ti0"][idd[0]]), "r": float(Sd["r"][idd[0]]), "x": float(Sd["x"][idd[0]]),
                    "Rw": float(RW[idd[1]]), "P_fus_MW": Pd / 1e6, "f_ch": float(Rd["f_ch"][tuple(idd)])},
           "breeder": {"Ti0": float(Sb["Ti0"][bi]), "r": float(Sb["r"][bi]), "beta": float(Sb["beta"][bi]),
                       "Rw": float(RW[bj]), "P_fus_MW": Sb["P_fus"][bi] / 1e6, "Q_eng_alone": float(Rb["Q_eng"][bi, bj]),
                       "He3_kg_yr": Nb[bi] * YEAR * M_HE3, "f_ch": float(Rb["f_ch"][bi, bj])},
           "breeder_plants_per_DHe3_plant": float(n_br),
           "breeder_fusion_share": float(n_br * Sb["P_fus"][bi] / (n_br * Sb["P_fus"][bi] + Pd))}
    if route == "A":   # standing T stock: all D-D(p) T of breeders + D-He3 plant, decaying at lam_T
        Tps = n_br * rate(Sb, "DDp")[bi] + rate(Sd, "DDp")[idd[0]]
        res["T_stock_kg"] = float(Tps / (lam_T / YEAR) * M_T)
    return res


CSETS = {"strict Te=Ti": (Sd["r"] == 1.0, 1.0, lambda S: S["r"] == 1.0, 1.0),
         "f_ch<=0.35": (np.ones(len(st_d), bool), 0.35, lambda S: np.ones(len(S["r"]), bool), 0.35),
         "any f_ch<=1": (np.ones(len(st_d), bool), 1.0, lambda S: np.ones(len(S["r"]), bool), 1.0)}
comb = {"note": "Q_c = (A1 + D1 a2)/(B1 + D1 b2): A1,B1 gross electric and recirculating power of the D-He3 "
                "plant, D1 its net He-3 demand (atoms/s), a2,b2 gross and recirculating power per bred He-3 "
                "atom/s of the breeder (Pareto set). Breeders run at the same H_max and constraint set.",
        "rows": [], "H_for_Qc1": {}}
HG = np.round(np.arange(1.5, 4.001, 0.05), 2)
for route in ("A", "B"):
    for lab, (dm, fd, bm, fb) in CSETS.items():
        first = None
        for Hm in HG:
            r = combined(Hm, route, dm, fd, bm, fb)
            if Hm in (1.5, 2.0, 2.5, 3.0):
                comb["rows"].append({"route": route, "set": lab, "H_max": float(Hm), **({} if r is None else r)})
            if r is not None and r["Q_eng_combined"] >= 1.0 and first is None:
                first = {"H": float(Hm), **r}
        comb["H_for_Qc1"][f"route {route} | {lab}"] = first
out["He3"]["self_breeding_combined"] = comb


def clean(o):
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(f"{float(o):.5g}")
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.str_):
        return str(o)
    return o


json.dump(clean(out), open("results/fuels.json", "w"), indent=1)
c = out["catalysed_DD"]
print("x(He3,T) at 30/80/150:", [(round(a["x_He3"], 3), round(a["x_T"], 5)) for a in c["x_He3_T_vs_Ti0"] if a["Ti0"] in (30, 80, 150)])
for r in c["by_H_max"]:
    print("CATDD H", r["H_max"], {k: (None if v is None else {q: round(v[q], 3) if isinstance(v[q], float) else v[q] for q in ("Q_eng", "Ti0", "r", "beta", "Rw", "f_ch", "P_fus", "neutron_frac", "P_CD", "P_x")}) for k, v in r.items() if k != "H_max"})
print("CATDD min H no extra heat", {q: c["min_H_noextraheat"][q] for q in ("H", "Ti0", "r", "beta", "Rw", "Q_eng")} if c["min_H_noextraheat"] else None)
print("CATDD H for Qeng>=1", c["H_for_Qeng>=1"])
h = out["He3"]
for k in ("kg_He3_per_GW_fusion_yr", "P_e_net_MW", "kg_He3_per_GWe_net_yr", "terrestrial_annual_kg_now_est",
          "GW_fusion_supported_by_annual_terrestrial", "GW_fusion_yr_in_700kg_reserve",
          "tritium_inventory_kg_to_decay_feed_1GWfus", "NASA_M3_miners_per_GWfus"):
    print(k, h[k])
print(h["self_breeding"])
print("current/potential kg/yr", annual_now_kg, annual_potential_kg, "GW", annual_now_kg / kg_per_GWfus_yr, annual_potential_kg / kg_per_GWfus_yr)
for r in h["per_plant_at_Qeng1_threshold"]:
    print("PLANT", r)
for r in comb["rows"]:
    print("COMB", r["route"], r["set"], r["H_max"], {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in ("Q_eng_combined", "DHe3_alone_Q_eng", "breeder_plants_per_DHe3_plant", "breeder_fusion_share", "T_stock_kg")},
          r.get("breeder", {}).get("Q_eng_alone"), r.get("breeder", {}).get("P_fus_MW"))
for k, v in comb["H_for_Qc1"].items():
    print("QC1", k, None if v is None else (v["H"], round(v["Q_eng_combined"], 3), round(v["breeder_fusion_share"], 3), v.get("T_stock_kg")))
