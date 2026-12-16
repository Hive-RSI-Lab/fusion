"""HX hybrid (fuel x first wall x magnet x transport x radiation): D-He3 in an ARC-size HTS tokamak whose
coils move inward because the fuel makes ~100x fewer neutrons, so the same 23 T coil gives a higher field
on axis.

Chain (every number printed):
  1. ARC calibration of this 0-D model (D-T, B0 9.2 T): fusion power, beta_N, beta_p, the H98 the model
     needs for ARC V0's 38.6 MW of heating, and the LHCD efficiency implied by ARC's 25 MW.
  2. Radial build: plasma-to-coil gap = ARC's gap minus the shield that is no longer needed
     (lambda * ln of the neutron-rate ratio) minus the inboard FLiBe; floor at a minimum gap.
     B0 = B_coil_peak * R_coil / R0 at fixed 23 T peak.
  3. D-He3 plasma at fixed beta_N and q95: Ip ~ B0, pressure ~ B0^2, P_fus ~ B0^4 at fixed T.
     Fusion = D-He3 + D-D (both branches) + a share of the D-D tritons burned as D-T.
     Losses: Rider bremsstrahlung (with e-e term), Albajar synchrotron with wall reflectivity Rw,
     IPB98(y,2) transport at a given H98. Auxiliary heating closes the balance.
  4. Current drive: bootstrap scaled from ARC by beta_p; the rest driven at ARC's calibrated efficiency.
  5. Ledger: all heating and CD power at wall-plug, extra coil nuclear heating from the thinner shield,
     no breeding blanket (M_n about 1), fuel-cycle load kept. He-3 burn rate in kg/yr.
Run from the repo root:  .envs/sys/bin/python research/invent/hx-dhe3-thin-shield/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402
from plant import Assumptions  # noqa: E402  (ledger puts reactor/ on the path)

MU0 = ph.MU0 if hasattr(ph, "MU0") else 4e-7 * np.pi
KEV = 1e3 * ph.E_CH

# ARC 2015 design point [measured design values, Sorbom et al. 2015, Fus. Eng. Des. 100, 378, Table 1]
R0, A_MIN, KAPPA_SEP, KAPPA_A, DELTA = 3.3, 1.13, 1.84, 1.636, 0.33
B0_ARC, IP_ARC, NAVG_ARC, TAVG_ARC = 9.2, 7.8, 1.3e20, 14.0
B_COIL = 23.0          # peak field on the TF coil, T [measured design value, Sorbom 2015]
F_BS_ARC = 0.63        # bootstrap fraction [measured design value, Sorbom 2015 Table 1]
P_LH_ARC, P_IC_ARC = 25.0, 13.6   # ARC V0 absorbed heating, MW (ledger.arc_reference)
AN, AT = 0.5, 1.0      # profile exponents n ~ (1-r^2)^AN, T ~ (1-r^2)^AT [invented, ARC-like peaking]
VOL = 2 * np.pi ** 2 * R0 * A_MIN ** 2 * KAPPA_A
rho = np.linspace(0.0, 1.0, 401)[:-1] + 0.5 / 400
dV = VOL * 2 * rho * (1.0 / 400)          # shell volumes, sum = VOL
SHAPE_N = (1 - rho ** 2) ** AN
SHAPE_T = (1 - rho ** 2) ** AT


def q95_arc():
    """q95 that makes the ITER formula return ARC's 7.8 MA at 9.2 T."""
    return ph.ip_from_q95(1.0, R0, A_MIN, KAPPA_SEP, DELTA, B0_ARC) / IP_ARC


Q95 = q95_arc()


def beta_p(W_MJ, Ip):
    """Poloidal beta from total thermal energy: <p> = 2W/3V, Bp from Ip on the minor circumference."""
    p = 2 * W_MJ * 1e6 / (3 * VOL)
    Bp = MU0 * Ip * 1e6 / (2 * np.pi * A_MIN * np.sqrt((1 + KAPPA_SEP ** 2) / 2))
    return 2 * MU0 * p / Bp ** 2


