"""W2 mechanism: alpha-channelling torque for E x B shear on ARC.

An alpha-channelling wave (ICRF-band, IBW class) pushes fusion alphas outward while taking their energy.
Every expelled alpha carries charge 2e across the flux surfaces, so the channelling drives a radial current
I_r = 2 e f_ch (alpha birth rate). The bulk plasma carries the return current, and the j_r x B_theta force
on it is a toroidal torque T = int I_r(psi) dpsi_p, paid by the alphas, not by the grid. The torque spins
the plasma (no NBI on ARC) and the rotation shear suppresses ITG turbulence; the gain is cashed in through
arc_h.solve (lower Ip, more bootstrap, less LHCD and ICRF).

Physics chain (all numbers printed):
  1. alpha birth profile S(rho) ~ n^2 <sigma v>(T), Bosch-Hale D-T reactivity, ARC V0 profiles.
  2. poloidal flux psi_p(rho) per radian from the ARC current profile; torque
     T = 2 e f_ch Ndot <psi_p(rho_exit) - psi_p(rho_birth)>.
  3. rotation: Omega = T tau_phi / I_mom, tau_phi = Pr_phi h tau_E0 (iterated with h); Mach at rho = 0.5.
  4. h = 1 + c_M M  (c_M calibrated on DIII-D torque scans) [extrapolated].
  5. plant: seed wave charged at the ICRF wall-plug and counted as heating; alphas expelled before they
     give up their energy are lost heating (f_hot P_alpha); rotation power is printed (it is alpha energy
     dissipated in the plasma, already inside P_alpha).
Run from the repo root:  .envs/sys/bin/python research/invent/w2-alpha-torque-shear/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "w2-tuned-tail-icrf"))
import arc_h  # noqa: E402  (puts research/invent/common on the path)
from arc_h import ARC, E, MU0, AMU, lg, ph  # noqa: E402

E_FUS = 17.59e6 * E          # J per D-T reaction
RHO = np.linspace(0.0, 1.0, 2001)


def sigv_dt(T_keV):
    """Bosch & Hale 1992, NF 32 611, Eq. 12-14 and Table VII (T(d,n)4He) [measured]. m^3/s."""
    T = np.maximum(T_keV, 0.2)
    BG, mrc2 = 34.3827, 1124656.0
    C1, C2, C3, C4, C5, C6, C7 = 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    theta = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG ** 2 / (4 * theta)) ** (1 / 3)
    return C1 * theta * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6


def profiles(n_peak=1.15, T0=27.0):
    """ARC V0: T = T0 (1 - rho^2) (Sorbom 2015) [measured design]; n = n0 (1 - rho^2)^nu scaled to <n>
    [extrapolated, Angioni 2007 NF 47 1326 for mild peaking]."""
    nu = n_peak - 1.0
    T = T0 * (1 - RHO ** 2) + 0.5
    shape = (1 - RHO ** 2) ** nu
    shape = shape / np.trapezoid(shape * 2 * RHO, RHO)
    n = ARC["n_avg"] * shape
    return n, T


def psi_p(j_peak=1.0):
    """Poloidal flux per radian psi(rho) = int R0 B_theta a drho, with j ~ (1 - rho^2)^j_peak, enclosed current
    I(rho) = Ip [1 - (1 - rho^2)^(j_peak+1)], B_theta = mu0 I / (2 pi a rho sqrt((1+kappa^2)/2)) (cylindrical,
    elliptical-perimeter approximation) [extrapolated, Wesson Tokamaks Sec. 3.3]."""
    kap = ARC["kappa_a"]
    I = ARC["Ip0"] * 1e6 * (1 - (1 - RHO ** 2) ** (j_peak + 1))
    r_eff = ARC["a"] * np.maximum(RHO, 1e-6) * np.sqrt((1 + kap ** 2) / 2)
    Bth = MU0 * I / (2 * np.pi * r_eff)
    dpsi = ARC["R0"] * Bth * ARC["a"]
    psi = np.concatenate([[0], np.cumsum(0.5 * (dpsi[1:] + dpsi[:-1]) * np.diff(RHO))])
    return psi, Bth


def chain(cs, verbose=False):
    b = arc_h.base_point()
    n, T = profiles()
    nD = nT = 0.5 * ARC["f_dil"] * n
    dV = b["V"] * 2 * RHO                         # dV/drho, V ~ rho^2
    S = nD * nT * sigv_dt(T)                      # reactions / m^3 s
    Ndot_raw = np.trapezoid(S * dV, RHO)
    Ndot = ARC["P_fus"] * 1e6 / E_FUS             # normalise to ARC's P_fus
    w_birth = S * dV / Ndot_raw * Ndot / Ndot      # birth weight per drho (integrates to 1)
    psi, Bth = psi_p(cs.get("j_peak", 1.0))
    i_exit = np.searchsorted(RHO, cs["rho_exit"])
    dpsi = np.clip(psi[i_exit] - psi, 0, None)
    dpsi_mean = np.trapezoid(w_birth * dpsi, RHO)
    rho_birth_mean = np.trapezoid(w_birth * RHO, RHO)
    I_r = 2 * E * cs["f_ch"] * Ndot              # A
    torque_gross = I_r * dpsi_mean                # N m, j_r x B on the bulk return current
    # Angular momentum is conserved: the channelling wave takes from the alphas exactly the canonical momentum
    # Z e dpsi that the j_r x B force gives the bulk, and puts it back (opposite sign) where it damps.
    # Net core torque survives only for the share of the wave damped outside the confinement zone (edge/SOL).
    torque = torque_gross * (1 - cs["f_core_damp"])
    # moment of inertia of the bulk ions (fuel mass 2.5 amu, ion density f_dil n)
    I_mom = np.trapezoid(ARC["f_dil"] * n * ARC["M_ion"] * AMU * ARC["R0"] ** 2 * dV, RHO)
    tau_E0 = b["W"] / 1e6 / b["P_loss0"]
    i5 = np.searchsorted(RHO, 0.5)
    cs_05 = np.sqrt(T[i5] * 1e3 * E / (ARC["M_ion"] * AMU))
    h = 1.0
    for _ in range(50):                            # tau_phi grows with confinement: iterate
        tau_phi = cs["Pr_phi"] * h * tau_E0
        Omega = torque * tau_phi / I_mom
        M = Omega * ARC["R0"] / cs_05
        h_new = 1 + cs["c_M"] * min(M, cs.get("M_sat", 1.0))
        if abs(h_new - h) < 1e-9:
            break
        h = h_new
    E_rot = 0.5 * I_mom * Omega ** 2
    P_rot = torque * Omega                         # power the torque puts into flow (dissipated as heat)
    # E x B shear estimate: omega_E ~ v_phi B_theta / (B a) at rho = 0.5, vs ITG rate ~ 0.2 c_s / a
    om_E = Omega * ARC["R0"] * Bth[i5] / (ARC["B0"] * ARC["a"])
    gam_itg = 0.2 * cs_05 / ARC["a"]
    P_alpha = b["P_alpha"]
    P_ch = cs["f_ch"] * P_alpha
    P_hot = cs["f_hot"] * P_alpha
    sol = arc_h.solve(h, cs["beta_N_max"], P_IC_floor=max(cs["P_seed"], cs["P_ctrl"]), alpha_heat_loss=P_hot,
                      name=f"alpha-torque shear, {cs['name']}")
    out = dict(torque_gross=torque_gross, Ndot=Ndot, rho_birth_mean=rho_birth_mean, psi_a=psi[-1], dpsi_mean=dpsi_mean, I_r=I_r,
               torque=torque, I_mom=I_mom, tau_phi=tau_phi, Omega=Omega, v=Omega * ARC["R0"], cs05=cs_05, M=M,
               h=h, E_rot=E_rot, P_rot=P_rot, om_E=om_E, gam_itg=gam_itg, P_ch=P_ch, P_hot=P_hot, sol=sol)
    if verbose:
        r, d = sol
        print(f"\n===== {cs['name']} =====")
        print(f"  alphas: {Ndot:.3e} /s, mean birth rho {rho_birth_mean:.2f}, channelled fraction f_ch {cs['f_ch']:.2f} "
              f"(P_ch {P_ch:.1f} MW re-deposited in the plasma by the wave)")
        print(f"  radial alpha current I_r {I_r:.1f} A; psi_p(edge) {psi[-1]:.2f} Wb/rad, mean psi crossed "
              f"{dpsi_mean:.2f} Wb/rad (exit at rho {cs['rho_exit']:.2f})")
        print(f"  gross j_r x B torque {torque_gross:.1f} N m; wave momentum returned inside the core "
              f"{cs['f_core_damp']*100:.0f}% -> net core torque {torque:.1f} N m")
        print(f"  (for scale: 1 MW of 1 MeV tangential D beam gives "
              f"{2e6 / np.sqrt(2 * 1e6 * E / (2 * AMU)) * ARC['R0']:.2f} N m: momentum flux 2P/v at R_tan = R0)")
        print(f"  bulk ion moment of inertia {I_mom:.2e} kg m2, tau_phi {tau_phi:.2f} s -> Omega {Omega:.3e} rad/s, "
              f"v_phi {Omega*ARC['R0']/1e3:.0f} km/s, c_s(rho .5) {cs_05/1e3:.0f} km/s, Mach {M:.3f}")
        print(f"  E x B shear ~ {om_E:.2e} /s vs ITG rate ~ {gam_itg:.2e} /s (ratio {om_E/gam_itg:.2f})")
        print(f"  rotation energy {E_rot/1e6:.3f} MJ, power into flow {P_rot/1e6:.2f} MW (from alpha energy, "
              f"dissipated in plasma)")
        print(f"  confinement multiplier h = 1 + {cs['c_M']:.2f} x {M:.3f} = {h:.4f}")
        print(f"  plant: seed {cs['P_seed']:.1f} MW at eta {ARC['eta_IC']}, hot-alpha loss {P_hot:.1f} MW, "
              f"Ip {d['Ip']:.2f} MA, beta_N {d['beta_N']:.2f}, f_bs {d['f_bs']:.2f}, P_LH {d['P_LH']:.1f} MW, "
              f"P_IC {d['P_IC']:.1f} MW")
        print("  " + lg.report(r).replace("\n", "\n  "))
    return out


NOMINAL = dict(name="nominal", f_ch=0.20, P_seed=10.0, f_hot=0.03, rho_exit=1.0, Pr_phi=1.0, c_M=0.30,
               f_core_damp=0.3, j_peak=0.5, beta_N_max=3.0, P_ctrl=5.0)
PESS = dict(NOMINAL, name="pessimistic", f_ch=0.10, P_seed=20.0, f_hot=0.06, rho_exit=0.85, Pr_phi=0.7, c_M=0.10,
            f_core_damp=0.7, j_peak=0.0, beta_N_max=2.8, P_ctrl=13.6)
OPT = dict(NOMINAL, name="optimistic", f_ch=0.40, P_seed=5.0, f_hot=0.02, Pr_phi=1.2, c_M=0.50, f_core_damp=0.1,
           j_peak=1.0, beta_N_max=3.5)


def bisect(key, base, lo, hi, n=40):
    """value of base[key] at which Q_eng crosses the bar (monotone in key assumed)."""
    qlo = chain(dict(base, **{key: lo}))["sol"][0]["Q_eng"]
    qhi = chain(dict(base, **{key: hi}))["sol"][0]["Q_eng"]
    if (qlo > lg.BAR_Q_ENG) == (qhi > lg.BAR_Q_ENG):
        return f"not crossed in [{lo}, {hi}] (Q_eng {qlo:.2f} .. {qhi:.2f})"
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        q = chain(dict(base, **{key: mid}))["sol"][0]["Q_eng"]
        if (q > lg.BAR_Q_ENG) == (qlo > lg.BAR_Q_ENG):
            lo = mid
        else:
            hi = mid
    return f"{0.5 * (lo + hi):.3f}"


if __name__ == "__main__":
    r0, d0, b = arc_h.check_baseline()
    print(f"ARC V0 through arc_h.solve (h=1): Q_eng {r0['Q_eng']:.2f}; tau_E {b['W']/1e6/b['P_loss0']:.2f} s, "
          f"P_alpha {b['P_alpha']:.0f} MW")
    print("check: Bosch-Hale <sigma v>(10 keV) =", f"{sigv_dt(10.0):.3e}", "m3/s (table value 1.136e-22)")
    res = {}
    for cs in (NOMINAL, PESS, OPT):
        res[cs["name"]] = float(chain(cs, verbose=True)["sol"][0]["Q_eng"])
    print("\nControl: the same seed wave with no confinement gain (h = 1):")
    for cs in (NOMINAL, PESS, OPT):
        r, d = arc_h.solve(1.0, cs["beta_N_max"], P_IC_floor=max(cs["P_seed"], cs["P_ctrl"]),
                           alpha_heat_loss=cs["f_hot"] * arc_h.base_point()["P_alpha"])
        print(f"  {cs['name']:12s}: Q_eng {r['Q_eng']:.2f}")
    print("\nSensitivity (one input changed from nominal):")
    for k, v in [("f_ch", 0.10), ("f_ch", 0.40), ("c_M", 0.10), ("c_M", 0.50), ("Pr_phi", 0.5), ("P_seed", 20.0),
                 ("P_seed", 5.0), ("f_hot", 0.10), ("rho_exit", 0.8), ("f_core_damp", 0.7), ("f_core_damp", 1.0), ("j_peak", 0.0),
                 ("beta_N_max", 2.8), ("P_ctrl", 13.6)]:
        o = chain(dict(NOMINAL, **{k: v}, name="s"))
        print(f"  {k:10s} = {v:6.2f}: Mach {o['M']:.3f}, h {o['h']:.4f}, Q_eng {o['sol'][0]['Q_eng']:.2f}")
    print("\nThresholds (other inputs nominal):")
    print(f"  f_ch at which nominal crosses the bar: {bisect('f_ch', NOMINAL, 0.0, 1.0)}")
    print(f"  c_M  at which nominal crosses the bar: {bisect('c_M', NOMINAL, 0.0, 1.0)}")
    print(f"  P_seed (MW) at which nominal crosses the bar: {bisect('P_seed', NOMINAL, 0.0, 40.0)}")
    print(f"  f_core_damp at which nominal crosses the bar: {bisect('f_core_damp', NOMINAL, 0.0, 1.0)}")
    print(f"  f_ch at which the optimistic point drops to the bar: {bisect('f_ch', OPT, 0.0, 0.4)}")
    print(f"  c_M at which the optimistic point drops to the bar: {bisect('c_M', OPT, 0.0, 0.5)}")
    print("\nSummary Q_eng:", {k: round(v, 2) for k, v in res.items()})
