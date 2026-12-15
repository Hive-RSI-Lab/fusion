"""(c) Square-well QI chain, salvage version: straight B_max throats, bends on the flanks, at large aspect ratio.

Decisive question: what aspect ratio does the salvage force, and what does that cost in machine size for
Q_eng >= 1 and >= 2 against a compact QI/QA baseline at the same physics assumptions?

Geometry constraint (round-1 critique, Fenchel + vacuum grad ln B = kappa):
    delta = a kappa_bar = a / (f_p R) = 1 / (f_p A)  ->  A >= A_min = 1 / (f_p delta_max)

Power balance: 0-D with profiles n0 (1-rho^2)^alpha_n, T0 (1-rho^2)^alpha_T, ISS04 confinement x H,
beta, Sudo-density and neutron-wall-load caps, steady state, ECRH heating, lab plant ledger
(reactor/plant.py Assumptions, vectorised here and checked against plant.power_ledger).
"""
import math
import numpy as np
from common import *

plant = lab_plant()
ASM = plant.Assumptions()

RHO = np.linspace(0.0, 1.0, 201)[1:] - 0.0025          # mid-points
DRHO = 1.0 / 200


def iss04_ms(a, R, P, n19, B, iota, H=1.0):
    """ISS04 (Yamada et al. 2005), as written in arXiv 2004.11426 eq. A1. tau in ms."""
    return H * 134.0 * a ** 2.28 * R ** 0.64 * P ** -0.61 * n19 ** 0.54 * B ** 0.84 * iota ** 0.41


def ledger_vec(P_fus, P_heat, R0, eta_heat=None):
    """Steady-state lab ledger (same formulas and constants as reactor/plant.py power_ledger)."""
    asm = ASM
    eta_h = eta_heat if eta_heat is not None else asm.eta_wp["ECRH"]
    P_n = plant.F_NEUTRON * P_fus
    P_al = P_fus - P_n
    P_th = asm.M_n * P_n + P_al + P_heat
    P_pump = asm.f_pump * P_th
    P_gross = asm.eta_th * (P_th + asm.f_pump_heat * P_pump)
    ww = (asm.T_amb - asm.T_cold) / asm.T_cold / asm.f_carnot
    ww_sh = (asm.T_amb - asm.T_shield) / asm.T_shield / asm.f_carnot_shield
    size = (R0 / 3.3) ** 2
    P_cryo = (asm.f_coil_nuc * P_n + asm.q_static_kW * 1e-3 * size) * ww + asm.q_shield_kW * 1e-3 * size * ww_sh
    P_site_fixed = asm.P_site_ref * (R0 / asm.R0_site_ref) ** 2
    P_recirc = (P_heat / eta_h + P_cryo + P_pump + asm.p_fuel_cycle * P_fus + asm.P_magnet_ps
                + P_site_fixed + asm.f_site * P_th)
    return P_gross, P_recirc, P_gross / P_recirc


def check_ledger():
    out = []
    for (pf, ph, R) in ((525.0, 38.6, 3.3), (958.0, 1.0, 8.0), (2000.0, 20.0, 18.5)):
        r = plant.power_ledger(plant.OperatingPoint(P_fus=pf, P_heat=ph, R0=R, heating={"ECRH": 1.0}))
        g, rc, q = ledger_vec(pf, ph, R)
        out.append(dict(P_fus=pf, P_heat=ph, R0=R, Q_eng_plant=r["Q_eng"], Q_eng_vec=float(q)))
        assert abs(r["Q_eng"] - q) < 1e-9 * max(1, q), (r["Q_eng"], q)
    return out


