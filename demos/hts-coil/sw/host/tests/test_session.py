"""The operator side: typed commands, the ping rule, quitting, report, export."""

import json
import os
import tempfile
import time
import unittest
from unittest import mock

from hts_host import analysis, cli, coil
from hts_host.link import open_link
from hts_host.log import RunLog, export_csv, read_log

from . import common

VC = coil.ic_criterion_v(coil.Coil()) * 1e6


class TestParse(unittest.TestCase):
    def send(self, text):
        kind, value = cli.parse_command(text)
        self.assertEqual(kind, "send", text)
        return value

    def test_plain(self):
        for c in ("arm", "disarm", "stop", "trip", "reset", "status"):
            self.assertEqual(self.send(c), {"cmd": c})
        self.assertEqual(self.send("  ARM  "), {"cmd": "arm"})

    def test_numbers(self):
        self.assertEqual(self.send("set 12.5"), {"cmd": "set", "a": 12.5})
        self.assertEqual(self.send("ramp 20"), {"cmd": "ramp", "a": 20})
        self.assertEqual(self.send("ramp 20 5"), {"cmd": "ramp", "a": 20, "aps": 5})
        self.assertEqual(self.send("staircase 2 34"),
                         {"cmd": "staircase", "step": 2, "a": 34})
        self.assertEqual(self.send("staircase 2 34 3000"),
                         {"cmd": "staircase", "step": 2, "a": 34, "ms": 3000})
        self.assertEqual(self.send("step 15 500"), {"cmd": "step", "a": 15, "ms": 500})
        self.assertEqual(self.send("heater 200"), {"cmd": "heater", "ms": 200})

    def test_cal(self):
        self.assertEqual(self.send("cal"), {"cmd": "cal"})
        self.assertEqual(self.send("cal tau 157"), {"cmd": "cal", "tau_ms": 157})
        self.assertEqual(self.send("cal l 124 K 1.9"),
                         {"cmd": "cal", "l_uh": 124, "k": 1.9})

    def test_other_kinds(self):
        self.assertEqual(cli.parse_command(""), ("none", None))
        self.assertEqual(cli.parse_command("quit"), ("quit", None))
        self.assertEqual(cli.parse_command("?"), ("help", None))
        self.assertEqual(cli.parse_command("!ni 1"), ("raw", "!ni 1"))
        self.assertEqual(cli.parse_command("note 77 K, new joint"),
                         ("meta", {"note": "77 K, new joint"}))

    def test_slips(self):
        for text, said in (("ramp 200", "out of range"), ("ramp 20 50", "out of range"),
                           ("ramp x", "not a number"), ("heater 5000", "out of range"),
                           ("staircase 2 30 50", "out of range"), ("cal tau", "pairs"),
                           ("cal q 3", "cal knows"), ("cal tau x", "not a number"),
                           ("arm now", "not a command"), ("launch", "not a command"),
                           ("set", "not a command")):
            with self.assertRaises(ValueError, msg=text) as e:
                cli.parse_command(text)
            self.assertIn(said, str(e.exception), text)


class FakeLink:
    def __init__(self):
        self.inbox, self.sent, self.closed = [], [], False

    def read(self, timeout=0.1):
        out, self.inbox = self.inbox, []
        return out

    def send(self, line):
        self.sent.append(line)

    def close(self):
        self.closed = True


def record(t, state="ARMED", i=0.0, i_set=0.0, test="none", end="none", fault="none"):
    return json.dumps({"t": t, "state": state, "i": i, "i_set": i_set, "test": test,
                       "end": end, "fault": fault})


