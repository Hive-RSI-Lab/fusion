"""Numbers for research/invent/rejected/c3-compact.md (wall C3, bremsstrahlung at small size).

Run from the repo root:  .envs/sys/bin/python research/invent/rejected/c3_compact_calcs.py   (~1 s)
Every row of c3-compact.md quotes a line printed here. Sources are in the .md table.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402

KEV = 1e3 * ph.E_CH
HBAR = 1.054571817e-34
C = 2.99792458e8
SIGMA_SB = 5.670374e-8
M_D = 2.01410 * ph.AMU

# Bosch & Hale, NF 32 (1992) 611, Table IV: S(E) = A1 + E(A2 + E(A3 + E(A4 + E A5))) keV mb, E = CM keV.
BHS = {"DDn": (31.3970, [5.3701e4, 3.3027e2, -1.2706e-1, 2.9327e-5, -2.5151e-9]),
       "DDp": (31.3970, [5.5576e4, 2.1054e2, -3.2638e-2, 1.4987e-6, 1.8181e-10])}


def sigma_dd(E_cm_keV):
    """Total D-D cross-section (both branches), m^2, and mean energy released per reaction, J."""
    E = np.maximum(np.asarray(E_cm_keV, float), 0.5)
    out, eavg = 0.0, 0.0
    for r, q in (("DDn", 3.27), ("DDp", 4.03)):
        BG, A = BHS[r]
        S = A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))
        s = S / (E * np.exp(BG / np.sqrt(E))) * 1e-31
        out = out + s
        eavg = eavg + s * q
    return out, eavg / np.maximum(out, 1e-60) * ph.MEV


def pdd(n, T):
    """D-D fusion power density, W/m^3 (prompt products only)."""
    return 0.5 * n * n * (ph.sigv_bh("DDn", T) * 3.27 + ph.sigv_bh("DDp", T) * 4.03) * ph.MEV


def check_sigma():
    mu = M_D / 2
    for T in (10.0, 50.0):
        E = np.linspace(0.05, 40 * T, 200000)
        s, _ = sigma_dd(E)
        sv = np.sqrt(8 / (np.pi * mu)) * (T * KEV) ** -1.5 * np.trapezoid(s * E * np.exp(-E / T), E) * KEV ** 2
        bh = ph.sigv_bh("DDn", T) + ph.sigv_bh("DDp", T)
        print(f"  check: sigma fit -> <sigma v>({T:.0f} keV) {sv:.3e} vs Bosch-Hale {bh:.3e}")


def row1_electron_flush():
    print("Row 1  electron flush: hold Te < Ti by removing electron heat (exchange becomes a loss)")
    n = 1e21
    for Ti in (20.0, 50.0, 100.0, 200.0):
        best = (0, 0)
        for Te in np.logspace(-0.5, np.log10(Ti), 200):
            loss = max(ph.p_ie(n, Te, Ti, [(n, 2.014, 1)]), 0) + ph.brems_rider(n, Te, 1.0)
            r = pdd(n, Ti) / loss
            if r > best[0]:
                best = (r, Te)
        r_te5 = pdd(n, Ti) / (ph.p_ie(n, 0.1 * Ti, Ti, [(n, 2.014, 1)]) + ph.brems_rider(n, 0.1 * Ti, 1.0))
        print(f"  Ti {Ti:5.0f} keV: best P_fus/(P_ie+P_br) {best[0]:.3f} at Te {best[1]:.1f} keV; "
              f"at Te = Ti/10 it is {r_te5:.4f}")


def row2_hot_ion_confined_electrons():
    print("Row 2  hot-ion mode, electrons perfectly confined (P_ie = P_br sets Te)")
    n = 1e21
    for Ti in (50.0, 100.0, 200.0, 300.0):
        Tes = np.logspace(-0.5, np.log10(Ti) - 1e-6, 4000)
        f = np.array([ph.p_ie(n, t, Ti, [(n, 2.014, 1)]) - ph.brems_rider(n, t, 1.0) for t in Tes])
        i = np.where(np.sign(f[:-1]) != np.sign(f[1:]))[0]
        Te = Tes[i[0]] if len(i) else Ti
        print(f"  Ti {Ti:5.0f} keV -> Te {Te:6.1f} keV, P_fus/P_br {pdd(n, Ti) / ph.brems_rider(n, Te, 1.0):.2f}"
              f" (Te = Ti: {pdd(n, Ti) / ph.brems_rider(n, Ti, 1.0):.2f})")
    # what that state costs in a 1 m device: synchrotron and the n*tau_E for ignition on charged products
    Ti, Te, f_ch = 200.0, 129.4, 1 - 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)
    R, a, kap, beta = 0.30, 0.20, 1.5, 0.5
    for ne in (1e20, 1e21):
        p = ne * (Ti + Te) * KEV
        B = np.sqrt(2 * ph.MU0 * p / beta)
        V = 2 * np.pi ** 2 * R * a ** 2 * kap
        Pf, Pb = pdd(ne, Ti) * V, ph.brems_rider(ne, Te, 1.0) * V
        Ps = ph.p_syn_albajar(R, a, kap, B, ne, Te, 0.9, 0.0, 0.0)   # flat profiles, 90 % wall reflection
        net = f_ch * Pf - Pb - Ps
        W = 1.5 * p * V
        print(f"  1 m torus (R {R}, a {a}, kappa {kap}) at Ti 200 / Te 129 keV, n {ne:.0e}, beta {beta}: B {B:.2f} T;"
              f" P_fus {Pf:.3g} W, charged {f_ch * Pf:.3g}, brems {Pb:.3g}, synchrotron (R_w 0.9) {Ps:.3g} W;"
              f" charged - brems - sync {net:.3g} W" + (f"; ignition needs n tau_E {ne * W / net:.2e} m^-3 s" if net > 0 else
                                                        "; no ignition at any tau_E"))


def beam_gain(E0_keV, Te_keV, n=1e20):
    """Fusion energy per beam-ion energy for a fast D slowing in a D plasma (Stix drag), target ions at rest."""
    lnL = ph.lnlambda_e(n, Te_keV)
    tau_s = 6.27e8 * 2.014 * (Te_keV * 1e3) ** 1.5 / (n * 1e-6 * lnL)        # s, Spitzer slowing time
    Ec = ph.stix_Ec(Te_keV, 2.014, [(n, 2.014, 1)], n)
    E = np.linspace(1.0, E0_keV, 4000)
    dEdt = 2 * E / tau_s * (1 + (Ec / E) ** 1.5)                                # keV/s
    v = np.sqrt(2 * E * KEV / M_D)
    s, q = sigma_dd(E / 2)
    rate = n * s * v
    N = np.trapezoid(rate / dEdt, E)
    Ef = np.trapezoid(rate * q / dEdt, E)
    return Ef / (E0_keV * KEV), N, Ec


def row3_beam_target():
    print("Row 3  beam into a D plasma, any Te (the electron energy balance of a non-thermal scheme)")
    best = (0, 0, 0)
    for Te in (0.01, 0.1, 1.0, 3.0, 10.0, 30.0, 100.0):
        g = [(beam_gain(E0, Te)[0], E0) for E0 in (30, 50, 100, 200, 400, 800, 1500, 3000, 6000, 9000)]
        gm, E0m = max(g)
        print(f"  Te {Te:6.2f} keV: best gain {gm:.2e} at E_beam {E0m} keV")
        if gm > best[0]:
            best = (gm, E0m, Te)
    print(f"  ceiling over the grid: G = {best[0]:.3f} at {best[1]} keV, Te {best[2]} keV")
    # brems the electrons radiate while held at Te = 30 keV, per beam ion, at the beam fraction that reaches 1e20
    print("  (G is independent of density; G < 1 means the beam cannot pay for itself even before brems)")


def row4_optically_thick():
    print("Row 4  trap the bremsstrahlung: make a D plasma optically thick (Rosseland mean, free-free)")
    for T in (10.0, 50.0):
        TK = T * 1.16045e7
        for L in (1.0, 1e-2, 1e-4):
            # Rybicki & Lightman (1979) eq. 5.20: alpha_R = 1.7e-25 T^-3.5 Z^2 n_e n_i g cm^-1 (cgs), g ~ 1.2
            n_cm = np.sqrt(1.0 / (1.7e-25 * TK ** -3.5 * 1.2 * L * 100))
            n = n_cm * 1e6
            p = 2 * n * T * KEV
            print(f"  T {T:4.0f} keV, L {L:7.0e} m: n {n:.2e} m^-3 ({n / 6.0e28:.1e} x solid D2), pressure {p:.1e} Pa")


def row5_plasma_cutoff():
    print("Row 5  plasma-frequency cutoff of the photon spectrum (hbar omega_p >= Te)")
    for T in (10.0, 50.0):
        w = T * KEV / HBAR
        n = w * w * ph.EPS0 * ph.ME / ph.E_CH ** 2
        print(f"  Te {T:.0f} keV: n_e {n:.2e} m^-3 = {n / 6.0e28:.1e} x solid D2")


def row6_landau():
    print("Row 6  Landau quantisation of the electrons (hbar omega_ce >= Te)")
    for T in (10.0, 50.0):
        B = T * KEV * ph.ME / (HBAR * ph.E_CH)
        print(f"  Te {T:.0f} keV: B {B:.2e} T")


def row7_photonic_gap():
    print("Row 7  X-ray photonic band gap / Purcell suppression around the plasma")
    delta = 3e-5          # refractive decrement of W near 10 keV, order of magnitude (Henke tables)
    T = 20.0
    # bremsstrahlung spectral power per unit x = h nu / kT is ~exp(-x) (flat Gaunt), normalised to 1;
    # its density is at most 1, so a gap of relative width 2 delta centred anywhere holds at most 2 delta x_c e^-x_c
    xc = 1.0
    frac = np.exp(-(xc - delta * xc)) - np.exp(-(xc + delta * xc))
    print(f"  gap width ~ 2 delta = {2 * delta:.0e} of the frequency; share of a {T:.0f} keV brems spectrum inside"
          f" (gap at h nu = kT): {frac:.1e}; bremsstrahlung cut by at most this fraction")


def row8_negative_ion():
    print("Row 8  replace the electrons by D- ions (no light radiator)")
    n, T = 1e20, 20.0
    v = np.sqrt(3 * T * KEV / M_D)
    sig_det = 1e-19      # m^2, collisional detachment of D- on D+/D at tens of keV, order of magnitude
    t_det = 1 / (n * sig_det * v)
    t_fus = 1 / (n * (ph.sigv_bh("DDn", T) + ph.sigv_bh("DDp", T)))
    print(f"  T {T:.0f} keV, n {n:.0e}: D- life {t_det:.1e} s, D-D fusion time per ion {t_fus:.1e} s, ratio {t_det / t_fus:.1e}")


def row9_nonneutral():
    print("Row 9  electron-free pure ion plasma (no bremsstrahlung at all), Brillouin limit")
    for B in (1.0, 10.0, 30.0):
        nB = ph.EPS0 * B * B / (2 * M_D)
        p = pdd(nB, 50.0)
        print(f"  B {B:4.0f} T: n_Brillouin {nB:.2e} m^-3, D-D power at 50 keV {p:.2e} W/m^3 -> {p * 0.5:.2e} W in 0.5 m^3")
    print("  bench balance of plant ~4.5 kW (see c3-electron-lag-pinch) -> Q_eng < 1e-4 even at zero heating")


def row10_reflect():
    print("Row 10 reflect the bremsstrahlung back into the plasma")
    n, T, L = 1e21, 20.0, 1.0
    TK = T * 1.16045e7
    nu = T * KEV / (2 * np.pi * HBAR)
    # Rybicki & Lightman eq. 5.18b (cgs): alpha_ff = 3.7e8 T^-1/2 Z^2 n_e n_i nu^-3 (1 - exp(-h nu/kT)) g
    a = 3.7e8 * TK ** -0.5 * (n * 1e-6) ** 2 * nu ** -3 * (1 - np.exp(-1)) * 1.2 * 100   # m^-1
    print(f"  n {n:.0e}, T {T:.0f} keV, h nu = T: absorption length {1 / a:.2e} m; single pass absorbed {a * L:.1e}")
    print("  even a perfect mirror needs ~1/(a L) passes; X-ray normal-incidence mirrors reflect < 0.1 above ~1 keV")


def row11_photoelectric():
    print("Row 11 multilayer photoelectric X-ray converter (cold, works at any power)")
    mu_rho = 93.0       # cm^2/g, W just below the L3 edge at 10 keV (NIST XCOM, order)
    R_csda = 5e-4       # g/cm^2, 10 keV electron range in W (ESTAR, order)
    f_abs = R_csda * mu_rho
    eta = 0.5 * 0.5 * 0.5    # per photon absorbed in the escape depth: half the electrons head out, half the energy survives, half collected
    print(f"  foil one electron range thick absorbs {f_abs:.3f} of the beam; per absorbed photon at most ~{eta:.3f} of its energy is"
          f" collected as electricity (escape 0.5 x energy kept 0.5 x single-voltage collection 0.5)")
    for eta_th in (0.10, 0.20):
        gain = eta * (1 - eta_th)
        print(f"  gain over a heat engine at eta_th {eta_th}: +{gain:.3f} of the photon power (foil waste heat still goes to the engine)")


def row12_pb11():
    print("Row 12 thermal p-11B at any size (Rider bremsstrahlung, Te = Ti and best Te with exchange)")
    n = 1e20
    best = (0, 0)
    for T in np.linspace(100, 600, 26):
        sv = ph.sigv_pb(T)[0]
        # composition n_p : n_B = 1 : 0.2 per electron n_e = n_p + 5 n_B -> n_p = n_e/2, n_B = n_e/10, Zeff = (n_p + 25 n_B)/n_e = 3
        n_p, n_B = 0.5 * n, 0.1 * n
        pf = n_p * n_B * sv * 8.68 * ph.MEV
        pb = ph.brems_rider(n, T, 3.0)
        if pf / pb > best[0]:
            best = (pf / pb, T)
    print(f"  Te = Ti: best P_fus/P_br {best[0]:.2f} at {best[1]:.0f} keV (p:B 5:1, Zeff 3)")
    print("  hot-ion optimum with NRL exchange, from research/novel/r2/hot-ion-dhe3: 0.85 (Rider) / 0.95 (Stott)")


if __name__ == "__main__":
    check_sigma()
    for f in (row1_electron_flush, row2_hot_ion_confined_electrons, row3_beam_target, row4_optically_thick,
              row5_plasma_cutoff, row6_landau, row7_photonic_gap, row8_negative_ion, row9_nonneutral,
              row10_reflect, row11_photoelectric, row12_pb11):
        f()
