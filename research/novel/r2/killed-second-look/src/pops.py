"""(b) POPS: periodically oscillating plasma sphere as the pulsed salvage of Polywell / IEC.

Breathing Maxwellian in a harmonic electrostatic well phi(r) = phi0 (r/r0)^2 (Barnes & Nebel). Gaussian
cloud of rms width s(t): s^2 = s0^2 cos^2(w t) + s_c^2 sin^2(w t), T(t) = T_c (s_c/s)^2,
energy: T_c - T0 = m w^2 (s0^2 - s_c^2), m w^2 = 2 e phi0 / r0^2.

Three regimes, each with its own decisive limit:
  NN  non-neutral (the regime POPS was derived for and shown in, in the gridded IEC INS-e; also Penning fusion): ions are a
      minority in a uniform electron cloud n_e = 6 eps0 phi0 / (e r0^2). Cap: ion Coulomb self-energy at
      collapse <= f_sc x thermal energy.  Loss: electrons N_e e phi0 / tau_e.
  QN-hot  quasi-neutral, ions neutralised at collapse by converging (non-Boltzmann) injected electrons with
      n_h ~ r^-2, each re-injected at e phi0. Cap: hot-electron beta = 1 at the cusp radius r0.
  QN-cold quasi-neutral with cold Boltzmann electrons. Consistency needs T_e ln(C) < e phi0 (else the
      ambipolar hill cancels the well); the ions then drain into the cold electrons at the equilibration rate.
"""
import math
import numpy as np
from common import *

TH = np.linspace(0, math.pi, 4001)


def cycle(phi0_kV, r0, s_c, s0_frac=1 / 3, mu=2.5):
    """time-sampled breathing cloud over half a period (the density period)."""
    m = mu * amu
    mw2 = 2 * e * phi0_kV * 1e3 / r0 ** 2
    s0 = s0_frac * r0
    T_c = mw2 * (s0 ** 2 - s_c ** 2) / e / 1e3       # keV, cold at full expansion (max breathing)
    s = np.sqrt(s0 ** 2 * np.cos(TH) ** 2 + s_c ** 2 * np.sin(TH) ** 2)
    T = T_c * (s_c / s) ** 2
    w = math.sqrt(mw2 / m)
    return dict(s=s, T=T, T_c=T_c, w=w, f_kHz=w / 2 / math.pi / 1e3)


def avg_rate_factor(cyc, sv):
    """< int n^2 dV * sigma v > / N^2 for a Gaussian cloud."""
    return float(np.mean(sv(np.maximum(cyc["T"], 0.2)) / (8 * math.pi ** 1.5 * cyc["s"] ** 3)))


def fus_power(N, cyc, fuel):
    if fuel == "DT":
        return N ** 2 / 4 * avg_rate_factor(cyc, lambda T: sigv(T, "DT")) * E_DT
    # D-D: both branches, with prompt products only (n 2.45 + He3 0.82 ; p 3.02 + T 1.01 MeV)
    f = avg_rate_factor(cyc, lambda T: sigv(T, "DDn")) * 3.27e6 * e + avg_rate_factor(cyc, lambda T: sigv(T, "DDp")) * 4.03e6 * e
    return N ** 2 / 2 * f


