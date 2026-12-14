"""Sensitivity of the pinned benchmark point to assumed profile peaking.

At each case's published <n_e>, <T_e>, rerun cfspopcon with a range of
temperature_peaking values and report P_fusion against the published value.
"""
import json, sys
from pathlib import Path
from benchmark import PUBLISHED, CASES, case_points
from run_popcon import run

out = {}
for c in PUBLISHED:
    pinned = {"pinned": case_points(c)["pinned"]}
    out[c] = {}
    for tp in (1.5, 1.8, 2.1, 2.5):
        r = run(CASES / c, {"points": pinned, "temperature_peaking": tp})["pinned"]
        out[c][tp] = {k: r[k] for k in ("P_fusion", "Q", "P_auxiliary_launched", "energy_confinement_time", "P_radiation")}
        print(c, tp, json.dumps(out[c][tp]), flush=True)
(Path(__file__).parent / sys.argv[1] if not Path(sys.argv[1]).is_absolute() else Path(sys.argv[1])).write_text(json.dumps(out, indent=1))
