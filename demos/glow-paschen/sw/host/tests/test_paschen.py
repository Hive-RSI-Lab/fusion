import math
import unittest

from glow_host import gauge, paschen

# DESIGN.md section 1, "What the 2 kV module reaches" (volts; None is a dash)
SPEC = {
    ("air", 10): ([None, 1080, 210, 350, 760, 1750], 76),
    ("air", 20): ([None, 210, 280, 530, 1280, None], 38),
    ("ar", 10): ([None, None, 170, 210, 430, 960], 120),
    ("ar", 20): ([None, 260, 180, 310, 710, 1650], 60),
    ("he", 10): ([None, None, None, 180, 160, 280], 533),
    ("he", 20): ([None, None, None, 140, 220, 450], 267),
}


class TestFormula(unittest.TestCase):
    def test_section1_table_rows(self):
        rows = paschen.table()
        self.assertEqual(len(rows), 6)
        self.assertEqual([k for k in SPEC], list(paschen.TABLE_ROWS))
        for (label, vals, pmin), (key, (want, want_min)) in zip(rows, SPEC.items()):
            for p, got, w in zip(paschen.TABLE_PA, vals, want):
                if w is None:
                    self.assertIsNone(got, f"{label} {p} Pa should be a dash")
                else:
                    self.assertIsNotNone(got, f"{label} {p} Pa")
                    self.assertAlmostEqual(got / w, 1.0, delta=0.035, msg=f"{label} {p} Pa")
            self.assertAlmostEqual(pmin / want_min, 1.0, delta=0.01, msg=label)

    def test_minimum_formula(self):
        for gas, (a, b, g, _, pdc) in paschen.GASES.items():
            pd, v = paschen.minimum(a, b, g)
            self.assertAlmostEqual(pd / pdc, 1.0, delta=0.02, msg=gas)
            self.assertLess(paschen.vb_pd(pd, a, b, g), paschen.vb_pd(pd * 1.1, a, b, g))
            self.assertLess(paschen.vb_pd(pd, a, b, g), paschen.vb_pd(pd / 1.1, a, b, g))
            self.assertAlmostEqual(paschen.vb_pd(pd, a, b, g), v, places=3)

    def test_no_breakdown_far_left(self):
        self.assertIsNone(paschen.vb("air", 0.0, 10))
        self.assertIsNone(paschen.vb("air", 1.0, 10))

    def test_pd_units(self):
        self.assertAlmostEqual(paschen.pd_of(133.322, 10), 1.0)
        self.assertAlmostEqual(paschen.pd_of(133.322, 20), 2.0)

    def test_table_text(self):
        text = paschen.table_text()
        self.assertIn("Argon, 20 mm", text)
        self.assertEqual(len(text.splitlines()), 8)


class TestGauge(unittest.TestCase):
    def test_pirani_characteristic(self):
        self.assertAlmostEqual(gauge.volts_to_pa(3.5), 1.0)
        self.assertAlmostEqual(gauge.volts_to_pa(6.5), 1000.0, places=6)
        self.assertAlmostEqual(gauge.pa_to_volts(100.0), 5.5)

    def test_validity_and_fault(self):
        self.assertTrue(gauge.valid(5.0))
        self.assertFalse(gauge.valid(2.0))
        self.assertTrue(gauge.faulty(0.2))
        self.assertTrue(gauge.faulty(10.5))
        self.assertFalse(gauge.faulty(5.0))

    def test_gas_correction(self):
        p, u, note = gauge.true_pressure("air", 5.5)
        self.assertAlmostEqual(p, 100.0)
        self.assertEqual(note, "pirani")
        p, u, note = gauge.true_pressure("ar", 5.5)
        self.assertGreater(p, 100.0 * 1.6)           # argon above 10 Pa reads low
        self.assertEqual(note, "pirani_uncorrected")
        self.assertGreater(u, 0.2)
        f_lo = gauge.correction("ar", 5.0)[0]
        f_hi = gauge.correction("ar", 1000.0)[0]
        self.assertAlmostEqual(f_lo, 1.6)
        self.assertGreater(f_hi, 2.2)

    def test_correction_inverts_the_firmware_model(self):
        # the same model as gc_pirani_factor: argon 2.59 and helium 0.75 at 3 kPa
        self.assertAlmostEqual(gauge.factor("ar", 3000.0), 1.6 + 0.4 * math.log10(300), places=6)
        self.assertAlmostEqual(gauge.factor("he", 3000.0), 1.0 - 0.1 * math.log10(300), places=6)
        for gas in ("air", "ar", "he"):
            for p in (2.0, 10.0, 50.0, 300.0, 1000.0, 3000.0):
                reading = p / gauge.factor(gas, p)
                f, _ = gauge.correction(gas, reading)
                self.assertAlmostEqual(reading * f / p, 1.0, places=6, msg=(gas, p))
        # helium is not flat: above 10 Pa it reads high
        self.assertLess(gauge.correction("he", 1000.0)[0], 0.85)

    def test_second_gauge_wins(self):
        p, u, note = gauge.true_pressure("ar", 5.5, p2_pa=300.0)
        self.assertEqual((p, note), (300.0, "gauge2"))
        self.assertLess(u, 0.1)
