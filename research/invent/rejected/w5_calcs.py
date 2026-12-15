"""Ruling-out numbers for research/invent/rejected/w5.md (wall W5, ash and fuel cycle).
Run from repo root:  .envs/sys/bin/python research/invent/rejected/w5_calcs.py"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, arc_reference, Assumptions  # noqa: E402


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", rel, "model.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


dp = load("dirpump", "w5-dir-ash-pump")
bp = load("burial", "w5-he-burial-pump")
ARC = dp.ARC
ETA_LH, ETA_IC = ARC["eta_LH"], ARC["eta_IC"]


def arc(P_fus=525.0, P_LH=25.0, P_IC=13.6, extra=None, M_n=None, **kw):
    Ph = P_LH + P_IC
    eta = Ph / (P_LH / ETA_LH + P_IC / ETA_IC)
    return evaluate(Concept(P_fus=P_fus, P_heat=Ph, eta_heat=eta, R_eq=3.3, M_n=M_n,
                            extra_recirc=extra or {}, **kw))


base = evaluate(arc_reference())
print(f"ARC V0 bar: Q_eng {base['Q_eng']:.3f}, recirc {base['P_recirc']:.1f}, fuel-cycle load "
      f"{base['loads']['fuel cycle, vacuum']:.2f} MW")

print("\n1. Fuel-cycle load set to zero (perfect DIR, infinite burn fraction, no tritium plant)")
r = arc(extra={"fuel cycle removed": -base["loads"]["fuel cycle, vacuum"]})
print(f"   Q_eng {r['Q_eng']:.3f}; load the bar needs removed: "
      f"{base['P_recirc'] - base['P_gross'] / 2.0:.1f} MW of {base['P_recirc']:.1f}")

print("\n2. Lean-tritium fuel (D:T x:1-x) to cut tritium throughput; lost alpha heat made up by ICRF")
for xD in [0.6, 0.7]:
    f = 4 * xD * (1 - xD)
    P = 525 * f
    dPal = (525 - P) * 3.52 / 17.59
    r = arc(P_fus=P, P_IC=13.6 + dPal, extra={"fuel cycle removed": -Assumptions().p_fuel_cycle * P})
    print(f"   D share {xD}: P_fus {P:.0f} MW, ICRF {13.6 + dPal:.1f} MW, Q_eng {r['Q_eng']:.3f} even with zero fuel load")

print("\n3. In-plasma tritium from D(D,p)T in a 50:50 D-T plasma at 14 keV")
s_dt, s_ddp = ph.sigv_bh("DT", 14.0), ph.sigv_bh("DDp", 14.0)
ratio = 0.5 * s_ddp / s_dt
print(f"   <sv>DT {s_dt:.2e}, <sv>DDp {s_ddp:.2e} m3/s; T made per T burned = 0.5 <sv>DDp/<sv>DT = {ratio:.4f}")
for xD in [0.9, 0.95]:
    rr = 0.5 * xD * s_ddp / ((1 - xD) * s_dt)
    print(f"   D share {xD}: T made / T burned {rr:.3f}; P_fus x{4*xD*(1-xD):.2f} of 50:50")

print("\n4. Lithium-6 doped plasma: in-plasma 6Li(n,a)T by 14 MeV neutrons")
nLi = 0.01 * 1.3e20
sig14 = 0.026e-28           # 6Li(n,t) at 14 MeV ~ 26 mb (ENDF/B-VIII.0) [extrapolated]
L = 2 * 1.13
P_cap = nLi * sig14 * L
d_loss = 3 * 0.01
print(f"   1 % Li: capture probability per neutron crossing {P_cap:.1e}; dilution cost P_fus x{(1-d_loss/0.855)**2:.3f}")

print("\n5. 6Li(p,a)3He breeding of He-3 by 3 MeV D-D protons slowing in the plasma")
sig_p = 0.15e-28            # 6Li(p,3He)a near 1.8 MeV resonance ~0.15-0.2 b (EXFOR) [extrapolated]
v_p = np.sqrt(2 * 3.02 * ph.MEV / (1.007 * ph.AMU))
tau_s = 0.5                 # 3 MeV p slowing-down time on 14 keV electrons at 1.3e20 ~0.5 s [extrapolated]
P_r = nLi * sig_p * v_p * tau_s / 3     # cross-section only near the resonance, ~1/3 of the slowing path [invented]
print(f"   1 % Li: He-3 per D-D proton {P_r:.1e} (v_p {v_p:.2e} m/s)")

print("\n6. RF expulsion of thermal ash (cyclotron-selective heating of He-4 to unconfined orbits)")
m_He, m_D = 4.001506, 2.013553
dzm = (2 / m_He) / (1 / m_D) - 1
B, R = 9.2, 3.3
w_D = ph.E_CH * B / (m_D * ph.AMU)
vth = np.sqrt(2 * 14e3 * ph.E_CH / (m_D * ph.AMU))
for kpar in [3.0, 10.0]:
    print(f"   k_par {kpar} /m: Doppler width k v_th / w = {kpar*vth/w_D*100:.2f} % vs He-D split {dzm*100:.2f} %")
print(f"   resonance layers {abs(dzm) * R * 100:.1f} cm apart; n_D/n_He = {0.855/2/0.06:.1f}")
b = dp.baseline()
P_exp = b["S_al"] * 3.52 * ph.MEV / 1e6 / ETA_IC
r = arc(extra={"ash expulsion RF": P_exp})
print(f"   ash must reach >= alpha birth energy (3.5 MeV alphas are confined): {b['S_al']:.2e} /s x 3.52 MeV / 0.70 "
      f"= {P_exp:.0f} MWe -> Q_eng {r['Q_eng']:.3f}")

print("\n7. Prompt alpha extraction at birth with direct conversion of the alpha energy")
P_al = 525 * 3.52 / 17.59
for x, eta_dc in [(0.1, 0.6), (0.3, 0.8)]:
    P_x = x * P_al
    P_ch = (1 - 14.07 / 17.59) * 525
    P_heat = 38.6 + P_x
    f_dc = P_x / (P_ch + P_heat)
    eta = P_heat / (25 / ETA_LH + (13.6 + P_x) / ETA_IC)
    r = evaluate(Concept(P_fus=525, P_heat=P_heat, eta_heat=eta, R_eq=3.3, f_dc=f_dc, eta_dc=eta_dc))
    print(f"   x {x}, eta_dc {eta_dc}: ICRF +{P_x:.1f} MW, DC {r['P_dc_el']:.1f} MWe, Q_eng {r['Q_eng']:.3f}")

print("\n8. Recovering the ash enthalpy")
P_ash = b["S_al"] * 2.5 * 14e3 * ph.E_CH / 1e6
print(f"   convective enthalpy carried by ash leaving the core: {P_ash:.2f} MW (already in P_wall)")

print("\n9. Run TBR near 1 and capture spare neutrons in high-Q (n,g) absorbers instead of 6Li")
for dTBR, Qc in [(0.1, 7.65), (0.1, 10.0), (0.2, 10.0)]:
    dM = dTBR * (Qc - 4.78) / 14.07
    r = arc(M_n=1.2 + dM)
    print(f"   dTBR {dTBR}, Q_capture {Qc} MeV: dM {dM:.3f}, Q_eng {r['Q_eng']:.3f}")

print("\n10. Central ECRH to flush ash out of the core (rho_core halved), no extra pumping")
eps0 = 1.0 / b["rho0"]
for P_ech in [5.0, 10.0, 20.0]:
    p = dp.low_ash_point(0.5 / eps0)
    need = b["P_loss"] - p["P_al"] + p["P_br"] - p["P_LH"]
    P_IC = max(need - P_ech, 0.0)
    Ph = p["P_LH"] + P_IC + P_ech
    el = p["P_LH"] / ETA_LH + P_IC / ETA_IC + P_ech / 0.40
    r = evaluate(Concept(P_fus=p["P_fus"], P_heat=Ph, eta_heat=Ph / el, R_eq=3.3))
    print(f"   P_ECH {P_ech:.0f} MW at 0.40: rho* {0.5/eps0:.2f}, f_He {p['f_He']*100:.2f} %, P_fus {p['P_fus']:.0f}, "
          f"P_IC {P_IC:.1f}, Q_eng {r['Q_eng']:.3f}")
lo, hi = 0.0, 20.0
for _ in range(50):
    P_ech = 0.5 * (lo + hi)
    p = dp.low_ash_point(0.5 / eps0)
    need = b["P_loss"] - p["P_al"] + p["P_br"] - p["P_LH"]
    P_IC = max(need - P_ech, 0.0)
    Ph = p["P_LH"] + P_IC + P_ech
    el = p["P_LH"] / ETA_LH + P_IC / ETA_IC + P_ech / 0.40
    q = evaluate(Concept(P_fus=p["P_fus"], P_heat=Ph, eta_heat=Ph / el, R_eq=3.3))["Q_eng"]
    lo, hi = (P_ech, hi) if q > 2.0 else (lo, P_ech)
print(f"   break-even ECH power for the bar if it halves rho_core: {P_ech:.1f} MW")
p = dp.low_ash_point(1.0 / eps0)
print(f"   (check: rho* {1/eps0:.2f} returns P_fus {p['P_fus']:.0f})")

print("\n11. Ion-burial He pump with no hydrogen pre-separation (f_DIR 0)")
nom = dict(rho_core=1.0, f_DIR=0.0, e_mfp_eV=100.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005,
           p_cHe=0.3, p_cD=0.3, f_ret=1.0, W_ion=100.0, E_acc=1000.0, eta_ps=0.9)
for c in [1.0, 1.5]:
    r, _ = bp.burial_plant(c, **nom, verbose=True)
    print(f"   c {c}: Q_eng {r['Q_eng']:.3f}, burial pump {r['loads']['burial pump ionise + accelerate']:.1f} MWe")
