import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

from fusor_host import cli
from fusor_host.logger import RunLog
from fusor_host.transport import ExecLink

from . import common

HERE = os.path.dirname(__file__)


class Parsing(unittest.TestCase):
    def test_commands(self):
        p = cli.parse_command
        self.assertEqual(p("start 30 10 12"), ("send", {"cmd": "start", "kv": 30.0,
                                                        "ma": 10.0, "mtorr": 12.0}))
        self.assertEqual(p("set 25"), ("send", {"cmd": "set", "kv": 25.0}))
        self.assertEqual(p("pump on"), ("send", {"cmd": "pump", "on": True}))
        self.assertEqual(p("gas h2"), ("meta", {"gas": "h2"}))
        self.assertEqual(p("note moved the tube  5 cm"),
                         ("meta", {"note": "moved the tube  5 cm"}))
        self.assertEqual(p("!interlock_open 1"), ("raw", "!interlock_open 1"))
        for bad in ("start", "start x", "start -1", "start nan", "start inf",
                    "pump", "gas t2", "arm now", "boost"):
            with self.assertRaises(ValueError, msg=bad):
                p(bad)


class FakeLink:
    can_start_hv = True

    def __init__(self):
        self.rx, self.tx, self.closed = [], [], False

    def read(self, timeout=0.1):
        out, self.rx = self.rx, []
        return out

    def send(self, line):
        self.tx.append(line)

    def close(self):
        self.closed = True


class Loop(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.link = FakeLink()
        self.said = []
        self.log = RunLog(os.path.join(self.tmp.name, "l.jsonl"))
        self.s = cli.Session(self.link, self.log, "d2", out=self.said.append)

    def tearDown(self):
        if not self.link.closed:
            self.s.close()
        self.tmp.cleanup()

    def pings(self):
        return self.link.tx.count('{"cmd":"ping"}')

    def test_pings_only_while_telemetry_arrives(self):
        self.s.step()
        self.assertEqual(self.pings(), 0)
        self.link.rx = [json.dumps(common.record(1000))]
        self.s.step()
        self.assertEqual(self.pings(), 1)
        self.s.step()
        self.assertEqual(self.pings(), 1)                       # once a second
        self.s.last_ping -= 5
        self.s.last_record_at -= cli.RECORD_STALE_S + 1         # link went quiet
        self.s.step()
        self.assertEqual(self.pings(), 1)
        self.assertTrue(any("NO TELEMETRY" in m for m in self.said))

    def test_gas_change_refused_with_hv_on(self):
        self.link.rx = [json.dumps(common.record(1000, "RUN", hv=True))]
        self.s.step()
        self.s.command("gas h2")
        self.assertTrue(any("stop HV" in m for m in self.said))

    def test_exit_sends_stop_and_logs(self):
        self.link.rx = ['{"reply":"arm","ok":false,"err":"not ready"}', "boot junk"]
        self.s.step()
        self.s.close()
        self.assertEqual(self.link.tx[-1], '{"cmd":"stop"}')
        self.assertTrue(self.link.closed)
        with open(self.log.path) as f:
            objs = [json.loads(x) for x in f]
        self.assertEqual(objs[0]["meta"], {"gas": "d2"})
        self.assertTrue(any(o.get("raw") == "boot junk" for o in objs))
        self.assertTrue(any("REFUSED" in m for m in self.said))


class LiveSimulator(unittest.TestCase):
    def test_controller_drops_hv_when_the_host_stops(self):
        common.build_sim()
        link = ExecLink(common.SIM + " --speed 100")
        try:
            states, last = [], None

            def read_until(pred, ping, limit=20.0):
                nonlocal last
                end = time.monotonic() + limit
                sent = 0.0
                while time.monotonic() < end:
                    if ping and time.monotonic() - sent > 0.005:
                        link.send('{"cmd":"ping"}')
                        sent = time.monotonic()
                    for line in link.read(0.002):
                        obj = json.loads(line)
                        if "state" in obj:
                            last = obj
                            states.append(obj["state"])
                            if pred(obj):
                                return
                self.fail(f"timed out; last {last}")

            link.send('{"cmd":"pump","on":true}')
            read_until(lambda r: r["state"] == "READY", ping=True)
            # the loop-open test: open for 0.3 s of simulated time, then closed
            link.send("!interlock_open 1")
            read_until(lambda r: r["il"] == 0, ping=True)
            t0 = last["t"]
            read_until(lambda r: r["t"] - t0 >= 300, ping=True)
            link.send("!interlock_open 0")
            read_until(lambda r: r["il"] == 1, ping=True)
            t0 = last["t"]
            read_until(lambda r: r["t"] - t0 >= 800, ping=True)
            link.send('{"cmd":"arm"}')
            link.send('{"cmd":"start","kv":20}')
            read_until(lambda r: r["state"] == "RUN", ping=True)
            read_until(lambda r: r["state"] == "FAULT", ping=False)
            self.assertEqual(last["fault"], "host_lost")
            self.assertFalse(last["hv"])
        finally:
            link.close()

    def test_command_line_run(self):
        common.build_sim()
        with tempfile.TemporaryDirectory() as t:
            log = os.path.join(t, "live.jsonl")
            p = subprocess.Popen(
                [sys.executable, "-m", "fusor_host", "run", f"exec:{common.SIM}",
                 "--gas", "d2", "--no-plot", "--log", log],
                cwd=os.path.join(HERE, ".."), stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, text=True)
            time.sleep(0.5)
            p.stdin.write("pump on\nbogus\n")
            p.stdin.flush()
            time.sleep(1.0)
            out, _ = p.communicate("quit\n", timeout=20)
            self.assertEqual(p.returncode, 0, out)
            self.assertIn("pump: ok", out)
            self.assertIn("not a command", out)
            self.assertIn("PUMPDOWN", out)
            with open(log) as f:
                sent = [json.loads(x)["tx"] for x in f if '"tx"' in x]
            self.assertEqual(sent[-1], '{"cmd":"stop"}')


if __name__ == "__main__":
    unittest.main()
