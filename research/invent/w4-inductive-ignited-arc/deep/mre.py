"""Modified Rutherford equation (MRE) for the q = 3/2 and q = 2 neoclassical tearing modes of the inductive ARC,
on the flat-top profiles from transport.py, and the time-averaged ECCD power that keeps them in check.

Equation (Nelson, La Haye, Austin, Welander, Kolemen, Fusion Eng. Des. (2019), OSTI 1511826, Eqs. 1-2;
form of La Haye, Phys. Plasmas 13, 055501 (2006)):

  1.22 (tau_R / r) dw/dt = Delta' r + eps^0.5 (L_q / L_p) beta_theta [ r w / (w^2 + w_d^2) - r w_pol^2 / w^3
                           - (8 q r delta_EC / (pi w^2)) eta j_EC / j_BS ]
  eta = eta0 / (1 + 2 delta_EC^2 / w^2) * exp(-(5 dR / (3 delta_EC))^2),  eta0 = 0.4 (no modulation)

  terms: classical (Delta' r), bootstrap (r w / (w^2 + w_d^2)), polarisation (w_pol), ECCD (j_EC / j_BS);
  delta_EC is the FWHM of j_EC and dR the ECCD-island misalignment; tau_R = mu0 r^2 / eta_neo.

Consistency check (only published case with all inputs but the geometry given): DIII-D 149388 q = 3/2,
w_sat ~ 8 cm without ECCD and ~ 6 cm with j_EC/j_BS = 0.72; 1.5 predicted for full suppression; misalignment
dR/delta = 0.3 raises the needed ratio to ~130 %. Delta' r, L_p, beta_theta vs w are taken from the paper.
The geometric group K = eps^0.5 L_q r is not given and is fitted to w_sat = 8 cm, then delta_EC is fitted to
w_sat = 6 cm at 0.72; the full-suppression ratio and the misalignment factor are then predictions.

ARC inputs (all from the transport flat-top profile except those tagged):
  Delta' r = -m          [extrapolated; La Haye 2006 uses Delta' r ~ -m; DIII-D fit above gives -1.3 m]
  w_d                    [extrapolated, 1.5 cm nominal, scanned 0.5-3 cm]
  w_pol = eps^0.5 rho_theta_i [extrapolated scaling of the polarisation threshold, Wilson et al., Phys. Plasmas
                          3, 248 (1996); scanned x0.5 - x2]
  w_lock = f_lock a      [invented 0.05, scanned 0.03-0.10; ARC has no NBI torque so rotation is low]
  ECCD width, I/P        eccd.py (reduced, not TORBEAM-class)
  confinement loss of a saturated island: dW/W ~ 4 r_s^2 w / a^3 (Chang & Callen, Nucl. Fusion 30, 219 (1990),
                          belt model as quoted by La Haye 2006) [extrapolated]
"""
import json
import os
import sys

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import eccd  # noqa: E402

MU0 = 4e-7 * np.pi
KEV = 1.602176634e-16
WGRID = np.geomspace(2e-4, 0.4, 3000)


# ------------------------------------------------------------------ MRE core
def eta_eff(w, delta, mis=0.0, eta0=0.4):
    return eta0 / (1 + 2 * delta ** 2 / w ** 2) * np.exp(-(5 * mis / 3) ** 2)


def rhs(w, c, ratio=0.0):
    """Right-hand side of the MRE (dimensionless). c: dict with Dr(w), Kb(w), wd, wpol, q, delta, mis."""
    Kb = c["Kb"](w)
    return c["Dr"](w) + Kb * (w / (w ** 2 + c["wd"] ** 2) - c["wpol"] ** 2 / w ** 3
                              - 8 * c["q"] * c["delta"] / (np.pi * w ** 2) * eta_eff(w, c["delta"], c["mis"]) * ratio)


