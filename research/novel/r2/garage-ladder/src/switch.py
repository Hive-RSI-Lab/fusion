"""Main switch sizing per pulsed rung, gap count, gap wear and capacitor reversal. [N] unless tagged.

Review issue A: the switch is in series with the load, so it carries the full bank current. The Hofstra
FLASH gap is rated 100 kA peak at 5-50 kV, 18 nH, USD 1,678, ~1,500 C between maintenance [M, hofstragroup.com
triggered-spark-gaps page, opened 2026-12-14]. No higher-current gap was found on the surplus pages opened
(Maxwell 40280 and L-3 40044I are both 50 kA [M]), so the switch is N FLASH gaps in parallel.

Per rung:
  I_op    = bank peak current through the switch at the rung's operating points (loaded where a load model exists)
  I_fault = bank peak with the load shorted at the breech (flashover or no-pinch), reported, not costed
  N_lo    = ceil(I_op at the favourable end of the envelope / 100 kA)
  N_hi    = ceil(1.3 x I_op max / 100 kA): 30 % current-sharing imbalance between parallel gaps [A]
Gap wear: charge per shot through the switch Q = C V0 (1+k) (single half-cycle, ring-back opened at first zero)
up to C V0 (1+k)/(1-k) (full ringing train); services per campaign = Q x shots / (1,500 C x N).
Capacitor reversal (review issue E): CFO 32349 nameplate 22 kV / 47 kJ [M, Surplus Sales], reversal not stated.
"""
import math
import numpy as np
from common import rjson, wjson, wcsv
from pinch import rlc

C_BANK = 195e-6
I_RATED = 100e3          # FLASH peak current rating [M]
V_MIN, V_MAX = 5e3, 50e3  # FLASH operating range [M]
Q_SERVICE = 1500.0       # C between maintenance [M]
IMB = 0.3                # current-sharing imbalance for the hi end [A], scanned 0 / 0.3
L_EXT = 80e-9            # bank 40 nH [M] + gap 18 nH [M] + header ~20 nH [A]: breech-short inductance
V_RATED, E_RATED = 22e3, 47e3   # CFO 32349 nameplate [M]
CAMPAIGN = {"R2": (50, 200), "R3a": (100, 1000), "R3b": (100, 1000), "R4": (200, 1000)}  # shots [A], rungs.py


def ngaps(I):
    return max(1, int(math.ceil(I / I_RATED - 1e-9)))


