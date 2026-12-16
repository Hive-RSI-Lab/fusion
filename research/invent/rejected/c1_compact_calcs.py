"""Numbers for research/invent/rejected/c1-compact.md (wall C1, ion collisional relaxation / Rider's bound).

Run from the repo root:  .envs/sys/bin/python research/invent/rejected/c1_compact_calcs.py   (~5 s)
Reuses the held-beam model in research/invent/c1-held-resonant-beam/model.py (cross-sections, drag, coils).
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph                                    # noqa: E402

_spec = importlib.util.spec_from_file_location("hrb", os.path.join(HERE, "..", "c1-held-resonant-beam", "model.py"))
hrb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hrb)

E_CH, AMU, EPS0, ME, KE2 = ph.E_CH, ph.AMU, 8.8541878128e-12, 9.1093837e-31, 2.307077e-28
MEV = 1e6 * E_CH


def sigv_beam(fuel, Ecm):
    """sigma * v_rel and energy per reaction at a CM energy (keV), from the held-beam model."""
    f = hrb.FUELS[fuel]
    (Ab, _), (At, _) = f["beam"], f["targ"]
    mu = Ab * At / (Ab + At) * AMU
    s, Ech, En = hrb.sigma(fuel, Ecm)
    return s * np.sqrt(2 * Ecm * 1e3 * E_CH / mu), Ech + En


def row1_pure_ion():
    print("== 1. electron-free (non-neutral, pure ion) holding: Brillouin limit n_i <= eps0 B^2 / (2 m_i)")
    for fuel, Ecm, mi in (("pB", 600.0, 1.007), ("DHe3", 290.0, 2.014)):
        for B in (2.0, 6.0):
            n = EPS0 * B ** 2 / (2 * mi * AMU)       # beam-species mass sets the limit (lightest ion, Davidson 1990)
            sv, E = sigv_beam(fuel, Ecm)
            p_fus = (n / 2) ** 2 * sv * E               # best case: half beam, half target at the resonance
            V = np.pi * hrb.GEOM["a"] ** 2 * hrb.GEOM["L"]
            P_coil = hrb.coil_power(B, hrb.GEOM["a"] + 0.05, 0.10, 1.0)
            print(f"   {fuel:5s} B {B:.0f} T: n_max {n:.3g} m^-3, p_fus {p_fus:.3g} W/m^3, P_fus {p_fus*V:.3g} W in "
                  f"{V:.3f} m^3; copper coil {P_coil/1e3:.4g} kW -> P_fus/P_coil {p_fus*V/P_coil:.2g}")


def row2_orbital_trap():
    print("== 2. electrostatic orbital trap (Orbitron / Kingdon / IEC turning points): space-charge limit")
    for V_kV, r in ((100.0, 0.05), (1000.0, 0.10)):
        n = EPS0 * V_kV * 1e3 / (E_CH * r ** 2)            # space charge equal to the applied potential
        for fuel, Ecm in (("pB", 600.0), ("DD", 1000.0)):
            sv, E = sigv_beam(fuel, Ecm) if fuel == "pB" else (None, None)
            if fuel == "DD":
                s1, a1, b1 = hrb.sigma("DD", Ecm)
                sv = s1 * np.sqrt(2 * Ecm * 1e3 * E_CH / (1.007 * AMU)); E = a1 + b1
            p = (n / 2) ** 2 * sv * E
            vol = 4 / 3 * np.pi * r ** 3
            print(f"   {V_kV:.0f} kV, r {r*100:.0f} cm, {fuel}: n {n:.3g}, P_fus {p*vol:.3g} W "
                  f"(well needs > 1 kW of supply idle and pumping)")
    print("   ion-ion Rider ratio R_ii max (ions only, n_e 1e20, Te 100 keV; c1-held-resonant-beam): DD 0.818, "
          "DHe3 0.831, pB 3.316")


def row3_comoving_electrons():
    print("== 3. colliding beams neutralised by co-moving electrons: each beam crosses the other's cold electrons")
    for fuel, Ecm in (("DHe3", 290.0), ("pB", 600.0)):
        f = hrb.FUELS[fuel]
        (Ab, Zb), (At, Zt) = f["beam"], f["targ"]
        mu = Ab * At / (Ab + At) * AMU
        v_rel = np.sqrt(2 * Ecm * 1e3 * E_CH / mu)
        sv, E = sigv_beam(fuel, Ecm)
        n_t = 1e20
        n_e = Zt * n_t
        # Bethe stopping of an ion (charge Zb, speed v_rel) on free cold electrons, lnL ~ ln(2 me v^2 / I) -> 10
        dEdt_e = 4 * np.pi * KE2 ** 2 * Zb ** 2 * n_e * 10.0 / (ME * v_rel)
        dEdt_i = 4 * np.pi * KE2 ** 2 * Zb ** 2 * Zt ** 2 * n_t * 20.0 / (At * AMU * v_rel)
        R_e = n_t * sv * E / (dEdt_e + dEdt_i)
        print(f"   {fuel}: E_cm {Ecm:.0f} keV, v_rel {v_rel:.3g} m/s; electron/ion drag {dEdt_e/dEdt_i:.3g}; "
              f"R = P_fus/P_drag {R_e:.3g}")


def row4_lnlambda():
    print("== 4. lower the Coulomb log by density (fewer small-angle collisions per fusion)")
    f = hrb.FUELS["pB"]
    for target in (10.0, 5.0):
        for ne in np.geomspace(1e20, 1e33, 2000):
            L = hrb.lnlam_ii(661.0, f["beam"], f["targ"], ne, 25.0)
            if L <= target:
                break
        L = hrb.lnlam_ii(661.0, f["beam"], f["targ"], ne, 25.0)
        hbar = 1.054571817e-34
        E_F = hbar ** 2 * (3 * np.pi ** 2 * ne) ** (2 / 3) / (2 * ME) / (1e3 * E_CH)
        n_solid_B = 1.3e29
        print(f"   lnL_ii {L:.1f} (target {target:.0f}, from 21) at n_e {ne:.3g} m^-3 = {ne/n_solid_B/5:.3g} x solid boron electrons; "
              f"electron Fermi energy {E_F:.3g} keV; pressure at Te 25 keV {ne*25e3*E_CH:.3g} Pa")


def row5_polarised():
    print("== 5. spin-polarised D-He3 (sigma x 1.5) on the c1-held-resonant-beam nominal point")
    p = hrb.POINTS["nominal"]
    Qs, Eb, Te, x_b = hrb.best_ratios("DHe3", p)
    ne = hrb.best_density("DHe3", Eb, Te, x_b, p)
    q0, r0, _ = hrb.ledger_point("DHe3", Eb, Te, x_b, ne, p, "base")
    orig = hrb.sigma
    hrb.sigma = lambda fuel, E: tuple(np.array(orig(fuel, E)) * np.array([1.5, 1.0, 1.0]))
    q1, r1, _ = hrb.ledger_point("DHe3", Eb, Te, x_b, ne, p, "polarised")
    hrb.sigma = orig
    print(f"   Q_sci {q0['Q_sci']:.3f} -> {q1['Q_sci']:.3f}; Q_eng {r0['Q_eng']:.3f} -> {r1['Q_eng']:.3f} "
          f"(polariser and depolarisation losses not charged)")


def row6_screening():
    print("== 6. thick target with metal electron screening (U_e 300 eV) for D-D")
    EG = (np.pi * (1 / 137.036)) ** 2 * 2 * (2.0141 * 931494.0 / 2)   # Gamow energy (pi alpha Z1 Z2)^2 2 mu c^2, keV
    for Ecm in (5.0, 10.0, 50.0):
        f = np.exp(0.5 * np.sqrt(EG / Ecm) * 0.3 / Ecm)
        print(f"   E_cm {Ecm:.0f} keV: Gamow {EG:.0f} keV, enhancement {f:.3f}")
    f10 = np.exp(0.5 * np.sqrt(EG / 10.0) * 0.3 / 10.0)
    print(f"   thick-target D-D fusion energy per beam energy (c3-compact row 3, Te 10 eV): 1.10e-6; even if every "
          f"reaction gained the 10 keV factor: {1.10e-6 * f10:.3g}")


def row7_high_energy_pb():
    print("== 7. ride the loosest point of Rider's ratio: p-B11 at E_cm ~3-4 MeV, R_ii 3.3, needs Te >~ 300 keV")
    sv, E = sigv_beam("pB", 3600.0)
    ne = 1e20
    n_t = ne / 6.0                    # n_b = n_t (protons on B5+): n_e = 5 n_t + n_b
    Zeff = (25 * n_t + n_t) / ne
    p_fus = n_t * n_t * sv * E
    for Te in (100.0, 300.0, 1000.0):
        P_br = ph.brems_rider(ne, Te, Zeff)
        print(f"   Te {Te:.0f} keV: P_fus {p_fus:.3g} W/m^3 (n_e 1e20, n_b = n_t), bremsstrahlung (Rider, Zeff {Zeff:.2f}) "
              f"{P_br:.3g} W/m^3, P_fus/P_br {p_fus/P_br:.3g}")


if __name__ == "__main__":
    row1_pure_ion()
    row2_orbital_trap()
    row3_comoving_electrons()
    row4_lnlambda()
    row5_polarised()
    row6_screening()
    row7_high_energy_pb()