def roots(c, ratio=0.0):
    """(w_marg, w_sat): first unstable root and the first stable root above it (where a seeded island
    saturates); w_sat 0 if the island always shrinks."""
    f = rhs(WGRID, c, ratio)
    s = np.sign(f)
    up = np.where((s[:-1] < 0) & (s[1:] > 0))[0]
    dn = np.where((s[:-1] > 0) & (s[1:] < 0))[0]
    if s[0] > 0:
        w_marg, i0 = WGRID[0], 0
    elif len(up):
        w_marg = brentq(lambda w: rhs(w, c, ratio), WGRID[up[0]], WGRID[up[0] + 1])
        i0 = up[0]
    else:
        return None, 0.0
    dn = dn[dn >= i0]
    if len(dn) == 0:
        return w_marg, WGRID[-1]
    w_sat = brentq(lambda w: rhs(w, c, ratio), WGRID[dn[0]], WGRID[dn[0] + 1])
    return w_marg, w_sat


def ratio_full(c, hi=20.0):
    """Smallest j_EC/j_BS with no growing window at any w (complete suppression)."""
    if roots(c, 0.0)[1] == 0.0:
        return 0.0
    if roots(c, hi)[1] > 0:
        return np.inf
    lo = 0.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if roots(c, mid)[1] > 0 else (lo, mid)
    return hi


def ratio_hold(c, w_lock):
    """Smallest j_EC/j_BS that keeps the saturated width below w_lock."""
    if roots(c, 0.0)[1] < w_lock:
        return 0.0
    lo, hi = 0.0, 20.0
    if roots(c, hi)[1] >= w_lock:
        return np.inf
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if roots(c, mid)[1] >= w_lock else (lo, mid)
    return hi


def evolve(c, tau_R, r, w0, ratio, t_end, w_stop=None, direction=0):
    """Integrate 1.22 (tau_R/r) dw/dt = RHS from w0; stop when w crosses w_stop."""
    def f(t, y):
        return [r / (1.22 * tau_R) * rhs(max(y[0], 1e-4), c, ratio)]
    ev = None
    if w_stop is not None:
        def ev(t, y):
            return y[0] - w_stop
        ev.terminal = True
        ev.direction = direction
    sol = solve_ivp(f, (0, t_end), [w0], events=ev, max_step=t_end / 200, rtol=1e-6)
    if w_stop is not None and len(sol.t_events[0]):
        return float(sol.t_events[0][0]), sol
    return None, sol


# ------------------------------------------------------------------ DIII-D 149388 consistency check
def diiid_case(K, delta, wd=0.01, wpol=0.005, mis=0.0):
    # paper: Delta'r -3.85 (w=0) -> -2.25 (w=10 cm), L_p 0.28 -> 0.32, beta_theta 1.0 -> 0.9, all linear
    # trends held fixed outside the paper range 0-10 cm
    return dict(Dr=lambda w: -3.85 + 16.0 * np.minimum(w, 0.1),
                Kb=lambda w: K * (1.0 - 1.0 * np.minimum(w, 0.1)) / (0.28 + 0.4 * np.minimum(w, 0.1)),
                wd=wd, wpol=wpol, q=1.5, delta=delta, mis=mis)


def diiid_check(wd=0.01, wpol=0.005):
    K = brentq(lambda K: roots(diiid_case(K, 0.03, wd, wpol))[1] - 0.08, 0.02, 0.3)
    d = brentq(lambda d: roots(diiid_case(K, d, wd, wpol), 0.72)[1] - 0.06, 0.004, 0.03)
    rf = ratio_full(diiid_case(K, d, wd, wpol))
    rf_mis = ratio_full(diiid_case(K, d, wd, wpol, mis=0.3))
    return dict(wd=wd, wpol=wpol, K=K, delta_fit=d, ratio_full=rf, ratio_full_mis03=rf_mis, mis_factor=rf_mis / rf)