def nn_case(phi0_kV, r0, s_c_frac, tau_e, fuel="DT", f_sc=1.0):
    mu = 2.5 if fuel == "DT" else 2.0
    s_c = s_c_frac * r0
    cyc = cycle(phi0_kV, r0, s_c, mu=mu)
    # Gaussian Coulomb self-energy per ion e^2 N / (8 pi^1.5 eps0 s_c) <= f_sc * 1.5 T_c
    N = f_sc * 1.5 * cyc["T_c"] * 1e3 * e * 8 * math.pi ** 1.5 * eps0 * s_c / e ** 2
    n_e = 6 * eps0 * phi0_kV * 1e3 / (e * r0 ** 2)
    N_e = n_e * 4 / 3 * math.pi * r0 ** 3
    P_f = fus_power(N, cyc, fuel)
    P_e = N_e * phi0_kV * 1e3 * e / tau_e
    B_brillouin = math.sqrt(2 * me * n_e / eps0)
    return dict(regime="NN", fuel=fuel, phi0_kV=phi0_kV, r0=r0, s_c_frac=s_c_frac, tau_e=tau_e, T_c=cyc["T_c"],
                f_kHz=cyc["f_kHz"], N_i=N, n_e=n_e, N_e=N_e, B_brillouin=B_brillouin, P_fus_W=P_f, P_e_W=P_e,
                Q_pl=P_f / P_e)


def qn_hot_case(phi0_kV, r0, s_c_frac, tau_e, B=10.0, fuel="DT"):
    mu = 2.5 if fuel == "DT" else 2.0
    s_c = s_c_frac * r0
    cyc = cycle(phi0_kV, r0, s_c, mu=mu)
    n_beta = B ** 2 / (2 * mu0 * e * phi0_kV * 1e3)
    n_ic = n_beta * (r0 / s_c) ** 2                    # hot electrons ~ r^-2: n_h(r0) = n_ic (s_c/r0)^2 <= n_beta
    N = n_ic * (2 * math.pi) ** 1.5 * s_c ** 3          # ions in the Gaussian at peak density n_ic
    N_h = 4 * math.pi * n_ic * s_c ** 2 * r0            # converging electron inventory
    P_f = fus_power(N, cyc, fuel)
    P_e = N_h * phi0_kV * 1e3 * e / tau_e
    # bremsstrahlung from hot electrons at collapse, cycle averaged (Te ~ e phi0, upper bound on its share)
    P_br = float(np.mean(brems(N / ((2 * math.pi) ** 1.5 * cyc["s"] ** 3), phi0_kV) * (2 * math.pi) ** 1.5 * cyc["s"] ** 3))
    return dict(regime="QN-hot", fuel=fuel, phi0_kV=phi0_kV, r0=r0, s_c_frac=s_c_frac, tau_e=tau_e, B=B,
                T_c=cyc["T_c"], n_ic=n_ic, N_i=N, N_h=N_h, P_fus_W=P_f, P_e_W=P_e, P_brem_W=P_br,
                Q_pl=P_f / (P_e + P_br))


def cusp_tau(r0, B, E_keV, hole="point", l_line=12.0):
    """Electron cusp confinement time (s) of a polyhedral cusp of radius r0, field B at the hole.
    tau = 4 V / (v A_loss), v the (relativistic) electron speed at E_keV.
      point : 14 point holes (6 faces + 8 corners) of radius rho_e  -- the wiffle-ball best case [A]
      line  : line cusps of width 2 rho_e and total length l_line * r0 (coil joints, cube edges) [A]
      hybrid: line cusps of width sqrt(rho_e rho_i) (ambipolar hole, D ions at the same energy) [A]"""
    g = 1 + E_keV * 1e3 * e / (me * 2.998e8 ** 2)
    v = 2.998e8 * math.sqrt(1 - 1 / g ** 2)
    rho_e = g * me * v / (e * B)
    V = 4 / 3 * math.pi * r0 ** 3
    if hole == "point":
        A = 14 * math.pi * rho_e ** 2
    elif hole == "line":
        A = 2 * rho_e * l_line * r0
    else:
        rho_i = math.sqrt(2 * 2 * amu * E_keV * 1e3 * e) / (e * B)
        A = math.sqrt(rho_e * rho_i) * l_line * r0
    return 4 * V / (v * A)


