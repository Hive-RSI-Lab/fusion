"""Numbers for research/invent/rejected/c5-compact.md (wall C5, confinement at bench volume).

Run from the repo root:  .envs/sys/bin/python research/invent/rejected/c5_compact_calcs.py   (~5 s)
Every row of c5-compact.md quotes a line printed here. Sources are in the .md table.
"""
import os
import sys

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402

KEV = 1e3 * ph.E_CH
EPS0 = 8.8541878128e-12
M_E = 9.1093837e-31
M_D = 2.01410 * ph.AMU
E_DD = 0.5 * (3.27 + 4.03) * ph.MEV          # mean prompt energy per D-D reaction, J
P_MIN = 10e3 / 0.15                            # fusion power that covers a 10 kW bench BOP at eta_th 0.15, W


def pdd(n, T):
    """D-D fusion power density (both branches, prompt products), W/m^3, n = deuteron density."""
    return 0.5 * n * n * (ph.sigv_bh("DDn", T) * 3.27 + ph.sigv_bh("DDp", T) * 4.03) * ph.MEV


def n_beta(beta, B, T):
    """Deuteron (= electron) density at pressure beta B^2/2mu0 with Te = Ti = T."""
    return beta * B ** 2 / (2 * ph.MU0) / (2 * T * KEV)


def best_T_beta_limited():
    """T that maximises the beta-limited D-D power density, <sigma v> E / T^2."""
    Ts = np.arange(5.0, 200.0, 1.0)
    f = [pdd(1.0, T) / T ** 2 for T in Ts]
    return Ts[int(np.argmax(f))]


def row_power_density():
    print("== 0. beta-limited D-D power density and the volume that makes P_min =", f"{P_MIN / 1e3:.1f} kW")
    T = best_T_beta_limited()
    print(f"   best T for p_fus at fixed pressure: {T:.0f} keV")
    for label, beta, B in (("bench ST, copper", 0.20, 1.0), ("HTS tokamak", 0.037, 12.0), ("dipole plasma", 0.5, 0.1),
                           ("mirror centre", 0.9, 2.0), ("FRC in 15 T", 0.755, 15.0)):
        n = n_beta(beta, B, T)
        p = pdd(n, T)
        print(f"   {label:18s} beta {beta:5.3f} B {B:5.1f} T: n {n:.2e}, p_fus {p:.3e} W/m^3, volume for P_min {P_MIN / p:.3e} m^3")


def row_copper_tokamak():
    print("== 1. copper high-field compact tokamak (Ignitor-type), R 0.6 a 0.2 kappa 1.7, D-D at the beta limit")
    R, a, kap, d, q95 = 0.6, 0.2, 1.7, 0.3, 3.5
    V = 2 * np.pi ** 2 * R * a ** 2 * kap
    T = 20.0
    for B in (6.0, 10.0, 13.0):
        Ip = ph.ip_from_q95(q95, R, a, kap, d, B)
        beta = 3.0 * Ip / (a * B) / 100.0
        P_fus = pdd(n_beta(beta, B, T), T) * V
        NI = 2 * np.pi * R * B / ph.MU0
        r_cp = R - a - 0.10                                  # centre-post radius behind a 10 cm gap [invented]
        A_cp = np.pi * r_cp ** 2 * 0.8                       # copper fill 0.8 [invented]
        l_in = 2 * kap * (a + 0.10)                          # inner-leg length
        P_tf = 1.5 * 1.7e-8 * NI ** 2 * l_in / A_cp          # outer legs add 50 % [invented]; rho_Cu(293 K) 1.7e-8
        P_tf77 = P_tf * (0.21 / 1.7) * (1 + 10.0)            # LN2-cooled copper, rho 0.21e-8, 10 W/W at 77 K
        print(f"   B {B:4.1f} T: Ip {Ip:.2f} MA, NI {NI:.2e} A-turns, TF ohmic {P_tf / 1e6:7.1f} MW (293 K)"
              f" / {P_tf77 / 1e6:6.1f} MW (77 K incl. cryo); P_fus at perfect confinement {P_fus / 1e3:7.1f} kW;"
              f" TF/P_fus {P_tf77 / P_fus:.0f} (77 K)")


