import unittest

from mirror_host import langmuir as lm
from tests.common import synth_iv

CASES = [  # n, Te, Vp, gas
    (1e16, 5.0, 6.0, "ar"),
    (1e15, 3.0, 5.0, "ar"),
    (4e15, 3.0, 5.0, "he"),
    (1e14, 2.0, 4.0, "ar"),
]


class SyntheticFits(unittest.TestCase):
    def test_te_and_n_from_noisy_curves(self):
        for n, te, vp, gas in CASES:
            for seed in (1, 2, 3):
                noise = 0.05 * lm.i_is_expected_a(n, te, gas, lm.TIP_AREA_M2)   # 5 % of Iis
                v, i = synth_iv(n, te, vp, gas, noise_a=noise, seed=seed)
                fit = lm.analyse(v, i, gas)
                tag = "n=%g Te=%g %s seed %d" % (n, te, gas, seed)
                self.assertLess(abs(fit.te_ev - te) / te, 0.10, tag)
                self.assertLess(abs(fit.n_is_m3 - n) / n, 0.20, tag)
                self.assertAlmostEqual(fit.vp_int, vp, delta=2.0, msg=tag)

    def test_floating_potential_is_where_the_current_is_zero(self):
        v, i = synth_iv(1e16, 3.0, 5.0, seed=4, noise_a=0.0)
        fit = lm.analyse(v, i, "ar")
        k = min(range(len(v)), key=lambda j: abs(i[j]))
        self.assertAlmostEqual(fit.vf, v[k], delta=0.5)

    def test_magnetised_probe_is_flagged_and_te_assumed(self):
        v, i = synth_iv(4e15, 3.0, 5.0, seed=1)
        fit = lm.analyse(v, i, "ar", b_mt=134.0, te_assumed=3.0)
        self.assertIn("magnetised", fit.flags)
        self.assertIn("ne_cut", fit.flags)
        # with any field on, the sleeve shades the flux tube: electron side only indicative
        self.assertIn("e_shadowed", fit.flags)
        v, i = synth_iv(4e15, 3.0, 5.0, seed=1)
        self.assertNotIn("e_shadowed", lm.analyse(v, i, "ar", b_mt=None).flags)

    def test_flat_curve_does_not_fit(self):
        v = [-50 + 0.25 * k for k in range(281)]
        with self.assertRaises(lm.FitError):
            lm.analyse(v, [1e-9] * 281, "ar")


if __name__ == "__main__":
    unittest.main()
