"""Check common/ledger.py against reactor/plant.py on the ARC V0 steady point."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from plant import OperatingPoint, evaluate as plant_eval


def test_arc_matches_plant():
    op = OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2,
                        heating={"LHCD": 25.0, "ICRF": 13.6})
    p = plant_eval(op)
    q_plant = p["Q_eng"] if "Q_eng" in p else p["ledger"]["Q_eng"]
    r = ledger.evaluate(ledger.arc_reference())
    assert abs(r["Q_eng"] / q_plant - 1) < 0.01, (r["Q_eng"], q_plant)
    return r["Q_eng"], q_plant


def test_aneutronic_direct_conversion_monotonic():
    base = ledger.Concept(P_fus=500, f_n=0.02, M_n=1.0, superconducting=True, R_eq=3.3)
    dc = ledger.Concept(P_fus=500, f_n=0.02, M_n=1.0, f_dc=0.5, eta_dc=0.6, R_eq=3.3)
    assert ledger.evaluate(dc)["Q_eng"] > ledger.evaluate(base)["Q_eng"]


if __name__ == "__main__":
    print("ARC: ledger %.3f, plant %.3f" % test_arc_matches_plant())
    test_aneutronic_direct_conversion_monotonic()
    print(ledger.report(ledger.evaluate(ledger.arc_reference())))
    print("ok")
