"""Numbers for research/invent/rejected/hx.md (HX cross-wall hybrids that do not reach the bar).
Run from the repo root:  .envs/sys/bin/python research/invent/rejected/hx_calcs.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402

ref = lg.evaluate(lg.arc_reference())
G0, R0c = ref["P_gross"], ref["P_recirc"]
print(f"ARC V0: gross {G0:.1f}, recirc {R0c:.1f}, Q_eng {G0 / R0c:.3f}")
for k, v in ref["loads"].items():
    print(f"  {k:28s} {v:6.1f} MW")


def q(dG=0.0, dR=0.0):
    return (G0 + dG) / (R0c + dR)


# fusion power per (total kinetic pressure)^2, flat profiles, 50:50 mixes (energy incl. neutrons)
def dt_per_p2(T):
    return 0.25 * ph.sigv_bh("DT", T) * ph.Q["DT"] / (4 * T ** 2)          # ne = 1: nD = nT = 0.5, p = 2T


def dhe3_per_p2(T, te_ratio=1.0):
    x = 1.0                                   # nD = nHe3 = x, ne = 3x, ni = 2x
    p = 3 * x * te_ratio * T + 2 * x * T
    return x * x * ph.sigv_bh("DHe3", T) * ph.Q["DHe3"] / p ** 2


def cat_dd_per_p2(T):
    """Catalysed D-D: every D-D triton and He-3 burns in place, 43.2 MeV per 6 D, i.e. 21.6 MeV per D-D reaction.
    Pure D plasma (ignores the equilibrium T and He-3 inventory pressure, which favours it)."""
    sv = ph.sigv_bh("DDn", T) + ph.sigv_bh("DDp", T)
    return 0.5 * sv * 21.6 / (2 * T) ** 2


Ts = np.arange(5.0, 300.0, 1.0)
dt_best = max(dt_per_p2(T) for T in Ts)
dh = np.array([dhe3_per_p2(T) for T in Ts])
dh_hot = np.array([dhe3_per_p2(T, 0.5) for T in Ts])
cdd = np.array([cat_dd_per_p2(T) for T in Ts])
print(f"\nFusion power per p^2 relative to D-T best: D-He3 1/{dt_best / dh.max():.0f} (at {Ts[dh.argmax()]:.0f} keV); "
      f"D-He3 with Te = Ti/2 1/{dt_best / dh_hot.max():.0f}; catalysed D-D 1/{dt_best / cdd.max():.0f} (at {Ts[cdd.argmax()]:.0f} keV)")
g127 = (12.68 / 9.2) ** 4
for lab, r in (("D-He3", dt_best / dh.max()), ("D-He3 hot-ion Te=Ti/2", dt_best / dh_hot.max()),
               ("catalysed D-D", dt_best / cdd.max())):
    print(f"  {lab}: lossless P_fus at ARC beta_N, thin-shield B0 12.68 T = 525 x {g127:.2f} / {r:.0f} = {525 * g127 / r:.0f} MW")
B30 = 12.68 * 30.0 / 23.0
g30 = (B30 / 9.2) ** 4
print(f"  D-He3 with a 30 T coil peak: B0 {B30:.1f} T, gain {g30:.1f}, lossless P_fus {525 * g30 * dh.max() / dt_best:.0f} MW")

# D-He3 thin-shield nominal (hx-dhe3-thin-shield/model.py): add direct conversion of all non-neutron power
P_fus, P_n, P_heat, P_hcd_el = 16.0, 1.7, 235.0, 432.1
for eta_dc in (0.6, 1.0):
    c = lg.Concept(P_fus=P_fus, f_n=P_n / P_fus, M_n=1.05, P_heat=P_heat, eta_heat=P_heat / P_hcd_el, R_eq=3.3,
                   f_dc=1.0, eta_dc=eta_dc, dc_waste_to_turbine=1.0, name="D-He3 thin shield + DC")
    r = lg.evaluate(c)
    print(f"\nD-He3 thin-shield + direct conversion of all non-neutron power at eta_dc {eta_dc}: Q_eng {r['Q_eng']:.2f}, "
          f"P_net {r['P_net']:.0f} MW")

# synchrotron-reflecting wall raises T at fixed beta to improve LHCD (gamma ~ Te, optimistic)
for T in (14.0, 17.0, 20.0, 25.0):
    f = dt_per_p2(T) / dt_per_p2(14.0)
    Pfus = 525 * f
    P_lh = 25.0 * 14.0 / T
    c = lg.Concept(P_fus=Pfus, P_heat=P_lh + 13.6, eta_heat=(P_lh + 13.6) / (P_lh / 0.36 + 13.6 / 0.70), R_eq=3.3, name="hot")
    r = lg.evaluate(c)
    print(f"Hot D-T at fixed beta: <T> {T:.0f} keV, P_fus {Pfus:.0f} MW, LHCD {P_lh:.1f} MW, Q_eng {r['Q_eng']:.2f}")

# loads that a hybrid could remove entirely
L = ref["loads"]
print(f"\nZero the cryoplant (thin shield, warm HTS): Q_eng {q(dR=-L['cryoplant']):.2f}")
print(f"Zero buildings/site fixed load (waste-heat absorption chilling, at most): Q_eng {q(dR=-L['buildings, site, control']):.2f}")
print(f"Zero both cryo and fixed site: Q_eng {q(dR=-L['cryoplant'] - L['buildings, site, control']):.2f}")

# divertor line radiation (Li vapour box) to PV with cold waste heat: gain (eta_pv - eta_th) x surface heat
for eta_pv in (0.30, 0.50):
    dG = (eta_pv - 0.40) * 143.7
    print(f"Li vapour box: all 143.7 MW of surface heat as line light on PV at {eta_pv}: dG {dG:+.1f} MW, Q_eng {q(dG=dG):.2f}")

# beam-target at the Q_bt optimum (300 keV) on top of 1 MeV CD: marginal electric per wall-plug MW
for eta_nb, qbt in ((0.45, 1.0), (0.60, 1.07)):
    marg = eta_nb * (1 + qbt * (0.8 * 1.2 + 0.2)) * 0.40
    print(f"Extra 300 keV beam at eta_NB {eta_nb}, Q_bt {qbt}: gross per wall-plug MW {marg:.2f} (ARC average {G0 / R0c:.2f}); "
          f"adding 30 MW absorbed gives Q_eng {q(dG=marg * 30 / eta_nb, dR=30 / eta_nb):.2f}")

# 1 MeV CD beam with fast-ion pressure counted, at ARC's own beta limit (hx-beam-cd-amplifier/model.py prints 1.62)
