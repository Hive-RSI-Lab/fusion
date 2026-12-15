"""W1 mechanism: thermionic topping on the photon heat of ARC (multiplier).

In an ARC-class plant most of the 144 MW of non-neutron power must leave as photons (core
bremsstrahlung and synchrotron, plus the divertor/SOL radiation that detachment needs). Photon
heat is deposited in the first micrometres of a surface, unlike neutron heat, so a thin tile can
run far hotter than the blanket. Here those tiles are thermionic emitters (1800-2000 K) whose
collectors sit at blanket temperature, so the converter's waste heat still reaches the turbine.
Gain over ARC = eta_TI * (1 - eta_th) * (photon power on converter tiles).
Run from repo root:  .envs/sys/bin/python research/invent/w1-photon-topping/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report, arc_reference, BAR_Q_ENG  # noqa: E402

# ARC V0, Sorbom et al. FED 100 (2015) 378, Table 1
R0, A, KAPPA, B0, V = 3.3, 1.13, 1.84, 9.2, 141.0
NE_AVG, NE0, T_AVG, T0 = 1.3e20, 1.8e20, 14.0, 27.0
P_FUS, P_LH, P_IC = 525.0, 25.0, 13.6
AN, AT = NE0 / NE_AVG - 1, T0 / T_AVG - 1
ETA_HEAT = (P_LH + P_IC) / (P_LH / 0.36 + P_IC / 0.70)
P_NONN = 0.2 * P_FUS + P_LH + P_IC          # alpha + heating, all ends on surfaces


def core_photons(Rw=0.8, Zeff=1.2):
    x = np.linspace(0, 1, 2001)[:-1]
    br = np.trapezoid(ph.brems_stott(NE0 * (1 - x) ** AN, T0 * (1 - x) ** AT, Zeff), x) * V / 1e6
    sy = ph.p_syn_albajar(R0, A, KAPPA, B0, NE0, T0, Rw, AN, AT) / 1e6
    return br, sy


def larmor_um(E_eV, B):
    return np.sqrt(2 * 9.109e-31 * E_eV * 1.602e-19) / (1.602e-19 * B) * 1e6


def plant(f_ph, f_cov, eta_ti, f_B, eta_inv, P_aux_e, name):
    f_dc = f_ph * f_cov                       # share of non-neutron power landing on converter tiles
    eta_dc = eta_ti * f_B * eta_inv
    c = Concept(P_fus=P_FUS, P_heat=P_LH + P_IC, eta_heat=ETA_HEAT, R_eq=R0, f_dc=f_dc, eta_dc=eta_dc,
                dc_waste_to_turbine=1.0, extra_recirc={"thermionic Cs/heaters/controls": P_aux_e}, name=name)
    return evaluate(c), f_dc * P_NONN, f_dc * P_NONN * eta_dc


POINTS = {  # f_ph, f_cov, eta_TI, f_B, eta_inv, P_aux_e
    "pessimistic": (0.60, 0.40, 0.05, 0.2, 0.95, 1.0),
    "nominal": (0.80, 0.60, 0.10, 0.5, 0.97, 0.5),
    "optimistic": (0.90, 0.85, 0.15, 1.0, 0.98, 0.3),
}

if __name__ == "__main__":
    br, sy = core_photons()
    print(f"ARC non-neutron power {P_NONN:.1f} MW; core bremsstrahlung {br:.1f} MW, net synchrotron (R_w 0.8) {sy:.1f} MW"
          f" = {(br + sy) / P_NONN:.2f} of it; the rest must be radiated in the SOL/divertor for detachment")
    for E in (0.5, 1.0, 2.0):
        print(f"    electron Larmor radius at {E} eV, {B0} T: {larmor_um(E, B0):.2f} um "
              f"(thermionic gaps 10-500 um) -> B across the gap blocks the current")
    # an isothermal emitter tile: surface heat flux it must take
    S_wall = 4 * np.pi ** 2 * R0 * A * np.sqrt((1 + KAPPA ** 2) / 2)
    print(f"first-wall area ~{S_wall:.0f} m^2; mean photon load at f_ph 0.8: {0.8 * P_NONN / S_wall:.2f} MW/m^2")
    sb = 5.670e-8
    for T in (1700, 1900, 2100):
        print(f"    blackbody at {T} K: {sb * T ** 4 / 1e6:.2f} MW/m^2 (emitter re-radiation stays in the cavity)")
    print("\n" + report(evaluate(arc_reference())))
    res = {}
    for lab, p in POINTS.items():
        r, Pin, Pel = plant(*p, f"ARC + photon thermionic topping ({lab})")
        print(f"\n--- {lab}: f_ph {p[0]}, coverage {p[1]}, eta_TI {p[2]}, B-field derate {p[3]}, inverter {p[4]}, "
              f"aux {p[5]} MWe")
        print(f"    photon power on converters {Pin:.1f} MW, thermionic electric {Pel:.1f} MW "
              f"(turbine loses {0.4 * Pel:.1f} MW of it), net gain {0.6 * Pel - p[5]:.1f} MWe")
        print(report(r))
        res[lab] = r
    # what converter efficiency would reach the bar even at full photon capture?
    for eta in np.arange(0.0, 1.0, 0.005):
        if plant(0.9, 1.0, eta, 1.0, 1.0, 0.0, "")[0]["Q_eng"] >= BAR_Q_ENG:
            print(f"\nbar needs eta_TI x f_B >= {eta:.3f} even with 90% radiated and 100% coverage")
            break
    # comparison: high-temperature photon-only helium loop instead of thermionics (delta eta on that share)
    for deta in (0.05, 0.10, 0.15):
        c = Concept(P_fus=P_FUS, P_heat=P_LH + P_IC, eta_heat=ETA_HEAT, R_eq=R0,
                    extra_thermal=deta / 0.40 * 0.8 * 0.6 * P_NONN, name="")
        print(f"    alt: photon-only hot loop with +{deta:.2f} cycle efficiency on 0.8x0.6 of the photons: "
              f"Q_eng {evaluate(c)['Q_eng']:.3f}")
    print("\nSUMMARY Q_eng nominal {:.3f}  low {:.3f}  high {:.3f}".format(
        res["nominal"]["Q_eng"], res["pessimistic"]["Q_eng"], res["optimistic"]["Q_eng"]))
