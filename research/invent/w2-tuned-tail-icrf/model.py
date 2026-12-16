"""W2 mechanism: tuned-tail ICRF. Re-purpose ARC's ICRF from bulk heating to a minority tail held
inside the fast-ion/ITG resonance window (T_tail ~ 10-20 T_e) in the core, so the fast ions raise the
ITG critical gradient there; the confinement gain is cashed in as lower Ip, higher bootstrap fraction,
less LHCD and less heating on the ARC V0 ledger.

Physics chain (all numbers printed):
  1. Core plasma (rho < rho_s) of ARC V0: T_e, n_e, slowing-down time of the minority tail (Stix 1972 / NRL).
  2. Minority fraction that puts the Stix (1975) tail temperature at the target T_tail/T_e for a given
     absorbed ICRF power; fast-ion stored energy W_f = n_min (3/2) T_tail V_c and ratio x = W_f / W_th,core.
  3. Stabilisation: fractional rise Delta of the core critical gradient R/L_T,crit,
     Delta = Delta_sat * min(1, F(T_tail/T_e) x / x_ref) [calibration invented, anchored on AUG/JET/KSTAR].
  4. Stiff-profile stored-energy gain h = W(Delta) / W(0) at fixed pedestal (R/L_T clamped at threshold).
  5. h -> whole plant through arc_h.solve (Ip, f_bs, LHCD, heating), with the tail ICRF as a heating floor,
     the fast-ion beta added to the beta_N cap and a share of tail power lost on orbits.
Run from the repo root:  .envs/sys/bin/python research/invent/w2-tuned-tail-icrf/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arc_h  # noqa: E402  (puts research/invent/common on the path)
from arc_h import ARC, E, MU0, lg, ph  # noqa: E402


def core_plasma(rho_s, n_peak=1.15, T0=27.0):
    """ARC V0 core: T(rho) = T0 (1 - rho^2) (T0 27 keV, <T> 14 keV, Sorbom 2015) [measured design];
    n(rho) mildly peaked, n0/<n> = n_peak [extrapolated, Angioni 2007 NF 47 1326 low-nu peaking]."""
    rho = np.linspace(0, rho_s, 200)
    w = rho / np.trapezoid(rho, rho)
    Te = np.trapezoid(T0 * (1 - rho ** 2) * w, rho)
    ne = ARC["n_avg"] * n_peak
    V_c = 2 * np.pi ** 2 * ARC["R0"] * ARC["a"] ** 2 * ARC["kappa_a"] * rho_s ** 2
    W_th = 1.5 * (1 + ARC["f_dil"]) * ne * Te * 1e3 * E * V_c
    return dict(Te=Te, ne=ne, V_c=V_c, W_th=W_th)


def tail(P_tail, rho_s, xi_target, A=1.0, Z=1.0):
    """Minority tail. tau_s: Spitzer slowing-down time on electrons, NRL formulary / Stix 1972
    (6.27e8 A Te[eV]^1.5 / (Z^2 n_e[cm^-3] lnL)) [measured physics]. Stix 1975 NF 15 737 Eq. (52):
    T_tail = T_e (1 + xi), xi = <P> tau_s / (3 n_min T_e) [measured physics]."""
    c = core_plasma(rho_s)
    lnL = ph.lnlambda_e(c["ne"], c["Te"])
    tau_s = 6.27e8 * A * (c["Te"] * 1e3) ** 1.5 / (Z ** 2 * c["ne"] * 1e-6 * lnL)
    Pd = P_tail * 1e6 / c["V_c"]
    n_min = Pd * tau_s / (3 * xi_target * c["Te"] * 1e3 * E)
    T_tail = c["Te"] * (1 + xi_target)
    W_f = n_min * 1.5 * T_tail * 1e3 * E * c["V_c"]
    Ec = ph.stix_Ec(c["Te"], A, [(c["ne"] * ARC["f_dil"], ARC["M_ion"], 1.0)], c["ne"])
    return dict(c, tau_s=tau_s, n_min=n_min, f_min=n_min / c["ne"], T_tail=T_tail, W_f=W_f,
                x=W_f / c["W_th"], Ec=Ec, ion_share=float(ph.stix_ion_fraction(T_tail * 1.5, Ec)))


def resonance(ratio, peak=15.0, width=0.7):
    """F(T_tail/T_e): log-normal window centred on peak [invented shape; placement extrapolated from
    the GENE studies of Di Siena et al., NF 58 (2018) 054002 and PoP 26 (2019) 052504, which find the
    fast-ion ITG stabilisation is a wave-particle resonance that fades for very hot (MeV-alpha-like) tails]."""
    return np.exp(-np.log(ratio / peak) ** 2 / (2 * width ** 2))


def h_profile(Delta, rho_s, RLT=5.0, rho_ped=0.92, T_edge_frac=0.3):
    """Stiff core: R/L_T clamped at R/L_T,crit = RLT [extrapolated: ITG threshold ~4-6, Jenko 2001 PoP 8 4096],
    raised to RLT (1 + Delta) for rho < rho_s. Pedestal fixed. Returns W(Delta)/W(0) (flat density)."""
    rho = np.linspace(0, 1, 2001)
    eps_a = ARC["a"] / ARC["R0"]

    def W(D):
        g = RLT * (1 + D * (rho < rho_s))
        lnT = np.zeros_like(rho)
        core = rho <= rho_ped
        # integrate from rho_ped inward: ln T(rho) = int_rho^rho_ped g eps_a drho'
        cum = np.concatenate([[0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(rho))])
        lnT[core] = (cum[rho <= rho_ped][-1] - cum[core]) * eps_a
        T = np.where(core, np.exp(lnT), 1 - (1 - T_edge_frac) * (rho - rho_ped) / (1 - rho_ped))
        return np.trapezoid(T * rho, rho)
    return W(Delta) / W(0.0)


NOMINAL = dict(name="nominal", rho_s=0.40, xi=14.0, Delta_sat=0.5, x_ref=0.5, F_peak=15.0, RLT=5.0,
               f_orbit_loss=0.05, beta_N_max=3.0, P_ctrl=5.0)
PESS = dict(NOMINAL, name="pessimistic", rho_s=0.30, Delta_sat=0.25, x_ref=1.0, F_peak=30.0, f_orbit_loss=0.15,
            beta_N_max=2.8, P_ctrl=13.6)
OPT = dict(NOMINAL, name="optimistic", rho_s=0.45, Delta_sat=1.0, x_ref=0.3, f_orbit_loss=0.02, beta_N_max=3.5)


def run(cs, verbose=True):
    best = None
    rows = []
    for P_tail in np.arange(5.0, 60.01, 2.5):
        t = tail(P_tail, cs["rho_s"], cs["xi"])
        F = resonance(1 + cs["xi"], peak=cs["F_peak"])
        Delta = cs["Delta_sat"] * min(1.0, F * t["x"] / cs["x_ref"])
        h = h_profile(Delta, cs["rho_s"], RLT=cs["RLT"])
        bN_f = lambda Ip, t=t: (2 * MU0 * (t["W_f"] / (1.5 * arc_h.base_point()["V"])) / ARC["B0"] ** 2) * 100 \
            * ARC["a"] * ARC["B0"] / Ip
        sol = arc_h.solve(h, cs["beta_N_max"], P_IC_floor=max(P_tail, cs["P_ctrl"]),
                          alpha_heat_loss=cs["f_orbit_loss"] * P_tail, beta_N_extra=bN_f,
                          name=f"tuned-tail ICRF, {cs['name']}")
        if sol is None:          # tail beta alone pushes beta_N over the cap even at full Ip: infeasible
            continue
        r, d = sol
        rows.append((P_tail, t, F, Delta, h, r, d))
        if best is None or r["Q_eng"] > best[5]["Q_eng"]:
            best = rows[-1]
    if verbose:
        P_tail, t, F, Delta, h, r, d = best
        print(f"\n===== {cs['name']} =====")
        print(f"  core rho<{cs['rho_s']:.2f}: V_c {t['V_c']:.1f} m3, <T_e> {t['Te']:.1f} keV, n_e {t['ne']:.2e}, "
              f"W_th,core {t['W_th']/1e6:.1f} MJ")
        print(f"  H-minority tail: tau_s {t['tau_s']:.2f} s, E_crit {t['Ec']:.0f} keV, T_tail {t['T_tail']:.0f} keV "
              f"(T_tail/T_e {1+cs['xi']:.0f}), resonance factor F {F:.2f}")
        print("  scan  P_tail  f_min   W_f(MJ)  x=W_f/W_th  Delta   h      Ip    f_bs  P_LH  P_IC  Q_eng")
        for (P, tt, FF, DD, hh, rr, dd) in rows[::2]:
            print(f"        {P:5.1f}  {tt['f_min']*100:5.2f}%  {tt['W_f']/1e6:6.2f}   {tt['x']:6.3f}    {DD:5.3f}  "
                  f"{hh:5.3f}  {dd['Ip']:5.2f}  {dd['f_bs']:4.2f}  {dd['P_LH']:4.1f}  {dd['P_IC']:4.1f}  {rr['Q_eng']:5.2f}")
        print(f"  best: P_tail {P_tail:.1f} MW absorbed, minority {t['f_min']*100:.2f}% of n_e, W_f {t['W_f']/1e6:.2f} MJ, "
              f"x {t['x']:.3f}, Delta {Delta:.3f}, h {h:.3f}")
        print(f"        Ip {d['Ip']:.2f} MA (q95 x{d['q95_ratio']:.2f}), beta_N {d['beta_N']:.2f}, f_bs {d['f_bs']:.2f}, "
              f"P_LH {d['P_LH']:.1f} MW, P_IC {d['P_IC']:.1f} MW")
        print("  " + lg.report(r).replace("\n", "\n  "))
    return best


if __name__ == "__main__":
    r0, d0, b = arc_h.check_baseline()
    print(f"ARC V0 through the same solver (h=1): Q_eng {r0['Q_eng']:.2f}; H98 implied {b['H0']:.2f}, "
          f"tau_E {b['W']/1e6/b['P_loss0']:.2f} s, gamma_CD {b['gamma']:.3f} MA/MW")
    print("Control (no mechanism, ARC with only the 5 MW ICRF floor and h = 1):",
          round(arc_h.solve(1.0, 3.0, P_IC_floor=5.0)[0]["Q_eng"], 2))
    print("alpha particles as fast ions (for comparison): E_alpha,mean/T_e ~", round(1200 / 26.0), "-> F",
          round(float(resonance(1200 / 26.0)), 2))
    out = {}
    for cs in (NOMINAL, PESS, OPT):
        out[cs["name"]] = float(run(cs)[5]["Q_eng"])
    print("\nSensitivity (one input changed from nominal, P_tail re-optimised):")
    for k, v in [("Delta_sat", 0.25), ("Delta_sat", 0.1), ("x_ref", 1.0), ("F_peak", 30.0), ("F_peak", 60.0),
                 ("rho_s", 0.3), ("RLT", 4.0), ("P_ctrl", 13.6), ("beta_N_max", 2.8), ("f_orbit_loss", 0.3)]:
        bb = run(dict(NOMINAL, **{k: v}, name="s"), verbose=False)
        print(f"  {k:12s} = {v:6.2f}: Q_eng {bb[5]['Q_eng']:.2f}, h {bb[4]:.3f}, P_tail {bb[0]:.1f} MW")
    # the h that sets the bar, and the Delta_sat that reaches it
    lo, hi = 1.0, 1.3
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        q = arc_h.solve(mid, 3.0, P_IC_floor=5.0)[0]["Q_eng"]
        lo, hi = (lo, mid) if q > lg.BAR_Q_ENG else (mid, hi)
    print(f"  confinement multiplier that reaches Q_eng {lg.BAR_Q_ENG} with only the 5 MW floor: h = {hi:.3f}")
    lo, hi = 0.0, 5.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        q = run(dict(NOMINAL, Delta_sat=mid, name="t"), verbose=False)[5]["Q_eng"]
        lo, hi = (lo, mid) if q > lg.BAR_Q_ENG else (mid, hi)
    print(f"  Delta_sat the nominal would need to reach the bar (other inputs nominal): {hi:.3f}")
    lo, hi = 0.0, 5.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        q = run(dict(OPT, Delta_sat=mid, name="t"), verbose=False)[5]["Q_eng"]
        lo, hi = (lo, mid) if q > lg.BAR_Q_ENG else (mid, hi)
    print(f"  Delta_sat that drops the optimistic point to the bar: {hi:.3f}")
    print("\nSummary Q_eng:", {k: round(v, 2) for k, v in out.items()})
