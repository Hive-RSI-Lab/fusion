"""Refutation of w4-hiefficiency-klystron-lhcd: recompute Q_eng with a klystron efficiency anchored to
measured CW tubes, the transmission loss computed for an 8 GHz line, and the klystron auxiliaries
(focusing solenoid, heater, collector cooling) that the chain efficiency leaves out.

Run from the repo root:  .envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/refute.py
Imports the proposer's model.py unchanged.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import model as m      # noqa: E402
import ledger as lg    # noqa: E402

MU0 = 4e-7 * math.pi
SIGMA_CU = 5.8e7       # S/m, annealed copper [measured]; real waveguide walls ~0.7-0.8 of this


def te10_loss_db_per_m(f, a, b, sigma=SIGMA_CU):
    """Copper rectangular waveguide TE10 attenuation (Pozar, Microwave Engineering 4th ed., Eq. 3.96)."""
    fc = 3e8 / (2 * a)
    Rs = math.sqrt(math.pi * f * MU0 / sigma)
    eta0 = 376.73
    k = math.sqrt(1 - (fc / f) ** 2)
    alpha = Rs / (eta0 * b * k) * (1 + 2 * b / a * (fc / f) ** 2)   # Np/m
    return 8.686 * alpha


def line_eff(f=8e9, L_std=60.0, L_over=0.0, a=28.5e-3, b=12.6e-3, sigma_frac=0.75,
             n_hybrids=4, db_hybrid=0.05, db_circ=0.25, db_window=0.05, db_misc=0.2, refl=0.03):
    """Transmission chain: standard WR-112 run near the launcher (cannot be oversized inside the port and
    the splitter tree feeding a multijunction/PAM grill) + circulator + windows + hybrids + mode converters.
    Component losses: [extrapolated] from Tore Supra/WEST LH line practice (circulator ~0.2-0.3 dB,
    3-dB hybrids ~0.05 dB each). refl: power reflected from the grill and not recovered (dumped in loads)."""
    dbm = te10_loss_db_per_m(f, a, b, SIGMA_CU * sigma_frac)
    db = dbm * L_std + 0.005 * L_over + n_hybrids * db_hybrid + db_circ + db_window + db_misc
    return 10 ** (-db / 10) * (1 - refl), dbm, db


def q_with_aux(eta_ps, eta_k, eta_tr, f_aux):
    """f_aux: klystron auxiliaries (solenoid, heater, ion pumps, collector-cooling pumps) as a fraction of
    the HV beam power. [extrapolated]: an electromagnet-focused CW klystron of 0.5 MW draws ~5-15 kW for
    the solenoid and ~0.5-1 kW heater, i.e. 1-3 % of beam power."""
    eta = eta_ps * eta_k * eta_tr / (1 + f_aux)
    return eta, m.q_for_eta(eta)


if __name__ == "__main__":
    print("=== proposer reproduced ===")
    for nm, (p, k, t) in [("ARC V0", (0.95, 0.50, 0.76)), ("nominal", (0.95, 0.70, 0.85)),
                          ("pess", (0.95, 0.60, 0.80)), ("opt", (0.97, 0.80, 0.90))]:
        e, r = m.point(p, k, t)
        print(f"  {nm:8s} eta_LH {e:.3f}  Q_eng {r['Q_eng']:.2f}")

    print("\n=== measured anchor: the chain that exists today ===")
    # WEST/Tore Supra TH2103C 3.7 GHz, 700 kW CW nominal for ~1.7 MW electric -> ~0.40 [measured,
    # IAEA LHCD WEST slides; EPJ Web Conf 157, 03009 (2017) reports one tube degraded to ~0.27]
    for ek in (0.40, 0.45):
        e = 0.95 * ek * 0.80
        print(f"  klystron {ek:.2f} x PS 0.95 x line 0.80 -> eta_LH {e:.3f}, Q_eng {m.q_for_eta(e):.2f}"
              "   (ARC V0's 0.36 is already above this)")

    print("\n=== 8 GHz transmission (computed) ===")
    print(f"  WR-112 at 8 GHz {te10_loss_db_per_m(8e9, 28.5e-3, 12.6e-3):.3f} dB/m (ideal Cu) vs WR-284 at 3.7 GHz "
          f"{te10_loss_db_per_m(3.7e9, 72.14e-3, 34.04e-3):.3f} dB/m: a WEST-style standard-guide line loses ~4.6x more per metre")
    eff, dbm, db = line_eff(L_std=30, sigma_frac=0.8, refl=0.02)
    print(f"  all-standard WR-112, 30 m: {db:.2f} dB -> eta_tr {eff:.3f}  (so the line MUST be oversized)")
    for nm, kw in [("good: 3 m WR-112 + 50 m oversized, circ 0.2, conv 0.2 dB, refl 2 %",
                    dict(L_std=3, L_over=50, db_circ=0.2, db_misc=0.2, refl=0.02)),
                   ("typical: 5 m WR-112 + 80 m oversized, circ 0.25, conv 0.3 dB, refl 3 %",
                    dict(L_std=5, L_over=80, db_circ=0.25, db_misc=0.3, refl=0.03)),
                   ("best: 2 m WR-112 + 40 m oversized, circ 0.15, conv 0.1 dB, 2 hybrids, refl 1 %",
                    dict(L_std=2, L_over=40, n_hybrids=2, db_circ=0.15, db_misc=0.1, refl=0.01))]:
        eff, _, db = line_eff(**kw)
        print(f"  {nm}: {db:.2f} dB -> eta_tr {eff:.3f}")

    print("\n=== corrected points ===")
    pts = {
        # klystron: 8 GHz CW, high-efficiency bunching + 2-stage depressed collector, run ~1 dB below
        # saturation for feedback headroom.  0.60 nominal [extrapolated from 400 MHz CW tubes at 0.60-0.62
        # measured, HE target 0.67-0.70 not yet demonstrated CW; efficiency falls with frequency]
        "nominal": (0.95, 0.60, 0.76, 0.02),   # line: computed "good" 8 GHz line 0.75
        "low":     (0.95, 0.50, 0.70, 0.03),   # klystron = ARC own (unbuilt) 0.50; line between computed typical 0.66 and good 0.75
        "high":    (0.97, 0.70, 0.83, 0.01),   # proposer nominal tube; computed best line 0.83; aux 1 %
    }
    out = {}
    for k, (p, ek, t, fa) in pts.items():
        e, q = q_with_aux(p, ek, t, fa)
        out[k] = q
        print(f"  {k:8s} {p:.2f} x {ek:.2f} x {t:.2f} / (1+{fa:.2f}) = eta_LH {e:.3f}  Q_eng {q:.2f}")

    print("\n=== one correction at a time from proposer nominal (0.95 x 0.70 x 0.85) ===")
    for nm, args in [("klystron 0.70 -> 0.60", (0.95, 0.60, 0.85, 0.0)),
                     ("line 0.85 -> 0.76", (0.95, 0.70, 0.76, 0.0)),
                     ("auxiliaries 2 %", (0.95, 0.70, 0.85, 0.02))]:
        e, q = q_with_aux(*args)
        print(f"  {nm:24s} eta_LH {e:.3f}  Q_eng {q:.2f}")

    # klystron efficiency needed for the bar, with nominal PS, line and auxiliaries
    lo, hi = 0.3, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if q_with_aux(0.95, mid, 0.76, 0.02)[1] < lg.BAR_Q_ENG else (lo, mid)
    print(f"\nklystron efficiency for Q_eng = {lg.BAR_Q_ENG} (PS 0.95, line 0.76, aux 2 %): {hi:.3f}")
    print("scan eta_k (PS 0.95, line 0.76, aux 2 %):",
          {ek: round(q_with_aux(0.95, ek, 0.76, 0.02)[1], 2) for ek in (0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75)})
    print("\nSummary corrected Q_eng:", {k: round(v, 2) for k, v in out.items()})
