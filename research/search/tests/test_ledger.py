"""The generic ledger must reduce to reactor/plant.py for a D-T tokamak."""
import math
import unittest

from search import ledger as L
from search.ledger import plant


def _cases():
    for mk in (plant._arc2015, plant._arc2026):
        c = mk()
        for scope in (False, True):
            phys = dict(c["phys"], **(c.get("scope_phys", {}) if scope else {}))
            yield c["op"], plant.Assumptions(**phys)


class TestLedgerEqualsPlant(unittest.TestCase):
    def test_power(self):
        for op, asm in _cases():
            a = plant.power_ledger(op, asm)
            b = L.power_ledger(L.from_operating_point(op), asm)
            for k in ("P_th_burn", "P_th_avg", "P_gross", "P_recirc", "P_net", "Q_eng", "P_cryo", "E_CS_MJ"):
                self.assertTrue(math.isclose(a[k], b[k], rel_tol=1e-9, abs_tol=1e-12), (op.name, k, a[k], b[k]))

    def test_cost(self):
        for op, asm in _cases():
            a = plant.evaluate(op, asm)
            b = L.evaluate(L.from_operating_point(op), asm)
            self.assertTrue(math.isclose(a["cost"]["overnight"], b["overnight"], rel_tol=1e-9), op.name)
            self.assertTrue(math.isclose(a["COE"], b["COE"], rel_tol=1e-9), op.name)

    def test_direct_conversion_adds_power(self):
        g = L.Geometry("cylinder", r=0.5, L=50)
        base = L.Design("m", g, P_fus=1000, P_heat=50, f_n=0.05, blanket="thin", magnet="lts", coil_kAm=1e6)
        dc = L.Design("m", g, P_fus=1000, P_heat=50, f_n=0.05, blanket="thin", magnet="lts", coil_kAm=1e6,
                      f_dc=0.5, eta_dc=0.7)
        self.assertGreater(L.power_ledger(dc)["P_net"], L.power_ledger(base)["P_net"])


if __name__ == "__main__":
    unittest.main()
