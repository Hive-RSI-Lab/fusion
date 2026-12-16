"""Shared W2 helper: how a confinement multiplier h on the ARC V0 plasma reaches whole-plant Q_eng.

The ARC V0 bar is dominated by heating and current drive (88.9 of 142 MW recirculating, ledger.py).
A transport gain pays only through that load: with better confinement the same pressure (same P_fus,
same beta) is held with less plasma current, the bootstrap current I_BS ~ sqrt(eps) beta_p Ip ~ p/Ip
grows, the LHCD current Ip - I_BS shrinks, and the heating needed to hold the stored energy falls
(IPB98: W = H tau98 P, tau98 ~ Ip^0.93 P^-0.69). A beta_N cap stops the Ip reduction.

solve(h, ...) scans Ip at fixed P_fus and stored energy, finds the heating that IPB98 x (h H_ARC)
demands, adds the mechanism's own heating floor and loads, and returns the best ledger point.
Every input below is tagged; the ARC numbers are Sorbom et al. 2015 (arXiv:1409.3540) Table 1 and
the ARC V0 point of common/ledger.py.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402

E = 1.602176634e-19
MU0 = 4e-7 * np.pi
AMU = 1.66053907e-27

ARC = dict(
    R0=3.3, a=1.13, kappa_a=1.636, B0=9.2, Ip0=7.8,   # [measured design] Sorbom 2015 Table 1; areal kappa from reactor/cases/ARC
    n_avg=1.3e20, T_avg=14.0, Zeff=1.5,              # [measured design] n, T: Sorbom 2015; Zeff [extrapolated]
    P_fus=525.0, P_LH0=25.0, P_IC0=13.6,             # ARC V0 ledger point (common/ledger.py arc_reference)
    f_bs0=0.63,                                       # [measured design] Sorbom 2015 Table 1 (cross-field r1 file)
    eta_LH=0.36, eta_IC=0.70,                         # [extrapolated] reactor/plant.py wall-plug values
    M_ion=2.5, f_dil=0.85,                            # D-T mix; ion/electron density ratio [extrapolated]
    beta_N0=2.59,                                     # [measured design] Sorbom 2015 Table 1
)


def base_point(p=ARC):
    V = 2 * np.pi ** 2 * p["R0"] * p["a"] ** 2 * p["kappa_a"]
    W = 1.5 * (1 + p["f_dil"]) * p["n_avg"] * p["T_avg"] * 1e3 * E * V           # J
    P_alpha = (1 - 14.07 / 17.59) * p["P_fus"]
    P_rad = ph.brems_stott(p["n_avg"], p["T_avg"], p["Zeff"]) * V / 1e6
    P_loss0 = P_alpha + p["P_LH0"] + p["P_IC0"] - P_rad
    tau0 = ph.tau_ipb98(p["Ip0"], p["B0"], P_loss0, p["n_avg"] / 1e19, p["M_ion"], p["R0"], p["a"], p["kappa_a"])
    H0 = W / 1e6 / P_loss0 / tau0
    beta_t = 2 * MU0 * (W / (1.5 * V)) / p["B0"] ** 2
    beta_N_calc = beta_t * 100 * p["a"] * p["B0"] / p["Ip0"]
    beta_N0 = p["beta_N0"]          # scaled from ARC's own figure, not from the flat-profile W above
    gamma = p["Ip0"] * (1 - p["f_bs0"]) / p["P_LH0"]                               # MA per MW absorbed
    return dict(V=V, W=W, beta_N_calc=beta_N_calc, P_alpha=P_alpha, P_rad=P_rad, P_loss0=P_loss0, tau0=tau0, H0=H0,
                beta_N0=beta_N0, gamma=gamma, I_bs0=p["f_bs0"] * p["Ip0"])


def solve(h, beta_N_max, P_IC_floor=0.0, alpha_heat_loss=0.0, beta_N_extra=lambda Ip: 0.0,
          extra_recirc=None, name="", p=ARC, n_ip=400):
    """h: confinement multiplier on IPB98 relative to ARC's own H. P_IC_floor: absorbed ICRF-band
    power the mechanism needs regardless (MW, wall-plug eta_IC). alpha_heat_loss: MW of alpha power
    that leaves the plasma without heating it. Returns (best ledger result, details)."""
    b = base_point(p)
    extra_recirc = extra_recirc or {}
    best = None
    for Ip in np.linspace(p["Ip0"], 0.55 * p["Ip0"], n_ip):
        bN = b["beta_N0"] * p["Ip0"] / Ip + beta_N_extra(Ip)
        if bN > beta_N_max + 1e-9:
            continue
        I_bs = min(Ip, b["I_bs0"] * p["Ip0"] / Ip)                  # I_BS ~ p/Ip at fixed pressure
        P_LH = (Ip - I_bs) / b["gamma"]
        C = ph.tau_ipb98(Ip, p["B0"], 1.0, p["n_avg"] / 1e19, p["M_ion"], p["R0"], p["a"], p["kappa_a"])
        P_need = (b["W"] / 1e6 / (h * b["H0"] * C)) ** (1 / 0.31)    # P_loss that IPB98 x h H0 needs
        P_alpha_eff = b["P_alpha"] - alpha_heat_loss
        P_IC = max(P_IC_floor, P_need + b["P_rad"] - P_alpha_eff - P_LH)
        P_heat = P_LH + P_IC
        el = P_LH / p["eta_LH"] + P_IC / p["eta_IC"]
        c = lg.Concept(P_fus=p["P_fus"], P_heat=P_heat, eta_heat=P_heat / el if el > 0 else 0.4,
                       extra_recirc=dict(extra_recirc), name=name)
        r = lg.evaluate(c)
        d = dict(Ip=Ip, beta_N=bN, f_bs=I_bs / Ip, P_LH=P_LH, P_IC=P_IC, P_need=P_need,
                 q95_ratio=p["Ip0"] / Ip)
        if best is None or r["Q_eng"] > best[0]["Q_eng"] + 1e-12:
            best = (r, d)
    return best


def check_baseline():
    r, d = solve(1.0, 99.0, P_IC_floor=13.6, name="ARC V0 through arc_h.solve")
    b = base_point()
    return r, d, b


if __name__ == "__main__":
    r, d, b = check_baseline()
    print(f"ARC V0: V {b['V']:.0f} m3, W {b['W']/1e6:.0f} MJ, P_rad {b['P_rad']:.1f} MW, tau_E {b['W']/1e6/b['P_loss0']:.2f} s, "
          f"H98 {b['H0']:.2f}, beta_N {b['beta_N0']:.2f} (flat-profile W gives {b['beta_N_calc']:.2f}), "
          f"gamma_CD {b['gamma']:.3f} MA/MW")
    print(f"solver at h=1: Ip {d['Ip']:.2f} MA, P_LH {d['P_LH']:.1f}, P_IC {d['P_IC']:.1f}")
    print(lg.report(r))
    print("ledger arc_reference:", round(lg.evaluate(lg.arc_reference())["Q_eng"], 3))
    for h in (1.05, 1.1, 1.2, 1.3, 1.5):
        for bm in (2.8, 3.0, 3.5):
            r, d = solve(h, bm, P_IC_floor=5.0)
            print(f"h {h:.2f} betaN_max {bm}: Q_eng {r['Q_eng']:.2f}  Ip {d['Ip']:.2f} f_bs {d['f_bs']:.2f} "
                  f"P_LH {d['P_LH']:.1f} P_IC {d['P_IC']:.1f}")
