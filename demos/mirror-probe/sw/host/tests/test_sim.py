"""The host against the desktop sim, through an exec: link."""

import contextlib
import io
import os
import tempfile
import unittest

from mirror_host import cli, field, link, profile
from tests import common


def sim_spec(extra=""):
    return "exec:%s --speed 40 --seed 5 %s" % (common.SIM, extra)


class AgainstSim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        common.build_sim()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_board_selftest_and_sweep(self):
        b = link.Board(link.open_link(sim_spec()))
        try:
            res = b.prepare()
            self.assertTrue(res["pass"])
            sw = b.sweep(140.0)
        finally:
            b.stop()
            b.link.close()
        self.assertEqual(len(sw["v"]), len(sw["i_a"]))
        self.assertGreater(len(sw["v"]), 100)
        self.assertEqual(sw["z_mm"], 140.0)

    def test_probe_waits_at_the_park_voltage(self):
        b = link.Board(link.open_link(sim_spec()))
        try:
            b.prepare(park=-20.0)
            b.wait(lambda: abs((b.status or {}).get("vdrv", 0.0) + 20.0) < 1.0, 5.0,
                   "the driver at the park voltage")
            self.assertAlmostEqual(b.status["vdrv"], -20.0, delta=1.0)
            with self.assertRaises(link.BoardError):
                b.request({"cmd": "set", "park": 5})
        finally:
            b.stop()
            b.link.close()

    def test_whole_scan_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "scan.jsonl")
            code, out, err = self.run_cli(
                "scan", sim_spec(), "none", "--pressure", "8", "--current", "2",
                "--magnets", "on", "--positions", "0,60,140,240", "--yes", "--out", log)
            self.assertEqual(code, 0, err + out)
            meta, sweeps = profile.read_log(log)
            self.assertEqual([s["z_mm"] for s in sweeps], [0, 60, 140, 240])
            s140 = sweeps[2]
            self.assertEqual(len(s140["rng"]), len(s140["v"]))
            self.assertEqual(s140["p_pa"], 8.0)
            self.assertFalse(s140["v_nominal"])
            # the fine sweep stops a few volts past V_p, not at +20 V
            self.assertLess(max(s140["v"]), 19.0)
            self.assertGreater(max(s140["v"]), 2.0)
            # the same name twice is refused rather than overwritten
            code, out, err = self.run_cli(
                "scan", sim_spec(), "none", "--pressure", "8", "--current", "2",
                "--magnets", "on", "--positions", "140", "--yes", "--out", log)
            self.assertEqual(code, 1)
            self.assertIn("exists", err)
            rows = {r["z_mm"]: r for r in profile.build_profile(sweeps, "ar")["on"]}
            self.assertIsNone(rows[0]["te_ev"])
            # the sim default plasma at mid-plane: Te 4.4 eV, n 1e16
            self.assertAlmostEqual(rows[140]["te_ev"], 4.4, delta=0.5)
            self.assertAlmostEqual(rows[140]["n_m3"], 1.0e16, delta=0.3e16)
            code, out, err = self.run_cli("report", log)
            self.assertEqual(code, 0, err)
            self.assertIn("Magnets on", out)
            code, out, err = self.run_cli("plot", log, "--iv")
            self.assertEqual(code, 0, err)
            self.assertTrue(os.path.exists(log[:-6] + "-profile.svg"))

    def test_scan_with_glow_ctl_sim(self):
        glow_sim = os.path.join(cli.GLOW_HOST_DIR, "..", "sim", "build-host", "glow_sim")
        if not (os.path.isdir(cli.GLOW_HOST_DIR) and os.path.exists(glow_sim)):
            self.skipTest("the glow-paschen sim is not built")
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "scan.jsonl")
            code, out, err = self.run_cli(
                "scan", sim_spec(), "exec:%s --speed 10 --polarity -1" % glow_sim, "--pressure", "20",
                "--current", "2", "--magnets", "on", "--positions", "140,240", "--yes",
                "--out", log)
            self.assertEqual(code, 0, err + out)
            sweeps = profile.read_log(log)[1]
            self.assertEqual(len(sweeps), 2)
            # the pressure glow-ctl measured is logged (the fill window is
            # +20 %, and the chamber leaks up a little during the glow)
            self.assertLess(abs(sweeps[0]["p_pa"] - 20.0), 4.5)
            self.assertIn("glow off", out)

    def test_scan_rejects_positions_beyond_travel(self):
        code, out, err = self.run_cli("scan", sim_spec(), "none", "--pressure", "8",
                                      "--current", "2", "--magnets", "on",
                                      "--positions", "290", "--yes", "--out", "x.jsonl")
        self.assertEqual(code, 1)
        self.assertIn("travel", err)

    def test_scan_needs_magnets_stated(self):
        with self.assertRaises(SystemExit):
            self.run_cli("scan", sim_spec(), "none", "--pressure", "8", "--current", "2",
                         "--yes", "--out", "x.jsonl")

    def test_yes_only_with_sim_links(self):
        code, out, err = self.run_cli("scan", "/dev/ttyACM0", "none", "--pressure", "8",
                                      "--current", "2", "--magnets", "on", "--yes",
                                      "--out", "x.jsonl")
        self.assertEqual(code, 1)
        self.assertIn("only for the sim", err)

    def test_bad_inputs_refused(self):
        for extra in (["--pressure", "0", "--current", "2"],
                      ["--pressure", "8", "--current", "2", "--runs", "0"],
                      ["--pressure", "8", "--current", "2", "--park", "5"]):
            code, out, err = self.run_cli("scan", sim_spec(), "none", "--magnets", "off",
                                          "--yes", "--out", "x.jsonl", *extra)
            self.assertEqual(code, 1, extra)
        code, out, err = self.run_cli("sweep", sim_spec(), "--at", "300", "--magnets", "on")
        self.assertEqual(code, 1)
        self.assertIn("travel", err)

    def test_sweep_magnets_off(self):
        code, out, err = self.run_cli("sweep", sim_spec(), "--at", "140", "--magnets", "off")
        self.assertIn(code, (0, 2), err + out)
        self.assertIn("z = 140 mm", out)

    def test_missing_glow_host_is_a_clear_error(self):
        saved = cli.GLOW_HOST_DIR
        cli.GLOW_HOST_DIR = "/nonexistent/glow"
        try:
            import sys
            for m in [m for m in sys.modules if m.startswith("glow_host")]:
                if not hasattr(sys.modules[m], "__file__") or saved in (sys.modules[m].__file__ or ""):
                    del sys.modules[m]
            try:
                cli.GlowHold("tcp:127.0.0.1:1", "ar", 3.0, 2.0)
            except SystemExit as e:
                self.assertIn("glow_host", str(e))
            except Exception as e:      # glow_host is found elsewhere on the path: fine
                self.skipTest("glow_host importable: %r" % e)
        finally:
            cli.GLOW_HOST_DIR = saved


if __name__ == "__main__":
    unittest.main()
