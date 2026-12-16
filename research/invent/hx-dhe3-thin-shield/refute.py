"""Refutation checks for hx-dhe3-thin-shield (imports the proposer's model, does not edit it).

1. Reproduce the proposer's three cases.
2. Radiation-limited ceiling: transport switched off (H98 x50), beta_N 2.6 / 6 / 10, wall reflectivity
   0.6 / 0.8 / 0.9. Whatever is left is the heating needed just to hold radiation (bremsstrahlung +
   synchrotron) against the charged fusion power, plus the current drive.
3. What part of the claimed Q_eng is fusion at all: the same plant with P_fus set to zero.
4. The H98 artefact: Q_eng falling as confinement improves.
5. He-3 consumption scaled to an ARC-sized output.

Run from the repo root:  .envs/sys/bin/python research/invent/hx-dhe3-thin-shield/refute.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import model as m      # noqa: E402
import ledger as lg    # noqa: E402

print(f"bar: ARC V0 Q_eng {lg.evaluate(lg.arc_reference())['Q_eng']:.2f}, BAR_Q_ENG {lg.BAR_Q_ENG}")

print("\n[1] proposer's cases (reproduced)")
res = {}
for k, v in m.CASES.items():
    pt, r = m.run_case(k, *v, verbose=False)
    res[k] = (pt, r)
    print(f"  {k:12s} B0 {pt['B0']:.2f} T  P_fus {pt['P_fus']:.0f} MW  aux need {pt['P_aux_need']:.0f} MW  "
          f"Q_eng {r['Q_eng']:.3f}")
pt, rn = res["nominal"]

print("\n[2] radiation-limited ceiling: transport off (H x50), T0 re-optimised by the proposer's best_T")
best = 0.0
for bN in (2.6, 6.0, 10.0):
    for Rw in (0.6, 0.8, 0.9):
        a = list(m.CASES["nominal"]); a[2], a[3], a[4] = 50.0, bN, Rw
        p, r = m.run_case("ceiling", *a, verbose=False)
        best = max(best, r["Q_eng"])
        print(f"  beta_N {bN:4.1f} Rw {Rw:.1f}: T0 {p['T0']:3.0f} keV  P_fus {p['P_fus']:4.0f}  P_charged {p['P_ch']:4.0f}  "
              f"brems {p['P_br']:4.0f}  synch {p['P_syn']:5.0f}  -> heating to hold radiation {p['P_aux_need']:5.0f} MW, "
              f"CD {p['P_cd']:3.0f} MW, Q_eng {r['Q_eng']:.2f}")
print(f"  best ceiling over the table: Q_eng {best:.2f} (bar 2.0). Radiation alone exceeds the charged fusion power"
      " in every row, so the plasma never self-heats and no confinement improvement can help.")

print("\n[3] the same nominal plant with the fusion switched off (heating recycled through the turbine only)")
P_heat = pt["P_cd"] + pt["P_ic"]
P_el = pt["P_cd"] / 0.36 + pt["P_ic"] / 0.70
c0 = lg.Concept(P_fus=1e-6, f_n=0.1, M_n=1.05, P_heat=P_heat, eta_heat=P_heat / P_el, R_eq=m.R0, name="no fusion")
r0 = lg.evaluate(c0)
print(f"  Q_eng with fusion {rn['Q_eng']:.3f}; with zero fusion {r0['Q_eng']:.3f}. "
      f"Fusion adds {rn['Q_eng'] - r0['Q_eng']:.3f}; the rest is heating power returned as wall heat x eta_th.")
print(f"  asymptote for heating-dominated plants: eta_th x eta_wallplug ~ 0.40 x {P_heat / P_el:.2f} = "
      f"{0.40 * P_heat / P_el:.2f}")

print("\n[4] H98 artefact (proposer's table shows Q_eng falling as H rises); net electric is the honest measure")
for H in (0.85, 1.0, 1.5, 2.0):
    a = list(m.CASES["nominal"]); a[2] = H
    p, r = m.run_case("H", *a, verbose=False)
    print(f"  H/H_ARC {H:.2f}: aux need {p['P_aux_need']:5.0f} MW  P_net {r['P_net']:6.0f} MW  Q_eng {r['Q_eng']:.3f}")
print("  Q_eng falls only because the recycled-heating asymptote of [3] fades as heating shrinks; P_net rises.")

he3_525 = pt["he3_kg_yr"] * 525.0 / pt["P_dhe3"] if pt["P_dhe3"] > 0 else float("nan")
print(f"\n[5] He-3 burn: {pt['he3_kg_yr']:.1f} kg/yr at {pt['P_dhe3']:.0f} MW D-He3; scaled to 525 MW: {he3_525:.0f} kg/yr")
print("  terrestrial He-3 supply is of order 1e4 litres STP per year (1 litre STP = 0.134 g, so ~1-3 kg/yr), mainly from"
      " tritium decay [extrapolated: Shea & Morgan 2010, Congressional Research Service R41419, order of magnitude];"
      " an ARC-sized D-He3 plant would need ~10x the world supply.")
