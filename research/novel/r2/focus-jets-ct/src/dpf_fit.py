"""DPF neutron yield per joule: compile, fit (single and broken power law) with
bootstrap uncertainty, split beam-target / thermonuclear, extrapolate Q_sci and
Q_eng ceilings, and check FF-2B plasmoid numbers against Bosch-Hale."""
import csv, os, math
import numpy as np
from common import (DATA, save, sigv, q_eng, E_PER_DD_NEUTRON_J, E_PER_DT_NEUTRON_J,
                    MEV, KB_EV, E_PB, E_DDN, E_DDP)

rng = np.random.default_rng(20261214)


def load():
    rows = []
    with open(os.path.join(DATA, "dpf_yield.csv")) as f:
        for r in csv.DictReader(f):
            r["E_J"] = float(r["E_kJ"]) * 1e3
            r["I"] = float(r["Ipeak_MA"]) if r["Ipeak_MA"] else float("nan")
            r["Y"] = float(r["Y_n"]); r["err"] = float(r["Y_relerr"]); r["in_fit"] = int(r["in_fit"])
            rows.append(r)
    return rows


def ols(x, y):
    A = np.vstack([np.ones_like(x), x]).T
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ coef
    dof = max(len(x) - 2, 1)
    return coef, float(np.sqrt(res @ res / dof))


def broken(x, y, grid):
    """Continuous broken power law in log space; returns best (a, k1, k2, xb, sse)."""
    best = None
    for xb in grid:
        A = np.vstack([np.ones_like(x), np.minimum(x, xb), np.maximum(x - xb, 0)]).T
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        sse = float(((y - A @ coef) ** 2).sum())
        if best is None or sse < best[-1]:
            best = (coef[0], coef[1], coef[2], xb, sse)
    return best


def boot(fn, x, y, n=4000):
    out = []
    idx = np.arange(len(x))
    for _ in range(n):
        s = rng.choice(idx, len(idx), replace=True)
        if len(np.unique(x[s])) < 4:
            continue
        # also perturb each point by its own log error (measurement scatter)
        out.append(fn(x[s], y[s]))
    return np.array(out)


