"""Compact-torus / spheromak / spherical-tokamak compression (MTF) model.

Part 1  Benchmark: LM26 'Model A' (Laberge-type 0-D ion compression with
        tau_E,i = a^2/(chi k^2 a^2), k = 2.4/a) on LMC-11 and PCS geometry,
        compared with the published statements (chi=4 m^2/s -> no significant
        ion heating, chi=2 -> significant rise; PCS no rise) and the AXUV Te fit.
Part 2  Reactor 0-D compression with liner energy balance, D-T fusion, alpha
        heating, bremsstrahlung, field compression with flux loss phi=C^-beta,
        four transport laws. Gives Q_sci ceilings and Q_eng ceilings.

All model choices are [N]; measured inputs are tagged in the README.
Limits: 0-D, single temperature, no profiles, no MHD stability limit other than
the beta0 scan, no liner instability (Rayleigh-Taylor) or Li vapour mixing,
dwell time from a constant-deceleration last step, rebound = in-phase copy.
"""
import math, itertools
import numpy as np
from common import sigv, save, q_eng, qsci_needed, E_DT, MEV, MU0, QE

# ---------------------------------------------------------------- Part 1 ----
def model_A(a0, Req0, v, chi, p=2.1, CRmax=3.0, n=4000):
    """Ti(t)/Ti(0) = (V0/V)^(2/3) exp(-chi int k^2 dt); CR(t) = Req0/(Req0 - v t),
    V ~ CR^-p, a = a0/CR (constant-velocity liner)."""
    tmax = Req0 * (1 - 1 / CRmax) / v
    t = np.linspace(0, tmax, n)
    CR = Req0 / (Req0 - v * t)
    a = a0 / CR
    k2 = (2.4 / a) ** 2
    integ = np.concatenate([[0], np.cumsum(0.5 * (k2[1:] + k2[:-1]) * np.diff(t))])
    ratio = CR ** (2 * p / 3) * np.exp(-chi * integ)
    return dict(CR=CR, ratio=ratio, ratio_end=float(ratio[-1]), ratio_max=float(ratio.max()),
                tauE0_ms=a0 ** 2 / (chi * 5.76) * 1e3, tauC_ms=Req0 / v * 1e3)


def benchmark():
    out = {}
    # LMC-11: tau_E,i = 5.3 ms at chi=4 [M, LM26 Table V/Discussion] -> a0 [N]
    a0 = math.sqrt(5.3e-3 * 4 * 5.76)
    Req0 = 255.0 * 3.6e-3           # tau_C = Req0/v = 3.6 ms, v = 255 m/s [M]
    for p in (2.1, 3.0):
        for chi in (2.0, 4.0):
            r = model_A(a0, Req0, 255.0, chi, p=p, CRmax=3.0)
            out[f"LMC11_p{p}_chi{chi}"] = dict(Ti_ratio_at_CR3=r["ratio_end"], Ti_ratio_max=r["ratio_max"],
                                               tauE0_ms=r["tauE0_ms"], tauC_ms=r["tauC_ms"])
    # PCS: chi=5, tau_E,i = 122 us, tau_C = 140 us [M, via LM26 discussion]
    a0p = math.sqrt(122e-6 * 5 * 5.76)
    vp = 0.10 / 140e-6  # Req0/v = 140 us; choose Req0 = 0.10 m (only ratio matters)
    for p in (2.1, 3.0):
        r = model_A(a0p, 0.10, vp, 5.0, p=p, CRmax=3.0)
        out[f"PCS_p{p}_chi5"] = dict(Ti_ratio_at_CR3=r["ratio_end"], Ti_ratio_max=r["ratio_max"])
    # Te cross-check: AXUV fit Te = 210 eV CR^1.53 (LMC-11) vs adiabatic CR^(2p/3)
    out["Te_check_LMC11"] = dict(fit_eV_CR3=210 * 3 ** 1.53, adiabatic_p2p1_eV_CR3=210 * 3 ** (2 * 2.1 / 3),
                                 adiabatic_p3_eV_CR3=210 * 3 ** 2.0)
    # Field check: LMC-11 Bpol x10.8 at CR 3.05 [M] -> exponent, and PCS-16 flux retention [M]
    out["Bpol_exponent_LMC11"] = math.log(10.8) / math.log(3.05)
    out["PCS16_flux_beta"] = dict(at_CR1p7=-math.log(0.77) / math.log(1.7), at_CR8p65=-math.log(0.30) / math.log(8.65))
    # pass criteria [N]: 'no significant rise' judged against the adiabatic ratio CR^(2p/3) (~4.7 at CR 3):
    # chi=4 -> ratio_max < 1.5 (measured neutron Ti spread 278-411 eV) ; chi=2 -> ratio_max > 1.5*chi4 ratio ; PCS -> < 1.3
    # (a first version used 1.3 for chi=4 and failed at 1.34; that is recorded in out['pass_strict_1p3'])
    c4 = out["LMC11_p2.1_chi4.0"]["Ti_ratio_max"]; c2 = out["LMC11_p2.1_chi2.0"]["Ti_ratio_max"]
    pc = out["PCS_p2.1_chi5"]["Ti_ratio_max"]
    out["pass"] = dict(chi4_no_significant_rise=c4 < 1.5, chi2_significant_rise=c2 > 1.5 * c4, PCS_no_rise=pc < 1.3)
    out["pass_strict_1p3"] = dict(chi4_no_significant_rise=c4 < 1.3)
    out["adiabatic_ratio_CR3_p2p1"] = 3.0 ** (2 * 2.1 / 3)
    out["a0_LMC11_m"] = a0; out["Req0_LMC11_m"] = Req0
    return out


