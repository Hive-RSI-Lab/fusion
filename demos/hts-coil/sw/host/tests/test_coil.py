"""coil.py against DESIGN.md section 1 and against hand formulas."""

import math
import unittest

from hts_host import coil


class TestTable(unittest.TestCase):
    def test_design_table_0p10(self):
        t = coil.table(0.10e-3)
        self.assertAlmostEqual(t["r_out_mm"], 20.0, places=6)
        self.assertAlmostEqual(t["tape_m"], 5.50, delta=0.01)
        self.assertAlmostEqual(t["l_uh"], 124.2, delta=0.1)
        self.assertAlmostEqual(t["k"], 1.893, delta=0.001)
        self.assertAlmostEqual(t["b0_mt_per_a"], 1.80, delta=0.01)
        self.assertAlmostEqual(t["b_hall_mt_per_a"], 0.2266, delta=0.001)
        self.assertAlmostEqual(t["e60_j"], 0.22, delta=0.005)
        self.assertAlmostEqual(t["e100_j"], 0.62, delta=0.005)
        self.assertAlmostEqual(t["vc_mv"], 0.55, delta=0.005)
        self.assertAlmostEqual(t["rc_70_mohm"], 0.79, delta=0.01)
        self.assertAlmostEqual(t["tau_70_s"], 0.16, delta=0.005)
        self.assertAlmostEqual(t["tau_700_s"], 0.016, delta=0.0005)
        self.assertAlmostEqual(t["dump60_ms"], 19, delta=0.5)
        self.assertAlmostEqual(t["i2t60"], 22, delta=0.5)

    def test_design_table_0p135(self):
        t = coil.table(0.135e-3)
        self.assertAlmostEqual(t["r_out_mm"], 21.75, places=6)
        self.assertAlmostEqual(t["l_uh"], 123, delta=0.5)
        self.assertAlmostEqual(t["b0_mt_per_a"], 1.72, delta=0.01)
        self.assertAlmostEqual(t["b_hall_mt_per_a"], 0.2398, delta=0.001)

    def test_design_table_ins(self):
        # INS coil: 0.13 mm tape co-wound with 0.069 mm polyimide tape, Hall 31.4 mm
        t = coil.table(coil.INS_PITCH, coil.HALL_Z_INS)
        self.assertAlmostEqual(t["r_out_mm"], 24.95, delta=0.01)
        self.assertAlmostEqual(t["l_uh"], 122.9, delta=0.5)
        self.assertAlmostEqual(t["k"], 1.806, delta=0.002)
        self.assertAlmostEqual(t["b0_mt_per_a"], 1.60, delta=0.01)
        self.assertAlmostEqual(t["b_hall_mt_per_a"], 0.241, delta=0.001)
        self.assertAlmostEqual(t["hall_mm"], 31.4, delta=0.01)

    def test_firmware_constants_match(self):
        # hc_core.c defaults: L 124.2 uH, k 1.894 (outer half), Hall 0.230 mT/A
        t = coil.table(0.10e-3)
        self.assertLess(abs(t["l_uh"] - 124.2) / 124.2, 0.002)
        self.assertLess(abs(t["k"] - 1.894), 0.002)


class TestAgainstHandFormulas(unittest.TestCase):
    def test_wheeler_multilayer(self):
        # Wheeler: L(uH) = 0.8 a^2 N^2 / (6a + 9b + 10c), inches; about 1 %.
        c = coil.Coil()
        inch = 0.0254
        a = (c.r_in + c.r_out) / 2 / inch
        b, d = c.width / inch, (c.r_out - c.r_in) / inch
        wheeler = 0.8 * a * a * c.turns ** 2 / (6 * a + 9 * b + 10 * d)
        self.assertLess(abs(c.inductance() * 1e6 - wheeler) / wheeler, 0.03)

    def test_one_filament_is_the_wrong_152(self):
        self.assertAlmostEqual(coil.Coil(slices=1).inductance() * 1e6, 152, delta=2)

    def test_filaments_converged(self):
        l8 = coil.Coil(slices=8).inductance()
        l16 = coil.Coil(slices=16).inductance()
        self.assertLess(abs(l8 - l16) / l16, 0.01)

    def test_flat_spiral_centre_field(self):
        # Zero-width flat spiral: B0 = mu0 N / (2 (r2 - r1)) ln(r2/r1). A 4 mm
        # wide tape lowers it slightly.
        c = coil.Coil()
        mu0 = 4e-7 * math.pi
        flat = mu0 * c.turns / (2 * (c.r_out - c.r_in)) * math.log(c.r_out / c.r_in)
        b0 = c.bz_axis(0.0)
        self.assertLess(b0, flat)
        self.assertGreater(b0, 0.98 * flat)

    def test_bridge_k_halves(self):
        c = coil.Coil()
        # The outer half holds more of the voltage than the inner half.
        self.assertLess(c.bridge_k("outer"), c.bridge_k("inner"))
        frac = (c.inductance("outer") + c.mutual_halves()) / c.inductance()
        self.assertAlmostEqual(frac, 0.528, delta=0.001)
        frac_in = (c.inductance("inner") + c.mutual_halves()) / c.inductance()
        self.assertAlmostEqual(frac + frac_in, 1.0, places=9)


if __name__ == "__main__":
    unittest.main()
