"""Refutation of thermionic topping on the photon heat of ARC (W1, round r1).

The proposer already finds it below the bar. This script corrects the three numbers that still
flatter it: the magnetic-field derate (the main-chamber field is nearly tangent to the wall, so it
lies across the gap: magnetron cut-off), the radiative bypass of a 1900 K emitter to the cold part
of the wall, and the low-voltage bus. Imports the proposer's model.py (unchanged).
Run from repo root:  .envs/sys/bin/python research/invent/w1-photon-topping/refute.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as m  # noqa: E402
from ledger import Concept, evaluate, BAR_Q_ENG  # noqa: E402

E, ME = 1.602e-19, 9.109e-31


def hull_cutoff_T(V, d):
    """Planar magnetron (Hull) cut-off: no vacuum electron reaches the anode for B > sqrt(2 m V / e) / d.
    Hull, Phys. Rev. 18 (1921) 31 [measured]."""
    return np.sqrt(2 * ME * V / E) / d


def plant_c(f_ph, f_cov, eta_ti, f_B, eta_inv, f_bypass, f_lead, P_aux_e, name=""):
    """Proposer's plant with converter input reduced by radiative bypass and output by lead loss.
    Bypassed and lead heat still reach the turbine (dc_waste_to_turbine 1, so the ledger handles it)."""
    f_dc = f_ph * f_cov
    eta_dc = eta_ti * f_B * eta_inv * (1 - f_bypass) * (1 - f_lead)
    c = Concept(P_fus=m.P_FUS, P_heat=m.P_LH + m.P_IC, eta_heat=m.ETA_HEAT, R_eq=m.R0, f_dc=f_dc,
                eta_dc=eta_dc, dc_waste_to_turbine=1.0,
                extra_recirc={"thermionic Cs/heaters/controls": P_aux_e}, name=name)
    return evaluate(c), f_dc * m.P_NONN * eta_dc


if __name__ == "__main__":
    q_arc = evaluate(m.arc_reference())["Q_eng"]
    print(f"ARC Q_eng {q_arc:.3f}; bar {BAR_Q_ENG}")

    # ---- flaw 1: field geometry. Main-chamber field lines hit the wall at 1-5 deg [measured: ITER/DEMO
    # first-wall shaping practice]; the converter gap is normal to the wall, so B is ~perpendicular to the
    # emitter-collector direction: crossed-field diode.
    print("\nflaw 1: crossed-field gap")
    for d_um in (10, 100, 500):
        print(f"    gap {d_um} um, 1 V: Hull cut-off {hull_cutoff_T(1.0, d_um * 1e-6):.3f} T "
              f"(field at the outboard wall ~6.9 T, inboard ~14 T)")
    # ignited Cs mode: cross-field electron mobility reduced by 1 + (w_ce tau)^2.
    # e-Cs momentum-transfer cross-section ~ 3e-18 m^2 near 0.5 eV with a deep Ramsauer-like minimum near 0.1 eV
    # (order of magnitude; UNVERIFIED, e.g. Nighan 1960s Cs data); Cs pressure 1-10 torr at reservoir 550-650 K.
    B = 6.9
    wce = E * B / ME
    for p_torr in (1, 3, 10):
        nCs = p_torr * 133.3 / (1.38e-23 * 1900)    # gap gas temperature ~ emitter side [invented]
        v = np.sqrt(2 * 0.5 * E / ME)
        nu = nCs * 3e-18 * v
        print(f"    Cs {p_torr} torr: nu_eCs {nu:.2e} s^-1, w_ce tau {wce / nu:.0f}, "
              f"cross-field mobility factor {1 / (1 + (wce / nu) ** 2):.1e}")
    print("    -> f_B is 1e-4-1e-2 for a field across the gap; the proposer's 0.2/0.5/1.0 assumes a field along it.")
    print("       Turning each tile so its gap runs along B needs the emitter face normal to the wall surface,")
    print("       i.e. not facing the plasma photons. [invented corrected f_B: 0.005 / 0.02 / 0.10]")

    # ---- flaw 2: radiative bypass. W total hemispherical emissivity ~0.25-0.30 at 1900 K
    # (Touloukian & DeWitt, TPRC Data Series vol. 7 (1970)) [measured]. Emission from the plasma face goes
    # back through the (IR-transparent) plasma; the share that lands on non-converter surfaces is lost
    # to the converter (it still reaches the turbine).
    sb = 5.670e-8
    eps = 0.27
    q_in = 0.8 * m.P_NONN / 218.0
    print("\nflaw 2: radiative bypass of the plasma-facing emitter face")
    for T in (1700, 1900, 2100):
        q_rad = eps * sb * T ** 4 / 1e6
        for cov in (0.4, 0.6, 0.85):
            print(f"    T {T} K, coverage {cov}: emits {q_rad:.2f} MW/m^2, lost to cold surfaces "
                  f"{q_rad * (1 - cov):.2f} = {q_rad * (1 - cov) / q_in:.2f} of the {q_in:.2f} MW/m^2 input")

    # ---- flaw 3: low-voltage bus. ~0.5-0.7 V per diode; a 3 MW array at the module is MA-class unless
    # thousands of diodes are put in series through the blanket, with insulators under neutron
    # radiation-induced conductivity. Lead + series-interconnect ohmic loss 5-20 % [invented].
    print("\nflaw 3: bus current at 0.6 V for 3.3 MW: {:.1f} MA (parallel) -> series strings with 14 T J x B on leads".format(
        3.3e6 / 0.6 / 1e6))

    POINTS = {  # f_ph, f_cov, eta_TI, f_B, eta_inv, bypass, lead, aux
        "pessimistic": (0.60, 0.40, 0.05, 0.005, 0.95, 0.30, 0.20, 1.0),
        "nominal": (0.80, 0.60, 0.10, 0.02, 0.97, 0.15, 0.10, 0.5),
        "optimistic": (0.90, 0.85, 0.15, 0.10, 0.98, 0.05, 0.05, 0.3),
    }
    print("\ncorrected points:")
    res = {}
    for k, p in POINTS.items():
        r, Pel = plant_c(*p)
        res[k] = r["Q_eng"]
        print(f"    {k:11s}: f_B {p[3]}, bypass {p[5]}, lead {p[6]}: thermionic electric {Pel:.2f} MW, "
              f"net {0.6 * Pel - p[7]:+.2f} MWe, Q_eng {r['Q_eng']:.3f}")
    print(f"\nSUMMARY corrected Q_eng nominal {res['nominal']:.3f} low {res['pessimistic']:.3f} "
          f"high {res['optimistic']:.3f} (ARC {q_arc:.3f}, bar {BAR_Q_ENG})")
