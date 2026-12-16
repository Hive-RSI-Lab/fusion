"""Refutation of c2-penning-space-charge-cap (wall C2, grid and electrode loss).

Run from the repo root:  .envs/sys/bin/python research/invent/c2-penning-space-charge-cap/refute.py   (~1 s)

Imports the proposer's model.py and changes only what critique.md lists:
 P1  (in the proposer's favour) the Brillouin limit is not exact for a non-equilibrium converging electron
     flow. Barnes, Mitchell & Schauer 1997, Phys. Plasmas 4, 1745, "Beyond the Brillouin limit with the Penning
     fusion experiment", infer central densities up to ~35 n_B in the spherical focus. The cap scan allows
     n_e = 35 n_B [measured, inferred from the experiment].
 P2  the ions' own space charge fills the well. For a Gaussian ion cloud of peak f_core n_e and radius a/sqrt(x)
     the central potential it adds is e f_core n_e a^2 / (2 x eps0), i.e. a fraction 3 f_core / x of the
     electron well Phi = e n_e a^2 / (6 eps0). The well left for the ions is Phi_eff = Phi (1 - 3 f_core / x),
     and at the same x = Phi_eff / T_i the ions are colder: T_i = Phi_eff / x. (Standard electrostatics of a
     Gaussian charge, phi(0) = rho0 s^2 / (2 eps0) [derived].) The electrons still cost e Phi each (real
     supply). The ion density profile is kept as the proposer's (favourable).
 P3  POPS compression C = 10 is [invented]; no experiment has shown an ion-density compression factor on the
     fusion integral. C is capped at 3 (the proposer's own nominal) in the optimistic point and the cap scan.
 P4  fusion-attributable Q_eng = (gross - gross with fusion off) / recirc. Every Q_eng the proposer reports is
     electron-loss heat recycled through the ORC, against copper-coil or bench load.
 P5  (sensitivity) classical electron confinement with 80 % ions present: the ion resonance instability
     ("Observation of the ion resonance instability", Phys. Rev. Lett. 70, 295 (1993), authors not re-checked)
     breaks the O'Neil confinement theorem in a pure-electron trap once ions are present. The optimistic point is
     shown with classical confinement (favourable) and with the nominal's 100 x Bohm.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402
from model import ph, Concept, evaluate, Assumptions  # noqa: E402


def physics_c(P, sc=True, n_mult=1.0):
    """Proposer's physics with the ion space-charge correction (P2) and an optional n_e multiplier (P1)."""
    P2 = dict(P, f_B=P["f_B"] * n_mult)
    x0 = M.physics(P2)                                    # electron side: a, N_e, T_e, P_e, tau_e unchanged
    s = 1.0 - 3.0 * P["f_core"] / P["x"] if sc else 1.0
    out = dict(x0, s=s)
    if s <= 0:
        out.update(P_fus=0.0, Qsci=0.0, Q_noe=0.0, T_i=0.0)
        return out
    T_i = s * P["Phi"] / P["x"]
    a, n_e = x0["a"], x0["n_e"]
    r_T = a / np.sqrt(P["x"])
    n_i0 = P["f_core"] * n_e
    N_i = n_i0 * np.pi ** 1.5 * r_T ** 3
    I2 = n_i0 ** 2 * (np.pi / 2) ** 1.5 * r_T ** 3
    sv = M.sigv_dd(T_i)
    P_fus = 0.5 * P["C"] * sv * M.E_DD * I2
    tau_ii = 2.09e7 * (T_i * 1e3) ** 1.5 * np.sqrt(2.0) / (n_i0 * 1e-6 * M.LNL)
    tau_P = tau_ii * np.sqrt(np.pi) / 2 * P["x"] * np.exp(P["x"])
    P_iP = N_i * (s * P["Phi"] + T_i) * 1e3 * ph.E_CH / tau_P
    n_gas = P["p_Pa"] / (M.K_B * 300)
    v_i = np.sqrt(3 * T_i * 1e3 * ph.E_CH / M.M_D)
    nu_cx = n_gas * M.sigma_cx(1.5 * T_i) * v_i
    P_cx = N_i * nu_cx * 3.0 * T_i * 1e3 * ph.E_CH
    P_br = ph.brems_rider(1.0, x0["T_e"], 1.0) * n_e * N_i
    P_abs = x0["P_e"] + P_iP + P_cx + P_br
    out.update(T_i=T_i, sv=sv, P_fus=P_fus, P_iP=P_iP, P_cx=P_cx, P_br=P_br, P_abs=P_abs, Qsci=P_fus / P_abs,
               Q_noe=P_fus / (P_iP + P_cx + P_br))
    return out


def ledger(P, x):
    P_coil = M.solenoid_power_W(P["B"]) if P["magnet"] == "cu" else 0.0
    bop = {k: v * 1e-3 for k, v in M.BOP_KW.items()}
    c = Concept(P_fus=x["P_fus"] * 1e-6, f_n=M.F_N_DD, M_n=1.0, P_heat=x["P_abs"] * 1e-6, eta_heat=0.85,
                superconducting=False, P_coil_resistive=P_coil * 1e-6, R_eq=0.3, eta_th=P["eta_th"],
                extra_recirc=bop, name="refute")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    c.P_fus = 0.0
    r0 = evaluate(c, Assumptions(P_site_ref=0.0))
    return dict(Q_eng=r["Q_eng"], Q_floor=r0["Q_eng"], Q_fus=(r["P_gross"] - r0["P_gross"]) / r["P_recirc"],
                P_coil=P_coil)


