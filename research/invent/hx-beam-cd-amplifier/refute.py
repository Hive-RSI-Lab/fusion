"""Refutation checks for hx-beam-cd-amplifier (imports the proposer's model, does not edit it).

1. Reproduce the proposer's cases.
2. Same-limit comparison: if beta_N up to the proposer's limit is allowed, ARC itself spends that room on
   thermal pressure (P_fus ~ beta^2). The beam concept must be compared with ARC at the same limit.
3. Beam wall-plug efficiency at measured / design-study values instead of the invented 0.45.
4. Current-drive figure of merit: beam penetration in ARC, trapped-electron derating, Alfvenic beam speed.
5. Duct neutron streaming to the HTS coils (cryo) and blanket area lost.
6. Corrected low / nominal / high cases and the (gamma, eta) needed for the bar.

Run from the repo root:  .envs/sys/bin/python research/invent/hx-beam-cd-amplifier/refute.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import model as m      # noqa: E402
import ledger as lg    # noqa: E402
from plant import Assumptions  # noqa: E402  (ledger puts reactor/ on the path)

ARC = lg.evaluate(lg.arc_reference())
ETA_H_ARC = 38.6 / (25 / 0.36 + 13.6 / 0.70)
print(f"bar: ARC V0 Q_eng {ARC['Q_eng']:.3f}, BAR_Q_ENG {lg.BAR_Q_ENG}")


def q(c, **kw):
    return m.plant(dict(m.CASES["nominal"], **c) if "Eb" not in c else c, **kw)


print("\n[1] proposer's cases (reproduced)")
for k, c in m.CASES.items():
    o = m.plant(c)
    print(f"  {k:12s} gamma {c['gamma']:.2f} eta {c['eta']:.2f} bN_max {c['bN_max']:.2f}: P_nb {o['P_nb']:.1f} MW, "
          f"bN_tot {o['bN_tot']:.2f}, P_fus {o['P_fus']:.0f}, Q_eng {o['r']['Q_eng']:.3f}")

print("\n[2] same-limit comparison: ARC run at the beta_N limit the beam concept is allowed")
for bmax in (2.59, 2.70, 3.00, 3.50):
    P_arc = 525.0 * (bmax / m.BETAN_ARC) ** 2
    ra = lg.evaluate(lg.Concept(P_fus=P_arc, P_heat=38.6, eta_heat=ETA_H_ARC, R_eq=3.3, name="ARC at limit"))
    o = m.plant(dict(m.CASES["nominal"], bN_max=bmax))
    print(f"  beta_N limit {bmax:.2f}: ARC (thermal only) P_fus {P_arc:4.0f} MW Q_eng {ra['Q_eng']:.2f} | "
          f"beam concept (proposer's gamma 0.30, eta 0.45) Q_eng {o['r']['Q_eng']:.2f}  ratio {o['r']['Q_eng']/ra['Q_eng']:.2f}")
print("  The proposer's nominal 1.82 at limit 3.00 sits below ARC's 2.23 at the same limit: the fast ions take")
print("  pressure that ARC would hold as thermal plasma. The fair multiplier on ARC is < 1 at every limit.")

print("\n[3] beam wall-plug efficiency (eta_NB, delivered to plasma / wall plug)")
ETAS = [("ITER 1 MeV design, ~0.26 [extrapolated: ITER NBI design studies, Hemsworth et al. 2009 NF 49 045006]", 0.26),
        ("EU-DEMO gas neutraliser estimate 0.30 [extrapolated: Veronese et al. 2023]", 0.30),
        ("EU-DEMO plasma neutraliser estimate 0.34 [extrapolated: Veronese et al. 2023]", 0.34),
        ("proposer nominal 0.45 [invented]", 0.45),
        ("photo-neutraliser target '>60 %' [invented target: Simonin et al. 2015 NF 55 123020]", 0.60)]
for lab, e in ETAS:
    o = m.plant(dict(m.CASES["nominal"], eta=e))
    print(f"  eta {e:.2f}  Q_eng {o['r']['Q_eng']:.2f}   {lab}")

print("\n[4] current-drive figure of merit gamma_NB in ARC")
E = 1000.0 * 1e3 * 1.602176634e-19
v_b = np.sqrt(2 * E / (2.014 * 1.66053906660e-27))
rho = m.NE_ARC * m.F_ION * 2.5 * 1.66053906660e-27
v_A = 9.2 / np.sqrt(4e-7 * np.pi * rho)
print(f"  1 MeV D speed {v_b:.2e} m/s vs Alfven speed {v_A:.2e} m/s (B 9.2 T, n_i {m.NE_ARC*m.F_ION:.2e}): "
      f"v_b/v_A {v_b/v_A:.2f}")
print("  -> passes the v_A/3 sideband and sits near v_A: the beam itself drives TAE/RSAE, as on DIII-D where AE")
print("     activity flattened the fast-ion profile and cut NBCD [measured: Heidbrink et al. 2007 PRL 99 245002].")
SIG_S = 5e-21    # m^2, beam stopping, 500 keV/amu D, order of magnitude [extrapolated: Suzuki et al. 1998 PPCF 40 2097]
for ne in (1.3e20, 1.5e20):
    lam = 1 / (ne * SIG_S)
    for R_tan in (3.3, 3.6):
        # midplane tangential chord from R0+a inward; deposition vs minor radius r = R(s) - R0 (outboard leg)
        s = np.linspace(0, np.sqrt((m.R0 + m.A_MIN) ** 2 - R_tan ** 2), 400)
        R = np.sqrt(R_tan ** 2 + (np.sqrt((m.R0 + m.A_MIN) ** 2 - R_tan ** 2) - s) ** 2)
        dep = np.exp(-s / lam) / lam
        frac_outer = np.trapezoid(dep * ((R - m.R0) / m.A_MIN > 0.5), s)
        frac_core = np.trapezoid(dep * ((R - m.R0) / m.A_MIN <= 0.5), s)
        print(f"  n_e {ne:.1e}, R_tan {R_tan} m: e-fold {lam:.2f} m; deposited r/a>0.5 {frac_outer:.2f}, "
              f"r/a<=0.5 on first leg {frac_core:.2f}")


def one_minus_G(eps, Z):
    """Trapped-electron back-current factor for NBCD (Start & Cordey 1980 Phys. Fluids 23 1477; ITER Physics Basis 1999
    NF 39 2495 ch. 6 form G ~ (1.55 + 0.85/Z) sqrt(eps) - (0.20 + 1.55/Z) eps) [extrapolated]."""
    return 1 - ((1.55 + 0.85 / Z) * np.sqrt(eps) - (0.20 + 1.55 / Z) * eps)


for rho_dep in (0.3, 0.5, 0.65):
    eps = rho_dep * m.A_MIN / m.R0
    print(f"  deposition r/a {rho_dep:.2f}: eps {eps:.2f}, (1-G) at Zeff 1.5 = {one_minus_G(eps, 1.5):.2f}")
print("  Anchor: JT-60U N-NB 360 keV, gamma 0.155 at Te0 ~13 keV, near-axis [measured: Oikawa et al., IAEA FEC 2000"
      " EX8/3]; ITER 1 MeV projections 0.2-0.3 with ~25 % code spread [extrapolated: ITER Physics Basis 2007 NF 47 S285].")
print("  ARC's low aspect ratio (A 2.9) and outboard deposition drop (1-G) from 0.45 (r/a 0.3) to ~0.3 (r/a 0.5-0.65); with Te ~16 keV")
print("  and AE redistribution a 0.20-0.30 range is the honest band, centre 0.25 [extrapolated]. 0.30 is the top, not nominal.")

asm = Assumptions()
WW = (asm.T_amb - asm.T_cold) / asm.T_cold / asm.f_carnot
print(f"\n[5] ducts: cryo work {WW:.0f} W per W at {asm.T_cold} K")
for kw in (5.0, 20.0):
    print(f"  extra coil heating from duct streaming {kw:.0f} kW [invented, ARC whole-coil nuclear load is 14 kW]"
          f" -> {kw * WW / 1e3:.2f} MW electric")

print("\n[6] corrected cases")
CORR = {
    "low":     dict(m.CASES["nominal"], Te=14.0, gamma=0.20, eta=0.26, bN_max=2.59, dMn=0.03, aux=3.0 + 20e-3 * WW),
    "nominal": dict(m.CASES["nominal"], Te=16.0, gamma=0.25, eta=0.30, bN_max=2.70, dMn=0.02, aux=3.0 + 10e-3 * WW),
    "high":    dict(m.CASES["nominal"], Te=18.0, gamma=0.30, eta=0.34, bN_max=3.00, dMn=0.01, aux=2.0 + 5e-3 * WW),
    "spec. photo-neutraliser": dict(m.CASES["nominal"], Te=16.0, gamma=0.25, eta=0.60, bN_max=2.70, dMn=0.02,
                                    aux=3.0 + 10e-3 * WW),
}
for k, c in CORR.items():
    o = m.plant(c)
    nb = m.plant(c, beam_target=False)["r"]["Q_eng"]
    print(f"  {k:24s} gamma {c['gamma']:.2f} eta {c['eta']:.2f} bN_max {c['bN_max']:.2f} dMn {c['dMn']:.2f} "
          f"aux {c['aux']:.1f}: P_nb {o['P_nb']:5.1f} MW  P_el(H&CD) {o['P_el']:5.1f}  P_fus {o['P_fus']:4.0f}  "
          f"Q_eng {o['r']['Q_eng']:.2f} (no beam-target {nb:.2f})")
for g in (0.20, 0.25, 0.30, 0.40):
    e = m.eta_for_bar(dict(CORR["nominal"], gamma=g))
    print(f"  eta_NB needed for Q_eng 2.0 at gamma {g:.2f} (corrected nominal otherwise): {e:.2f}")