def main():
    rows = load()
    fit = [r for r in rows if r["in_fit"]]
    E = np.array([r["E_J"] for r in fit]); Y = np.array([r["Y"] for r in fit])
    x, y = np.log10(E), np.log10(Y)

    # --- table per device -------------------------------------------------
    table = []
    for r in rows:
        ypj = r["Y"] / r["E_J"]
        qdd = r["Y"] * E_PER_DD_NEUTRON_J / r["E_J"]
        table.append(dict(device=r["device"], E_kJ=r["E_J"] / 1e3, Ipeak_MA=r["I"], Y=r["Y"],
                          Y_relerr=r["err"], kind=r["kind"], in_fit=r["in_fit"],
                          n_per_J=ypj, Q_DD=qdd,
                          Q_DT_equiv_lo=qdd * 80 * E_PER_DT_NEUTRON_J / E_PER_DD_NEUTRON_J,
                          Q_DT_equiv_hi=qdd * 250 * E_PER_DT_NEUTRON_J / E_PER_DD_NEUTRON_J,
                          source=r["source"]))

    # --- single power law Y = A E^k ----------------------------------------
    (a1, k1), s1 = ols(x, y)
    b1 = boot(lambda xx, yy: ols(xx, yy)[0], x, y)
    k_ci = np.percentile(b1[:, 1], [2.5, 50, 97.5])

    # --- broken power law --------------------------------------------------
    grid = np.linspace(np.log10(3e3), np.log10(5e5), 120)
    bp = broken(x, y, grid)
    sse_single = float(((y - (a1 + k1 * x)) ** 2).sum())
    n = len(x)
    # F-test-like comparison and BIC
    bic_single = n * math.log(sse_single / n) + 2 * math.log(n)
    bic_broken = n * math.log(bp[4] / n) + 4 * math.log(n)
    # parametric bootstrap: keep the device set, redraw each log-yield from its
    # own error plus the intrinsic scatter of the broken fit (n=11 is too few
    # for a case-resampling bootstrap of a 4-parameter model)
    errs = np.array([r["err"] for r in fit])
    A_b = np.vstack([np.ones_like(x), np.minimum(x, bp[3]), np.maximum(x - bp[3], 0)]).T
    yhat = A_b @ np.array(bp[:3])
    s_int = math.sqrt(max(bp[4] / max(n - 4, 1) - np.mean(np.log10(1 + errs) ** 2), 0.0))
    sig = np.sqrt(np.log10(1 + errs) ** 2 + s_int ** 2)
    bb = np.array([broken(x, yhat + rng.normal(0, sig), grid)[:4] for _ in range(2000)])
    bb_case = boot(lambda xx, yy: np.array(broken(xx, yy, grid)[:4]), x, y, n=2000)
    k_lo_ci = np.percentile(bb[:, 1], [2.5, 16, 50, 84, 97.5])
    k_hi_ci = np.percentile(bb[:, 2], [2.5, 16, 50, 84, 97.5])
    Eb_ci = 10 ** np.percentile(bb[:, 3], [2.5, 16, 50, 84, 97.5])

    # sensitivity: include SPEED-2 and envelope
    allE = np.array([r["E_J"] for r in rows]); allY = np.array([r["Y"] for r in rows])
    bp_all = broken(np.log10(allE), np.log10(allY), grid)

    # --- Y vs Ipeak ------------------------------------------------------------
    fI = [r for r in fit if not math.isnan(r["I"])]
    xi = np.log10([r["I"] for r in fI]); yi = np.log10([r["Y"] for r in fI])
    (aI, kI), sI = ols(xi, yi)
    bI = boot(lambda xx, yy: ols(xx, yy)[0], xi, yi)
    kI_ci = np.percentile(bI[:, 1], [2.5, 50, 97.5])

    # --- extrapolation ceilings ----------------------------------------------
    def Y_broken(EJ, a=bp[0], ka=bp[1], kb=bp[2], xb=bp[3]):
        lx = np.log10(EJ)
        return 10 ** (a + ka * np.minimum(lx, xb) + kb * np.maximum(lx - xb, 0))

    def Y_low_unbroken(EJ):
        return 10 ** (bp[0] + bp[1] * np.log10(EJ))

    def Y_lee08(EJ):  # Lee: Y ~ E^0.8 above the break (OSTI 21294359)
        lx = np.log10(EJ); xb = bp[3]
        return 10 ** (bp[0] + bp[1] * np.minimum(lx, xb) + 0.8 * np.maximum(lx - xb, 0))

    Es = np.logspace(5, 10, 51)
    scen = {}
    for name, fn in [("broken_fit", Y_broken), ("lee_E0.8", Y_lee08), ("unbroken_low_slope", Y_low_unbroken)]:
        Ydd = fn(Es)
        qdd = Ydd * E_PER_DD_NEUTRON_J / Es
        # D-T: beam-target neutron ratio 80-250 (assumption scanned)
        qdt_hi = qdd * 250 * E_PER_DT_NEUTRON_J / E_PER_DD_NEUTRON_J
        def E_for(q):
            j = np.where(q >= 1)[0]
            return float(Es[j[0]]) if len(j) else None
        scen[name] = dict(E_J=Es, Q_DD=qdd, Q_DT_x250=qdt_hi,
                          E_breakeven_DD_J=E_for(qdd), E_breakeven_DT_x250_J=E_for(qdt_hi))

    # Q_eng at the best measured D-D point converted to D-T (x250) - ceiling
    best = max(table, key=lambda t: t["Q_DD"])
    qdt_best = best["Q_DT_equiv_hi"]
    qe_dt = q_eng(1.0, 1.0, qdt_best, 0.8)
    qe_zero = q_eng(1.0, 1.0, 0.0, 0.8)
    qe_dt_rec = q_eng(1.0, 1.0, qdt_best, 0.8, r=0.8)
    qe_zero_rec = q_eng(1.0, 1.0, 0.0, 0.8, r=0.8)

    # --- beam-target / thermonuclear split ----------------------------------
    split = dict(
        f_TN_central=0.15, f_TN_upper=0.70,
        note="central from Moo et al. (via Soto) 15:85 TN:BT; upper bound = FN-II isotropic pedestal 70%; Lee code: TN negligible",
        FF2B_TN_central=0.15 * 2.2e11, FF2B_TN_upper=0.70 * 2.2e11,
        Q_DD_TN_FF2B_central=0.15 * 2.2e11 * E_PER_DD_NEUTRON_J / 60e3,
        Q_DD_TN_FF2B_upper=0.70 * 2.2e11 * E_PER_DD_NEUTRON_J / 60e3)

    # --- FF-2B plasmoid consistency (Bosch-Hale) ------------------------------
    n_ff = 3e25; T = 70.0; tau = 60e-9; Epl = 0.13 * 60e3
    V = Epl / (3 * n_ff * T * 1e3 * KB_EV)  # Ti = Te -> 3 n_ff T
    Ytn = 0.5 * n_ff * n_ff * sigv("DDn", T) * V * tau
    ff = dict(n_m3=n_ff, T_keV=T, tau_s=tau, E_plasmoid_J=Epl, V_m3=V,
              r_equiv_sphere_mm=(3 * V / (4 * math.pi)) ** (1 / 3) * 1e3,
              Y_TN_if_all_plasmoid=Ytn, Y_measured=2.2e11, ratio=Ytn / 2.2e11,
              max_TN_volume_fraction=2.2e11 / Ytn,
              note="stated n,T,tau over the whole 13% plasmoid energy overpredict yield; parameters hold in <=1/ratio of it")

    # --- p-B11 at LPP goal ---------------------------------------------------
    pb = []
    for sv in (2e-22, 4e-22, 5e-22):
        nn = 1e29; Ti = 600e3 * KB_EV; t = 6e-9
        Q = nn * sv * E_PB * MEV * t / (6 * Ti)  # n_p=n_B=n/2, ions only
        pb.append(dict(sigv_m3s=sv, Q_plasmoid_ions_only=Q, Q_sci_with_13pct_coupling=0.13 * Q))

    out = dict(
        n_points_fit=int(len(x)), devices=table,
        single_power_law=dict(log10A=a1, k=k1, k_CI95=k_ci, rms_dex=s1, sse=sse_single, BIC=bic_single),
        broken_power_law=dict(log10A=bp[0], k_low=bp[1], k_high=bp[2], E_break_J=10 ** bp[3],
                              pct_2p5_16_50_84_97p5=dict(k_low=k_lo_ci, k_high=k_hi_ci, E_break_J=Eb_ci), sse=bp[4], BIC=bic_broken),
        broken_case_bootstrap_CI95=dict(k_low=np.percentile(bb_case[:, 1], [2.5, 50, 97.5]),
                                        k_high=np.percentile(bb_case[:, 2], [2.5, 50, 97.5]),
                                        E_break_J=10 ** np.percentile(bb_case[:, 3], [2.5, 50, 97.5])),
        intrinsic_scatter_dex=s_int,
        broken_incl_SPEED2_envelope=dict(k_low=bp_all[1], k_high=bp_all[2], E_break_J=10 ** bp_all[3]),
        Y_vs_Ipeak=dict(log10A=aI, k=kI, k_CI95=kI_ci, rms_dex=sI, n=len(xi)),
        extrapolation=scen,
        best_measured=dict(device=best["device"], Q_DD=best["Q_DD"], Q_DT_equiv_x250=qdt_best,
                           Q_eng_DT_x250_no_recovery=qe_dt, Q_eng_zero_fusion=qe_zero,
                           Q_eng_DT_x250_r08=qe_dt_rec, Q_eng_zero_fusion_r08=qe_zero_rec,
                           fusion_contribution_to_Q_eng=qe_dt - qe_zero),
        beam_target_split=split, FF2B_check=ff, pB11_goal=pb)
    p = save("dpf_fit.json", out)
    with open(os.path.join(os.path.dirname(p), "dpf_table.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["device", "E_kJ", "Ipeak_MA", "Y", "n_per_J", "Q_DD", "Q_DT_x80", "Q_DT_x250", "in_fit"])
        for t in table:
            w.writerow([t["device"], t["E_kJ"], t["Ipeak_MA"], f"{t['Y']:.3g}", f"{t['n_per_J']:.3g}",
                        f"{t['Q_DD']:.3g}", f"{t['Q_DT_equiv_lo']:.3g}", f"{t['Q_DT_equiv_hi']:.3g}", t["in_fit"]])
    print(f"single k={k1:.3f} CI{np.round(k_ci,3)} rms={s1:.2f} dex")
    print(f"broken k_low={bp[1]:.2f} CI{np.round(k_lo_ci,2)} k_high={bp[2]:.2f} CI{np.round(k_hi_ci,2)} Eb={10**bp[3]/1e3:.1f} kJ CI{np.round(Eb_ci/1e3,1)}")
    print(f"intrinsic scatter {s_int:.3f} dex")
    print(f"BIC single {bic_single:.2f} broken {bic_broken:.2f}; incl SPEED2/env k_high={bp_all[2]:.2f}")
    print(f"Y~I^{kI:.2f} CI{np.round(kI_ci,2)}")
    for k, v in scen.items():
        print(k, "E for DD breakeven", v["E_breakeven_DD_J"], "DT x250", v["E_breakeven_DT_x250_J"])
    print("best", best["device"], f"Q_DD={best['Q_DD']:.2e} QDTx250={qdt_best:.2e} Qeng={qe_dt:.4f} (zero-fusion {qe_zero:.4f})")
    print(f"FF-2B TN check: V={V:.2e} m3 r={ff['r_equiv_sphere_mm']:.2f} mm Ytn={Ytn:.2e} ratio={Ytn/2.2e11:.1f}")
    print("pB", [round(d["Q_sci_with_13pct_coupling"], 3) for d in pb])


if __name__ == "__main__":
    main()
