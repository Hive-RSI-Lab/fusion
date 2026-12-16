"""Refutation of the W3 Gamow channel (round r1).

Imports the proposer's model.py unchanged and reproduces its nominal 2.07 first. Then it
applies five corrections, one at a time and together:

  C1 seed priced as launched power. The proposer sets the launched wave power to a share of the
     channelled power (seed 0.05, i.e. a wave gain of 20). Launched power is the input you pay for;
     the channelled power is the outcome. Here the seed is a fixed launched power in MW.
  C2 channel-resolved power degradation (ion stiffness). The proposer holds tau_i/tau_e fixed at
     the ARC-calibrated ratio, so every extra MW into ions raises Ti linearly. Here each channel
     degrades with its own conducted power, tau_i ~ P_i,cond^-g_i, tau_e ~ P_e,cond^-g_e,
     normalised to the no-channel baseline.
  C3 channelled alphas keep part of their pressure while they diffuse out. The proposer removes
     the channelled share of the alpha pressure entirely (factor 1 - f_ch); here 1 - f_p f_ch.
  C4 f_ch. No experiment has channelled alpha energy at any fraction; the only two-wave
     simulation (Herrmann & Fisch 1997) reports "more than half" in chosen parameter regimes.
  C5 confinement constraint. The proposer's model never enforces confinement (H98 needed is only
     printed; the pessimistic point needs 1.29 against a baseline 1.07 and is still scored). Here,
     if H98 needed exceeds the baseline, extra ICRF is charged until IPB98 (P^-0.69) closes.

Run from the repo root (about 3 min):
    .envs/sys/bin/python research/invent/w3-gamow-channel/refute.py
"""
import inspect
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as m   # noqa: E402
import ledger as lg  # noqa: E402

np.seterr(all="ignore")

# C3: patch state() so the channelled alpha pressure is reduced by f_p * f_ch, not f_ch.
_src = inspect.getsource(m.state)
_old = "* (1 - pt.f_ch) / VOL"
assert _old in _src, "model.state changed; refute patch no longer applies"
exec(_src.replace(_old, "* (1 - getattr(pt, 'f_p', 1.0) * pt.f_ch) / VOL"), m.__dict__)


def conducted(s):
    return s["P_i"] - s["P_ie"], s["P_e"] + s["P_ie"] - s["P_br"]


def run(pt, seed_MW=None, g_i=0.0, g_e=0.0, enforce_H=False, iters=10, verbose=False):
    """Return dict with Q_eng and the state. seed_MW: launched power fixed in MW (C1).
    g_i, g_e: channel power-degradation exponents (C2). enforce_H: C5."""
    pt = m.Point(**pt.__dict__)
    pt.tail, pt.E0 = "D", 107.0                        # proposer's scan optimum
    base = m.best(m.Point(**{**pt.__dict__, "f_ch": 0.0, "alpha_loss": 0.0, "tau_mult": 1.0}))
    Pic0, Pec0 = conducted(base)
    tm, s, seed = 1.0, None, pt.seed
    for _ in range(iters):
        p = m.Point(**{**pt.__dict__, "tau_mult": pt.tau_mult * tm, "seed": seed})
        s = m.best(p)
        done = True
        if seed_MW is not None and pt.f_ch > 0:
            # model's P_seed = seed * f_ch * eta_wave * Palpha; scale to plant P_fus
            scale = m.P_FUS_ARC / base["Pfus"]
            seed_new = seed_MW / (pt.f_ch * pt.eta_wave * s["Palpha"] * scale)
            done &= abs(seed_new - seed) < 1e-3 * max(seed, 1e-3)
            seed = 0.5 * (seed + seed_new)
        if g_i or g_e:
            Pic, Pec = conducted(s)
            tm_new = (Pic / Pic0) ** (-g_i) * (Pec / Pec0) ** (g_e)
            done &= abs(tm_new - tm) < 2e-3
            tm = 0.5 * (tm + tm_new)
        if done:
            break
    p = m.Point(**{**pt.__dict__, "tau_mult": pt.tau_mult * tm, "seed": seed})
    P_fus, r = m.plant(s, base, p)
    extra_ic = 0.0
    if enforce_H and s["H98"] > base["H98"]:
        # IPB98: H_needed ~ W P^-0.31 at fixed W; raise loss power by (H/H0)^(1/0.31) with ICRF
        Ploss = s["P_e"] + s["P_i"] - s["P_br"]
        extra_ic = Ploss * ((s["H98"] / base["H98"]) ** (1 / 0.31) - 1) * P_fus / s["Pfus"]
        arc = lg.arc_reference()
        P_seed = s["P_seed"] * P_fus / s["Pfus"]
        P_heat = 38.6 + P_seed + extra_ic
        elec = m.P_LH / 0.36 + (m.P_IC + extra_ic) / 0.70 + P_seed / p.eta_seed
        r = lg.evaluate(lg.Concept(P_fus=P_fus, P_heat=P_heat, eta_heat=P_heat / elec, R_eq=arc.R_eq,
                                   name="ARC + Gamow channel (H98 held)"))
    out = dict(Q=r["Q_eng"], r=r, s=s, base=base, ratio=s["Pfus"] / base["Pfus"], tm=tm, seed=seed,
               P_fus=P_fus, extra_ic=extra_ic)
    if verbose:
        print(f"   ratio {out['ratio']:.3f}  Ti {s['Ti']:.1f} Te {s['Te']:.1f} (Ti/Te {s['Ti']/s['Te']:.2f})  "
              f"ne {s['ne']:.2e}  tau_i/tau_e x{tm:.2f} of model  seed {seed:.3f} "
              f"({s['P_seed']*P_fus/s['Pfus']:.1f} MW)  H98 need {s['H98']:.2f} vs base {base['H98']:.2f}  "
              f"extra ICRF {extra_ic:.0f} MW  P_bt {s['P_bt']:.0f}  -> Q_eng {out['Q']:.2f}")
    return out