class TestSession(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.link, self.said, self.clock = FakeLink(), [], [100.0]
        self.s = cli.Session(self.link, RunLog(os.path.join(self.tmp.name, "r.jsonl")),
                             out=self.said.append)
        p = mock.patch.object(cli.time, "monotonic", lambda: self.clock[0])
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        if not self.link.closed:
            self.s.close(wait_s=0)
        self.tmp.cleanup()

    def tick(self, dt, *lines):
        self.clock[0] += dt
        self.link.inbox += list(lines)
        self.s.step()

    def pings(self):
        return sum(1 for x in self.link.sent if x == '{"cmd":"ping"}')

    def test_no_ping_before_records(self):
        for _ in range(5):
            self.tick(1.0)
        self.assertEqual(self.pings(), 0)
        self.assertFalse(any("NO RECORDS" in x for x in self.said))

    def test_pings_only_while_fresh(self):
        for k in range(5):
            self.tick(1.0, record(k * 1000))
        self.assertEqual(self.pings(), 5)
        for _ in range(5):
            self.tick(1.0)
        self.assertEqual(self.pings(), 6)      # 1 s after the last record, then none
        self.assertEqual(sum("NO RECORDS" in x for x in self.said), 1)
        self.tick(1.0, record(9000))
        self.assertEqual(self.pings(), 7)

    def test_pings_not_logged(self):
        self.tick(1.0, record(0))
        self.s.command("arm")
        self.s.close(wait_s=0)
        with open(self.s.log.path) as f:
            tx = [json.loads(l)["tx"] for l in f if '"tx"' in l]
        self.assertEqual(tx, ['{"cmd":"arm"}'])

    def test_test_end_said(self):
        self.tick(0.1, record(0, test="stair"))
        self.tick(0.1, record(100, test="none", end="v_crit"))
        self.tick(0.1, record(200, test="step"))
        self.tick(0.1, record(300, test="none", end="v_crit"))
        self.assertEqual([x for x in self.said if x.startswith("test ended")],
                         ["test ended: v_crit"] * 2)

    def test_replies_and_slips(self):
        self.tick(0.1, '{"reply":"arm","ok":false,"err":"press reset"}')
        self.s.command("ramp lots")
        self.assertIn("arm: REFUSED, press reset", self.said)
        self.assertIn("not a number", self.said[-1])

    def test_close_when_idle_sends_nothing(self):
        self.tick(0.1, record(0))
        self.s.close(wait_s=0)
        self.assertNotIn('{"cmd":"stop"}', self.link.sent)
        self.assertTrue(self.link.closed)

    def test_close_when_energised_stops_first(self):
        self.tick(0.1, record(0, state="HOLD", i=20.0, i_set=20.0))
        self.s.close(wait_s=0)
        self.assertIn('{"cmd":"stop"}', self.link.sent)
        self.assertTrue(self.link.closed)

    def test_close_survives_a_dead_link(self):
        self.tick(0.1, record(0, state="HOLD", i=20.0, i_set=20.0))
        def dead(_):
            raise ConnectionError("gone")
        self.link.send = dead
        self.s.close(wait_s=0)
        self.assertTrue(self.link.closed)
        self.assertIn("host_lost", self.said[-1])


class TestLiveSim(unittest.TestCase):
    """The run loop against the desktop sim in real time: quitting ramps to zero.
    (Pings are wall-clock, so a sim run faster than real time trips host_lost.)"""

    @classmethod
    def setUpClass(cls):
        common.build_sim()

    def test_quit_ramps_down(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = os.path.join(tmp, "live.jsonl")
            said = []
            s = cli.Session(open_link(f"exec:{common.SIM}"), RunLog(log),
                            out=said.append)
            def run(seconds):
                end = time.monotonic() + seconds
                while time.monotonic() < end:
                    s.step()
            run(0.3)
            for c in ("!reset", "arm"):
                s.command(c)
                run(0.3)
            s.command("ramp 10 20")
            run(1.0)
            self.assertTrue(s.energised(), said)
            s.close(wait_s=20)
            recs = [o for k, o in read_log(log) if k == "record"]
            self.assertEqual(recs[-1]["state"], "ARMED", said)
            self.assertLess(abs(recs[-1]["i"]), 1.0)
            self.assertEqual({r["fault"] for r in recs}, {"none"})


class TestReportAndExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        common.build_sim()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ins = common.run_script(cls.tmp.name, "ins", common.session(ni=False), 60)
        cls.ni = common.run_script(cls.tmp.name, "ni", common.session(ni=True), 60)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_insulated(self):
        text = cli.report_text(analysis.summarise(self.ins, VC), VC)
        self.assertIn("staircase 1: Ic 29.", text)
        self.assertIn("an insulated coil", text)
        self.assertNotIn("NI coil", text)
        self.assertNotIn("TRIP", text)

    def test_ni_warns_about_n_and_cal(self):
        text = cli.report_text(analysis.summarise(self.ni, VC), VC)
        self.assertIn("NI coil (tau 15", text)
        self.assertRegex(text, r"Send `cal tau 1[56]\d`, then `cal`")

    def test_cli_report_and_export(self):
        out = os.path.join(self.tmp.name, "rep.txt")
        self.assertEqual(cli.main(["report", self.ins, "--out", out]), 0)
        with open(out) as f:
            self.assertIn("ramps: L 12", f.read())
        prefix = os.path.join(self.tmp.name, "x")
        paths = export_csv(self.ins, prefix)
        self.assertEqual([os.path.basename(p) for p in paths],
                         ["x-records.csv", "x-bursts.csv", "x-points.csv"])
        with open(paths[0]) as f:
            head = f.readline().strip().split(",")
            self.assertEqual(head[:3], ["t", "state", "fault"])
            self.assertGreater(sum(1 for _ in f), 500)

    def test_missing_log(self):
        self.assertEqual(cli.main(["report", os.path.join(self.tmp.name, "none.jsonl")]), 1)


if __name__ == "__main__":
    unittest.main()
