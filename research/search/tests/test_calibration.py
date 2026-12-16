"""The search's tokamak, pinned at plant.py's reference plasmas, scores what plant.py scores."""
import unittest

from search import ledger as L
from search.calibrate import TOL, rows


class TestCalibration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r["case"]: r for r in rows()}

    def test_plant_figures(self):
        """The targets themselves: plant.py gives ARC 2015 = 1.97 and ARC V0 = 2.41."""
        for r in self.rows.values():
            if r["published"] is not None:
                self.assertAlmostEqual(r["plant"], r["published"], delta=0.01, msg=r["case"])

    def test_within_tolerance(self):
        for r in self.rows.values():
            with self.subTest(case=r["case"]):
                self.assertLessEqual(abs(r["family_on_case"] / r["plant"] - 1), 0.01)
                self.assertLessEqual(abs(r["harness"] / r["plant"] - 1), TOL)

    def test_uniform_half_cannot_meet_v0(self):
        """Why ETA_HEAT is not 0.5: V0 is all-ICRF at 0.70 in plant.py, and reads 17% low at 0.5."""
        self.assertIsNone(L.ETA_HEAT)
        r = self.rows["ARC V0"]
        self.assertGreater(abs(r["harness_eta05"] / r["plant"] - 1), TOL)


if __name__ == "__main__":
    unittest.main()
