"""The fits, on synthetic data from the same models and on sim sessions."""

import math
import random
import tempfile
import unittest

from hts_host import analysis, coil

from . import common

VC = coil.ic_criterion_v(coil.Coil()) * 1e6       # 550 uV


def stair(ic, n, v0=0.5, r_nohm=0.0, noise_uv=0.0, step=2.0, top=None, seed=1):
    rnd = random.Random(seed)
    top = top or ic * 1.1
    out, i, k = [], step, 0
    while i <= top + 1e-9:
        v = v0 + r_nohm * 1e-3 * i + VC * (i / ic) ** n + rnd.gauss(0, noise_uv)
        out.append({"pt": k, "i": i, "v_uv": v})
        i, k = i + step, k + 1
    return out


def step_burst(tau_ms, g=0.23, c=0.05, i0=10.0, i1=15.0, rate=20.0, ms=2000,
               noise_mt=0.0, seed=1):
    """A ramp from i0 to i1 at rate A/s, then a hold; B lags by tau."""
    rnd = random.Random(seed)
    out, il = [], i0
    ramp_ms = abs(i1 - i0) / rate * 1000
    for t in range(int(200 + ramp_ms + ms)):
        tt = max(0.0, t - 200)
        i = i0 + math.copysign(min(tt / 1000 * rate, abs(i1 - i0)), i1 - i0)
        il += (i - il) * (1 - math.exp(-1e-3 / (tau_ms * 1e-3))) if tau_ms else i - il
        out.append({"b": 1000 + t, "i": i, "mt": g * il + c + rnd.gauss(0, noise_mt)})
    return out


class TestPowerLaw(unittest.TestCase):
    def test_exact(self):
        f = analysis.fit_power_law(stair(60, 25), VC)
        self.assertAlmostEqual(f["ic_a"], 60, delta=0.05)
        self.assertAlmostEqual(f["n"], 25, delta=0.1)
        self.assertFalse(f["extrapolated"])
        self.assertAlmostEqual(f["ic_crossing_a"], 60, delta=0.5)

    def test_offset_and_resistive_baseline(self):
        f = analysis.fit_power_law(stair(80, 20, v0=3.0, r_nohm=40.0), VC)
        self.assertAlmostEqual(f["ic_a"], 80, delta=0.5)
        self.assertAlmostEqual(f["n"], 20, delta=1.0)
        self.assertAlmostEqual(f["v0_uv"], 3.0, delta=0.2)

    def test_noise(self):
        f = analysis.fit_power_law(stair(60, 25, noise_uv=0.3), VC)
        self.assertAlmostEqual(f["ic_a"], 60, delta=1.0)
        self.assertAlmostEqual(f["n"], 25, delta=4)

    def test_extrapolated_flag(self):
        f = analysis.fit_power_law(stair(60, 25, top=56), VC)
        self.assertTrue(f["extrapolated"])
        self.assertIsNone(f["ic_crossing_a"])

    def test_report_names_ic_above_reach(self):
        # A coil whose Ic is above what the circuit can push: the report says Ic is above the last step.
        from hts_host import cli
        for ic, want in ((95, "Ic is above the last step, 84.0 A"), (130, "last step 84.0 A, so Ic is above it")):
            pts = stair(ic, 25, top=84)
            s = {"records": 1, "seconds": 1.0, "i_max": 84.0, "t_coil": (77.0, 77.2), "trips": [],
                 "ends": [], "stairs": [(pts, analysis.fit_power_law(pts, VC))], "taus": [],
                 "lk": None, "cals": []}
            self.assertIn(want, cli.report_text(s, VC))

    def test_too_few_points(self):
        self.assertIsNone(analysis.fit_power_law(stair(60, 25, top=20), VC))
        self.assertIsNone(analysis.fit_power_law([], VC))

    def test_ignores_bad_numbers(self):
        pts = stair(60, 25) + [{"pt": 99, "i": None, "v_uv": 3.0}]
        self.assertIsNotNone(analysis.fit_power_law(pts, VC))


