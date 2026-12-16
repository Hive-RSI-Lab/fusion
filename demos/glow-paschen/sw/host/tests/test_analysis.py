import math
import os
import random
import tempfile
import unittest
import xml.dom.minidom

from glow_host import analysis, paschen, plot
from glow_host.log import RunLog


def synthetic(gas="air", gap=10.0, pressures=(40, 80, 150, 300, 600, 1000, 1500),
              n=3, noise=0.01, seed=5):
    rnd = random.Random(seed)
    shots = []
    for p in pressures:
        for _ in range(n):
            v = paschen.vb(gas, p, gap)
            if v is None or v > 1900:
                continue
            shots.append({"p_pa": p * (1 + rnd.gauss(0, 0.005)), "vb": v * (1 + rnd.gauss(0, noise)),
                          "note": "pirani", "pd": paschen.pd_of(p, gap)})
    return shots


class FitTests(unittest.TestCase):
    def test_grouping(self):
        pts = analysis.group_points(synthetic())
        self.assertEqual(len(pts), 7)
        self.assertTrue(all(p["n"] == 3 for p in pts))

    def test_fit_recovers_constants(self):
        a, b, g = paschen.GASES["air"][:3]
        fit = analysis.fit_paschen(analysis.group_points(synthetic()))
        self.assertLess(abs(fit["B"] / b - 1), 0.05)
        self.assertLess(abs(fit["A"] / a - 1), 0.10)
        self.assertLess(fit["rms_pct"], 3)

    def test_fit_other_gases(self):
        for gas, ps in (("ar", (100, 150, 250, 400, 700, 1200)), ("he", (500, 700, 1000, 1500, 2200, 3000))):
            fit = analysis.fit_paschen(analysis.group_points(synthetic(gas, pressures=ps)), gas=gas)
            self.assertLess(abs(fit["B"] / paschen.GASES[gas][1] - 1), 0.10, gas)

    def test_too_few_points(self):
        with self.assertRaises(ValueError):
            analysis.fit_paschen(analysis.group_points(synthetic(pressures=(100, 400))))

    def test_falling_curve_refused(self):
        pts = [{"pd": pd, "vb": v, "p_pa": pd, "sd": 0, "n": 1, "note": ""}
               for pd, v in ((1, 100), (2, 400), (4, 1600))]
        with self.assertRaises(ValueError):
            analysis.fit_paschen(pts)

    def test_minimum_parabola(self):
        pts = analysis.group_points(synthetic(noise=0.0, pressures=(30, 50, 70, 90, 120, 200, 400)))
        m = analysis.measured_minimum(pts)
        self.assertIsNotNone(m)
        a, b, g = paschen.GASES["air"][:3]
        pd_min, v_min = paschen.minimum(a, b, g)
        self.assertLess(abs(m[1] / v_min - 1), 0.05)
        self.assertLess(abs(m[0] / pd_min - 1), 0.25)

    def test_minimum_at_end_is_none(self):
        pts = analysis.group_points(synthetic(noise=0.0, pressures=(300, 600, 1000, 1500)))
        self.assertIsNone(analysis.measured_minimum(pts))

    def test_chen(self):
        c = analysis.compare_chen("air", 0.567, 327)
        self.assertAlmostEqual(c["v_min_pct"], 0, places=6)
        self.assertAlmostEqual(c["pd_min_pct"], 0, places=6)

    def test_decay(self):
        # the dump is open: OUT falls through the bleeder and dividers, about
        # 16.7 Mohm, so 0.23 uF gives tau 3.8 s; the firmware logs 10 s
        c = 0.23e-6
        r_par = analysis.r_parallel()
        self.assertLess(abs(r_par / 16.67e6 - 1), 0.01)
        tau = r_par * c
        entries = [("burst", {"b": i, "out": 300 * math.exp(-i / 1000.0 / tau)})
                   for i in range(0, 10000)]
        d = analysis.fit_decay(entries)
        self.assertLess(abs(d["tau_ms"] / 3833.0 - 1), 0.01)
        self.assertLess(abs(d["c_nf"] / 230.0 - 1), 0.01)
        self.assertLess(abs(d["r_par_mohm"] / 16.67 - 1), 0.01)
        # the cfg record before the burst gives the board's calibration
        cfg = ("cfg", {"cfg": 1, "ballast": 204e3, "div_out": 1800.0, "div_anode": 1800.0})
        d2 = analysis.fit_decay([cfg] + entries)
        r2 = analysis.r_parallel(cfg[1])
        self.assertNotAlmostEqual(r2, r_par, delta=1e4)
        self.assertAlmostEqual(d2["c_nf"], d["c_nf"] * r_par / r2, places=3)
        self.assertIsNone(analysis.fit_decay([]))

    def test_decay_into_a_dummy_load(self):
        # BUILD.md step 5: 408 kohm on the anode behind the 204 kohm ballast.
        # tau is then about 0.14 s; tau / R_parallel alone would give 8 nF.
        c, r_par = 0.23e-6, analysis.r_parallel()
        r_load = 204e3 + 408e3
        tau = c / (1 / r_par + 1 / r_load)
        entries = []
        for i in range(0, 1000):
            v = 1000 * math.exp(-i / 1000.0 / tau)
            entries.append(("burst", {"b": i, "out": v, "an": v * 408 / 612,
                                      "i_ma": v / r_load * 1000}))
        d = analysis.fit_decay(entries)
        self.assertLess(abs(d["tau_ms"] / (tau * 1000) - 1), 0.01)
        self.assertLess(abs(d["c_nf"] / 230.0 - 1), 0.02)
        self.assertGreater(d["i_gap_max_ma"], 1.0)


class PlotTests(unittest.TestCase):
    def test_svg_is_xml(self):
        pts = analysis.group_points(synthetic())
        res = {"gas": "air", "gap_mm": 10.0, "points": pts, "shots": [],
               "fit": analysis.fit_paschen(pts), "minimum": None, "decay": None}
        text = plot.svg(res, "t")
        xml.dom.minidom.parseString(text)
        self.assertIn("<svg", text)


class AnalyseTests(unittest.TestCase):
    def test_analyse_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.jsonl")
            log = RunLog(path)
            log.meta(gas="air", gap_mm=10.0)
            for i, s in enumerate(synthetic()):
                from glow_host import gauge
                log.rx('{"shot":%d,"end":"breakdown","vb":%.1f,"t_s":5,"rate":25,"p_pa":%.2f,"pir_v":%.4f}'
                       % (i + 1, s["vb"], s["p_pa"], gauge.pa_to_volts(s["p_pa"])))
            log.close()
            a = analysis.analyse(path)
            self.assertEqual(len(a["points"]), 7)
            self.assertLess(abs(a["fit"]["B"] / 365 - 1), 0.06)

    def test_no_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.jsonl")
            RunLog(path).close()
            with self.assertRaises(ValueError):
                analysis.analyse(path)


if __name__ == "__main__":
    unittest.main()