def grid_point(R, a, B, H=1.0, iota=0.9, alpha_n=0.5, alpha_T=1.0, f_dil=0.85, Zeff=1.6,
               n0=None, T0=None, kappa_v=1.0):
    """Vectorised over n0 (1e20 m^-3) and T0 (keV) arrays (broadcast). Returns dict of arrays."""
    V = 2 * math.pi ** 2 * R * a ** 2 * kappa_v
    w = 2 * RHO * DRHO                                    # dV / V
    prof_n = (1 - RHO ** 2) ** alpha_n
    prof_T = (1 - RHO ** 2) ** alpha_T
    n = n0[..., None] * 1e20 * prof_n                     # electrons
    T = T0[..., None] * prof_T
    Tc = np.maximum(T, 0.3)
    nbar = (n * w).sum(-1)
    pbar = (n * T * w).sum(-1)                            # <n_e T>
    W = 1.5 * (1 + f_dil) * pbar * 1e3 * e * V / 1e6      # MJ, ions + electrons, T_i = T_e
    P_fus = ((f_dil * n / 2) ** 2 * sigv(Tc, "DT") * E_DT * w).sum(-1) * V / 1e6
    P_br = (brems(n, Tc, Zeff) * w).sum(-1) * V / 1e6
    beta = 2 * mu0 * (1 + f_dil) * pbar * 1e3 * e / B ** 2
    C = iss04_ms(a, R, 1.0, nbar / 1e19, B, iota, H) / 1e3     # tau = C P^-0.61 (s)
    P_loss = (W / C) ** (1 / 0.39)                       # MW: W = C P^0.39
    P_al = 0.2 * P_fus
    P_aux = P_loss + P_br - P_al
    tauE = W / P_loss
    P_heat_tot = P_al + np.maximum(P_aux, 0)
    n_sudo = 0.25 * np.sqrt(P_heat_tot * B / (a ** 2 * R))       # 1e20, line average ~ nbar
    A_wall = 4 * math.pi ** 2 * R * (a + 0.15)
    wall = 0.8 * P_fus / A_wall
    return dict(P_fus=P_fus, P_aux=P_aux, P_brem=P_br, beta=beta, tauE=tauE, nbar=nbar, W=W,
                n_sudo=n_sudo, wall=wall, V=V)


N0 = np.linspace(0.2, 6.0, 59)
T0 = np.linspace(6.0, 50.0, 45)
NN, TT = np.meshgrid(N0, T0, indexing="ij")


def best_point(R, A, B, H=1.0, beta_max=0.05, iota=0.9, wall_max=3.0, P_aux_min=2.0, **kw):
    a = R / A
    g = grid_point(R, a, B, H, iota, n0=NN, T0=TT, **kw)
    # H is an upper bound on confinement: an over-ignited grid point (P_aux < 0) is held by spoiling
    # confinement down to balance and runs at the minimum aux power, so Q_eng is monotone in H.
    ok = (g["beta"] <= beta_max) & (g["nbar"] / 1e20 <= g["n_sudo"]) & (g["wall"] <= wall_max)
    if not ok.any():
        return None
    P_heat = np.maximum(g["P_aux"], P_aux_min)
    _, _, Q = ledger_vec(g["P_fus"], P_heat, R)
    Q = np.where(ok, Q, -1)
    i = np.unravel_index(np.argmax(Q), Q.shape)
    return dict(R=R, A=A, a=a, B=B, H=H, beta_max=beta_max, Q_eng=float(Q[i]), P_fus=float(g["P_fus"][i]),
                P_heat=float(P_heat[i]), n0=float(NN[i]), T0=float(TT[i]), beta=float(g["beta"][i]),
                tauE=float(g["tauE"][i]), wall=float(g["wall"][i]))


R_GRID = np.round(np.concatenate([np.arange(3.0, 10.0, 0.5), np.arange(10.0, 30.0, 1.0), np.arange(30.0, 62.0, 2.0)]), 2)


def r_min(A, B, H, beta_max, Q_target, **kw):
    for R in R_GRID:
        b = best_point(R, A, B, H, beta_max, **kw)
        if b and b["Q_eng"] >= Q_target:
            return b
    return None


def benchmark_w7x():
    """W7-X OP1.2 record: tau_E ~ 0.2 s at n = 0.8e20 (IPP press release 04/2018) [M].
    a = 0.53 m, R = 5.5 m, B = 2.5 T, iota ~ 1 [A, standard configuration], P_abs 4-6 MW [A]."""
    out = []
    for P in (4.0, 5.0, 6.0):
        out.append(dict(P_MW=P, tau_ISS04_s=iss04_ms(0.53, 5.5, P, 8.0, 2.5, 1.0) / 1e3, tau_meas_s=0.2))
    return out


