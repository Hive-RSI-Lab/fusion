"""p-11B check: laser-driven yields (incl. 'avalanche' claims), thick-target
ceiling from stopping powers, avalanche multiplication needed, thermal p-B
window benchmark (arXiv 2601.00241), and electrostatic / Orbitron energy balance.
Writes results/pb11.json and results/pb11_laser.csv.  Tags: [M] measured,
[X] source-modelled, [N] new (this code)."""
import os, sys, csv, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from physics import (E_CH, MEV, AMU, sigma_pb, sigv_pb, brems_rider, brems_stott,
                     p_ie, stix_Ec, lnlambda_e, Q)

os.makedirs("results", exist_ok=True)
NA = 6.02214076e23
EPS0 = 8.8541878128e-12
Y_PB = Q["pB"]                       # MeV per reaction, 3 alphas
ALPHA_PER_J_BREAKEVEN = 3.0 / (Y_PB * MEV)   # alphas per joule for fusion energy = driver energy
M_P, M_B11 = 1.007276, 11.009305
CM_FROM_LAB = M_B11 / (M_P + M_B11)  # E_cm = 0.9162 E_lab (proton on rest 11B)


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return float(o)
    if isinstance(o, np.ndarray):
        return [clean(v) for v in o.tolist()]
    if isinstance(o, float) and not np.isfinite(o):
        return None
    return o


out = {"breakeven_alpha_per_J_Qsci1": ALPHA_PER_J_BREAKEVEN}

# ---------------------------------------------------------------- 1. laser shots
ETA_L = [0.1, 0.15, 0.2]      # laser wall-plug, assumption [N] scan (DPSSL 0.1-0.2)
ETA_TH = [0.4, 0.45, 0.6]     # heat-to-electric (0.6 = optimistic direct alpha conversion)
need = {f"etaL{el}_etath{et}": ALPHA_PER_J_BREAKEVEN / (el * et) for el in ETA_L for et in ETA_TH}
out["alpha_per_J_for_Qeng1"] = need
need_ref = ALPHA_PER_J_BREAKEVEN / (0.2 * 0.45)   # reference: eta_L 0.2, eta_th 0.45
need_lo = min(need.values())

rows = []
with open("data/pb_laser.csv") as f:
    lines = [l for l in f if not l.startswith("#")]
for r in csv.DictReader(lines):
    EJ = float(r["laser_J_on_target"]) if r["laser_J_on_target"] else np.nan
    if r["alpha_per_J_reported"]:
        apj = float(r["alpha_per_J_reported"])
        how = "reported per J"
    elif r["alpha_total"]:
        apj = float(r["alpha_total"]) / EJ
        how = "total / laser J"
    else:
        apj = 4 * np.pi * float(r["alpha_per_sr"]) / EJ
        how = "4 pi x per-sr / laser J [N isotropy]"
    Qsci = apj / ALPHA_PER_J_BREAKEVEN
    rows.append({"label": r["label"], "year": int(r["year"]), "tag": r["tag"],
                 "laser_J": EJ, "alpha_per_J": apj, "method": how,
                 "Q_sci": Qsci,
                 "gap_to_breakeven": ALPHA_PER_J_BREAKEVEN / apj,
                 "gap_to_Qeng1_ref": need_ref / apj,
                 "gap_to_Qeng1_best_case": need_lo / apj,
                 "Q_eng_ref": Qsci * 0.2 * 0.45, "url": r["url"]})
