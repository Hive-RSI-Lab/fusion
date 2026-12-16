"""Fast checks of the geometry and coil-run helpers. No transport is run.

    cd reactor/neutronics && ../../.envs/openmc/bin/python -m unittest test_neutronics
"""
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coil_fast  # noqa: E402
import region_split  # noqa: E402
import run_case as rc  # noqa: E402
import scan  # noqa: E402
import tokamak as tk  # noqa: E402


class Geometry(unittest.TestCase):
    def test_no_duplicate_surfaces(self):
        """Polygon makes near-identical surface pairs; particles then land in
        the wrong cell. Three cases that span the build range (base, the thickest
        outboard and the thinnest inboard blanket) must come out with none;
        the full set is slow, so it is not run here."""
        for c in scan.scan_cases():
            if c["name"] not in ("base", "blanket_out_140", "blanket_in_10"):
                continue
            with self.subTest(c["name"]):
                model, _ = tk.build_model(rc.design_from_case(c["case"]))
                # merging happens on export, so look at what openmc reads
                with tempfile.TemporaryDirectory() as t:
                    model.geometry.export_to_xml(f"{t}/geometry.xml")
                    surfs = ET.parse(f"{t}/geometry.xml").getroot().iter("surface")
                    keys = [(x.get("type"), tuple(f"{float(v):.8g}" for v in x.get("coeffs").split()))
                            for x in surfs]
                self.assertGreater(len(keys), 100)
                dup = len(keys) - len(set(keys))
                self.assertEqual(dup, 0, f"{dup} duplicate surfaces")

    def test_layers_nest(self):
        """Volumes are positive and the midplane build matches the input."""
        d = rc.design_from_case(scan.scan_cases()[0]["case"])
        _, info = tk.build_model(d)
        self.assertTrue(all(v > 0 for v in info["volumes_cm3"].values()))
        curves, _ = tk.layer_curves(d)
        r_in = [c[0].min() for c in curves]
        want = d.R0 - d.a - d.sol_gap_in - sum(L.t_in for L in d.layers)
        self.assertAlmostEqual(r_in[-1], want, delta=0.5)
        self.assertTrue(np.all(np.diff(r_in) < 0))

    def test_coil_mix(self):
        """The Bae 2022 coil fill is used only when asked for, and a typo fails."""
        import dataclasses
        d = rc.design_from_case(scan.scan_cases()[0]["case"])
        names = lambda m: {c.fill.name for c in m.geometry.get_all_material_cells().values()
                           if c.name.startswith("coil")}
        self.assertEqual(names(tk.build_model(d)[0]), {"tf_winding_pack"})
        bae = tk.build_model(dataclasses.replace(d, coil_mix="bae2022"))[0]
        self.assertEqual(names(bae), {"tf_bae2022"})
        with self.assertRaises(ValueError):
            tk.build_model(dataclasses.replace(d, coil_mix="nope"))

    def test_neutron_rate(self):
        self.assertAlmostEqual(tk.neutron_rate(525) / 1.863e20, 1, places=3)

    def test_multiplier_inboard(self):
        """multiplier_in_cm changes only the inboard Be; the default keeps both equal."""
        both = {L.name: L for L in tk.arc_like_layers(multiplier_cm=20)}
        out = {L.name: L for L in tk.arc_like_layers(multiplier_cm=20, multiplier_in_cm=3)}
        self.assertEqual((both["multiplier"].t_in, both["multiplier"].t_out), (20, 20))
        self.assertEqual((out["multiplier"].t_in, out["multiplier"].t_out), (3, 20))
        for n in both:
            if n != "multiplier":
                self.assertEqual(both[n], out[n])


class Results(unittest.TestCase):
    def test_coil_fluence_only_from_fast_run(self):
        """A coupled run's coil fluence never reaches a table; coil_fast.json fills it."""
        import json
        coupled = {"TBR": [1.1, 0.001], "coil_source": "weight windows",
                   "coil_fast_fluence_per_FPY": [9e17, 5e17], "coil_life_FPY_to_limit": 3.3,
                   "coil_heat_inboard_kW": [14.0, 1.0]}
        with tempfile.TemporaryDirectory() as t:
            Path(t, "results.json").write_text(json.dumps(coupled))
            r = scan.load_results(t)
            self.assertIsNone(r["coil_fast_fluence_per_FPY"])
            self.assertIsNone(r["coil_life_FPY_to_limit"])
            self.assertEqual(r["coil_heat_inboard_kW"], [14.0, 1.0])
            Path(t, "coil_fast.json").write_text(json.dumps({
                "particles": 10, "batches": 3, "coil_rel_err": 0.1,
                "coil_fast_fluence_per_FPY": [6e17, 6e16], "coil_life_FPY_to_limit": 5.0,
                "cells": {"coil_inboard": [1e16, 1e15]}}))
            r = scan.load_results(t)
            self.assertEqual(r["coil_fast_fluence_per_FPY"], (6e17, 6e16))
            self.assertEqual(r["coil_source"], "fast-neutron run")
            self.assertEqual(r["coil_histories"], 30)


class Split(unittest.TestCase):
    def test_regions_add_up_to_M(self):
        """Every heated cell is in one group, so the groups add up to M."""
        cells = [c for g in region_split.GROUPS.values() for c in g]
        self.assertEqual(len(cells), len(set(cells)))
        heat = {c: [10.0 * (i + 1), 0.1] for i, c in enumerate(cells)}
        pn = 400.0
        res = {"neutron_power_MW": pn, "heating_MW": heat,
               "coil_heating_inboard_MW": [0.2, 0.01],
               "coil_heating_outboard_MW_scaled": [0.1, 0.01],
               "TBR": [1.1, 0.001]}
        m = (sum(v[0] for v in heat.values()) + 0.3) / pn
        res["energy_multiplication"] = [m, 0.001]
        s = region_split.split(res)
        parts = sum(s[g] for g in region_split.GROUPS) + s["coils"]
        self.assertAlmostEqual(parts, s["M"], places=12)
        self.assertAlmostEqual(s["blanket + FW + VV"],
                               s["blanket"] + s["first wall"] + s["vessel"], places=12)

    def test_real_case_adds_up(self):
        """On a stored run, the groups miss no heated cell."""
        p = Path(__file__).resolve().parent / "runs/scan/design_be3_wcb4c/results.json"
        if not p.exists():
            self.skipTest("design run not present")
        import json
        res = json.loads(p.read_text())
        s = region_split.split(res)
        parts = sum(s[g] for g in region_split.GROUPS) + s["coils"]
        self.assertAlmostEqual(parts / s["M"], 1, delta=1e-3)


class Windows(unittest.TestCase):
    def test_exponential_continues_past_the_sampled_part(self):
        r = np.arange(0.0, 330.1, coil_fast.DR)
        mid = 0.5 * (r[1:] + r[:-1])
        flux = np.exp(0.12 * np.minimum(mid, 215.0))
        rel = np.where(mid > 160, 0.05, np.inf)   # nothing sampled below 160 cm
        w, seen, slope = coil_fast.radial_windows(flux, rel, r, 125.0)
        self.assertAlmostEqual(slope, 0.12, places=3)
        self.assertGreater(seen, 160)
        self.assertTrue(np.all(np.diff(w) >= 0))
        i = int(np.argmin(abs(mid - 132.5)))
        self.assertAlmostEqual(np.log(w[i] / 0.5), 0.12 * (mid[i] - 215.0), delta=0.35)


if __name__ == "__main__":
    unittest.main()