def benchmark_helios():
    """Helios (Thea Energy, arXiv 2512.08027 Table 1) [X]: R 8, a 1.8, B 6, P_fus 958 MW, beta 2.7 %,
    tau_E 1.8 s, H_ISS04 1.4, peak n_e 2.1e20, peak T_i 20 keV, aux < 1 MW ignited.
    Our 0-D at their peak values and H = 1.4: does tau_E, P_fus, beta come out close?"""
    res = {}
    for alpha_n, alpha_T in ((0.3, 1.0), (0.5, 1.0), (0.5, 1.5)):
        g = grid_point(8.0, 1.8, 6.0, 1.4, 0.9, alpha_n, alpha_T, n0=np.array([2.1]), T0=np.array([20.0]))
        res[f"an{alpha_n}_aT{alpha_T}"] = dict(P_fus=float(g["P_fus"][0]), beta=float(g["beta"][0]), tauE=float(g["tauE"][0]),
                                               P_aux=float(g["P_aux"][0]), wall=float(g["wall"][0]))
    b = best_point(8.0, 8.0 / 1.8, 6.0, 1.4, 0.03)
    _, _, Q_pub_ledger = ledger_vec(958.0, 1.0, 8.0)
    return dict(published=dict(P_fus=958, beta=0.027, tauE=1.8, H=1.4, P_gross_e=438, P_net_e=390,
                               Q_eng_derived_gross_over_gross_minus_net=438 / (438 - 390),
                               Q_eng_derived_gross_over_aux70=438 / 70.0,
                               note="Helios paper states no plant Q: P_gross 438 MWe and P_net 390 MWe (Sec 4.4), ~70 MW auxiliary (Sec 4.6)"),
                ours_at_published_peaks=res, lab_ledger_Q_eng_at_958MW=float(Q_pub_ledger), ours_best_at_beta3=b)


if __name__ == "__main__":
    chk = check_ledger()
    w7x = benchmark_w7x()
    hel = benchmark_helios()
    # geometry: A_min from the bend-distortion constraint
    amin = [dict(f_p=fp, delta_max=d, A_min=1 / (fp * d)) for fp in (0.3, 0.45, 0.6) for d in (0.05, 0.1, 0.15)]
    # main scan: R_min for Q_eng >= 1 and >= 2 vs A
    rows = []
    for B in (5.5, 6.0, 8.0):
        for H in (1.0, 1.4, 2.0):
            for bm in (0.03, 0.05):
                for A in (4.5, 8.0, 12.7, 15.0, 20.0, 30.0):
                    r1 = r_min(A, B, H, bm, 1.0)
                    r2 = r_min(A, B, H, bm, 2.0)
                    rows.append(dict(A=A, B=B, H=H, beta_max=bm,
                                     R_min_Q1=r1["R"] if r1 else None, P_fus_Q1=r1["P_fus"] if r1 else None,
                                     R_min_Q2=r2["R"] if r2 else None, P_fus_Q2=r2["P_fus"] if r2 else None,
                                     at_Q2=r2))
    # CIEMAT-pw1 reactor point (R 18.5, A 12.7, B 5.5, beta 3 %): what our model gives there
    pw1 = {f"H{H}": best_point(18.5, 12.7, 5.5, H, 0.03) for H in (1.0, 1.4)}
    save("sqwell_qi.json", dict(ledger_check=chk, benchmark_w7x=w7x, benchmark_helios=hel, A_min=amin,
                                ciemat_pw1_point=pw1, scan=rows))
    print("ledger check:", chk)
    print("W7-X:", w7x)
    print("Helios:", hel)
    print("A_min:", [(x["f_p"], x["delta_max"], round(x["A_min"], 1)) for x in amin])
    print("CIEMAT-pw1 point:", pw1)
    for r in rows:
        print("B %.1f H %.1f bmax %.2f A %5.1f  R_min(Q>=1) %s  P_fus %s   R_min(Q>=2) %s  P_fus %s" % (
            r["B"], r["H"], r["beta_max"], r["A"], r["R_min_Q1"], None if r["P_fus_Q1"] is None else round(r["P_fus_Q1"]),
            r["R_min_Q2"], None if r["P_fus_Q2"] is None else round(r["P_fus_Q2"])))
