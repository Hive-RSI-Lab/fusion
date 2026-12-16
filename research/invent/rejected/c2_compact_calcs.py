"""Numbers for research/invent/rejected/c2-compact.md (wall C2, grid and electrode loss and heating).

Run from the repo root:  .envs/sys/bin/python research/invent/rejected/c2_compact_calcs.py   (~1 s)
Every row of c2-compact.md quotes a line printed here. Sources are in the .md table.
The D-D cross-section, D+ + D2 charge-exchange curve and thick-target yield are imported from
research/invent/c2-current-shielded-grid/model.py so the two files cannot drift apart.
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "m1", os.path.join(HERE, "..", "c2-current-shielded-grid", "model.py"))
m1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m1)

KEV = 1e3 * ph.E_CH
E_DD = m1.E_DD                       # mean prompt energy per D-D reaction, J
M_D = m1.M_D
SIGMA_SB = 5.670374e-8
RHO_CU = 1.72e-8

# Bench thermal plant: every watt in or out ends as heat; gross = eta_th (P_fus + P_in),
# recirc >= P_in / eta_s.  Q_eng <= eta_th eta_s (1 + Q_sci)  ->  Q_sci needed for Q_eng = 1.
ETA_TH, ETA_S = 0.08, 0.85           # small ORC upper end (Quoilin 2013); switch-mode supply
Q_SCI_BAR = 1.0 / (ETA_TH * ETA_S) - 1.0
P_BOP = 2.0e3                        # W, bench balance of plant (turbo, chiller, controls, supplies)


def row1_cx_ceiling():
    print("Row 1  perfect (or absent) grid in a gas-target fusor: charge exchange caps Q_sci at any voltage")
    best = (0, 0)
    for E in (20, 40, 60, 100, 150, 200, 300, 600, 1000):
        Ycx = 2 * m1.sigma_dd(E / 2) / m1.sigma_cx(E)
        Yth = m1.thick_target_yield(E)
        q_cx = Ycx * E_DD / (E * KEV)
        q_th = Yth * E_DD / (E * KEV)
        best = max(best, (max(q_cx, q_th), E))
        print(f"  E {E:5d} keV: before first cx Q_sci {q_cx:.3e}; whole slowing-down (thick target) Q_sci {q_th:.3e}")
    print(f"  best {best[0]:.3e} at {best[1]} keV; short of the bar {Q_SCI_BAR:.1f} by {Q_SCI_BAR / best[0]:.1e}")
    return best[0]


def row2_radiative_grid(q_ceiling_60):
    print("Row 2  radiation-cooled tungsten grid: the heat it can shed caps the input power")
    eps, Tg, Tr = 0.35, 3000.0, 0.95           # W emissivity at 3000 K, grid temperature, transparency
    for rg in (0.025, 0.05, 0.10):
        A = np.pi * (1 - Tr) * 4 * np.pi * rg ** 2  # wire surface = pi x projected area
        P = eps * SIGMA_SB * Tg ** 4 * A
        print(f"  grid radius {rg * 100:.1f} cm: wire surface {A * 1e4:.1f} cm^2, radiates {P / 1e3:.2f} kW at 3000 K "
              f"-> P_fus <= {P * q_ceiling_60:.2e} W at the 60 keV ceiling Q_sci {q_ceiling_60:.2e}")


def row3_pulsed_grid():
    print("Row 3  pulsed grid (thermal inertia instead of cooling)")
    rho_cp = 19300 * 150.0                    # W: density x c_p (room-temperature c_p; rises ~20 % by 3000 K)
    rg, Tr, d = 0.05, 0.95, 1e-3              # grid radius, transparency, wire diameter
    V = (1 - Tr) * 4 * np.pi * rg ** 2 * d * np.pi / 4   # wire volume: projected area x (pi d / 4)
    E = rho_cp * 2700.0 * V
    print(f"  grid wire volume {V * 1e6:.2f} cm^3; heat to go from 300 K to 3000 K {E / 1e3:.1f} kJ per pulse;"
          f" average power still set by row 2; Q_sci per pulse unchanged (density-free yield)")


def row4_cooled_grid(best):
    print("Row 4  actively cooled or liquid-metal grid (heat is no longer the limit)")
    P_need = 25e3
    print(f"  at the best ceiling Q_sci {best:.2e}: input for P_fus 25 kW = {P_need / best:.2e} W;"
          f" Q_eng <= {ETA_TH * ETA_S * (1 + best):.4f} (the input heat recycled, fusion share {best / (1 + best):.1e})")


def row5_see():
    print("Row 5  secondary-electron suppression at the cathode")
    for g in (1.0, 2.0, 3.0):
        print(f"  gamma {g:.0f}: input power falls at most by 1 + gamma = {1 + g:.0f}x; "
              f"Q_sci of the nominal plain fusor 4.3e-9 -> {4.3e-9 * (1 + g):.1e}")


def row6_polywell():
    print("Row 6  bench copper Polywell (magnetically insulated electron well, six coils, R_coil 0.15 m)")
    Rc, A_cu = 0.15, 0.05 * 0.05 * 0.7
    Te_keV, Phi = 10.0, 10e3
    for B in (0.1, 0.3, 1.0):
        NI = 2 * Rc * B / ph.MU0                       # single-loop centre field B = mu0 NI / (2R)
        P_coil = 6 * RHO_CU * NI ** 2 * 2 * np.pi * Rc / A_cu
        n_beta = B ** 2 / (2 * ph.MU0) / (Te_keV * KEV)   # beta = 1 electron density
        v_e = np.sqrt(8 * Te_keV * KEV / (np.pi * ph.ME))
        rho_e = ph.ME * np.sqrt(2 * Te_keV * KEV / ph.ME) / (ph.E_CH * B)
        A_hole = 14 * np.pi * rho_e ** 2              # 6 face + 8 corner point cusps, radius ~ rho_e
        r_core = 0.1
        Vc = 4 / 3 * np.pi * r_core ** 3
        n_i = n_beta                                  # ions at the electron density, best case
        T_i = Phi / 1e3 / 2
        Pf = 0.5 * n_i ** 2 * (ph.sigv_bh("DDn", T_i) + ph.sigv_bh("DDp", T_i)) * E_DD * Vc
        for G in (1.0, 100.0):
            I_e = ph.E_CH * n_beta * v_e / 4 * A_hole / G
            print(f"  B {B:.1f} T: coils {P_coil / 1e3:8.1f} kW; beta-1 n_e {n_beta:.2e}; cusp hole radius {rho_e * 1e3:.2f} mm;"
                  f" G {G:5.0f}: electron loss {I_e * Phi / 1e3:9.1f} kW; P_fus (n_i = n_e, T_i {T_i:.0f} keV, r 0.1 m) {Pf:.2e} W;"
                  f" Q_sci <= {Pf / (I_e * Phi):.2e}")


def row7_eibt():
    print("Row 7  electrostatic ion-beam trap (two electrostatic mirrors, no grid in the beam)")
    V, L = 30e3, 0.4
    for rb, f in ((1e-3, 0.01), (3e-3, 0.03)):
        n = 4 * ph.EPS0 * f * V / (ph.E_CH * rb ** 2)   # beam self-potential ~ e n rb^2 / (4 eps0) <= f V
        E = V / 1e3                                      # lab energy keV; counter-moving halves: E_cm = E
        v = np.sqrt(2 * E * KEV / M_D)
        Pf = (n / 2) ** 2 * m1.sigma_dd(E) * 2 * v * E_DD * np.pi * rb ** 2 * L
        print(f"  beam radius {rb * 1e3:.0f} mm, self-potential {f * 100:.0f} % of {V / 1e3:.0f} kV: n {n:.2e} m^-3, "
              f"P_fus {Pf:.2e} W")


def row8_electron_orbitron():
    print("Row 8  electron Orbitron (positive wire, orbiting electrons make the ion well)")
    R, rw = 0.1, 1e-3
    for Phi in (30e3, 100e3):
        lam = 2 * np.pi * ph.EPS0 * Phi / np.log(R / rw)  # full electron line charge whose own field = Phi
        n_e = lam / (ph.E_CH * np.pi * R ** 2)
        T = Phi / 1e3 / 4
        Pf_L = 0.5 * n_e ** 2 * (ph.sigv_bh("DDn", T) + ph.sigv_bh("DDp", T)) * E_DD * np.pi * R ** 2
        print(f"  Phi {Phi / 1e3:.0f} kV: electron line charge {lam:.2e} C/m, mean n_e {n_e:.2e} m^-3, "
              f"ions at n_e and T_i {T:.1f} keV: P_fus {Pf_L:.2e} W per metre")


def row9_pm_beams():
    print("Row 9  counter-streaming D beams in a Penning-Malmberg trap (single-species Brillouin limit)")
    Eb = 50.0
    for B in (1.0, 10.0):
        nB = ph.EPS0 * B ** 2 / (2 * M_D)
        v = np.sqrt(2 * Eb * KEV / M_D)
        Vc = np.pi * 0.05 ** 2 * 0.5
        Pf = (nB / 2) ** 2 * m1.sigma_dd(2 * Eb) * 2 * v * E_DD * Vc
        print(f"  B {B:4.1f} T: n_Brillouin(D) {nB:.2e} m^-3; two {Eb:.0f} keV beams (E_cm {2 * Eb:.0f} keV) in r 5 cm x 0.5 m:"
              f" P_fus {Pf:.2e} W")


if __name__ == "__main__":
    print(f"Bar: Q_eng <= eta_th eta_s (1 + Q_sci): with eta_th {ETA_TH}, eta_s {ETA_S}, Q_eng = 1 needs Q_sci >= {Q_SCI_BAR:.1f};"
          f" a {P_BOP / 1e3:.0f} kW balance of plant alone needs P_fus >= {P_BOP / ETA_TH / 1e3:.0f} kW")
    best = row1_cx_ceiling()
    q60 = 2 * m1.sigma_dd(30) / m1.sigma_cx(60) * E_DD / (60 * KEV)
    q60 = max(q60, m1.thick_target_yield(60) * E_DD / (60 * KEV))
    row2_radiative_grid(q60)
    row3_pulsed_grid()
    row4_cooled_grid(best)
    row5_see()
    row6_polywell()
    row7_eibt()
    row8_electron_orbitron()
    row9_pm_beams()
