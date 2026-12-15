"""Every family reproduces its published machines (validation.py) within the stated tolerances."""
import unittest

from search.validation import all_cases, check


class TestValidation(unittest.TestCase):
    def test_cases(self):
        names = set()
        for c in all_cases():
            names.add(c["family"])
            with self.subTest(machine=c["name"]):
                rows, r = check(c)
                bad = [f"{x['q']}: model {x['model']:.3g} vs {x['published']:.3g} (tol {x['tol']:.0%})"
                       for x in rows if not x["ok"]]
                self.assertFalse(bad, "; ".join(bad))


if __name__ == "__main__":
    unittest.main()
