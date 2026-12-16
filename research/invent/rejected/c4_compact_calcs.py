"""Numbers for research/invent/rejected/c4-compact.md (wall C4, pulsed-power wall-plug efficiency).

Run from the repo root:  .envs/sys/bin/python research/invent/rejected/c4_compact_calcs.py   (~1 s)
Each block prints the number that rules its row out. Kit: research/invent/common/physics.py.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402

KEV = 1e3 * ph.E_CH
MEV = ph.MEV


def p_dd(n, T):
    return 0.5 * n * n * (ph.sigv_bh("DDn", T) * 3.27 + ph.sigv_bh("DDp", T) * 4.03) * MEV


def p_dt(n, T):
    return 0.25 * n * n * ph.sigv_bh("DT", T) * 17.59 * MEV


# nominal bench circuit numbers from research/invent/c4-twin-bank-shuttle (printed by its model.py)
E_BANK, E_ABS, E_FUS_NOM, E_CCT, RECIRC_KW = 186.7e3, 37500.0, 6.355e-3, 11265 + 498, 65.583
L_LOAD, I_PK, T_HALF = 519e-9, 500e3, 30e-6

print("R1 field-recycling bound: fusion energy per joule of confining field, beta = 1, burn time t")
for fuel, pf in (("D-D", p_dd), ("D-T (reference)", p_dt)):
    for B, T, t in ((10, 10, 10e-6), (25, 30, 100e-6)):
        pB = B * B / (2 * ph.MU0)
        n = pB / (2 * T * KEV)
        ratio = pf(n, T) * t / pB
        print(f"  {fuel:16s} B {B} T, T {T} keV, t {t * 1e6:.0f} us: n {n:.2e}, E_fus/E_field {ratio:.2e};"
              f" field recovery needed for break-even at eta_th 0.1, charger 0.9: {1 - 0.09 * ratio:.7f}")

print("R2 persistent superconducting bias plus pulsed trim")
for C in (2, 3, 5):
    saved = 1 / C ** 2
    print(f"  B_peak/B_bias {C}: pulsed field energy saved {saved:.3f}; Q_eng multiplier at most {1 / (1 - saved):.3f}")
# 4 K cryocooler: ~1 W lift for ~ 1 kW electric class (UNVERIFIED); a bench coil has 1-10 W of heat leak
print("  cryocooler wall plug for 5 W at 4 K at 1 kW/W: 5 kW, against 65.6 kW nominal recirc: "
      f"{5 / RECIRC_KW:.3f} of recirc added, saving at C = 3 is {E_BANK / 9 / E_BANK:.3f} of the driver")

print("R3 HTS inductive store with a SiC opening switch at 500 kA")
r_dev, i_dev, v_dev = 10e-3, 100.0, 1200.0     # one 1.2 kV SiC MOSFET, ~10 mOhm at ~100 A (datasheet class)
V_open = L_LOAD * I_PK / 1e-6                    # opening into the load in ~1 us
n_par, n_ser = I_PK / i_dev, np.ceil(V_open / (0.6 * v_dev))
R_sw = r_dev * n_ser / n_par
E_store = 0.5 * 2e-6 * I_PK ** 2               # 2 uH storage coil
P_charge = 10e3
t_charge = E_store / P_charge
E_cond = R_sw * I_PK ** 2 * t_charge / 3       # current ramps linearly: <I^2> = I^2/3
print(f"  opening voltage {V_open / 1e3:.0f} kV -> {n_ser:.0f} series x {n_par:.0f} parallel, R_on {R_sw * 1e6:.1f} uOhm,"
      f" P at 500 kA {R_sw * I_PK ** 2 / 1e6:.1f} MW")
print(f"  store 2 uH at 500 kA = {E_store / 1e3:.0f} kJ; charge at 10 kW takes {t_charge:.0f} s; switch conduction loss"
      f" {E_cond / 1e6:.1f} MJ = {E_cond / E_store:.0f}x the stored energy")
L_hts_ok = R_sw * I_PK ** 2 / (2 * E_store)
print(f"  store decay rate through the switch R/L = {R_sw / 2e-6:.0f} /s (time constant {2e-6 / R_sw * 1e3:.1f} ms)")

print("R4 Marx / LTD with gas switches into an inductive pinch load (no recovery)")
f_cb = E_BANK / E_ABS
print(f"  stored / absorbed {f_cb:.2f}: any crowbarred or matched-then-dumped driver pays this; nominal Q_eng crowbarred"
      " 0.0184 (c4-twin-bank-shuttle); LTD transfer efficiency 0.7-0.8 into a resistive matched load does not apply")
shots = 1.0 * 3.15e7
for life in (1e5, 1e6, 1e7):
    print(f"  spark-gap life {life:.0e} shots at 1 Hz: {shots / life:.1f} gap rebuilds per year per gap")

print("R5 flywheel / compulsator direct drive")
t_comp = 1e-3
dIdt_need, dIdt_comp = np.pi * I_PK / T_HALF, I_PK / t_comp
print(f"  di/dt needed {dIdt_need / 1e9:.1f} kA/us vs compulsator-class 1 ms rise {dIdt_comp / 1e9:.2f} kA/us"
      f" (x{dIdt_need / dIdt_comp:.0f}); needs an inductive store + opening switch at transfer eff <= 0.5")
for eta_c in (0.3, 0.5):
    print(f"  with compression stage eff {eta_c}: driver loss per J absorbed >= {1 / eta_c:.1f} J vs shuttle 1.365 J")

print("R6 Stirling / ORC on driver heat at ~330 K")
T_h, T_c = 330.0, 300.0
carnot = 1 - T_c / T_h
prac = 0.4 * carnot
print(f"  Carnot {carnot:.3f}, practical (0.4 Carnot) {prac:.3f}; nominal bank+switch heat {E_CCT / 1e3:.2f} kW ->"
      f" {prac * E_CCT / 1e3:.2f} kW, Q_eng +{prac * E_CCT / 1e3 / RECIRC_KW:.4f}")

print("R7 inductive direct conversion of D-D charged products")
f_ch = 1 - 0.336
for eta_dc in (0.5, 0.8):
    mult = (f_ch * eta_dc + (1 - f_ch) * 0.1) / 0.1
    print(f"  eta_dc {eta_dc}: fusion-electric multiplier {mult:.2f} vs thermal 0.1; nominal Q_sci gap 8.3e7")

print("R8 switchless continuously ringing tank (pinch re-forms every half-cycle)")
for Qt in (1e2, 1e3):
    loss = np.pi * E_BANK / Qt
    f_rep = 1 / (2 * T_HALF)
    print(f"  tank Q {Qt:.0e}: loss per half-cycle {loss / 1e3:.2f} kJ, at {f_rep / 1e3:.1f} kHz {loss * f_rep / 1e6:.0f} MW tank"
          f" + {E_ABS * f_rep / 1e6:.0f} MW plasma absorption into a 0.5 m device")
print(f"  tank Q for tank loss < E_fus per half-cycle (nominal y): {np.pi * E_BANK / E_FUS_NOM:.1e}")

print("R9 mechanical / liner rebound recovery: research/novel/r2/focus-jets-ct RCL adds 0.02-0.15 to Q_eng at GJ scale")

print("R10 battery or better charger in place of a 0.90 charger")
for eta in (0.95, 0.97):
    print(f"  charger {eta}: Q_eng multiplier at most {eta / 0.90:.3f}")
print("  battery buffer: round trip 0.90-0.95 sits in series with a charger: multiplier <= 1.0")

print("R11 kHz magnetic-pulse-compression micro plasma focus with energy reflux")
Y0, E0 = 1e8, 2.9e3                 # UNU/ICTP PFF 2.9 kJ, ~1e8 D-D neutrons per shot (UNVERIFIED)
E_n = (3.27 + 4.03) * MEV           # prompt D-D energy per n-branch event (equal branches)
for E in (10.0, 100.0, 1e3):
    Y = Y0 * (E / E0) ** 2
    q = Y * E_n / E
    print(f"  bank {E:.0f} J: Y {Y:.2e} n, E_fus {Y * E_n:.2e} J, E_fus/E_bank {q:.2e}"
          f" (bar with perfect reflux ~10 at eta_th 0.1)")

print("R12 HTS current-limiter-style self-crowbar (quench as opening switch)")
# YBCO normal-state resistivity ~ 1e-6 Ohm m with silver/copper stabiliser ~ 2e-8 Ohm m (UNVERIFIED)
print("  quench recovery time 0.1-1 s (UNVERIFIED) and the quench dumps the stored energy as heat in the tape:"
      " recovery fraction 0 by construction")
