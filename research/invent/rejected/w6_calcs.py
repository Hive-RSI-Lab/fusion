"""Ruling-out numbers for research/invent/rejected/w6.md (wall W6, first wall, neutrons and materials).
Run from repo root:  .envs/sys/bin/python research/invent/rejected/w6_calcs.py"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import ledger as lg  # noqa: E402

SC = json.load(open(os.path.join(HERE, "..", "..", "novel", "r2", "blanket-gain", "results", "sphere_scan.json")))
REF = SC["flibe90_bz100"]
M_REF = REF["M_bb"][0]
E_N = 14.06


def q_arc(**kw):
    c = lg.arc_reference()
    for k, v in kw.items():
        setattr(c, k, v)
    return lg.evaluate(c)


base = q_arc()
print(f"ARC V0 on the ledger: Q_eng {base['Q_eng']:.3f}, gross {base['P_gross']:.1f}, recirc {base['P_recirc']:.1f}, "
      f"P_n {base['P_n']:.1f}, P_th {base['P_th']:.1f}")
dq_dm = (q_arc(M_n=1.21)["Q_eng"] - base["Q_eng"]) / 0.01
print(f"dQ_eng/dM_n = {dq_dm:.3f} per unit M (ledger M_n=1.2 maps to r2 FLiBe-90 M_bb {M_REF:.4f})")

print("\n== 1. Thicker beryllium than r2's optimum ==")
for k in ("flibe90_bz100_Be20", "flibe90_bz100_Be30", "flibe7.5_bz100_Be30"):
    v = SC[k]
    M_n = 1.2 * v["M_bb"][0] / M_REF
    print(f"  {k:22s} M_bb {v['M_bb'][0]:.4f} -> ledger M_n {M_n:.3f}, Q_eng {q_arc(M_n=M_n)['Q_eng']:.3f}; "
          f"1-D TBR {v['TBR'][0]:.3f}, x0.92 3-D {0.92 * v['TBR'][0]:.3f}")

print("\n== 2. Capture-Q tuning: send the spare neutrons to the highest-Q capture ==")
# Q-values of capture reactions (AME2020 mass differences): Li-6(n,t)a 4.78 MeV; Ni-58(n,g) 9.00; Cr-53(n,g) 9.72;
# Fe-56(n,g) 7.65; Ti-48(n,g) 8.14.  Best case: every neutron above TBR 1.10 moved from Li-6 (4.78) to Cr-53 (9.72).
for k in ("flibe90_bz100", "flibe90_bz100_Be20"):
    tbr = SC[k]["TBR"][0]
    spare = max(0.0, 0.92 * tbr - 1.10)
    dmev = spare * (9.72 - 4.78)
    dM = dmev / E_N * 1.2 / M_REF
    print(f"  {k:22s} 3-D TBR {0.92 * tbr:.3f}, spare {spare:.3f} n/n, +{dmev:.3f} MeV/n -> dM_n {dM:.4f}, "
          f"dQ_eng {dM * dq_dm:+.4f}")

print("\n== 3. Smaller device at the same power (compact shield, higher wall load) ==")
A_FW = 4 * math.pi ** 2 * 3.3 * 1.13 * math.sqrt((1 + 1.84 ** 2) / 2)
print(f"  ARC FW area {A_FW:.0f} m2, neutron wall load {base['P_n'] / A_FW:.2f} MW/m2")
for R in (3.3, 2.5, 1.65, 0.01):
    r = q_arc(R_eq=R)
    print(f"  R_eq {R:5.2f} m (same P_fus, same H&CD): Q_eng {r['Q_eng']:.3f}")

print("\n== 4. Liquid FLiBe wall (thick jets) ==")
# free surface facing the plasma: FLiBe vapour pressure must stay low; APEX surface limit ~ 800-900 K
# (Abdou et al. 2001, FED 54, 181).  The hot leg is then BELOW ARC's 900 K outlet.  Pump power for the jets:
rho, cp, dT = 1940.0, 2386.0, 100.0          # FLiBe, Sohal et al. 2010 INL/EXT-10-18297; dT across the jet [invented]
mdot = base["P_th"] * 1e6 / (cp * dT)
head = 10.0 * rho * 9.81 + 0.5 * rho * 10.0 ** 2  # 10 m lift + 10 m/s nozzle exit
P_pump = mdot / rho * head / 0.8 / 1e6
r = q_arc(extra_recirc={"jets": P_pump})
print(f"  jet flow {mdot:.0f} kg/s, head {head / 1e6:.2f} MPa, pump {P_pump:.1f} MW -> Q_eng {r['Q_eng']:.3f} "
      f"at ARC's own eta 0.40 (no hot leg, no M gain)")

print("\n== 5. Be(gamma,n) photoneutrons in the multiplier ==")
# photons above the 1.665 MeV threshold per source neutron ~1 [invented, upper bound];
# sigma(gamma,n) Be-9 peak ~1.5 mb (Arnold et al. 2012, PRC 85, 044605);
# photon attenuation of Be at 2 MeV 0.0435 cm2/g (NIST XCOM) -> per atom:
mu_atom = 0.0435 * 9.012 / 0.6022  # barn
p = 1.5e-3 / mu_atom
dM = 1.0 * p * 0.5 * 1.2 / M_REF   # each extra neutron worth ~0.5 M units in a Be/FLiBe stack [invented, generous]
print(f"  photon attenuation per Be atom {mu_atom:.3f} b; (g,n) probability per photon {p:.4f}; "
      f"dM_n <= {dM:.4f}, dQ_eng <= {dM * dq_dm:+.4f}")

print("\n== 6. Hot thin first wall only (FW + armour to a hot cycle) ==")
v = SC["flibe7.5_bz100_Be20"]["heat_MeV_by_cell"]
share = (v["armour"] + v["fw"]) / E_N / SC["flibe7.5_bz100_Be20"]["M_all"][0]
print(f"  r2 Be20 stack: armour+FW carry {share:.3f} of the blanket heat; W7 hot-zone needs g >= 0.5 "
      f"(research/invent/w7-hot-zone-topping)")
