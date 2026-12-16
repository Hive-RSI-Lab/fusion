"""Refutation of c5-diamagnetic-bubble-mirror (wall C5 refuter, round c1).

Run from the repo root:  .envs/sys/bin/python research/invent/c5-diamagnetic-bubble-mirror/refute.py   (~1 s)

Imports the proposer's model.py unchanged and re-scores it with these corrections (critique.md gives sources):
  F1  the bubble lifetime formula: Beklemishev 2016 (arXiv:1606.05454, Eq. 40) has tau_n = sqrt(2 tau_perp tau_GDT)
      with tau_GDT = L R/(2 v) the GAS-DYNAMIC time; the proposer put the collisional mirror time tau_ii log10 R
      in its place. Three lifetime cases are scored:
        'bek'    Beklemishev's MHD formula as published (low bound)
        'nobub'  no bubble gain: classical mirror time in series with radial loss (nominal; see F2)
        'claim'  the proposer's sqrt(tau_mirror tau_perp) (high bound, no source derives it)
  F2  bubble existence: the boundary layer is 6 to 8 vacuum-field ion Larmor radii wide (Kotelnikov et al.,
      arXiv:2001.10894); at bench size that is wider than the plasma radius, so there is no field-free core.
  F3  NBI shine-through: absorbed fraction 1 - exp(-n sigma_s l), the rest heats the beam dump.
  F4  positive-ion D NBI wall-plug efficiency at E_b ~ 2 Ti = 100 keV: 0.25 nominal (0.20 to 0.35).
  F5  the direct converter only acts on the ion share of the end-loss energy (Ti + phi), not on the
      electrons' 2 Te, which reach the end wall as heat.
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bubble_model", os.path.join(HERE, "model.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
ph, Concept, evaluate, Assumptions = M.ph, M.Concept, M.evaluate, M.Assumptions
KEV, M_D = M.KEV, M.M_D


def larmor(E_keV, B, A=2.014, Z=1):
    return np.sqrt(2 * A * ph.AMU * E_keV * KEV) / (Z * ph.E_CH * B)


def rescore(name, p, life="nobub", sigma_s=3e-20, chord_fac=1.41, eta_nbi=None, ion_dc=True, fuel="DD",
            verbose=True):
    """Proposer's physics with F1-F5 applied. chord_fac: beam path / plasma diameter (45 deg injection)."""
    Bm, B0, a, L, Ti = p["Bm"], p["B0"], p["a"], p["L"], p["Ti"]
    Te = p["te"] * Ti
    R = Bm / B0
    n = p["beta"] * B0 ** 2 / (2 * ph.MU0) / ((Ti + Te) * KEV)
    V = np.pi * a ** 2 * L
    B_in = B0 * np.sqrt(1 - p["beta"])
    v = np.sqrt(2 * Ti * KEV / M_D)
    t_gdt = R * L / (2 * v)                                    # Beklemishev's tau_GDT
    t_mir = M.tau_par(n, Ti, R, L)                             # proposer's tau_par (gas-dynamic + tau_ii log R)
    D = M.d_perp(p["D"], n, Ti, Te, B0, p["f_cl"])
    tq = a ** 2 / (4 * D)
    if life == "bek":
        tau = np.sqrt(2 * tq * t_gdt) if tq > t_gdt else 1 / (1 / t_gdt + 1 / tq)
    elif life == "nobub":
        tau = 1.0 / (1.0 / t_mir + 1.0 / tq)
    else:
        tau = M.lifetime(t_mir, tq)
    if fuel == "DD":
        pf = 0.5 * n * n * (ph.sigv_bh("DDn", Ti) * 3.27 + ph.sigv_bh("DDp", Ti) * 4.03) * ph.MEV
        f_n = M.F_N_DD
    else:
        pf = 0.25 * n * n * ph.sigv_bh("DT", Ti) * 17.59 * ph.MEV
        f_n = 14.07 / 17.59
    P_fus = pf * V
    E_pair = (Ti + p["E_pair_te"] * Te) * KEV
    P_end = n * V / tau * E_pair
    P_br = ph.brems_rider(n, Te, 1.0) * V
    P_syn = 6.2e-17 * B_in ** 2 * n * Te * V * np.sqrt(1 - 0.8)
    P_abs = P_end + P_br + P_syn
    Qsci = P_fus / P_abs
    # F3 shine-through
    f_abs = 1.0 - np.exp(-n * sigma_s * 2 * a * chord_fac)
    P_shine = P_abs * (1 / f_abs - 1)
    # F4 NBI efficiency
    eta = p["eta_nbi"] if eta_nbi is None else eta_nbi
    # F5 converter sees ions only: ion share (Ti + (E_pair_te-2) Te) / (Ti + E_pair_te Te)
    f_ion = (Ti + (p["E_pair_te"] - 2) * Te) / (Ti + p["E_pair_te"] * Te) if ion_dc else 1.0
    # pumping as the proposer, plus the shine-through beam gas
    S_flux = n * V / tau + (P_abs + P_shine) / (Ti * 2 * KEV)
    pump_kW = S_flux / 2.4e20 / 1e-2 / 3.0 + 0.3
    extra = {k: v_ * 1e-3 for k, v_ in M.BOP_KW.items()}
    extra["bench: end-tank pumping"] = pump_kW * 1e-3
    extra["bench: 20 K cryocoolers (HTS throats)"] = p["q20_W"] * p["cryo_ww"] * 1e-6
    P_ch = (1 - f_n) * P_fus
    f_dc = f_ion * P_end / (P_ch + P_abs)
    c = Concept(P_fus=P_fus * 1e-6, f_n=f_n, M_n=1.0, f_dc=f_dc, eta_dc=p["eta_dc"], P_heat=P_abs * 1e-6,
                eta_heat=eta * f_abs, superconducting=False, P_magnet_ps=0.0, R_eq=L / 2, eta_th=p["eta_th"],
                extra_recirc=extra, extra_thermal=P_shine * 1e-6, name=f"bubble refute {name}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    if verbose:
        print(f"  [{name:22s}] life={life:5s} tau {tau:.3e} s  n*tau {n * tau:.2e}  f_abs {f_abs:.2f}  eta_nbi {eta:.2f}"
              f"  f_ion {f_ion:.2f}  P_fus {P_fus:.3e} W  Q_sci {Qsci:.3e}  Q_eng {r['Q_eng']:.4f}")
    return dict(Q_eng=r["Q_eng"], Q_sci=Qsci, tau=tau, t_gdt=t_gdt, t_mir=t_mir, tq=tq, n=n)


def geometry_checks():
    print("=== F1/F2: lifetimes and boundary-layer width (Beklemishev 2016 Eq. 40; Kotelnikov 2020) ===")
    for k, p in M.POINTS.items():
        Ti = p["Ti"]
        R = p["Bm"] / p["B0"]
        n = p["beta"] * p["B0"] ** 2 / (2 * ph.MU0) / ((1 + p["te"]) * Ti * KEV)
        rho_v = larmor(Ti, p["B0"])
        rho_in = larmor(Ti, p["B0"] * np.sqrt(1 - p["beta"]))
        v = np.sqrt(2 * Ti * KEV / M_D)
        lam = v * M.tau_ii(n, Ti)
        print(f"  {k:12s}: a {p['a'] * 100:.0f} cm; rho_i(vacuum B0) {rho_v * 100:.2f} cm -> layer 6-8 rho = "
              f"{6 * rho_v * 100:.1f}-{8 * rho_v * 100:.1f} cm (layer/a {6 * rho_v / p['a']:.2f}-{8 * rho_v / p['a']:.2f});"
              f" rho_i inside {rho_in * 100:.1f} cm; ion mfp {lam:.2e} m vs L {p['L']} m; R {R:.1f}")
        q = rescore(k, p, "bek", verbose=False)
        print(f"               tau_GDT {q['t_gdt']:.2e} s, mirror tau_par {q['t_mir']:.3e} s, tau_perp {q['tq']:.3e} s;"
              f" Beklemishev tau = sqrt(2 tau_perp tau_GDT) = {np.sqrt(2 * q['tq'] * q['t_gdt']):.2e} s"
              f" vs no-bubble {1 / (1 / q['t_mir'] + 1 / q['tq']):.3e} s")
    # what a published-formula bubble would need to beat the classical mirror
    p = M.POINTS["nominal"]
    q = rescore("nominal", p, "bek", verbose=False)
    need = q["t_mir"] ** 2 / (2 * q["t_gdt"])
    print(f"  nominal: Beklemishev bubble beats the collisionless mirror only if tau_perp > {need:.2e} s"
          f" ({need / q['tq']:.0f}x the proposer's classical-x10 value)")


def main():
    geometry_checks()
    print("\n=== proposer's numbers reproduced (life='claim', no F3-F5) ===")
    for k, p in M.POINTS.items():
        rescore(k, p, "claim", sigma_s=1.0, eta_nbi=None, ion_dc=False)
    print("\n=== corrected (F1-F5) ===")
    out = {}
    pts = {"pessimistic": (M.POINTS["pessimistic"], "bek", 2e-20, 0.20),
           "nominal": (M.POINTS["nominal"], "nobub", 3e-20, 0.25),
           "optimistic": (M.POINTS["optimistic"], "claim", 5e-20, 0.35)}
    for k, (p, life, sig, eta) in pts.items():
        out[k] = rescore(k, p, life, sigma_s=sig, eta_nbi=eta)
    print("\n=== single-flaw sensitivity on the nominal point ===")
    p = M.POINTS["nominal"]
    base = rescore("claim, no F3-F5", p, "claim", sigma_s=1.0, ion_dc=False)
    rescore("F1 Beklemishev formula", p, "bek", sigma_s=1.0, ion_dc=False)
    rescore("F1/F2 no bubble", p, "nobub", sigma_s=1.0, ion_dc=False)
    rescore("F3 shine-through only", p, "claim", sigma_s=3e-20, ion_dc=False)
    rescore("F4 eta_nbi 0.25 only", p, "claim", sigma_s=1.0, eta_nbi=0.25, ion_dc=False)
    rescore("F5 ion-only DC only", p, "claim", sigma_s=1.0, ion_dc=True)
    print("\n=== even granting everything: proposer's optimistic point with perfect confinement x1e3 ===")
    po = dict(M.POINTS["optimistic"], f_cl=1e-3)
    rescore("opt, tau_perp x1e3", po, "claim", sigma_s=1.0, ion_dc=False)
    ref = rescore("D-T reference nominal", p, "nobub", sigma_s=3e-20, eta_nbi=0.25, fuel="DT")
    print("\nSUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.3f} Q_sci {v['Q_sci']:.2e}" for k, v in out.items())
          + f"  | D-T ref: Q_eng {ref['Q_eng']:.3f} Q_sci {ref['Q_sci']:.2e}  | proposer nominal {base['Q_eng']:.3f}")


if __name__ == "__main__":
    main()
