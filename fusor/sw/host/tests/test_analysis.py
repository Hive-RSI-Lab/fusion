import json
import os
import tempfile
import unittest

from fusor_host import analysis, report

from . import common


def write(path, objs):
    with open(path, "w") as f:
        for o in objs:
            f.write(json.dumps(o) + "\n")


class Windows(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "a.jsonl")

    def tearDown(self):
        self.tmp.cleanup()

    def test_invalid_hv_reading_counts_as_background_only_with_k1_off(self):
        off = [common.record(i * 100, n_tot=i, kv=None, k1=0) for i in range(101)]
        write(self.path, off)
        self.assertGreater(analysis.windows([(self.path, "d2")])["background"].live, 5)
        up = [common.record(i * 100, n_tot=i, kv=None, k1=1) for i in range(101)]
        write(self.path, up)       # K1 just pulled in: no reading, no proof
        self.assertEqual(analysis.windows([(self.path, "d2")])["background"].live, 0)

    def test_gaps_restarts_arcs_and_settling(self):
        recs = [common.record(i * 100, n_tot=i) for i in range(101)]        # 10 s
        recs += [common.record(20000 + i * 100, n_tot=500 + i) for i in range(11)]
        write(self.path, recs)
        w = analysis.windows([(self.path, "d2")])["background"]
        # 10 s less 2 s settling, plus 1 s after the hole (the hole itself and
        # the 399 counts that fell into it are not counted)
        self.assertAlmostEqual(w.live, 9.0, delta=0.11)
        self.assertAlmostEqual(w.n, 90, delta=1)

        restart = [common.record(i * 100, n_tot=i) for i in range(101)]
        write(self.path, recs + restart)
        w = analysis.windows([(self.path, "d2")])["background"]
        self.assertAlmostEqual(w.live, 17.0, delta=0.2)

        run = [common.record(i * 100, "RUN", i, True, 35.0, arcs=int(i >= 100))
               for i in range(201)]
        write(self.path, run)
        w = analysis.windows([(self.path, "d2")])
        self.assertAlmostEqual(w["signal"].live, 20 - 2 - 2, delta=0.3)
        self.assertEqual(w["background"].live, 0)

    def test_gas_labels(self):
        run = [common.record(i * 100, "RUN", i, True, 35.0) for i in range(101)]
        write(self.path, [{"meta": {"gas": "h2"}}] + run)
        w = analysis.windows([(self.path, "d2")])
        self.assertGreater(w["control"].live, 0)
        self.assertEqual(w["signal"].live, 0)
        write(self.path, run)
        w = analysis.windows([(self.path, None)])
        self.assertEqual(w["signal"].live + w["control"].live, 0)
        w = analysis.windows([(self.path, "d2")], min_kv=36)
        self.assertEqual(w["signal"].live, 0)

    def test_junk_lines_are_skipped(self):
        with open(self.path, "w") as f:
            f.write("ets boot\n[1,2]\n{\"reply\":\"arm\",\"ok\":true}\n{\n")
        self.assertEqual(list(analysis.read_log(self.path)), [])
        self.assertEqual(report.markdown([(self.path, "d2")])[1]["verdict"], "NOT_DETECTED")


def steady(rate_per_10, kv=35.0, ma=9.0, mtorr=10.0, seconds=200, hv=True):
    """A log at one operating point with rate_per_10 counts every 10 records."""
    state = "RUN" if hv else "SAFE"
    return [common.record(i * 100, state, i * rate_per_10 // 10, hv, kv if hv else 0.0,
                          ma=ma if hv else 0.0, p2=mtorr) for i in range(int(seconds * 10))]


