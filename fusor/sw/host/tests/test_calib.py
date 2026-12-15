import contextlib
import io
import json
import math
import os
import tempfile
import unittest

from fusor_host import calib, cli

from . import common


class Bubble(unittest.TestCase):
    def test_worked_example(self):
        # 20 bubbles at 2 bubbles/uSv = 10 uSv; fluence = 1e7 pSv / 413 pSv cm2
        r = calib.bubble_source_rate(20, 2.0, 20.0, 600)
        fluence = 1e7 / 413.0
        self.assertAlmostEqual(r["fluence_cm2"], fluence)
        self.assertAlmostEqual(r["source_n_per_s"], fluence * 4 * math.pi * 400 / 600)
        self.assertAlmostEqual(r["source_n_per_s_err"] / r["source_n_per_s"],
                               math.sqrt(1 / 20 + 0.04))

    def test_nothing_seen_gives_only_an_upper_limit(self):
        self.assertAlmostEqual(calib.poisson_upper(0), 3.0, delta=0.01)
        self.assertAlmostEqual(calib.poisson_upper(3), 7.75, delta=0.01)
        r = calib.bubble_source_rate(0, 2.0, 20.0, 600)
        self.assertIsNone(r["source_n_per_s"])
        three = calib.bubble_source_rate(3, 2.0, 20.0, 600)["source_n_per_s"]
        self.assertAlmostEqual(r["upper_limit_n_per_s"], three, delta=0.01 * three)
        self.assertIsNone(calib.bubble_source_rate(2, 2.0, 20.0, 600,
                                                   background_bubbles=2)["source_n_per_s"])

    def test_background_bubbles_are_subtracted(self):
        r = calib.bubble_source_rate(25, 2.0, 20.0, 600, background_bubbles=5)
        plain = calib.bubble_source_rate(20, 2.0, 20.0, 600)
        self.assertAlmostEqual(r["source_n_per_s"], plain["source_n_per_s"])
        self.assertGreater(r["source_n_per_s_err"], plain["source_n_per_s_err"])

    def test_bad_input(self):
        for args in ((-1, 2, 20, 600), (5, 0, 20, 600), (5, 2, 0, 600), (5, 2, 20, 0)):
            with self.assertRaises(ValueError):
                calib.bubble_source_rate(*args)


class He3(unittest.TestCase):
    def test_efficiency_round_trip(self):
        e = calib.efficiency(2.0, 0.1, 1e5, 2e4)
        self.assertAlmostEqual(e["efficiency"], 2e-5)
        s = calib.source_rate(2.0, 0.1, e["efficiency"], e["efficiency_err"])
        self.assertAlmostEqual(s["source_n_per_s"], 1e5)
        self.assertGreater(s["source_n_per_s_err"], 2e4)

    def test_useless_efficiency_is_refused(self):
        with self.assertRaises(ValueError):
            calib.efficiency(2.0, 0.1, 1e5, 8e4)

    def test_dead_time(self):
        self.assertAlmostEqual(calib.dead_time_correct(1000, 1e-4), 1000 / 0.9)
        with self.assertRaises(ValueError):
            calib.dead_time_correct(1e4, 1e-4)

    def test_plateau(self):
        scan = [(800, 5, 60), (900, 200, 60), (1000, 560, 60), (1100, 600, 60),
                (1200, 606, 60), (1300, 612, 60), (1400, 620, 60), (1500, 900, 60)]
        r = calib.plateau(scan)
        self.assertEqual((r["from_v"], r["to_v"]), (1000, 1400))
        self.assertTrue(1100 < r["operate_v"] < 1200)
        self.assertIsNone(calib.plateau([(v, v, 60) for v in range(100, 900, 100)]))


class Cli(unittest.TestCase):
    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cli.main(list(argv))
        return code, out.getvalue()

    def write_runs(self, folder, control=True):
        """Background then a D2 run in one log, the H2 control in another."""
        d2, h2 = (os.path.join(folder, n) for n in ("run.jsonl", "h2.jsonl"))
        point = {"ma": 9.0, "p2": 10.0}
        with open(d2, "w") as f:
            n = 0
            for i in range(3100):
                f.write(json.dumps(common.record(i * 100, n_tot=n)) + "\n")
            for i in range(3100, 4300):
                n += i % 3 == 0
                f.write(json.dumps(common.record(i * 100, "RUN", n, True, 35.0, **point)) + "\n")
        with open(h2, "w") as f:
            for i in range(1300):
                f.write(json.dumps(common.record(i * 100, "RUN", 0, True, 35.0, **point)) + "\n")
        return [d2, h2 + ":h2"] if control else [d2]

    def bubble(self, book, log, seconds="118"):
        code, out = self.run_cli("bubble", "--bubbles", "20", "--sensitivity", "2",
                                 "--distance-cm", "20", "--seconds", seconds,
                                 "--run-log", log, "--calib", book)
        self.assertEqual(code, 0, out)

    def test_bubble_then_efficiency_then_report(self):
        with tempfile.TemporaryDirectory() as t:
            book = os.path.join(t, "cal.jsonl")
            logs = self.write_runs(t)
            self.bubble(book, logs[0])
            code, out = self.run_cli("calib", "efficiency", "--run-log", *logs,
                                     "--calib", book)
            self.assertEqual(code, 0, out)
            eff = calib.latest(book, "efficiency")
            self.assertAlmostEqual(eff["net_cps"], 3.33, delta=0.1)
            code, out = self.run_cli("report", logs[0] + ":d2", "--calib", book)
            self.assertEqual(code, 0, out)
            self.assertIn("Source rate with the calibration", out)
            self.assertIn("not a measured yield", out)

    def test_efficiency_refuses_what_does_not_fit(self):
        with tempfile.TemporaryDirectory() as t:
            book = os.path.join(t, "cal.jsonl")
            logs = self.write_runs(t)

            def refused(words, *args):
                with self.assertRaises(SystemExit) as e:
                    self.run_cli("calib", "efficiency", "--calib", book, *args)
                self.assertIn(words, str(e.exception))

            self.bubble(book, logs[0])
            refused("no hydrogen control run", "--run-log", logs[0])
            self.bubble(book, "another.jsonl")
            refused("not exposed beside", "--run-log", *logs)
            self.bubble(book, logs[0], seconds="600")
            refused("same stretch", "--run-log", *logs)
            self.assertIsNone(calib.latest(book, "efficiency"))

    def test_same_log_twice_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            log = self.write_runs(t, control=False)[0]
            code, out = self.run_cli("report", log + ":d2", log + ":h2")
            self.assertEqual(code, 1)
            self.assertIn("given twice", out)

    def test_errors_are_messages(self):
        code, out = self.run_cli("report", "/nonexistent/x.jsonl")
        self.assertEqual(code, 1)
        self.assertIn("error:", out)


if __name__ == "__main__":
    unittest.main()
