import math
import random
import unittest

from fusor_host import stats


class Binomial(unittest.TestCase):
    def test_matches_direct_sum(self):
        for n, q in ((10, 0.5), (40, 0.1), (200, 0.73)):
            for k in (0, 1, n // 3, n // 2, n - 1, n):
                direct = sum(math.comb(n, i) * q ** i * (1 - q) ** (n - i)
                             for i in range(k, n + 1))
                self.assertAlmostEqual(stats.binom_sf(k, n, q) / direct, 1.0, places=9)

    def test_far_tails(self):
        self.assertAlmostEqual(stats.binom_sf(1000, 1000, 0.5) / 2.0 ** -1000, 1.0, places=6)
        self.assertEqual(stats.binom_sf(1, 100000, 0.5), 1.0)
        self.assertEqual(stats.binom_sf(11, 10, 0.5), 0.0)

    def test_sigma(self):
        self.assertAlmostEqual(stats.sigma_of_p(stats.P_5SIGMA), 5.0, places=3)
        self.assertAlmostEqual(stats.sigma_of_p(stats.P_3SIGMA), 3.0, places=3)
        self.assertEqual(stats.sigma_of_p(1.0), 0.0)


class Rates(unittest.TestCase):
    def test_equal_rates_are_not_significant(self):
        self.assertGreater(stats.p_excess(10, 100, 30, 300), 0.3)
        self.assertAlmostEqual(stats.li_ma(10, 100, 30, 300), 0.0, places=6)

    def test_li_ma_and_exact_agree_for_large_counts(self):
        z = stats.sigma_of_p(stats.p_excess(200, 100, 120, 100))
        self.assertAlmostEqual(z, stats.li_ma(200, 100, 120, 100), delta=0.2)

    def test_net_rate(self):
        rate, err = stats.net_rate(400, 100, 100, 100)
        self.assertAlmostEqual(rate, 3.0)
        self.assertAlmostEqual(err, math.sqrt(500) / 100)

    def test_false_alarm_rate(self):
        """Background against background must rarely reach 3 sigma."""
        rng = random.Random(5)

        def poisson(mu):
            k, p, lim = 0, rng.random(), math.exp(-mu)
            while p > lim:
                p *= rng.random()
                k += 1
            return k

        hits = sum(stats.p_excess(poisson(2), 60, poisson(10), 300) <= stats.P_3SIGMA
                   for _ in range(5000))
        self.assertLess(hits, 25)


class Dispersion(unittest.TestCase):
    def test_steady_and_bursty(self):
        rng = random.Random(1)
        steady = [sum(rng.random() < 0.03 for _ in range(1000)) for _ in range(40)]
        self.assertGreater(stats.dispersion_p(steady)[1], 1e-3)
        bursty = [30] * 36 + [200] * 4
        self.assertLess(stats.dispersion_p(bursty)[1], 1e-6)

    def test_sparse_background_is_not_a_false_alarm(self):
        sparse = [0] * 55 + [1] * 4 + [4]
        self.assertGreater(stats.dispersion_p(sparse)[1], 1e-3)
        self.assertEqual(stats.dispersion_p([0, 0, 0]), (None, 1.0))


if __name__ == "__main__":
    unittest.main()
