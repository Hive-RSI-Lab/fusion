"""c5-catdd-classical-beta1: a beta ~ 1 closed-field column (FRC-like) in a bench HTS solenoid, burning
catalyzed D-D, scored on what transport it would need.

Run from the repo root:  .envs/sys/bin/python research/invent/c5-catdd-classical-beta1/model.py   (~1 s)

The point: with classical cross-field transport, the energy confinement of a closed-field plasma at beta ~ 1
gives n*tau_E proportional to (B a)^2 sqrt(T) and independent of density, so a bench column in a 15 T
HTS solenoid (B a ~ 1 T m inside) would reach n*tau ~ 1e21 m^-3 s, near what catalyzed D-D needs, and its
beta ~ 1 makes the fusion power density ~1e8 W/m^3, 1000x a tokamak of the same field. Catalyzed D-D
burns the T and He3 the D-D reactions make (21.6 MeV per D-D reaction at full burn instead of 3.65).
What decides it is the transport multiplier over classical: measured FRCs sit near the Slough scaling,
hundreds of times worse. The model: 0-D steady state, Ti = Te, RMF sustainment, synchrotron, brems,
partial deposition of charged products, product burn-up from the T and He3 lifetimes, HTS coil
nuclear heating and fluence through a 0.2 m shield, then the whole-plant ledger with a bench BOP.
"""
import os
import sys

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

KEV = 1e3 * ph.E_CH
M_D = 2.014 * ph.AMU
LAMBDA_SH = 0.17                            # m per decade of fast-neutron attenuation, W/B4C/steel [extrapolated]
F_DEP_COIL = 0.3                            # share of the neutron power reaching the winding that deposits there [invented]
X_S = 0.7                                   # separatrix / wall radius, FRC experiments [measured, r2 frc-pulsed]

BOP_KW = {"bench: turbo + cryopumps (ends)": 3.0, "bench: cooling-water chiller": 8.0,
          "bench: controls, DAQ, diagnostics": 1.5, "bench: D2 gas handling": 0.3,
          "bench: T and He3 recovery loop": 5.0, "bench: HTS supplies idle, quench protection": 2.0}

POINTS = {
    #  r_w: coil bore radius (plasma wall), L: plasma length, f_anom: chi / classical chi;
    #  "slough" sets f_anom from the Slough FRC scaling at the operating point; t_sh: neutron shield between the
    #  plasma wall and the HTS winding (coil bore = r_w + t_sh), attenuation one decade per LAMBDA_SH
    "pessimistic": dict(B=12.0, r_w=0.15, L=0.8, T=50.0, f_anom="bohm", f_dep=0.3, eta_rmf=0.4, eta_dc=0.3,
                        eta_th=0.10, cryo_ww=100.0, q20_static_W=300.0, t_sh=0.15, catalyzed=True),
    "nominal": dict(B=15.0, r_w=0.15, L=1.0, T=50.0, f_anom="slough", f_dep=0.5, eta_rmf=0.5, eta_dc=0.5,
                    eta_th=0.15, cryo_ww=60.0, q20_static_W=200.0, t_sh=0.20, catalyzed=True),
    "optimistic": dict(B=20.0, r_w=0.15, L=1.0, T=110.0, f_anom=1.0, f_dep=0.7, eta_rmf=0.6, eta_dc=0.6,
                       eta_th=0.22, cryo_ww=40.0, q20_static_W=150.0, t_sh=0.30, catalyzed=True),
}


def tau_i(n, T, A=2.014):
    """NRL ion collision time, s (T keV, n m^-3, lnLambda 20)."""
    return 2.09e7 * (T * 1e3) ** 1.5 * np.sqrt(A) / (n * 1e-6 * 20.0)


def chi_classical(n, T, B):
    """Braginskii perpendicular ion heat diffusivity 2 rho_i^2 / tau_i, rho_i^2 = T/(m omega_ci^2)."""
    w = ph.E_CH * B / M_D
    return 2 * T * KEV / (M_D * w ** 2) / tau_i(n, T)