CORR = {"pessimistic": {}, "nominal": {}, "optimistic": {"C": 3.0}}

if __name__ == "__main__":
    # check: with no correction the chain reproduces the proposer exactly
    for name, P in M.POINTS.items():
        a, b = M.physics(P), physics_c(P, sc=False)
        assert abs(a["Qsci"] / b["Qsci"] - 1) < 1e-12 and abs(a["P_fus"] / b["P_fus"] - 1) < 1e-12, name
    res = {}
    for name, P in M.POINTS.items():
        ref = M.run(name, P, verbose=False)
        Pc = dict(P, **CORR[name])
        x = physics_c(Pc)
        L = ledger(Pc, x)
        res[name] = (x, L)
        print(f"=== {name}: Phi {P['Phi']:.0f} kV, B {P['B']} T, f_core {P['f_core']}, x {P['x']}, C {P['C']} -> {Pc['C']}")
        print(f"  proposer : Q_sci {ref['Q_sci']:.3e}, P_fus {ref['P_fus']:.3e} W, Q_eng {ref['Q_eng']:.3e}"
              f" (fusion-off floor {ref['Q_eng_nofus']:.3e}); Q_sci if electrons were free {ref['Q_noe']:.3e}")
        print(f"  P2 well left {x['s']:.3f} Phi -> T_i {x['T_i']:.2f} keV, <sv> {x['sv']:.3e};"
              f" P_fus {x['P_fus']:.3e} W, electron loss {x['P_e']:.3e} W")
        print(f"  corrected: Q_sci {x['Qsci']:.3e} (electrons free {x['Q_noe']:.3e}), Q_eng {L['Q_eng']:.3e}"
              f" (floor {L['Q_floor']:.3e}, fusion-attributable {L['Q_fus']:.1e}); magnet {L['P_coil'] / 1e3:.3g} kW")
    Po = dict(M.POINTS["optimistic"], C=3.0, tau_e="bohm", k_bohm=100.0)
    xo = physics_c(Po)
    Lo = ledger(Po, xo)
    print(f"  P5 optimistic with 100 x Bohm electrons: electron loss {xo['P_e']:.3e} W, Q_sci {xo['Qsci']:.3e},"
          f" Q_eng {Lo['Q_eng']:.3e} (fusion-attributable {Lo['Q_fus']:.1e})")
    Pn = dict(M.POINTS["nominal"], magnet="pm")
    xn = physics_c(Pn)
    Ln = ledger(Pn, xn)
    print(f"  nominal with a 0.3 T permanent magnet: Q_sci {xn['Qsci']:.3e}, Q_eng {Ln['Q_eng']:.3e}"
          f" (floor {Ln['Q_floor']:.3e}, fusion-attributable {Ln['Q_fus']:.1e}) -- recycled electron heat")

    print("--- cap at 300 kV, 10 T (proposer: n_B, f_core 1, x 4, C 10, no ion space charge)")
    base = dict(M.POINTS["nominal"], Phi=300.0, B=10.0, f_B=1.0, x=4.0)
    prop = physics_c(dict(base, f_core=1.0, C=10.0), sc=False)
    print(f"  proposer cap: P_fus {prop['P_fus']:.3e} W")
    best = {}
    for label, nm, C in (("n_B, C 10", 1.0, 10.0), ("35 n_B, C 10", 35.0, 10.0), ("35 n_B, C 3", 35.0, 3.0)):
        bb = (0, None)
        for f in np.linspace(0.02, 1.3, 400):
            xx = physics_c(dict(base, f_core=f, C=C), sc=True, n_mult=nm)
            if xx["P_fus"] > bb[0]:
                bb = (xx["P_fus"], f, xx["s"], xx["T_i"])
        best[label] = bb
        print(f"  with ion space charge, {label:13s}: best f_core {bb[1]:.2f} (well left {bb[2]:.2f}, T_i {bb[3]:.1f} keV)"
              f" -> P_fus {bb[0]:.3e} W; shortfall vs 25 kW x{25e3 / bb[0]:.1e}")
    n = res["nominal"]
    print(f"SUMMARY corrected nominal Q_sci {n[0]['Qsci']:.2e} Q_eng {n[1]['Q_eng']:.2e} (fusion-attributable"
          f" {n[1]['Q_fus']:.1e}); pessimistic Q_eng {res['pessimistic'][1]['Q_eng']:.2e} Q_sci"
          f" {res['pessimistic'][0]['Qsci']:.2e}; optimistic Q_eng {res['optimistic'][1]['Q_eng']:.2e} Q_sci"
          f" {res['optimistic'][0]['Qsci']:.2e}; cap at 300 kV 10 T {best['35 n_B, C 3'][0]:.2e} W")
