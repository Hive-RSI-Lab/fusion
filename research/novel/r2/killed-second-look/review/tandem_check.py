"""Reviewer's independent recompute of the (a1) tandem-mirror headline (25 T chokes, f_phys 1,
nu 1, R_p 12.1): shortest L_c with Q_eng >= 1, written from the README equations and the
MINIMARS Table 1 numbers, without importing the track's src/. Then three sensitivities the
track did not run:
  1. finite alpha gyroradius (prompt alpha loss) at the B_c = 1.5 T grid edge;
  2. a B_c floor (no point below 2.0 T or below MINIMARS' 2.67 T);
  3. a larger fixed site load.
Run: python review/tandem_check.py  (numpy only)."""
import math, json, sys
import numpy as np

e, mu0, mp = 1.602176634e-19, 4e-7 * math.pi, 1.67262192e-27
m_alpha = 6.6446573e-27

def sv_dt(T):  # Bosch-Hale 1992 D-T Maxwellian reactivity, m^3/s
    BG, mrc2 = 34.3827, 1124656.0
    C1, C2, C3, C4, C5, C6, C7 = 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C1 * th * math.sqrt(xi / (mrc2 * T ** 3)) * math.exp(-3 * xi) * 1e-6

def tau_ii(n, T):  # NRL ion collision time, D-T mean mass 2.5
    lnl = 24 - math.log(math.sqrt(n * 1e-6) / (T * 1e3))
    return 2.09e7 * (T * 1e3) ** 1.5 * math.sqrt(2.5) / (n * 1e-6 * lnl)

# MINIMARS, UCRL-92631 Table 1 (B_ch is 26 T in the report; the track uses 24 T -> both run)
MM = dict(P_fus=1219.0, L_c=82.0, a=0.5, B_c=2.67, beta=0.6, B_p=1.98, P_NB=7.76, P_EC=31.8,
          phi_c=132.0, phi_e=146.0, L_p=8.0)
T = 30.0
E_DT = 17.59e6 * e

def core(B_c, L_c):
    n = MM["beta"] * B_c ** 2 / (2 * mu0) / (2 * T * 1e3 * e)
    return n, math.pi * MM["a"] ** 2 * L_c, n * n / 4 * sv_dt(T) * E_DT * math.pi * MM["a"] ** 2 * L_c / 1e6

def p_axial(n, V, R):
    X = MM["phi_c"] / T
    G = 0.5 * (2 * R + 1) / (2 * R) * math.log(4 * R + 2)
    tau = math.sqrt(math.pi) / 2 * tau_ii(n, T) * G * X * math.exp(X) / (1 + 1 / (2 * X))
    return n * V / tau * (MM["phi_c"] + MM["phi_e"] + 2 * T) * 1e3 * e / 1e6

def calib(B_ch_mm):
    n0, V0, pf = core(MM["B_c"], MM["L_c"])
    C = MM["P_fus"] / pf
    Pbr0 = C * 5.35e-37 * n0 ** 2 * math.sqrt(T) * V0 / 1e6
    Ptrap0 = 0.2 * MM["P_fus"] - p_axial(n0, V0, B_ch_mm / MM["B_c"]) - Pbr0
    return dict(C=C, n0=n0, Ptrap0=Ptrap0, Rp0=B_ch_mm / MM["B_p"])

def alpha_prompt_loss(B_c, beta, a=0.5, r_wall=0.7, N=200000, seed=1):
    """Fraction of 3.5 MeV alphas whose first gyro-orbit reaches r_wall in a straight solenoid.
    Field inside the plasma: B_c*sqrt(1-beta*(1-r^2/a^2)) (diamagnetic well, parabolic pressure);
    the orbit uses the local field at birth (crude, adequate for a fraction). Birth ~ (1-r^2/a^2)^2."""
    rng = np.random.default_rng(seed)
    # sample birth radius from r*(1-r^2)^2 on [0,a]: u=r^2/a^2 ~ (1-u)^2 -> u = 1-(1-U)^(1/3)
    U = rng.random(N)
    r = a * np.sqrt(1 - (1 - U) ** (1 / 3))
    mu = rng.uniform(-1, 1, N)
    vperp = math.sqrt(2 * 3.52e6 * e / m_alpha) * np.sqrt(1 - mu ** 2)
    Bloc = B_c * np.sqrt(1 - beta * (1 - r ** 2 / a ** 2))
    rho = m_alpha * vperp / (2 * e * Bloc)
    phase = rng.uniform(0, 2 * math.pi, N)
    # guiding centre at distance rho from the birth point; orbit max radius = |gc| + rho
    gcx, gcy = r + rho * np.cos(phase), rho * np.sin(phase)
    rmax = np.hypot(gcx, gcy) + rho
    return float(np.mean(rmax > r_wall))