# ------------------------------------------------------------------ ARC local parameters
def local(prof, qs, m):
    r, q = prof["r"], prof["q"]
    a, R0, kap, B0 = float(prof["a"]), float(prof["R0"]), float(prof["kappa"]), float(prof["B0"])
    idx = np.where((q[:-1] < qs) & (q[1:] >= qs))[0]
    if len(idx) == 0 or q[0] >= qs:
        return None
    i = idx[0]
    rho = r[i] + (qs - q[i]) * (r[i + 1] - r[i]) / (q[i + 1] - q[i])
    p = prof["ntot"] * prof["T"] * KEV
    dq = np.gradient(q, r) / a
    dp = np.gradient(p, r) / a
    at = lambda y: float(np.interp(rho, r, y))  # noqa: E731
    rs = a * rho
    Lq = qs / at(dq)
    Lp = -at(p) / at(dp)
    I = float(np.interp(rho, prof["rf"], prof["I_f"]))
    perim = 2 * np.pi * rs * np.sqrt((1 + kap ** 2) / 2)
    Bth = MU0 * I / perim
    beta_th = 2 * MU0 * at(p) / Bth ** 2
    eps = rs / R0
    T = at(prof["T"])
    rho_thi = 1.02e-4 * np.sqrt(2.5 * T * 1e3) / Bth          # D-T mix, mu 2.5, T_i = T_e
    return dict(qs=qs, m=m, rho=rho, r=rs, eps=eps, Lq=Lq, Lp=Lp, beta_th=beta_th, Bth=Bth, T=T,
                n19=at(prof["ne"]) / 1e19, jbs=at(prof["jbs"]), j=at(prof["j"]), eta=at(prof["eta"]),
                tau_R=MU0 * rs ** 2 / at(prof["eta"]), rho_thi=rho_thi, wpol0=np.sqrt(eps) * rho_thi,
                Kb=np.sqrt(eps) * Lq / Lp * beta_th * rs, a=a, R0=R0, kappa=kap)


NOM = dict(dprime_fac=1.0, wd=0.015, wpol_fac=1.0, f_lock=0.05, zeta=0.20, w_m=0.05, delta_abs=0.02,
           theta=20.0, mis=0.15, w_det=0.02, on_margin=1.3, nu_h=1.0, eta0=0.4, cal=1.39, t_hold=30.0)
# t_hold: ECCD kept on 30 s after the island is below threshold [invented]
# cal: this MRE reproduction needs j_EC/j_BS = 1.08 for full suppression of DIII-D 149388 where the paper
#      predicts 1.5 (spread 0.88-1.19 over w_d, w_pol); all ARC ECCD powers are multiplied by 1.5/1.08 = 1.39
#      [calibrated on one discharge; scanned 1.0-1.7]
# mis 0.15: real-time ECE alignment as in Nelson 2019 (misalignments ~1 cm matter) [invented 0.15 of FWHM]
# w_det 2 cm: island detection by ECE before ECCD turns on [invented]
# on_margin: on-demand power = 1.3 x the full-suppression power [invented]
# nu_h: NTM triggers per hour per surface outside the sawtooth window (ELMs, error fields, other seeds)
#       [invented; scanned 0.25-4]


