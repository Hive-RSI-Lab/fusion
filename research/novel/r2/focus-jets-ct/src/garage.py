"""D-D garage plasma focus: yield-per-joule milestone and counting statistics.

Device: UNU/ICTP-class Mather focus, 30 uF, 12-15 kV (2.2-3.4 kJ), D2 at 2-4 torr.
Fuel: deuterium only (no tritium is ever loaded; the d(d,p)t branch makes trace
tritium in the fill gas, quantified below).

Counting model: Tarifeno-Saldivia et al. (arXiv 1110.2500) eq. 16 for a moderated
3He proportional counter in the pulsed (pile-up) regime:
  dY/Y = sqrt( (djc/jc)^2 + f0*jc*f4pi/Y4pi + (a*dB*jc*f4pi/Y4pi)^2 )
with jc = 14.2 +- 0.1 n/count, f4pi = 20.45 (14-40 cm), f0 = 1.065 [M].
"""
import json, math, os
import numpy as np
from common import save, RES

JC, DJC, F4PI, F0 = 14.2, 0.1, 20.45, 1.065          # [M] arXiv 1110.2500 Tables 3-4
PAPER_CLAIMS = {1e5: 0.10, 1e4: 0.20, 2e3: 0.40}      # [M] "<10%", "order 20%", "<40%"
H10 = [300e-12, 400e-12, 450e-12]                     # Sv cm^2, fluence-to-H*(10) for ~2.45 MeV [assumption, scanned]
PUBLIC_LIMIT_SV = 1e-3                                # 1 mSv/yr public dose limit [assumption: ICRP-style limit]
FNII = dict(Y=1.66e8, dY=0.14e8, n=65)                # [M] Soto et al. (scielo bjp) average of 65 shots
UNU = dict(E_J=2.9e3, Y=1e8)                          # [M] UNU/ICTP PFF benchmark (Lee, plasmafocus.net)
T_HALF_T_S = 12.32 * 3.156e7                          # tritium half-life


def rel_err(Y4pi, aDB=0.0, jc=JC, f4pi=F4PI, f0=F0, scale=1.0):
    """scale = (r/r_ref)^2 when the detector is moved out (f4pi grows as r^2) [N]."""
    k = jc * f4pi * scale
    return math.sqrt((DJC / JC) ** 2 + f0 * k / Y4pi + (aDB * k / Y4pi) ** 2)


def detection_limit(aDB, scale=1.0, z=3.0):
    """Smallest Y4pi with Y/sigma_Y >= z (counting + noise only)."""
    lo, hi = 1.0, 1e12
    for _ in range(200):
        m = math.sqrt(lo * hi)
        if 1 / rel_err(m, aDB, scale=scale) >= z:
            hi = m
        else:
            lo = m
    return hi


def power_mc(cvt, mu_over_m, N, trials=4000, seed=12345):
    """P(one-sided 95 % t lower bound on the mean of N lognormal shots >= milestone).
    Shots: lognormal with mean mu_over_m (milestone = 1) and CV cvt [N, fixed seed]."""
    from scipy import stats
    rng = np.random.default_rng(seed)
    s2 = math.log(1 + cvt ** 2)
    y = rng.lognormal(math.log(mu_over_m) - s2 / 2, math.sqrt(s2), size=(trials, N))
    lb = y.mean(1) - stats.t.ppf(0.95, N - 1) * y.std(1, ddof=1) / math.sqrt(N)
    return float((lb >= 1.0).mean())


def n_for_power_mc(cvt, mu_over_m, target):
    lo, hi = 2, 4
    while power_mc(cvt, mu_over_m, hi) < target:
        lo, hi = hi, hi * 2
    while hi - lo > 1:
        m = (lo + hi) // 2
        lo, hi = (lo, m) if power_mc(cvt, mu_over_m, m) >= target else (m, hi)
    return hi