def arc_calibration():
    n0, T0 = NAVG_ARC * (1 + AN), TAVG_ARC * (1 + AT)
    ne = n0 * SHAPE_N
    T = T0 * SHAPE_T
    nD = nT = 0.5 * ne / 1.0 * 0.9 / 1.0   # 10 % dilution by He ash and impurities [invented, gives Zeff ~1.5]
    Zeff = 1.5
    Pfus = np.sum(ph.fusion_power_density("DT", nD, nT, T) * dV) / 1e6
    ni = nD + nT + 0.05 * ne
    W = 1.5 * np.sum((ne + ni) * T * KEV * dV) / 1e6
    Pbr = np.sum(ph.brems_rider(ne, T, Zeff) * dV) / 1e6
    Psyn = ph.p_syn_albajar(R0, A_MIN, KAPPA_A, B0_ARC, n0, T0, 0.6, AN, AT) / 1e6
    # ARC V0 point is P_fus 525 MW: rescale density by sqrt to hit it so W, brems are consistent
    s = np.sqrt(525.0 / Pfus)
    ne, nD, nT, ni, n0 = ne * s, nD * s, nT * s, ni * s, n0 * s
    Pfus = np.sum(ph.fusion_power_density("DT", nD, nT, T) * dV) / 1e6
    W = 1.5 * np.sum((ne + ni) * T * KEV * dV) / 1e6
    Pbr = np.sum(ph.brems_rider(ne, T, Zeff) * dV) / 1e6
    Psyn = ph.p_syn_albajar(R0, A_MIN, KAPPA_A, B0_ARC, n0, T0, 0.6, AN, AT) / 1e6
    Palpha = Pfus * (1 - ph.neutron_fraction("DT"))
    Ploss = Palpha + P_LH_ARC + P_IC_ARC - Pbr - Psyn
    nl19 = np.mean(ne) / 1e19 * 1.0
    tau = W / Ploss
    H = tau / ph.tau_ipb98(IP_ARC, B0_ARC, Ploss, nl19, 2.5, R0, A_MIN, KAPPA_A)
    betat = 2 * MU0 * (2 * W * 1e6 / (3 * VOL)) / B0_ARC ** 2
    betaN = betat * 100 * A_MIN * B0_ARC / IP_ARC
    bp = beta_p(W, IP_ARC)
    navg20 = np.sum(ne * dV) / VOL / 1e20
    gamma_cd = navg20 * R0 * (1 - F_BS_ARC) * IP_ARC / P_LH_ARC    # 1e20 A/W/m^2
    return dict(Pfus=Pfus, W=W, Pbr=Pbr, Psyn=Psyn, Ploss=Ploss, H=H, betaN=betaN, bp=bp,
                gamma_cd=gamma_cd, navg20=navg20, dens_scale=s)


CAL = arc_calibration()


def radial_build(P_n_rate_ratio, lam, gap_min, flibe_in=0.10):
    """Plasma-edge to coil peak-field gap (m) and the resulting B0 at 23 T peak."""
    gap_arc = R0 - A_MIN - B0_ARC * R0 / B_COIL
    gap = max(gap_arc - lam * np.log(1.0 / P_n_rate_ratio) - flibe_in, gap_min)
    R_coil = R0 - A_MIN - gap
    return gap_arc, gap, B_COIL * R_coil / R0


