"""c2-penning-space-charge-cap: replace the fusor grid with a virtual cathode made of electrons held in a
Penning trap (axial B for radial confinement, end electrodes for axial), with the ions in the well driven
in a periodically oscillating plasma sphere (POPS). No electrode in the ion path; the price is the
electron cloud, which must be kept at a density that sets the well depth and is itself capped by the
Brillouin limit n_e <= eps0 B^2 / (2 m_e).

Run from the repo root:  .envs/sys/bin/python research/invent/c2-penning-space-charge-cap/model.py   (~1 s)

Chain:
 1. uniform electron sphere of radius a and density n_e: well depth Phi = e n_e a^2 / (6 eps0);
    the Brillouin limit sets the smallest a for a given Phi and B: a_min = sqrt(12 m_e Phi_V / e) / B;
 2. thermal ions at T_i = Phi / x in the harmonic well (Gaussian, radius a / sqrt(x)), peak density a
    fraction f_core of n_e (more ions would fill the well), POPS compression factor C on the n^2 integral;
 3. P_fus ~ Phi^2 / a at fixed fractions, so the smallest a (Brillouin) gives a size-free cap ~ Phi^1.5 B;
 4. losses: electron cross-field loss (Bohm to classical), each electron costs e Phi from the cathode supply;
    ion Pastukhov loss; ion charge exchange on residual gas; bremsstrahlung;
 5. ledger: HV and electron-gun supply, copper or permanent-magnet solenoid, bench balance of plant.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

M_D = 2.01410 * ph.AMU
F_N_DD = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)
E_DD = 0.5 * (3.27 + 4.03) * ph.MEV
K_B = 1.380649e-23
RHO_CU = 1.72e-8
LNL = 20.0

BOP_KW = {"bench: turbo + rough pump (UHV)": 0.8, "bench: chiller and bake-out average": 0.5,
          "bench: controls, DAQ, diagnostics": 0.5, "bench: HV and gun supply idle": 0.15,
          "bench: electron-gun filament heater": 0.1, "bench: D2 gas handling": 0.05}

CX_EU = np.array([1.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0])          # keV/u, Barnett 1990 ORNL-6086 [extrapolated]
CX_S = np.array([9e-16, 8e-16, 6.5e-16, 4e-16, 1.0e-16, 2.5e-17, 4e-18])   # cm^2


def sigma_cx(E_lab_keV):
    return np.exp(np.interp(np.log(max(E_lab_keV, 2.0) / 2.0), np.log(CX_EU), np.log(CX_S))) * 1e-4


def sigv_dd(T):
    return float(ph.sigv_bh("DDn", T) + ph.sigv_bh("DDp", T))


def solenoid_power_W(B, r_m=0.15, L=0.30, t=0.05, fill=0.7):
    """Copper solenoid: central field of a finite solenoid B = mu0 NI / sqrt(L^2 + 4 r^2)."""
    NI = B * np.sqrt(L ** 2 + 4 * r_m ** 2) / ph.MU0
    J = NI / (t * L * fill)
    vol = 2 * np.pi * r_m * t * L * fill
    return RHO_CU * J ** 2 * vol


POINTS = {
    # Phi kV, B T, magnet "cu" or "pm", f_B = n_e / n_Brillouin, x = Phi / T_i, f_core = n_i(0) / n_e,
    # POPS factor C, electron confinement as a multiple of Bohm ("classical" = e-i collisional), T_e / Phi,
    # residual pressure Pa, eta_th
    "pessimistic": dict(Phi=20.0, B=0.1, magnet="cu", f_B=0.05, x=3.0, f_core=0.2, C=1.0, tau_e="bohm",
                        k_bohm=1.0, te=0.3, p_Pa=1e-5, eta_th=0.03),
    "nominal": dict(Phi=30.0, B=0.3, magnet="cu", f_B=0.2, x=4.0, f_core=0.5, C=3.0, tau_e="bohm",
                    k_bohm=100.0, te=0.3, p_Pa=1e-7, eta_th=0.05),
    "optimistic": dict(Phi=50.0, B=0.5, magnet="pm", f_B=0.5, x=5.0, f_core=0.8, C=10.0, tau_e="classical",
                       k_bohm=1.0, te=0.3, p_Pa=1e-9, eta_th=0.08),
}


def physics(P):
    PhiV = P["Phi"] * 1e3
    n_B = ph.EPS0 * P["B"] ** 2 / (2 * ph.ME)
    n_e = P["f_B"] * n_B
    a = np.sqrt(6 * ph.EPS0 * PhiV / (ph.E_CH * n_e))
    V = 4 / 3 * np.pi * a ** 3
    N_e = n_e * V
    T_i = P["Phi"] / P["x"]                                  # keV
    T_e = P["te"] * P["Phi"]                                 # keV
    r_T = a / np.sqrt(P["x"])
    n_i0 = P["f_core"] * n_e
    N_i = n_i0 * np.pi ** 1.5 * r_T ** 3
    I2 = n_i0 ** 2 * (np.pi / 2) ** 1.5 * r_T ** 3           # integral of n_i^2 dV for the Gaussian
    sv = sigv_dd(T_i)
    P_fus = 0.5 * P["C"] * sv * E_DD * I2
    # electrons: cross-field loss
    D_bohm = T_e * 1e3 / (16 * P["B"])                       # m^2/s, T in eV
    tau_bohm = a ** 2 / (4 * D_bohm)
    v_e = np.sqrt(2 * T_e * 1e3 * ph.E_CH / ph.ME)
    rho_e = ph.ME * v_e / (ph.E_CH * P["B"])
    n_ibar = N_i / V
    tau_ei = 3.44e5 * (T_e * 1e3) ** 1.5 / (n_ibar * 1e-6 * LNL)   # NRL electron collision time, s
    D_cl = rho_e ** 2 / tau_ei
    tau_cl = a ** 2 / (4 * D_cl)
    tau_e = tau_cl if P["tau_e"] == "classical" else P["k_bohm"] * tau_bohm
    P_e = N_e * ph.E_CH * PhiV / tau_e                       # each lost electron replaced from the cathode at -Phi
    # ions: Pastukhov loss from a well of depth Phi, energy (Phi + T_i) per escaping ion
    tau_ii = 2.09e7 * (T_i * 1e3) ** 1.5 * np.sqrt(2.0) / (n_i0 * 1e-6 * LNL)
    tau_P = tau_ii * np.sqrt(np.pi) / 2 * P["x"] * np.exp(P["x"])
    P_iP = N_i * (P["Phi"] + T_i) * 1e3 * ph.E_CH / tau_P
    # ion charge exchange on residual gas: fast neutral (1.5 T_i) lost and the new cold ion reheated (1.5 T_i)
    n_gas = P["p_Pa"] / (K_B * 300)
    v_i = np.sqrt(3 * T_i * 1e3 * ph.E_CH / M_D)
    nu_cx = n_gas * sigma_cx(1.5 * T_i) * v_i
    P_cx = N_i * nu_cx * 3.0 * T_i * 1e3 * ph.E_CH
    # bremsstrahlung, electron-ion only, over the ion volume (Rider form from physics.py with n_e n_i)
    P_br = ph.brems_rider(1.0, T_e, 1.0) * n_e * N_i
    P_abs = P_e + P_iP + P_cx + P_br
    return dict(n_B=n_B, n_e=n_e, a=a, N_e=N_e, T_i=T_i, T_e=T_e, r_T=r_T, n_i0=n_i0, N_i=N_i, sv=sv,
                P_fus=P_fus, tau_bohm=tau_bohm, tau_cl=tau_cl, tau_e=tau_e, P_e=P_e, tau_ii=tau_ii, tau_P=tau_P,
                P_iP=P_iP, nu_cx=nu_cx, P_cx=P_cx, P_br=P_br, P_abs=P_abs, Qsci=P_fus / P_abs,
                Q_noe=P_fus / (P_iP + P_cx + P_br))


def run(name, P, verbose=True):
    x = physics(P)
    P_coil = solenoid_power_W(P["B"]) if P["magnet"] == "cu" else 0.0
    bop = {k: v * 1e-3 for k, v in BOP_KW.items()}
    c = Concept(P_fus=x["P_fus"] * 1e-6, f_n=F_N_DD, M_n=1.0, P_heat=x["P_abs"] * 1e-6, eta_heat=0.85,
                superconducting=False, P_coil_resistive=P_coil * 1e-6, R_eq=0.3, eta_th=P["eta_th"],
                extra_recirc=bop, name=f"Penning virtual cathode {name}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    c.P_fus = 0.0
    r0 = evaluate(c, Assumptions(P_site_ref=0.0))
    if verbose:
        print(f"--- {name}: Phi {P['Phi']:.0f} kV, B {P['B']} T ({'copper' if P['magnet'] == 'cu' else 'NdFeB'}),"
              f" f_B {P['f_B']}, Phi/T_i {P['x']}, f_core {P['f_core']}, POPS C {P['C']},"
              f" electrons {P['tau_e'] if P['tau_e'] == 'classical' else str(P['k_bohm']) + ' x Bohm'}, p {P['p_Pa']:.0e} Pa")
        print(f"  Brillouin density {x['n_B']:.3e} m^-3; n_e {x['n_e']:.3e} m^-3; electron sphere radius a"
              f" {x['a'] * 1e3:.2f} mm; electrons {x['N_e']:.3e}")
        print(f"  ions: T_i {x['T_i']:.2f} keV, cloud radius {x['r_T'] * 1e3:.2f} mm, peak {x['n_i0']:.3e} m^-3,"
              f" number {x['N_i']:.3e}, <sigma v>_DD {x['sv']:.3e} m^3/s")
        print(f"  P_fus {x['P_fus']:.3e} W")
        print(f"  electrons: T_e {x['T_e']:.1f} keV, Bohm time {x['tau_bohm']:.3e} s, classical {x['tau_cl']:.3e} s,"
              f" used {x['tau_e']:.3e} s -> electron loss {x['P_e']:.3e} W")
        print(f"  ions: tau_ii {x['tau_ii']:.3e} s, Pastukhov {x['tau_P']:.3e} s -> {x['P_iP']:.3e} W;"
              f" cx {x['nu_cx']:.3e}/s -> {x['P_cx']:.3e} W; bremsstrahlung {x['P_br']:.3e} W")
        print(f"  Q_sci {x['Qsci']:.3e}   (if electrons cost nothing: {x['Q_noe']:.3e});"
              f" magnet {P_coil / 1e3:.3g} kW")
        print(report(r))
        print(f"  [kW scale] gross {r['P_gross'] * 1e3:.3e} kW, recirc {r['P_recirc'] * 1e3:.4g} kW, Q_eng {r['Q_eng']:.3e}"
              f"  (fusion-off floor {r0['Q_eng']:.3e}; fusion share of gross {1 - r0['P_gross'] / r['P_gross']:.1e})")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
            if v > 1e-12:
                print(f"      {k:44s} {v * 1e3:12.5g} kW")
    return dict(Q_eng=r["Q_eng"], Q_eng_nofus=r0["Q_eng"], Q_sci=x["Qsci"], P_fus=x["P_fus"], Q_noe=x["Q_noe"])


def cap_scan():
    """At the Brillouin limit (f_B = 1) with f_core = 1, x = 4 and C = 10 the fusion power depends only on Phi and B."""
    print("--- Brillouin cap: P_fus at f_B = 1, f_core = 1, Phi/T_i = 4, POPS C = 10 (size follows from Phi and B)")
    print("    needed for Q_eng = 1 on a ~2 kW bench balance of plant at eta_th 0.08: P_fus ~ 25 kW")
    for B in (0.1, 0.5, 1.0, 3.0, 10.0):
        row = []
        for Phi in (30.0, 100.0, 300.0):
            P = dict(POINTS["nominal"], Phi=Phi, B=B, f_B=1.0, f_core=1.0, x=4.0, C=10.0)
            x = physics(P)
            row.append(f"Phi {Phi:4.0f} kV: a {x['a'] * 1e3:7.2f} mm P_fus {x['P_fus']:.2e} W")
        print(f"  B {B:5.1f} T  " + " | ".join(row))
    P = dict(POINTS["nominal"], f_B=1.0, f_core=1.0, x=4.0, C=10.0)
    x1 = physics(dict(P, Phi=30.0, B=1.0))
    x2 = physics(dict(P, Phi=60.0, B=1.0))
    x3 = physics(dict(P, Phi=30.0, B=2.0))
    print(f"  exponents: d ln P / d ln Phi = {np.log(x2['P_fus'] / x1['P_fus']) / np.log(2):.2f},"
          f" d ln P / d ln B = {np.log(x3['P_fus'] / x1['P_fus']) / np.log(2):.2f}")


if __name__ == "__main__":
    res = {k: run(k, P) for k, P in POINTS.items()}
    cap_scan()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} (floor {v['Q_eng_nofus']:.2e}) Q_sci {v['Q_sci']:.2e}"
                                  f" P_fus {v['P_fus']:.2e} W" for k, v in res.items()))
