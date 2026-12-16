"""Host-side checks that need no sim: the glow must be safe before the
operator is told to touch the probe, and the fit flags."""
import unittest

from mirror_host import cli, langmuir
from mirror_host.link import BoardError
from tests.common import synth_iv


class FakeSession:
    def __init__(self, state, out):
        self.last = {"state": state, "out": out, "test": "none"}
        self.sent = []

    def send(self, msg):
        self.sent.append(msg)

    def request(self, msg, *a):
        self.sent.append(msg)

    def wait(self, cond, timeout, what):
        return cond()


def hold(session):
    g = cli.GlowHold.__new__(cli.GlowHold)
    g.session = session
    return g


class GlowOff(unittest.TestCase):
    def test_safe_and_low_returns_the_output(self):
        self.assertEqual(hold(FakeSession("SAFE", -3.0)).off(), -3.0)

    def test_output_still_high_raises(self):
        with self.assertRaises(BoardError) as e:
            hold(FakeSession("SAFE", -400.0)).off()
        self.assertIn("-400", str(e.exception))
        self.assertIn("do not touch", str(e.exception))

    def test_not_safe_raises(self):
        with self.assertRaises(BoardError):
            hold(FakeSession("ARMED", -10.0)).off()


class Flags(unittest.TestCase):
    def test_draws_glow_flag(self):
        v, i = synth_iv(1e16, 3.0, 5.0, noise_a=0.3e-6)
        f = langmuir.analyse(v, i, "ar")
        cli._electron_flag(f, i, current_ma=max(i) * 1e3 / 0.05)   # tip takes 5 %
        self.assertNotIn("draws_glow", f.flags)
        cli._electron_flag(f, i, current_ma=max(i) * 1e3 / 0.5)    # tip takes 50 %
        self.assertIn("draws_glow", f.flags)

    def test_clean_sweep_has_no_density_flags(self):
        v, i = synth_iv(1e16, 3.0, 5.0, noise_a=0.3e-6)
        f = langmuir.analyse(v, i, "ar")
        self.assertNotIn("n_disagree", f.flags)
        self.assertNotIn("ion_window", f.flags)


if __name__ == "__main__":
    unittest.main()


class FakeGcli:
    """glow_host's fill_to and true_pa over a chamber whose pressure the test sets."""
    def __init__(self, p0, add):
        self.p, self.add = p0, add

    def true_pa(self, s, gas):
        return self.p

    def fill_to(self, s, gas, target, ms, gap):
        self.p += self.add
        return self.p


def filling_hold(gcli, target=8.0):
    g = cli.GlowHold.__new__(cli.GlowHold)
    g.session = FakeSession("ARMED", 0.0)
    g.session.tripped = lambda: False
    g.gcli, g.gas, g.pa, g.ma = gcli, "ar", target, 2.0
    g.ar_pa, g.p_last, g.p_base, g.ar_frac, g.p_before = 0.0, None, None, None, None
    g.purged = False
    return g


class Refill(unittest.TestCase):
    def test_argon_fraction_counts_base_and_leak_as_air(self):
        gc = FakeGcli(3.0, 5.0)
        g = filling_hold(gc)
        g.session.wait = lambda cond, t, what: True
        g._on(1.0)                              # 3 Pa base + 5 Pa argon
        self.assertAlmostEqual(g.ar_frac, 5 / 8)
        gc.p, gc.add = 8.5, 0.0                 # the leak adds 0.5 Pa of air
        g._on(1.0)
        self.assertAlmostEqual(g.ar_frac, 5 / 8.5)
        gc.p, gc.add = 4.25, 4.25               # pumped to half, refilled
        g._on(1.0)
        self.assertAlmostEqual(g.ar_frac, (2.5 + 4.25) / 8.5)
        self.assertEqual(g.p_base, 3.0)

    def test_after_a_purge_the_base_gas_is_argon(self):
        g = filling_hold(FakeGcli(3.0, 5.0))
        g.purged = True
        g.session.wait = lambda cond, t, what: True
        g._on(1.0)
        self.assertAlmostEqual(g.ar_frac, 1.0)

    def test_over_window_raises_pressure_high(self):
        g = filling_hold(FakeGcli(3.0, 7.0))
        with self.assertRaises(cli.PressureHigh):
            g._on(1.0)

    def test_scan_asks_for_a_pump_down_and_carries_on(self):
        calls, asked, recs = [], [], []

        class Glow:
            ar_frac, p_pa, p_before, p_base = 0.9, 8.0, 3.0, 3.0
            step = None

            def on(self):
                calls.append("on")
                if calls.count("on") == 1:
                    raise cli.PressureHigh("pressure 9.9 Pa is more than 20 % above 8 Pa")

            def off(self):
                calls.append("off")
                return 0.0

        class Log:
            def sweep(self, rec):
                recs.append(rec)

        class B:
            side = None

        v, i = synth_iv(1e16, 3.0, 5.0, noise_a=0.3e-6)
        real = cli.sweep_to_vp
        cli.sweep_to_vp = lambda *a: {"z_mm": 140, "t": 0, "runs": 1, "v": list(v), "i_a": list(i)}
        try:
            cli.run_scan(B(), [140], "on", "ar", Log(), Glow(),
                         ask=lambda stage, z: asked.append(stage), out=lambda *a: None)
        finally:
            cli.sweep_to_vp = real
        self.assertEqual(asked, ["move", "pump"])
        self.assertEqual(calls, ["on", "off", "on", "off"])
        self.assertEqual(recs[0]["ar_frac_min"], 0.9)

    def test_without_an_operator_over_pressure_stops_the_scan(self):
        class Glow:
            def on(self):
                raise cli.PressureHigh("high")

            def off(self):
                return 0.0

        with self.assertRaises(cli.PressureHigh):
            cli.run_scan(object(), [140], "on", "ar", None, Glow(), ask=None, out=lambda *a: None)
