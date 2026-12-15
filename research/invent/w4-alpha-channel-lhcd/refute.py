"""Refutation of w4-alpha-channel-lhcd: cap the LH wave gain with the one published reactor-relevant
calculation of LH alpha channelling, charge the second wave honestly, and discount channelled power
that is deposited where ARC does not need current.

Key source: Ochs, Bertelli & Fisch, "Coupling of alpha channeling to parallel wave number upshift in
lower hybrid current drive" / "Alpha channeling with high-field launch of lower hybrid waves",
Phys. Plasmas 22, 112103 (2015), arXiv:1508.02450 (abstract + summary read).  ARC-like equilibrium,
HFS launch at 3.7 GHz, n_par -1.65.  Findings used here:
  * power amplification on the order of the launched power: 2.53x more power damped on electrons
    than launched, BUT only for an alpha density radial decay length |lambda_alpha| = 0.8 cm [theory];
  * a factor-of-3 lower alpha density "effectively extinguishes" the amplification [theory];
  * LFS launch: net damping on alphas, no amplification [theory];
  * linear theory: not valid at reactor-relevant launched power (quasilinear flattening) [theory];
  * channelled power is damped near the plasma centre [theory].
Run from the repo root:  .envs/sys/bin/python research/invent/w4-alpha-channel-lhcd/refute.py
Imports the proposer's model.py unchanged.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import model as m      # noqa: E402
import ledger as lg    # noqa: E402


def alpha_gradient_length(a=1.13, T0=25.0, n_peak=0.3, T_peak=1.5, n_r=200):
    """Radial decay length of the slowing-down alpha density, n_alpha ~ S_alpha * tau_s
    (S ~ n^2 <sigma v>, tau_s ~ T_e^1.5 / n).  Profiles: n = n0 (1 - rho^2)^n_peak,
    T = T0 (1 - rho^2)^T_peak [ARC-like, invented exponents].  <sigma v> from Bosch-Hale fit
    (Nucl. Fusion 32, 611 (1992), Table VII), via physics.py if present, else a T^2 proxy."""
    rho = np.linspace(0.02, 0.95, n_r)
    n = (1 - rho ** 2) ** n_peak
    T = T0 * (1 - rho ** 2) ** T_peak
    import physics as ph
    sv = ph.sigv_bh("DT", T)
    n_al = n ** 2 * sv * T ** 1.5 / n
    n_al = n_al / n_al[0]
    dn = np.gradient(n_al, rho * a)
    lam = np.abs(n_al / np.where(dn == 0, -1e-30, dn))
    return rho, lam, n_al, np.abs(dn)


def q_point(G, f_useful, P_ibw, f_hot, f_ch=0.5, eta_LH=0.36):
    """Effective gain: only the useful share of the channelled power counts against the 25 MW LH need
    (central deposition does not replace ARC's off-axis LH profile control)."""
    G_eff = 1.0 + (G - 1.0) * f_useful
    r, s, ic, h = m.ledger_point(f_ch, f_hot, max(G_eff, 1.0 + 1e-9), P_ibw, eta_LH=eta_LH)
    return r["Q_eng"], s, ic, G_eff


if __name__ == "__main__":
    print("=== proposer reproduced ===")
    for nm, kw in [("nominal", dict(f_ch=0.20, f_hot=0.03, gain_max=5.0, P_ibw=5.0)),
                   ("pess", dict(f_ch=0.05, f_hot=0.10, gain_max=2.0, P_ibw=10.0)),
                   ("opt (H98 up)", dict(f_ch=0.50, f_hot=0.01, gain_max=10.0, P_ibw=3.0, replace_hloss_with_IC=False))]:
        print(f"  {nm:14s} Q_eng {m.ledger_point(**kw)[0]['Q_eng']:.2f}")

    print("\n=== alpha density gradient length in an ARC-like plasma ===")
    for prof in [dict(), dict(n_peak=0.5, T_peak=2.0), dict(n_peak=0.1, T_peak=1.0)]:
        rho, lam, nal, dn = alpha_gradient_length(**prof)
        print(f"  profiles {prof or 'nominal (n_peak 0.3, T_peak 1.5)'}:")
        for rr in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
            i = int(np.argmin(np.abs(rho - rr)))
            print(f"    r/a {rr:.1f}: n_alpha/n_alpha0 {nal[i]:.3f}  |lambda_alpha| {100*lam[i]:5.1f} cm  "
                  f"|dn_alpha/dr| / (n_alpha0/0.8 cm) = {dn[i]*0.008:.4f}")
        print(f"    max gradient drive relative to a 0.8 cm decay of the central alpha density: {dn.max()*0.008:.4f} "
              f"(~{1/(dn.max()*0.008):.0f}x weaker)")
    print("  Ochs 2015: a 3x weaker alpha drive already 'effectively extinguishes' amplification -> nominal G = 1")

    print("\n=== corrected points ===")
    pts = {
        # G = 1: no channelling at realistic gradients; IBW not launched; no hot loss.  = ARC V0
        "nominal (G 1, no IBW)": dict(G=1.0, f_useful=1.0, P_ibw=0.0, f_hot=0.0),
        # low: the plant builds and runs the second wave, gets no channelling, and loses some hot alphas
        "low (G 1, IBW 5, f_hot .03)": dict(G=1.0, f_useful=1.0, P_ibw=5.0, f_hot=0.03),
        "low2 (G 1, IBW 10, f_hot .05)": dict(G=1.0, f_useful=1.0, P_ibw=10.0, f_hot=0.05),
        # high: Ochs best-case G 2.53 assumed maintained in steady state by a 5 MW IBW at the gradient
        "high (G 2.53, useful 1.0, IBW 5, f_hot .01)": dict(G=2.53, f_useful=1.0, P_ibw=5.0, f_hot=0.01),
        "high, half of central CD useful": dict(G=2.53, f_useful=0.5, P_ibw=5.0, f_hot=0.01),
        "ceiling (G 2.53, useful 1, no IBW, no hot loss)": dict(G=2.53, f_useful=1.0, P_ibw=0.0, f_hot=0.0),
    }
    out = {}
    for nm, kw in pts.items():
        q, s, ic, ge = q_point(**kw)
        out[nm] = q
        print(f"  {nm:48s} G_eff {ge:4.2f} seed LH {s:5.1f} MW  ICRF {ic:5.1f} MW  Q_eng {q:.2f}")

    print("\n=== gain needed for the bar (useful 1.0, f_hot 0.03, IBW 5 MW) ===")
    lo, hi = 1.0, 50.0
    if q_point(hi, 1.0, 5.0, 0.03, f_ch=1.0)[0] > lg.BAR_Q_ENG:
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if q_point(mid, 1.0, 5.0, 0.03, f_ch=1.0)[0] < lg.BAR_Q_ENG else (lo, mid)
        print(f"  G needed = {hi:.2f}  (Ochs 2015 best linear case, steep gradient: 2.53)")
    for ib in (0.0, 5.0):
        print(f"  IBW {ib} MW: gain scan", {G: round(q_point(G, 1.0, ib, 0.03, f_ch=1.0)[0], 2)
                                           for G in (1.0, 1.5, 2.0, 2.53, 3.0, 5.0)})
    print("\nSummary corrected Q_eng:", {k: round(v, 2) for k, v in out.items()})