class OperatingPoint(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.d2, self.h2, self.bg = (os.path.join(t, n) for n in ("d2", "h2", "bg"))
        write(self.d2, steady(3))
        write(self.bg, steady(0, seconds=400, hv=False))

    def tearDown(self):
        self.tmp.cleanup()

    def verdict(self):
        return analysis.analyse([(self.bg, None), (self.d2, "d2"), (self.h2, "h2")])

    def test_matched_control(self):
        write(self.h2, steady(0, kv=34.0, ma=9.5, mtorr=10.5, seconds=210))
        r = self.verdict()
        self.assertEqual(r["verdict"], "MEASURED", r["missing"])

    def test_a_weaker_control_is_no_control(self):
        for change, unit in (({"kv": 30.0}, "kV"), ({"ma": 3.0}, "mA"),
                             ({"mtorr": 5.0}, "mTorr"), ({"mtorr": None}, "mTorr")):
            write(self.h2, steady(0, seconds=210, **change))
            r = self.verdict()
            self.assertNotEqual(r["verdict"], "MEASURED", change)
            self.assertTrue(any(unit in m for m in r["missing"]), r["missing"])

    def test_equal_means_from_an_unsteady_run_are_not_a_match(self):
        swing = steady(3, kv=20.0, seconds=30) + steady(3, kv=40.0, seconds=30)
        write(self.d2, [dict(rec, t=i * 100, n_tot=i * 3 // 10)
                        for i, rec in enumerate(swing * 4)])
        write(self.h2, steady(0, kv=30.0, seconds=250))
        r = self.verdict()
        self.assertNotEqual(r["verdict"], "MEASURED")
        self.assertTrue(any("not steady" in m for m in r["missing"]), r["missing"])

    def test_report_prints_both_points(self):
        write(self.h2, steady(0, kv=30.0, seconds=210))
        text, _ = report.markdown([(self.d2, "d2"), (self.h2, "h2")], min_kv=28)
        self.assertIn("Signal mean: 35.0 kV, 9.0 mA, 10.0 mTorr.", text)
        self.assertIn("Control mean: 30.0 kV", text)
        self.assertIn("at 28 kV or above", text)

    def test_hand_label_must_agree_with_the_log(self):
        write(self.h2, [{"meta": {"gas": "h2"}}] + steady(0, seconds=10))
        analysis.check_label(self.h2, "h2")
        with self.assertRaises(ValueError):
            analysis.check_label(self.h2, "d2")


class AgainstSimulator(unittest.TestCase):
    """The whole chain: controller, plant, telemetry, verdict."""

    @classmethod
    def setUpClass(cls):
        common.build_sim()
        cls.tmp = tempfile.TemporaryDirectory()
        t = cls.tmp.name
        cls.d2 = common.fusion_run(t, "d2", seed=1)
        cls.h2 = common.fusion_run(t, "h2", h2=True, hv_seconds=160, seed=2)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_measured_needs_the_control(self):
        alone = analysis.analyse([(self.d2, "d2")])
        self.assertEqual(alone["verdict"], "CANDIDATE", alone)
        self.assertIn("no hydrogen control run", alone["missing"])
        both = analysis.analyse([(self.d2, "d2"), (self.h2, "h2")])
        self.assertEqual(both["verdict"], "MEASURED", both)
        self.assertGreater(both["sigma_vs_background"], 5)
        self.assertGreater(both["live_s"]["signal"], 90)

    def test_no_neutrons_no_claim(self):
        r = analysis.analyse([(self.h2, "d2"), (self.h2, "h2")])
        self.assertEqual(r["verdict"], "NOT_DETECTED", r)

    def test_interference_on_the_control_blocks_the_claim(self):
        r = analysis.analyse([(self.d2, "d2"), (self.d2, "h2")])
        self.assertNotEqual(r["verdict"], "MEASURED")
        self.assertTrue(any("interference" in m for m in r["missing"]), r["missing"])

    def test_report_and_fault_listing(self):
        bad = common.fusion_run(self.tmp.name, "open", hv_seconds=80,
                                faults=[(450, "!interlock_open 1")])
        text, _ = report.markdown([(bad, "d2")])
        self.assertIn("FAULT `interlock`", text)
        self.assertIn("Verdict:", text)

    def test_png(self):
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            self.skipTest("no matplotlib")
        out = os.path.join(self.tmp.name, "run.png")
        report.png([(self.d2, "d2"), (self.h2, "h2")], out)
        self.assertGreater(os.path.getsize(out), 10000)


if __name__ == "__main__":
    unittest.main()