def tau_slough(n, r_s, L):
    """FRC confinement scaling (Slough), SI, as used in research/novel/r2/frc-pulsed and c3-electron-lag-pinch."""
    return 3.2e-15 * (L / (2 * r_s)) ** 0.5 * X_S ** 0.8 * r_s ** 2.1 * n ** 0.6


def burn_energy(n, T, tau_p, catalyzed):
    """Energy per D-D reaction (MeV), neutron share, charged share, and the T and He3 burn fractions.
    Products burn with probability f = 1/(1 + tau_burn/tau_p), tau_burn = 1/(n_D <sigma v>)."""
    if not catalyzed:
        e = 0.5 * 3.27 + 0.5 * 4.03
        return e, 0.5 * 2.45 / e, 0.0, 0.0
    fT = 1.0 / (1.0 + 1.0 / (n * ph.sigv_bh("DT", T) * tau_p))
    fH = 1.0 / (1.0 + 1.0 / (n * ph.sigv_bh("DHe3", T) * tau_p))
    e = 0.5 * 3.27 + 0.5 * 4.03 + 0.5 * fT * 17.59 + 0.5 * fH * 18.35
    en = 0.5 * 2.45 + 0.5 * fT * 14.07
    return e, en / e, fT, fH


def run(name, p, verbose=True, f_override=None, fuel="catDD"):
    B, r_w, L, T = p["B"], p["r_w"], p["L"], p["T"]
    r_s = X_S * r_w
    beta = 1 - 0.5 * X_S ** 2                                        # rigid-rotor average beta
    n = beta * B ** 2 / (2 * ph.MU0) / (2 * T * KEV)                 # ne = nD, Te = Ti
    V = np.pi * r_s ** 2 * L
    B_int = B * np.sqrt(1 - beta)                                     # mean internal field for transport and synchrotron
    chi_cl = chi_classical(n, T, B_int)
    tau_cl = r_s ** 2 / (5.8 * chi_cl)                                # cylinder, flat source: a^2 / (5.8 chi)
    if f_override is not None:
        f_anom = f_override
    elif p["f_anom"] == "slough":
        f_anom = tau_cl / tau_slough(n, r_s, L)
    elif p["f_anom"] == "bohm":
        f_anom = (T * 1e3 / (16 * B_int)) / chi_cl
    else:
        f_anom = float(p["f_anom"])
    tau = tau_cl / f_anom
    if fuel == "DT":
        pf = 0.25 * n * n * ph.sigv_bh("DT", T) * 17.59 * ph.MEV
        f_n, fT, fH = 14.07 / 17.59, 1.0, 0.0
        e_rx = 17.59
    else:
        e_rx, f_n, fT, fH = burn_energy(n, T, tau, p["catalyzed"])
        pf = 0.5 * n * n * (ph.sigv_bh("DDn", T) + ph.sigv_bh("DDp", T)) * 0.5 * e_rx * ph.MEV * 2   # rate * E per reaction
    P_fus = pf * V
    P_dep = p["f_dep"] * (1 - f_n) * P_fus
    W = 3 * n * T * KEV * V
    P_tr = W / tau
    P_br = ph.brems_rider(n, T, 1.0) * V
    # synchrotron: Albajar with the column mapped to a torus of R = L / (2 pi) [extrapolated]; wall reflectivity 0.8
    P_syn = ph.p_syn_albajar(max(L / (2 * np.pi), 1.05 * r_s), r_s, 1.0, B_int, n, T, 0.8, 0.5, 1.0)
    P_need = P_tr + P_br + P_syn - P_dep
    # RMF current drive: ohmic dissipation of the diamagnetic current at f_anom x Spitzer, layer r_s/2 thick
    eta_sp = 2 * 5.2e-5 * 20.0 / (T * 1e3) ** 1.5                     # perpendicular Spitzer, Ohm m
    I_per_m = (B - B_int) / ph.MU0
    j = I_per_m / (0.5 * r_s)
    V_layer = 2 * np.pi * 0.75 * r_s * 0.5 * r_s * L
    P_rmf = f_anom * eta_sp * j ** 2 * V_layer
    P_abs = max(P_need, P_rmf)
    Qsci = P_fus / P_abs
    # coil nuclear load through a 0.2 m shield and fast-neutron fluence on the HTS
    P_n = f_n * P_fus
    atten = 10 ** (-p["t_sh"] / LAMBDA_SH)
    q20 = p["q20_static_W"] + 0.8 * atten * P_n * F_DEP_COIL     # 0.8: solid angle of the solenoid seen from the column [invented]
    P_cryo = q20 * p["cryo_ww"]
    e_n_avg = (0.5 * 2.45 + 0.5 * fT * 14.07) / (0.5 + 0.5 * fT) if fuel != "DT" else 14.07
    flux_w = P_n / (e_n_avg * ph.MEV) / (2 * np.pi * r_w * L) * 1e-4   # n/cm^2/s at the first wall
    flux_c = flux_w * atten * r_w / (r_w + p["t_sh"])
    years = 3e18 / max(flux_c * 3.156e7, 1e-30)
    P_ch = (1 - f_n) * P_fus
    f_dc = (P_tr * 1e-6) / max((P_ch + P_abs) * 1e-6, 1e-30)          # transport loss leaves along open lines to the converter
    extra = {k: v * 1e-3 for k, v in BOP_KW.items()}
    extra["bench: 20 K cryocoolers (HTS solenoid)"] = P_cryo * 1e-6
    c = Concept(P_fus=P_fus * 1e-6, f_n=f_n, M_n=1.0, f_dc=min(f_dc, 1.0), eta_dc=p["eta_dc"], P_heat=P_abs * 1e-6,
                eta_heat=p["eta_rmf"], superconducting=False, P_magnet_ps=0.0, R_eq=L / 2, eta_th=p["eta_th"],
                extra_recirc=extra, name=f"cat-D-D beta-1 column {name}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    if verbose:
        fa = f"{f_anom:.3g}" + (f" ({p['f_anom']})" if isinstance(p["f_anom"], str) and f_override is None else "")
        r_c = r_w + p["t_sh"]
        E_coil = B ** 2 / (2 * ph.MU0) * np.pi * r_c ** 2 * (L + 2 * r_c) / 1e6
        print(f"--- {name} ({fuel}): B_ext {B} T, plasma wall r {r_w} m, shield {p['t_sh']} m -> HTS bore r {r_c:.2f} m"
              f" (stored field energy ~{E_coil:.0f} MJ), r_s {r_s:.3f} m, L {L} m, T {T} keV, f_anom {fa}")
        print(f"  <beta> {beta:.3f}, n {n:.2e} m^-3, V {V * 1e3:.1f} L, B_int {B_int:.2f} T, B_int r_s {B_int * r_s:.2f} T m")
        print(f"  chi_classical {chi_cl:.3e} m^2/s -> tau_classical {tau_cl:.3e} s (n tau {n * tau_cl:.2e});"
              f" Slough tau {tau_slough(n, r_s, L):.3e} s; used tau {tau:.3e} s, n tau {n * tau:.2e} m^-3 s")
        print(f"  burn: E per D-D reaction {e_rx:.2f} MeV, T burn {fT:.3f}, He3 burn {fH:.3f}, neutron share {f_n:.3f}")
        print(f"  P_fus {P_fus:.3e} W ({P_fus / V:.2e} W/m^3), deposited {P_dep:.3e}; transport {P_tr:.3e}, brems {P_br:.3e},"
              f" synchrotron {P_syn:.3e} W")
        print(f"  heating needed {P_need:.3e} W, RMF ohmic drive {P_rmf:.3e} W -> absorbed {P_abs:.3e} W;  Q_sci {Qsci:.3e}")
        print(f"  coil: q20 {q20:.0f} W -> cryo {P_cryo / 1e3:.1f} kW; first-wall flux {flux_w:.2e} n/cm^2/s, HTS fluence limit"
              f" 3e18 n/cm^2 in {years:.3g} full-power years")
        print(report(r))
        print(f"  [kW scale] gross {r['P_gross'] * 1e3:.2f} kW (direct {r['P_dc_el'] * 1e3:.2f}), recirc {r['P_recirc'] * 1e3:.2f} kW,"
              f" Q_eng {r['Q_eng']:.3e}")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
            if v > 1e-9:
                print(f"      {k:44s} {v * 1e3:12.3f} kW")
    return dict(Q_eng=r["Q_eng"], Q_sci=Qsci, P_cryo=P_cryo, f_anom=f_anom, n=n, tau=tau, tau_cl=tau_cl, P_fus=P_fus, years=years, r=r)


def scans():
    p = POINTS["nominal"]
    print("--- nominal column: Q_sci and Q_eng vs transport multiplier f_anom = chi / chi_classical")
    out = []
    for f in (1000, 300, 100, 30, 10, 3, 1, 0.3):
        q = run("scan", p, verbose=False, f_override=f)
        out.append((f, q))
        print(f"  f_anom {f:7.1f}: n tau {q['n'] * q['tau']:.2e}  Q_sci {q['Q_sci']:.3e}  Q_eng {q['Q_eng']:.3e}")
    g = lambda lf: np.log(run("scan", p, verbose=False, f_override=10 ** lf)["Q_eng"])
    try:
        lf = brentq(g, -2, 4)
        print(f"  Q_eng = 1 needs f_anom <= {10 ** lf:.2f}; nominal (Slough) is {run('x', p, verbose=False)['f_anom']:.0f}")
    except ValueError:
        print("  Q_eng = 1 not reached for f_anom in [0.01, 1e4]")
    po = POINTS["optimistic"]
    print("--- optimistic machine (20 T, 0.3 m shield, eta_dc 0.6, eta_th 0.22): best T for each f_anom")
    for f in (3.0, 1.0, 0.5, 0.3, 0.1, 0.03):
        best = max((run("scan", dict(po, T=T), verbose=False, f_override=f) | {"T": T} for T in np.arange(20, 151, 5)),
                   key=lambda q: q["Q_eng"])
        print(f"  f_anom {f:5.2f}: best T {best['T']:3.0f} keV  n tau {best['n'] * best['tau']:.2e}  Q_sci {best['Q_sci']:.3e}"
              f"  Q_eng {best['Q_eng']:.3f}  P_fus {best['P_fus'] / 1e6:.1f} MW  cryo {best['P_cryo'] / 1e6:.2f} MW"
              f"  HTS life {best['years']:.2g} fpy")
    def best_q(f):
        return max(run("scan", dict(po, T=T), verbose=False, f_override=f)["Q_eng"] for T in np.arange(20, 151, 5))
    f1 = brentq(lambda lf: best_q(10 ** lf) - 1.0, np.log10(0.3), np.log10(3.0), xtol=1e-3)
    print(f"  optimistic machine reaches Q_eng = 1 only for f_anom <= {10 ** f1:.2f} (chi below the classical floor)")
    print("--- optimistic machine at f_anom 0.1, T 110 keV: shield thickness (cryo vs coil size)")
    for t in (0.2, 0.3, 0.45, 0.6):
        q = run("scan", dict(po, t_sh=t), verbose=False, f_override=0.1)
        print(f"  shield {t:.2f} m (HTS bore r {0.15 + t:.2f} m): cryo {q['P_cryo'] / 1e6:.2f} MW  Q_eng {q['Q_eng']:.3f}"
              f"  HTS life {q['years']:.2g} fpy")
    print("--- classical n tau_E vs (B_int r_s) at T 50 keV (density-independent): ")
    for B in (5.0, 10.0, 15.0, 20.0):
        q = run("scan", dict(p, B=B), verbose=False, f_override=1.0)
        print(f"  B_ext {B:4.0f} T: n tau_classical {q['n'] * q['tau_cl']:.2e}")
    print("--- nominal, but no catalysis (T and He3 lost): Q_sci and Q_eng at classical transport")
    q = run("scan", dict(p, catalyzed=False), verbose=False, f_override=1.0)
    print(f"  Q_sci {q['Q_sci']:.3e}  Q_eng {q['Q_eng']:.3e}")


if __name__ == "__main__":
    res = {k: run(k, v) for k, v in POINTS.items()}
    ref = run("nominal", POINTS["nominal"], fuel="DT")
    scans()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} Q_sci {v['Q_sci']:.2e}" for k, v in res.items())
          + f"  | D-T reference nominal: Q_eng {ref['Q_eng']:.2e} Q_sci {ref['Q_sci']:.2e}")