def dhe3_point(B0, T0, H, betaN, Rw, f_Tburn, gamma_cd, x_he3=0.5, f_ash=0.04, verbose=False):
    """D-He3 plasma at fixed betaN and q95. Returns plasma powers in MW."""
    Ip = ph.ip_from_q95(Q95, R0, A_MIN, KAPPA_SEP, DELTA, B0)
    T = T0 * SHAPE_T
    # composition per unit electron density: D, He3 (ratio x_he3 = nHe3/(nD+nHe3)), He4 + p ash f_ash each
    xd, xh = 1 - x_he3, x_he3
    # electrons: nD + 2 nHe3 + 2 nHe4 + np = ne ; ash densities f_ash*ne each
    k = (1 - 3 * f_ash) / (xd + 2 * xh)          # (nD+nHe3)/ne
    fD, fH = k * xd, k * xh
    ni_per_ne = fD + fH + 2 * f_ash
    Zeff = fD + 4 * fH + 4 * f_ash + f_ash
    betat = betaN / 100 * Ip / (A_MIN * B0)
    p_avg = betat * B0 ** 2 / (2 * MU0)
    # <(ne+ni) T> = p_avg  -> n0
    prof = np.sum(SHAPE_N * SHAPE_T * dV) / VOL
    n0 = p_avg / ((1 + ni_per_ne) * T0 * KEV * prof)
    ne = n0 * SHAPE_N
    nD, nH = fD * ne, fH * ne
    p_dhe3 = ph.fusion_power_density("DHe3", nD, nH, T)
    sv_ddn, sv_ddp = ph.sigv_bh("DDn", T), ph.sigv_bh("DDp", T)
    r_ddn = 0.5 * nD ** 2 * sv_ddn
    r_ddp = 0.5 * nD ** 2 * sv_ddp
    P_dhe3 = np.sum(p_dhe3 * dV) / 1e6
    P_ddn = np.sum(r_ddn * ph.Q["DDn"] * ph.MEV * dV) / 1e6
    P_ddp = np.sum(r_ddp * ph.Q["DDp"] * ph.MEV * dV) / 1e6
    P_dt = f_Tburn * np.sum(r_ddp * dV) * ph.Q["DT"] * ph.MEV / 1e6     # D-D tritons burned in place
    P_fus = P_dhe3 + P_ddn + P_ddp + P_dt
    P_n = np.sum(r_ddn * dV) * ph.NEUTRON["DDn"] * ph.MEV / 1e6 + P_dt * ph.neutron_fraction("DT")
    rate_n = np.sum(r_ddn * dV) + f_Tburn * np.sum(r_ddp * dV)        # neutrons/s
    P_ch = P_fus - P_n
    P_br = np.sum(ph.brems_rider(ne, T, Zeff) * dV) / 1e6
    P_syn = ph.p_syn_albajar(R0, A_MIN, KAPPA_A, B0, n0, T0, Rw, AN, AT) / 1e6
    W = 1.5 * np.sum(ne * (1 + ni_per_ne) * T * KEV * dV) / 1e6
    navg = np.sum(ne * dV) / VOL
    nl19 = navg / 1e19
    M_eff = (fD * 2 + fH * 3 + f_ash * 4 + f_ash * 1) / (fD + fH + 2 * f_ash)
    # IPB98: W = H C P^0.31  ->  P_loss
    C = ph.tau_ipb98(Ip, B0, 1.0, nl19, M_eff, R0, A_MIN, KAPPA_A)
    P_loss = (W / (H * C)) ** (1 / 0.31)
    P_aux_need = P_loss + P_br + P_syn - P_ch
    # bootstrap and current drive
    bp = beta_p(W, Ip)
    f_bs = min(F_BS_ARC * bp / CAL["bp"], 0.90)
    I_cd = (1 - f_bs) * Ip
    P_cd = navg / 1e20 * R0 * I_cd / gamma_cd
    P_ic = max(P_aux_need - P_cd, 0.0)
    n_gw = Ip / (np.pi * A_MIN ** 2) * 1e20
    he3_rate = np.sum(nD * nH * ph.sigv_bh("DHe3", T) * dV)             # He-3 burned per s
    he3_kg_yr = he3_rate * 3.016 * ph.AMU * 3.156e7
    return dict(B0=B0, Ip=Ip, T0=T0, n0=n0, navg=navg, fG=navg / n_gw, Zeff=Zeff, W=W, P_fus=P_fus, P_dhe3=P_dhe3,
                P_ddn=P_ddn, P_ddp=P_ddp, P_dt=P_dt, P_n=P_n, rate_n=rate_n, P_ch=P_ch, P_br=P_br, P_syn=P_syn,
                P_loss=P_loss, P_aux_need=P_aux_need, bp=bp, f_bs=f_bs, I_cd=I_cd, P_cd=P_cd, P_ic=P_ic,
                surplus=-P_aux_need, he3_kg_yr=he3_kg_yr, betaN=betaN, Rw=Rw, H=H)


