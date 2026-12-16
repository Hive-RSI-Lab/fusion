"""Benchmarks: MINIMARS (design point), TMX-U and GAMMA-10 (measured). Writes results/bench.json with the calibration factors
that scan.py uses. Units: keV, m^-3, W unless named otherwise."""
import plug as PL
from plug import *
from central import central, solve_ignited

M = dict(B_c=3.16, B_ch=24.0, B_b=2.40, B_o=8.98, L_c=90., a=0.361, beta=0.6, Ti=26.7, Te=20.9, n=3.82e20, phi_c=111., phi_b=132., phi_e=158.,
         L_p=8.0, beta_p=0.332, W_h=212., E_nb=425., P_fus=1237., I_trap=157., P_hot=13.1, P_warm=2.10, P_nb=1.35, W_warm=222., n_pass=6.34e18, I_fuel=644.)


def minimars():
    flx, _ = flux(M["B_c"], M["a"], M["beta"])
    P = lambda x: PL.plug(M["n"], M["Ti"], M["Te"], M["phi_c"], M["phi_b"], x, flx, M["B_ch"], M["B_b"], M["B_o"], M["L_p"],
                          beta_p=M["beta_p"], E_nb=M["E_nb"], W_h=M["W_h"])
    x = brentq(lambda x: P(x)["phi_c_cohen"] - M["phi_c"], 0.03, 0.12, xtol=1e-4)
    r = P(x)
    cmp = dict(np_over_nc=x)
    cmp["pass_density_b"] = [r["npass_b"], M["n_pass"]]
    cmp["beta_plug"] = [r["beta_p_calc"], M["beta_p"]]
    cmp["hot_ECRH_MW"] = [r["P_hot"] / 1e6, M["P_hot"]]
    cmp["hot_collisional_MW"] = r["P_hot_coll"] / 1e6
    cmp["hot_synchrotron_MW"] = r["P_hot_sync"] / 1e6
    cmp["warm_T_keV"] = [r["T_warm"], M["W_warm"] / 1.5]
    cmp["warm_ECRH_MW"] = [r["P_warm"] / 1e6, M["P_warm"]]
    cmp["NB_absorbed_MW"] = [r["P_nb_abs"] / 1e6, M["P_nb"]]
    cmp["trapping_current_A"] = [r["I_trap_A"], M["I_trap"]]
    cal = dict(hot=M["P_hot"] * 1e6 / r["P_hot"], warm=M["P_warm"] * 1e6 / r["P_warm"], nb=M["P_nb"] * 1e6 / r["P_nb_abs"], trap=M["I_trap"] / r["I_trap_A"])
    # central cell
    b = central(M["L_c"], M["B_c"], M["a"], M["beta"], M["Ti"], M["B_ch"], lambda n, Ti, Te: (157., 15.2e6, 1.35e6))
    c = b(M["Te"]); Jax, pe, tau = c["parts"](M["phi_c"])
    burn = 2 * M["P_fus"] * 1e6 / (17.6e3 * KEV) * e
    Iax_pub = M["I_fuel"] - M["I_trap"] - burn
    cmp["central_density"] = [c["n"], M["n"]]
    cmp["P_fus_MW"] = [c["P_fus"] / 1e6, M["P_fus"]]
    cmp["phi_e_keV"] = [pe, M["phi_e"]]
    cmp["axial_loss_A"] = [Jax * e, Iax_pub]
    cmp["total_balance_MW_at_published_point"] = (c["res_e"](M["phi_c"]) + c["res_i"](M["phi_c"])) / 1e6
    s0 = solve_ignited(b, (12, 45))
    # two factors make the published state an exact steady state of this model:
    # C_ax (end-loss rate over Pastukhov) from the ion balance, x_al (share of alpha power lost from the electrons) from the electron balance
    mk = lambda C, x: central(M["L_c"], M["B_c"], M["a"], M["beta"], M["Ti"], M["B_ch"], lambda n, Ti, Te: (157., 15.2e6, 1.35e6), C_ax=C, x_al=x)
    C = brentq(lambda C: mk(C, 0.0)(M["Te"])["res_i"](M["phi_c"]), 0.2, 20)
    xa = brentq(lambda x: mk(C, x)(M["Te"])["res_e"](M["phi_c"]), -1, 0.9)
    s1 = solve_ignited(mk(C, xa), (12, 45))
    k = ("Te", "phi_c", "phi_e", "I_ax", "P_fus", "n")
    cal["ax"] = C; cal["x_al"] = xa
    cmp["ignited_uncalibrated"] = {q: s0[q] for q in k}; cmp["ignited_calibrated"] = {q: s1[q] for q in k}
    return cmp, cal


def g10_phic(nc, np_nc, Te, Pe):
    """GAMMA-10 scaling (IAEA 2004 EX/9-6Rd): nc in 1e18 m^-3, Te keV, Pe W/m^3. Returns phi_c, phi_b in keV."""
    I = lambda x: (1 + x / 2) / (1 + x * x / 4)
    f = lambda x: x * math.exp(x) / (2 / 3 * x + I(1 / x))
    y = 2.01e4 * nc ** 2 * 15. / math.sqrt(Te) / Pe
    x = brentq(lambda x: f(x) - 1 / y if False else f(x) - y, 1e-4, 40) if y < f(40) else float("nan")
    return x