class TestTau(unittest.TestCase):
    def test_ni_tau(self):
        for tau in (16.0, 157.0, 400.0):
            f = analysis.fit_tau(step_burst(tau, ms=max(2000, int(6 * tau))))
            self.assertAlmostEqual(f["tau_ms"], tau, delta=max(1.0, 0.03 * tau), msg=tau)
            self.assertAlmostEqual(f["g_mt_per_a"], 0.23, delta=0.002)
            self.assertAlmostEqual(f["c_mt"], 0.05, delta=0.02)
            self.assertFalse(f["at_floor"] or f["at_ceiling"])

    def test_noise(self):
        f = analysis.fit_tau(step_burst(157.0, noise_mt=0.05))
        self.assertAlmostEqual(f["tau_ms"], 157, delta=10)

    def test_insulated_hits_the_floor(self):
        f = analysis.fit_tau(step_burst(0.0))
        self.assertTrue(f["at_floor"])

    def test_no_step(self):
        self.assertIsNone(analysis.fit_tau(step_burst(157.0, i1=10.2)))
        self.assertIsNone(analysis.fit_tau(step_burst(157.0)[:20]))

    def test_bursts_split_on_gaps(self):
        a = step_burst(10.0, ms=300)
        b = [dict(s, b=s["b"] + 100000) for s in a]
        runs = analysis.bursts([("burst", s) for s in a + b] + [("record", {"t": 1})])
        self.assertEqual([len(r) for r in runs], [len(a), len(b)])


class SimSessions(unittest.TestCase):
    """Whole runs of the controller against the plant model (Ic 30 A, n 25)."""

    @classmethod
    def setUpClass(cls):
        common.build_sim()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ins = analysis.summarise(
            common.run_script(cls.tmp.name, "ins", common.session(ni=False), 60), VC)
        cls.ni = analysis.summarise(
            common.run_script(cls.tmp.name, "ni", common.session(ni=True), 60), VC)
        steps = [(0, "!ni 1"), (0.5, "!reset"), (1, {"cmd": "arm"}),
                 (2, {"cmd": "cal", "tau_ms": 157}), (3, {"cmd": "cal"})]
        cls.ni_cal = analysis.summarise(common.run_script(cls.tmp.name, "nical", steps, 10), VC)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_no_trips(self):
        self.assertEqual(self.ins["trips"], [])
        self.assertEqual(self.ni["trips"], [])

    def test_tests_end(self):
        self.assertEqual([e for _, e in self.ins["ends"]], ["v_crit", "done", "done"])

    def test_insulated_ic(self):
        (_, f), = self.ins["stairs"]
        self.assertAlmostEqual(f["ic_a"], 30, delta=1.0)
        self.assertAlmostEqual(f["n"], 25, delta=2)
        self.assertLess(f["rms_log"], 0.05)

    def test_ni_ic(self):
        # The turn-to-turn current softens the curve: Ic holds, n reads low.
        (_, f), = self.ni["stairs"]
        self.assertAlmostEqual(f["ic_a"], 30, delta=1.5)
        self.assertLess(f["n"], 25)

    def test_tau(self):
        (ins,), (ni,) = self.ins["taus"], self.ni["taus"]
        self.assertLess(ins["tau_ms"], 5)
        self.assertAlmostEqual(ni["tau_ms"], 157, delta=8)
        self.assertAlmostEqual(ni["g_mt_per_a"], 0.230, delta=0.005)

    def test_l_and_k_from_ramps(self):
        for s in (self.ins, self.ni):
            self.assertAlmostEqual(s["lk"]["l_uh"], 124.2, delta=2.5)
            self.assertAlmostEqual(s["lk"]["k"], 1.893, delta=0.01)

    def test_board_cal(self):
        (ins,), (ni,) = self.ins["cals"], self.ni["cals"]
        self.assertAlmostEqual(ins["l_uh"], 124.2, delta=2.5)
        self.assertAlmostEqual(ins["k"], 1.893, delta=0.01)
        # NI with tau unset reads L low: the reason for the cal order.
        self.assertLess(ni["l_uh"], 110)

    def test_board_cal_ni_with_tau(self):
        (c,) = self.ni_cal["cals"]
        self.assertAlmostEqual(c["l_uh"], 124.2, delta=2.5)


if __name__ == "__main__":
    unittest.main()
