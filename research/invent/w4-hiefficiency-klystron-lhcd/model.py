"""W4 multiplier on the ARC bar: raise the LHCD wall-plug efficiency.

ARC V0 draws 69.6 MWe for 25 MW of LHCD absorbed in the plasma (wall plug 0.36), the single
largest recirculating load of the plant.  The chain is: grid -> HV DC supply -> klystron (RF
amplifier) -> waveguide transmission and coupler -> plasma.  This model asks how much Q_eng moves if
the klystron uses bunching-optimised high-efficiency interaction (core-oscillation / BAC methods)
with a multi-stage depressed collector, and the transmission line is low-loss oversized waveguide.
Current-drive efficiency per absorbed watt is unchanged; only the electricity per absorbed watt changes.
Run from the repo root:  .envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/model.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import ledger as lg   # noqa: E402

P_LH, P_IC, ETA_IC = 25.0, 13.6, 0.70      # ARC V0 absorbed powers [ARC1 Table 2] and ICRF wall plug
P_FUS, R0 = 525.0, 3.3


def point(eta_ps, eta_kly, eta_tr, name=""):
    eta_LH = eta_ps * eta_kly * eta_tr
    P_el = P_LH / eta_LH + P_IC / ETA_IC
    c = lg.Concept(P_fus=P_FUS, P_heat=P_LH + P_IC, eta_heat=(P_LH + P_IC) / P_el, R_eq=R0, name=name)
    return eta_LH, lg.evaluate(c)


def q_for_eta(eta_LH):
    P_el = P_LH / eta_LH + P_IC / ETA_IC
    return lg.evaluate(lg.Concept(P_fus=P_FUS, P_heat=P_LH + P_IC, eta_heat=(P_LH + P_IC) / P_el, R_eq=R0))["Q_eng"]


if __name__ == "__main__":
    print(lg.report(lg.evaluate(lg.arc_reference())))
    # ARC V0 decomposition consistent with 0.36: 0.95 x 0.50 x 0.76 = 0.361  [invented split, product from ARC1]
    cases = [
        ("ARC V0 chain (0.95 x 0.50 x 0.76)", (0.95, 0.50, 0.76)),
        ("nominal (0.95 x 0.70 x 0.85)", (0.95, 0.70, 0.85)),       # klystron 0.70 with depressed collector [extrapolated]
        ("pessimistic (0.95 x 0.60 x 0.80)", (0.95, 0.60, 0.80)),
        ("optimistic (0.97 x 0.80 x 0.90)", (0.97, 0.80, 0.90)),
    ]
    res = {}
    for nm, (p, k, t) in cases:
        eta, r = point(p, k, t, name=nm)
        res[nm.split(" (")[0]] = r["Q_eng"]
        print(f"\n===== {nm}: LHCD wall plug {eta:.3f}, LHCD electric {P_LH/eta:.1f} MWe =====")
        print(lg.report(r))
    lo, hi = 0.36, 1.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if q_for_eta(m) < lg.BAR_Q_ENG else (lo, m)
    print(f"\nLHCD wall plug needed for Q_eng = {lg.BAR_Q_ENG}: {hi:.3f}")
    print(f"Q_eng at LHCD wall plug 1.00 (lossless RF, ceiling of this lever): {q_for_eta(1.0):.2f}")
    print("Scan: eta_LH  Q_eng")
    for e in [0.36, 0.40, 0.45, 0.50, 0.565, 0.60, 0.70, 0.80]:
        print(f"       {e:5.3f}  {q_for_eta(e):.2f}")
    print("\nSummary Q_eng:", {k: round(v, 2) for k, v in res.items()})
