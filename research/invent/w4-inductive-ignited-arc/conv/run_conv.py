"""N = 100/200/400 convergence scan of transport_conv.PulseC. Same physics at every N.

Cases:
  H98    : deep's calibration rule, with H98 = 1.976 (deep's calibrated value) held fixed at every N
  floor  : chi0 = 1e-3 in H-mode (stiff core plus EPED pedestal only)
  H98_lockH : as H98, but the H->L back-transition is disabled (diagnostic only: burn if H-mode were kept)
Run from the repo root through heavy (9 processes).
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "runs")

KEYS = ("t_LH", "t_access", "t_flat", "flux_at_access", "V_flat", "V_flat_end", "fbs_flat", "fni_flat", "Pfus_flat",
        "li_flat", "betaN", "betap", "H98_flat", "Tped_flat", "fH_flat", "T0_flat", "chi0_flat", "floor_frac_H",
        "newton_fail", "n_crash", "st_period", "t_access_end", "t_flat_end")


def one(args):
    case, N = args
    import transport_conv as tc
    import transport as tr
    t0 = time.time()
    rule = "floor" if case == "floor" else "H98"
    P = tc.PulseC(chi_rule=rule, N=N, H98=1.976)
    if case.endswith("lockH"):
        P.lock_H = True
    s = P.run()
    # extra: peak P_fus while in H-mode during access, and H-mode-only flat-top mean
    h = s["hist"]
    acc = (h[:, 6] > 0.5) & (h[:, 5] > 40)
    s["Pfus_access_Hmax"] = float(h[acc, 4].max()) if acc.any() else None
    tag = f"{case}_N{N}"
    np.save(os.path.join(OUT, tag + "_hist.npy"), h)
    tr.save_final(P, os.path.join(OUT, tag + "_final.npz"))
    s["wall"] = time.time() - t0
    with open(os.path.join(OUT, tag + "_summary.json"), "w") as f:
        json.dump(dict({k: v for k, v in s.items() if k != "hist"}, crashes=P.crashes[-50:]), f, default=float, indent=1)
    return tag, {k: s.get(k) for k in KEYS + ("Pfus_access_Hmax", "wall")}


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cases = sys.argv[1].split(",") if len(sys.argv) > 1 else ["H98", "floor", "H98_lockH"]
    Ns = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [100, 200, 400]
    jobs = [(c, N) for c in cases for N in Ns]
    with Pool(len(jobs)) as pool:
        res = dict(pool.map(one, jobs))
    with open(os.path.join(OUT, "table.json"), "w") as f:
        json.dump(res, f, default=float, indent=1)
    for tag, r in res.items():
        print(tag, json.dumps(r, default=lambda x: round(float(x), 4)))