def main():
    arc_q = lg.evaluate(lg.arc_reference())["Q_eng"]
    print(f"ARC V0 Q_eng {arc_q:.2f}, bar {lg.BAR_Q_ENG if hasattr(lg, 'BAR_Q_ENG') else 2.0}")
    print()
    nom = m.POINTS["nominal"]

    print("0. Proposer nominal reproduced (patch with f_p = 1 is identical):")
    r0 = run(nom, verbose=True)
    print()

    print("1. What carries the gain: tail energy barely matters (proposer scan D60 1.245 vs D107 1.248).")
    print("   Bulk-ion-heating limit (E0 = 30 keV, ~2x Ti) at nominal:")
    p = m.Point(**nom.__dict__)
    p.tail, p.E0 = "D", 30.0
    base = m.best(m.Point(**{**p.__dict__, "f_ch": 0.0, "tau_mult": 1.0}))
    s = m.best(p)
    print(f"   ratio {s['Pfus']/base['Pfus']:.3f}, beam-target {s['P_bt']:.1f} MW: the 'Gamow' tail adds"
          f" {(r0['ratio'] - s['Pfus']/base['Pfus'])*100:.1f} points; the rest is the hot-ion mode of"
          " Clarke (1980) / Fisch & Herrmann (1994).")
    print()

    print("2. Single corrections on the proposer's nominal (f_ch 0.5):")
    cases = [
        ("C1 seed fixed 10 MW launched (wave gain ~6)", dict(seed_MW=10.0), {}),
        ("C1 seed fixed 20 MW launched", dict(seed_MW=20.0), {}),
        ("C2 stiffness g_i = g_e = 0.69 (IPB98 exponent per channel)", dict(g_i=0.69, g_e=0.69), {}),
        ("C2 stiff ions g_i 1.0, g_e 0.5", dict(g_i=1.0, g_e=0.5), {}),
        ("C3 alphas keep half their pressure in transit (f_p 0.5)", {}, dict(f_p=0.5)),
        ("C4 f_ch 0.3", {}, dict(f_ch=0.3)),
        ("C4 f_ch 0.1", {}, dict(f_ch=0.1)),
    ]
    for label, kw, ch in cases:
        print(f" {label}")
        run(m.Point(**{**nom.__dict__, **ch}), verbose=True, **kw)
    print()

    print("3. Proposer pessimistic point with the confinement constraint (C5):")
    run(m.POINTS["pessimistic"], verbose=True)
    run(m.POINTS["pessimistic"], enforce_H=True, verbose=True)
    print("   (an operator would switch the channel off: ARC V0 1.84, less any idle second-wave hardware)")
    print()

    print("4. Corrected points (all corrections together):")
    corr = {
        "low": (m.Point(**{**nom.__dict__, "f_ch": 0.1, "eta_wave": 0.7, "eta_seed": 0.5, "C_ie": 1.6,
                           "f_p": 0.7}), dict(seed_MW=10.0, g_i=1.0, g_e=0.5, enforce_H=True)),
        "nominal": (m.Point(**{**nom.__dict__, "f_ch": 0.3, "f_p": 0.5}),
                    dict(seed_MW=10.0, g_i=0.69, g_e=0.69, enforce_H=True)),
        "high": (m.Point(**{**nom.__dict__, "f_ch": 0.5, "eta_wave": 0.9, "C_ie": 1.1, "f_p": 0.3,
                            "alpha_beta_weight": 1.0}), dict(seed_MW=5.0, g_i=0.5, g_e=0.5, enforce_H=True)),
    }
    res = {}
    for k, (pt, kw) in corr.items():
        print(f" {k}: f_ch {pt.f_ch}, f_p {pt.f_p}, seed {kw['seed_MW']} MW, g_i {kw['g_i']}, g_e {kw['g_e']}")
        res[k] = run(pt, verbose=True, **kw)
        print("   " + lg.report(res[k]["r"]).replace("\n", "\n   "))
    print()

    print("5. f_ch needed for the bar (2.0) under the corrected nominal physics:")
    for fch in (0.3, 0.4, 0.5, 0.6, 0.75):
        o = run(m.Point(**{**nom.__dict__, "f_ch": fch, "f_p": 0.5}), seed_MW=10.0, g_i=0.69, g_e=0.69,
                enforce_H=True)
        print(f"   f_ch {fch:.2f}: ratio {o['ratio']:.3f}  Ti/Te {o['s']['Ti']/o['s']['Te']:.2f}  Q_eng {o['Q']:.2f}")
    print()
    s = res["nominal"]["s"]
    P_fus = res["nominal"]["P_fus"]
    print(f"6. Exhaust at the corrected nominal: P_fus {P_fus:.0f} MW vs ARC 525 -> alpha+aux power to the"
          f" edge up {((0.2*P_fus + 38.6)/(0.2*525 + 38.6) - 1)*100:.0f}% at fixed R0 = 3.3 m (not charged).")
    print()
    print(f"SUMMARY corrected Q_eng low {res['low']['Q']:.2f}  nominal {res['nominal']['Q']:.2f}  "
          f"high {res['high']['Q']:.2f}   (proposer 1.75 / 2.07 / 2.43)")


if __name__ == "__main__":
    main()
