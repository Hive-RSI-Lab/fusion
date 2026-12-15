"""Plasma-jet-driven MIF (PJMIF / PLX) Q_eng ceiling and gap ratios.

Chain: bank -> guns (eta_gun) -> liner kinetic energy E_L -> target -> fusion G*E_L.
Model gains G are Langendorf & Hsu (2017) 1-D results [X]: case 2a G=23.5 at
31.3 MJ (classical transport, magnetised alphas), case 2d G=2.4 (raised end
losses), case 2c G~1 (Bohm-like). eta_gun: PLX 2024 measured ~1 mg jets at
30-70 km/s from 4.5-6 kJ stored per gun [M] -> eta_gun ~0.24 [N, derived];
Langendorf-Hsu cite >50% for contoured-gap guns [X].
The liner KE that is not converted to fusion is dissipated as heat in the chamber
(counted by the ledger); no recovery (r=0) - a plasma liner cannot be caught.
"""
import numpy as np
from common import q_eng, qsci_needed, save, LEDGER

E_L = 31.3e6          # J, LH17 case 2 liner energy [X]
F_N = 0.8             # D-T neutron fraction

# derived gun efficiency from PLX 2024 [M inputs]: m=1 mg, v 30-70 km/s, 4.5-6 kJ/gun
m_jet = 1e-6
eta_gun_meas = {f"v{v}_E{E}": 0.5 * m_jet * (v * 1e3) ** 2 / (E * 1e3) for v in (30, 50, 70) for E in (4.5, 6.0)}
ke_jet_50 = 0.5 * m_jet * 5e4 ** 2

rows = []
# 22.0 = LH17 Table II case 2a (27.7 MJ); the paper text gives 23.5 at 31.3 MJ (review citation item).
# The ledger is scale-free in E_L, so only G matters. eta_gun at 55 km/s (the case-2 liner speed) from
# PLX 1 mg jets at 4.5-6 kJ/gun is 0.25-0.34 [N, derived]; those rows show the measured-gun case.
eta_55 = sorted(round(0.5 * m_jet * 55e3 ** 2 / (E * 1e3), 4) for E in (6.0, 4.5))
for G_name, G in (("Bohm_case2c", 1.0), ("end_loss_case2d", 2.4), ("classical_case2a_table", 22.0),
                  ("classical_case2a", 23.5)):
    for eta in (0.24, *eta_55, 0.5, 0.7):
        rows.append(dict(case=G_name, G=G, eta_gun=eta,
                         Q_eng=q_eng(E_L / eta, E_L, G * E_L, F_N),
                         Q_eng_zero_fusion=q_eng(E_L / eta, E_L, 0.0, F_N)))
G_needed = {f"eta_gun_{eta}": qsci_needed(1 / eta, F_N, 0.0) for eta in (0.24, 0.5, 0.7, 1.0)}

# gaps between today's measured liner and the reactor case
gap = dict(
    ram_pressure_needed_Mbar=450.0,              # LH17 case 2a liner dynamic pressure [X]
    ram_pressure_measured_upper_bar=123.0,       # PLX 2024 upper bound [M]
    ram_pressure_ratio=450e6 / 123.0,
    liner_KE_needed_MJ=31.3,
    liner_KE_PLX_kJ=36 * ke_jet_50 / 1e3,        # 36 jets x 1 mg x 50 km/s [N]
)
gap["liner_KE_ratio"] = gap["liner_KE_needed_MJ"] * 1e6 / (gap["liner_KE_PLX_kJ"] * 1e3)

out = dict(inputs=dict(E_L_J=E_L, f_n=F_N, ledger=LEDGER), eta_gun_from_PLX=eta_gun_meas,
           jet_KE_at_50kms_J=ke_jet_50, table=rows, G_needed_for_Qeng1=G_needed, gaps=gap,
           ceiling=max(r["Q_eng"] for r in rows if r["eta_gun"] <= 0.5))
save("pjmif.json", out)
for r in rows:
    print(f"{r['case']:18s} G={r['G']:5.1f} eta_gun={r['eta_gun']:.2f} Q_eng={r['Q_eng']:.3f} (zero-fusion {r['Q_eng_zero_fusion']:.3f})")
print("G needed:", {k: round(v, 2) for k, v in G_needed.items()})
print("eta_gun from PLX:", {k: round(v, 3) for k, v in eta_gun_meas.items()})
print("gaps:", gap)
