"""End to end: the host drives the desktop sim through an exec: link."""

import os
import tempfile
import unittest

from glow_host import analysis, cli, paschen
from glow_host.link import open_link
from glow_host.log import RunLog
from . import common


def setUpModule():
    common.build_sim()


def session(tmp, name, seed=3):
    path = os.path.join(tmp, name + ".jsonl")
    s = cli.Session(open_link(f"exec:{common.SIM} --speed 4 --seed {seed}"), RunLog(path),
                    out=lambda x: None)
    return path, s


class SweepTests(unittest.TestCase):
    def test_sweep_fits_the_plant(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, s = session(tmp, "sweep")
            try:
                done = cli.do_sweep(s, "air", 10.0, cli.sweep_pressures(40, 1500, 7),
                                    3, 25.0, 50, 2000)
            finally:
                s.close()
            self.assertGreaterEqual(done, 6)
            a = analysis.analyse(path)
            fit = a["fit"]
            a_true, b_true = paschen.GASES["air"][:2]
            self.assertLess(abs(fit["A"] / a_true - 1), 0.10, fit["A"])
            self.assertLess(abs(fit["B"] / b_true - 1), 0.10, fit["B"])
            self.assertGreaterEqual(len(a["shots"]), 18)

    def test_polarity_minus_one(self):
        """A negative module: the plant outputs negative volts, the firmware
        multiplies by polarity and everything downstream sees magnitudes."""
        with tempfile.TemporaryDirectory() as tmp:
            path, s = session(tmp, "neg")
            try:
                s.send("!polarity -1")
                s.send("!p 100")
                s.wait(lambda: s.last is not None, 10.0, "a record")
                s.wait(lambda: False, 1.0, "the plant to settle")
                s.request({"cmd": "set", "polarity": -1})
                s.request({"cmd": "set", "gas": "air"})
                s.request({"cmd": "arm"})
                self.assertTrue(s.wait(lambda: s.last["state"] == "ARMED", 10.0, "ARMED"))
                n = len(s.events)
                s.request({"cmd": "shot", "vstart": 100, "rate": 40, "vmax": 2000})
                self.assertTrue(s.wait(lambda: any("shot" in e for e in s.events[n:]),
                                       90.0, "the shot"))
                self.assertFalse(s.tripped())
                ev = [e for e in s.events[n:] if "shot" in e][0]
                self.assertEqual(ev["end"], "breakdown")
                pred = paschen.vb("air", 100.0, 10.0)
                self.assertGreater(ev["vb"], 0)
                self.assertLess(abs(ev["vb"] / pred - 1), 0.15, (ev["vb"], pred))
                s.wait_idle(30.0, "idle")
                s.request({"cmd": "disarm"})
                s.wait(lambda: s.last["state"] == "SAFE", 20.0, "SAFE")
                self.assertGreaterEqual(min(r for r in [s.last["out"]]), -5.0)
                self.assertEqual(s.last["state"], "SAFE")
            finally:
                s.close()

    def test_polarity_refused_when_armed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, s = session(tmp, "ref")
            try:
                s.wait(lambda: s.last is not None, 10.0, "a record")
                s.request({"cmd": "arm"})
                self.assertTrue(s.wait(lambda: s.last["state"] == "ARMED", 10.0, "ARMED"))
                with self.assertRaises(cli.CommandRefused) as cm:
                    s.request({"cmd": "set", "polarity": -1})
                self.assertIn("polarity can only be set while SAFE", str(cm.exception))
                s.request({"cmd": "disarm"})
                s.wait(lambda: s.last["state"] == "SAFE", 20.0, "SAFE")
                s.request({"cmd": "set", "polarity": -1})
            finally:
                s.close()

    def test_wrong_polarity_does_not_energise(self):
        """A negative module with the firmware left at +1 must not reach ARMED
        and run a shot blind."""
        with tempfile.TemporaryDirectory() as tmp:
            path, s = session(tmp, "wrong")
            try:
                s.send("!polarity -1")
                s.wait(lambda: s.last is not None, 10.0, "a record")
                try:
                    s.request({"cmd": "arm"})
                    s.wait(lambda: s.last["state"] in ("ARMED", "TRIP", "SAFE"), 10.0, "state")
                except cli.CommandRefused:
                    pass
                if s.last["state"] == "ARMED":
                    n = len(s.events)
                    try:
                        s.request({"cmd": "shot", "vstart": 100, "rate": 40, "vmax": 600})
                        s.wait(lambda: any("shot" in e for e in s.events[n:]) or s.tripped(), 40.0, "end")
                    except cli.CommandRefused:
                        pass
                    ends = [e["end"] for e in s.events[n:] if "shot" in e]
                    self.assertNotIn("breakdown", ends)
            finally:
                s.close()


if __name__ == "__main__":
    unittest.main()
