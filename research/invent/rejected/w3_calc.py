"""Calculations behind research/invent/rejected/w3.md (wall W3, cross-section and reactivity).

Run from the repo root:  .envs/sys/bin/python research/invent/rejected/w3_calc.py
Each section prints the number that kills the idea. Ledger scoring uses common/ledger.py.
"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "w3-gamow-channel"))
import physics as ph   # noqa: E402
import ledger as lg    # noqa: E402
import model as gc     # noqa: E402  (w3-gamow-channel: sigma_dt, slowing)

KEV = 1e3 * ph.E_CH
ARC = lg.arc_reference()
NE, T = 1.3e20, 14.0


def arc_with(P_fus, P_heat_add=0.0, eta_add=1.0, extra=None, name="ARC variant"):
    elec = 25 / 0.36 + 13.6 / 0.70 + P_heat_add / eta_add
    P_heat = 38.6 + P_heat_add
    c = lg.Concept(P_fus=P_fus, P_heat=P_heat, eta_heat=P_heat / elec, R_eq=ARC.R_eq,
                   extra_recirc=extra or {}, name=name)
    return lg.evaluate(c)


def q_needed():
    lo, hi = 1.0, 2.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if arc_with(525 * mid)["Q_eng"] < 2.0 else (lo, mid)
    return mid


print(f"ARC bar Q_eng {lg.evaluate(ARC)['Q_eng']:.2f}; P_fus multiplier needed for 2.0 at no cost: x{q_needed():.3f}")
print()

# 1. ----------------------------------------------------------------- isotope temperature split
print("1. Isotope temperature split (T_D != T_T at fixed ion pressure)")
# D-T reactivity of two Maxwellians depends on T_eff = (m_D T_T + m_T T_D)/(m_D + m_T) (standard result for
# two-temperature Maxwellians). Fixed n and T_D + T_T = 2T.
for dT in (2.0, 4.0):
    TD, TT = T + dT / 2, T - dT / 2
    Teff = (2 * TT + 3 * TD) / 5
    gain = ph.sigv_bh("DT", Teff) / ph.sigv_bh("DT", T)
    # D-T ion-ion equilibration, NRL formulary: nu = 1.8e-19 (m1 m2)^0.5 Z^4 n lnL / (m1 T2 + m2 T1)^1.5 (cgs, eV, grams)
    n_cm = 0.5 * 0.85 * NE * 1e-6
    lnL = 18.0
    mp = 1.6726e-24                                   # NRL form takes masses in grams
    nu = 1.8e-19 * np.sqrt(2 * mp * 3 * mp) * n_cm * lnL / (2 * mp * TT * 1e3 + 3 * mp * TD * 1e3) ** 1.5
    P_eq = 1.5 * n_cm * 1e6 * nu * (TD - TT) * KEV * 141 / 1e6   # MW over ARC volume
    print(f"   T_D-T_T {dT:.0f} keV: T_eff {Teff:.2f} keV, reactivity x{gain:.4f} (+{525*(gain-1):.0f} MW fusion); D-T equilibration {P_eq:.0f} MW "
          f"(nu_DT {nu:.0f} /s), against 105 MW total alpha heating")
print()

# 2. ----------------------------------------------------------------- injected fast-ion tail, any species/energy
print("2. Externally driven fast tail (NBI or ICRF wall-plug), D on thermal T at ARC conditions")
ions = gc.ions_of(NE)
best = (0, 0)
for E0 in (60, 107, 200, 400, 1000):
    _, nf = gc.slowing(E0, 2.0, 1.0, T, NE, ions, target_A=3.0, n_target=0.5 * 0.85 * NE)
    Q = nf * 17590 / E0
    best = max(best, (Q, E0))
    print(f"   D {E0:5d} keV: Q_tail (fusion/injected) {Q:.2f}")
for Te in (20.0, 30.0):
    _, nf = gc.slowing(300, 2.0, 1.0, Te, NE, ions, target_A=3.0, n_target=0.5 * 0.85 * NE)
    print(f"   D 300 keV at Te {Te:.0f}: Q_tail {nf*17590/300:.2f}")
Q, E0 = best
for eta in (0.4, 0.6):
    P = 50.0
    r = arc_with(525 + Q * P, P_heat_add=P, eta_add=eta, name="ARC + 50 MW tail")
    print(f"   +50 MW at Q_tail {Q:.2f}, wall-plug {eta}: Q_eng {r['Q_eng']:.2f}")
print("   marginal electric return per wall-plug MW ~ eta_wp * eta_th * (1 + 1.17 Q_tail)"
      f" = {0.6*0.4*(1+1.17*Q):.2f}  (< 1, and < ARC's 1.84)")
print()

# 3. ----------------------------------------------------------------- resonance targeting by operating temperature
print("3. Operate at a different T to sit on the 5He resonance (fixed pressure: P_fus ~ <sigma v>/T^2)")
Ts = np.arange(6, 80.1, 1.0)
fom = ph.sigv_bh("DT", Ts) / Ts ** 2
k = int(np.argmax(fom))
print(f"   <sigma v>/T^2 peaks at T {Ts[k]:.0f} keV; at 14 keV it is {fom[Ts == 14][0]/fom[k]:.3f} of peak; "
      f"at 64 keV {fom[Ts == 64][0]/fom[k]:.3f}")
print()

# 4. ----------------------------------------------------------------- p-11B resonance beam-target
print("4. p-11B 612 keV (CM) resonance beam-target: protons into a boron-rich plasma")
for Te, ne in ((30.0, 1e20), (100.0, 1e20), (150.0, 1e20)):
    nB = ne / 6.0                     # quasi-neutral pure boron target
    ions_b = [(nB, 11.0, 5.0)]
    Ec = ph.stix_Ec(Te, 1.0, ions_b, ne)
    E0 = 675.0                        # lab energy of the 612 keV CM resonance
    E = E0 * np.geomspace(1e-3, 1.0, 600)
    ts = gc.tau_s(1.0, 1.0, Te, ne)
    dEdt = 2 * E / ts * (1 + (Ec / E) ** 1.5)
    v = np.sqrt(2 * E * KEV / ph.AMU)
    sig = ph.sigma_pb(E * 11 / 12 / 1e3) * 1e-28     # barn -> m^2 (Nevins & Swain 2000 fit in physics.py)
    nf = np.trapezoid(nB * sig * v / dEdt, E)
    Q = nf * 8680 / E0
    print(f"   Te {Te:.0f} keV, Ec_p {Ec:.0f} keV: fusions/proton {nf:.2e}, Q_tail {Q:.3f}")
print()

# 5. ----------------------------------------------------------------- Salpeter weak screening in a tokamak plasma
print("5. Plasma (Debye) screening of the D-T barrier at ARC conditions")
lamD = np.sqrt(8.854e-12 * T * KEV / (NE * ph.E_CH ** 2))
U = ph.E_CH ** 2 / (4 * np.pi * 8.854e-12 * lamD)
print(f"   lambda_D {lamD:.2e} m, screening energy {U/ph.E_CH:.2e} eV, enhancement exp(U/T)-1 = {np.expm1(U/(T*KEV)):.1e}")
print()

# 6. ----------------------------------------------------------------- differential rotation of D and T
print("6. Species-differential flow to raise the D-T collision energy")
Lp = 0.3
v_dia = T * 1e3 / (9.2 * Lp)        # diamagnetic speed, T/(e B L_p), m/s, same sign for D and T per charge
v_thD = np.sqrt(2 * T * KEV / (2 * ph.AMU))
print(f"   E x B is species-independent; diamagnetic flows differ by ~{v_dia:.0f} m/s vs v_th,D {v_thD:.2e} m/s;"
      f" relative-energy gain ~ (dv/v)^2 = {(v_dia/v_thD)**2:.1e}")
print()

# 7. ----------------------------------------------------------------- alpha knock-on (NES) tail
print("7. Alpha nuclear-elastic knock-on of fuel ions (already present in ARC)")
# NES takes a few % of alpha energy into MeV-class fuel ions; upper bound: 5% of alpha power into D/T at 1 MeV
P_a = 105.0
for frac in (0.02, 0.05):
    _, nf = gc.slowing(1000, 2.0, 1.0, T, NE, ions, target_A=3.0, n_target=0.5 * 0.85 * NE)
    dP = frac * P_a * nf * 17590 / 1000
    print(f"   {frac:.0%} of alpha power as 1 MeV knock-ons: +{dP:.1f} MW fusion (x{1+dP/525:.3f}), already in a real ARC")
print()

# 8. ----------------------------------------------------------------- one-species polarization
print("8. Polarize one species only (e.g. polarized D NBI into unpolarized T)")
for PD, PT in ((0.8, 0.0), (0.4, 0.0)):
    print(f"   P_D {PD}, P_T {PT}: sigma gain {1 + 0.5*PD*PT:.3f}")
print()

# 9. ----------------------------------------------------------------- ion heating by ICRF instead of channeling
print("9. Hot-ion mode bought with wall-plug ion heating instead of channeled alpha power")
# use the w3-gamow-channel nominal ratio as an upper bound on what 60 MW of ion tail power buys
gain = 1.248
for eta in (0.4, 0.6):
    r = arc_with(525 * gain, P_heat_add=60.0, eta_add=eta, name="ARC + 60 MW wall-plug ion heating")
    print(f"   +60 MW to ions at wall-plug {eta}, P_fus x{gain}: Q_eng {r['Q_eng']:.2f}")