def row_bench_st():
    print("== 2. bench spherical tokamak, copper, R 0.3 A 1.5 kappa 2, B 1 T, beta_t 0.2 (START-class), D-D 20 keV")
    R, a, kap, B, beta, T = 0.3, 0.2, 2.0, 1.0, 0.20, 20.0
    V = 2 * np.pi ** 2 * R * a ** 2 * kap
    P_fus = pdd(n_beta(beta, B, T), T) * V
    NI = 2 * np.pi * R * B / ph.MU0
    r_cp = 0.06
    P_tf = 1.5 * 1.7e-8 * NI ** 2 * (2 * kap * (a + 0.05)) / (np.pi * r_cp ** 2 * 0.8)
    print(f"   V {V:.3f} m^3, n {n_beta(beta, B, T):.2e}, P_fus {P_fus:.2f} W (perfect confinement);"
          f" TF ohmic {P_tf / 1e6:.2f} MW; volume for P_min at this beta, B {P_MIN / (P_fus / V):.2e} m^3")


def row_spheromak():
    print("== 3. ohmic / helicity-sustained spheromak, a 0.3 m, Taylor lambda a = 4.49, beta 0.1, B 2 T")
    a, B, beta = 0.3, 2.0, 0.10
    j = 4.49 / a * B / ph.MU0
    for T in (0.5, 10.0, 50.0):
        n = n_beta(beta, B, T)
        lnl = ph.lnlambda_e(n, T)
        eta = 5.2e-5 * lnl / (T * 1e3) ** 1.5                # Spitzer parallel resistivity, Z = 1 (NRL)
        P_oh = eta * j ** 2
        W = 3 * n * T * KEV
        tau = W / P_oh
        chi = a ** 2 / (5.8 * tau)
        print(f"   T {T:5.1f} keV: n {n:.2e}, j {j:.2e} A/m^2, P_ohm {P_oh:.3e} W/m^3, P_br {ph.brems_rider(n, T, 1.0):.3e} W/m^3,"
              f" tau_E needed for ohmic balance {tau:.3e} s -> chi <= {chi:.2e} m^2/s")


def row_dpf():
    print("== 4. dense plasma focus, Lee yield scaling Y_n = 3.2e11 I_pinch^4.5 (MA), I_pinch = 0.7 I_peak,"
          " I_peak = 1.8 MA (E0/1 MJ)^0.5")
    for E0 in (1e4, 1e5, 1e6, 1e7):
        Ip = 1.8 * (E0 / 1e6) ** 0.5
        Y = 3.2e11 * (0.7 * Ip) ** 4.5
        E_f = Y * 2 * E_DD                                  # one neutron per two D-D reactions
        print(f"   E0 {E0 / 1e3:8.0f} kJ: I_peak {Ip:5.2f} MA, Y_n {Y:.2e}, fusion energy {E_f:.3e} J, gain {E_f / E0:.2e}")


def row_sfs_pinch():
    print("== 5. bench sheared-flow Z pinch, Bennett equilibrium, D-D, 1 m column, 10 us flat-top, b/a = 50")
    for I_MA, N in ((0.5, 1e19), (1.0, 1e19), (1.5, 1e19)):
        I = I_MA * 1e6
        T = ph.MU0 * I ** 2 / (8 * np.pi * 2 * N) / KEV        # (1 + Z) N k T = mu0 I^2 / 8 pi
        for a in (3e-4, 3e-5):
            n = N / (np.pi * a ** 2)
            Pl = pdd(n, T) * np.pi * a ** 2                    # W per metre
            E_f = Pl * 10e-6
            E_mag = 0.5 * 2e-7 * np.log(50.0) * I ** 2         # J per metre
            print(f"   I {I_MA} MA N {N:.0e}/m: T {T:6.1f} keV, a {a * 1e3:.2f} mm, n {n:.2e}, p {2 * n * T * KEV:.2e} Pa,"
                  f" fusion per m in 10 us {E_f:.3e} J, field energy per m {E_mag:.3e} J, ratio {E_f / E_mag:.2e}")


