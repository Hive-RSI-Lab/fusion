"""Refutation of w2-tuned-tail-icrf (wall W2, round r1). Imports the proposer's model.py and arc_h.py,
changes nothing in them, and recomputes Q_eng with the corrections listed in critique.md.

Part A: a corrected whole-plant solver, solve_cd, shared by every W2 mechanism that cashes a confinement
multiplier h through arc_h.solve. It differs from arc_h.solve in three places, each from the ARC paper
(Sorbom et al. 2015, Fus. Eng. Des. 100, 378, arXiv:1409.3540):
  1. ARC's 13.6 MW of ICRF is fast-wave current drive (50 MHz, below every fundamental and second-harmonic
     ion resonance) that drives 1.1 MA on axis; LHCD's 25 MW drives 1.77 MA (Sec. 3.3) [measured design].
     arc_h.solve books all 2.886 MA of non-bootstrap current on LHCD (gamma 0.115 MA/MW) and treats the
     13.6 MW ICRF as bulk heating that better confinement can remove. solve_cd keeps both CD systems:
     gamma_LH = 1.77/25 = 0.0708 MA/MW, gamma_FW = 1.1/13.6 = 0.0809 MA/MW.
  2. Heating is not a separate load: "any power needed to heat the plasma will always be injected using the
     current drive system" (Sorbom 2015 Sec. 3.3). The CD power counts as heating; only a shortfall is
     topped up with bulk ICRF (wall-plug 0.70). Surplus heating earns no credit (P_fus is held fixed).
  3. The beta limit. ARC sits "at the Troyon limit", written as beta_N <= 4 l_i with l_i = 0.67
     (Table 1), i.e. beta_N,max = 2.68, not the 3.0 used by the proposers [measured design].
Part B: the tuned-tail corrections (absorption share, ion drag, fuel dilution, FWCD kept) on top of solve_cd.

Run from the repo root:  .envs/sys/bin/python research/invent/w2-tuned-tail-icrf/refute.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arc_h  # noqa: E402
import model as tt  # noqa: E402
from arc_h import ARC, MU0, lg, ph  # noqa: E402

GAMMA_LH = 1.77 / 25.0      # MA/MW absorbed [measured design] Sorbom 2015 Sec. 3.3
GAMMA_FW = 1.10 / 13.6      # MA/MW absorbed [measured design] Sorbom 2015 Sec. 3.3
I_AX0 = 1.10                # MA on-axis current that only the fast wave can drive [measured design]
LI = 0.67                   # internal inductance [measured design] Sorbom 2015 Table 1
BETA_TROYON = 4 * LI        # beta_N,max = 4 l_i [measured design] Sorbom 2015 Sec. 2 (Troyon form)
ETA_LH, ETA_IC = ARC["eta_LH"], ARC["eta_IC"]   # [extrapolated] as in arc_h


def solve_cd(h, beta_N_max=BETA_TROYON, P_extra=0.0, alpha_heat_loss=0.0, beta_N_extra=lambda Ip: 0.0,
             P_fus_scale=1.0, axis="prop", name="", p=ARC, n_ip=400, ret_all=False):
    """h: confinement multiplier on IPB98 relative to ARC's own H.
    P_extra: MW absorbed from the mechanism's own launcher (wall-plug eta_IC); it heats the plasma but drives
    no current. alpha_heat_loss: MW of alpha (or wave) power that leaves without heating the confined plasma.
    axis: 'prop' -> on-axis FW current scales with the non-bootstrap current [extrapolated, nominal];
          'fixed' -> the 1.1 MA on axis stays (bootstrap current is off axis), so the bootstrap gain only
          replaces LHCD, which costs 39 MW_e per MA against 18 for the fast wave [extrapolated, optimistic]."""
    b = arc_h.base_point(p)
    P_alpha = b["P_alpha"] * P_fus_scale
    best, rows = None, []
    for Ip in np.linspace(1.10 * p["Ip0"], 0.55 * p["Ip0"], n_ip):   # may raise Ip to fit fast-ion beta
        bN = b["beta_N0"] * p["Ip0"] / Ip + beta_N_extra(Ip)
        if bN > beta_N_max + 1e-9:
            continue
        I_bs = min(Ip, b["I_bs0"] * p["Ip0"] / Ip)
        I_cd = Ip - I_bs
        I_ax = I_cd * I_AX0 / (p["Ip0"] - b["I_bs0"]) if axis == "prop" else min(I_AX0, I_cd)
        P_LH = (I_cd - I_ax) / GAMMA_LH
        P_FW = I_ax / GAMMA_FW
        C = ph.tau_ipb98(Ip, p["B0"], 1.0, p["n_avg"] / 1e19, p["M_ion"], p["R0"], p["a"], p["kappa_a"])
        P_need = (b["W"] / 1e6 / (h * b["H0"] * C)) ** (1 / 0.31)
        P_have = P_LH + P_FW + P_extra + P_alpha - alpha_heat_loss - b["P_rad"]
        P_add = max(0.0, P_need - P_have)
        P_rf = P_FW + P_extra + P_add
        P_heat = P_LH + P_rf
        el = P_LH / ETA_LH + P_rf / ETA_IC
        c = lg.Concept(P_fus=p["P_fus"] * P_fus_scale, P_heat=P_heat, eta_heat=P_heat / el, name=name)
        r = lg.evaluate(c)
        d = dict(Ip=Ip, beta_N=bN, f_bs=I_bs / Ip, P_LH=P_LH, P_FW=P_FW, P_extra=P_extra, P_add=P_add,
                 P_need=P_need, surplus=max(0.0, P_have - P_need))
        rows.append((r, d))
        if best is None or r["Q_eng"] > best[0]["Q_eng"] + 1e-12:
            best = (r, d)
    return (best, rows) if ret_all else best


def h_table(bm_list=(2.59, BETA_TROYON, 2.8, 3.0), h_list=(1.0, 1.024, 1.05, 1.1, 1.2, 1.5, 3.0)):
    print("Corrected solver: Q_eng(h) with no mechanism power (ceiling of any pure confinement gain)")
    print("  h      " + "  ".join(f"bN<={bm:4.2f}" for bm in bm_list) + "   | arc_h.solve(bN<=3.0, 5 MW floor)")
    for h in h_list:
        qs = [solve_cd(h, bm)[0]["Q_eng"] for bm in bm_list]
        qo = arc_h.solve(h, 3.0, P_IC_floor=5.0)[0]["Q_eng"]
        print(f"  {h:5.3f}  " + "  ".join(f"{q:8.3f}" for q in qs) + f"   | {qo:6.3f}")
    for axis in ("prop", "fixed"):
        r, d = solve_cd(3.0, BETA_TROYON, axis=axis)
        print(f"  ceiling h=3, bN<=2.68, on-axis {axis}: Q_eng {r['Q_eng']:.3f}, Ip {d['Ip']:.2f}, "
              f"P_LH {d['P_LH']:.1f}, P_FW {d['P_FW']:.1f}, P_add {d['P_add']:.1f}")
    for bm in (2.8, 3.0):
        lo, hi = 1.0, 3.0
        if solve_cd(hi, bm)[0]["Q_eng"] < lg.BAR_Q_ENG:
            print(f"  bN<={bm}: no h reaches Q_eng {lg.BAR_Q_ENG}")
            continue
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            lo, hi = (lo, mid) if solve_cd(mid, bm)[0]["Q_eng"] > lg.BAR_Q_ENG else (mid, hi)
        print(f"  bN<={bm}: h that reaches the bar under solve_cd = {hi:.3f} (arc_h.solve said 1.024)")


# ---------------- Part B: tuned tail -----------------
NOM = dict(tt.NOMINAL, name="refuted nominal", beta_N_max=BETA_TROYON, f_H=0.7, dil=1.0, axis="prop")
PES = dict(tt.PESS, name="refuted pessimistic", beta_N_max=2.59, f_H=0.4, dil=1.0, axis="prop")
OPTI = dict(tt.OPT, name="refuted optimistic", beta_N_max=2.8, f_H=0.9, dil=0.5, axis="fixed")


def run_ref(cs, verbose=True, P_list=np.arange(2.5, 60.01, 2.5)):
    """Tail power P_tail is extra to ARC's FWCD (the 50 MHz fast wave is placed below every ion resonance to
    drive current, so it cannot also feed a minority) [measured design, Sorbom 2015 Sec. 3.3].
    f_H: share of P_tail the H minority absorbs at 2 omega_D = omega_H overlap; the rest goes to D second
    harmonic, alphas and electrons [invented range 0.4-0.9]. Ion drag shortens the tail energy time by
    1/(1 + (E_c/E)^1.5) (Stix 1972) [measured physics]. Fuel dilution: n_DT falls by the minority density at
    fixed n_e, P_fus x (1 - dil f_min / f_dil)^2 [extrapolated; dil 1 = full, 0.5 = half]."""
    best, rows = None, []
    for P_tail in P_list:
        if P_tail <= 0:
            Delta, h, x, f_min, W_f, drag = 0.0, 1.0, 0.0, 0.0, 0.0, 1.0
        else:
            t = tt.tail(cs["f_H"] * P_tail, cs["rho_s"], cs["xi"])
            drag = 1.0 / (1.0 + (t["Ec"] / (1.5 * t["T_tail"])) ** 1.5)
            W_f = t["W_f"] * drag
            x, f_min = t["x"] * drag, t["f_min"]
            F = tt.resonance(1 + cs["xi"], peak=cs["F_peak"])
            Delta = cs["Delta_sat"] * min(1.0, F * x / cs["x_ref"])
            h = tt.h_profile(Delta, cs["rho_s"], RLT=cs["RLT"])
        V = arc_h.base_point()["V"]
        bN_f = lambda Ip, W_f=W_f: (2 * MU0 * (W_f / (1.5 * V)) / ARC["B0"] ** 2) * 100 * ARC["a"] * ARC["B0"] / Ip
        dil = (1 - cs["dil"] * f_min / ARC["f_dil"]) ** 2
        sol = solve_cd(h, cs["beta_N_max"], P_extra=P_tail, alpha_heat_loss=cs["f_orbit_loss"] * P_tail,
                       beta_N_extra=bN_f, P_fus_scale=dil, axis=cs["axis"], name=cs["name"])
        if sol is None:
            continue
        r, d = sol
        rows.append((P_tail, f_min, W_f, x, Delta, h, dil, drag, r, d))
        if best is None or r["Q_eng"] > best[8]["Q_eng"]:
            best = rows[-1]
    if verbose:
        print(f"\n===== {cs['name']} (f_H {cs['f_H']}, bN<= {cs['beta_N_max']:.2f}, dilution x{cs['dil']}, "
              f"on-axis {cs['axis']}) =====")
        print("  P_tail  f_min   W_f(MJ) drag  x      Delta  h      P_fus  Ip    bN    P_LH  P_FW  P_add  Q_eng")
        for (P, fm, W, x, D, h, dl, dr, r, d) in rows[::2]:
            print(f"  {P:5.1f}  {fm*100:5.2f}%  {W/1e6:5.2f}  {dr:4.2f}  {x:5.3f}  {D:5.3f}  {h:5.3f}  "
                  f"{ARC['P_fus']*dl:5.0f}  {d['Ip']:4.2f}  {d['beta_N']:4.2f}  {d['P_LH']:4.1f}  {d['P_FW']:4.1f}  "
                  f"{d['P_add']:4.1f}  {r['Q_eng']:5.3f}")
        P, fm, W, x, D, h, dl, dr, r, d = best
        print(f"  best with the tail on: P_tail {P:.1f} MW -> Q_eng {r['Q_eng']:.3f} (h {h:.3f}, Ip {d['Ip']:.2f}, "
              f"bN {d['beta_N']:.2f}); ARC alone at the same cap: "
              f"{solve_cd(1.0, cs['beta_N_max'], axis=cs['axis'])[0]['Q_eng']:.3f}")
    return best


def needed_delta(cs):
    lo, hi = 0.0, 20.0
    if run_ref(dict(cs, Delta_sat=hi, x_ref=1e-6), verbose=False)[8]["Q_eng"] < lg.BAR_Q_ENG:
        return None
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        q = run_ref(dict(cs, Delta_sat=mid), verbose=False)[8]["Q_eng"]
        lo, hi = (lo, mid) if q > lg.BAR_Q_ENG else (mid, hi)
    return hi


if __name__ == "__main__":
    r0, d0 = solve_cd(1.0, 99.0)
    print(f"solve_cd at h=1, no extra power: Q_eng {r0['Q_eng']:.3f} (ledger ARC V0 "
          f"{lg.evaluate(lg.arc_reference())['Q_eng']:.3f}); P_LH {d0['P_LH']:.1f} MW, P_FW {d0['P_FW']:.1f} MW, "
          f"P_add {d0['P_add']:.1f} MW, Ip {d0['Ip']:.2f}")
    print(f"Troyon cap 4 l_i = {BETA_TROYON:.2f}; ARC beta_N 2.59 -> Ip room {100*(1-2.59/BETA_TROYON):.1f}%")
    h_table()

    print("\nProposer's nominal, only the solver corrected (FWCD kept, bN<=2.68), tail physics unchanged:")
    only = dict(NOM, f_H=1.0, dil=0.0, name="solver-only")
    b = run_ref(dict(only), verbose=False)
    print(f"  Q_eng {b[8]['Q_eng']:.3f} at P_tail {b[0]:.1f} (proposer 1.90)")

    print("\nStep-by-step from the proposer's nominal (each line adds one correction):")
    steps = [
        ("proposer (arc_h.solve, bN<=3.0)", None),
        ("+ FWCD kept, tail extra, ion drag, bN<=3", dict(NOM, beta_N_max=3.0, f_H=1.0, dil=0.0)),
        ("+ Troyon cap bN<=2.68", dict(NOM, f_H=1.0, dil=0.0)),
        ("+ f_H 0.7 absorption share", dict(NOM, dil=0.0)),
        ("+ fuel dilution", dict(NOM)),
    ]
    q_prop = tt.run(tt.NOMINAL, verbose=False)[5]["Q_eng"]
    for lab, cs in steps:
        if cs is None:
            print(f"  {lab:38s} Q_eng {q_prop:.3f}  (P_tail 10 MW)")
            continue
        q_best = run_ref(cs, verbose=False)[8]["Q_eng"]
        q_10 = run_ref(cs, verbose=False, P_list=[10.0])[8]["Q_eng"]
        print(f"  {lab:38s} Q_eng {q_best:.3f} (P_tail re-optimised), {q_10:.3f} at P_tail 10 MW")

    out = {}
    for cs in (NOM, PES, OPTI):
        bb = run_ref(cs)
        out[cs["name"]] = bb[8]["Q_eng"]
    print("\nControl: ARC under solve_cd with no tail at the same caps:",
          {c["name"]: round(solve_cd(1.0, c["beta_N_max"], axis=c["axis"])[0]["Q_eng"], 3) for c in (NOM, PES, OPTI)})

    print("\nResonance placement: alphas (E/T_e ~ 46) get F =", round(float(tt.resonance(46.0)), 2),
          "in the proposer's window; the JET D-3He anchor (Mazzi 2022) used MeV 3He at E/T_e >> 15.")
    for cs in (NOM, OPTI):
        nd = needed_delta(cs)
        print(f"  Delta_sat needed for the bar ({cs['name']}):", "none reaches it" if nd is None else f"{nd:.2f}")
    print("\nSummary corrected Q_eng:", {k: round(v, 3) for k, v in out.items()})