def qn_cold_case(phi0_kV, r0, s_c_frac, n_ic=1e21, fuel="DT", f_w=0.5, B=10.0, hole="point"):
    """UPPER BOUND ONLY, internally inconsistent (see boltzmann_mismatch).
    Cold Boltzmann neutralising electrons.  Their ambipolar hill T_e ln C opposes the external well:
    a fraction f_w of phi0 is used up by it, so T_e = f_w phi0 / ln C and the ions see (1 - f_w) phi0.
    Losses: ion -> electron drain, cold-electron energy through the cusp, re-supply of the excess
    (well-forming) electrons at e phi0 through the cusp, bremsstrahlung.  Virial check against B."""
    mu = 2.5 if fuel == "DT" else 2.0
    s_c = s_c_frac * r0
    cyc = cycle((1 - f_w) * phi0_kV, r0, s_c, mu=mu)
    C = (r0 / s_c) ** 3                                    # density compression collapse/edge
    Te = f_w * phi0_kV / math.log(C)
    N = n_ic * (2 * math.pi) ** 1.5 * s_c ** 3
    n_t = N / ((2 * math.pi) ** 1.5 * cyc["s"] ** 3)      # peak density vs time
    drain = 1.5 * N * np.maximum(cyc["T"] - Te, 0) * 1e3 * e / tau_eq_ie(n_t, Te, mu)
    P_drain = float(np.mean(drain))
    P_br = float(np.mean(brems(n_t, Te) * (2 * math.pi) ** 1.5 * cyc["s"] ** 3 / 2 ** 1.5))
    P_f = fus_power(N, cyc, fuel)
    tau_c = cusp_tau(r0, B, Te, hole)
    tau_h = cusp_tau(r0, B, phi0_kV, hole)
    P_ec = N * 1.5 * Te * 1e3 * e / tau_c
    N_x = 8 * math.pi * eps0 * phi0_kV * 1e3 * r0 / e     # excess electrons for the well (uniform cloud)
    P_ex = N_x * phi0_kV * 1e3 * e / tau_h
    W_pl = N * (1.5 * cyc["T_c"] + 3 * Te) * 1e3 * e     # 2 x time-averaged kinetic energy (ions + electrons)
    W_B = B ** 2 / (2 * mu0) * 4 * math.pi * r0 ** 3       # 3 p_B V
    return dict(regime="QN-cold", fuel=fuel, phi0_kV=phi0_kV, r0=r0, s_c_frac=s_c_frac, n_ic=n_ic, f_w=f_w, B=B,
                hole=hole, T_c=cyc["T_c"], Te=Te, compression=C, tau_cusp_cold=tau_c, tau_cusp_hot=tau_h,
                P_fus_W=P_f, P_drain_W=P_drain, P_brem_W=P_br, P_ecold_W=P_ec, P_excess_W=P_ex,
                virial_ratio=W_pl / W_B,
                # sign check: Boltzmann electrons in a net ion well of depth (1-f_w) phi0 are DEPLETED at the centre
                # by exp(-(1-f_w) e phi0 / Te); quasi-neutrality needs them ENHANCED by C. Mismatch factor:
                boltzmann_mismatch=C * math.exp(min((1 - f_w) * phi0_kV / Te, 700.0)),
                Q_pl_no_cusp=P_f / (P_drain + P_br), Q_pl=P_f / (P_drain + P_br + P_ec + P_ex))


def qn_hot_cusp_scan(fuel="DT"):
    """QN-hot with tau_e from the cusp model itself: Q_pl and P_fus over r0 and B for each hole model.
    Q_pl ~ n_beta tau_e and tau_e ~ B^2 r0^3 (point) or B r0^2 (line), P_fus ~ B^4 r0^3."""
    out = []
    for hole in ("point", "line", "hybrid"):
        for B in (2.0, 5.0, 10.0, 20.0):
            for r0 in (0.03, 0.1, 0.3, 1.0, 3.0, 10.0):
                best = None
                for phi0 in (30.0, 100.0, 300.0):
                    tau = cusp_tau(r0, B, phi0, hole)
                    r = qn_hot_case(phi0, r0, 0.003, tau, B=B, fuel=fuel)
                    r["hole"] = hole
                    if best is None or r["Q_pl"] > best["Q_pl"]:
                        best = r
                out.append(best)
    return out