def sigma_dd(E_cm):
    """Total D-D cross-section, m^2, and energy-weighted Q (J), Bosch & Hale 1992 Table IV."""
    BHS = {"n": (31.3970, [5.3701e4, 3.3027e2, -1.2706e-1, 2.9327e-5, -2.5151e-9], 3.27),
           "p": (31.3970, [5.5576e4, 2.1054e2, -3.2638e-2, 1.4987e-6, 1.8181e-10], 4.03)}
    s_tot, sq = 0.0, 0.0
    for BG, A, q in BHS.values():
        S = A[0] + E_cm * (A[1] + E_cm * (A[2] + E_cm * (A[3] + E_cm * A[4])))
        s = S / (E_cm * np.exp(BG / np.sqrt(E_cm))) * 1e-31
        s_tot += s
        sq += s * q * ph.MEV
    return s_tot, sq


def row_iec():
    print("== 6. IEC / Polywell: fusion vs Coulomb momentum-transfer per D-D encounter (lnL 20)")
    for E_lab in (10.0, 50.0, 100.0, 300.0, 1000.0):
        E_cm = E_lab / 2
        s_f, sq = sigma_dd(E_cm)
        b90 = ph.E_CH ** 2 / (8 * np.pi * EPS0 * E_cm * KEV)
        s_m = 4 * np.pi * b90 ** 2 * 20.0
        G = sq / (s_m * E_lab * KEV)
        print(f"   E_lab {E_lab:6.0f} keV: sigma_fus {s_f:.2e} m^2, sigma_Coulomb {s_m:.2e} m^2, ratio {s_f / s_m:.2e},"
              f" fusion energy per beam energy scattered {G:.2e}")


def row_dipole():
    print("== 7. bench levitated dipole: coil 0.15 m radius at 1 T, plasma at 0.3 to 0.6 m, B ~ r^-3")
    T = best_T_beta_limited()
    for r in (0.3, 0.45, 0.6):
        B = 1.0 * (0.15 / r) ** 3
        n = n_beta(0.5, B, T)
        p = pdd(n, T)
        print(f"   r {r:.2f} m: B {B:.3e} T, n(beta 0.5, {T:.0f} keV) {n:.2e}, p_fus {p:.3e} W/m^3")
    Vshell = 4 / 3 * np.pi * (0.6 ** 3 - 0.3 ** 3)
    Bm = 1.0 * (0.15 / 0.4) ** 3
    print(f"   whole 0.3-0.6 m shell at B {Bm:.3e} T: P_fus {pdd(n_beta(0.5, Bm, T), T) * Vshell:.3e} W")


def row_stellarator():
    print("== 8. compact HTS stellarator R 0.6 a 0.15 B 12 T iota 1, ISS04, D-D 20 keV at <beta> 0.05")
    R, a, B, T = 0.6, 0.15, 12.0, 20.0
    V = 2 * np.pi ** 2 * R * a ** 2
    n = n_beta(0.05, B, T)
    P_fus = pdd(n, T) * V
    P_br = ph.brems_rider(n, T, 1.1) * V
    W = 3 * n * T * KEV * V

    def bal(P):
        tau = 0.134 * a ** 2.28 * R ** 0.64 * (P / 1e6) ** -0.61 * (n / 1e19) ** 0.54 * B ** 0.84 * 1.0 ** 0.41
        return P - P_br - W / tau
    P = brentq(bal, 1e3, 1e11)
    tau = W / (P - P_br)
    print(f"   n {n:.2e}, V {V:.3f} m^3, P_fus {P_fus / 1e3:.1f} kW, P_br {P_br / 1e3:.1f} kW, ISS04 heating needed {P / 1e6:.2f} MW,"
          f" tau_E {tau:.3e} s, Q_sci {P_fus / P:.2e}; perfect-confinement ceiling P_fus/P_br {P_fus / P_br:.3f}")