with open("results/pb11_laser.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    for r in rows:
        w.writerow({k: (f"{v:.4g}" if isinstance(v, float) else v) for k, v in r.items()})
verified = [r for r in rows if r["tag"] == "M"]
best = max(verified, key=lambda r: r["alpha_per_J"])
best_any = max(rows, key=lambda r: r["alpha_per_J"])
out["laser"] = {"rows": rows,
                "best_verified": {k: best[k] for k in ("label", "alpha_per_J", "Q_sci", "gap_to_breakeven", "gap_to_Qeng1_ref")},
                "best_including_unverified": {k: best_any[k] for k in ("label", "alpha_per_J", "Q_sci", "gap_to_breakeven", "gap_to_Qeng1_ref")},
                "Qeng1_alpha_per_J_ref_etaL0.2_etath0.45": need_ref,
                "Qeng1_alpha_per_J_most_lenient": need_lo}

# ------------------------------------------- 2. thick-target (in-target) ceiling
d = np.loadtxt("data/pstar_carbon.csv", delimiter=",", skiprows=2)
E_tab, S_C = d[:, 0], d[:, 3]                  # MeV, MeV cm^2/g (carbon, PSTAR [M])
ZA_C = 6 / 12.011
targets = {
    # name: (Z/A of material, 11B atoms per gram)
    "natB": (5 / 10.811, 0.801 * NA / 10.811),
    "BN": (12 / 24.818, 0.801 * NA / 24.818),
    "pure11B": (5 / 11.009, NA / 11.009),
}
E_lab = np.linspace(0.05, 10.0, 4000)          # MeV
tt = {}
for name, (za, n_per_g) in targets.items():
    S = np.exp(np.interp(np.log(E_lab), np.log(E_tab), np.log(S_C))) * za / ZA_C   # Bethe Z/A scaling [N]
    sig_cm2 = sigma_pb(CM_FROM_LAB * E_lab) * 1e-24
    dP = n_per_g * sig_cm2 / S                  # reactions per MeV of proton path
    P = np.concatenate([[0.0], np.cumsum(0.5 * (dP[1:] + dP[:-1]) * np.diff(E_lab))])
    apj = 3 * P / (E_lab * MEV)                 # alphas per joule of proton energy
    gain = P * Y_PB / E_lab
    i = int(np.argmax(apj))
    tt[name] = {"P_at_1MeV": float(np.interp(1.0, E_lab, P)),
                "P_at_2MeV": float(np.interp(2.0, E_lab, P)),
                "P_at_5MeV": float(np.interp(5.0, E_lab, P)),
                "best_E_MeV": float(E_lab[i]), "best_alpha_per_J_proton": float(apj[i]),
                "best_energy_gain": float(gain[i]),
                "alpha_per_J_laser_F0.05": float(0.05 * apj[i]),
                "alpha_per_J_laser_F1": float(apj[i])}
out["thick_target"] = tt
out["thick_target_benchmark"] = {
    "source": "Giuffrida et al. PRE 101 013204 (2020) Fig. 7b, 1 MeV proton in BN: P ~ 1e-5 to 1e-4 [X]",
    "model_P_1MeV_BN": tt["BN"]["P_at_1MeV"],
    "within_band": bool(1e-5 <= tt["BN"]["P_at_1MeV"] <= 1e-4)}

# -------------------------------------------------------- 3. avalanche needed
ceil = tt["BN"]["best_alpha_per_J_proton"]
F_real = 0.05                        # laser-to-proton conversion, Giuffrida 2020 [X]
M_needed_ref = need_ref / (F_real * ceil)
M_needed_F1 = need_ref / ceil
k_belloni = 1e-2                      # Belloni et al. PPCF 63 055020 (2021) k_inf ~ 1e-2 [X]
out["avalanche"] = {
    "thick_target_ceiling_BN_alpha_per_J_proton": ceil,
    "multiplier_needed_F0.05": M_needed_ref,
    "multiplier_needed_F1": M_needed_F1,
    "k_needed_F0.05": 1 - 1 / M_needed_ref,
    "k_needed_F1": 1 - 1 / M_needed_F1,
    "Belloni_k_inf": k_belloni,
    "Belloni_multiplier": 1 / (1 - k_belloni),
    "best_shot_over_F0.05_ceiling": best["alpha_per_J"] / (F_real * ceil),
    "best_shot_over_F1_ceiling": best["alpha_per_J"] / ceil,
}

# ----------------------------------- 4. thermal p-B window (benchmark, 2601.00241)
ne = 1e20
f1, f2 = 0.5, 0.1
Zeff = (f1 * 1 + f2 * 25) / 1.0
ions = [(f1 * ne, 1.007, 1), (f2 * ne, 11.009, 5)]
Tgrid = np.arange(100.0, 801.0, 5.0)           # keV
sv = sigv_pb(Tgrid)
Pf = f1 * f2 * ne ** 2 * sv * Y_PB * MEV


def te_balance(Ti, brem, xmult=1.0, ion_list=None):
    il = ions if ion_list is None else ion_list
    lo, hi = 0.5, Ti
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if xmult * p_ie(ne, m, Ti, il) - brem(ne, m, Zeff) > 0:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


win = {}
# xmult: multiplier on the NRL (non-relativistic) e-i exchange rate. The paper cites
# Braginskii's single-ion nu (its Eq. 11, ref. [45]) without stating how the two ion species
# enter; multipliers below 1 (weaker exchange) are scanned here, and section 4b scans the
# multiplier finely to find the value that reproduces the paper's window [N].
for nm, brem, xm in (("rider", brems_rider, 1.0), ("stott", brems_stott, 1.0),
                     ("rider_x0.7", brems_rider, 0.7), ("rider_x0.5", brems_rider, 0.5),
                     ("rider_x0.3", brems_rider, 0.3)):
    Te = np.array([te_balance(t, brem, xm) for t in Tgrid])
    Pb = brem(ne, Te, Zeff)
    ratio = Pf / Pb
    ratio_eq = Pf / brem(ne, Tgrid, Zeff)
    above = Tgrid[ratio > 1]
    j = int(np.argmax(ratio))
    win[nm] = {"window_keV": [float(above.min()), float(above.max())] if above.size else None,
               "peak_T_keV": float(Tgrid[j]), "peak_Te_keV": float(Te[j]),
               "peak_Pfus_over_Pbrem": float(ratio[j]),
               "max_ratio_if_Te_eq_Ti": float(ratio_eq.max())}
out["thermal_pB_window"] = {"benchmark": "arXiv 2601.00241: window T ~ 170-380 keV, closes if Te = Ti [X]",
                            "f1": f1, "f2": f2, "Zeff": Zeff, **win}


# ---------------- 4b. review issue 4: which exchange strength reproduces the paper's window?
def window_for(xm=1.0, il=None, brem=brems_rider):
    Te = np.array([te_balance(t, brem, xm, il) for t in Tgrid])
    ratio = Pf / brem(ne, Te, Zeff)
    above = Tgrid[ratio > 1]
    j = int(np.argmax(ratio))
    return (None if not above.size else [float(above.min()), float(above.max())]), Te, ratio, j


sumZ2m = lambda il: sum(n * Z ** 2 / A for n, A, Z in il) / ne
ref_sum = sumZ2m(ions)
fine = []
for xm in np.round(np.arange(0.10, 1.001, 0.02), 2):
    w, Te_, ratio_, j = window_for(xm)
    fine.append({"xmult": float(xm), "window_keV": w, "peak_ratio": float(ratio_[j]), "peak_T": float(Tgrid[j])})
PAPER = (170.0, 380.0)
cands = [r for r in fine if r["window_keV"]]
bestfit = min(cands, key=lambda r: abs(r["window_keV"][0] - PAPER[0]) + abs(r["window_keV"][1] - PAPER[1])) if cands else None
xm_closes = max([r["xmult"] for r in fine if r["window_keV"]], default=None)
# single-ion readings of a Braginskii nu_ei (how the paper might have entered the ion mix)
m_mean = (f1 * 1.007 + f2 * 11.009) / (f1 + f2)
variants = {"NRL sum over p and B (this model)": ions,
            "boron only (Z=5, n_B)": [(f2 * ne, 11.009, 5)],
            "proton only (Z=1, n_p)": [(f1 * ne, 1.007, 1)],
            "mean ion Z=Zeff=3, A=2.67, n=ne/3": [(ne / Zeff, m_mean, Zeff)],
            "mean ion Z=ne/ni=1.67, A=2.67, n=ni": [((f1 + f2) * ne, m_mean, ne / ((f1 + f2) * ne))]}
var = {}
for nm, il in variants.items():
    w, Te_, ratio_, j = window_for(1.0, il)
    var[nm] = {"exchange_vs_two_species_sum": sumZ2m(il) / ref_sum, "window_keV": w,
               "peak_ratio": float(ratio_[j]), "peak_T": float(Tgrid[j]), "peak_Te": float(Te_[j])}
# confinement needed inside the reproduced window (paper ignores synchrotron and transport):
# W = 1.5 (ne Te + n_i Ti) e, tau_E = W / (P_fus - P_brem), n_e tau_E [N]
def need_for(xm=1.0, il=None):
    w, Te_, ratio_, j = window_for(xm, il)
    if w is None:
        return None
    ni = (f1 + f2) * ne
    W = 1.5 * (ne * Te_ + ni * Tgrid) * 1e3 * E_CH
    net = Pf - brems_rider(ne, Te_, Zeff)
    tau = np.where(net > 0, W / np.where(net > 0, net, 1.0), np.inf)
    k = int(np.argmin(tau))
    return {"xmult": xm, "window_keV": w, "T_keV": float(Tgrid[k]), "Te_keV": float(Te_[k]),
            "tauE_s_at_1e20": float(tau[k]), "ne_tauE_m3s": float(ne * tau[k]),
            "nT_tauE_keV_s_m3": float(ne * tau[k] * Tgrid[k])}


need = {"note": "ignition-like requirement P_fus - P_brem >= W/tau_E at n_e = 1e20, synchrotron neglected "
                "(as in the paper); best tau_E over the window",
        "best_fit_xmult": need_for(bestfit["xmult"]) if bestfit else None,
        "xmult_0.3": need_for(0.3), "xmult_0.2": need_for(0.2), "xmult_0.1": need_for(0.1),
        "boron_only_exchange": need_for(1.0, variants["boron only (Z=5, n_B)"])}
out["thermal_pB_reproduction"] = {"paper_window_keV": PAPER, "fine_xmult_scan": fine, "best_fit": bestfit,
                                  "largest_xmult_with_window": xm_closes, "single_ion_variants": var,
                                  "tauE_needed_in_reproduced_window": need,
                                  "conclusion": "No single exchange multiplier reproduces the paper's closed 170-380 keV "
                                                "window peaking near 250 keV: our P_fus/P_brem ratio peaks at 340-440 keV "
                                                "and stays open to 800 keV once a window opens. Reactivity (the paper's own "
                                                "Table 1 S-factor, coded in physics.S_pb), composition (f1 1/2, f2 1/10), "
                                                "Rider bremsstrahlung (Eq. 10) and the balance P_trans = P_brem (Eq. 12) are "
                                                "the same as the paper's, so the remaining difference is the paper's "
                                                "nu_trans (its ref. [45] Eq. 2.17, not stated), which must have a different "
                                                "Te dependence from NRL, not just a different prefactor. Even with exchange "
                                                "cut to 0.1x, the required n_e*tau_E is ~6e21 m^-3 s (~58 s at 1e20)."}

# --------------------------------------------- 5. electrostatic / Orbitron
E_cm = np.linspace(0.05, 3.0, 600)            # MeV
b0 = 5 * E_CH ** 2 / (4 * np.pi * EPS0 * 2 * E_cm * MEV)   # 90-degree impact parameter, m
sig_f = sigma_pb(E_cm) * 1e-28
iec = {}
for lnL in (5, 10, 20):
    s90 = 8 * np.pi * b0 ** 2 * lnL
    G = sig_f * Y_PB / (s90 * E_cm)
    k = int(np.argmax(G))
    iec[f"lnL{lnL}"] = {"G_max": float(G[k]), "E_cm_MeV": float(E_cm[k])}
s90_single = np.pi * b0 ** 2                   # optimistic single hard-collision only
G1 = sig_f * Y_PB / (s90_single * E_cm)
iec["single_scatter_only"] = {"G_max": float(G1.max()), "E_cm_MeV": float(E_cm[int(np.argmax(G1))])}
eta_th = 0.45
for key in list(iec):
    iec[key]["eta_recirc_needed_Qeng1"] = 1 - eta_th * iec[key]["G_max"]
out["iec_coulomb"] = iec

# space-charge-limited non-neutral core: n_max = 6 eps0 phi / (e r^2)
sc = {}
for phi_kV in (100, 300, 1000):
    for r_cm in (0.1, 1.0, 10.0):
        r = r_cm * 1e-2
        nq = 6 * EPS0 * phi_kV * 1e3 / (E_CH * r ** 2)   # charge-number density limit
        n_each = nq / 6                                   # n_p = n_B, charge p + 5 B
        E_lab_p = 0.675                                   # MeV lab = 0.62 MeV CM, near the 0.6 MeV resonance
        v = np.sqrt(2 * E_lab_p * MEV / (M_P * AMU))
        P = n_each ** 2 * sigma_pb(CM_FROM_LAB * E_lab_p) * 1e-28 * v * Y_PB * MEV * (4 / 3) * np.pi * r ** 3
        sc[f"phi{phi_kV}kV_r{r_cm}cm"] = {"n_max_m3": nq, "P_fus_W": P}
out["iec_space_charge"] = sc

# neutralised (Orbitron-like, electrons present): beam proton slowing in hot electrons + boron
neut = []
E0 = 0.675   # MeV lab: E_cm ~ 0.62 MeV resonance
EE = np.linspace(0.005, E0, 2000)
v_E = np.sqrt(2 * EE * MEV / (M_P * AMU))
for Te in (1, 3, 10, 30, 100, 200):
    ne_ = 1e20
    nB = ne_ / 5                                  # pure boron background maximises n_B / n_e
    ionsB = [(nB, 11.009, 5)]
    lnL = lnlambda_e(ne_, Te)
    tau_s = 6.27e8 * 1.007 * (Te * 1e3) ** 1.5 / (ne_ * 1e-6 * lnL)   # NRL, s
    Ec = stix_Ec(Te, 1.007, ionsB, ne_) * 1e-3   # MeV
    dEdt = 2 * EE / tau_s * (1 + (Ec / EE) ** 1.5)   # MeV/s, Stix drag electrons + ions
    rate = nB * sigma_pb(CM_FROM_LAB * EE) * 1e-28 * v_E   # reactions/s
    Preac = np.trapezoid(rate / dEdt, EE)
    neut.append({"Te_keV": Te, "tau_s_s": tau_s, "Ec_keV": Ec * 1e3,
                 "reactions_per_proton": Preac, "G_beam": Preac * Y_PB / E0,
                 "Qeng_if_eta_inj0.6_eta_th0.45": 0.45 * 0.6 * (1 + Preac * Y_PB / E0)})
out["neutralised_beam_target"] = neut

# Fancher 2018 (UW IEC) record: 3.8e8 n/s D-D at 200 kV 100 mA [M from thesis, earlier read]
n_rate, V, I = 3.8e8, 200e3, 0.1
fus = 2 * n_rate                               # n branch ~ half of D-D
P_f = fus * 0.5 * (3.27 + 4.03) * MEV
out["fancher_iec"] = {"P_in_W": V * I, "P_fus_W": P_f, "Q_sci": P_f / (V * I)}

with open("results/pb11.json", "w") as f:
    json.dump(clean(out), f, indent=1)

# ----------------------------------------------------------- console summary
print(f"breakeven alpha/J = {ALPHA_PER_J_BREAKEVEN:.3e}; Q_eng=1 needs {need_ref:.3e} (etaL .2, eta_th .45), lenient {need_lo:.3e}")
for r in rows:
    print(f"  {r['label']:28s} {r['tag']} alpha/J {r['alpha_per_J']:.2e}  Q_sci {r['Q_sci']:.1e}  gap(Qeng1) {r['gap_to_Qeng1_ref']:.1e}")
for k, v in tt.items():
    print(f"thick {k}: P(1MeV) {v['P_at_1MeV']:.2e} P(2) {v['P_at_2MeV']:.2e} P(5) {v['P_at_5MeV']:.2e} best E {v['best_E_MeV']:.2f} a/J {v['best_alpha_per_J_proton']:.2e} gain {v['best_energy_gain']:.2e}")
print("avalanche", {k: f"{v:.3g}" for k, v in out["avalanche"].items()})
print("window", win)
print("REPRO best", bestfit, "largest xmult with window", xm_closes)
for k, v in var.items():
    print("REPRO var", k, v)
print("REPRO need", need)
print("iec", iec)
print("space charge", {k: f"{v['P_fus_W']:.2e}" for k, v in sc.items()})
for n in neut:
    print(f"neut Te {n['Te_keV']}: Ec {n['Ec_keV']:.0f} keV reac/p {n['reactions_per_proton']:.2e} G {n['G_beam']:.3f} Qeng {n['Qeng_if_eta_inj0.6_eta_th0.45']:.3f}")
print("fancher", out["fancher_iec"])