def benchmark_prl():
    """Park, Nebel, Stange & Murali, PRL 95, 015003 (2005), "Periodically oscillating plasma sphere":
    measured in INS-e, a gridded inertial-electrostatic-confinement device (electron-injected virtual
    cathode inside a spherical grid), not a Penning trap.  250 V bias -> 148 V well, inner grid
    diameter 12.7 cm, effective Debye length 1.8 cm, r_VC = r_grid - lambda_D, resonance at 350 kHz
    with H2+ ions."""
    r_vc = 0.127 / 2 - 0.018
    phi0 = 148.0
    m = 2 * mp
    w = math.sqrt(2 * e * phi0 / (r_vc ** 2 * m))
    return dict(r_vc_m=r_vc, phi0_V=phi0, species="H2+", f_pred_kHz=w / 2 / math.pi / 1e3, f_meas_kHz=350.0,
                ratio=w / 2 / math.pi / 1e3 / 350.0)


# Park et al. 2015 (arXiv 1406.0133): 6-coil Polywell, cusp system diameter 22 cm, 2.7 kG at the cusps,
# 7 keV electron beam, "confined for at least 300 bounces in the cusp at high beta", 7 ns transit.
PARK15 = dict(r0=0.108, B=0.27, E_keV=7.0, bounces_min=300, transit_s=7e-9)


def cusp_benchmark_park2015():
    """Measured high-beta cusp confinement (a lower bound, >= 300 x 7 ns) against the cusp_tau models."""
    lb = PARK15["bounces_min"] * PARK15["transit_s"]
    mod = {h: cusp_tau(PARK15["r0"], PARK15["B"], PARK15["E_keV"], h) for h in ("point", "line", "hybrid")}
    return dict(measured_tau_e_lower_bound_s=lb, model_tau_e_s=mod,
                model_over_measured_lb={h: t / lb for h, t in mod.items()},
                model_bounces={h: t / PARK15["transit_s"] for h, t in mod.items()})


def electron_transit(r0, E_keV):
    g = 1 + E_keV * 1e3 * e / (me * 2.998e8 ** 2)
    v = 2.998e8 * math.sqrt(1 - 1 / g ** 2)
    return 2 * r0 / v


def cusp_margin(hot_scan, summ, fuel="DT"):
    """Cusp transits an electron survives in the cusp model at the best QN-hot point with P_fus <= 100 MW
    (tau_e / transit time), against the >= 300 transits measured by Park 2015 at high beta.  That point
    still has Q_pl << 1, so Q_pl = 1 needs at least 1/Q_pl times more."""
    out = {}
    for hole in ("point", "line", "hybrid"):
        b = summ[f"{fuel}_QN-hot_cusp"][hole]["at_small"]
        if b is None:
            out[hole] = None
            continue
        tr = electron_transit(b["r0"], b["phi0_kV"])
        out[hole] = dict(r0=b["r0"], B=b["B"], phi0_kV=b["phi0_kV"], tau_e_s=b["tau_e"], transit_s=tr,
                         transits_in_model=b["tau_e"] / tr,
                         Q_pl=summ[f"{fuel}_QN-hot_cusp"][hole]["Q_pl_max_Pfus_le_100MW"],
                         transits_over_park2015_measured=b["tau_e"] / tr / PARK15["bounces_min"])
    return out


def check_compression_gain():
    """numerical <s^-3> against the analytic (2/pi)(s0/s_c)^2 / s0^3 for s_c << s0."""
    out = []
    for k in (3, 10, 30):
        s0, sc = 1.0, 1.0 / k
        th = np.linspace(0, math.pi, 200001)
        s = np.sqrt(s0 ** 2 * np.cos(th) ** 2 + sc ** 2 * np.sin(th) ** 2)
        out.append(dict(ratio=k, numeric=float(np.mean(s ** -3)), analytic=2 / math.pi * k ** 2))
    return out


