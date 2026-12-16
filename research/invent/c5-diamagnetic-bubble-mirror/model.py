"""c5-diamagnetic-bubble-mirror: a bench axisymmetric mirror run in the beta -> 1 'diamagnetic bubble' regime.

Run from the repo root:  .envs/sys/bin/python research/invent/c5-diamagnetic-bubble-mirror/model.py   (~1 s)

The idea: mirror confinement time does not grow with size the way tokamak tau_E does; a classical
mirror's n*tau is set by ion-ion scattering into the loss cone (tau ~ tau_ii log10 R), so it is
size-independent and a bench mirror is as good as a big one. Beklemishev (2016) showed that when the
plasma pressure expels the field (beta -> 1, a diamagnetic 'bubble'), the lifetime becomes the
geometric mean of the parallel and the radial lifetimes, tau ~ sqrt(tau_par * tau_perp). If radial
transport across the thin boundary layer is near classical, tau_perp is seconds and the bubble
lifts a bench mirror above the classical mirror floor. The model is 0-D steady state with fixed
Te/Ti, NBI heating, an end-loss direct converter, HTS throat coils on cryocoolers and the pumping
the end-loss flux needs, then the whole-plant ledger with a bench balance of plant.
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

KEV = 1e3 * ph.E_CH
M_D = 2.014 * ph.AMU
F_N_DD = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)   # prompt D-D neutron energy share (equal branches)

# bench balance of plant other than pumping and cryo, kW electric (README table gives sources)
BOP_KW = {"bench: cooling-water chiller (walls, dumps)": 3.0, "bench: controls, DAQ, diagnostics": 1.0,
          "bench: NBI and magnet supplies idle": 1.5, "bench: D2 gas handling": 0.2}

POINTS = {
    #               throat, centre vacuum field, radius, length, Ti, Te/Ti, D_perp model, cryo W/W, ...
    "pessimistic": dict(Bm=12.0, B0=1.5, a=0.10, L=0.6, Ti=30.0, te=0.30, D="classical", f_cl=100.0, eta_nbi=0.25,
                        eta_dc=0.40, eta_th=0.05, cryo_ww=100.0, q20_W=300.0, beta=0.8, E_pair_te=7.0),
    "nominal": dict(Bm=17.0, B0=2.0, a=0.15, L=0.8, Ti=50.0, te=0.30, D="classical", f_cl=10.0, eta_nbi=0.35,
                    eta_dc=0.55, eta_th=0.08, cryo_ww=60.0, q20_W=200.0, beta=0.9, E_pair_te=7.0),
    "optimistic": dict(Bm=25.0, B0=3.0, a=0.15, L=1.0, Ti=100.0, te=0.30, D="classical", f_cl=1.0, eta_nbi=0.50,
                       eta_dc=0.70, eta_th=0.12, cryo_ww=40.0, q20_W=150.0, beta=0.95, E_pair_te=5.0),
}


def tau_ii(n, Ti, A=2.014):
    """NRL formulary ion collision time (s), Ti keV, n m^-3, lnLambda 20."""
    return 2.09e7 * (Ti * 1e3) ** 1.5 * np.sqrt(A) / (n * 1e-6 * 20.0)


def tau_par(n, Ti, R, L):
    """Mirror parallel particle lifetime: gas-dynamic flow time + collisional scattering into the loss cone
    (Ivanov & Prikhodko 2013 eq. for GDT; Post 1987 classic mirror tau_ii log10 R)."""
    v_ti = np.sqrt(2 * Ti * KEV / M_D)
    return R * L / (2 * v_ti) + tau_ii(n, Ti) * np.log10(R)


def d_perp(model, n, Ti, Te, B, f_cl):
    """Radial diffusivity across the bubble boundary layer, m^2/s."""
    if model == "bohm":
        return Te * 1e3 / (16 * B)                                     # Bohm, T in eV
    eta_perp = 1.03e-4 * 20.0 / (Te * 1e3) ** 1.5                      # NRL perpendicular Spitzer, Ohm m
    return f_cl * eta_perp * n * (Ti + Te) * KEV / B ** 2               # classical resistive diffusion


def lifetime(tp, tq):
    """Beklemishev 2016: tau ~ sqrt(tau_par tau_perp) when tau_perp >> tau_par; series losses otherwise."""
    if tq > tp:
        return np.sqrt(tp * tq)
    return 1.0 / (1.0 / tp + 1.0 / tq)


def run(name, p, fuel="DD", verbose=True, f_tau=1.0):
    Bm, B0, a, L, Ti = p["Bm"], p["B0"], p["a"], p["L"], p["Ti"]
    Te = p["te"] * Ti
    R = Bm / B0
    n = p["beta"] * B0 ** 2 / (2 * ph.MU0) / ((Ti + Te) * KEV)        # n_e = n_i, pressure balance
    V = np.pi * a ** 2 * L
    B_in = B0 * np.sqrt(1 - p["beta"])
    tp = tau_par(n, Ti, R, L)
    D = d_perp(p["D"], n, Ti, Te, B0, p["f_cl"])
    tq = a ** 2 / (4 * D)
    tau = lifetime(tp, tq) * f_tau
    tau_classic = 1.0 / (1.0 / tp + 1.0 / tq)                          # same plasma without the bubble
    if fuel == "DD":
        pf = 0.5 * n * n * (ph.sigv_bh("DDn", Ti) * 3.27 + ph.sigv_bh("DDp", Ti) * 4.03) * ph.MEV
        f_n = F_N_DD
    else:                                                               # D-T 50:50 physics reference
        pf = 0.25 * n * n * ph.sigv_bh("DT", Ti) * 17.59 * ph.MEV
        f_n = 14.07 / 17.59
    P_fus = pf * V
    # losses: end loss carries Ti + E_pair_te*Te per ion-electron pair (ion Ti plus ambipolar potential
    # ~ 4-5 Te, electron 2 Te: Post 1987); brems (Rider); synchrotron single-particle in B_in, wall-reflection
    # factor sqrt(1 - 0.8)
    E_pair = (Ti + p["E_pair_te"] * Te) * KEV
    P_end = n * V / tau * E_pair
    P_br = ph.brems_rider(n, Te, 1.0) * V
    P_syn = 6.2e-17 * B_in ** 2 * n * Te * V * np.sqrt(1 - 0.8)
    # fusion products: 3 MeV p, 1 MeV T, 0.8 MeV He3 (D-T: 3.5 MeV alpha) are not confined in a bench mirror
    rho_p = np.sqrt(2 * 1.6726e-27 * 3.02 * ph.MEV) / (ph.E_CH * B0)
    P_abs = P_end + P_br + P_syn                                        # all from NBI, nothing self-heats
    Qsci = P_fus / P_abs
    # pumping: end-loss particle throughput plus NBI gas, held at 1e-2 Pa in the end tanks
    S_flux = n * V / tau + P_abs / (p["Ti"] * 2 * KEV) * 1.0            # plasma ions + beam neutrals (E_beam ~ 2 Ti)
    Q_gas = S_flux / 2.4e20                                             # Pa m^3/s (2.4e20 molecules per Pa m^3, 300 K)
    pump_speed = Q_gas / 1e-2                                           # m^3/s
    P_pump_kW = pump_speed / 3.0 * 1.0 + 0.3                            # 3 m^3/s per kW of turbo + backing [invented from data sheets]
    P_cryo_kW = p["q20_W"] * p["cryo_ww"] * 1e-3
    extra = {k: v * 1e-3 for k, v in BOP_KW.items()}
    extra["bench: end-tank pumping"] = P_pump_kW * 1e-3
    extra["bench: 20 K cryocoolers (HTS throats)"] = P_cryo_kW * 1e-3
    P_ch_MW = (1 - f_n) * P_fus * 1e-6
    f_dc = (P_end * 1e-6) / (P_ch_MW + P_abs * 1e-6)                     # only the end-loss stream reaches the converter
    c = Concept(P_fus=P_fus * 1e-6, f_n=f_n, M_n=1.0, f_dc=f_dc, eta_dc=p["eta_dc"], P_heat=P_abs * 1e-6,
                eta_heat=p["eta_nbi"], superconducting=False, P_magnet_ps=0.0, R_eq=L / 2, eta_th=p["eta_th"],
                extra_recirc=extra, name=f"bubble mirror {name} {fuel}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    c.P_fus = 0.0
    c.f_dc = (P_end * 1e-6) / (P_abs * 1e-6)
    r0 = evaluate(c, Assumptions(P_site_ref=0.0))                       # fusion-off floor: NBI power recycled by the converter
    if verbose:
        print(f"--- {name} ({fuel}): B_throat {Bm} T, B0 {B0} T, R {R:.1f}, a {a} m, L {L} m, Ti {Ti} keV, Te {Te:.1f} keV,"
              f" beta {p['beta']}, D_perp {p['D']} x{p['f_cl'] if p['D'] == 'classical' else 1}")
        print(f"  n {n:.2e} m^-3, V {V * 1e3:.1f} L, field inside bubble {B_in:.2f} T, tau_ii {tau_ii(n, Ti):.3e} s")
        print(f"  tau_par {tp:.3e} s, D_perp {D:.3e} m^2/s, tau_perp {tq:.3e} s -> bubble tau {tau:.3e} s"
              f" (no bubble {tau_classic:.3e} s, gain {tau / tau_classic:.1f}x); n*tau {n * tau:.2e} m^-3 s")
        print(f"  3 MeV proton Larmor radius in B0 {rho_p * 100:.1f} cm vs a {a * 100:.0f} cm -> no self-heating")
        print(f"  P_fus {P_fus:.3e} W; losses: end {P_end:.3e} W, brems {P_br:.3e} W, synchrotron {P_syn:.3e} W")
        print(f"  Q_sci = P_fus/P_abs {Qsci:.3e}")
        print(f"  pumping: {S_flux:.2e} particles/s = {Q_gas:.3f} Pa m^3/s, {pump_speed:.1f} m^3/s at 1e-2 Pa -> {P_pump_kW:.1f} kW;"
              f" cryo {P_cryo_kW:.1f} kW")
        print(report(r))
        print(f"  [kW scale] gross {r['P_gross'] * 1e3:.3f} kW (direct {r['P_dc_el'] * 1e3:.3f}), recirc {r['P_recirc'] * 1e3:.2f} kW,"
              f" Q_eng {r['Q_eng']:.3e}  (fusion-off floor {r0['Q_eng']:.3e}; fusion share of gross {1 - r0['P_gross'] / r['P_gross']:.2e})")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
            if v > 1e-9:
                print(f"      {k:44s} {v * 1e3:10.3f} kW")
    return dict(Q_eng=r["Q_eng"], Q_eng0=r0["Q_eng"], Q_sci=Qsci, n=n, tau=tau, P_fus=P_fus, r=r)


def need_scan():
    """Nominal machine: Q_sci vs Ti and vs the bubble lifetime gain. What would the bar need?"""
    p = dict(POINTS["nominal"])
    print("--- nominal geometry, D-D: Q_sci vs Ti (classical x10 radial diffusion) and with tau forced up")
    for Ti in (20.0, 50.0, 100.0, 200.0, 400.0):
        q = run("scan", dict(p, Ti=Ti), verbose=False)
        print(f"  Ti {Ti:5.0f} keV: n*tau {q['n'] * q['tau']:.2e}  Q_sci {q['Q_sci']:.3e}  Q_eng {q['Q_eng']:.3e}")
    # radiation-only ceiling: tau -> infinity, only brems + synchrotron at Te = 0.3 Ti
    print("--- perfect end and radial confinement (only radiation), D-D, Te/Ti 0.3 and 1.0:")
    for Ti in (50.0, 100.0, 200.0):
        n = 1e20
        pf = 0.5 * n * n * (ph.sigv_bh("DDn", Ti) * 3.27 + ph.sigv_bh("DDp", Ti) * 4.03) * ph.MEV
        out = []
        for te in (0.3, 1.0):
            out.append(f"Te/Ti {te}: P_fus/P_br {pf / ph.brems_rider(n, te * Ti, 1.0):.2f}")
        print(f"  Ti {Ti:4.0f} keV: " + ", ".join(out))
    print("--- nominal machine and efficiencies, D-D Ti 50 keV: lifetime multiplied by f_tau on top of the bubble")
    for f in (1, 10, 100, 1e3, 1e4, 1e5):
        q = run("scan", p, verbose=False, f_tau=f)
        print(f"  f_tau {f:8.0f}: n*tau {q['n'] * q['tau']:.2e}  Q_sci {q['Q_sci']:.3e}  Q_eng {q['Q_eng']:.3f} (fusion-off {q['Q_eng0']:.3f})")
    q = run("bohm", dict(p, D="bohm"), verbose=False)
    print(f"--- nominal machine with Bohm radial diffusion (no bubble benefit): tau {q['tau']:.2e} s, n*tau {q['n'] * q['tau']:.2e},"
          f" P_heat needed {q['r']['loads']['heating and current drive'] * p['eta_nbi']:.0f} MW, Q_sci {q['Q_sci']:.2e}")


if __name__ == "__main__":
    res = {k: run(k, v) for k, v in POINTS.items()}
    ref = run("nominal", POINTS["nominal"], fuel="DT")
    need_scan()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} Q_sci {v['Q_sci']:.2e}" for k, v in res.items())
          + f"  | D-T reference nominal: Q_eng {ref['Q_eng']:.2e} Q_sci {ref['Q_sci']:.2e}")
