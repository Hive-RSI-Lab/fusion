"""c3-electron-lag-pinch: a bench-scale pulsed FRC compression in D-D that burns while Te << Ti.

Run from the repo root:  .envs/sys/bin/python research/invent/c3-electron-lag-pinch/model.py   (~1 s)

The idea: the ions are heated by compression and merging shocks in microseconds, much faster than
the ion-electron equilibration time, so the burn happens with cold electrons (Helion has claimed
Ti > 8 keV with Te 1 keV). Cold electrons radiate less bremsstrahlung (P_br ~ sqrt(Te)), and the pulse
ends before they warm up. The model is a 0-D two-temperature burn at peak compression with Slough
FRC confinement, then a whole-plant ledger with a bench balance of plant.
"""
import os
import sys

import numpy as np
from scipy.integrate import solve_ivp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

KEV = 1e3 * ph.E_CH
A_D = 2.014
F_N_DD = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)    # neutron share of prompt D-D energy (equal branches)

# bench balance of plant, kW electric (see README table for the sources)
BOP_KW = {"bench: turbo + scroll pump": 0.8, "bench: chiller for coil and bank": 2.0,
          "bench: controls, DAQ, diagnostics": 0.5, "bench: charger idle, trigger": 0.5,
          "bench: D2 gas handling": 0.1}

POINTS = {
    "pessimistic": dict(B=10.0, Ti0=1.0, Te0=0.2, f_tau=0.5, r_s=0.01, L=0.30, eta_rec=0.80, eta_form=0.4,
                        rep=1.0, eta_th=0.05),
    "nominal": dict(B=15.0, Ti0=5.0, Te0=0.6, f_tau=1.0, r_s=0.01, L=0.30, eta_rec=0.90, eta_form=0.6,
                    rep=1.0, eta_th=0.10),
    "optimistic": dict(B=25.0, Ti0=20.0, Te0=2.5, f_tau=3.0, r_s=0.01, L=0.30, eta_rec=0.95, eta_form=0.6,
                       rep=10.0, eta_th=0.15),
}
X_S = 0.7                         # separatrix / coil radius, Slough IPA-class [measured, r2 frc-pulsed]


def p_fus(n, Ti):
    """D-D prompt fusion power density, W/m^3 (n = deuteron density)."""
    return 0.5 * n * n * (ph.sigv_bh("DDn", Ti) * 3.27 + ph.sigv_bh("DDp", Ti) * 4.03) * ph.MEV


def tau_slough(n, r_s, L, f_tau):
    """FRC particle = energy confinement, Slough eq. 3 (SI), as used in research/novel/r2/frc-pulsed."""
    elong = L / (2 * r_s)
    return f_tau * 3.2e-15 * elong ** 0.5 * X_S ** 0.8 * r_s ** 2.1 * n ** 0.6


def burn(n, Ti0, Te0, tau_E, t_end=None):
    """0-D two-temperature burn at fixed density. Returns E_fus (J/m^3), W0 (J/m^3), Te at end, trace."""
    ions = [(n, A_D, 1)]

    def rhs(t, y):
        Ti, Te = max(y[0], 1e-3), max(y[1], 1e-3)
        pie = ph.p_ie(n, Te, Ti, ions)
        pbr = ph.brems_rider(n, Te, 1.0)
        loss_i = 1.5 * n * Ti * KEV / tau_E if np.isfinite(tau_E) else 0.0
        loss_e = 1.5 * n * Te * KEV / tau_E if np.isfinite(tau_E) else 0.0
        dTi = (-pie - loss_i) / (1.5 * n * KEV)
        dTe = (pie - pbr - loss_e) / (1.5 * n * KEV)
        return [dTi, dTe, p_fus(n, Ti), pbr, pie]

    if t_end is None:
        t_end = 6 * tau_E
    sol = solve_ivp(rhs, (0, t_end), [Ti0, Te0, 0.0, 0.0, 0.0], method="LSODA", rtol=1e-7, atol=[1e-6, 1e-6, 1e-3, 1e-3, 1e-3],
                    dense_output=True)
    W0 = 1.5 * n * (Ti0 + Te0) * KEV
    return dict(E_fus=sol.y[2, -1], E_br=sol.y[3, -1], E_ie=sol.y[4, -1], W0=W0, Ti=sol.y[0], Te=sol.y[1], t=sol.t)