def run():
    pn = rjson("pinch.json")
    pts = []
    # ---- R2: ring-back on a 100 nH dummy strap, R prior 3-25 mOhm, at the FLASH 5 kV minimum ----
    for R in (3e-3, 5e-3, 10e-3, 25e-3):
        s = rlc(C_BANK, 100e-9, R, V_MIN)
        pts.append(dict(rung="R2", case=f"100 nH, {R*1e3:.0f} mOhm", V0_kV=5.0, C_uF=195, L_nH=100, R_mohm=R * 1e3,
                        I_op_kA=s["I_peak_A"] / 1e3, I_fault_kA=s["I_peak_A"] / 1e3, k=s["k_reversal"],
                        favourable=(R >= 3e-3)))
    # ---- R4: bank voltage table from pinch.py (5 kV floor applied there) ----
    vb = []
    import csv, os
    from common import RES
    with open(os.path.join(RES, "r4_bank_voltage.csv")) as f:
        vb = list(csv.DictReader(f))
    for v in vb:
        V0 = float(v["V0_kV"]) * 1e3
        sf = rlc(C_BANK, L_EXT, 10e-3, V0)
        pts.append(dict(rung="R4", case=f"{float(v['I_pinch_kA']):.0f} kA pinch, {float(v['L_nH']):.0f} nH, frac {v['pinch_frac']}",
                        V0_kV=V0 / 1e3, C_uF=195, L_nH=float(v["L_used_nH"]), R_mohm=10.0,
                        I_op_kA=float(v["I_bank_peak_kA"]), I_fault_kA=sf["I_peak_A"] / 1e3,
                        k=float(v["k_reversal"]), favourable=(float(v["pinch_frac"]) == 0.8)))
    # ---- R3b: DPF on the shared bank, 6-8 kV, L0 80-120 nH, R 8 mOhm; load factor from the PF-400J benchmark ----
    load = pn["r3a"]["loading_factor_from_pf400j"]
    for V0 in (6e3, 8e3):
        for L0 in (80e-9, 120e-9):
            s = rlc(C_BANK, L0, 8e-3, V0)
            pts.append(dict(rung="R3b", case=f"{V0/1e3:.0f} kV, {L0*1e9:.0f} nH", V0_kV=V0 / 1e3, C_uF=195,
                            L_nH=L0 * 1e9, R_mohm=8.0, I_op_kA=load * s["I_peak_A"] / 1e3,
                            I_fault_kA=s["I_peak_A"] / 1e3, k=s["k_reversal"], favourable=(V0 == 6e3)))
    # ---- R3a: PF-400J replica, 0.7 uF, L0 48-68 nH, 25-35 kV ----
    for V0 in (25e3, 30e3, 35e3):
        for L0 in (48e-9, 58e-9, 68e-9):
            s = rlc(0.7e-6, L0, 10e-3, V0)
            pts.append(dict(rung="R3a", case=f"{V0/1e3:.0f} kV, {L0*1e9:.0f} nH", V0_kV=V0 / 1e3, C_uF=0.7,
                            L_nH=L0 * 1e9, R_mohm=10.0, I_op_kA=load * s["I_peak_A"] / 1e3,
                            I_fault_kA=s["I_peak_A"] / 1e3, k=s["k_reversal"], favourable=(V0 == 30e3)))
    for p in pts:
        C = p["C_uF"] * 1e-6
        V0 = p["V0_kV"] * 1e3
        p["E_kJ"] = 0.5 * C * V0 ** 2 / 1e3
        p["V_reverse_kV"] = p["k"] * V0 / 1e3
        p["Q_shot_C_lo"] = C * V0 * (1 + p["k"])
        p["Q_shot_C_hi"] = C * V0 * (1 + p["k"]) / (1 - p["k"])
        p["gaps_needed_no_imbalance"] = ngaps(p["I_op_kA"] * 1e3)
        p["gaps_needed_imb0.3"] = ngaps((1 + IMB) * p["I_op_kA"] * 1e3)
        p["fault_kA_per_gap_at_N_hi"] = None
        if p["C_uF"] == 195:
            p["V0_over_rated"] = V0 / V_RATED
            p["E_over_rated"] = p["E_kJ"] * 1e3 / E_RATED
        p["V0_in_FLASH_range"] = bool(V_MIN - 1 <= V0 <= V_MAX)
    wcsv("switch_points.csv", pts)

    out = {"rated_kA_per_gap": I_RATED / 1e3, "imbalance_hi": IMB, "L_ext_breech_short_nH": L_EXT * 1e9,
           "rungs": {}}
    for r in ("R2", "R4", "R3b", "R3a"):
        P = [p for p in pts if p["rung"] == r]
        fav = [p for p in P if p["favourable"]]
        Iop_max = max(p["I_op_kA"] for p in P)
        Iop_fav = max(p["I_op_kA"] for p in fav)
        n_lo, n_hi = ngaps(Iop_fav * 1e3), ngaps((1 + IMB) * Iop_max * 1e3)
        Ifault = max(p["I_fault_kA"] for p in P)
        shots = CAMPAIGN[r]
        q_lo = min(p["Q_shot_C_lo"] for p in P)
        q_hi = max(p["Q_shot_C_hi"] for p in P)
        out["rungs"][r] = {
            "I_op_kA_range": [min(p["I_op_kA"] for p in P), Iop_max], "I_op_kA_favourable_max": Iop_fav,
            "I_fault_kA_max": Ifault, "gaps_needed": [n_lo, n_hi],
            "fault_over_rating_per_gap_at_N_hi": Ifault / (n_hi * I_RATED / 1e3),
            "V0_kV_range": [min(p["V0_kV"] for p in P), max(p["V0_kV"] for p in P)],
            "E_kJ_range": [min(p["E_kJ"] for p in P), max(p["E_kJ"] for p in P)],
            "V_reverse_kV_max": max(p["V_reverse_kV"] for p in P),
            "k_range": [min(p["k"] for p in P), max(p["k"] for p in P)],
            "Q_shot_C_range": [q_lo, q_hi],
            "campaign_shots": list(shots),
            "gap_services_per_campaign": [q_lo * shots[0] / (Q_SERVICE * n_hi), q_hi * shots[1] / (Q_SERVICE * n_lo)]}
    # R2 alternatives: what one gap would need (review: 2.3-5.3 kV, below the 5 kV floor)
    r2 = {}
    for R in (3e-3, 25e-3):
        per_kV = rlc(C_BANK, 100e-9, R, 1e3)["I_peak_A"]
        r2[f"V0_kV_for_100kA_at_100nH_{R*1e3:.0f}mohm"] = I_RATED / per_kV
        lo_, hi_ = 100e-9, 5e-6
        for _ in range(60):
            mid = 0.5 * (lo_ + hi_)
            if rlc(C_BANK, mid, R, V_MIN)["I_peak_A"] > I_RATED:
                lo_ = mid
            else:
                hi_ = mid
        r2[f"L_nH_for_100kA_at_5kV_{R*1e3:.0f}mohm"] = 0.5 * (lo_ + hi_) * 1e9
    Lone = r2["L_nH_for_100kA_at_5kV_3mohm"] * 1e-9
    r2["k_prior_one_gap_dummy"] = [rlc(C_BANK, Lone, 25e-3, V_MIN)["k_reversal"], rlc(C_BANK, Lone, 3e-3, V_MIN)["k_reversal"]]
    r2["k_prior_100nH"] = [rlc(C_BANK, 100e-9, 25e-3, V_MIN)["k_reversal"], rlc(C_BANK, 100e-9, 3e-3, V_MIN)["k_reversal"]]
    out["r2_one_gap_alternative"] = r2
    # reversal gate (issue E): bank voltages, reverse voltages and energy against the nameplate
    bank = [p for p in pts if p["C_uF"] == 195]
    out["bank_reversal"] = {
        "V0_kV_max": max(p["V0_kV"] for p in bank), "V0_over_rated_max": max(p["V0_over_rated"] for p in bank),
        "E_kJ_max": max(p["E_kJ"] for p in bank), "E_over_rated_max": max(p["E_over_rated"] for p in bank),
        "k_max": max(p["k"] for p in bank), "V_reverse_kV_max": max(p["V_reverse_kV"] for p in bank),
        "reverse_over_rated_V_max": max(p["V_reverse_kV"] for p in bank) / (V_RATED / 1e3),
        "nameplate": {"V_kV": V_RATED / 1e3, "E_kJ": E_RATED / 1e3, "reversal": "not stated"},
        "gate": "measure or obtain a reversal rating before R2 fires; charger program input hard-limited and an "
                "overvoltage comparator trips the dump relay (bank_195uF group row)"}
    # allocation: the pulsed platform group carries one gap; extras are bought per rung in ladder order.
    # 'need': each rung buys the gaps its own operating envelope needs (R2 at 5 kV on 100 nH needs 2-3).
    # 'r4pays': R2 stays on one gap by ringing a >= 442 nH dummy at 5 kV; R4 then buys all its extras.
    # Gaps are re-wired between rungs, so a later rung only pays for gaps above the count already bought.
    order = ["R2", "R4", "R3a", "R3b"]
    alloc = {}
    for mode in ("need", "r4pays"):
        have = [1, 1]
        a = {}
        for r in order:
            need = list(out["rungs"][r]["gaps_needed"])
            if mode == "r4pays" and r == "R2":
                need = [1, 1]            # R2 rings a dummy of >= L_one_gap at 5 kV on one gap
            ex = [max(0, need[i] - have[i]) for i in (0, 1)]
            have = [max(have[i], need[i]) for i in (0, 1)]
            a[r] = {"extra_gaps_ladder": ex, "extra_gaps_alone": [need[0] - 1, need[1] - 1]}
        alloc[mode] = a
    out["allocation"] = alloc
    wjson("switch.json", out)
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=1))
