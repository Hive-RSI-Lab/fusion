"""Ruling-out numbers for research/invent/rejected/w1.md (wall W1, radiation).
Run from repo root:  .envs/sys/bin/python research/invent/rejected/w1_calcs.py"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate  # noqa: E402

R0, A, KAPPA, B0, V = 3.3, 1.13, 1.84, 9.2, 141.0
NE_AVG, NE0, T_AVG, T0 = 1.3e20, 1.8e20, 14.0, 27.0
AN, AT = NE0 / NE_AVG - 1, T0 / T_AVG - 1
P_FUS, P_LH, P_IC = 525.0, 25.0, 13.6
x = np.linspace(0, 1, 4001)[:-1] + 1.25e-4     # rho^2 midpoints, dV = V dx
ne = NE0 * (1 - x) ** AN
T = T0 * (1 - x) ** AT
E_KEV = 1.602e-16


def vint(f):
    return np.sum(f) * (x[1] - x[0]) * V


def arc_with_icrf(P_ic, extra=None):
    Ph = P_LH + P_ic
    eta = Ph / (P_LH / 0.36 + P_ic / 0.70)
    return evaluate(Concept(P_fus=P_FUS, P_heat=Ph, eta_heat=eta, R_eq=R0, extra_recirc=extra or {}))["Q_eng"]


def syn(Rw, Te0=T0):
    return ph.p_syn_albajar(R0, A, KAPPA, B0, NE0, Te0, Rw, AN, AT) / 1e6


print("== 1. reabsorbing bremsstrahlung in the plasma ==")
sT = 6.652e-29
print(f"Thomson/Compton mean free path at <n> {NE_AVG:.1e}: {1 / (NE_AVG * sT):.2e} m vs a = {A} m")
# free-free absorption (Rybicki & Lightman eq. 5.18b, cgs), Z=1, at h nu = Te = 14 keV
n_cc = NE_AVG * 1e-6
TK = 14e3 * 11604.5
nu = 14e3 * 1.602e-12 / 6.626e-27
alpha = 3.7e8 * TK ** -0.5 * n_cc ** 2 * nu ** -3 * (1 - np.exp(-1.0)) * 1.2  # gaunt ~1.2
print(f"inverse-bremsstrahlung absorption length at h nu = 14 keV: {1 / alpha / 100:.2e} m")
print(f"single-pass absorption probability over 2a: {2 * A / (1 / alpha / 100):.1e}")
Pbr = vint(ph.brems_stott(ne, T, 1.2)) / 1e6
print(f"ARC bremsstrahlung {Pbr:.2f} MW")

print("\n== 2. Zeff 1.2 -> 1.0 (cleaner core) ==")
Pbr1 = vint(ph.brems_stott(ne, T, 1.0)) / 1e6
print(f"brems {Pbr:.2f} -> {Pbr1:.2f} MW, saved {Pbr - Pbr1:.2f} MW; ICRF cut -> Q_eng {arc_with_icrf(P_IC - (Pbr - Pbr1)):.3f}")

print("\n== 3. Te < Ti in D-T ARC (hold electrons cooler) ==")
for r in (0.9, 0.8):
    Te = r * T
    dbr = Pbr - vint(ph.brems_stott(ne, Te, 1.2)) / 1e6
    dsy = syn(0.8) - syn(0.8, r * T0)
    Pie = vint(ph.p_ie(ne, Te, T, [(0.5 * ne, 2.5, 1)])) / 1e6
    print(f"Te/Ti {r}: brems saved {dbr:.1f} MW, synchrotron (R_w 0.8) saved {dsy:.1f} MW, "
          f"ion->electron exchange {Pie:.0f} MW that must be routed to ions (alpha power is {0.2 * P_FUS:.0f} MW)")
    print(f"    best case radiation saving as ICRF cut: Q_eng {arc_with_icrf(max(P_IC - dbr - dsy, 0)):.3f}")

print("\n== 4. removing the electron tail (non-Maxwellian electrons) ==")
lnL = 17.0
tau_e = 3.44e5 * (14e3) ** 1.5 / (NE_AVG * 1e-6 * lnL)   # NRL formulary electron collision time, s
W_e = 1.5 * NE_AVG * 14 * E_KEV * V
# energy fraction of a Maxwellian above E = 2 T (3/2 dof): Q(5/2, 2)
from math import gamma as G
from scipy.special import gammaincc
f_tail = gammaincc(2.5, 2.0)
print(f"tau_e {tau_e * 1e3:.2f} ms; electron energy {W_e / 1e6:.0f} MJ; energy above 2T {f_tail:.2f}")
print(f"power to keep that tail empty ~ f_tail W_e / tau_e = {f_tail * W_e / tau_e / 1e9:.0f} GW "
      f"vs total ARC radiation ~{Pbr + syn(0.8):.0f} MW")

print("\n== 5. direct photon momentum as current drive ==")
Psyn = syn(0.8)
F = Psyn * 1e6 / 3e8
I_ni = 7.8 * 0.37
print(f"all net synchrotron momentum, perfectly one-way: {F:.3f} N")
# Spitzer-like loop voltage needed to drive the 2.89 MA ohmically, for the force it represents
eta_sp = 1.65e-9 * 1.2 * lnL / (14.0) ** 1.5      # ohm m (NRL, Te keV)
area = np.pi * A ** 2 * KAPPA
E = eta_sp * I_ni * 1e6 / area
Fneed = NE_AVG * V * 1.602e-19 * E
print(f"Spitzer eta {eta_sp:.2e} ohm m, E for {I_ni:.2f} MA {E * 1e3:.2f} mV/m, friction force {Fneed:.2f} N"
      f" -> photon momentum carries {100 * F / Fneed:.1f}% (<= {I_ni * F / Fneed * 1e3:.0f} kA)")

print("\n== 6. THz rectenna wall (synchrotron -> DC) ==")
for eta_r, Rw_abs in ((0.05, 0.3), (0.2, 0.3)):
    P_new = syn(Rw_abs)
    dP = P_new - syn(0.8)
    el = eta_r * P_new
    q = evaluate(Concept(P_fus=P_FUS, P_heat=P_LH + P_IC + dP,
                         eta_heat=(P_LH + P_IC + dP) / (P_LH / 0.36 + (P_IC + dP) / 0.70), R_eq=R0,
                         f_dc=P_new / (0.2 * P_FUS + P_LH + P_IC + dP), eta_dc=eta_r))["Q_eng"]
    print(f"absorbing rectenna wall R_w {Rw_abs}: syn {P_new:.1f} MW (+{dP:.1f} MW to replace by ICRF), "
          f"DC {el:.1f} MW at eta {eta_r} -> Q_eng {q:.3f}")

print("\n== 7. X-ray / photon photovoltaics on the first wall ==")
P_core_ph = Pbr + syn(0.8)
for eta_pv in (0.10, 0.25, 0.41):
    gain = (eta_pv - 0.40) * P_core_ph
    gain_all = (eta_pv - 0.40) * 0.8 * (0.2 * P_FUS + P_LH + P_IC)
    print(f"eta_PV {eta_pv}: vs 0.40 turbine on the same heat: {gain:+.1f} MWe on core photons, "
          f"{gain_all:+.1f} MWe on all 80% radiated power")
# diamond detector limit: Eg/eps_pair x Voc/Eg x FF
print(f"diamond ideal: Eg 5.5 eV / pair energy 13 eV = {5.5 / 13:.2f} before Voc/Eg and fill factor (~0.6-0.7)"
      f" -> {5.5 / 13 * 0.65:.2f}")
# neutron fluence at ARC first wall in one day
nwl = 0.8 * P_FUS * 1e6 / (4 * np.pi ** 2 * R0 * A * np.sqrt((1 + KAPPA ** 2) / 2))
flux = nwl / (14.1e3 * E_KEV) / 1e4
print(f"neutron wall load {nwl / 1e6:.2f} MW/m^2 = {flux:.1e} n/cm^2/s; one day {flux * 86400:.1e} n/cm^2")

print("\n== 8. synchrotron loss already small in D-T: the whole pool ==")
for Rw in (0.0, 0.6, 0.8):
    print(f"R_w {Rw}: {syn(Rw):.1f} MW")
print(f"zero synchrotron and zero brems, ICRF cut by both (cap 13.6): Q_eng {arc_with_icrf(max(P_IC - syn(0.8) - Pbr, 0)):.3f}")
