"""Calibrate the magnetised conduction-loss time tau0 of the burn model against LH17 Table II/III.

1-D spherical liner-on-target runs (Athena++, pjmif_liner target mode), scan tau0, pick the tau0
that reproduces case 2a gain 22.0 (log interpolation), then compare 2b (no alpha) and 2e
(2x liner thickness at constant energy) with the published values. Writes results/calibration.json.
"""
import json
import math
import os
import sys

import numpy as np

import sim

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
TAUS = [0.003, 0.01, 0.03, 0.1, 0.3, 1.0, None]      # us; None = no conduction loss
LH = {"2a": dict(G=22.0, CR=12.5, Ti=20.8, P=1330), "2b": dict(G=0.577, CR=28.0, Ti=3.99, P=676),
      "2e": dict(G=0.100, CR=17.9, Ti=2.88, P=107)}
VARS = {"2a": dict(f_alpha=1.0, LL=1.0), "2b": dict(f_alpha=0.0, LL=1.0), "2e": dict(f_alpha=1.0, LL=2.0)}


def tname(tau):
    return "inf" if tau is None else f"{tau:g}"


def cases(taus=TAUS, extra=None):
    out = []
    for key, v in VARS.items():
        for tau in taus:
            kw = dict(v)
            if tau is None:
                kw["tau_on"] = 0
            out.append((key, tau, sim.target_case(f"cal_{key}_tau{tname(tau)}", tau0=tau or 1.0, **kw)))
    return out


def interp_tau(taus, Gs, Gt):
    """log-log interpolate tau0 giving gain Gt (G rises with tau0)."""
    x = np.log([t for t in taus]); y = np.log(np.maximum(Gs, 1e-6))
    for i in range(len(x) - 1):
        if (y[i] - math.log(Gt)) * (y[i + 1] - math.log(Gt)) <= 0:
            f = (math.log(Gt) - y[i]) / (y[i + 1] - y[i])
            return math.exp(x[i] + f * (x[i + 1] - x[i]))
    return None


def main():
    cs = cases()
    sim.run_many([c for _, _, c in cs], workers=int(os.environ.get("PJMIF_WORKERS", "4")))
    E0 = sim.lh17_E0_MJ()[0]
    rows = []
    for key, tau, c in cs:
        s = sim.target_summary(os.path.join(sim.RUNS, c["name"]), E0)
        rows.append(dict(case=key, tau0_us=tau, **{k: s[k] for k in ("G", "CR", "Tmax_keV", "Pmean_max_Mbar", "Y_MJ", "t_stag")}))
    fin = [r for r in rows if r["case"] == "2a" and r["tau0_us"] is not None]
    tau_cal = interp_tau([r["tau0_us"] for r in fin], [r["G"] for r in fin], LH["2a"]["G"])
    out = dict(published=LH, scan=rows, tau0_cal_us=tau_cal, E0_MJ=E0)
    if tau_cal is not None:
        # confirm run at the calibrated tau0
        conf = [sim.target_case(f"calc_{k}", tau0=round(tau_cal, 5), **VARS[k]) for k in VARS]
        sim.run_many(conf, workers=3)
        out["at_cal"] = {k: sim.target_summary(os.path.join(sim.RUNS, c["name"]), E0) for k, c in zip(VARS, conf)}
    os.makedirs(RES, exist_ok=True)
    json.dump(out, open(os.path.join(RES, "calibration.json"), "w"), indent=1)
    for r in rows:
        print(r)
    print("tau0_cal", tau_cal)
    if "at_cal" in out:
        for k, v in out["at_cal"].items():
            print(k, {q: round(v[q], 3) for q in ("G", "CR", "Tmax_keV", "Pmean_max_Mbar")}, "published", LH[k])


if __name__ == "__main__":
    main()
