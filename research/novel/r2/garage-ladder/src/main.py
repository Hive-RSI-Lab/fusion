"""Run every garage-ladder model in dependency order and write results/summary.json. [N]

shield_openmc.py runs first from run.sh (OpenMC env); everything here is numpy-only.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ddphys, pinch, switch, mirror, counting, dose, cnsc, bom, rank  # noqa: E402
from common import rjson, wjson  # noqa: E402

STEPS = [("ddphys", ddphys), ("pinch", pinch), ("switch", switch), ("mirror", mirror), ("counting", counting),
         ("dose", dose), ("cnsc", cnsc), ("bom", bom), ("rank", rank)]


def main():
    t = {}
    for name, mod in STEPS:
        t0 = time.time()
        mod.run()
        t[name] = round(time.time() - t0, 2)
        print(f"[main] {name} done in {t[name]} s", flush=True)
    sh = rjson("shield_openmc.json")
    rk = rjson("rank.json")
    cn = rjson("cnsc.json")
    bm = rjson("bom.json")
    s = dict(step_seconds=t,
             openmc_benchmark=sh.get("benchmark_unshielded"),
             rank_keys=list(rk.keys()),
             cnsc_keys=list(cn.keys()),
             bom_keys=list(bm.keys()))
    wjson("summary.json", s)
    print("[main] wrote results/summary.json")


if __name__ == "__main__":
    main()
