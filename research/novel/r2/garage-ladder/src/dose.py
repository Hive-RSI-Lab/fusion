"""Neutron dose at the 3 m operator line per rung and for the ladder campaign. [N]

Dose per source neutron at 3 m for an HDPE shell of thickness t comes from shield_openmc.json
(OpenMC 0.16, ENDF/B-VIII.0, ICRP-116 AP effective dose, neutrons + capture photons).
Between computed thicknesses log(dose) is interpolated linearly in t.
Budget: 800 uSv/y stop level at the operator line (fusor/safety.md s.4) [M, lab rule].
X-rays are NOT included here (see README, open question for the pinch rungs).
"""
import numpy as np
from common import rjson, wjson, wcsv
from rungs import registry

BUDGET_USV = 800.0
LEVELS = ("lo", "nom", "hi")


def dose_table():
    d = rjson("shield_openmc.json")
    t = np.array([r["t_cm"] for r in d["rows"]])
    D = np.array([r["dose_pSv_per_n_total"] for r in d["rows"]])
    return t, D, d


def dose_per_n_uSv(t_cm, t, D):
    return float(np.exp(np.interp(t_cm, t, np.log(D)))) * 1e-6


def t_required(N, t, D, budget=BUDGET_USV):
    """Smallest HDPE thickness (cm, <= max computed) keeping N neutrons under budget at 3 m; None if beyond."""
    if N * dose_per_n_uSv(0, t, D) <= budget:
        return 0.0
    grid = np.linspace(0, t.max(), 601)
    for x in grid:
        if N * dose_per_n_uSv(x, t, D) <= budget:
            return float(x)
    return None


def run():
    t, D, raw = dose_table()
    R = registry()
    rows, summ = [], {}
    for key, r in R.items():
        if r["mode"] == "none":
            summ[key] = {"neutrons": 0, "dose_uSv_bare": 0.0}
            continue
        camp_key = "hours" if r["mode"] == "steady" else "shots"
        res = {}
        for i, sl in enumerate(LEVELS):
            for j, cl in enumerate(LEVELS):
                S = r["S"][i]
                C = r["campaign"][camp_key][j]
                N = S * C * (3600 if camp_key == "hours" else 1)
                dose0 = N * dose_per_n_uSv(0, t, D)
                tr = t_required(N, t, D)
                row = {"rung": key, "source": sl, "campaign": cl, "S": S, camp_key: C, "N_total": N,
                       "dose_uSv_bare": dose0, "dose_uSv_10cm": N * dose_per_n_uSv(10, t, D),
                       "dose_uSv_20cm": N * dose_per_n_uSv(20, t, D), "HDPE_cm_for_800uSv": tr}
                if r["mode"] == "steady":
                    row["rate_uSv_h_bare_3m"] = S * 3600 * dose_per_n_uSv(0, t, D)
                    row["rate_uSv_h_bare_30cm"] = row["rate_uSv_h_bare_3m"] * 100
                    # distance at which a neighbour space sees <= 0.5 uSv/h (fusor/safety.md rule), bare
                    row["neighbour_dist_m_for_0.5uSv_h"] = 3.0 * np.sqrt(max(row["rate_uSv_h_bare_3m"], 1e-30) / 0.5)
                else:
                    row["per_shot_uSv_bare_3m"] = S * dose_per_n_uSv(0, t, D)
                    # at 1 shot/min, hourly rate at 30 cm for SOR/2000-205 s.15(14) comparison
                    row["rate_uSv_h_bare_30cm_at_1_per_min"] = S * 60 * dose_per_n_uSv(0, t, D) * 100
                rows.append(row)
                res[f"{sl}_{cl}"] = row
        summ[key] = {"nom_nom_dose_uSv_bare": res["nom_nom"]["dose_uSv_bare"],
                     "hi_hi_dose_uSv_bare": res["hi_hi"]["dose_uSv_bare"],
                     "hi_hi_HDPE_cm": res["hi_hi"]["HDPE_cm_for_800uSv"],
                     "per_unit_hi": res["hi_nom"].get("rate_uSv_h_bare_3m", res["hi_nom"].get("per_shot_uSv_bare_3m")),
                     "neighbour_dist_m_hi": res["hi_nom"].get("neighbour_dist_m_for_0.5uSv_h"),
                     "unit": "uSv/h at 3 m" if r["mode"] == "steady" else "uSv/shot at 3 m"}
    wcsv("dose_campaigns.csv", rows, list(dict.fromkeys(k for r_ in rows for k in r_)))
    # ladder sums
    # R2 makes no neutrons, so the recommended ladder R0+R1+R2+R4 doses as R0+R1+R4.
    ladders = {"recommended (R0+R1+R2+R4)": ["R0", "R1", "R4"],
               "with R3b add-on (R0+R1+R2+R4+R3b)": ["R0", "R1", "R4", "R3b"],
               "everything with neutrons (R0+R1+R3a+R3b+R4+Orbitron)": ["R0", "R1", "R3a", "R3b", "R4", "Orbitron"]}
    lad = {}
    for name, keys in ladders.items():
        for lv in ("nom_nom", "hi_hi"):
            N = sum(r_["N_total"] for r_ in rows if r_["rung"] in keys and f"{r_['source']}_{r_['campaign']}" == lv)
            lad[f"{name} | {lv}"] = {"N_total": N, "dose_uSv_bare": N * dose_per_n_uSv(0, t, D),
                                    "HDPE_cm_for_800uSv": t_required(N, t, D),
                                    "fraction_of_budget_bare": N * dose_per_n_uSv(0, t, D) / BUDGET_USV}
    summ["ladder"] = lad
    summ["dose_per_n_pSv_3m"] = {f"{tt:g}cm": dd for tt, dd in zip(t, D)}
    summ["photon_fraction_at_30cm"] = raw["rows"][-1]["dose_pSv_per_n_photon"] / raw["rows"][-1]["dose_pSv_per_n_total"]
    summ["budget_uSv"] = BUDGET_USV
    wjson("dose.json", summ)
    return summ


if __name__ == "__main__":
    import pprint
    pprint.pprint(run())
