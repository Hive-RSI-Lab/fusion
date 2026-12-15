"""Reviewer probe (NOT independent: it calls the track's own cost_model.mirror_r2 / summarise).
The track's tornado covers the Q1 point only. This checks how thin the anchored N50 margin
(mirror 5 MV / H<=1.3 tokamak = 0.93) is when the mirror-only inputs move to their stated range ends.
Run with the costingfe venv: .envs/costingfe/bin/python research/novel/r2/cost-scaling/review/sensitivity_n50.py
"""
import os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import cost_model as cm  # noqa: E402

ANCHOR = {"rebco": 35.0, "k_coil": 2.0}
for world, base_over in (("central", {}), ("anchored", ANCHOR)):
    base = cm.summarise("tokamak", cm.params("tokamak", dict(base_over, H_cap=1.3)))["N50_overnight"]
    print(f"{world}: baseline N50 {base:.0f} M$")
    cases = [("central inputs", {}), ("k_hv 5", {"k_hv": 5.0}), ("k_throat 4", {"k_throat": 4.0}),
             ("c_insul 50", {"c_insul": 50.0}), ("P_cryo 3", {"P_cryo": 3.0}), ("eta_in 0.8", {"eta_in": 0.8}),
             ("M 1.05", {"M": 1.05}), ("eta_th 0.35", {"eta_th": 0.35}),
             ("all mirror-adverse ends", {"k_hv": 5.0, "k_throat": 4.0, "c_insul": 50.0, "P_cryo": 3.0,
                                          "eta_in": 0.8, "M": 1.05})]
    for name, o in cases:
        r = cm.mirror_r2(dict(base_over, **o))
        m = r["mirror_r2_5MV"]
        n50 = m.get("N50_overnight")
        print(f"  {name:26s} N50 {n50 if n50 is None else round(n50):>6} M$  ratio "
              f"{'none' if n50 is None else f'{n50 / base:.3f}'}")