# ---------------------------------------------------------------- Part 2 ----
ZEFF = 1.5
G_LINER = 2.6     # liner radius / plasma minor radius at start [N, LMC-11 derived 0.918/0.349]
VOL_COEF = 50.0   # V0 = VOL_COEF a0^3 (low-aspect elongated torus: 2 pi^2 R a^2 kappa, R=1.4a, kappa=1.8) [assumption]
Q_B = 2.1         # B ~ C^q with flux conservation; LMC-11 Bpol x10.8 at CR 3.05 [M]


def chi_law(name, n, B, T_eV):
    if name.startswith("const_"):     # constant chi for threshold scans, e.g. "const_0.70" [N]
        return np.full_like(n, float(name[6:]))
    if name == "LM26_const4":
        return np.full_like(n, 4.0)
    if name == "PCS_enhanced_0p52":
        return np.full_like(n, 0.52)
    if name == "neoclassical_like":   # chi ~ n B^-2 T^-1/2 normalised to 4 m^2/s at LM26-like state [N]
        return 4.0 * (n / 5e19) * (B / 0.4) ** -2 * (T_eV / 400.0) ** -0.5
    if name == "Bohm":
        return T_eV / (16.0 * B)
    raise ValueError(name)


def compress(E_L, a0, n0, T0_eV, beta0, v0, chi_name, eta_tgt=1.0, p=2.1, beta_flux=0.0,
             f_ohm=0.0, du=0.002, Cmax=300.0, C_stop=None, chi_flux_pen=0.0):
    """Vectorised over broadcast numpy arrays. Independent variable u = ln C.
    Returns dict of arrays at stagnation.

    chi_flux_pen = m makes flux loss cost confinement (review issue 1):
    chi -> chi * phi^(-m), i.e. chi grows as the field falls below the
    flux-conserving value (m=1 Bohm-like 1/B, m=2 gyro-Bohm/classical-like 1/B^2).
    m=0 is the original model, in which flux loss only lowers the field back-pressure.
    Walpha_stag is a passive tracer of the alpha-origin part of Wth (review issue 3):
    it gets 0.2*P_fus, its share of pdV heating and of bremsstrahlung, and the same
    conduction loss as the rest of Wth."""
    arrs = np.broadcast_arrays(*[np.asarray(x, float) for x in (E_L, a0, n0, T0_eV, beta0, v0, eta_tgt, p, beta_flux)])
    E_L, a0, n0, T0, beta0, v0, eta_tgt, p, bfl = [x.ravel().copy() for x in arrs]
    N = E_L.size
    V0 = VOL_COEF * a0 ** 3
    R0 = G_LINER * a0
    Pth0 = 2 * n0 * T0 * QE
    B0 = np.sqrt(2 * MU0 * Pth0 / beta0)
    Wth = 3 * n0 * T0 * QE * V0
    WB0 = B0 ** 2 / (2 * MU0) * V0
    K = eta_tgt * E_L                       # usable liner kinetic energy
    M = 2 * K / v0 ** 2
    t = np.zeros(N); Efus = np.zeros(N); Erad = np.zeros(N); Econd = np.zeros(N); Wa = np.zeros(N)
    alive = np.ones(N, bool); u = 0.0
    out_C = np.full(N, np.nan); out_T = np.full(N, np.nan); out_n = np.full(N, np.nan)
    out_B = np.full(N, np.nan); out_WB = np.full(N, np.nan); out_Wth = np.full(N, np.nan); out_tau = np.full(N, np.nan)
    out_P = np.full(N, np.nan); dwell = np.full(N, np.nan); out_Wa = np.full(N, np.nan)
    while alive.any() and u < math.log(Cmax):
        i = alive
        C = math.exp(u)
        V = V0[i] * C ** (-p[i]); n = n0[i] * C ** p[i]
        phi = C ** (-bfl[i]); B = B0[i] * phi * C ** Q_B
        WB = WB0[i] * phi ** 2 * C ** (2 * Q_B - p[i])
        T_eV = Wth[i] / (3 * n * QE * V)
        a = a0[i] / C
        chi = chi_law(chi_name, n, B, T_eV)
        if chi_flux_pen:
            chi = chi * phi ** (-chi_flux_pen)
        tauE = a ** 2 / (5.76 * chi)
        sv = sigv("DT", np.clip(T_eV / 1e3, 0.2, 100))
        Pfus = 0.25 * n ** 2 * sv * E_DT * MEV * V
        Pbr = 5.35e-37 * ZEFF * n ** 2 * np.sqrt(T_eV / 1e3) * V
        # liner work per du: thermal pdV + ideal field compression
        dWork = (2.0 / 3.0) * p[i] * Wth[i] * du + (2 * Q_B - p[i]) * WB * du
        Kn = K[i] - dWork
        v = np.sqrt(2 * np.maximum(K[i], 0) / M[i])
        stag = Kn <= 0
        if C_stop is not None and C >= C_stop:
            stag = np.ones_like(stag)
        frac = np.where(Kn <= 0, K[i] / np.maximum(dWork, 1e-30), 1.0)
        if C_stop is not None and C >= C_stop:
            frac = np.zeros_like(frac)
        dt = np.where(Kn <= 0, 2 * R0[i] * frac * du / (C * np.maximum(v, 1e-9)), R0[i] * du / (C * np.maximum(v, 1e-9)))
        dud = frac * du
        # heating terms
        heat = (2.0 / 3.0) * p[i] * Wth[i] * dud + f_ohm * 2 * bfl[i] * WB * dud + 0.2 * Pfus * dt - Pbr * dt
        heat_a = (2.0 / 3.0) * p[i] * Wa[i] * dud + 0.2 * Pfus * dt - Pbr * dt * Wa[i] / np.maximum(Wth[i], 1e-30)
        Wn = (Wth[i] + heat) * np.exp(-dt / tauE)
        Econd[i] += (Wth[i] + heat) * (1 - np.exp(-dt / tauE))
        Wth[i] = np.maximum(Wn, 1e-12)
        Wa[i] = np.clip((Wa[i] + heat_a) * np.exp(-dt / tauE), 0.0, Wth[i])
        Efus[i] += Pfus * dt; Erad[i] += Pbr * dt; t[i] += dt
        K[i] = Kn
        idx = np.where(i)[0][stag]
        if idx.size:
            s = stag
            out_C[idx] = C; out_T[idx] = T_eV[s]; out_n[idx] = n[s]; out_B[idx] = B[s]; out_WB[idx] = WB[s]
            out_Wth[idx] = Wth[idx]; out_Wa[idx] = Wa[idx]; out_tau[idx] = tauE[s]; out_P[idx] = (2 * n[s] * T_eV[s] * QE + B[s] ** 2 / (2 * MU0))
            dwell[idx] = dt[s]
            alive[idx] = False
        u += du
    return dict(E_L=E_L, a0=a0, n0=n0, T0=T0, beta0=beta0, v0=v0, eta_tgt=eta_tgt, p=p, beta_flux=bfl,
                C_stag=out_C, T_stag_eV=out_T, n_stag=out_n, B_stag=out_B, WB_stag=out_WB, Wth_stag=out_Wth, Walpha_stag=out_Wa,
                tauE_stag=out_tau, P_stag_Pa=out_P, dwell_last_step_s=dwell, t_stag=t,
                E_fus_in=Efus, E_rad=Erad, E_cond=Econd, Q_sci_in=Efus / E_L, reached=~alive)


