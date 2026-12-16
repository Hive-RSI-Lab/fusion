"""kv and ma are null while the controller says the reading is invalid (loop
open, or closed less than half a second). It must never read as 0 kV."""
import unittest

from fusor_host import analysis, cli

from . import common


class InvalidReading(unittest.TestCase):
    def test_status_line_says_invalid(self):
        line = cli.status_line(common.record(0, kv=None, ma=None, il=False))
        self.assertIn("reading invalid", line)
        self.assertNotIn("0.0 kV", line)
        self.assertIn("1.5 kV", cli.status_line(common.record(0, kv=1.5, ma=0.0)))

    def test_invalid_record_is_not_background(self):
        self.assertEqual("background", analysis._kind(common.record(0, kv=0.0), "d2", None))
        self.assertIsNone(analysis._kind(common.record(0, kv=None), "d2", None))
        self.assertIsNone(analysis._kind(common.record(0, "RUN", hv=True, kv=None), "d2", 20))


if __name__ == "__main__":
    unittest.main()