def ledger_for(pt, M_n, eta_cd_wp, eta_ic_wp, extra_cryo_MW, name):
    P_heat = pt["P_cd"] + pt["P_ic"]
    P_el = pt["P_cd"] / eta_cd_wp + pt["P_ic"] / eta_ic_wp
    c = lg.Concept(P_fus=pt["P_fus"], f_n=pt["P_n"] / pt["P_fus"], M_n=M_n, P_heat=P_heat,
                   eta_heat=P_heat / P_el if P_el else 0.4, R_eq=R0,
                   extra_recirc={"extra coil nuclear cryo (thin shield)": extra_cryo_MW}, name=name)
    return lg.evaluate(c)


F_GW_MAX = 1.0   # Greenwald fraction ceiling [extrapolated: Greenwald 2002 PPCF 44 R27; ARC runs at 0.67]


def best_T(B0, H, betaN, Rw, f_Tburn, gamma_cd, M_n, eta_cd, eta_ic, extra_cryo_fn):
    best = None
    for T0 in np.arange(10.0, 201.0, 5.0):
        pt = dhe3_point(B0, T0, H, betaN, Rw, f_Tburn, gamma_cd)
        if pt["fG"] > F_GW_MAX:                      # density limit: fixed beta at low T means high n
            continue
        r = ledger_for(pt, M_n, eta_cd, eta_ic, extra_cryo_fn(pt), "scan")
        if best is None or r["P_net"] > best[1]["P_net"]:   # max net electric (Q_eng plateaus when heating dominates)
            best = (pt, r)
    return best


def extra_cryo_factory(asm, n_rate_arc, lam_ratio_used):
    ww = (asm.T_amb - asm.T_cold) / asm.T_cold / asm.f_carnot
    def f(pt):
        # shield is cut so that the neutron number reaching the coil equals ARC's; the coil sees ARC's 14 kW
        # (f_coil_nuc * 420 MW) rather than f_coil_nuc * P_n; when the gap floor binds, less is cut and it is lower
        q_arc = asm.f_coil_nuc * 0.8 * 525.0
        q_ledger = asm.f_coil_nuc * pt["P_n"]
        return max(q_arc * lam_ratio_used - q_ledger, 0.0) * ww
    return f


CASES = {
    #           lam  gap_min H/H_ARC   betaN Rw   f_Tburn gamma_cd M_n  eta_cd eta_ic
    "pessimistic": (0.07, 0.40, 0.85, None, 0.5, 1.0, 0.75, 1.0, 0.36, 0.60),
    "nominal":     (0.10, 0.35, 1.00, None, 0.6, 0.5, 1.00, 1.05, 0.36, 0.70),
    "optimistic":  (0.12, 0.30, 1.30, None, 0.8, 0.0, 1.20, 1.10, 0.45, 0.70),
}