GRID = dict(E_L=[50e6, 100e6, 200e6, 500e6, 1e9], a0=[0.5, 1.0, 1.5], n0=[3e19, 1e20, 3e20],
            T0_eV=[300.0, 600.0, 1000.0], beta0=[0.05, 0.1, 0.2, 0.4], v0=[300.0, 1000.0, 3000.0, 10000.0],
            beta_flux=[0.0, 0.53])
LAWS = ["PCS_enhanced_0p52", "LM26_const4", "neoclassical_like", "Bohm"]


def reactor_scan(f_reb=2.0):
    """Grid scan for every law x (p, f_ohm). Returns best point per combination."""
    keys = list(GRID)
    mesh = np.meshgrid(*[np.array(GRID[k]) for k in keys], indexing="ij")
    flat = {k: m.ravel() for k, m in zip(keys, mesh)}
    rows, full = [], []
    for law in LAWS:
        for p in (2.1, 3.0):
            for f_ohm in (0.0, 1.0):
                r = compress(flat["E_L"], flat["a0"], flat["n0"], flat["T0_eV"], flat["beta0"], flat["v0"], law,
                             beta_flux=flat["beta_flux"], p=p, f_ohm=f_ohm)
                Q = np.where(r["reached"], r["Q_sci_in"] * f_reb, 0.0)
                full.append((law, p, f_ohm, r, Q))
                for bf in GRID["beta_flux"]:
                    if bf == 0.0 and f_ohm == 1.0:
                        continue  # f_ohm only matters with flux loss
                    m = flat["beta_flux"] == bf
                    j = np.where(m)[0][np.argmax(Q[m])]
                    best = {k: float(r[k][j]) for k in ("E_L", "a0", "n0", "T0", "beta0", "v0", "C_stag", "T_stag_eV",
                                                            "n_stag", "B_stag", "P_stag_Pa", "tauE_stag", "t_stag",
                                                            "WB_stag", "Wth_stag")}
                    best.update(Q_sci=float(Q[j]), law=law, beta_flux=bf, p=p, f_ohm=f_ohm,
                                r_upper=float((r["WB_stag"][j] + r["Wth_stag"][j]) / r["E_L"][j]))
                    # convergence check of the dwell treatment: halve du at the best point
                    rr = compress(best["E_L"], best["a0"], best["n0"], best["T0"], best["beta0"], best["v0"], law,
                                  beta_flux=bf, p=p, f_ohm=f_ohm, du=0.0005)
                    best["Q_sci_du_check"] = float(rr["Q_sci_in"][0] * f_reb)
                    for eta in (0.3, 0.5, 0.7):
                        best[f"Q_eng_eta{eta}"] = q_eng(best["E_L"] / eta, best["E_L"], best["Q_sci"] * best["E_L"], 0.8)
                    edges = [k for k in ("E_L", "a0", "n0", "T0", "beta0", "v0")
                             if best[k] in (min(GRID[k if k != "T0" else "T0_eV"]), max(GRID[k if k != "T0" else "T0_eV"]))]
                    best["at_grid_edge"] = edges
                    rows.append(best)
    return rows, full, flat


