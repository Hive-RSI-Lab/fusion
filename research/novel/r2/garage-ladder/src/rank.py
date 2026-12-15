"""Information per dollar ranking of the rungs, Q_sci/Q_eng per rung, and rank stability. [N]

Information: for each rung the decisive measured quantity has a prior width W_prior (decades for
yields, linear for the ring-back ratio k). The campaign gives a posterior width W_post from counting
statistics (counting.json source terms and rates), shot-to-shot scatter and a calibration systematic.
Expected bits = mean over the lo/nom/hi source scenarios of log2(W_prior / W_post).
If a scenario gives < N_UL counts in the whole campaign, the result is an upper limit and W_post is the
width between the prior's low edge and that limit.

Value = relevance weight x bits / marginal cost (kCAD). Weights: 'gate' (decides a round-1/2 family's
decisive question) = 1, 'commissioning' (R2: the circuit half of a gate, it settles k but not whether the
family works; review issue B) = w_com, 'calibration' = w_cal, 'training' = w_tr, all scanned.
Cost bases: alone on the existing lab, ladder marginal; each under two allocations of the parallel spark
gaps (switch.py): 'need' (each rung pays for the gaps its own envelope needs) and 'r4pays' (R2 stays on one
gap with a long dummy, R4 pays every extra gap).
Width convention: p10-p90, i.e. 2 x 1.2816 sigma.
"""
import itertools
import numpy as np
from common import rjson, wjson, wcsv, E_PER_NEUTRON_J
from rungs import registry
from pinch import rlc

Z90 = 1.2815515655446004
N_UL = 10.0                       # counts needed for a measurement rather than an upper limit [A]
SIG_SYS = (0.15, 0.30, 0.50)      # absolute efficiency systematic, ln units [A] (bubble/He-3 cross-cal 15-50 %)
W_CAL = (0.1, 0.3, 0.5)           # relevance weight of a calibration rung [A]
W_TR = (0.03, 0.1, 0.2)           # relevance weight of a training rung [A]
W_COM = (0.3, 0.5, 1.0)           # relevance weight of the commissioning rung R2 [A] (review B; 1.0 = old gate weight)
BASES = ("alone_on_existing_lab_cad", "ladder_marginal_cad",
         "alone_on_existing_lab_cad_r4pays", "ladder_marginal_cad_r4pays")
ETA_DRV = (0.5, 0.9)              # wall-plug to stored/beam energy [A]
ETA_TH = (0.33, 0.45)             # thermal to electric [A]
K_SIG_SHOT = 0.02                 # Rogowski/divider per-shot uncertainty on k [A]
K_SYS = (0.005, 0.01, 0.03)       # calibration systematic on k, absolute [A]

TIER = {"R0": "calibration", "R1": "calibration", "R2": "commissioning", "R3a": "calibration", "R3b": "calibration",
        "R4": "gate", "R5": "training", "Orbitron": "training"}
WHY = {
    "R0": "He-3 efficiency and fusor n/J: the absolute scale every later neutron number hangs on",
    "R1": "beam-target thick-target yield model (stopping + loading) used by beam-driven and hot-ion families",
    "R2": "ring-back recovery fraction k vs circuit resistance: r1 #1 decisive question, circuit half",
    "R3a": "pulsed detector timing/efficiency on a device with a published yield (PF-400J class); focus-jets-ct track",
    "R3b": "DPF yield at 3.5 kJ on the shared bank; focus-jets-ct track",
    "R4": "SFS yield at 100-150 kA (exponent n) and column stability during current ramp-down: r1 #1 and #10",
    "R5": "CIV clamp only; ions unmagnetised so no centrifugal confinement information (mirror.py)",
    "Orbitron": "IEC variant; family killed in r1 (Polywell/cusp row), same yield class as the fusor",
}


def width_dec(sig_ln):
    return 2 * Z90 * sig_ln / np.log(10)


def yield_bits(prior_lo, prior_hi, S_list, counts_per_unit, units, scatter, sig_sys):
    """Expected bits on log10(source) for the three source scenarios."""
    Wp = np.log10(prior_hi / prior_lo)
    out = []
    for S, c in zip(S_list, counts_per_unit):
        Ntot = c * units
        if Ntot < N_UL:
            S_ul = S * N_UL / max(Ntot, 1e-300)
            Wpost = max(np.log10(max(S_ul, prior_lo) / prior_lo), width_dec(sig_sys))
        else:
            sig = np.sqrt(1.0 / Ntot + (scatter ** 2 / units if scatter else 0.0) + sig_sys ** 2)
            Wpost = width_dec(sig)
        out.append(max(np.log2(Wp / Wpost), 0.0))
    return float(np.mean(out)), [float(x) for x in out], float(Wp)


