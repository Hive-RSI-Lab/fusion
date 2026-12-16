"""c3-xray-tpv-blanket: turn the bremsstrahlung and charged power of a 1 m D-D device into
electricity through a refractory incandescent shell and thermophotovoltaic (TPV) cells.

Run from the repo root:  .envs/sys/bin/python research/invent/c3-xray-tpv-blanket/model.py   (~1 s)

A small device cannot reabsorb its own X-rays. Instead of fighting the bremsstrahlung, this multiplier
stops it (and the charged products) in a thin tungsten shell a few tens of micrometres deep, lets the
shell run white-hot, and puts TPV cells outside it facing its outer face. TPV has been measured at 29-41 %
for 1480-2670 K emitters, three to eight times a small ORC. The model finds the shell temperature from
the radiative balance, the TPV efficiency at that temperature, the neutron dose on the cells, and the
whole-plant Q_eng of a generic DC-driven 1 m D-D host with and without the shell.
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

SIGMA_SB = 5.670374e-8
MU0 = ph.MU0
F_N_DD = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)    # neutron share of prompt D-D energy
E_REACT = 0.5 * (3.27 + 4.03) * ph.MEV              # mean prompt energy per D-D reaction, J

# measured TPV cell efficiencies vs emitter temperature (K) -- see README for the papers
TPV_DATA_K = np.array([800.0, 1480.0, 1728.0, 2123.0, 2673.0])
TPV_DATA_ETA = np.array([0.0, 0.291, 0.32, 0.388, 0.411])   # first point [invented] floor


def eta_tpv(T_K):
    return float(np.interp(T_K, TPV_DATA_K, TPV_DATA_ETA, left=0.0, right=TPV_DATA_ETA[-1]))


def shell_temperature(P_abs_W, R_shell, emissivity, T_cell=320.0, T_max=None):
    """Outer face radiates to the cells: P = eps sigma A f_A (T^4 - Tc^4). Inward emission crosses the
    optically thin plasma and is reabsorbed by the shell, so it does not leave the balance. If the smooth
    sphere would run hotter than T_max, the outer face is finned or corrugated (area factor f_A > 1, same
    envelope) to hold T_max. Returns (T, f_A)."""
    A = 4 * np.pi * R_shell ** 2
    T = (P_abs_W / (emissivity * SIGMA_SB * A) + T_cell ** 4) ** 0.25
    if T_max is None or T <= T_max:
        return T, 1.0
    return T_max, P_abs_W / (emissivity * SIGMA_SB * A * (T_max ** 4 - T_cell ** 4))


def copper_solenoid_MW(B, a=0.30, L=1.0, t=0.10, rho=1.7e-8):
    """Ohmic power of a copper solenoid of bore radius a, length L, winding thickness t at field B."""
    J = B * L / MU0 / (L * t)
    V = 2 * np.pi * (a + t / 2) * t * L
    return rho * J ** 2 * V * 1e-6


# 1 m-class host balance of plant, kW (sources in README); copper coil computed above
HOST_BOP_KW = {"host: vacuum (turbo + roots)": 5.0, "host: controls, diagnostics": 5.0,
               "host: TPV cell cooling loop": 0.0}   # cell cooling filled in per point

POINTS = {
    "pessimistic": dict(P_fus_MW=0.5, Q_sci=1.0, R_shell=0.5, eps=0.35, f_cav=0.6, coverage=0.8, B=1.5, eta_th=0.05,
                        T_max=2000.0),
    "nominal": dict(P_fus_MW=5.0, Q_sci=1.0, R_shell=0.5, eps=0.5, f_cav=0.8, coverage=0.9, B=1.0, eta_th=0.10,
                    T_max=2400.0),
    "optimistic": dict(P_fus_MW=20.0, Q_sci=1.0, R_shell=0.5, eps=0.8, f_cav=0.95, coverage=0.95, B=1.0, eta_th=0.15,
                       T_max=2673.0),
}


def host(p, tpv=True, Q_sci=None, P_fus=None):
    Q = p["Q_sci"] if Q_sci is None else Q_sci
    Pf = p["P_fus_MW"] if P_fus is None else P_fus
    P_heat = Pf / Q
    P_nonn = (1 - F_N_DD) * Pf + P_heat              # bremsstrahlung, charged products, transport: all on the shell
    T, fA = shell_temperature(p["coverage"] * P_nonn * 1e6, p["R_shell"], p["eps"], T_max=p["T_max"])
    eta_sys = eta_tpv(T) * p["f_cav"] if tpv else 0.0
    P_cell_heat = p["coverage"] * P_nonn * (1 - eta_sys) if tpv else 0.0
    bop = dict(HOST_BOP_KW)
    bop = {k: v * 1e-3 for k, v in bop.items()}
    bop["host: TPV cell cooling loop"] = 0.02 * P_cell_heat          # pump power 2 % of rejected heat
    c = Concept(P_fus=Pf, f_n=F_N_DD, M_n=1.0, P_heat=P_heat, eta_heat=0.9,
                f_dc=p["coverage"] if tpv else 0.0, eta_dc=eta_sys, dc_waste_to_turbine=0.0,
                P_coil_resistive=copper_solenoid_MW(p["B"]), superconducting=False, R_eq=0.5,
                eta_th=p["eta_th"], extra_recirc=bop,
                name=f"1 m D-D host {'+ TPV shell' if tpv else 'ORC only'}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    r["f_A"] = fA
    return r, T, eta_sys


def q_needed(p, tpv=True):
    """Host Q_sci at which Q_eng = 1 (bisection on log Q, same P_fus)."""
    lo, hi = 1e-3, 1e4
    if host(p, tpv, Q_sci=hi)[0]["Q_eng"] < 1:
        return np.inf
    for _ in range(80):
        mid = np.sqrt(lo * hi)
        if host(p, tpv, Q_sci=mid)[0]["Q_eng"] < 1:
            lo = mid
        else:
            hi = mid
    return hi


def neutron_dose(P_fus_MW, R):
    """D-D neutron flux on cells at radius R (n/cm^2/s) and the time to 1e14 and 1e15 n/cm^2."""
    rate_n = 0.5 * P_fus_MW * 1e6 / E_REACT
    phi = rate_n / (4 * np.pi * (R * 100) ** 2)
    return phi, 1e14 / phi, 1e15 / phi


def run(name, p):
    r1, T, eta_sys = host(p, tpv=True)
    r0, _, _ = host(p, tpv=False)
    phi, t14, t15 = neutron_dose(p["P_fus_MW"], p["R_shell"] + 0.05)
    print(f"--- {name}: host P_fus {p['P_fus_MW']} MW, Q_sci {p['Q_sci']}, shell radius {p['R_shell']} m, emissivity {p['eps']},"
          f" cavity factor {p['f_cav']}, coverage {p['coverage']}")
    print(f"  shell temperature {T:.0f} K (outer-face area factor {r1['f_A']:.2f}), cell efficiency {eta_tpv(T):.3f}, system TPV efficiency {eta_sys:.3f}")
    print(f"  copper coil {copper_solenoid_MW(p['B']) * 1e3:.0f} kW at {p['B']} T; neutron flux on cells {phi:.2e} n/cm^2/s:"
          f" 1e14 n/cm^2 in {t14:.0f} s, 1e15 in {t15:.0f} s")
    print(report(r1))
    print(f"  [kW] gross {r1['P_gross'] * 1e3:.1f} kW (TPV {r1.get('P_dc_el', 0) * 1e3:.1f}), recirc {r1['P_recirc'] * 1e3:.1f} kW:  "
          + ", ".join(f"{k} {v * 1e3:.1f}" for k, v in sorted(r1["loads"].items(), key=lambda kv: -kv[1]) if v > 1e-7))
    r25, _, _ = host(dict(p, eta_th=0.25), tpv=False)
    print(f"  ORC-only check with a larger plant at eta_th 0.25: Q_eng {r25['Q_eng']:.3f}")
    print(f"  Q_eng with TPV shell {r1['Q_eng']:.3f}  vs ORC only {r0['Q_eng']:.3f}  (x{r1['Q_eng'] / r0['Q_eng']:.2f})")
    print(f"  Q_sci needed for Q_eng = 1 at this P_fus: TPV {q_needed(p, True):.2f}, ORC only {q_needed(p, False):.2f}")
    return dict(Q_eng=r1["Q_eng"], Q_eng_orc=r0["Q_eng"], T=T, eta=eta_sys)


def power_scan():
    """Shell temperature and TPV efficiency against absorbed power on a 0.5 m shell (nominal emissivity)."""
    print("--- shell temperature vs non-neutron power on a 0.5 m radius shell (eps 0.5, coverage 0.9)")
    for P in (1e-5, 1.0, 1e2, 1e3, 1e4, 1e5, 3e5, 1e6, 3e6, 1e7):
        T, _ = shell_temperature(0.9 * P, 0.5, 0.5)
        print(f"  P {P:9.0e} W: T {T:6.0f} K, eta_cell {eta_tpv(T):.3f}")
    # power where eta_cell first reaches 0.29 (Omair 2019 point)
    P = 0.5 * SIGMA_SB * 4 * np.pi * 0.25 * (1480.0 ** 4 - 320.0 ** 4) / 0.9
    print(f"  non-neutron power for a 1480 K shell: {P / 1e3:.0f} kW (D-D P_fus at Q_sci 1: {P / (1 - F_N_DD + 1) / 1e3:.0f} kW)")


def cmfx_point():
    """Measured compact D-D device: CMFX 1.5e7 n/s (arXiv 2603.10134)."""
    rate = 2 * 1.5e7
    P = rate * E_REACT
    T, _ = shell_temperature(P, 0.5, 0.5)
    print(f"--- CMFX measured point: P_fus {P:.2e} W -> shell {T:.1f} K, TPV efficiency {eta_tpv(T):.3f}")


def pb11_hot_ion_state(n_e=1e20):
    """Hot-ion p-11B: electrons heated only by the ions and cooled only by bremsstrahlung (P_ie = P_br).
    Returns the best P_fus/P_br over Ti and boron fraction, with Te, Zeff and the plasma energy density."""
    best = None
    for Ti in np.linspace(200, 600, 21):
        for xB in (0.05, 0.1, 0.15, 0.2, 0.3):
            n_p = n_e / (1 + 5 * xB)
            n_B = xB * n_p
            Zeff = (n_p + 25 * n_B) / n_e
            ions = [(n_p, 1.007, 1), (n_B, 11.009, 5)]
            Tes = np.linspace(20, Ti - 1, 300)
            f = np.array([ph.p_ie(n_e, t, Ti, ions) - ph.brems_rider(n_e, t, Zeff) for t in Tes])
            k = np.where(np.sign(f[:-1]) != np.sign(f[1:]))[0]
            if not len(k):
                continue
            Te = Tes[k[0]]
            pf = n_p * n_B * ph.sigv_pb(Ti)[0] * 8.68 * ph.MEV
            pb = ph.brems_rider(n_e, Te, Zeff)
            if best is None or pf / pb > best[0]:
                W = 1.5 * ((n_p + n_B) * Ti + n_e * Te) * 1e3 * ph.E_CH
                best = (pf / pb, Ti, Te, xB, Zeff, pb, W)
    return best


def pb11_bound(eta_sys=0.320, eta_heat=0.9):   # nominal-point system TPV efficiency
    """Aneutronic host with the TPV shell: all fusion and heating power reaches the shell. Steady state
    with every charged product deposited: P_heat = P_br + P_tr - P_fus, so Q_sci = r / (1 - r + P_tr/P_br).
    Q_eng (no BOP, no coils, no synchrotron) = eta_heat eta_sys (1 + Q_sci)."""
    r, Ti, Te, xB, Zeff, pb, W = pb11_hot_ion_state()
    print(f"--- aneutronic host: hot-ion p-11B best P_fus/P_br {r:.3f} at Ti {Ti:.0f} keV, Te {Te:.0f} keV, n_B/n_p {xB},"
          f" Zeff {Zeff:.2f} (research/novel/r2/hot-ion-dhe3 found 0.85)")
    for x in (0.0, 0.05, 0.1, 0.3, 1.0):
        q = r / (1 - r + x)
        tau = W / (x * pb) if x > 0 else np.inf
        print(f"  P_tr/P_br {x:4.2f}: Q_sci {q:5.2f}, Q_eng ceiling with TPV {eta_heat * eta_sys * (1 + q):.2f}"
              f" (ORC 0.10: {eta_heat * 0.10 * (1 + q):.2f}), needs n_e tau_E {1e20 * tau:.1e} m^-3 s")
    x1 = r * eta_heat * eta_sys / (1 - eta_heat * eta_sys) - (1 - r)
    print(f"  Q_eng = 1 needs P_tr/P_br <= {x1:.3f}, i.e. n_e tau_E >= {1e20 * W / (x1 * pb):.1e} m^-3 s at n_e 1e20"
          f" (synchrotron, coils and BOP not included)")
    # synchrotron in a 1 m magnetic host at that state (Albajar fit, flat profiles, W shell R_w 0.9 and 0.99)
    R, a, kap, beta = 0.30, 0.20, 1.5, 0.5
    for ne in (1e20, 1e21):
        n_p = ne / (1 + 5 * xB)
        p = (n_p * (1 + xB) * Ti + ne * Te) * 1e3 * ph.E_CH
        B = np.sqrt(2 * MU0 * p / beta)
        V = 2 * np.pi ** 2 * R * a ** 2 * kap
        Pb = pb * (ne / 1e20) ** 2 * V
        ps = [ph.p_syn_albajar(R, a, kap, B, ne, Te, Rw, 0.0, 0.0) for Rw in (0.9, 0.99)]
        print(f"  1 m torus host (R {R}, a {a}, beta {beta}) at n_e {ne:.0e}: B {B:.2f} T, P_br {Pb:.3g} W,"
              f" P_syn {ps[0]:.3g} W (R_w 0.9) / {ps[1]:.3g} W (R_w 0.99): P_syn/P_br {ps[0] / Pb:.1f} / {ps[1] / Pb:.1f}")
        for Rw, P in zip((0.9, 0.99), ps):
            x = P / Pb
            q = r / (1 - r + x)
            print(f"    R_w {Rw}: Q_sci <= {q:.3f} at perfect transport; Q_eng ceiling with TPV {eta_heat * eta_sys * (1 + q):.2f}")


if __name__ == "__main__":
    power_scan()
    cmfx_point()
    res = {k: run(k, p) for k, p in POINTS.items()}
    print("--- Q_eng vs host Q_sci at the nominal P_fus 5 MW (TPV / ORC only)")
    for Q in (0.01, 0.1, 0.3, 1.0, 3.0, 10.0):
        a, b = host(POINTS["nominal"], True, Q_sci=Q)[0]["Q_eng"], host(POINTS["nominal"], False, Q_sci=Q)[0]["Q_eng"]
        print(f"  Q_sci {Q:5.2f}: {a:.3f} / {b:.3f}")
    pb11_bound()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.3f} (ORC {v['Q_eng_orc']:.3f}) T {v['T']:.0f} K" for k, v in res.items()))