def run_case(label, lam, gap_min, Hrel, betaN, Rw, f_Tburn, g_rel, M_n, eta_cd, eta_ic, verbose=True):
    asm = Assumptions()
    betaN = CAL["betaN"] if betaN is None else betaN
    H = Hrel * CAL["H"]                                 # confinement quality relative to what ARC needs in this model
    gamma_cd = g_rel * CAL["gamma_cd"]
    n_rate_arc = 0.8 * 525e6 / (14.07 * ph.MEV)
    # iterate: the neutron rate sets the gap, the gap sets B0, B0 sets the neutron rate
    B0 = B0_ARC
    for _ in range(30):
        pt, r = best_T(B0, H, betaN, Rw, f_Tburn, gamma_cd, M_n, eta_cd, eta_ic, lambda p: 0.0)
        ratio = pt["rate_n"] / n_rate_arc
        gap_arc, gap, B0_new = radial_build(ratio, lam, gap_min)
        if abs(B0_new - B0) < 1e-3:
            break
        B0 = B0_new
    # fraction of ARC coil neutron dose that the thinner shield lets through (1 if fully cut, less if the floor binds)
    cut_wanted = lam * np.log(1.0 / ratio)
    cut_used = (gap_arc - 0.10) - gap
    lam_ratio_used = ratio * np.exp(cut_used / lam) if lam > 0 else 1.0
    fx = extra_cryo_factory(asm, n_rate_arc, lam_ratio_used)
    pt, r = best_T(B0, H, betaN, Rw, f_Tburn, gamma_cd, M_n, eta_cd, eta_ic, fx)
    r = ledger_for(pt, M_n, eta_cd, eta_ic, fx(pt), f"HX D-He3 thin-shield, {label}")
    if verbose:
        print(f"\n=== {label}: lambda_shield {lam} m, gap floor {gap_min} m, H98 {H:.2f}, betaN {betaN:.2f}, Rw {Rw}, "
              f"T-burn {f_Tburn}, CD eff x{g_rel}, M_n {M_n}")
        print(f"  neutron-rate ratio to ARC {ratio:.4f} -> shield cut wanted {cut_wanted:.2f} m; gap ARC {gap_arc:.2f} m -> {gap:.2f} m")
        print(f"  B0 {pt['B0']:.2f} T (ARC 9.2), Ip {pt['Ip']:.1f} MA, T0 {pt['T0']:.0f} keV, n0 {pt['n0']/1e20:.2f}e20, "
              f"<n> {pt['navg']/1e20:.2f}e20 (f_GW {pt['fG']:.2f}), Zeff {pt['Zeff']:.2f}, W {pt['W']:.0f} MJ")
        print(f"  P_fus {pt['P_fus']:.0f} MW = DHe3 {pt['P_dhe3']:.0f} + DDn {pt['P_ddn']:.0f} + DDp {pt['P_ddp']:.0f} + DT {pt['P_dt']:.0f}; "
              f"P_n {pt['P_n']:.0f} MW ({100*pt['P_n']/pt['P_fus']:.1f} %)")
        print(f"  P_charged {pt['P_ch']:.0f}, brems {pt['P_br']:.0f}, synch {pt['P_syn']:.0f}, transport {pt['P_loss']:.0f} -> "
              f"aux needed {pt['P_aux_need']:.0f} MW")
        print(f"  beta_p {pt['bp']:.2f} (ARC {CAL['bp']:.2f}) f_bs {pt['f_bs']:.2f}, I_cd {pt['I_cd']:.1f} MA, P_cd {pt['P_cd']:.0f} MW, "
              f"extra ICRF {pt['P_ic']:.0f} MW; He-3 burn {pt['he3_kg_yr']:.0f} kg/yr")
        print("  " + lg.report(r).replace("\n", "\n  "))
    return pt, r


