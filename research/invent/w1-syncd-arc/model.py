"""W1 mechanism: blazed (asymmetric-absorptance) first wall drives part of ARC's current with
its own synchrotron light (SyCD, after Dawson & Kaw 1982), applied as a multiplier to ARC.

Why r1 killed SyCD for D-T: it tried to carry ALL the current drive (25-45 MW) from a 5-20 MW
synchrotron pool. Here it only has to displace part of ARC's LHCD, and the mean reflectivity is
held at the baseline value, so it adds no synchrotron loss. Each LHCD watt removed must be
replaced as plasma heating (ICRF at 0.70 wall-plug), which the model pays.
Run from repo root:  .envs/sys/bin/python research/invent/w1-syncd-arc/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report, arc_reference, BAR_Q_ENG  # noqa: E402

# ARC V0, Sorbom et al. FED 100 (2015) 378, arXiv:1409.3540, Table 1 [measured = design values]
R0, A, KAPPA, B0 = 3.3, 1.13, 1.84, 9.2
NE_AVG, NE0, T_AVG, T0 = 1.3e20, 1.8e20, 14.0, 27.0
IP, F_BS = 7.8, 0.63
P_FUS, P_LH, P_IC = 525.0, 25.0, 13.6
ETA_LH, ETA_IC = 0.36, 0.70            # reactor/plant.py wall-plug values
AN, AT = NE0 / NE_AVG - 1, T0 / T_AVG - 1
I_NI = IP * (1 - F_BS)                 # non-bootstrap current, MA
GAMMA_LH = I_NI * (NE_AVG / 1e20) * R0 / P_LH   # [derived] if LHCD carries all of it, 1e20 A/W/m^2
MA_PER_MW_LH = I_NI / P_LH


def p_syn(Rw):
    return ph.p_syn_albajar(R0, A, KAPPA, B0, NE0, T0, Rw, AN, AT) / 1e6


def sycd(sigma0, D, gamma):
    """Passivity: sigma_pm <= 1, so delta_sigma <= 2(1 - sigma0) -> D = dsigma/(1-sigma0) <= 2.
    Directed (asymmetric) absorbed power P_dir = D/2 * P_net <= P_net (r1 cross-field critique)."""
    D = min(D, 2.0)
    Pnet = p_syn(sigma0)
    Pdir = 0.5 * D * Pnet
    I = gamma * Pdir / ((NE_AVG / 1e20) * R0)   # MA
    return Pnet, Pdir, I


def plant(I_sy, dP_syn_saved=0.0, name=""):
    """Displace LHCD by I_sy; replace the lost LHCD heating, minus any synchrotron saving, with ICRF."""
    dLH = min(I_sy / MA_PER_MW_LH, P_LH)
    P_lh = P_LH - dLH
    P_ic = max(P_IC + dLH - dP_syn_saved, 0.0)
    P_heat = P_lh + P_ic
    eta = P_heat / (P_lh / ETA_LH + P_ic / ETA_IC)
    return evaluate(Concept(P_fus=P_FUS, P_heat=P_heat, eta_heat=eta, R_eq=R0, name=name)), dLH, P_ic


def point(label, sigma0, D, gamma):
    Pnet, Pdir, I = sycd(sigma0, D, gamma)
    r, dLH, Pic = plant(I, 0.0, f"ARC + SyCD wall ({label})")
    print(f"\n--- {label}: sigma0 {sigma0}, D {D}, gamma_sy {gamma}")
    print(f"    P_net syn {Pnet:.1f} MW, directed {Pdir:.1f} MW, I_sy {I:.2f} MA "
          f"({100 * I / I_NI:.0f}% of non-bootstrap), LHCD cut {dLH:.1f} MW, ICRF now {Pic:.1f} MW")
    print(report(r))
    return r


if __name__ == "__main__":
    print(f"ARC non-bootstrap current {I_NI:.2f} MA; implied LHCD gamma20 {GAMMA_LH:.2f} (1e20 A/W/m^2); "
          f"{MA_PER_MW_LH:.3f} MA per launched MW")
    print("value of one MW of LHCD removed (heating replaced by ICRF): "
          f"{1 / ETA_LH - 1 / ETA_IC:.2f} MWe")
    print("r1 kill check: SyCD carrying ALL current at sigma0 0.8, D 2, gamma 0.25 gives "
          f"{sycd(0.8, 2, 0.25)[2]:.2f} MA of the {I_NI:.2f} MA needed")
    print(report(evaluate(arc_reference())))
    res = {}
    res["pessimistic"] = point("pessimistic", 0.9, 0.5, 0.15)
    res["nominal"] = point("nominal", 0.8, 1.0, 0.25)
    res["optimistic"] = point("optimistic", 0.6, 2.0, 0.40)

    # current needed to reach the bar
    for I in np.arange(0, I_NI, 0.01):
        if plant(I)[0]["Q_eng"] >= BAR_Q_ENG:
            print(f"\nSyCD current needed for Q_eng {BAR_Q_ENG}: {I:.2f} MA; i.e. gamma_sy*D*P_net >= "
                  f"{2 * I * (NE_AVG / 1e20) * R0:.1f} MW (1e20 A/W/m^2 units)")
            break
    print("\nQ_eng grid at sigma0 0.8 (P_net {:.1f} MW): rows D, cols gamma_sy".format(p_syn(0.8)))
    gs = (0.1, 0.2, 0.25, 0.3, 0.4, 0.5)
    print("       " + " ".join(f"{g:6.2f}" for g in gs))
    for D in (0.5, 1.0, 1.5, 2.0):
        print(f"  {D:.1f}  " + " ".join(f"{plant(sycd(0.8, D, g)[2])[0]['Q_eng']:6.3f}" for g in gs))

    # comparison with simply raising sigma0 (the w1-thz-mirror-wall mechanism) and the stack of both
    print("\nper MW of net synchrotron at D 2, gamma 0.25: SyCD worth "
          f"{0.25 / ((NE_AVG / 1e20) * R0) / MA_PER_MW_LH * (1 / ETA_LH - 1 / ETA_IC):.2f} MWe; "
          f"removing it with a mirror wall worth {1 / ETA_IC:.2f} MWe")
    Pb = p_syn(0.8)
    for s0, D, g, lab in ((0.96, 1.0, 0.25, "stack nominal"), (0.98, 2.0, 0.40, "stack optimistic")):
        Pnet, Pdir, I = sycd(s0, D, g)
        r = plant(I, Pb - Pnet, f"ARC + mirror sigma0 {s0} + SyCD D {D} ({lab})")[0]
        print(f"    {lab}: I_sy {I:.2f} MA, syn saved {Pb - Pnet:.1f} MW -> Q_eng {r['Q_eng']:.3f}")
    print("\nSUMMARY Q_eng nominal {:.3f}  low {:.3f}  high {:.3f}".format(
        res["nominal"]["Q_eng"], res["pessimistic"]["Q_eng"], res["optimistic"]["Q_eng"]))
