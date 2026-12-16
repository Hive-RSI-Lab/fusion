"""EPED-type pedestal for the W4 ARC-like envelope (conv/ convergence check).

Two EPED1 constraints:
  (1) KBM width (Snyder et al., PoP 16 056118 (2009); NF 51 103016 (2011)):
        Delta_psiN = c1 * beta_p,ped^0.5,  c1 = 0.076,  beta_p,ped = 2 mu0 p_ped / Bp_bar^2,
        Bp_bar = mu0 Ip / L,  L = LCFS perimeter ~ 2 pi a sqrt((1 + kappa^2)/2).
        As quoted in Anastopoulos Tzanis et al., NF (2026) accepted manuscript, doi 10.1088/1741-4326/ae7b56.
  (2) Peeling-ballooning limit, represented by a critical normalised pressure gradient
        alpha = 2 mu0 R0 q95^2 p_ped / (B0^2 Delta_r)  <=  C_PB * alpha_crit,
        alpha_crit = 0.64 kappa^2.2 (1 + delta)^0.9.
        Source of the alpha_crit shape fit: Dunne et al., NF 64 124003 (2024), doi 10.1088/1741-4326/ad89da.
        That fit is the critical alpha at psi_N = 0.99 from IPED/EPED1.0 (D = 0.076) and HELENA/MISHKA runs on
        AUG-like shapes. [assumption] It is used here as a pedestal-average limit, with q95 (ITER formula) in
        place of the local q.
        C_PB is calibrated once so that the same proxy gives the published EPED result for SPARC V2:
        p_ped of about 0.30 MPa at n_ped of about 3e20, with B 12.2 T, Ip 8.7 MA, R 1.85 m, a 0.57 m,
        kappa_sep 1.97 and delta_sep 0.54.
        Source: Hughes et al., J. Plasma Phys. 86 865860504 (2020), abstract and Sec. 3.
        [assumption: one-point calibration. SPARC is on the peeling-limited branch, and ARC at
        n_ped/n_G ~ 0.55 may be nearer the ballooning branch, where EPED gives less. So this is optimistic.]
  Conversion of width: Delta_rho = f_psi * Delta_psiN, f_psi = 0.75.
        This is (psi_b - psi_0) / psi'(1) for a parabolic current profile. [assumption]
        C_PB absorbs f_psi in p_ped, so f_psi only moves the pedestal location.
  T_ped = p_ped / (2 n_e,ped). This is the EPED convention p = 2 n_e T_e (Hughes 2020, Sec. 3.1).
"""
import numpy as np

MU0 = 4e-7 * np.pi
C1 = 0.076
F_PSI = 0.75
SPARC = dict(R0=1.85, a=0.57, kappa=1.97, delta=0.54, B0=12.2, Ip=8.7)
P_SPARC = 0.30e6          # Pa, EPED, Hughes et al. 2020


def q95(R0, a, kappa, delta, B0, Ip):
    e = a / R0
    return 5 * a ** 2 * B0 / (R0 * Ip) * (1 + kappa ** 2 * (1 + 2 * delta ** 2 - 1.2 * delta ** 3)) / 2 \
        * (1.17 - 0.65 * e) / (1 - e ** 2) ** 2


def alpha_crit(kappa, delta):
    return 0.64 * kappa ** 2.2 * (1 + delta) ** 0.9


def ped_pressure(R0, a, kappa, delta, B0, Ip, C_PB=1.0, f_psi=F_PSI, c1=C1):
    """Closed-form solution of the two constraints. Returns p_ped (Pa), beta_p,ped, Delta_psiN, Delta_rho."""
    q = q95(R0, a, kappa, delta, B0, Ip)
    L = 2 * np.pi * a * np.sqrt((1 + kappa ** 2) / 2)
    Bp = MU0 * Ip * 1e6 / L
    # p = C_PB alpha_c B^2 Delta_r / (2 mu0 R q^2);  Delta_r = a f_psi c1 sqrt(2 mu0 p) / Bp
    sp = C_PB * alpha_crit(kappa, delta) * B0 ** 2 * a * f_psi * c1 * np.sqrt(2 * MU0) / (2 * MU0 * R0 * q ** 2 * Bp)
    p = sp ** 2
    bp = 2 * MU0 * p / Bp ** 2
    dpsi = c1 * np.sqrt(bp)
    return dict(p_ped=p, beta_p_ped=bp, dpsiN=dpsi, drho=f_psi * dpsi, q95=q, alpha_crit=alpha_crit(kappa, delta), Bp=Bp)


def calib():
    p1 = ped_pressure(**SPARC)["p_ped"]
    return float(np.sqrt(P_SPARC / p1))


def eped(R0=4.40, a=1.13, kappa=1.84, delta=0.375, B0=9.2, Ip=7.8, n_avg=1.30, n_shape=None):
    C = calib()
    r = ped_pressure(R0, a, kappa, delta, B0, Ip, C_PB=C)
    rho_ped = 1 - r["drho"]
    if n_shape is None:
        n_shape = lambda x: 0.4 + 0.75 * (1 - x ** 2) ** 0.25      # noqa: E731  (deep/transport.py profile)
    ne_ped = n_avg * 1e20 * n_shape(rho_ped)
    T_ped = r["p_ped"] / (2 * ne_ped * 1e3 * 1.602176634e-19)
    r.update(C_PB=C, rho_ped=rho_ped, ne_ped=ne_ped, T_ped=T_ped,
             nG=Ip / (np.pi * a ** 2), fG_ped=ne_ped / 1e20 / (Ip / (np.pi * a ** 2)))
    return r


if __name__ == "__main__":
    r = eped()
    for k, v in r.items():
        print(f"  {k:12s} {v:.4g}")
    it = ped_pressure(6.2, 2.0, 1.85, 0.485, 5.3, 15.0, C_PB=r["C_PB"])
    print(f"  ITER check: p_ped {it['p_ped']/1e3:.0f} kPa, Delta_psiN {it['dpsiN']:.3f}"
          " (EPED1 ITER baseline ~80-100 kPa is an unverified recollection)")
