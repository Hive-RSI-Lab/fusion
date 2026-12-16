import os
import tempfile
import unittest

from glow_host import log


class LogTests(unittest.TestCase):
    def test_kind(self):
        self.assertEqual(log.kind({"t": 1, "state": "SAFE"}), "record")
        self.assertEqual(log.kind({"b": 1, "out": 2}), "burst")
        self.assertEqual(log.kind({"shot": 1}), "shot")
        self.assertEqual(log.kind({"glow": 1}), "glow")
        self.assertEqual(log.kind({"fill": 1}), "fill")
        self.assertEqual(log.kind({"decay": 1}), "decay")
        self.assertEqual(log.kind({"cfg": 1}), "cfg")
        self.assertEqual(log.kind({"reply": "arm", "ok": True}), "reply")
        self.assertIsNone(log.kind({"x": 1}))

    def test_roundtrip_torn_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "r.jsonl")
            lg = log.RunLog(path)
            lg.meta(gas="air")
            lg.meta(gap_mm=10.0)
            lg.rx('{"t":100,"state":"SAFE","fault":"none","out":0.0}')
            lg.rx('{"b":1,"out":10.0,"an":9.0,"i_ma":0.0,"ph":0.1}')
            lg.rx('{"shot":1,"end":"breakdown","vb":300,"t_s":4,"rate":25,"p_pa":50,"pir_v":5.2}')
            lg.rx("boot: hello")
            lg.tx('{"cmd":"arm"}')
            lg.close()
            with open(path, "a") as f:
                f.write('{"t":200,"sta')              # torn
            kinds = [k for k, _ in log.read_log(path)]
            self.assertEqual(kinds, ["record", "burst", "shot"])
            self.assertEqual(log.read_meta(path), {"gas": "air", "gap_mm": 10.0})
            written = log.export_csv(path, os.path.join(tmp, "o"))
            self.assertEqual(len(written), 3)
            for w in written:
                self.assertTrue(os.path.getsize(w) > 0)

    def test_export_skips_empty_kinds(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "r.jsonl")
            lg = log.RunLog(path)
            lg.rx('{"t":100,"state":"SAFE"}')
            lg.close()
            self.assertEqual(len(log.export_csv(path, os.path.join(tmp, "o"))), 1)


if __name__ == "__main__":
    unittest.main()