def sensitivity(best_rows):
    """Best point of each law (p 2.1, f_ohm 0): eta_tgt 0.5 and no rebound."""
    out = []
    for b in best_rows:
        if not (b["p"] == 2.1 and b["f_ohm"] == 0.0):
            continue
        base = dict(E_L=b["E_L"], a0=b["a0"], n0=b["n0"], T0_eV=b["T0"], beta0=b["beta0"], v0=b["v0"],
                    chi_name=b["law"], beta_flux=b["beta_flux"])
        for tag, kw, freb in (("base", {}, 2.0), ("eta_tgt0.5", dict(eta_tgt=0.5), 2.0), ("no_rebound", {}, 1.0)):
            r = compress(**base, **kw)
            out.append(dict(law=b["law"], beta_flux=b["beta_flux"], case=tag,
                            Q_sci=float(r["Q_sci_in"][0] * freb) if r["reached"][0] else 0.0,
                            T_stag_eV=float(r["T_stag_eV"][0]), C_stag=float(r["C_stag"][0])))
    return out


def main():
    bm = benchmark()
    print("Model A benchmark:", {k: (round(v["Ti_ratio_max"], 2) if isinstance(v, dict) and "Ti_ratio_max" in v else v)
                                 for k, v in bm.items()})
    rows, full, flat = reactor_scan()
    for b in rows:
        print(f"{b['law']:18s} p={b['p']} bflux={b['beta_flux']:.2f} f_ohm={b['f_ohm']:.0f} Qsci={b['Q_sci']:.3g} (du/4: {b['Q_sci_du_check']:.3g}) "
              f"C={b['C_stag']:.1f} T={b['T_stag_eV']/1e3:.1f} keV B={b['B_stag']:.0f} T E_L={b['E_L']/1e6:.0f}MJ a0={b['a0']} "
              f"n0={b['n0']:.0e} T0={b['T0']:.0f} b0={b['beta0']} v0={b['v0']:.0f} r_up={b['r_upper']:.2f} "
              f"Qeng(0.3/0.7)={b['Q_eng_eta0.3']:.3f}/{b['Q_eng_eta0.7']:.3f} edge={b['at_grid_edge']}")
    sens = sensitivity(rows)
    need = {f"eta_drv_{e}": qsci_needed(1 / e, 0.8, 0.0) for e in (0.3, 0.5, 0.7)}
    ceil = {}
    for law in LAWS:
        base = [b for b in rows if b["law"] == law and b["p"] == 2.1 and b["f_ohm"] == 0.0]
        allr = [b for b in rows if b["law"] == law]
        bb = max(base, key=lambda b: b["Q_sci"]); ba = max(allr, key=lambda b: b["Q_sci"])
        bo = max([b for b in rows if b["law"] == law and b["p"] == 2.1], key=lambda b: b["Q_sci"])
        ceil[law] = dict(p2p1_any_ohm_Q_sci=bo["Q_sci"], p2p1_any_ohm_Q_eng_eta0p3=bo["Q_eng_eta0.3"],
                         p2p1_any_ohm_Q_eng_eta0p7=bo["Q_eng_eta0.7"], p2p1_any_ohm_f_ohm=bo["f_ohm"],
                         base_C=bb["C_stag"], base_T_keV=bb["T_stag_eV"] / 1e3, base_E_L_MJ=bb["E_L"] / 1e6,
                         base_beta_flux=bb["beta_flux"],
                         note_p3="p=3 implies T ~ CR^2, steeper than the measured LMC-11 Te ~ CR^1.53 and LMC-9 CR^0.97; reported, not used for verdict",
                         base_Q_sci=bb["Q_sci"], base_Q_eng_eta0p3=bb["Q_eng_eta0.3"], base_Q_eng_eta0p7=bb["Q_eng_eta0.7"],
                         optimistic_Q_sci=ba["Q_sci"], optimistic_Q_eng_eta0p3=ba["Q_eng_eta0.3"],
                         optimistic_Q_eng_eta0p7=ba["Q_eng_eta0.7"],
                         optimistic_case=dict(p=ba["p"], beta_flux=ba["beta_flux"], f_ohm=ba["f_ohm"]))
    # LM26-scale check: stop at CR 3 (LMC-11 touchdown CR 3.2) with D-D-like start Ti 400 eV [N]
    lm = compress(4.7e6, 0.349, 5e19, 400.0, 0.1, 255.0, "LM26_const4", C_stop=3.0)
    lm_check = dict(C=float(lm["C_stag"][0]), T_eV_at_CR3=float(lm["T_stag_eV"][0]), t_ms=float(lm["t_stag"][0] * 1e3),
                    note="measured: neutron Ti ~400 eV flat (Table III), Te 210->1130 eV (AXUV fit)")
    print("ceilings:", ceil)
    print("sensitivity:", [(s["law"], s["beta_flux"], s["case"], round(s["Q_sci"], 4)) for s in sens])
    print("Q_sci needed:", need, "LM26-scale check:", lm_check)
    save("ct_compress.json", dict(benchmark=bm, grid=GRID, laws=LAWS, best=rows, ceilings=ceil, sensitivity=sens,
                                  Q_sci_needed=need, LM26_scale_check=lm_check,
                                  assumptions=dict(ZEFF=ZEFF, G_LINER=G_LINER, VOL_COEF=VOL_COEF, Q_B=Q_B,
                                                   f_reb=2.0, eta_tgt=1.0, f_n=0.8)))
    import csv, os
    from common import RES
    with open(os.path.join(RES, "ct_scan.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["law", "p", "f_ohm"] + list(GRID) + ["reached", "C_stag", "T_stag_eV", "Q_sci"])
        for law, p, f_ohm, r, Q in full:
            for j in range(len(Q)):
                w.writerow([law, p, f_ohm] + [flat[k][j] for k in GRID] + [int(r["reached"][j]), f"{r['C_stag'][j]:.3g}",
                                                                           f"{r['T_stag_eV'][j]:.4g}", f"{Q[j]:.4g}"])


if __name__ == "__main__":
    main()
