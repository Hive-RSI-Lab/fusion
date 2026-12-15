"""Benchmarks of the numpy model against published D-He3 results.

Writes results/benchmarks.json and results/benchmarks.csv.
"""
import json
import csv
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from physics import sigv_bh, MEV, tau_ipb98, ip_from_q95, p_syn_albajar
from plasma import evaluate, dhe3_fractions

out = {"reactivity": {}, "snyder1994": [], "mitarai2005": [], "round1_critic": []}

# --- 1. reactivity spot values (hand check against well-known Bosch-Hale values)
out["reactivity"] = {
    "DT_10keV_m3s": float(sigv_bh("DT", 10.0)), "DT_10keV_BH_table": 1.136e-22,
    "DHe3_100keV_m3s": float(sigv_bh("DHe3", 100.0)),
    "DDn_50keV_m3s": float(sigv_bh("DDn", 50.0)), "DDp_50keV_m3s": float(sigv_bh("DDp", 50.0)),
}

# --- 2. Snyder, Herrmann & Fisch 1994 local fusion power density (W/cm^3 = MW/m^3)
# Two Maxwellians with T_D != T_He3: the relative-velocity distribution is Maxwellian at
# T_eff = (m_He3 T_D + m_D T_He3)/(m_D + m_He3) (exact for the rate), so the single-T
# Bosch-Hale rate is evaluated at T_eff. Case 3 lists T_D 72.7 and T_He3 75.2 keV [M].
mD, mH = 2.0141, 3.0160
for case, TD, TH, nD, nHe, Pref in [("case1 Te=54.2", 54.9, 54.9, 1.06e20, 1.06e20, 2.21),
                                     ("case3 hot-ion Te=46.6", 72.7, 75.2, 1.12e20, 1.12e20, 4.24)]:
    Teff = (mH * TD + mD * TH) / (mD + mH)
    P = nD * nHe * sigv_bh("DHe3", Teff) * 18.35 * MEV / 1e6
    P_TD = nD * nHe * sigv_bh("DHe3", TD) * 18.35 * MEV / 1e6
    out["snyder1994"].append({"case": case, "T_D_keV": TD, "T_He3_keV": TH, "T_eff_keV": Teff,
                              "P_f_model_MWm3": P, "P_f_paper_MWm3": Pref, "ratio": P / Pref,
                              "ratio_if_T_D_for_both (round-2 v1)": P_TD / Pref})

