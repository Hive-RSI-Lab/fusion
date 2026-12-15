"""W1 mechanism: THz-mirror first wall on ARC (multiplier).

Raise the effective synchrotron wall reflectivity R_w seen by the plasma, so the net
synchrotron loss falls. At fixed tau_E the plasma then needs that much less external heating,
and the ICRF system (13.6 MW launched, wall-plug 0.70) shrinks or goes. Every number in the
README is printed here. Run from repo root:  .envs/sys/bin/python research/invent/w1-thz-mirror-wall/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report, arc_reference, BAR_Q_ENG  # noqa: E402

# ---------------- ARC V0 (Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, Table 1) [measured = design values]
R0, A, KAPPA, B0, V = 3.3, 1.13, 1.84, 9.2, 141.0
NE_AVG, NE0, T_AVG, T0 = 1.3e20, 1.8e20, 14.0, 27.0
P_FUS, P_LH, P_IC = 525.0, 25.0, 13.6
ETA_LH, ETA_IC = 0.36, 0.70          # reactor/plant.py wall-plug values (tagged A/E there)
ZEFF = 1.2                           # [extrapolated] ARC paper's assumed Zeff
# profile exponents fitted to <n>/n0 and <T>/T0 with (1-rho^2)^alpha [derived here]
AN = 1 / (NE_AVG / NE0) - 1          # <(1-x)^a> over x=rho^2 is 1/(1+a)
AT = 1 / (T_AVG / T0) - 1


def p_syn(Rw):
    return ph.p_syn_albajar(R0, A, KAPPA, B0, NE0, T0, Rw, AN, AT) / 1e6  # MW


def p_brems():
    x = np.linspace(0, 1, 2001)[:-1]          # x = rho^2, dV = V dx
    ne = NE0 * (1 - x) ** AN
    Te = T0 * (1 - x) ** AT
    return np.trapezoid(ph.brems_stott(ne, Te, ZEFF), x) * V / 1e6


def hagen_rubens(f_Hz, rho_ohm_m):
    """Normal-incidence reflectivity of a good conductor, R = 1 - sqrt(8 pi eps0 f rho) (Hagen-Rubens)."""
    return 1 - np.sqrt(8 * np.pi * 8.854e-12 * f_Hz * rho_ohm_m)


def plant(dP_heat, name):
    """ARC with absorbed ICRF heating reduced by dP_heat (capped at the 13.6 MW ICRF system).
    LHCD stays: it carries the 2.89 MA of non-bootstrap current."""
    cut = min(max(dP_heat, 0.0), P_IC)
    P_ic = P_IC - cut
    P_heat = P_LH + P_ic
    eta = P_heat / (P_LH / ETA_LH + P_ic / ETA_IC)
    return evaluate(Concept(P_fus=P_FUS, P_heat=P_heat, eta_heat=eta, R_eq=R0, name=name)), cut


def point(label, Rw_base, Rw_new):
    Pb, Pn = p_syn(Rw_base), p_syn(Rw_new)
    r, cut = plant(Pb - Pn, f"ARC + THz-mirror wall ({label})")
    print(f"\n--- {label}: baseline R_w {Rw_base:.2f} -> mirror R_w {Rw_new:.3f}")
    print(f"    net synchrotron {Pb:.1f} -> {Pn:.1f} MW, saved {Pb - Pn:.1f} MW; ICRF cut {cut:.1f} of {P_IC} MW")
    print(report(r))
    return r


if __name__ == "__main__":
    print(f"profile exponents an {AN:.3f}, aT {AT:.3f}")
    print(f"ARC bremsstrahlung (Stott, Zeff {ZEFF}) {p_brems():.1f} MW")
    print("net synchrotron (Albajar) vs R_w:")
    for Rw in (0.5, 0.6, 0.7, 0.8, 0.9, 0.92, 0.95, 0.97, 0.98, 0.99):
        print(f"    R_w {Rw:.2f}: {p_syn(Rw):5.1f} MW")
    print(f"total heating of ARC: alpha {0.2 * P_FUS:.0f} + aux {P_LH + P_IC:.1f} = {0.2 * P_FUS + P_LH + P_IC:.1f} MW")

    # Hagen-Rubens single-bounce reflectivity of W (resistivity 5.3e-8 at 300 K, ~2.5e-7 at 800 K, ~5e-7 at 1300 K;
    # CRC Handbook) at the synchrotron band of ARC: f_ce = 28 GHz/T x 9.2 T = 258 GHz, harmonics 2-10
    fce = 28e9 * B0
    print(f"f_ce {fce / 1e9:.0f} GHz; emission band ~{2 * fce / 1e12:.1f}-{10 * fce / 1e12:.1f} THz")
    for T, rho in ((300, 5.3e-8), (800, 2.5e-7), (1300, 5.0e-7)):
        print(f"    W at {T} K: single-bounce R = {hagen_rubens(3 * fce, rho):.4f} at 3 f_ce, "
              f"{hagen_rubens(8 * fce, rho):.4f} at 8 f_ce")
    # effective cavity reflectivity: R_eff = R_metal (1 - f_open) - f_absorber
    # [invented] bookkeeping: per-bounce loss = metal loss + open (port/slot/gap) fraction + absorbing hardware fraction
    for Rm, fo, fa, lab in ((0.990, 0.05, 0.03, "pessimistic"), (0.990, 0.02, 0.01, "nominal"),
                            (0.993, 0.008, 0.004, "optimistic")):
        print(f"    R_eff {lab}: R_metal {Rm} x (1 - open {fo}) - absorbers {fa} = {Rm * (1 - fo) - fa:.3f}")

    print("\nARC bar (ledger):")
    print(report(evaluate(arc_reference())))
    # Points: (label, baseline R_w that ARC's own power balance implied, effective R_w the mirror wall reaches)
    # baseline: cfspopcon code (which the repo's ARC case runs) hard-wires R_w = 0.8; Stott 2005 used 0.9;
    # ITER/PROCESS practice 0.6. The higher the baseline, the less there is to save.
    res = {}
    res["pessimistic"] = point("pessimistic", 0.9, 0.91)
    res["nominal"] = point("nominal", 0.8, 0.96)
    res["optimistic"] = point("optimistic", 0.6, 0.98)

    # sensitivity: Q_eng over (baseline, mirror) grid
    print("\nQ_eng grid: rows baseline R_w, columns mirror R_w")
    cols = (0.90, 0.93, 0.95, 0.96, 0.97, 0.98, 0.99)
    print("        " + " ".join(f"{c:6.2f}" for c in cols))
    for rb in (0.6, 0.7, 0.8, 0.9):
        row = []
        for rn in cols:
            row.append(plant(p_syn(rb) - p_syn(rn), "")[0]["Q_eng"] if rn > rb else float("nan"))
        print(f"  {rb:.2f}  " + " ".join(f"{q:6.3f}" for q in row))
    # what synchrotron saving reaches the bar?
    for d in np.arange(0, 13.7, 0.1):
        if plant(d, "")[0]["Q_eng"] >= BAR_Q_ENG:
            print(f"\nsynchrotron saving needed for Q_eng {BAR_Q_ENG}: {d:.1f} MW (ICRF fully cut gives "
                  f"{plant(P_IC, '')[0]['Q_eng']:.3f})")
            break
    print("\nSUMMARY Q_eng nominal {:.3f}  low {:.3f}  high {:.3f}".format(
        res["nominal"]["Q_eng"], res["pessimistic"]["Q_eng"], res["optimistic"]["Q_eng"]))