def row_icf():
    print("== 9. bench micro-ICF / MagLIF: fuel energy at 1000x solid D (rho 200 g/cc) and the needed rho R")
    for fuel, rhoR, T in (("D-T ref", 0.3, 10.0), ("D-D", 1.0, 30.0), ("D-D", 3.0, 50.0)):
        rho = 200.0                                          # g/cm^3
        Rc = rhoR / rho                                      # cm
        m = 4 / 3 * np.pi * Rc ** 3 * rho * 1e-3             # kg
        M = 2.5 if fuel == "D-T ref" else 2.0141
        Ni = m / (M * ph.AMU)
        E = 3 * Ni * T * KEV                                 # ions + electrons, (3/2) k T each
        print(f"   {fuel:7s} rhoR {rhoR} g/cm^2, T {T} keV: radius {Rc * 1e4:.0f} um, mass {m * 1e6:.3f} mg, thermal energy"
              f" {E / 1e3:.1f} kJ, driver at 5 % coupling {E / 0.05 / 1e6:.2f} MJ")


def row_wall_confined():
    print("== 10. wall-confined dense D plasma, no field, Spitzer electron conduction, a 0.5 m, T 50 keV")
    a, T = 0.5, 50.0

    def ntau(n):
        lnl = ph.lnlambda_e(n, T)
        tau_e = 3.44e11 * (T * 1e3) ** 1.5 / (n * lnl)        # NRL, n in m^-3
        chi = 3.16 * T * KEV * tau_e / M_E
        return n * a ** 2 / (5.8 * chi)
    for n in (1e20, 1e24, 1e26):
        print(f"   n {n:.0e}: n tau_E {ntau(n):.2e}, pressure {2 * n * T * KEV:.2e} Pa")
    n1 = brentq(lambda x: np.log(ntau(x) / 1e21), 1e20, 1e32)
    print(f"   n tau_E = 1e21 needs n {n1:.2e} m^-3 and pressure {2 * n1 * T * KEV:.2e} Pa")


def row_pb11():
    print("== 11. thermal p-B11 at Te = Ti: best P_fus / P_br over T and boron fraction (Rider bremsstrahlung)")
    best = (0, 0, 0)
    for T in np.arange(100.0, 801.0, 50.0):
        sv = ph.sigv_pb(T)[0]
        for x in (0.05, 0.1, 0.15, 0.2, 0.3):
            ne = 1.0 + 5 * x
            Zeff = (1.0 + 25 * x) / ne
            pf = x * sv * 8.68 * ph.MEV
            pb = ph.brems_rider(ne, T, Zeff)
            if pf / pb > best[0]:
                best = (pf / pb, T, x)
    print(f"   best P_fus/P_br {best[0]:.3f} at T {best[1]:.0f} keV, n_B/n_p {best[2]}")


def row_centrifugal():
    print("== 12. centrifugal mirror cut to 1 m: research/novel/r2/centrifugal-mirror best point is 89 kW D-T per 20 m")
    P1 = 89e3 / 20.0
    T = 10.0
    r = pdd(1.0, T) / (0.25 * ph.sigv_bh("DT", T) * 17.59 * ph.MEV)
    print(f"   D-T per metre {P1 / 1e3:.2f} kW; D-D/D-T power ratio at equal density and {T:.0f} keV {r:.4f}"
          f" -> D-D per metre {P1 * r:.1f} W")


if __name__ == "__main__":
    row_power_density()
    row_copper_tokamak()
    row_bench_st()
    row_spheromak()
    row_dpf()
    row_sfs_pinch()
    row_iec()
    row_dipole()
    row_stellarator()
    row_icf()
    row_wall_confined()
    row_pb11()
    row_centrifugal()