def counts(cnt, rung, reg):
    """Counts per unit (s or shot) at the nominal detector config for lo/nom/hi sources."""
    c = cnt[rung]["nominal_kappa3_bkg0.03"]
    return [c[k]["rate"] for k in ("lo", "nom", "hi")]


def info(reg, cnt, pn, dd, sig_sys, k_sys):
    I = {}
    for r in ("R0", "Orbitron"):
        S = reg[r]["S"]; hrs = reg[r]["campaign"]["hours"][1] * 3600
        b, per, Wp = yield_bits(S[0], S[2], S, counts(cnt, r, reg), hrs, 0.0, sig_sys)
        I[r] = dict(bits=b, per_scenario=per, prior_width=Wp, unit="decades of n/s")
    S = reg["R1"]["S"]; hrs = reg["R1"]["campaign"]["hours"][1] * 3600
    lo, hi = dd["r1_at_40kV_10mA"]["p10_p90_n_per_s"]
    b, per, Wp = yield_bits(lo, hi, S, counts(cnt, "R1", reg), hrs, 0.0, sig_sys)
    I["R1"] = dict(bits=b, per_scenario=per, prior_width=Wp, unit="decades of n/s (p10-p90 of the model prior)")
    for r, sc in (("R3a", 0.75), ("R3b", 0.75)):
        S = reg[r]["S"]; sh = reg[r]["campaign"]["shots"][1]
        cps = counts(cnt, r, reg)
        b, per, Wp = yield_bits(S[0], S[2], S, cps, sh, sc, sig_sys)
        I[r] = dict(bits=b, per_scenario=per, prior_width=Wp, unit="decades of n/shot", scatter_ln=sc)
    # R4 (review C): the prior is the yield at a fixed 100 kA pinch over exponent and FuZE anchor; the source
    # scenarios are the 100 kA lo / nominal / hi yields. Counts per shot scale from the registry scenarios.
    S = reg["R4"]["S"]; sh = reg["R4"]["campaign"]["shots"][1]
    lo100, hi100 = pn["r4"]["Y_100kA_range"]
    S100 = [lo100, pn["r4"]["Y_100kA_n4.9"], hi100]
    cps = [c * s1 / s0 for c, s1, s0 in zip(counts(cnt, "R4", reg), S100, S)]
    b, per, Wp = yield_bits(lo100, hi100, S100, cps, sh, 0.75, sig_sys)
    I["R4"] = dict(bits=b, per_scenario=per, prior_width=Wp, unit="decades of n/shot at a 100 kA pinch",
                   scatter_ln=0.75, S_100kA=S100)
    # R4 stability: one binary outcome (column holds / disrupts during ramp-down), observable on B-dot
    # whether or not neutrons are seen; prior p = 0.5 -> 1 bit [A]
    I["R4"]["bits_yield"] = I["R4"]["bits"]
    I["R4"]["bits"] += 1.0
    I["R4"]["bits_stability"] = 1.0
    # R2: k at L = 100 nH over the resistance prior; posterior from N shots and k systematic
    C = 195e-6
    R_lo, R_hi = pn["r2"]["resistance_prior_mohm"]
    k_hi = rlc(C, 100e-9, R_lo * 1e-3, 5e3)["k_reversal"]
    k_lo = rlc(C, 100e-9, R_hi * 1e-3, 5e3)["k_reversal"]
    N = 50
    sk = np.sqrt(K_SIG_SHOT ** 2 / N + k_sys ** 2)
    Wp = k_hi - k_lo
    I["R2"] = dict(bits=float(np.log2(Wp / (2 * Z90 * sk))), prior_width=Wp, unit="k (linear)",
                   k_prior=[k_lo, k_hi], E_return_prior=[k_lo ** 2, k_hi ** 2], shots=N)
    # one-gap R2 (r4pays allocation): the dummy is lengthened until 5 kV gives 100 kA, so k is measured on a
    # circuit unlike R4's; the prior over the same resistance range is narrower (switch.json)
    kp = rjson("switch.json")["r2_one_gap_alternative"]["k_prior_one_gap_dummy"]
    I["R2"]["bits_one_gap_dummy"] = float(max(np.log2((kp[1] - kp[0]) / (2 * Z90 * sk)), 0.0))
    I["R2"]["k_prior_one_gap_dummy"] = kp
    # R5: CIV clamp voltage; prior factor 3 either way on onset in a partly magnetised plasma [A], 10 % posterior
    I["R5"] = dict(bits=float(np.log2(2 * np.log10(3) / width_dec(0.10))), prior_width=2 * np.log10(3),
                   unit="decades of V_clamp", note="no confinement bits: gap/rho_i < 3 for every design")
    return I


