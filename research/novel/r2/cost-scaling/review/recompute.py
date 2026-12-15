"""Independent reviewer recompute for r2 cost-scaling (does not import cost_model.py or plant.py).

Rebuilds from the formulas and inputs stated in the README, using reviewer-written code:
  (1) the H <= 1.3 tokamak baseline unit: R0 where H_rel = 1.3, its P_fus, Q_eng and P_net.
      The README calls this the "Q_eng = 1" unit.
  (2) the decisive survivor number: the 5 MV centrifugal mirror 50 MWe-net unit (length, Q_eng).
  (3) what the per-metre mirror inputs drop: the sibling's P_CIV + P_ins, backed out of the sibling's own
      ledger row (recirc = (P_drive + P_CIV + P_ins)/0.9 + 0.05 gross, aux = 0, P_fix = 0).
  (4) the cost ratios from the track's own overnight totals (the costs need 1costingfe, so they are
      taken from results/cost_scaling.json, not recomputed).
Run: python3 research/novel/r2/cost-scaling/review/recompute.py   (stdlib only)
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
F_N = 14.07 / 17.59                      # D-T neutron energy share
ETA_TH, F_PUMP = 0.40, 0.01


def common_loads(P_fus, P_th):
    """Fuel, site and BOP terms as the README writes them (floors 2 and 5 MWe)."""
    return dict(fuel=max(2.0, 0.0076 * P_fus), site=max(5.0, 9.6 * (P_th / 708.0) ** (2 / 3)), bop=0.0435 * P_th)


# ---------------------------------------------------------------- (1) tokamak baseline
def tok(R, P_cryo):
    a = R / 2.92
    B0 = 23.0 * (R - a - 0.85) / R
    P_fus = 525.0 * (R / 3.3) ** 3 * (B0 / 9.2) ** 4
    H = (B0 / 9.2) ** -1.14 * (R / 3.3) ** -0.83
    M_n = (708.0 - (1 - F_N) * 525.0 - 38.6) / (F_N * 525.0)    # ARC blanket gain that closes 708 MWth
    P_heat = P_fus / 13.6
    P_th_core = M_n * F_N * P_fus + (1 - F_N) * P_fus + P_heat
    P_pump = F_PUMP * P_th_core
    P_th = P_th_core + 0.9 * P_pump
    gross = ETA_TH * P_th
    wallplug = P_heat * (69.6 + 19.0) / 38.6                    # ARC LHCD 25/69.6, ICRF 13.6/19.0
    L = common_loads(P_fus, P_th)
    recirc = wallplug + P_pump + P_cryo + 2.0 + L["fuel"] + L["site"] + L["bop"]   # 2.0 = magnet supplies
    return dict(R=R, B0=B0, P_fus=P_fus, H=H, gross=gross, recirc=recirc, Q=gross / recirc, net=gross - recirc)


def bisect(f, lo, hi, n=200):
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        if (f(lo) > 0) == (f(mid) > 0):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


R13 = bisect(lambda R: tok(R, 0.0)["H"] - 1.3, 2.3, 3.3)
print("(1) H<=1.3 tokamak baseline unit [N, reviewer recompute]")
print(f"    R0 at H_rel = 1.3: {R13:.4f} m  (README: 2.82 m)")
for cryo in (0.0, 3.7, 10.0):
    t = tok(R13, cryo)
    print(f"    P_cryo {cryo:4.1f} MWe: B0 {t['B0']:.2f} T, P_fus {t['P_fus']:.1f} MW, P_gross {t['gross']:.1f} MWe, "
          f"P_recirc {t['recirc']:.1f}, Q_eng {t['Q']:.2f}, P_net {t['net']:.1f} MWe")
R_q1 = bisect(lambda R: tok(R, 3.7)["Q"] - 1.0, 1.2, 3.3)
t1 = tok(R_q1, 3.7)
print(f"    true Q_eng = 1 crossing (no H cap, cryo 3.7): R0 {R_q1:.2f} m, P_fus {t1['P_fus']:.0f} MW, H_rel {t1['H']:.2f}")
print("    -> the capped baseline's 'Q1' unit is the H-limited edge with Q_eng ~1.8 and ~50 MWe net, not a Q_eng = 1 unit.")


# ---------------------------------------------------------------- (2) mirror 5 MV, 50 MWe net
def mirror(L, p_f=7.315, P_in=1.436, M=1.08, eta_in=0.9, P_cryo=1.5):
    P_fus, Pin = p_f * L, P_in * L
    P_th_core = M * P_fus + Pin
    P_pump = F_PUMP * P_th_core
    P_th = P_th_core + 0.9 * P_pump
    gross = ETA_TH * P_th
    Ld = common_loads(P_fus, P_th)
    recirc = Pin / eta_in + P_cryo + P_pump + 2.0 + Ld["fuel"] + Ld["site"] + Ld["bop"]
    return dict(L=L, P_fus=P_fus, gross=gross, recirc=recirc, Q=gross / recirc, net=gross - recirc)


print("\n(2) Centrifugal mirror, 5 MV Pareto point p_f 7.315 MW/m, P_in 1.436 MW/m [N, reviewer recompute]")
L1 = bisect(lambda L: mirror(L)["Q"] - 1.0, 1.0, 120.0)
L50 = bisect(lambda L: mirror(L)["net"] - 50.0, 1.0, 120.0)
m50 = mirror(L50)
print(f"    Q_eng = 1 at L {L1:.2f} m (README 6.3 m); 50 MWe net at L {L50:.2f} m (README 36.9 m), "
      f"P_fus {m50['P_fus']:.0f} MW, Q_eng {m50['Q']:.3f}")
for cryo in (3.0, 6.0):
    print(f"    with P_cryo {cryo:.0f} MWe instead of 1.5: 50 MWe net at L {bisect(lambda L: mirror(L, P_cryo=cryo)['net'] - 50.0, 1.0, 120.0):.1f} m")
print(f"    with M 1.15 on neutrons only (sibling nominal): 50 MWe net at L "
      f"{bisect(lambda L: mirror(L, M=F_N*1.15 + (1-F_N))['net'] - 50.0, 1.0, 120.0):.1f} m")

coil = 3.3e4 * L50 * 100e-6 * 4.5
throat = 2 * 4.5e4 * 100e-6 * 4.5 * 2.5
hv = (1.436 * L50 / 0.9) * 1e3 * 167e-6 * 3.0 + 20.0
print(f"    island by hand at central prices: solenoid {coil:.0f} M$, throat coils {throat:.0f} M$, 5 MV supply {hv:.0f} M$")

# ---------------------------------------------------------------- (3) omitted sibling loss channels
print("\n(3) Sibling loss channels absent from the per-metre inputs (backed out of the sibling's 20 m ledger rows)")
for name, P_drive, gross, recirc in (("5 MV", 28.72, 79.41, 36.23), ("3 MV", 30.39, 52.66, 36.80)):
    civ_ins = (recirc - 0.05 * gross) * 0.9 - P_drive
    print(f"    {name}: P_CIV + P_ins = {civ_ins:.2f} MW per 20 m column ({100 * civ_ins / P_drive:.1f} % of drive)")

# ---------------------------------------------------------------- (4) ratios from the track's totals
d = json.load(open(os.path.join(HERE, "..", "results", "cost_scaling.json")))
for world, S in (("central", d["summary"]), ("anchored", d["summary_anchored"]["summary"])):
    m, b = S["mirror_r2_5MV"], S["tokamak_H1.3"]
    print(f"\n(4) {world}: mirror 5 MV N50 {m['N50_overnight']:.0f} M$ / baseline N50 {b['N50_overnight']:.0f} M$ "
          f"= {m['N50_overnight'] / b['N50_overnight']:.3f};  Q1 {m['Q1_overnight']:.0f} / {b['Q1_overnight']:.0f} "
          f"= {m['Q1_overnight'] / b['Q1_overnight']:.3f}")
