import unittest

from mirror_host import field

DESIGN_MT = {0: 134.1, 30: 37.6, 60: 15.6, 90: 8.5, 120: 6.0, 140: 5.54,
             180: 6.8, 210: 10.7, 240: 21.9, 270: 61.6, 300: 263.0}


class FieldTable(unittest.TestCase):
    def test_table_matches_design_to_a_tenth_of_a_mt(self):
        for z, want in DESIGN_MT.items():
            got = field.b_mt(z)
            self.assertAlmostEqual(got, want, delta=0.051, msg="z=%s" % z)   # the table's 0.1 mT

    def test_table_rows(self):
        rows = field.table(field.R_MID_MM)
        self.assertEqual([r[0] for r in rows], list(DESIGN_MT))

    def test_minimum_is_between_the_magnets(self):
        z, b = field.b_min_mt()
        self.assertAlmostEqual(z, 143.5, delta=1.0)
        self.assertAlmostEqual(b, 5.53, delta=0.02)

    def test_mirror_ratios(self):
        g, c = field.mirror_ratios()
        self.assertAlmostEqual(g, 24.2, delta=0.3)
        self.assertAlmostEqual(c, 47.5, delta=0.5)


class FluxTube(unittest.TestCase):
    def test_tube_narrows_towards_the_magnets(self):
        self.assertAlmostEqual(field.flux_radius_mm(0, 23.5), 4.8, delta=0.05)
        self.assertAlmostEqual(field.flux_radius_mm(300, 23.5), 3.4, delta=0.05)
        self.assertAlmostEqual(field.flux_radius_mm(140, 23.5), 23.5, delta=0.1)

    def test_tube_scales_with_the_mid_radius(self):
        self.assertAlmostEqual(field.flux_radius_mm(0, 10.0) * 2.35, field.flux_radius_mm(0, 23.5), places=6)


class Gyro(unittest.TestCase):
    def test_gyroradius_at_three_ev(self):
        self.assertAlmostEqual(field.gyro_radius_mm(3.0, 5.54), 1.05, delta=0.02)

    def test_te_is_not_usable_near_the_magnets(self):
        self.assertFalse(field.te_usable(3.0, field.b_mt(0)))
        self.assertTrue(field.te_usable(3.0, field.b_mt(140)))
        # ratio 5: the knee is bent well before the gyroradius reaches the tip
        self.assertFalse(field.te_usable(3.0, field.b_mt(60)))
        self.assertTrue(field.te_usable(3.0, field.b_mt(100)))


if __name__ == "__main__":
    unittest.main()