def main():
    out = {}
    # 1. benchmark eq.16 against the paper's stated uncertainties (zero electrical noise)
    bench = []
    for Y, claim in PAPER_CLAIMS.items():
        for aDB in (0.0, 1.0, 3.0):
            e = rel_err(Y, aDB)
            bench.append(dict(Y4pi=Y, aDB_counts=aDB, rel_err=e, paper_bound=claim, within=e <= claim * 1.0 + 1e-9))
    out["benchmark_eq16"] = bench

    # 2. detection limits and detector placement for a 1e6-1e8 n/shot garage source
    out["detection_limit_3sigma"] = [dict(aDB_counts=a, scale=s, Y4pi_min=detection_limit(a, s))
                                     for a in (0.0, 1.0, 3.0, 10.0) for s in (1.0, 10.0, 100.0)]
    # scale 100 = detector 10x farther (e.g. 2.7 m instead of 0.27 m) to keep count rates sane at 1e8 n
    out["rel_err_at_1e8"] = {f"scale{s}": rel_err(1e8, 3.0, scale=s) for s in (1.0, 10.0, 100.0)}
    out["rel_err_at_1e6"] = {f"scale{s}": rel_err(1e6, 3.0, scale=s) for s in (1.0, 10.0, 100.0)}

    # 3. shot-to-shot scatter: FN-II
    cv_fnii = FNII["dY"] / FNII["Y"] * math.sqrt(FNII["n"])   # assumes +- is the standard error of the mean
    out["FNII_shot_CV"] = cv_fnii

    # 4. milestone: mean Y/E >= 3e4 n/J on ~3 kJ, with one-sided 95% lower bound
    E_garage = 0.5 * 30e-6 * 14e3 ** 2
    milestone = 3e4
    Y_m = milestone * E_garage
    d = json.load(open(os.path.join(RES, "dpf_fit.json")))
    bp = d["broken_power_law"]
    lx = math.log10(E_garage)
    Y_fit = 10 ** (bp["log10A"] + bp["k_low"] * min(lx, math.log10(bp["E_break_J"])))
    s_int = d["intrinsic_scatter_dex"]
    z = (math.log10(Y_m) - math.log10(Y_fit)) / s_int
    p_reach = 0.5 * math.erfc(z / math.sqrt(2))
    lee = json.load(open(os.path.join(RES, "lee_model.json")))["garage_scan"]
    lee14 = [g for g in lee if abs(g["V0_kV"] - 14) < 1e-6 and abs(g["P_torr"] - 3) < 1e-6][0]
    lee_range = [min(g["Yn_SawLee"] for g in lee if g["ok"]), max(g["Yn_SawLee"] for g in lee if g["ok"])]
    shots = []
    for cv in (0.3, 0.5, 0.68, 0.7):
        cvt = math.sqrt(cv ** 2 + rel_err(1e8, 3.0, scale=100.0) ** 2)
        n10 = math.ceil(cvt ** 2 / 0.1 ** 2)
        need, need80, mc = {}, {}, {}
        for mu_over_m in (1.1, 1.2, 1.5):
            # mu*(1 - 1.645*cvt/sqrt(N)) >= Y_m  ->  N >= (1.645*cvt/(1 - 1/mu_over_m))^2
            # This N only puts the EXPECTED lower bound on the milestone: ~50 % chance of a pass (review issue 4).
            need[f"true_mean_{mu_over_m}x_milestone"] = math.ceil((1.645 * cvt / (1 - 1 / mu_over_m)) ** 2)
            # 80 % power: add z_0.80 = 0.8416 to the one-sided 95 % z.
            n80 = math.ceil(((1.645 + 0.8416) * cvt / (1 - 1 / mu_over_m)) ** 2)
            need80[f"true_mean_{mu_over_m}x_milestone"] = n80
            mc[f"true_mean_{mu_over_m}x_milestone"] = dict(
                N_50pct_rule=need[f"true_mean_{mu_over_m}x_milestone"],
                P_pass_at_N_50pct_rule=power_mc(cvt, mu_over_m, need[f"true_mean_{mu_over_m}x_milestone"]),
                N_80pct_rule=n80, P_pass_at_N_80pct_rule=power_mc(cvt, mu_over_m, n80),
                N_80pct_MC=n_for_power_mc(cvt, mu_over_m, 0.8))
        shots.append(dict(shot_CV=cv, total_CV=cvt, shots_for_10pct_mean=n10, shots_to_claim_milestone_95=need,
                          shots_to_claim_milestone_95_with_80pct_power=need80, monte_carlo_check=mc))
    out["milestone"] = dict(E_bank_J=E_garage, Y_per_J=milestone, Y_needed=Y_m,
                            UNU_benchmark_Y_per_J=UNU["Y"] / UNU["E_J"],
                            fit_prediction_Y=Y_fit, fit_prediction_Y_per_J=Y_fit / E_garage,
                            fit_scatter_dex=s_int, P_reach_from_fit_population=p_reach,
                            lee_model_Y_14kV_3torr=lee14["Yn_SawLee"], lee_model_Ipeak_kA=lee14["Ipeak_kA"],
                            lee_over_measured_UNU=lee14["Yn_SawLee"] / UNU["Y"], lee_range_12_15kV_2_4torr=lee_range,
                            shots=shots)

    # 5. dose per shot, annual dose vs distance, tritium bred in the fill gas
    flu_1m = 1e8 / (4 * math.pi * 100.0 ** 2)
    dose = {f"h{int(h*1e12)}pSv": flu_1m * h for h in H10}
    out["dose"] = dict(fluence_per_cm2_at_1m_per_1e8n=flu_1m, Sv_per_shot_1e8n_at_1m=dose,
                       shots_per_year_to_1mSv={f"{r}m": PUBLIC_LIMIT_SV / (flu_1m * 400e-12 / r ** 2) for r in (1, 3, 5, 10)},
                       note="unshielded, isotropic point source; ignores room scatter (raises dose) and any shield (lowers it)")
    # d(d,p)t and d(d,n)3He branches are ~equal: ~1 triton per neutron
    T_per_shot = 1e8
    lam = math.log(2) / T_HALF_T_S
    out["tritium_bred"] = dict(atoms_per_shot=T_per_shot, Bq_per_shot=T_per_shot * lam,
                               Bq_after_1e4_shots=1e4 * T_per_shot * lam,
                               note="trace tritium made by D-D in the fill gas; no tritium is loaded")
    save("garage.json", out)
    for b in bench:
        if b["aDB_counts"] == 0:
            print(f"eq16 Y={b['Y4pi']:.0e}: {100*b['rel_err']:.1f}% (paper bound {100*b['paper_bound']:.0f}%)")
    print("FN-II shot CV", round(cv_fnii, 3))
    print("milestone", {k: v for k, v in out["milestone"].items() if k != "shots"})
    for s in shots:
        print(s)
    print("dose", out["dose"]); print("tritium", out["tritium_bred"])
    print("rel err at 1e8 / 1e6 (aDB 3):", out["rel_err_at_1e8"], out["rel_err_at_1e6"])
    print("3sigma limits:", [(x["aDB_counts"], x["scale"], f"{x['Y4pi_min']:.3g}") for x in out["detection_limit_3sigma"]])


if __name__ == "__main__":
    main()
