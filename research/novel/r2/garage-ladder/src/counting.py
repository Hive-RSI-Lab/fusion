"""Counting statistics per rung for a moderated He-3 counter (and the isotropy test). [N]

Detector: moderated He-3 tube with effective area kappa (counts per unit fluence) 1-10 cm^2, nominal 3 [A].
Efficiency at distance d: eps = kappa / (4 pi d^2). Background 0.03 cps [A, scanned 0.01-0.1].
Pulsed rungs: 1 ms gate; counts per pulse capped at 20 by moving the detector out (pile-up/dead time) [A];
detector no closer than 0.2 m.
Targets: detection = 10 net counts; 10 % precision = 100 counts (Poisson, background-subtracted).
Isotropy (beam-target vs thermal): N = 2 (3/delta)^2 counts per detector for a 3-sigma anisotropy delta.
"""
import numpy as np
from common import wjson, wcsv
from rungs import registry

KAPPA = [1.0, 3.0, 10.0]
BKG = [0.01, 0.03, 0.1]
GATE_S = 1e-3
CAP = 20.0
D_MIN = 0.2
D_STEADY = 0.5


def eps(kappa_cm2, d_m):
    return kappa_cm2 / (4 * np.pi * (d_m * 100) ** 2)


def time_to_counts(rate_s, bkg_cps, n_target, rel=None):
    """Counting time so that net counts reach n_target and the net relative error <= rel (if given)."""
    t = n_target / rate_s
    if rel is not None:
        # sigma^2 = s t + 2 b t (background measured for equal time)
        t = max(t, (rate_s + 2 * bkg_cps) / (rel * rate_s) ** 2)
    return t


def run():
    R = registry()
    rows, summ = [], {}
    for key, r in R.items():
        if r["mode"] == "none":
            summ[key] = {"counting": "no neutrons"}
            continue
        out = {}
        for li, lab in enumerate(("lo", "nom", "hi")):
            S = r["S"][li]
            for kap in KAPPA:
                for b in BKG:
                    if r["mode"] == "steady":
                        c = S * eps(kap, D_STEADY)
                        t10 = time_to_counts(c, b, 10)
                        t100 = time_to_counts(c, b, 100, rel=0.1)
                        rows.append({"rung": key, "case": lab, "kappa_cm2": kap, "bkg_cps": b, "S": S,
                                     "d_m": D_STEADY, "cps_or_counts_per_shot": c,
                                     "t_or_shots_detect": t10, "t_or_shots_10pct": t100, "unit": "s"})
                    else:
                        d = max(D_MIN, np.sqrt(kap * S / (4 * np.pi * CAP)) / 100)
                        c = S * eps(kap, d)
                        bg = b * GATE_S
                        # shots: net counts >= target and rel error <= 0.1 with per-shot background bg
                        n10 = 10 / c
                        n100 = max(100 / c, (c + 2 * bg) / (0.1 * c) ** 2)
                        # shot-to-shot yield scatter sigma_ln [A, 0.5-1.0]: mean to 10 % needs (sl/0.1)^2 shots
                        # on top of the Poisson term
                        rows.append({"rung": key, "case": lab, "kappa_cm2": kap, "bkg_cps": b, "S": S,
                                     "d_m": d, "cps_or_counts_per_shot": c,
                                     "t_or_shots_detect": n10, "t_or_shots_10pct": n100, "unit": "shots",
                                     "shots_mean_10pct_sl0.5": n100 + (0.5 / 0.1) ** 2,
                                     "shots_mean_10pct_sl1.0": n100 + (1.0 / 0.1) ** 2})
        sel = [x for x in rows if x["rung"] == key and x["kappa_cm2"] == 3.0 and x["bkg_cps"] == 0.03]
        out["nominal_kappa3_bkg0.03"] = {x["case"]: {"rate": x["cps_or_counts_per_shot"], "d_m": x["d_m"],
                                                     "detect": x["t_or_shots_detect"], "ten_pct": x["t_or_shots_10pct"],
                                                     "unit": x["unit"]} for x in sel}
        allr = [x for x in rows if x["rung"] == key]
        out["worst_10pct"] = max(x["t_or_shots_10pct"] for x in allr)
        out["best_10pct"] = min(x["t_or_shots_10pct"] for x in allr)
        out["unit"] = allr[0]["unit"]
        if r["mode"] == "pulsed":
            out["shots_mean_10pct_with_scatter_range"] = [min(x["shots_mean_10pct_sl0.5"] for x in allr),
                                                          max(x["shots_mean_10pct_sl1.0"] for x in allr)]
        summ[key] = out
    hdr = list(rows[-1].keys())
    wcsv("counting.csv", rows, hdr)
    # isotropy test for the pinch rungs (neutron origin: beam-target vs thermal)
    iso = []
    for key in ("R3a", "R4"):
        r = R[key]
        for delta in (0.2, 0.3, 0.5):
            Nper = 2 * (3 / delta) ** 2
            for li, lab in enumerate(("lo", "nom", "hi")):
                S = r["S"][li]
                d = max(D_MIN, np.sqrt(3.0 * S / (4 * np.pi * CAP)) / 100)
                c = S * eps(3.0, d)
                iso.append({"rung": key, "delta": delta, "counts_per_detector": Nper, "case": lab, "Y": S,
                            "counts_per_shot": c, "shots": Nper / c})
    wcsv("isotropy_shots.csv", iso)
    summ["isotropy"] = {f"{x['rung']}_{x['case']}_d{x['delta']}": x["shots"] for x in iso}
    # H2 with natural D on R4: counts per shot at the closest position
    summ["R4_H2_natural_D_counts_per_shot_at_0.2m_kappa10"] = 0.024 * eps(10, D_MIN)
    summ["assumptions"] = {"kappa_cm2": KAPPA, "bkg_cps": BKG, "gate_s": GATE_S, "cap_counts_per_pulse": CAP,
                           "d_min_m": D_MIN, "d_steady_m": D_STEADY}
    wjson("counting.json", summ)
    return summ


if __name__ == "__main__":
    import pprint
    s = run()
    for k in ("R0", "R1", "R3a", "R3b", "R4"):
        pprint.pprint({k: s[k]})
    pprint.pprint(s["isotropy"])