if __name__ == "__main__":
    print("ARC calibration of this 0-D model (D-T, 9.2 T, ARC V0 525 MW / 38.6 MW heating):")
    print(f"  q95 {Q95:.2f}, density x{CAL['dens_scale']:.2f} to hit 525 MW, <n> {CAL['navg20']:.2f}e20, W {CAL['W']:.0f} MJ, "
          f"brems {CAL['Pbr']:.1f}, synch {CAL['Psyn']:.1f}, transport {CAL['Ploss']:.0f} MW")
    print(f"  model H98 for ARC {CAL['H']:.2f}, betaN {CAL['betaN']:.2f}, beta_p {CAL['bp']:.2f}, "
          f"LHCD eff gamma {CAL['gamma_cd']:.2f} (1e20 A/W/m^2)")
    print(f"  {lg.report(lg.evaluate(lg.arc_reference())).splitlines()[0]}")
    res = {}
    for k, v in CASES.items():
        res[k] = run_case(k, *v)
    nom = res["nominal"][0]
    print(f"\nNominal: Q_plasma = P_fus/P_aux = {nom['P_fus']/(nom['P_cd']+nom['P_ic']):.3f}; "
          f"beta_N for P_fus 525 MW at this field and T (P_fus ~ beta^2): {CAL['betaN']*np.sqrt(525/nom['P_fus']):.1f}")
    print("\nQ_eng over (beta_N, H98/H98_ARC) at nominal build, Rw, T-burn, CD (T0 optimised; tokamak beta_N limit about 4-6):")
    print("  beta_N \\ H/H_ARC" + "".join(f"{H:>8.2f}" for H in (0.85, 1.0, 1.5, 2.0)))
    for bN in (2.6, 4.0, 6.0, 10.0):
        row = []
        for H in (0.85, 1.0, 1.5, 2.0):
            a = list(CASES["nominal"]); a[2], a[3] = H, bN
            row.append(run_case("s", *a, verbose=False)[1]["Q_eng"])
        print(f"  {bN:>6.1f}          " + "".join(f"{q:>8.2f}" for q in row))
    print("\nNominal Q_eng vs H98 and vs gap floor (field), other nominal inputs:")
    for H in (0.85, 1.0, 1.3, 1.6, 2.0):
        a = list(CASES["nominal"]); a[2] = H
        pt, r = run_case("s", *a, verbose=False)
        print(f"  H98 {H*CAL['H']:.2f} (x{H:.2f} ARC): B0 {pt['B0']:.1f} T, T0 {pt['T0']:.0f} keV, P_fus {pt['P_fus']:.0f} MW, aux {pt['P_cd']+pt['P_ic']:.0f} MW, "
              f"P_net {r['P_net']:.0f} MW, Q_eng {r['Q_eng']:.2f}")
    for gmin, lam in ((0.85 - 0.10, 0.0), (0.55, 0.10), (0.35, 0.10), (0.25, 0.20)):
        a = list(CASES["nominal"]); a[0], a[1] = lam, gmin
        pt, r = run_case("s", *a, verbose=False)
        print(f"  gap floor {gmin:.2f} m (lambda {lam:.2f} m): B0 {pt['B0']:.1f} T, P_fus {pt['P_fus']:.0f} MW, "
              f"synch {pt['P_syn']:.0f} MW, Q_eng {r['Q_eng']:.2f}")
    print("\nNominal build, fusion power vs T0 (reactivity optimum vs loss optimum):")
    a = list(CASES["nominal"])
    for T0 in (20.0, 40.0, 60.0, 80.0, 100.0):
        pt = dhe3_point(nom['B0'], T0, a[2] * CAL['H'], CAL['betaN'], a[4], a[5], CAL['gamma_cd'] * a[6])
        print(f"  T0 {T0:.0f} keV: P_fus {pt['P_fus']:.0f} MW, brems {pt['P_br']:.0f}, synch {pt['P_syn']:.0f}, "
              f"transport {pt['P_loss']:.0f} MW, aux needed {pt['P_aux_need']:.0f} MW")
    print("\nHe-3 supply: terrestrial ~2-3 kg/yr covers about 0.05 GW of D-He3 fusion (r2 hot-ion-dhe3);"
          f" nominal plant burns {res['nominal'][0]['he3_kg_yr']:.0f} kg/yr")
    # the decisive number: fusion power per (total kinetic pressure)^2, 50:50 mixes, flat profiles
    dt = max(0.25 * ph.sigv_bh("DT", T) * ph.Q["DT"] / (4 * T ** 2) for T in np.arange(5.0, 40.0, 1.0))
    dh_T = np.arange(10.0, 200.0, 1.0)
    dh_v = [0.04 * ph.sigv_bh("DHe3", T) * ph.Q["DHe3"] / T ** 2 for T in dh_T]
    i = int(np.argmax(dh_v))
    g = (12.68 / B0_ARC) ** 4
    print(f"\nFusion power per pressure^2 (flat, 50:50): D-T best / D-He3 best (at {dh_T[i]:.0f} keV) = {dt / dh_v[i]:.0f}; "
          f"thin-shield field gain at fixed beta_N (12.68/9.2)^4 = {g:.2f}; "
          f"ARC 525 MW x {g:.2f} / {dt / dh_v[i]:.0f} = {525 * g / (dt / dh_v[i]):.0f} MW ceiling before losses")