def qeng(reg, dd, pn):
    Q = {}
    for r in ("R0", "Orbitron"):
        S, P = reg[r]["S"], reg[r]["P_in_W"]
        Q[r] = [S[0] / P[2], S[1] / P[1], S[2] / P[0]]
    S = reg["R1"]["S"]
    Q["R1"] = [S[0] / 400, S[1] / 400, S[2] / 400]
    for r in ("R3a", "R3b", "R4"):
        S, E = reg[r]["S"], reg[r]["E_shot_J"]
        Q[r] = [S[0] / E, S[1] / E, S[2] / E]
    out = {}
    for r, nJ in Q.items():
        qs = [x * E_PER_NEUTRON_J for x in nJ]
        out[r] = {"n_per_J": nJ, "Q_sci": qs,
                  "Q_eng": [qs[0] * ETA_DRV[0] * ETA_TH[0], qs[1] * np.mean(ETA_DRV) * np.mean(ETA_TH),
                            qs[2] * ETA_DRV[1] * ETA_TH[1]]}
    out["R1"]["model_uncapped_n_per_J"] = dd["r1_at_40kV_10mA"]["n_per_J_range"]
    out["R4"]["n_per_J_100kA_model"] = pn["r4"]["n_per_J_100kA"]
    return out


def score_table(I, bom, w_cal, w_tr, cost_key, cost_idx, w_com=W_COM[1]):
    W = {"gate": 1.0, "commissioning": w_com, "calibration": w_cal, "training": w_tr}
    rows = []
    for r in I:
        c = bom[r][cost_key]
        cost = c[cost_idx] if cost_idx in (0, 1) else float(np.sqrt(c[0] * c[1]))
        b = I[r]["bits_one_gap_dummy"] if (r == "R2" and cost_key.endswith("_r4pays")) else I[r]["bits"]
        rows.append((r, W[TIER[r]] * b / (cost / 1000.0)))
    rows.sort(key=lambda x: -x[1])
    return rows