def surface_control(L, o):
    """Island physics and ECCD powers at one rational surface."""
    nm = eccd.nominal(w_m=o["w_m"], delta_abs=o["delta_abs"], theta_deg=o["theta"])
    delta = nm["delta"]
    c = dict(Dr=lambda w: -o["dprime_fac"] * L["m"] + 0 * w, Kb=lambda w: L["Kb"] + 0 * w,
             wd=o["wd"], wpol=o["wpol_fac"] * L["wpol0"], q=L["qs"], delta=delta, mis=o["mis"])
    w_lock = o["f_lock"] * L["a"]
    w_marg0, w_sat0 = roots(c, 0.0)
    IperP = eccd.I_per_P(o["zeta"], L["R0"], L["n19"], L["T"])            # A/W
    jEC_per_MW = eccd.j_peak(IperP * 1e6, L["kappa"], L["r"], delta)       # A/m^2 per MW
    ratio_per_MW = jEC_per_MW / L["jbs"] / o["cal"]   # effective, after the DIII-D calibration
    rf = ratio_full(c)
    rh = ratio_hold(c, w_lock)
    P_full = rf / ratio_per_MW
    P_hold = rh / ratio_per_MW
    out = dict(L, j_bs_over_j=L["jbs"] / L["j"], delta=delta, w_lock=w_lock, w_marg0=w_marg0, w_sat0=w_sat0, IperP_kA_MW=IperP * 1e3,
               jEC_per_MW=jEC_per_MW, ratio_per_MW=ratio_per_MW, ratio_full=rf, ratio_hold=rh, P_full=P_full,
               P_hold=P_hold, dWW_sat=4 * L["r"] ** 2 * w_sat0 / L["a"] ** 3)
    out.pop("Kb_fn", None)
    # time scales: growth from 1.5 w_marg to w_det and to w_lock without ECCD; on-demand removal time
    tR, r = L["tau_R"], L["r"]
    if w_sat0 > 0 and w_marg0 is not None:
        w_start = max(1.5 * w_marg0, 2e-3)
        t_det, _ = evolve(c, tR, r, w_start, 0.0, 20 * tR, w_stop=min(o["w_det"], 0.95 * w_sat0), direction=1)
        t_lock = None
        if w_sat0 > w_lock:
            t_lock, _ = evolve(c, tR, r, w_start, 0.0, 20 * tR, w_stop=w_lock, direction=1)
        # ECCD turns on when the island is seen: at w_det, or at once if the seed already exceeds 1.2 w_marg
        w_on = min(max(o["w_det"], 1.2 * w_marg0), 0.95 * w_sat0)
        P_on = o["on_margin"] * P_full if np.isfinite(P_full) else np.inf
        t_on = None
        if np.isfinite(P_on):
            # ECCD on until the island is below 0.8 of its own threshold (it then decays without help),
            # plus a fixed hold time
            t_sh, _ = evolve(c, tR, r, w_on, P_on * ratio_per_MW, 20 * tR, w_stop=0.8 * w_marg0, direction=-1)
            t_on = (t_sh if t_sh is not None else 20 * tR) + o["t_hold"]
        out.update(t_grow_to_det=t_det, t_grow_to_lock=t_lock, P_on=P_on, t_on=t_on, w_start=w_start)
    else:
        out.update(t_grow_to_det=None, t_grow_to_lock=None, P_on=0.0, t_on=0.0, w_start=None)
    return out


def control_power(prof, o=None, crash_window=0.0, t_flat=5400.0):
    """Time-averaged absorbed ECCD power (MW) for three strategies, summed over q = 3/2 and q = 2.
    crash_window: seconds of flat-top with sawtooth crashes (pre-emptive full suppression on during it)."""
    o = dict(NOM, **(o or {}))
    res = {}
    for qs, m in ((1.5, 3), (2.0, 2)):
        L = local(prof, qs, m)
        if L is None:
            res[f"q{qs}"] = None
            continue
        res[f"q{qs}"] = surface_control(L, o)
    cont_full = cont_hold = ondemand = installed = 0.0
    for k, s in res.items():
        if s is None or s["w_sat0"] == 0:
            continue
        cont_full += s["P_full"]
        cont_hold += s["P_hold"]
        t_on = s["t_on"] if s["t_on"] is not None else t_flat
        n_trig = o["nu_h"] * t_flat / 3600
        on_time = min(crash_window + n_trig * t_on, t_flat)
        ondemand += (s["P_full"] * crash_window + s["P_on"] * n_trig * t_on) / t_flat if np.isfinite(s["P_on"]) \
            else np.inf
        s["on_time"] = on_time
        installed = max(installed, s["P_on"])
    return dict(surfaces=res, P_cont_full=cont_full, P_cont_hold=cont_hold, P_ondemand=ondemand,
                P_installed=installed, opts=o)


