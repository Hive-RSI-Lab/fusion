"""The optimiser: allowed points always beat disallowed ones, and DE reaches the known small tokamak.

Skeptic D on full5 re-optimised the solid tokamak under the 500 MW cap to Q_eng 2.82, where the
sweep had stopped at 2.20; these tests hold the fix."""
import unittest

import numpy as np

from search import sweep as S
from search.machine import score


def _rec(key, u):
    f = S.fam(key)
    return score(f, S.point(f, u), keep_info=False)


class TestObjective(unittest.TestCase):
    def test_feasible_first(self):
        """Every infeasible or over-cap point scores above every allowed one, for every objective."""
        rng = np.random.default_rng(3)
        f = S.fam("tokamak")
        recs = [_rec("tokamak", u) for u in rng.random((600, len(f.params)))]
        recs = [r for r in recs if r.get("ok")]
        for kind in ("gain", "gain_solid", "coe", "gain_small", "capex_small"):
            with self.subTest(kind=kind):
                obj = [S.objective(r, kind) for r in recs]
                allowed = [o for o in obj if o < 1e3]
                barred = [o for o in obj if o >= 1e3]
                self.assertTrue(allowed and barred, "the sample should hold both kinds of point")
                self.assertLess(max(allowed), min(barred))


class TestConvergence(unittest.TestCase):
    def test_small_tokamak(self):
        """Three blind DE runs (the sweep's restarts, without its LHS seed) on the capped solid tokamak
        reach Q_eng >= 2.6 at <= 500 MW. Since the L-H check, a blind run lands in the steady-state
        branch (Q_eng ~0.75) about 3 times in 8, hence three runs, not two."""
        best = 0.0
        for seed in (11, 12, 13):
            _, _, fbest, u, _, _ = S._de(("tokamak", "gain_small", [], 64, 200, seed))
            r = _rec("tokamak", u)
            self.assertLessEqual(S.p_fus_avg(r), S.P_FUS_SMALL * 1.0001)
            self.assertTrue(r["feasible"] and not r["speculative"])
            best = max(best, r["Q_eng"])
        self.assertGreaterEqual(best, 2.6)


if __name__ == "__main__":
    unittest.main()