def run():
    reg = registry()
    cnt = rjson("counting.json"); pn = rjson("pinch.json"); dd = rjson("ddphys.json"); bom = rjson("bom.json")
    I_nom = info(reg, cnt, pn, dd, SIG_SYS[1], K_SYS[1])
    Q = qeng(reg, dd, pn)
    rows = []
    WN = {"gate": 1.0, "commissioning": W_COM[1], "calibration": W_CAL[1], "training": W_TR[1]}
    for cost_key in BASES:
        st = score_table(I_nom, bom, W_CAL[1], W_TR[1], cost_key, "mid")
        for i, (r, v) in enumerate(st):
            rows.append({"cost_basis": cost_key, "rank": i + 1, "rung": r, "tier": TIER[r],
                         "bits": (I_nom[r]["bits_one_gap_dummy"] if (r == "R2" and cost_key.endswith("_r4pays"))
                                  else I_nom[r]["bits"]), "weight": WN[TIER[r]],
                         "cost_lo_cad": bom[r][cost_key][0], "cost_hi_cad": bom[r][cost_key][1],
                         "weighted_bits_per_kCAD": v, "what": WHY[r]})
    wcsv("rank_nominal.csv", rows)
    # stability scan
    rungs = list(I_nom)
    stab = {c: {r: [] for r in rungs} for c in BASES}
    top = {c: {} for c in stab}
    npts = 0
    cache = {}
    for ss, ks, wc, wt, wm, ci in itertools.product(SIG_SYS, K_SYS, W_CAL, W_TR, W_COM, (0, 1)):
        if (ss, ks) not in cache:
            cache[(ss, ks)] = info(reg, cnt, pn, dd, ss, ks)
        I = cache[(ss, ks)]
        for c in stab:
            st = score_table(I, bom, wc, wt, c, ci, wm)
            for i, (r, _) in enumerate(st):
                stab[c][r].append(i + 1)
            top[c][st[0][0]] = top[c].get(st[0][0], 0) + 1
        npts += 1
    stab_rows = []
    nom_rank = {(x["cost_basis"], x["rung"]): x["rank"] for x in rows}
    for c in stab:
        for r in rungs:
            a = np.array(stab[c][r])
            stab_rows.append({"cost_basis": c, "rung": r, "nominal_rank": nom_rank[(c, r)], "best": int(a.min()),
                              "worst": int(a.max()), "frac_at_nominal": float(np.mean(a == nom_rank[(c, r)])),
                              "frac_top3": float(np.mean(a <= 3))})
    wcsv("rank_stability.csv", stab_rows)
    # gate-only ranking (calibration and training weights set to zero): which reactor-relevant rung buys most
    gate = sorted([(r, I_nom[r]["bits"] / (np.sqrt(np.prod(bom[r]["alone_on_existing_lab_cad"])) / 1000))
                   for r in rungs if TIER[r] in ("gate", "commissioning")], key=lambda x: -x[1])
    # packages bought together (shared platform), cost = sum of ladder marginals in ladder order
    pk = []
    for name, members in (("R2+R4 (r1 #1 bench test)", ["R2", "R4"]), ("R0+R1 (fusor add-ons)", ["R0", "R1"]),
                          ("R2+R4+R3b", ["R2", "R4", "R3b"]), ("R0+R1+R2+R4 (recommended)", ["R0", "R1", "R2", "R4"])):
        wb = sum(WN[TIER[m]] * I_nom[m]["bits"] for m in members)
        lo = sum(bom[m]["ladder_marginal_cad_by_scenario"][0] for m in members)
        hi = sum(bom[m]["ladder_marginal_cad_by_scenario"][1] for m in members)
        pk.append({"package": name, "weighted_bits": wb, "cost_lo_cad": lo, "cost_hi_cad": hi,
                   "weighted_bits_per_kCAD": wb / (np.sqrt(lo * hi) / 1000)})
    wcsv("rank_packages.csv", pk)
    qrows = [{"rung": r, "n_per_J_lo": v["n_per_J"][0], "n_per_J_nom": v["n_per_J"][1], "n_per_J_hi": v["n_per_J"][2],
              "Q_sci_lo": v["Q_sci"][0], "Q_sci_nom": v["Q_sci"][1], "Q_sci_hi": v["Q_sci"][2],
              "Q_eng_lo": v["Q_eng"][0], "Q_eng_nom": v["Q_eng"][1], "Q_eng_hi": v["Q_eng"][2]} for r, v in Q.items()]
    wcsv("q_by_rung.csv", qrows)
    # R4 alone-basis score at the review's +1 / +3 extra-gap cases, and R4 rank-1 share over every basis
    r4_ladder_by_gaps = {}
    for n in (0, 1, 2, 3):
        c = [bom["R4"]["ladder_marginal_cad"][i] - bom["R4"]["extra_gap_cad_ladder"][i]
             + n * bom["extra_gap_unit_cad"][i] for i in (0, 1)]
        r4_ladder_by_gaps[n] = {"cost_cad": c, "score": I_nom["R4"]["bits"] / (np.sqrt(c[0] * c[1]) / 1000)}
    r4_top = {c: top[c].get("R4", 0) / npts for c in BASES}
    out = {"info_nominal": I_nom, "Q": Q, "rank_nominal": rows, "stability": stab_rows,
           "R4_ladder_score_by_extra_gaps": r4_ladder_by_gaps, "R4_rank1_share_by_basis": r4_top,
           "top_pick_counts": top, "packages": pk, "scan_points": npts, "gate_only_alone": gate,
           "assumptions": {"N_UL": N_UL, "SIG_SYS": SIG_SYS, "W_CAL": W_CAL, "W_TR": W_TR, "ETA_DRV": ETA_DRV,
                           "ETA_TH": ETA_TH, "K_SIG_SHOT": K_SIG_SHOT, "K_SYS": K_SYS, "R2_shots": 50, "W_COM": W_COM,
                           "bases": BASES,
                           "scatter_ln_pulsed": 0.75, "R4_stability_prior_bits": 1.0}}
    wjson("rank.json", out)
    return out


if __name__ == "__main__":
    o = run()
    for r, v in o["info_nominal"].items():
        print(f"{r:9s} bits {v['bits']:.2f}  prior {v['prior_width']:.3g} {v['unit']}  {v.get('per_scenario','')}")
    for x in o["rank_nominal"]:
        print(f"{x['cost_basis'][:6]} #{x['rank']} {x['rung']:9s} {x['weighted_bits_per_kCAD']:.3f}")
    for x in o["stability"]:
        print(x)
    print(o["packages"]); print(o["info_nominal"]["R2"])
    print(o["top_pick_counts"], o["gate_only_alone"])
    for r, v in o["Q"].items():
        print(r, ["%.2g" % q for q in v["n_per_J"]], ["%.2g" % q for q in v["Q_sci"]], ["%.2g" % q for q in v["Q_eng"]])
