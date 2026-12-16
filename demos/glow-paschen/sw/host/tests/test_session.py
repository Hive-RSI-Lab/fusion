import os
import tempfile
import unittest

from glow_host import cli, link
from glow_host.log import RunLog
from . import common


def setUpModule():
    common.build_sim()


class ParseTests(unittest.TestCase):
    def test_accepts(self):
        p = cli.parse_command
        self.assertEqual(p("arm"), ("send", {"cmd": "arm"}))
        self.assertEqual(p("shot vstart=100 rate=20")[1],
                         {"cmd": "shot", "vstart": 100, "rate": 20})
        self.assertEqual(p("series 3 rate=25")[1]["n"], 3)
        self.assertEqual(p("fill 40 ms=50")[1], {"cmd": "fill", "pa": 40, "ms": 50})
        self.assertEqual(p("set gas ar")[1], {"cmd": "set", "gas": "ar"})
        self.assertEqual(p("set polarity -1")[1], {"cmd": "set", "polarity": -1})
        self.assertEqual(p("polarity 1")[1], {"cmd": "set", "polarity": 1})
        self.assertEqual(p("decay 500")[1]["v"], 500)
        self.assertEqual(p("")[0], "none")
        self.assertEqual(p("!p 30")[0], "raw")

    def test_rejects(self):
        for bad in ("shot vmax=5000", "shot rate=500", "fill 9000", "fill 40 ms=900",
                    "set gas neon", "set polarity 2", "series 0", "series x",
                    "glow s=0", "bogus", "decay 5000", "arm now", "shot vstart"):
            with self.assertRaises(ValueError, msg=bad):
                cli.parse_command(bad)


class FakeLink:
    def __init__(self):
        self.sent, self.queue = [], []

    def read(self, timeout=0):
        q, self.queue = self.queue, []
        return q

    def send(self, line):
        self.sent.append(line)

    def close(self):
        pass


class PingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = FakeLink()
        self.s = cli.Session(self.fake, RunLog(os.path.join(self.tmp.name, "l.jsonl")), out=lambda x: None)

    def tearDown(self):
        self.s.log.close()
        self.tmp.cleanup()

    def rec(self, t):
        return '{"t":%d,"state":"SAFE","fault":"none","test":"none"}' % t

    def test_ping_follows_board_time(self):
        self.fake.queue = [self.rec(1000)]
        self.s.step(0)
        self.assertEqual(self.fake.sent.count('{"cmd":"ping"}'), 1)
        self.fake.queue = [self.rec(1100)]
        self.s.step(0)
        self.assertEqual(self.fake.sent.count('{"cmd":"ping"}'), 1)
        self.fake.queue = [self.rec(1500)]
        self.s.step(0)
        self.assertEqual(self.fake.sent.count('{"cmd":"ping"}'), 2)

    def test_no_ping_on_stale_records(self):
        self.fake.queue = [self.rec(1000)]
        self.s.step(0)
        self.s.last_record_at -= 10
        n = len(self.fake.sent)
        self.s.step(0)
        self.assertEqual(len(self.fake.sent), n)

    def test_refused_reply(self):
        self.fake.queue = [self.rec(1000)]
        self.s.step(0)
        self.fake.queue = ['{"reply":"arm","ok":false,"err":"nope"}']
        self.s.send({"cmd": "arm"})
        with self.assertRaises(cli.CommandRefused):
            self.s.request({"cmd": "arm"}, board_s=0.0)

    def test_close_disarms_only_when_energised(self):
        self.fake.queue = [self.rec(1000)]
        self.s.step(0)
        self.assertFalse(self.s.energised())
        self.s.last["state"] = "ARMED"
        self.assertTrue(self.s.energised())
        self.s.last["state"] = "TRIP"
        self.assertFalse(self.s.energised())

    def test_link_buffer(self):
        class Raw(link.Link):
            def __init__(self):
                super().__init__()
                self.chunks = [b'{"a":1}\r\n{"b"', b':2}\n']

            def _recv(self, timeout):
                return self.chunks.pop(0) if self.chunks else b""

        r = Raw()
        self.assertEqual(r.read(), ['{"a":1}'])
        self.assertEqual(r.read(), ['{"b":2}'])


class ScriptTests(unittest.TestCase):
    def test_arm_and_disarm(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = common.run_script(tmp, "arm", [(1, '{"cmd":"arm"}'), (5, '{"cmd":"disarm"}')], 8)
            ls = common.lines(out)
            states = [r["state"] for r in ls if "state" in r]
            self.assertIn("ARMED", states)
            self.assertEqual(states[-1], "SAFE")

    def test_polarity_refused_outside_safe(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = common.run_script(tmp, "pol", [
                (0.2, '{"cmd":"set","polarity":-1}'),
                (1, '{"cmd":"arm"}'),
                (5, '{"cmd":"set","polarity":1}'),
                (5.5, '{"cmd":"status"}')], 7)
            ls = common.lines(out)
            reps = [r for r in ls if r.get("reply") == "set"]
            self.assertTrue(reps[0]["ok"])
            self.assertFalse(reps[1]["ok"])
            self.assertIn("polarity can only be set while SAFE", reps[1]["err"])
            cfgs = [r for r in ls if r.get("cfg")]
            self.assertEqual(cfgs[-1]["polarity"], -1)

    def test_polarity_rejects_other_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = common.run_script(tmp, "pol2", [(0.5, '{"cmd":"set","polarity":2}')], 2)
            reps = [r for r in common.lines(out) if r.get("reply") == "set"]
            self.assertFalse(reps[0]["ok"])

    def test_div_open_trips(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = common.run_script(tmp, "div", [
                (0, "!p 10"), (0.5, '{"cmd":"arm"}'),
                (3, '{"cmd":"shot","vstart":300,"rate":20,"vmax":900}'),
                (5, "!div_open 1")], 7)
            recs = [r for r in common.lines(out) if "state" in r]
            self.assertEqual(recs[-1]["state"], "TRIP")
            self.assertEqual(recs[-1]["fault"], "div_open")
            self.assertEqual(recs[-1]["drops"], 0)

    def test_calibration_refused_when_armed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = common.run_script(tmp, "cal", [
                (0.2, '{"cmd":"set","ballast":204000}'),
                (1, '{"cmd":"arm"}'),
                (5, '{"cmd":"set","div_out":2001}')], 7)
            reps = [r for r in common.lines(out) if r.get("reply") == "set"]
            self.assertTrue(reps[0]["ok"])
            self.assertFalse(reps[1]["ok"])
            self.assertIn("calibration can only be set while SAFE", reps[1]["err"])

    def test_decay_through_the_sim_gives_the_plant_capacitance(self):
        from glow_host import analysis
        with tempfile.TemporaryDirectory() as tmp:
            out = common.run_script(tmp, "decay", [
                (0, "!p 10"), (0.5, '{"cmd":"arm"}'),
                (3, '{"cmd":"decay","v":500,"rate":100}')], 25)
            entries = [("burst", o) for o in common.lines(out) if "b" in o]
            d = analysis.fit_decay(entries)
            self.assertIsNotNone(d)
            self.assertLess(abs(d["c_nf"] / 230.0 - 1), 0.05, d)


if __name__ == "__main__":
    unittest.main()
