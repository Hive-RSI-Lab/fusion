"""Refutation of c5-catdd-classical-beta1 (wall C5 refuter, round c1).

Run from the repo root:  .envs/sys/bin/python research/invent/c5-catdd-classical-beta1/refute.py   (~1 min)

Imports the proposer's model.py unchanged (constants, POINTS, BOP, Slough and classical formulas, ledger) and
re-scores the column with a multi-species, two-temperature 0-D balance. Corrections (critique.md gives sources):
  K1  ash and product dilution at fixed beta: the thermalised T, He3, p and alpha populations and the electrons
      they bring share the fixed pressure B^2/2mu0 * <beta>; the proposer counted only D and electrons.
      tau_p (thermal particle confinement) = k_p * tau_E. Classical cross-field particle diffusion is
      ambipolar, D = eta_perp p / B^2, about (m_e/m_i)^1/2 x chi_i, so a classical column has k_p ~ 10-50.
  K2  products that escape cannot burn: the 1.01 MeV T has the same rigidity as the 3.02 MeV p, so it is lost
      as often; each product's confinement is f_dep^(R_x/R_p3), R_x its rigidity [invented scaling]; the
      proposer let every T and He3 burn whatever f_dep was.
  K3  fast-product pressure takes part of the beta budget (slowing-down energy content, Stix drag).
  K4  two temperatures: RMF heats electrons; each product splits its energy by the Stix fraction; ions and
      electrons exchange by the NRL rate. Electron heat transport either at the same tau as the ions (proposer)
      or at Braginskii classical chi_e = 4.66 rho_e^2/tau_e (about 0.04 chi_i, favourable).
  K5  synchrotron wall reflectivity 0.6 nominal for an open-ended column (0.8 the proposer's, 0.5 low).
  K6  the direct converter takes only the ion share of the exhaust energy (as in the bubble-mirror refute,
      E_pair = Ti + 6.5 Te per pair, ion share (Ti + 4.5 Te)/(Ti + 6.5 Te)).
  K7  engineering checks: neutron wall load, first-wall heat flux, HTS life, coil stress, size, FRC s/E.
"""
import importlib.util
import os

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("catdd_model", os.path.join(HERE, "model.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
ph, Concept, evaluate, Assumptions = M.ph, M.Concept, M.evaluate, M.Assumptions
KEV, X_S = M.KEV, M.X_S
ME = 9.109e-31
LNL = 20.0

# products: name, A, Z, birth energy (MeV); rigidity sqrt(2 A E)/Z in sqrt(amu MeV)
PROD = {"T": (3.016, 1, 1.01), "He3": (3.016, 2, 0.82), "p3": (1.007, 1, 3.02), "a_DT": (4.0026, 2, 3.52),
        "a_DHe3": (4.0026, 2, 3.67), "p14": (1.007, 1, 14.68)}
RIG = {k: np.sqrt(2 * A * E) / Z for k, (A, Z, E) in PROD.items()}


def conf(f_dep, k, mode):
    """Confined share of product k. 'proposer': f_dep for energy, burn of T/He3 always 1."""
    if mode == "proposer":
        return f_dep
    return f_dep ** (RIG[k] / RIG["p3"])


def tau_e_nrl(ne, Te):
    return 3.44e5 * (Te * 1e3) ** 1.5 / (ne * 1e-6 * LNL)


def chi_e_classical(ne, Te, B):
    wce = ph.E_CH * B / ME
    return 4.66 * Te * KEV / (ME * wce ** 2) / tau_e_nrl(ne, Te)


def chi_i_classical(n_coll, Ti, B):
    """Braginskii 2 rho_i^2/tau_i for D, tau_i with the ion collision density sum n_j Z_j^2 (proposer form)."""
    return M.chi_classical(n_coll, Ti, B)


def D_classical(ne, Te, Ti, ni, B):
    """Classical ambipolar particle diffusion D = eta_perp (ne Te + ni Ti) / B^2 (NRL eta_perp, Z 1)."""
    eta_perp = 1.03e-4 * LNL / (Te * 1e3) ** 1.5
    return eta_perp * (ne * Te + ni * Ti) * KEV / B ** 2


def slowing_energy(E0_MeV, A, Z, Te, ne, ions):
    """Integral of E dt over the slowing-down (J s per particle) and the ion share of the energy (Stix)."""
    Ec = ph.stix_Ec(Te, A, ions, ne) * 1e-3     # MeV
    tau_se = 6.27e8 * A * (Te * 1e3) ** 1.5 / (Z ** 2 * ne * 1e-6 * LNL)
    E = np.linspace(1e-4, E0_MeV, 400)
    integ = np.trapezoid(1.0 / (1.0 + (Ec / E) ** 1.5), E) * ph.MEV       # dE/dt = -(2E/tau_se)(1+(Ec/E)^1.5)
    return 0.5 * tau_se * integ, float(ph.stix_ion_fraction(E0_MeV * 1e3, Ec * 1e3))


def plasma(p, Ti, Te, tau_i_fn, tau_e_fn, k_p, mode, Rw, fast_p=True, ash=True):
    """Densities, rates and powers at given Ti, Te under the fixed-pressure constraint.
    tau_i_fn(n_coll, Ti) / tau_e_fn(ne, Te) give the ion and electron energy confinement times."""
    B, r_w, L = p["B"], p["r_w"], p["L"]
    r_s = X_S * r_w
    beta = 1 - 0.5 * X_S ** 2
    p_tot = beta * B ** 2 / (2 * ph.MU0)
    V = np.pi * r_s ** 2 * L
    B_int = B * np.sqrt(1 - beta)
    f_dep = p["f_dep"]
    sDDn, sDDp, sDT, sDH = (ph.sigv_bh(r, Ti) for r in ("DDn", "DDp", "DT", "DHe3"))
    if mode == "proposer":
        sDDn = sDDp = 0.5 * (sDDn + sDDp)
    c = {k: conf(f_dep, k, mode) for k in PROD}
    c_burn_T = 1.0 if mode == "proposer" else c["T"]
    c_burn_H = 1.0 if mode == "proposer" else c["He3"]

    def state(nD, tau_E):
        tau_p = k_p * tau_E
        RDDn, RDDp = 0.5 * nD ** 2 * sDDn, 0.5 * nD ** 2 * sDDp
        nT = RDDp * c_burn_T / (1 / tau_p + nD * sDT)
        nH = RDDn * c_burn_H / (1 / tau_p + nD * sDH)
        RDT, RDH = nD * nT * sDT, nD * nH * sDH
        if mode == "proposer" or not ash:
            na = npr = 0.0
            nT_p = nH_p = 0.0
        else:
            na = (RDT * c["a_DT"] + RDH * c["a_DHe3"]) * tau_p
            npr = (RDDp * c["p3"] + RDH * c["p14"]) * tau_p
            nT_p, nH_p = nT, nH
        ne = nD + nT_p + npr + 2 * (nH_p + na)
        ni = nD + nT_p + nH_p + na + npr
        ions = [(nD, 2.014, 1), (nT_p, 3.016, 1), (nH_p, 3.016, 2), (na, 4.0026, 2), (npr, 1.007, 1)]
        rates = {"T": RDDp, "p3": RDDp, "He3": RDDn, "a_DT": RDT, "a_DHe3": RDH, "p14": RDH}
        P_dep, P_dep_i, W_fast = 0.0, 0.0, 0.0
        for k, (A, Z, E0) in PROD.items():
            S = rates[k] * c[k]
            P_dep += S * E0 * ph.MEV
            if mode != "proposer":
                Et, fi = slowing_energy(E0, A, Z, Te, ne, [x for x in ions if x[0] > 0])
                P_dep_i += S * E0 * ph.MEV * fi
                W_fast += S * Et
        p_fast = (2 / 3) * W_fast if (fast_p and ash) else 0.0
        P_fus = (RDDn * 3.27 + RDDp * 4.03 + RDT * 17.59 + RDH * 18.35) * ph.MEV
        P_n = (RDDn * 2.45 + RDT * 14.07) * ph.MEV
        P_ch = P_fus - P_n
        if mode == "proposer":
            P_dep = f_dep * P_ch
        return dict(nD=nD, nT=nT, nH=nH, na=na, npr=npr, ne=ne, ni=ni, ions=ions, P_fus=P_fus * V, P_n=P_n * V,
                    P_ch=P_ch * V, P_dep=P_dep * V, P_dep_i=P_dep_i * V, p_fast=p_fast,
                    fT=RDT / max(RDDp, 1e-300), fH=RDH / max(RDDn, 1e-300), tau_p=tau_p)

    # fixed point on tau_E (depends on densities) and nD (pressure)
    tau_E = 1.0
    nD = p_tot / (Ti + Te) / KEV
    for _ in range(60):
        def resid(x):
            s = state(x, tau_E)
            return s["ne"] * Te * KEV + s["ni"] * Ti * KEV + s["p_fast"] - p_tot
        nD_new = brentq(resid, 1e-6 * nD, p_tot / (Ti + Te) / KEV * 1.0000001)
        s = state(nD_new, tau_E)
        n_coll = sum(n * Z ** 2 for n, A, Z in s["ions"])
        ti = tau_i_fn(n_coll, Ti)
        te = tau_e_fn(s["ne"], Te)
        W = 1.5 * (s["ni"] * Ti + s["ne"] * Te) * KEV * V
        P_tr_i = 1.5 * s["ni"] * Ti * KEV * V / ti
        P_tr_e = 1.5 * s["ne"] * Te * KEV * V / te
        tau_new = W / (P_tr_i + P_tr_e)
        if abs(tau_new / tau_E - 1) < 1e-6 and abs(nD_new / nD - 1) < 1e-9:
            break
        tau_E = np.sqrt(tau_E * tau_new) if _ > 5 else tau_new
        nD = nD_new
    Zeff = sum(n * Z ** 2 for n, A, Z in s["ions"]) / s["ne"]
    P_br = ph.brems_rider(s["ne"], Te, Zeff) * V
    P_syn = ph.p_syn_albajar(max(L / (2 * np.pi), 1.05 * r_s), r_s, 1.0, B_int, s["ne"], Te, Rw, 0.5, 1.0)
    Q_ei = -ph.p_ie(s["ne"], Te, Ti, [x for x in s["ions"] if x[0] > 0]) * V      # W, electrons -> ions
    return dict(s, V=V, B_int=B_int, r_s=r_s, tau_E=tau_E, P_tr_i=P_tr_i, P_tr_e=P_tr_e, P_br=P_br, P_syn=P_syn,
                Q_ei=Q_ei, Zeff=Zeff, W=W)


def rescore(name, p, Ti, transport="classical", f_anom=1.0, elec="same", k_p=1.0, mode="refute", Rw=0.6,
            two_T=True, ion_dc=True, eta_dc=None, eta_rmf=None, verbose=True, Te=None, ash=True):
    """Score the column at ion temperature Ti. transport: 'classical' (tau = r_s^2/(5.8 f_anom chi_i)),
    'slough' (tau_E = tau_N(Slough)), 'bohm'. elec: 'same' (electrons at the ion tau, the proposer's 3nT/tau) or
    'classical' (Braginskii chi_e). two_T: Te from the ion power balance (RMF heats electrons)."""
    B, r_w, L = p["B"], p["r_w"], p["L"]
    r_s = X_S * r_w
    B_int = B * np.sqrt(1 - (1 - 0.5 * X_S ** 2))

    def tau_ion(n_coll, Ti_):
        chi = chi_i_classical(n_coll, Ti_, B_int)
        if transport == "classical":
            return r_s ** 2 / (5.8 * chi * f_anom)
        if transport == "slough":
            return M.tau_slough(n_coll, r_s, L)
        if transport == "bohm":
            return r_s ** 2 / (5.8 * Ti_ * 1e3 / (16 * B_int))
        raise ValueError(transport)

    def tau_elec(ne, Te_):
        if elec == "same":
            return tau_ion(ne, Ti)          # proposer: one tau for both species
        return r_s ** 2 / (5.8 * chi_e_classical(ne, Te_, B_int))

    def solve(Te_):
        return plasma(p, Ti, Te_, tau_ion, tau_elec, k_p, mode, Rw, ash=ash)

    if Te is None:
        if two_T and mode != "proposer":
            # ion balance: Q_ei + P_dep_i = P_tr_i
            g = lambda te: (lambda s: s["Q_ei"] + s["P_dep_i"] - s["P_tr_i"])(solve(te))
            try:
                Te = brentq(g, 0.2 * Ti, 6.0 * Ti, xtol=1e-3)
            except ValueError:
                Te = Ti
        else:
            Te = Ti
    s = solve(Te)
    P_tr = s["P_tr_i"] + s["P_tr_e"]
    P_need = P_tr + s["P_br"] + s["P_syn"] - s["P_dep"]
    f_an = f_anom if transport == "classical" else s["W"] / P_tr / (r_s ** 2 / (5.8 * chi_i_classical(s["nD"], Ti, B_int)))
    f_an = 1.0 / f_an if transport != "classical" else f_an
    eta_sp = 2 * 5.2e-5 * LNL / (Te * 1e3) ** 1.5
    j = (B - s["B_int"]) / ph.MU0 / (0.5 * r_s)
    V_layer = 2 * np.pi * 0.75 * r_s * 0.5 * r_s * L
    P_rmf = max(f_an, 1.0) * eta_sp * j ** 2 * V_layer if mode != "proposer" else f_an * eta_sp * j ** 2 * V_layer
    P_abs = max(P_need, P_rmf)
    Qsci = s["P_fus"] / P_abs
    # cryo and fluence as the proposer (neutron power and mean neutron energy from the actual rates)
    f_n = s["P_n"] / s["P_fus"]
    atten = 10 ** (-p["t_sh"] / M.LAMBDA_SH)
    q20 = p["q20_static_W"] + 0.8 * atten * s["P_n"] * M.F_DEP_COIL
    P_cryo = q20 * p["cryo_ww"]
    # direct conversion: transport power along open lines, ion share only
    E_pair_te = 6.5
    f_ion = (Ti + (E_pair_te - 2) * Te) / (Ti + E_pair_te * Te) if ion_dc else 1.0
    f_dc = f_ion * P_tr / (s["P_ch"] + P_abs)
    extra = {k: v * 1e-3 for k, v in M.BOP_KW.items()}
    extra["bench: 20 K cryocoolers (HTS solenoid)"] = P_cryo * 1e-6
    c = Concept(P_fus=s["P_fus"] * 1e-6, f_n=f_n, M_n=1.0, f_dc=min(f_dc, 1.0),
                eta_dc=p["eta_dc"] if eta_dc is None else eta_dc, P_heat=P_abs * 1e-6,
                eta_heat=p["eta_rmf"] if eta_rmf is None else eta_rmf, superconducting=False, P_magnet_ps=0.0,
                R_eq=L / 2, eta_th=p["eta_th"], extra_recirc=extra, name=name)
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    out = dict(name=name, Ti=Ti, Te=Te, Q_eng=r["Q_eng"], Q_sci=Qsci, P_abs=P_abs, P_rmf=P_rmf, P_tr=P_tr, f_dc=f_dc,
               f_ion=f_ion, P_cryo=P_cryo, r=r, **{k: s[k] for k in ("nD", "ne", "nT", "nH", "na", "npr", "P_fus",
               "P_n", "P_ch", "P_dep", "P_dep_i", "p_fast", "fT", "fH", "tau_E", "tau_p", "P_br", "P_syn", "Q_ei",
               "Zeff", "P_tr_i", "P_tr_e", "V")})
    if verbose:
        pr(out)
    return out


def pr(o):
    print(f"  {o['name']}: Ti {o['Ti']:.0f} keV Te {o['Te']:.1f} keV | nD {o['nD']:.2e} ne {o['ne']:.2e} "
          f"(nT {o['nT']:.1e} nHe3 {o['nH']:.1e} na {o['na']:.1e} np {o['npr']:.1e}) Zeff {o['Zeff']:.2f} "
          f"p_fast/p {o['p_fast'] / (o['ne'] * o['Te'] * KEV + (o['nD'] + o['nT'] + o['nH'] + o['na'] + o['npr']) * o['Ti'] * KEV + o['p_fast']):.3f}")
    print(f"     tau_E {o['tau_E']:.3e} s tau_p {o['tau_p']:.2e} s | burn T {o['fT']:.3f} He3 {o['fH']:.3f} | "
          f"P_fus {o['P_fus'] / 1e6:.3f} MW (n {o['P_n'] / o['P_fus']:.2f}) dep {o['P_dep'] / 1e6:.3f} "
          f"(ions {o['P_dep_i'] / max(o['P_dep'], 1e-30):.2f})")
    print(f"     tr_i {o['P_tr_i'] / 1e6:.3g} tr_e {o['P_tr_e'] / 1e6:.3g} br {o['P_br'] / 1e6:.3g} syn "
          f"{o['P_syn'] / 1e6:.3g} Qei {o['Q_ei'] / 1e6:.3g} MW | P_abs {o['P_abs'] / 1e6:.4g} MW (RMF floor "
          f"{o['P_rmf'] / 1e6:.3g}) | f_ion {o['f_ion']:.2f} f_dc {o['f_dc']:.2f} cryo {o['P_cryo'] / 1e6:.2f} MW"
          f" | Q_sci {o['Q_sci']:.3e}  Q_eng {o['Q_eng']:.4f}")


def best_T(name, p, Ts, **kw):
    res = [rescore(name, p, T, verbose=False, **kw) for T in Ts]
    b = max(res, key=lambda o: o["Q_eng"])
    pr(b)
    return b


def engineering(p, o, label):
    r_w, L, B = p["r_w"], p["L"], p["B"]
    A_w = 2 * np.pi * r_w * L
    Pn_wall = o["P_n"] / A_w / 1e6
    q_surf = (o["P_br"] + o["P_syn"] + (o["P_ch"] - o["P_dep"])) / A_w / 1e6
    r_c = r_w + p["t_sh"]
    pmag = B ** 2 / (2 * ph.MU0)
    t_wind = pmag * r_c / 600e6           # hoop stress p r / t at 600 MPa allowable [extrapolated, REBCO + steel]
    E_coil = pmag * np.pi * r_c ** 2 * (L + 2 * r_c) / 1e6
    e_n = o["P_n"] / o["P_fus"]
    atten = 10 ** (-p["t_sh"] / M.LAMBDA_SH)
    En_avg = 2.45 if o["fT"] < 1e-6 else (0.5 * 2.45 + 0.5 * o["fT"] * 14.07) / (0.5 + 0.5 * o["fT"])
    flux_c = o["P_n"] / (En_avg * ph.MEV) / (A_w * 1e4) * atten * r_w / r_c
    years = 3e18 / (flux_c * 3.156e7)
    # FRC kinetic parameter s-bar ~ (r_s / rho_i,ext) * 0.25 (Tuszewski 1988 definition, integrated null->sep)
    rho_i = np.sqrt(2.014 * ph.AMU * o["Ti"] * KEV) / (ph.E_CH * B)
    s_bar = 0.25 * X_S * r_w / rho_i
    E_el = L / (2 * X_S * r_w)
    rho_p3_int = np.sqrt(2 * ph.AMU * 1.007 * 3.02 * ph.MEV) / (ph.E_CH * B * np.sqrt(0.5 * X_S ** 2))
    print(f"  [{label}] neutron wall load {Pn_wall:.2f} MW/m2, first-wall surface heat {q_surf:.2f} MW/m2 on"
          f" {A_w:.2f} m2; HTS bore r {r_c:.2f} m, winding >= {t_wind:.2f} m thick at 600 MPa -> coil OD"
          f" {2 * (r_c + t_wind):.2f} m, length {L + 2 * r_c:.2f} m, field energy {E_coil:.0f} MJ; HTS fluence"
          f" life {years:.3g} fpy; s-bar {s_bar:.1f}, E {E_el:.1f}, s-bar/E {s_bar / E_el:.2f};"
          f" 3 MeV p gyroradius at B_int {rho_p3_int * 100:.1f} cm vs r_s {X_S * r_w * 100:.1f} cm")


def main():
    P = M.POINTS
    print("=== 0. proposer's numbers, re-run")
    base = {k: M.run(k, v, verbose=False) for k, v in P.items()}
    for k, v in base.items():
        print(f"  {k}: Q_sci {v['Q_sci']:.3e}  Q_eng {v['Q_eng']:.4f}")
    print("=== 0b. this file in 'proposer' mode (single T, no ash, f_dep uniform, all T/He3 burn, Rw 0.8, no ion split)"
          " must reproduce them")
    po = P["optimistic"]
    a = rescore("opt proposer-mode", po, 110.0, mode="proposer", Rw=0.8, two_T=False, ion_dc=False)
    b = rescore("nom proposer-mode (Slough)", P["nominal"], 50.0, transport="slough", mode="proposer", Rw=0.8,
                two_T=False, ion_dc=False)

    print("\n=== 1. optimistic machine (20 T, f_anom 1 classical ions), one correction at a time, T 110 keV")
    one = {}
    one["K2 product escape (rigidity)"] = rescore("K2", po, 110.0, k_p=1.0, ash=False, Rw=0.8, two_T=False, ion_dc=False,
                                                  verbose=False)
    one["K1+K3 ash, fast beta (on top of K2), k_p 1"] = rescore("K1+K2+K3", po, 110.0, k_p=1.0, Rw=0.8, two_T=False, ion_dc=False, verbose=False)
    one["K5 Rw 0.6"] = rescore("K5", po, 110.0, mode="proposer", Rw=0.6, two_T=False, ion_dc=False, verbose=False)
    one["K6 ion-only DC"] = rescore("K6", po, 110.0, mode="proposer", Rw=0.8, two_T=False, ion_dc=True, verbose=False)
    one["K4 two-T, RMF on e (on top of K2)"] = rescore("K4", po, 110.0, k_p=1.0, ash=False, Rw=0.8, two_T=True, ion_dc=False,
                                                verbose=False)
    one["K4' two-T, classical e (on top of K2)"] = rescore("K4'", po, 110.0, k_p=1.0, ash=False, Rw=0.8, two_T=True,
                                                         ion_dc=False, elec="classical", verbose=False)
    for k, o in one.items():
        print(f"  {k:46s} Te {o['Te']:6.1f}  Q_sci {o['Q_sci']:.3e}  Q_eng {o['Q_eng']:.4f}")

    print("\n=== 2. classical particle confinement implied by classical transport (k_p = tau_p / tau_E)")
    s = rescore("probe", po, 110.0, k_p=1.0, verbose=False)
    B_int = po["B"] * np.sqrt(0.5 * X_S ** 2)
    D = D_classical(s["ne"], s["Te"], s["Ti"], s["nD"], B_int)
    tau_p_cl = (X_S * po["r_w"]) ** 2 / (5.8 * D)
    print(f"  classical ambipolar D {D:.3e} m2/s -> tau_p {tau_p_cl:.3f} s vs tau_E {s['tau_E']:.3f} s:"
          f" k_p {tau_p_cl / s['tau_E']:.1f}")
    for kp in (0.3, 1.0, 3.0, 10.0, 30.0):
        o = best_T(f"opt k_p {kp}", po, np.arange(40, 161, 10), k_p=kp)

    print("\n=== 3. corrected points (best Ti for each where Ti is free)")
    pts = {}
    print(" pessimistic: Bohm, 12 T machine, Rw 0.5, k_p 1, eta_dc 0.3")
    pts["pessimistic"] = rescore("pess corrected", P["pessimistic"], 50.0, transport="bohm", k_p=1.0, Rw=0.5)
    print(" nominal: Slough tau_N as tau_E, 15 T machine, Rw 0.6, k_p 1")
    pts["nominal"] = rescore("nom corrected", P["nominal"], 50.0, transport="slough", k_p=1.0, Rw=0.6)
    print(" optimistic-classical: 20 T machine, classical ions, electrons at the ion tau, k_p 1, Rw 0.6")
    pts["opt_classical"] = best_T("opt corrected", po, np.arange(40, 161, 10), k_p=1.0, Rw=0.6)
    print(" consistent classical: classical ions AND classical particle confinement (k_p from section 2)")
    pts["opt_consistent"] = best_T("opt consistent", po, np.arange(40, 161, 10), k_p=tau_p_cl / s["tau_E"], Rw=0.6)
    print(" high bound: classical ions, classical electrons, k_p 1 (ash pumped as fast as energy), Rw 0.8")
    pts["high"] = best_T("high", po, np.arange(40, 161, 10), k_p=1.0, Rw=0.8, elec="classical")
    print(" high bound with the electron channel, ion-only DC switched off (eta_dc on all exhaust)")
    pts["high_noionsplit"] = best_T("high, no ion split", po, np.arange(40, 161, 10), k_p=1.0, Rw=0.8,
                                    elec="classical", ion_dc=False)
    print(" fusion-off floor of the nominal machine (Slough), corrected: Q_eng with P_fus -> 0 is the recycling")
    fl = pts["nominal"]
    print(f"   eta_rmf*(f_dc eta_dc + eta_th (1 - f_dc eta_dc)) = "
          f"{P['nominal']['eta_rmf'] * (fl['f_dc'] * P['nominal']['eta_dc'] + P['nominal']['eta_th'] * (1 - fl['f_dc'] * P['nominal']['eta_dc'])):.3f}")

    print("\n=== 4. f_anom needed for Q_eng = 1 with the corrections (20 T machine, best Ti, k_p 1, Rw 0.6)")
    def best_q(f, elec):
        return max(rescore("x", po, T, f_anom=f, k_p=1.0, Rw=0.6, elec=elec, verbose=False)["Q_eng"]
                   for T in np.arange(40, 161, 10))
    for elec in ("same", "classical"):
        try:
            lf = brentq(lambda x: best_q(10 ** x, elec) - 1.0, -2.0, 1.0, xtol=2e-3)
            print(f"  electrons '{elec}': Q_eng = 1 needs f_anom <= {10 ** lf:.3f}")
        except ValueError:
            print(f"  electrons '{elec}': Q_eng = 1 not reached for f_anom in [0.01, 10];"
                  f" at f_anom 1 best {best_q(1.0, elec):.3f}, at 0.1 best {best_q(0.1, elec):.3f}")

    print("\n=== 5. engineering at the corrected optimistic-classical and high points")
    engineering(po, pts["opt_classical"], "opt corrected")
    engineering(po, pts["high"], "high bound")
    engineering(P["nominal"], pts["nominal"], "nominal")
    print("\nSUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.3f} Q_sci {v['Q_sci']:.3e}" for k, v in pts.items()))


if __name__ == "__main__":
    main()