def load(path):
    d = np.load(path)
    return {k: d[k] for k in d.files}


def _clean(x):
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items() if not callable(v)}
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, np.ndarray):
        return x.tolist()
    return x


if __name__ == "__main__":
    out = {}
    print("DIII-D 149388 q=3/2 consistency check (K and delta_EC fitted, ratio_full and misalignment predicted):")
    chk = []
    for wd in (0.005, 0.01, 0.02):
        for wpol in (0.003, 0.005, 0.01):
            d = diiid_check(wd, wpol)
            chk.append(d)
            print(f"  w_d {wd*100:.1f} cm  w_pol {wpol*100:.1f} cm: K {d['K']:.4f} m^2, delta_EC fit "
                  f"{d['delta_fit']*100:.2f} cm, ratio for full suppression {d['ratio_full']:.2f} (paper 1.5), "
                  f"with dR/delta 0.3: x{d['mis_factor']:.2f} (paper ~1.3)")
    out["diiid_check"] = chk

    scan = json.load(open(os.path.join(HERE, "out", "scan.json")))
    byname = {r["name"]: r for r in scan}

    def window(r):
        c = r.get("crash_t_flat") or []
        return (c[-1] - r["t_access_end"] + 10.0) if c else 0.0

    nomr = byname["nominal"]
    prof = load(os.path.join(HERE, "out", "scan_nominal_final.npz"))
    # sawtooth window: worst case over the plausible-transport runs (stiff_2 has crashes to 400 s)
    cw = max(window(r) for r in scan if r["t_flat"])
    base = control_power(prof, crash_window=cw, t_flat=nomr["t_flat"])
    print(f"\nNominal flat-top profile, crash window {cw:.0f} s (max over scan), flat-top {nomr['t_flat']:.0f} s")
    for k, s in base["surfaces"].items():
        if s is None:
            print(f"  {k}: no surface")
            continue
        print(f"  {k}: rho {s['rho']:.3f} r {s['r']*100:.1f} cm eps {s['eps']:.3f} L_q {s['Lq']:.3f} L_p {s['Lp']:.3f} "
              f"beta_th {s['beta_th']:.2f} T {s['T']:.1f} keV n19 {s['n19']:.1f} j_bs {s['jbs']/1e3:.0f} kA/m2 "
              f"tau_R {s['tau_R']:.0f} s w_pol {s['wpol0']*100:.2f} cm j_bs/j {s['j_bs_over_j']:.2f} K_b {s['Kb']:.3f} m")
        print(f"      w_marg {s['w_marg0']*100 if s['w_marg0'] else 0:.2f} cm  w_sat {s['w_sat0']*100:.1f} cm  "
              f"w_lock {s['w_lock']*100:.1f} cm  dW/W(sat) {s['dWW_sat']*100:.2f} %  delta_EC {s['delta']*100:.2f} cm  "
              f"I/P {s['IperP_kA_MW']:.1f} kA/MW  j_EC/j_BS per MW {s['ratio_per_MW']:.3f}")
        print(f"      ratio full {s['ratio_full']:.2f} -> P_full {s['P_full']:.2f} MW; hold<lock ratio "
              f"{s['ratio_hold']:.2f} -> {s['P_hold']:.2f} MW; growth to 2 cm {s['t_grow_to_det']}, to lock "
              f"{s['t_grow_to_lock']} s; on-demand {s['P_on']:.2f} MW for {s['t_on']} s")
    print(f"  time-averaged ECCD: continuous full suppression {base['P_cont_full']:.2f} MW, continuous hold "
          f"{base['P_cont_hold']:.2f} MW, on-demand {base['P_ondemand']:.2f} MW (installed {base['P_installed']:.2f} MW)")
    out["nominal"] = base

    print("\nOne-at-a-time sensitivity on the nominal profile (on-demand / continuous-full MW):")
    sens = {}
    for k, vals in [("dprime_fac", [0.5, 1.5, 2.0]), ("wd", [0.005, 0.03]), ("wpol_fac", [0.5, 2.0]),
                    ("f_lock", [0.03, 0.10]), ("zeta", [0.10, 0.15, 0.30]), ("delta_abs", [0.01, 0.03]),
                    ("w_m", [0.03, 0.08]), ("mis", [0.0, 0.3, 0.5]), ("nu_h", [0.25, 4.0]), ("on_margin", [1.0, 2.0]), ("cal", [1.0, 1.7]),
                    ("w_det", [0.01, 0.04]), ("t_hold", [10.0, 120.0])]:
        for v in vals:
            rr = control_power(prof, {k: v}, crash_window=cw, t_flat=nomr["t_flat"])
            s15, s2 = rr["surfaces"]["q1.5"], rr["surfaces"]["q2.0"]
            sens[f"{k}={v}"] = dict(P_ondemand=rr["P_ondemand"], P_cont_full=rr["P_cont_full"],
                                    P_cont_hold=rr["P_cont_hold"], P_installed=rr["P_installed"],
                                    wsat15=s15["w_sat0"] if s15 else None, wsat2=s2["w_sat0"] if s2 else None)
            print(f"  {k:10s}={v:<6}: on-demand {rr['P_ondemand']:6.2f}  cont-full {rr['P_cont_full']:6.2f}  "
                  f"cont-hold {rr['P_cont_hold']:6.2f}  installed {rr['P_installed']:6.2f}  w_sat 3/2 "
                  f"{(s15['w_sat0'] if s15 else 0)*100:5.1f} cm  2/1 {(s2['w_sat0'] if s2 else 0)*100:5.1f} cm")
    out["sensitivity"] = sens

    print("\nAcross transport-scan profiles (nominal island options, own crash window):")
    spread = {}
    for r in scan:
        if not r["t_flat"]:
            continue
        pr = load(os.path.join(HERE, "out", f"scan_{r['name']}_final.npz"))
        rr = control_power(pr, crash_window=max(window(r), 0.0), t_flat=r["t_flat"])
        s15, s2 = rr["surfaces"]["q1.5"], rr["surfaces"]["q2.0"]
        spread[r["name"]] = dict(P_ondemand=rr["P_ondemand"], P_cont_full=rr["P_cont_full"],
                                 P_cont_hold=rr["P_cont_hold"], P_installed=rr["P_installed"],
                                 rho15=s15["rho"] if s15 else None, rho2=s2["rho"] if s2 else None,
                                 wsat15=s15["w_sat0"] if s15 else None, wsat2=s2["w_sat0"] if s2 else None)
        print(f"  {r['name']:16s}: rho(3/2) {(s15['rho'] if s15 else 0):.3f} rho(2) {(s2['rho'] if s2 else 0):.3f} "
              f"w_sat {(s15['w_sat0'] if s15 else 0)*100:5.1f}/{(s2['w_sat0'] if s2 else 0)*100:5.1f} cm  on-demand "
              f"{rr['P_ondemand']:6.2f}  cont-full {rr['P_cont_full']:6.2f}  cont-hold {rr['P_cont_hold']:6.2f} MW")
    out["spread"] = spread
    uniq = [k for k in spread if not (k.startswith("cf_") and "pace" not in k) and not k.startswith("crho")]
    for key in ("P_ondemand", "P_cont_full", "P_cont_hold", "P_installed"):
        v = np.array([spread[k][key] for k in uniq])
        print(f"  {key:12s} over {len(uniq)} distinct runs: min {v.min():.2f} median {np.median(v):.2f} "
              f"max {v.max():.2f} MW")
        out[f"stats_{key}"] = dict(min=float(v.min()), median=float(np.median(v)), max=float(v.max()), n=len(uniq))
    json.dump(_clean(out), open(os.path.join(HERE, "out", "mre.json"), "w"), indent=1)