# --- 3. Mitarai 2005 ARIES-meeting HAT reactor (R=7.5, a=3.2, V=3031 m^3 -> kappa=2.0,
#        B0 = 5-6.5 T; 6.5 T reproduces the listed <beta>=13.7 %), alpha_n = alpha_T = 1.
geomM = dict(R=7.5, a=3.2, kappa=2.0, B=6.5)
mit_cases = [
    # name, n0, Ti0, Te0, Reff, nD:nHe3, fash, fBe, P_f paper, which P_f it is, Pn paper, Pb,
    #   Ps term 1 (to wall), Ps term 2 (for energy conversion; None = blank in the table), Pie
    # HAT and density limit come from the design tables (P_f = total, P_n listed separately);
    # the proper/improper cases are the electron-balance worked examples, where P_f is the
    # charged power ("2323-60 MW(neutron)") and Ps is written as two terms (148.3+165, 325+112).
    ("HAT design", 3.4e20, 100.0, 100 / 1.5, 0.95, (0.46, 0.54), 0.057, 0.02, 3000, "total", 75, 958, 347, None, None),
    ("proper case", 3.08e20, 98.0, 65.3, 0.99, (0.46, 0.54), 0.057, 0.02, 2170, "charged", 60, 792, 148.3, 165, 1798),
    ("improper case", 3.62e20, 83.5, 55.6, 0.90, (0.46, 0.54), 0.057, 0.02, 2263, "charged", 60, 952, 325, 112, 2800),
    ("density limit", 1.86e20, 87.0, 58.0, 0.95, (0.6, 0.4), 0.062, 0.02, 660, "total", 47, 245, 215, None, None),
]
rows = []
for name, n0, Ti, Te, Rw, (d, h), fa, fBe, Pf, kind, Pn, Pb, Ps1, Ps2, Pie in mit_cases:
    fr = dhe3_fractions(h / d, fa, 0.0, fBe)
    o = evaluate(geomM, n0, Ti, Te, fr, an=1.0, aT=1.0, Rw=Rw)
    Pf_model = (o["P_fus"] if kind == "total" else o["P_ch"]) / 1e6
    Ps_tot = Ps1 + (Ps2 or 0.0)
    rec = {"case": name, "Zeff_model": o["Zeff"], "beta_t_model": o["beta_t"],
           "P_f_kind": kind, "P_f_model": Pf_model, "P_f_paper": Pf, "P_f_ratio": Pf_model / Pf,
           "P_n_model": o["P_n"] / 1e6, "P_n_paper": Pn,
           "P_br_stott": o["P_br_stott"] / 1e6, "P_br_rider": o["P_br_rider"] / 1e6, "P_br_paper": Pb,
           "P_syn_model": o["P_syn"] / 1e6, "P_syn_paper_term1": Ps1, "P_syn_paper_term2": Ps2,
           "P_syn_paper_sum": Ps_tot, "P_syn_ratio_term1": o["P_syn"] / 1e6 / Ps1,
           "P_syn_ratio_sum": o["P_syn"] / 1e6 / Ps_tot,
           "P_ie_model": o["P_ie"] / 1e6, "P_ie_paper": Pie}
    # wall reflectivity at which Albajar would match the paper's full synchrotron sum
    lo, hi = 0.0, 0.99999
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if p_syn_albajar(7.5, 3.2, 2.0, 6.5, n0, Te, mid, 1.0, 1.0) / 1e6 > Ps_tot:
            lo = mid
        else:
            hi = mid
    rec["Rw_to_match_paper_sum"] = 0.5 * (lo + hi)
    if name == "HAT design":
        # confinement normalisation check: paper lists tau_E = 7.2 s at HH = 2.0 (Ip = 40 MA).
        # tau_E = W / (P_f,charged - P_b - P_s), the same convention used in dhe3_st.py.
        W = o["W_i"] + o["W_e"]
        Pnet = o["P_ch"] - o["P_br_rider"] - o["P_syn"]
        tau98 = tau_ipb98(40.0, 6.5, Pnet / 1e6, o["ne_line"] / 1e19, o["M"], 7.5, 3.2, 2.0)
        Pnet_paper = (3000 - 75 - 958 - 347) * 1e6
        tau98_p = tau_ipb98(40.0, 6.5, Pnet_paper / 1e6, o["ne_line"] / 1e19, o["M"], 7.5, 3.2, 2.0)
        rec.update(W_MJ=W / 1e6, P_net_model=Pnet / 1e6, tauE_model=W / Pnet, tau98_model=tau98,
                   HH_model=(W / Pnet) / tau98, tauE_with_paper_powers=W / Pnet_paper,
                   HH_with_paper_powers=(W / Pnet_paper) / tau98_p, tauE_paper=7.2, HH_paper=2.0)
    out["mitarai2005"].append(rec)
    rows.append(rec)

# --- 4. Round-1 critic ST table (internal cross-check, not a published result)
geomST = dict(R=3.0, a=1.875, kappa=2.5, B=4.3)
fr = dhe3_fractions(1.0, 0, 0, 0)
o = evaluate(geomST, 2e20, 100, 100, fr, Rw_list=[0.8, 0.9, 0.95, 0.99])
out["round1_critic"] = {"P_fus_model": o["P_fus"] / 1e6, "P_fus_r1": 369,
                        "P_br_stott": o["P_br_stott"] / 1e6, "P_br_rider": o["P_br_rider"] / 1e6, "P_br_r1": 107,
                        "P_syn_model_Rw_.8/.9/.95/.99": list(o["P_syn"] / 1e6), "P_syn_r1": [207, 155, 115, 55],
                        "Ip_q95_4_MA": ip_from_q95(4.0, 3.0, 1.875, 2.5, 0.4, 4.3), "Ip_r1_MA": 57}

with open("results/benchmarks.json", "w") as f:
    json.dump(out, f, indent=1, default=float)
with open("results/benchmarks.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=sorted({k for r in rows for k in r}))
    w.writeheader()
    for r in rows:
        w.writerow(r)

print("Snyder:", [(r["case"], round(r["T_eff_keV"], 2), round(r["ratio"], 3), round(r["ratio_if_T_D_for_both (round-2 v1)"], 3)) for r in out["snyder1994"]])
for r in rows:
    print(r["case"], {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "case"})
print("round1:", out["round1_critic"])
