"""Copper-loss sensitivity: rerun the drive scans of the optimised designs with cavity Q0 = 2500 and 5000
(nominal 3500), design vector unchanged (no re-optimisation).  Writes deep/q0_sens.json.
Run from the repo root:  .envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/q0_sens.py
"""
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scan_kly as SK  # noqa: E402
import collector_run as CR  # noqa: E402


def main():
    des = json.load(open(os.path.join(HERE, "results_kly.json")))
    jobs = [(d, 64, q0) for d in des for q0 in (2500.0, 5000.0)]
    with Pool(SK.NPROC) as pool:
        sc = pool.map(SK.scan, jobs, chunksize=1)
    out = []
    for s in sc:
        pts = CR.pick_points(s)
        row = dict(K_uP=s["K_uP"], n=s["n"], Q0=s["Q0"])
        for lab in ("sat", "out1.0"):
            if lab in pts:
                rp = pts[lab]
                row[lab] = dict(eta_out=sum(w * p["eta_out"] for p, w in zip(rp["p"], rp["w"])),
                                Pwall=sum(w * p["Pwall_sum"] for p, w in zip(rp["p"], rp["w"])))
        out.append(row)
        print(row)
    json.dump(dict(rows=out, scans=sc), open(os.path.join(HERE, "q0_sens.json"), "w"))


if __name__ == "__main__":
    main()