def _cold_summary(rows, fuel):
    out = {}
    sel = [r for r in rows if r["fuel"] == fuel and r["regime"] == "QN-cold"]
    b = max(sel, key=lambda r: r["Q_pl_no_cusp"])
    out["no_cusp_loss_upper_bound"] = dict(Q_pl=b["Q_pl_no_cusp"], phi0_kV=b["phi0_kV"], r0=b["r0"], s_c_frac=b["s_c_frac"],
                                           n_ic=b["n_ic"], f_w=b["f_w"], Te=b["Te"], T_c=b["T_c"], P_fus_W=b["P_fus_W"],
                                           virial_ratio=b["virial_ratio"], boltzmann_mismatch=b["boltzmann_mismatch"])
    out["min_boltzmann_mismatch_all_rows"] = min(r["boltzmann_mismatch"] for r in sel)
    for hole in ("point", "line", "hybrid"):
        s2 = [r for r in sel if r["hole"] == hole and r["virial_ratio"] <= 1]
        b = max(s2, key=lambda r: r["Q_pl"])
        small = [r for r in s2 if r["P_fus_W"] <= 1e8]
        bs = max(small, key=lambda r: r["Q_pl"]) if small else None
        out[hole] = dict(Q_pl_max=b["Q_pl"], at=dict(phi0_kV=b["phi0_kV"], r0=b["r0"], s_c_frac=b["s_c_frac"], n_ic=b["n_ic"],
                                                     f_w=b["f_w"], P_fus_W=b["P_fus_W"], tau_cusp_cold=b["tau_cusp_cold"]),
                         Q_pl_max_Pfus_le_100MW=bs["Q_pl"] if bs else None,
                         at_small=dict(phi0_kV=bs["phi0_kV"], r0=bs["r0"], n_ic=bs["n_ic"], P_fus_W=bs["P_fus_W"]) if bs else None)
    return out


def _hot_cusp_summary(scan):
    out = {}
    for hole in ("point", "line", "hybrid"):
        s2 = [r for r in scan if r["hole"] == hole]
        ok = [r for r in s2 if r["Q_pl"] >= 1]
        b = min(ok, key=lambda r: r["P_fus_W"]) if ok else None
        small = [r for r in s2 if r["P_fus_W"] <= 1e8]
        bs = max(small, key=lambda r: r["Q_pl"]) if small else None
        out[hole] = dict(min_Pfus_for_Q1_W=b["P_fus_W"] if b else None,
                         at=dict(r0=b["r0"], B=b["B"], phi0_kV=b["phi0_kV"], tau_e=b["tau_e"]) if b else None,
                         Q_pl_max_Pfus_le_100MW=bs["Q_pl"] if bs else None,
                         at_small=dict(r0=bs["r0"], B=bs["B"], phi0_kV=bs["phi0_kV"], tau_e=bs["tau_e"], P_fus_W=bs["P_fus_W"]) if bs else None)
    return out


