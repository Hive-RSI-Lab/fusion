"""W4 multiplier on the ARC bar: alpha-channelling current drive.

A wave pair (lower-hybrid for the electron interaction plus a high-k ion-Bernstein-type wave that
breaks the alpha's magnetic moment; Fisch & Rax 1992, Herrmann & Fisch 1997) moves 3.5 MeV alphas
down in energy and out in radius. The energy they lose goes into the wave, which then Landau-damps on
electrons and drives current exactly like launched LH power. The launched LH power becomes a seed.

Energy bookkeeping (the r1 critique of mirror channelling found a double count; here it is explicit):
  * Plasma heating with channelling = P_alpha(bulk) + P_ch (via the wave, on electrons) + P_seed + P_IC
    - P_alpha_hotloss.  Channelled energy is NOT new heating: it is alpha heating re-routed through a
    wave.  What the plasma loses relative to ARC V0 is the external LH power no longer launched
    (25 - P_seed) plus any alphas pushed out before they slow down.  Holding stored energy and P_fus,
    that loss must be paid by better confinement (H98 up, IPB98 P^-0.69) or by more ICRF.
  * Seed: the wave must be launched; gain G = (P_seed + P_ch)/P_seed is capped.
  * Second (ion-Bernstein) wave power: launched ICRF-band power, wall-plug 0.7, absorbed in the plasma.
  * Hot-alpha loss: alphas pushed across the boundary before full extraction; their remaining
    energy lands on the first wall as heat (kept in the thermal cycle) but is lost as plasma heating.
Run from the repo root:  .envs/sys/bin/python research/invent/w4-alpha-channel-lhcd/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402

EV = 1.602176634e-19
ARC = dict(R0=3.3, a=1.13, kappa_a=1.636, B0=9.2, Ip=7.8, n_avg=1.3e20, T_avg=14.0, Zeff=1.5,
           P_fus=525.0, P_LH=25.0, P_IC=13.6, eta_LH=0.36, eta_IC=0.70)


def ledger_point(f_ch, f_hot, gain_max, P_ibw, eta_LH=0.36, name="", replace_hloss_with_IC=True, verbose=False):
    a = ARC
    f_n = 14.07 / 17.59
    P_alpha = (1 - f_n) * a["P_fus"]
    P_ch = f_ch * P_alpha                       # MW moved from alphas into the wave
    # LH power absorbed by electrons must equal ARC V0's 25 MW to drive the same current
    P_seed = max(a["P_LH"] - P_ch, a["P_LH"] / gain_max)
    P_ch_used = a["P_LH"] - P_seed              # channelled power that ends in current drive
    P_hot = f_hot * P_alpha                     # alpha power expelled before thermalisation
    # plasma power balance relative to ARC V0 (fixed W, fixed P_fus)
    heat_arc = P_alpha + a["P_LH"] + a["P_IC"]
    heat_new_noIC = P_alpha - P_hot + P_seed + P_ch_used + P_ibw   # P_ch_used is part of P_alpha: re-routed
    heat_new_noIC -= P_ch_used                                      # remove the double count explicitly
    deficit = heat_arc - (heat_new_noIC + a["P_IC"])
    # two ways to pay the deficit: more ICRF (credible) or H98 up (assumption)
    P_IC = a["P_IC"] + (max(deficit, 0.0) if replace_hloss_with_IC else 0.0)
    V = 2 * np.pi ** 2 * a["R0"] * a["a"] ** 2 * a["kappa_a"]
    P_brem = ph.brems_stott(a["n_avg"], a["T_avg"], a["Zeff"]) * V / 1e6
    P_loss_arc = heat_arc - P_brem
    P_loss_new = heat_new_noIC + P_IC - P_brem
    H_ratio = (P_loss_arc / P_loss_new) ** (1 - 0.69)              # tau ~ P^-0.69 at fixed W
    P_heat = P_seed + P_ibw + P_IC
    P_el = P_seed / eta_LH + (P_ibw + P_IC) / a["eta_IC"]
    c = lg.Concept(P_fus=a["P_fus"], P_heat=P_heat, eta_heat=P_heat / P_el, R_eq=a["R0"], name=name)
    r = lg.evaluate(c)
    if verbose:
        print(f"\n===== {name} =====")
        print(f"  P_alpha {P_alpha:.0f} MW, channelled {P_ch:.1f} MW (f_ch {f_ch:.2f}), used for CD {P_ch_used:.1f} MW, "
              f"seed LH {P_seed:.1f} MW (gain {(P_seed+P_ch_used)/P_seed:.1f}, cap {gain_max}), IBW {P_ibw:.1f} MW, "
              f"hot-alpha loss {P_hot:.1f} MW")
        print(f"  plasma heating deficit vs ARC V0 {deficit:.1f} MW -> ICRF {P_IC:.1f} MW absorbed "
              f"(H98 factor needed if paid by confinement instead: x{(P_loss_arc/(P_loss_new - (P_IC - a['P_IC'])))**0.31:.3f}; "
              f"H98 factor at this point x{H_ratio:.3f})")
        print("  " + lg.report(r).replace("\n", "\n  "))
    return r, P_seed, P_IC, H_ratio


if __name__ == "__main__":
    print(lg.report(lg.evaluate(lg.arc_reference())))
    cases = [
        ("nominal", dict(f_ch=0.20, f_hot=0.03, gain_max=5.0, P_ibw=5.0)),        # [invented] all four
        ("pessimistic", dict(f_ch=0.05, f_hot=0.10, gain_max=2.0, P_ibw=10.0)),
        ("optimistic", dict(f_ch=0.50, f_hot=0.01, gain_max=10.0, P_ibw=3.0, replace_hloss_with_IC=False)),  # deficit paid by H98
    ]
    res = {}
    for nm, kw in cases:
        r, *_ = ledger_point(name=nm, verbose=True, **kw)
        res[nm] = r["Q_eng"]
    r_ic = ledger_point(0.50, 0.01, 10.0, 3.0)[0]
    print(f"\noptimistic wave inputs with the deficit paid by ICRF (no H98 rise): Q_eng {r_ic['Q_eng']:.2f}")
    print("\nScan of channelled fraction (nominal f_hot, gain cap, IBW; deficit paid with ICRF):")
    print("  f_ch   seed_LH  ICRF   Q_eng")
    for f in [0.0, 0.05, 0.1, 0.15, 0.2, 0.24, 0.3, 0.4, 0.6]:
        r, s, ic, _ = ledger_point(f, 0.03, 5.0, 5.0)
        print(f"  {f:4.2f}  {s:6.1f}  {ic:5.1f}  {r['Q_eng']:.2f}")
    # break-even with the bar
    for (fh, g, ib) in [(0.03, 5.0, 5.0), (0.0, 1e9, 0.0), (0.10, 2.0, 10.0)]:
        lo, hi = 0.0, 1.0
        ok = ledger_point(1.0, fh, g, ib)[0]["Q_eng"] > lg.BAR_Q_ENG
        if ok:
            for _ in range(50):
                m = 0.5 * (lo + hi)
                lo, hi = (lo, m) if ledger_point(m, fh, g, ib)[0]["Q_eng"] > lg.BAR_Q_ENG else (m, hi)
            print(f"  f_hot {fh}, gain cap {g:g}, IBW {ib} MW: Q_eng = {lg.BAR_Q_ENG} at f_ch = {hi:.3f}")
        else:
            print(f"  f_hot {fh}, gain cap {g:g}, IBW {ib} MW: never reaches the bar "
                  f"(f_ch=1 gives {ledger_point(1.0, fh, g, ib)[0]['Q_eng']:.2f})")
    print("\nSummary Q_eng:", {k: round(v, 2) for k, v in res.items()})