def ceiling(n, Ti0, Te0):
    """Radiation-limited ceiling: perfect confinement, charged products lost, until the plasma has radiated."""
    tau_eq = equil_time(n, Ti0, Te0)
    # run long enough that the electrons radiate most of the energy: 30 brems times at the start
    t_rad = 1.5 * n * (Ti0 + Te0) * KEV / ph.brems_rider(n, max(Te0, 0.5 * Ti0), 1.0)
    r = burn(n, Ti0, Te0, np.inf, t_end=30 * max(t_rad, tau_eq))
    return r["E_fus"] / r["W0"]


def equil_time(n, Ti, Te):
    """Ion energy drain time to the electrons: 1.5 n (Ti - Te) / P_ie."""
    return 1.5 * n * (Ti - Te) * KEV / max(ph.p_ie(n, Te, Ti, [(n, A_D, 1)]), 1e-30)


def run(name, p, verbose=True):
    B, Ti0, Te0 = p["B"], p["Ti0"], p["Te0"]
    beta = 1 - 0.5 * X_S ** 2                                  # rigid-rotor FRC average beta
    n = beta * B ** 2 / (2 * ph.MU0) / ((Ti0 + Te0) * KEV)     # deuteron = electron density
    r_s, L = p["r_s"], p["L"]
    V = np.pi * r_s ** 2 * L
    tauE = tau_slough(n, r_s, L, p["f_tau"])
    tau_eq = equil_time(n, Ti0, Te0)
    lag = burn(n, Ti0, Te0, tauE)
    hot = burn(n, Ti0, Ti0, tauE)                               # same Ti, electrons already at Ti
    Qsci = lag["E_fus"] / lag["W0"]
    E_fus_shot = lag["E_fus"] * V
    # charged-product orbit: 3.02 MeV proton Larmor radius at B
    rho_p = np.sqrt(2 * 1.6726e-27 * 3.02 * ph.MEV) / (ph.E_CH * B)
    # driver: field energy in the coil bore, plus plasma energy made at formation efficiency
    r_c = r_s / X_S
    E_field = B ** 2 / (2 * ph.MU0) * np.pi * r_c ** 2 * L
    W_p = lag["W0"] * V
    E_del = E_field + W_p / p["eta_form"]
    f_rec = p["eta_rec"] * E_field / E_del
    P_fus_MW = E_fus_shot * p["rep"] * 1e-6
    c = Concept(P_fus=P_fus_MW, f_n=F_N_DD, M_n=1.0, E_driver_MJ=E_del * 1e-6, rep_Hz=p["rep"], eta_driver=0.90,
                f_recover=f_rec, driver_to_heat=1.0, superconducting=False, R_eq=0.5, eta_th=p["eta_th"],
                extra_recirc={k: v * 1e-3 for k, v in BOP_KW.items()}, name=f"electron-lag pinch {name}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    c.P_fus = 0.0
    r0 = evaluate(c, Assumptions(P_site_ref=0.0))            # the no-fusion floor (driver heat through the ORC)
    nT_eq = n * tau_eq
    if verbose:
        print(f"--- {name}: B {B} T, Ti0 {Ti0} keV, Te0 {Te0} keV, r_s {r_s * 100:.1f} cm, L {L} m, f_tau {p['f_tau']}")
        print(f"  n {n:.2e} m^-3, V {V * 1e6:.1f} cm^3, tau_E (Slough) {tauE * 1e6:.2f} us, ion drain to cold electrons"
              f" tau_eq {tau_eq * 1e6:.2f} us, n*tau_eq {nT_eq:.1e} m^-3 s")
        print(f"  3 MeV proton Larmor radius {rho_p * 100:.2f} cm vs r_s {r_s * 100:.1f} cm -> charged products not deposited")
        print(f"  shot: E_fus {E_fus_shot:.3e} J, plasma energy {W_p:.0f} J, field energy {E_field:.0f} J, delivered {E_del:.0f} J")
        print(f"  energy out of the ions over the shot: to electrons {lag['E_ie'] * V:.0f} J, brems {lag['E_br'] * V:.2f} J;"
              f" Te at end {lag['Te'][-1]:.2f} keV")
        print(f"  Q_sci = E_fus/W_plasma {Qsci:.3e};  with Te0 = Ti0 instead: {hot['E_fus'] / hot['W0']:.3e}"
              f"  (lag/hot per plasma energy {Qsci / (hot['E_fus'] / hot['W0']):.2f})")
        print(f"  Q_sci with perfect confinement (radiation-limited ceiling, n-independent): lag {ceiling(n, Ti0, Te0):.3f},"
              f" Te0 = Ti0 {ceiling(n, Ti0, Ti0):.3f}")
        print(f"  E_fus / delivered driver energy {E_fus_shot / E_del:.3e}")
        print(report(r))
        print(f"  [kW scale] gross {r['P_gross'] * 1e3:.3e} kW, recirc {r['P_recirc'] * 1e3:.3f} kW, Q_eng {r['Q_eng']:.3e}"
              f"  (fusion-off floor {r0['Q_eng']:.3e}; fusion share of gross {1 - r0['P_gross'] / r['P_gross']:.1e})")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
            if v > 1e-9:
                print(f"      {k:36s} {v * 1e3:9.4f} kW")
    return dict(Q_eng=r["Q_eng"], Q_eng_nofus=r0["Q_eng"], Q_sci=Qsci, r=r, n=n, tauE=tauE, tau_eq=tau_eq, E_fus=E_fus_shot, E_del=E_del)


def lawson_scan():
    """Q_sci of the lag burn vs n*tau_E, at the nominal temperatures: what confinement the bar needs."""
    print("--- Q_sci vs n*tau_E at Ti0 5 keV, Te0 0.6 keV (n 1e22) and Ti0 20, Te0 2.5 (n 1e22)")
    n = 1e22
    for Ti0, Te0 in ((5.0, 0.6), (20.0, 2.5), (50.0, 6.0)):
        row = []
        for ntau in (1e17, 1e18, 1e19, 1e20, 1e21, 1e22):
            r = burn(n, Ti0, Te0, ntau / n)
            row.append(f"{ntau:.0e}:{r['E_fus'] / r['W0']:.2e}")
        print(f"  Ti0 {Ti0:4.0f} Te0 {Te0:4.1f}: " + "  ".join(row))


def ceiling_scan():
    """Best Q_sci any confinement can give a bench D-D plasma whose charged products escape."""
    print("--- radiation-limited ceiling (perfect confinement, n-independent), Te0 = Ti0/8 vs Te0 = Ti0")
    best = 0
    for Ti0 in (5.0, 10.0, 20.0, 50.0, 100.0, 200.0):
        a, b = ceiling(1e22, Ti0, Ti0 / 8), ceiling(1e22, Ti0, Ti0)
        best = max(best, a, b)
        print(f"  Ti0 {Ti0:5.0f} keV: lag {a:.3f}   Te0 = Ti0 {b:.3f}")
    print(f"  maximum over the scan {best:.2f}")


def needed_qsci(eta_th=0.10, eta_rec=0.90):
    """Zero bench BOP. Per shot the unrecovered energy H = (1-eta_rec) E_field + W_p/eta_form becomes heat and
    must be recharged at 0.9; Q_eng = eta_th (E_fus + H) / (H/0.9) = 1 gives E_fus/W_p = (H/W_p)(1/(0.9 eta_th) - 1)."""
    # with E_field ~ W_p (beta ~ 0.75, x_s 0.7 -> E_field / W_p = 1/(1.5*0.755*0.49) = 1.8)
    ratio = 1 / (1.5 * (1 - 0.5 * X_S ** 2) * X_S ** 2)
    loss = ((1 - eta_rec) * ratio + 1 / 0.6) / 0.9
    q = loss / eta_th - (ratio * (1 - eta_rec) + 1 / 0.6)
    print(f"--- bar: E_field/W_p = {ratio:.2f}; with eta_rec {eta_rec}, eta_form 0.6, charger 0.9, eta_th {eta_th}, zero bench BOP,"
          f" Q_eng = 1 needs Q_sci = E_fus/W_p >= {q:.1f}")


if __name__ == "__main__":
    res = {k: run(k, p) for k, p in POINTS.items()}
    lawson_scan()
    ceiling_scan()
    needed_qsci()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} Q_sci {v['Q_sci']:.2e}" for k, v in res.items()))
