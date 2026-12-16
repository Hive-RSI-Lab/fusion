import os
import tempfile
import unittest

from mirror_host import field, plot, profile
from tests.common import synth_iv


def sweeps(magnets="on", zs=(0, 60, 140, 240)):
    out = []
    for z in zs:
        v, i = synth_iv(5e15, 3.0, 5.0, seed=int(z) + 1, noise_a=0.1e-6)
        out.append({"z_mm": z, "magnets": magnets, "t": 0, "runs": 1, "v": v, "i_a": i})
    return out


class Profile(unittest.TestCase):
    def test_te_only_where_the_probe_is_not_magnetised(self):
        rows = {r["z_mm"]: r for r in profile.build_profile(sweeps(), "ar")["on"]}
        self.assertIsNone(rows[0]["te_ev"])
        self.assertIn("te_assumed", rows[0]["flags"])
        self.assertAlmostEqual(rows[140]["te_ev"], 3.0, delta=0.3)
        self.assertAlmostEqual(rows[140]["n_m3"], 5e15, delta=1e15)

    def test_log_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "run.jsonl")
            w = profile.LogWriter(path, {"gas": "ar"})
            for s in sweeps():
                w.sweep(s)
            w.event({"event": "note"})
            w.close()
            meta, back = profile.read_log(path)
            self.assertEqual(meta["gas"], "ar")
            self.assertEqual(len(back), 4)
            self.assertAlmostEqual(back[2]["i_a"][100], sweeps()[2]["i_a"][100], places=12)

    def test_magnets_on_and_off_compare(self):
        both = sweeps("on", (60, 140)) + sweeps("off", (60, 140))
        prof = profile.build_profile(both, "ar")
        self.assertEqual(len(prof["off"]), 2)
        self.assertTrue(profile.compare(prof))
        self.assertIn("140", profile.format_table(prof["on"], "on"))

    def test_svgs_parse(self):
        import xml.dom.minidom as md
        both = sweeps("on") + sweeps("off")
        md.parseString(plot.profile_svg(profile.build_profile(both, "ar")))
        md.parseString(plot.field_svg((23.5,)))
        from mirror_host import langmuir
        s = sweeps()[2]
        md.parseString(plot.iv_svg(s["v"], s["i_a"], langmuir.analyse(s["v"], s["i_a"], "ar")))


if __name__ == "__main__":
    unittest.main()
