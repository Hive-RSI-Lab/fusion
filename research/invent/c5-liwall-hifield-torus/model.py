"""c5-liwall-hifield-torus: a lithium low-recycling wall (H factor) applied to a bench high-field D-D tokamak.

Run from the repo root:  .envs/sys/bin/python research/invent/c5-liwall-hifield-torus/model.py   (~2 s)

The multiplier: a liquid or evaporated lithium wall pumps the edge (recycling < 0.5), flattens Te to the
wall and has given confinement above IPB98 (TFTR lithium supershots, LTX-beta flat profiles). The claim
tested here: does an H factor of 2-4 (or any H) close the triple-product gap of a <= 1 m high-field
D-D tokamak? The model takes R 0.6 m, a 0.2 m, B 12 T (HTS), sets density at the lower of the
beta_N = 3 and Greenwald limits, solves the 0-D power balance with tau_E = H * IPB98(P) including
bremsstrahlung (Rider), synchrotron (Albajar) and the deposited D-D charged products, then adds
current drive, coil and lithium-loop loads in the whole-plant ledger with a bench balance of plant.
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

BOP_KW = {"bench: turbo + scroll pumps": 2.0, "bench: cooling-water chiller": 5.0,
          "bench: controls, DAQ, diagnostics": 1.5, "bench: D2 gas handling": 0.2,
          "bench: HTS supplies idle and quench protection": 2.0}

GEOM = dict(R=0.6, a=0.2, kappa=1.7, delta=0.3, q95=3.5)

POINTS = {
    "pessimistic": dict(B=10.0, H=1.0, Zeff=1.3, f_dep=0.5, f_bs=0.3, gamma_cd=0.20, eta_cd=0.30, betaN=2.5,
                        eta_th=0.08, cryo_ww=100.0, q20_static_W=1000.0, f_coil_nuc=0.03, li_kW=10.0),
    "nominal": dict(B=12.0, H=2.0, Zeff=1.1, f_dep=0.7, f_bs=0.5, gamma_cd=0.30, eta_cd=0.36, betaN=3.0,
                    eta_th=0.12, cryo_ww=60.0, q20_static_W=500.0, f_coil_nuc=0.02, li_kW=5.0),
    "optimistic": dict(B=14.0, H=4.0, Zeff=1.05, f_dep=0.9, f_bs=0.7, gamma_cd=0.40, eta_cd=0.45, betaN=4.0,
                       eta_th=0.18, cryo_ww=40.0, q20_static_W=300.0, f_coil_nuc=0.01, li_kW=3.0, cd="inductive"),
}


def plasma(p, T, fuel="DD"):
    """Profiles flat (0-D), Te = Ti = T. Returns density, powers (W) and the auxiliary power the balance needs."""
    R, a, kap = GEOM["R"], GEOM["a"], GEOM["kappa"]
    B = p["B"]
    Ip = ph.ip_from_q95(GEOM["q95"], R, a, kap, GEOM["delta"], B)          # MA
    V = 2 * np.pi ** 2 * R * a ** 2 * kap
    beta_max = p["betaN"] * Ip / (a * B) / 100.0                           # Troyon
    n_beta = beta_max * B ** 2 / (2 * ph.MU0) / (2 * T * KEV)              # ne = ni, Te = Ti
    n_gw = Ip / (np.pi * a ** 2) * 1e20                                    # Greenwald
    ne = min(n_beta, n_gw)
    ni = ne * (1 - (p["Zeff"] - 1) / 2.0)                                  # Li3+ dilution (Z = 3): ne = ni + 3 n_Li
    if fuel == "DD":
        pf = 0.5 * ni * ni * (ph.sigv_bh("DDn", T) * 3.27 + ph.sigv_bh("DDp", T) * 4.03) * ph.MEV
        f_n = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)
    else:
        pf = 0.25 * ni * ni * ph.sigv_bh("DT", T) * 17.59 * ph.MEV
        f_n = 14.07 / 17.59
    P_fus = pf * V
    P_dep = p["f_dep"] * (1 - f_n) * P_fus
    P_br = ph.brems_rider(ne, T, p["Zeff"]) * V
    P_syn = ph.p_syn_albajar(R, a, kap, B, ne, T, 0.6, 0.5, 1.5)           # Rw 0.6, peaking 0.5 / 1.5
    W = 1.5 * (ne + ni) * T * KEV * V
    M = 2.0 if fuel == "DD" else 2.5
    nbar19 = ne / 1e19

    def balance(P_aux):
        P_loss = max(P_aux + P_dep - P_br - P_syn, 1e-3)                  # IPB98 power: heating less core radiation
        tau = p["H"] * ph.tau_ipb98(Ip, B, P_loss * 1e-6, nbar19, M, R, a, kap)
        return P_aux + P_dep - P_br - P_syn - W / tau

    P_aux = brentq(balance, 1.0, 1e10) if balance(1.0) < 0 else 0.0
    P_loss = max(P_aux + P_dep - P_br - P_syn, 1e-3)
    tau = p["H"] * ph.tau_ipb98(Ip, B, P_loss * 1e-6, nbar19, M, R, a, kap)
    # current drive: (1 - f_bs) Ip driven non-inductively, P_cd = I n20 R / gamma (Fisch-type figure of merit);
    # an inductive (pulsed OH) point drives none and ignores the dwell time, which favours it
    if p.get("cd", "lhcd") == "inductive":
        P_cd = 0.0
    else:
        P_cd = (1 - p["f_bs"]) * Ip * 1e6 * (ne / 1e20) * R / p["gamma_cd"]
    P_abs = max(P_aux, P_cd)                                               # LHCD power also heats; take the larger
    return dict(P_cd=P_cd, P_abs=P_abs, Qtot=P_fus / max(P_abs, 1e-9), T=T, ne=ne, ni=ni, Ip=Ip, V=V, beta=beta_max, n_gw=n_gw, n_beta=n_beta, P_fus=P_fus, P_dep=P_dep, P_br=P_br,
                P_syn=P_syn, W=W, tau=tau, P_aux=P_aux, f_n=f_n, Qsci=P_fus / max(P_aux, 1e-9))


def run(name, p, fuel="DD", verbose=True, T_fix=None):
    # choose the temperature that maximises Q_sci for this machine (scan), unless fixed
    Ts = [T_fix] if T_fix else np.arange(5.0, 81.0, 2.5)
    s = max((plasma(p, T, fuel) for T in Ts), key=lambda s: s["Qtot"])
    P_cd, P_abs, Qsci = s["P_cd"], s["P_abs"], s["Qtot"]
    # coil: HTS at 20 K on cryocoolers: static load + nuclear heating (thin 5 cm shield between plasma and centre post)
    P_n = s["f_n"] * s["P_fus"]
    q20 = p["q20_static_W"] + p["f_coil_nuc"] * P_n
    P_cryo = q20 * p["cryo_ww"]
    # HTS fast-neutron fluence on the centre post (radius ~ R - a - 0.07 m) per full-power year
    r_cp = GEOM["R"] - GEOM["a"] - 0.07
    E_n = 2.45 if fuel == "DD" else 14.07
    flux = P_n / (E_n * ph.MEV) / (4 * np.pi ** 2 * GEOM["R"] * GEOM["a"]) * 1e-4     # n/cm^2/s at first wall
    years = 3e18 / (flux * 0.5 * 3.156e7)                                  # thin shield halves the fast flux [invented]
    extra = {k: v * 1e-3 for k, v in BOP_KW.items()}
    extra["bench: 20 K cryocoolers (HTS TF/PF)"] = P_cryo * 1e-6
    extra["bench: lithium evaporator / loop"] = p["li_kW"] * 1e-3
    c = Concept(P_fus=s["P_fus"] * 1e-6, f_n=s["f_n"], M_n=1.0, P_heat=P_abs * 1e-6, eta_heat=p["eta_cd"],
                superconducting=False, P_magnet_ps=0.0, R_eq=GEOM["R"], eta_th=p["eta_th"], extra_recirc=extra,
                name=f"Li-wall bench tokamak {name} {fuel}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    if verbose:
        print(f"--- {name} ({fuel}): R {GEOM['R']} a {GEOM['a']} kappa {GEOM['kappa']} B {p['B']} T, H {p['H']}, beta_N {p['betaN']},"
              f" Zeff {p['Zeff']}, current drive {p.get('cd', 'lhcd')}; best T {s['T']:.1f} keV")
        print(f"  Ip {s['Ip']:.2f} MA, V {s['V']:.3f} m^3, beta limit {s['beta'] * 100:.1f} %, n(beta) {s['n_beta']:.2e},"
              f" n_GW {s['n_gw']:.2e} -> ne {s['ne']:.2e} m^-3")
        print(f"  P_fus {s['P_fus']:.3e} W (deposited charged {s['P_dep']:.3e}), P_br {s['P_br']:.3e} W, P_syn {s['P_syn']:.3e} W,"
              f" W {s['W']:.3e} J, tau_E {s['tau']:.3e} s, n*tau {s['ne'] * s['tau']:.2e}, nT tau {s['ne'] * s['T'] * s['tau']:.2e} keV s m^-3")
        print(f"  P_aux for balance {s['P_aux']:.3e} W, current drive {P_cd:.3e} W -> absorbed {P_abs:.3e} W; Q_sci {Qsci:.3e}")
        print(f"  coil: q20 {q20:.0f} W -> cryo {P_cryo / 1e3:.1f} kW; centre-post fast fluence limit (3e18 n/cm^2) reached in {years:.2g} years")
        print(report(r))
        print(f"  [kW scale] gross {r['P_gross'] * 1e3:.2f} kW, recirc {r['P_recirc'] * 1e3:.1f} kW, Q_eng {r['Q_eng']:.3e}")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
            if v > 1e-9:
                print(f"      {k:44s} {v * 1e3:10.3f} kW")
    return dict(Q_eng=r["Q_eng"], Q_sci=Qsci, s=s, r=r, P_cd=P_cd)


def h_scan():
    print("--- nominal machine, D-D, vs H factor, with LHCD and with inductive drive; H -> infinity is the")
    print("    beta-limited radiation ceiling")
    p = dict(POINTS["nominal"])
    for H in (1, 2, 4, 10, 100, 1e4):
        q = run("scan", dict(p, H=H), verbose=False)
        qi = run("scan", dict(p, H=H, cd="inductive"), verbose=False)
        s, si = q["s"], qi["s"]
        print(f"  H {H:7.0f}: LHCD: T {s['T']:5.1f} keV P_fus {s['P_fus'] / 1e3:6.1f} kW P_abs {s['P_abs'] / 1e3:8.1f} kW"
              f" Q_sci {q['Q_sci']:.2e} Q_eng {q['Q_eng']:.2e} | inductive: T {si['T']:5.1f} P_fus {si['P_fus'] / 1e3:6.1f} kW"
              f" P_abs {si['P_abs'] / 1e3:8.1f} kW Q_sci {qi['Q_sci']:.2e} Q_eng {qi['Q_eng']:.2e}")
    print("--- B scan at perfect confinement (H 1e4) and inductive drive, D-D (q95, beta_N fixed; P_fus ~ B^4 at the beta limit)")
    for B in (12, 16, 20, 25, 30):
        q = run("scan", dict(p, B=float(B), H=1e4, cd="inductive"), verbose=False)
        print(f"  B {B:3d} T: P_fus {q['s']['P_fus'] / 1e3:9.1f} kW  Q_sci {q['Q_sci']:.3e}  Q_eng {q['Q_eng']:.3e}")


if __name__ == "__main__":
    res = {k: run(k, v) for k, v in POINTS.items()}
    ref = run("nominal", POINTS["nominal"], fuel="DT")
    h_scan()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} Q_sci {v['Q_sci']:.2e}" for k, v in res.items())
          + f"  | D-T reference nominal: Q_eng {ref['Q_eng']:.2e} Q_sci {ref['Q_sci']:.2e}")