def gamma10():
    """(a) Cohen against the published GAMMA-10 closed form; (b) measured potentials; (c) Pastukhov times; (d) warm/hot electron power."""
    out = {}
    cmpf = []
    for Te, pb, npn in ((0.05, 0.26, 0.1), (0.1, 0.30, 0.1), (0.2, 0.4, 0.15), (0.75, 0.8, 0.1)):
        nb = math.exp(-pb / Te)
        c = cohen_phic(Te, pb, npn / nb, 1 / nb, 2.0, 6.2)
        g = Te * (0.665 * npn * math.exp(1.19 * pb / Te)) ** (2 / 3) - pb
        cmpf.append(dict(Te=Te, phi_b=pb, np_nc=npn, cohen=c, gamma10_form=g, ratio=c / g if g > 0 else None))
    out["cohen_vs_gamma10_closed_form"] = cmpf
    # the electron temperature the relation needs for the measured (phi_c, phi_b) pairs
    rows = []
    for lab, pc, pb, npn, Pinj in (("Saito 2001, 190 kW", 0.80, 0.26, 0.1, 190e3), ("Saito 2001, 130 kW", 0.70, 0.26, 0.1, 130e3)):
        def h(Te):
            nb = math.exp(-pb / Te); return cohen_phic(Te, pb, npn / nb, 1 / nb, 2.0, 6.2) - pc
        Ts = np.geomspace(0.02, 0.5, 200); v = [h(T) for T in Ts]
        roots = [float(brentq(h, Ts[i], Ts[i + 1])) for i in range(199) if v[i] * v[i + 1] < 0]
        rows.append(dict(shot=lab, phi_c=pc, phi_b=pb, Te_needed=roots, Te_measured=[pb / 6, pb / 5]))
    out["Te_needed_for_measured_potentials"] = rows
    # Pastukhov ion confinement times
    tr = []
    for lab, pc, Ti, n, pub in (("180 kW, phi_c 0.84 kV", 0.84, None, 2e18, 96e-3), ("120 kW, phi_c 0.48 kV", 0.48, None, 2e18, 45e-3)):
        # parallel ion temperature is what matters; scan it, B_throat/B_c = 3.0/0.405
        f = lambda T: past_tau(float(tau_ii(n, T, 1.0)), pc / T, 3.0 / 0.405) - pub
        Ts = np.geomspace(0.05, 5, 200); v = [f(T) for T in Ts]
        r = [float(brentq(f, Ts[i], Ts[i + 1])) for i in range(199) if v[i] * v[i + 1] < 0]
        tr.append(dict(shot=lab, n_c=n, tau_published=pub, T_i_that_gives_it=r))
    out["pastukhov_ion"] = tr
    # plug power: barrier/plug cell 2.5 m, B_b 0.497, plug point ~1.0 T, throats 3.0 T, core radius 0.18 m at 0.405 T
    pw = []
    flx = math.pi * 0.18 ** 2 * 0.405
    for lab, pc, pb, Te, nc, Pinj in (("phi_c 0.80 kV", 0.80, 0.26, 0.047, 2e18, 190e3), ("phi_c 0.84 kV", 0.84, 0.30, 0.055, 2e18, 180e3),
                                      ("phi_c 0.70 kV", 0.70, 0.26, 0.047, 2e18, 130e3), ("phi_c 0.48 kV", 0.48, 0.22, 0.04, 2e18, 120e3)):
        nb = nc * math.exp(-pb / Te); npl = 0.1 * nc; Phi = pc + pb
        A = flx / 1.0 * 0.5                            # profile average over the plug disc
        lp = 0.6                                       # plug region around the 1 T resonance [A]
        y = npl / nb * math.sqrt(Te); f = lambda T: T * math.log(y / math.sqrt(T)) - Phi; Tm = y * y / math.e
        Tw = brentq(f, 1e-9 * Tm, Tm) if f(Tm) > 0 else None
        best = None
        for T in ([Tw] if Tw else []) + [0.15, 0.3, 0.6]:
            tau = past_tau(float(tau_e(npl, T)), Phi / T, 2.0)
            q = npl * (Phi + 1.5 * T) * KEV / tau * A * lp
            best = max(best or 0, q)
        pw.append(dict(case=lab, T_warm=Tw, classical_W_per_plug_upper=best, injected_W=Pinj, injected_over_classical=Pinj / best))
    out["plug_power"] = pw
    return out


def tmxu():
    """Hot-electron energy decay: measured 360-540 J lost over 20 ms (18-27 kW per plug, OSTI 5808168) against this model."""
    out = []
    for W in (60., 100., 200.):
        for ne in (1.5e18, 3e18):
            for fc in (0.2, 0.5):
                K = PL.K_hot(2.0 / 0.5, fc, W)
                P_per_J = K * nuD_e(W, 2 * ne)             # 1/s
                tau = 1 / P_per_J
                E = 450.
                # stored energy from density 1.5e18, radius 0.13 m, length 1.2 m, parabolic-ish profile factor 0.5
                Est = 1.5e18 * W * KEV * math.pi * 0.13 ** 2 * 1.2 * 0.5
                out.append(dict(W_h=W, n_e=ne, f_cold=fc, K=K, tau_class_ms=tau * 1e3, stored_J=Est, P_class_kW=Est * P_per_J / 1e3,
                                P_measured_kW=[18, 27], ratio=[18e3 / (Est * P_per_J), 27e3 / (Est * P_per_J)]))
    return out


if __name__ == "__main__":
    m, cal = minimars()
    save("bench.json", dict(minimars=m, calibration=cal, gamma10=gamma10(), tmxu=tmxu()))
    print(json.dumps(m, indent=0, default=float)); print(cal)