def machine(L_c, B_c, B_ch=25.0, f_phys=1.0, cal=None, f_alpha_lost=0.0, site_fixed_per50=10.0,
            Rp=None):
    n, V, pf = core(B_c, L_c)
    P_fus = cal["C"] * pf
    Pa_tot = 0.2 * P_fus
    Pa = Pa_tot * (1 - f_alpha_lost)
    Rp = Rp or cal["Rp0"]
    B_p = B_ch / Rp
    s = (n / cal["n0"]) ** 2 * (B_c / MM["B_c"]) * (MM["B_p"] / B_p) ** 2 * math.log(cal["Rp0"]) / math.log(Rp)
    s *= (Rp / cal["Rp0"]) ** (-2)  # nu = 1
    P_trap = cal["Ptrap0"] * s * f_phys
    P_ec = (MM["P_NB"] + MM["P_EC"]) * s * f_phys
    P_ax = p_axial(n, V, B_ch / B_c)
    P_br = cal["C"] * 5.35e-37 * n ** 2 * math.sqrt(T) * V / 1e6
    P_cc = max(0.0, P_trap + P_ax + P_br - Pa)
    fNB = MM["P_NB"] / (MM["P_NB"] + MM["P_EC"])
    P_hcd = P_ec * (fNB / 0.25 + (1 - fNB) / 0.35) + P_cc / 0.25
    P_end = Pa + P_ec + P_cc - P_br
    L_tot = L_c + 2 * (MM["L_p"] * MM["B_p"] / B_p + 10.0)
    # ledger: constants of reactor/plant.py (M_n 1.2, eta_th 0.40, pump 1%, site 4.35% of P_th, fuel 15.2/2000)
    P_th = 1.2 * (14.07 / 17.59) * P_fus + P_br + (Pa_tot - Pa)   # lost alphas land on the wall as heat
    P_pump = 0.01 * P_th
    P_gross = 0.40 * (P_th + 0.9 * P_pump) + 0.68 * P_end
    P_rec = (P_hcd + 3.0 * L_tot / 124 + P_pump + 15.2 / 2000 * P_fus + 2.0
             + site_fixed_per50 * L_tot / 50 + 0.0435 * P_th)
    return dict(L_c=L_c, B_c=B_c, P_fus=P_fus, L_tot=L_tot, Q_eng=P_gross / P_rec, P_cc=P_cc)

L_GRID = (10, 15, 20, 25, 30, 40, 50, 60, 70, 82, 100, 120, 160, 200)
BC_GRID = (1.5, 2.0, 2.67, 3.5, 5.0)

def shortest(cal, B_ch, f_phys, bc_min=0.0, alpha=False, site=10.0, q=1.0):
    best = None
    for L in L_GRID:
        for Bc in BC_GRID:
            if Bc < bc_min or B_ch / Bc < 3:
                continue
            fl = alpha_prompt_loss(Bc, MM["beta"]) if alpha else 0.0
            m = machine(L, Bc, B_ch, f_phys, cal, fl, site)
            if m["Q_eng"] >= q and (best is None or (m["L_c"], m["P_fus"]) < (best["L_c"], best["P_fus"])):
                best = dict(m, f_alpha_lost=fl)
        if best:
            return best
    return None

if __name__ == "__main__":
    out = {}
    for Bmm in (24.0, 26.0):
        cal = calib(Bmm)
        key = "MINIMARS_choke_%dT" % Bmm
        out[key] = dict(C_cal=cal["C"], P_trap0=cal["Ptrap0"],
                        headline_25T_f1=shortest(cal, 25.0, 1.0),
                        headline_20T_f1=shortest(cal, 20.0, 1.0),
                        headline_17T_f1=shortest(cal, 17.0, 1.0),
                        with_alpha_loss_25T=shortest(cal, 25.0, 1.0, alpha=True),
                        with_alpha_loss_17T=shortest(cal, 17.0, 1.0, alpha=True),
                        Bc_min_2p0_25T=shortest(cal, 25.0, 1.0, bc_min=2.0),
                        Bc_min_2p67_25T=shortest(cal, 25.0, 1.0, bc_min=2.67),
                        Bc_min_2p67_17T=shortest(cal, 17.0, 1.0, bc_min=2.67),
                        site_30MW_per50m_25T=shortest(cal, 25.0, 1.0, site=30.0),
                        f3_alpha_loss_25T=shortest(cal, 25.0, 3.0, alpha=True))
    out["alpha_prompt_loss_fraction"] = {str(b): alpha_prompt_loss(b, MM["beta"]) for b in BC_GRID}
    out["alpha_prompt_loss_fraction_vacuum_field"] = {str(b): alpha_prompt_loss(b, 0.0) for b in BC_GRID}
    rho = lambda B: m_alpha * math.sqrt(2 * 3.52e6 * e / m_alpha) / (2 * e * B)
    out["alpha_gyroradius_m_vacuum"] = {str(b): rho(b) for b in BC_GRID}
    json.dump(out, sys.stdout, indent=1, default=float)
    print()
