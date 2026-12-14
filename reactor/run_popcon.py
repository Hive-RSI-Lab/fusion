"""Run a cfspopcon case and print the selected operating point.

Usage (from anywhere):  python reactor/run_popcon.py reactor/cases/SPARC_PRD [--json out.json]
                        [--set major_radius=2.4 --set magnetic_field_on_axis=11] [--overrides o.json]
From Python:  run(case, overrides={...}) where overrides replace top-level input.yaml keys
(machine parameters, `grid`, `points`), as cfspopcon.read_case(kwargs=...) does.
Atomic data: cfspopcon cases read radas data from WORKING_DIR/radas_dir; this script runs from
the project's .data/ folder, where radas_dir lives (build it with `radas -d ./radas_dir -c radas_config.yaml`
from a cfspopcon checkout, see reactor/tools.md).
"""
import argparse
import json
import os
from pathlib import Path

import cfspopcon
import xarray as xr
import yaml

ROOT = Path(__file__).resolve().parent.parent
KEYS = {
    "Q": "",
    "P_fusion": "MW",
    "P_auxiliary_launched": "MW",
    "P_ohmic": "MW",
    "average_electron_density": "1e19 m^-3",
    "average_electron_temp": "keV",
    "greenwald_fraction": "",
    "beta_normalized": "",
    "q_star": "",
    "energy_confinement_time": "s",
    "bootstrap_fraction": "",
    "ratio_of_P_SOL_to_P_LH": "",
    "P_radiation": "MW",
    "plasma_volume": "m^3",
    "neutron_power_flux_to_walls": "MW/m^2",
    "plasma_stored_energy": "MJ",
}


def run(case: Path, overrides: dict | None = None) -> dict:
    case = case.resolve()
    os.chdir(ROOT / ".data")
    cfspopcon.discover_builtin_algorithms() if hasattr(cfspopcon, "discover_builtin_algorithms") else None
    params, algorithm, points, _ = cfspopcon.read_case(case, kwargs=overrides)
    ds = algorithm.update_dataset(xr.Dataset(params))
    out = {}
    for name, spec in points.items():
        # handles maximize / minimize / nearest_to / interp_to point specs
        pt = cfspopcon.shaping_and_selection.find_values_at_nearest_point(ds, spec)
        row = {}
        for k, unit in KEYS.items():
            if k not in pt:
                continue
            v = pt[k]
            scale = 1.0
            if unit == "1e19 m^-3":
                unit, scale = "m^-3", 1e19
            if unit and hasattr(v, "pint") and v.pint.units is not None:
                v = v.pint.to(unit)
            mag = getattr(v.data, "magnitude", v.data)
            row[k] = round(float(mag) / scale, 4)
        out[name] = row
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("case", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                    help="override a top-level input.yaml key (value parsed as YAML)")
    ap.add_argument("--overrides", type=Path, help="JSON file of overrides")
    a = ap.parse_args()
    if a.json:
        a.json = a.json.resolve()
    ov = json.loads(a.overrides.read_text()) if a.overrides else {}
    for kv in a.set:
        k, v = kv.split("=", 1)
        ov[k] = yaml.safe_load(v)
    res = run(a.case, ov or None)
    print(json.dumps(res, indent=1))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1))