if __name__ == "__main__":
    bm = benchmark_prl()
    cg = check_compression_gain()
    rows = []
    for fuel in ("DT", "DD"):
        for phi0 in (30.0, 100.0, 300.0):
            for r0 in (0.003, 0.01, 0.1, 1.0):
                for scf in (0.003, 0.01, 0.03):
                    for tau in (1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0):
                        rows.append(nn_case(phi0, r0, scf, tau, fuel))
                        rows.append(qn_hot_case(phi0, r0, scf, tau, fuel=fuel))
                    for n_ic in (1e20, 1e21, 1e22):
                        for f_w in (0.25, 0.5, 0.75):
                            for hole in ("point", "line", "hybrid"):
                                rows.append(qn_cold_case(phi0, r0, scf, n_ic, fuel, f_w=f_w, B=10.0, hole=hole))
    summ = {}
    for fuel in ("DT", "DD"):
        for reg in ("NN", "QN-hot"):
            sel = [r for r in rows if r["fuel"] == fuel and r["regime"] == reg]
            d = {}
            for tau in (1e-4, 1e-2, 1.0):
                s2 = [r for r in sel if r["tau_e"] == tau]
                b = max(s2, key=lambda r: r["Q_pl"])
                d[f"tau_{tau:g}"] = dict(Q_pl=b["Q_pl"], phi0_kV=b["phi0_kV"], r0=b["r0"], s_c_frac=b["s_c_frac"],
                                         P_fus_W=b["P_fus_W"], T_c=b["T_c"])
            b = max([r for r in sel if r["tau_e"] == 1.0], key=lambda r: r["Q_pl"])
            d["tau_e_for_Q1_s"] = 1.0 / b["Q_pl"] if reg == "NN" else None
            if reg == "QN-hot":
                Pf, Pe1, Pb = b["P_fus_W"], b["P_e_W"], b["P_brem_W"]
                d["tau_e_for_Q1_s"] = Pe1 / (Pf - Pb) if Pf > Pb else None
                d["tau_e_for_Q5_s"] = Pe1 / (Pf / 5 - Pb) if Pf / 5 > Pb else None
                d["brem_over_fusion"] = Pb / Pf
            summ[f"{fuel}_{reg}"] = d
        summ[f"{fuel}_QN-cold"] = _cold_summary(rows, fuel)
    hot_scan = qn_hot_cusp_scan("DT") + qn_hot_cusp_scan("DD")
    summ["DT_QN-hot_cusp"] = _hot_cusp_summary([r for r in hot_scan if r["fuel"] == "DT"])
    summ["DD_QN-hot_cusp"] = _hot_cusp_summary([r for r in hot_scan if r["fuel"] == "DD"])
    # cusp tau_e at the round-1 Polywell point (R = 2 m, B = 1.1 T, 15 keV) as a cross-check of round 1 (20-170 us)
    r1 = {h: cusp_tau(2.0, 1.1, 15.0, h) for h in ("point", "line", "hybrid")}
    indep = [dict(s_c_frac=r["s_c_frac"], Q=r["Q_pl"]) for r in rows
             if r["regime"] == "QN-hot" and r["fuel"] == "DT" and r["phi0_kV"] == 100.0 and r["r0"] == 0.1 and r["tau_e"] == 1e-4]
    bm15 = cusp_benchmark_park2015()
    marg = {f: cusp_margin(hot_scan, summ, f) for f in ("DT", "DD")}
    save("pops.json", dict(benchmark_prl=bm, benchmark_cusp_park2015=bm15, cusp_margin_le_100MW=marg,
                           compression_gain_check=cg, summary=summ, qn_hot_sc_independence=indep,
                           cusp_tau_round1_point=r1, qn_hot_cusp_scan=hot_scan, rows=rows))
    print("PRL benchmark: predicted %.0f kHz vs measured %.0f kHz (ratio %.2f)" % (bm["f_pred_kHz"], bm["f_meas_kHz"], bm["ratio"]))
    for c in cg:
        print("  compression gain check s0/s_c=%d: numeric %.1f analytic %.1f" % (c["ratio"], c["numeric"], c["analytic"]))
    for k, v in summ.items():
        print(k, v)
    print("cusp tau_e at the round-1 point (s):", r1)
    print("Park 2015 cusp benchmark: measured tau_e >= %.2e s; model point %.2e line %.2e hybrid %.2e s" %
          (bm15["measured_tau_e_lower_bound_s"], *[bm15["model_tau_e_s"][h] for h in ("point", "line", "hybrid")]))
    for f, m in marg.items():
        for h, v in m.items():
            print("  margin %s %s:" % (f, h), v)
    print("QN-hot, s_c independence:", indep)
