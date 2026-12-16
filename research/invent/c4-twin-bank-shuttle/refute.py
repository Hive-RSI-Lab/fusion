"""Refutation of c4-twin-bank-shuttle: recompute the proposer's ledger with the channels it leaves out.

Run from the repo root:  .envs/sys/bin/python research/invent/c4-twin-bank-shuttle/refute.py   (~7 min, one core)

Corrections (each is described in critique.md):
  R1  heat-to-electric efficiency of a 10-100 kW low-temperature ORC: 0.05 nominal (0.03-0.08), not 0.10;
  R2  the column inductance is not there at t = 0: the plasma builds it by moving (gun run-down, snowplow,
      radial pinch). The circuit then does work  int 1/2 I^2 dL  on the plasma, which leaves as flow and
      shock heat and does not come back at current zero. The proposer's fixed-L circuit stores 1/2 L_col I^2
      and gets it back for free; here L(t) ramps from L_ext to L_ext + L_col and the work is computed by the
      circuit ODE (it replaces the proposer's invented f_flow W_p, which is dropped so nothing is counted twice);
  R3  the energy left on the source bank at current zero is moved by a DC-DC converter before the next shot
      (otherwise it ratchets the bank voltage up shot by shot), and the anti-parallel stack pays reverse recovery;
  R4  the reactivity multiplier follows the FuZE trend (y ~ I^-3.0 from 200 and 370 kA), not a flat 1e-3 at
      500 kA (and not 1 in the optimistic corner);
  plus a fusion-attributable Q_eng (gross minus fusion-off gross, over recirculating) and an electrode heat-flux
  check (engineering, not in Q_eng).
"""
import contextlib
import io
import os
import sys

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402  (proposer's model, not edited)

ph = M.ph

# R4: FuZE trend of the reactivity multiplier, from the proposer's own calibration points [measured inputs]
Y200, Y370 = M.y_cal(200e3), M.y_cal(370e3)
ALPHA_Y = np.log(Y370 / Y200) / np.log(370e3 / 200e3)


def y_trend(I):
    return Y200 * (I / 200e3) ** ALPHA_Y


# corrected corners. t0, t1: window (in units of the half-cycle) over which the column inductance appears [invented]
#   nominal: built over the rising quarter (complete at peak current);
#   pessimistic: built later, from 0.1 to 0.5 of the half-cycle (more of the build at high current);
#   optimistic: built early, over the first eighth of the cycle (gun run-down at low current).
# f_irr_L: share of the build work that is not returned when the column relaxes [invented]
# eta_conv: DC-DC converter that empties the source bank's residual into the sink bank [extrapolated]
# Q_rr: total reverse-recovery charge of the stack at turn-off [invented, press-pack class mC per string]
CORR = {
    "pessimistic": dict(eta_th=0.03, t0=0.1, t1=0.5, f_irr_L=1.0, eta_conv=0.90, Q_rr=10e-3, y="trend"),
    "nominal": dict(eta_th=0.05, t0=0.0, t1=0.5, f_irr_L=1.0, eta_conv=0.93, Q_rr=5e-3, y="trend"),
    "optimistic": dict(eta_th=0.08, t0=0.0, t1=0.125, f_irr_L=0.5, eta_conv=0.96, Q_rr=2e-3, y="cal370"),
}


def shuttle_dl(C, L_ext, L_col, R, V_drop, V0, T_half, t0, t1):
    """d(L I)/dt = V_A - V_B - R I - V_drop with L(t) = L_ext + L_col * clip((t - t0 T)/(t1 T - t0 T), 0, 1).
    Returns the integrals needed for the energy balance E0 - E_end = int R I^2 + V_drop q + int 1/2 I^2 dL."""
    ta, tb = t0 * T_half, t1 * T_half

    def Lf(t):
        return L_ext + L_col * np.clip((t - ta) / (tb - ta), 0.0, 1.0)

    def dLf(t):
        return L_col / (tb - ta) if ta <= t <= tb else 0.0

    def rhs(t, s):
        qa, qb, i, _ = s
        L, dL = Lf(t), dLf(t)
        v = qa / C - qb / C - R * i - (V_drop if i > 0 else 0.0)
        di = (v - i * dL) / L
        return [-i, i, di, 0.5 * i * i * dL]

    T_est = np.pi * np.sqrt((L_ext + L_col) * C / 2)

    def zero(t, s):
        return s[2] if t > 0.05 * T_est else 1.0
    zero.terminal, zero.direction = True, -1
    sol = solve_ivp(rhs, (0, 4 * T_est), [C * V0, 0.0, 0.0, 0.0], events=zero, max_step=T_est / 600,
                    rtol=1e-9, atol=[1e-9, 1e-9, 1e-3, 1e-6])
    t, i = sol.t, sol.y[2]
    E0 = 0.5 * C * V0 ** 2
    E_end = 0.5 * sol.y[0, -1] ** 2 / C + 0.5 * sol.y[1, -1] ** 2 / C
    return dict(i2dt=np.trapezoid(i * i, t), q=np.trapezoid(i, t), E0=E0, E_end=E_end, I_pk=i.max(),
                t_end=t[-1], VA=sol.y[0, -1] / C, VB=sol.y[1, -1] / C, E_mech=sol.y[3, -1],
                L_end=Lf(t[-1]))


def corrected(name, p, c, verbose=True):
    I, l, b, T_half = p["I"], p["l"], p["b"], p["T_half"]
    tsum, a, n = M.column(I)
    L_col = ph.MU0 / (2 * np.pi) * np.log(b / a) * l
    L = p["L_ext"] + L_col
    C = 2 * (T_half / np.pi) ** 2 / L                 # same bank as the proposer
    V0 = I * np.sqrt(L / (C / 2))
    W_p = 1.5 * M.N_LINE * tsum * M.KEV * l
    E_abs_target = W_p * (1 + p["k_rep"])             # R2: the flow/gun work now comes from int 1/2 I^2 dL
    if c.get("keep_flow"):
        E_abs_target += p["f_flow"] * W_p             # only in the step-by-step table before R2
    R_c = p["R_loop"]

    def sim(Rp, V0, Vsw):
        return shuttle_dl(C, p["L_ext"], L_col, R_c + Rp, Vsw + p["V_el"], V0, T_half, c["t0"], c["t1"])

    n_ser = int(np.ceil(V0 / (M.DERATE * M.V_DEV_RATED)))
    V_sw = n_ser * p["V_dev"]
    for it in range(60):
        def f(Rp):
            return Rp * sim(Rp, V0, V_sw)["i2dt"] - E_abs_target
        if f(1.0) < 0:
            V0 *= 1.3
            continue
        R_p = brentq(f, 1e-8, 1.0, xtol=1e-9, rtol=1e-6)
        s = sim(R_p, V0, V_sw)
        if abs(s["I_pk"] / I - 1) < 1e-3:
            break
        if it < 10:                                  # stack length follows V0, then frozen so the loop converges
            n_ser = int(np.ceil(V0 / (M.DERATE * M.V_DEV_RATED)))
            V_sw = n_ser * p["V_dev"]
        V0 *= (I / s["I_pk"]) ** 0.7                 # damped fixed-point step
    R_p = brentq(lambda Rp: Rp * sim(Rp, V0, V_sw)["i2dt"] - E_abs_target, 1e-8, 1.0, xtol=1e-9, rtol=1e-6)
    s = sim(R_p, V0, V_sw)
    E_abs_R = R_p * s["i2dt"]
    E_R, E_sw, E_el = R_c * s["i2dt"], V_sw * s["q"], p["V_el"] * s["q"]
    E_mech_irr = c["f_irr_L"] * s["E_mech"]
    E_mech_ret = s["E_mech"] - E_mech_irr          # the reversible share is credited back to the bank
    E_lost_circ = s["E0"] - s["E_end"]
    assert abs(E_lost_circ - (E_abs_R + E_R + E_sw + E_el + s["E_mech"])) < 2e-3 * s["E0"], "energy does not close"
    # R3: residual on the source bank moved by DC-DC; reverse recovery of the turning-off stack
    E_res = 0.5 * C * s["VA"] ** 2
    E_conv = (1 - c["eta_conv"]) * E_res
    E_rr = c["Q_rr"] * abs(s["VB"] - s["VA"])
    E_end_eff = s["E_end"] + E_mech_ret - E_conv - E_rr
    E_lost = s["E0"] - E_end_eff
    E_abs = E_abs_R + E_mech_irr                    # plasma-side energy that is gone per shot

    # fusion: as the proposer (middle third of the half-cycle at 0.95 I_pk), with R4's y
    t_burn = s["t_end"] / 3
    if c["y"] == "trend":
        y = y_trend(I)
    elif c["y"] == "cal370":
        y = Y370
    else:
        y = c["y"]
    P_line, rn = M.p_fus_line(0.95 * s["I_pk"])
    E_fus = y * P_line * l * t_burn
    Y_n = y * rn * l * t_burn
    Qsci = E_fus / E_abs

    rep = p["rep"]
    E_wallheat = E_abs + E_el
    E_cct_heat = E_R + E_sw + E_conv + E_rr
    loads = {k: v * 1e-3 for k, v in M.BOP_KW.items()}
    loads["bench: chiller for bank, switch, converter heat"] = (E_cct_heat * rep / M.COP_CHILLER) * 1e-6
    loads["bench: ORC dry-cooler fans"] = M.FAN_FRAC * (E_wallheat + E_fus) * rep * 1e-6
    kw = dict(f_n=M.F_N_DD, M_n=1.0, E_driver_MJ=s["E0"] * 1e-6, rep_Hz=rep, eta_driver=0.90,
              f_recover=E_end_eff / s["E0"], driver_to_heat=E_wallheat / E_lost, superconducting=False,
              R_eq=max(l, 2 * b), eta_th=c["eta_th"], extra_recirc=loads)
    asm = M.Assumptions(P_site_ref=0.0)
    r = M.evaluate(M.Concept(P_fus=E_fus * rep * 1e-6, name=name, **kw), asm)
    r0 = M.evaluate(M.Concept(P_fus=0.0, name="fusion off", **kw), asm)
    q_fus = (r["P_gross"] - r0["P_gross"]) / r["P_recirc"]

    # engineering check (not in Q_eng): end-electrode heat-flux factor q sqrt(t) over the pulse.
    # Share of absorbed energy that reaches the end electrode: 0.5 [invented]; spot area: generous pi b^2.
    A_el = np.pi * b * b
    E_to_el = 0.5 * E_abs + E_el
    hff = E_to_el / A_el / np.sqrt(s["t_end"]) / 1e6       # MJ m^-2 s^-1/2
    if verbose:
        print(f"--- corrected {name}: I {I / 1e3:.0f} kA, T_half {T_half * 1e6:.0f} us, L_col built over"
              f" [{c['t0']:.3f}, {c['t1']:.3f}] T_half, f_irr_L {c['f_irr_L']}, eta_th {c['eta_th']}, y {y:.2e}")
        print(f"  bank {C * 1e6:.1f} uF at {V0 / 1e3:.1f} kV ({s['E0'] / 1e3:.1f} kJ), I_pk {s['I_pk'] / 1e3:.0f} kA,"
              f" R_plasma_eff {R_p * 1e3:.2f} mOhm, stack {n_ser} x {p['V_dev']} V")
        print(f"  per shot: thermal/radiative absorbed {E_abs_R:.0f} J, build work int 1/2 I^2 dL {s['E_mech']:.0f} J"
              f" (irreversible {E_mech_irr:.0f} J; proposer's f_flow W_p was {p['f_flow'] * W_p:.0f} J),"
              f" loop R {E_R:.0f} J, switch {E_sw:.0f} J, electrode {E_el:.0f} J, converter {E_conv:.0f} J,"
              f" reverse recovery {E_rr:.0f} J")
        print(f"  recovery {E_end_eff / s['E0']:.4f} (A ends {s['VA'] / 1e3:.2f} kV, B {s['VB'] / 1e3:.2f} kV);"
              f" lost per shot {E_lost / 1e3:.2f} kJ")
        print(f"  fusion: E_fus {E_fus:.3e} J, neutrons/shot {Y_n:.2e}; Q_sci {Qsci:.3e}")
        print(f"  gross {r['P_gross'] * 1e3:.4f} kW, recirc {r['P_recirc'] * 1e3:.3f} kW -> Q_eng {r['Q_eng']:.4f}"
              f" (fusion-off floor {r0['Q_eng']:.4f}; fusion-attributable Q_eng {q_fus:.2e})")
        print(f"  end-electrode heat-flux factor ~{hff:.0f} MJ m^-2 s^-1/2 over {s['t_end'] * 1e6:.0f} us"
              f" (tungsten surface melt is reached near ~50; UNVERIFIED class figure)")
    return dict(Q_eng=r["Q_eng"], Q_sci=Qsci, floor=r0["Q_eng"], q_fus=q_fus, E_mech=s["E_mech"], hff=hff,
                rec=E_end_eff / s["E0"], VA=s["VA"])


def proposer():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        out = {k: M.run(k, p) for k, p in M.POINTS.items()}
    return out


def ratchet():
    """R3 check: without a converter, the residual on the source bank adds to the next shot's sink.
    Simple fixed-L lossless-plasma ring at the nominal circuit with the proposer's recovery: how the charging
    voltage needed for the same peak current grows when the residual is left in place."""
    p = M.POINTS["nominal"]
    tsum, a, n = M.column(p["I"])
    L = p["L_ext"] + ph.MU0 / (2 * np.pi) * np.log(p["b"] / a) * p["l"]
    C = 2 * (p["T_half"] / np.pi) ** 2 / L
    V0 = p["I"] * np.sqrt(L / (C / 2))
    Rp = 9.99e-3                                     # proposer's effective plasma resistance (model.py output)
    vres, rows = 0.0, []
    for k in range(4):
        # source at Vs, sink starts at vres; the ring is driven by Vs - vres, so Vs = V0' + vres
        def shot(Vs):
            def rhs(t, s):
                qa, qb, i = s
                di = (qa / C - qb / C - (p["R_loop"] + Rp) * i - (52 + p["V_el"] if i > 0 else 0)) / L
                return [-i, i, di]
            T = np.pi * np.sqrt(L * C / 2)
            ev = lambda t, s: s[2] if t > 0.05 * T else 1.0  # noqa: E731
            ev.terminal, ev.direction = True, -1
            sol = solve_ivp(rhs, (0, 3 * T), [C * Vs, C * vres, 0.0], events=ev, max_step=T / 400, rtol=1e-8)
            return sol.y[2].max(), sol.y[0, -1] / C, sol.y[1, -1] / C
        Vs = brentq(lambda V: shot(V)[0] - p["I"], 0.5 * V0, 4 * V0 + vres)
        ipk, va, vb = shot(Vs)
        rows.append(f"shot {k + 1}: source {Vs / 1e3:.1f} kV, sink starts {vres / 1e3:.1f} kV, ends {va / 1e3:.1f}/{vb / 1e3:.1f} kV")
        vres = va                                    # roles swap: the drained source is the next sink
    print("--- R3 residual ratchet without a converter (nominal): " + "; ".join(rows))


if __name__ == "__main__":
    prop = proposer()
    print("proposer (model.py, unchanged): " + "  ".join(
        f"{k}: Q_eng {v['Q_eng']:.4f} floor {v['floor']:.4f} Q_sci {v['Q_sci']:.2e}" for k, v in prop.items()))
    print(f"FuZE trend: y(200 kA) {Y200:.2e}, y(370 kA) {Y370:.2e}, exponent {ALPHA_Y:.2f};"
          f" y(500 kA) {y_trend(500e3):.2e} vs proposer 1e-3 ({1e-3 / y_trend(500e3):.0f}x)")

    # one correction at a time on the nominal point
    p = M.POINTS["nominal"]
    base = dict(eta_th=p["eta_th"], t0=0.0, t1=1e-9, f_irr_L=1.0, eta_conv=1.0, Q_rr=0.0, y=p["y"], keep_flow=True)
    steps = [("R0 proposer (model.py)", {}),
             ("R0' same physics in this code (L_col present at t=0)", {"_": 0}),
             ("R1 eta_th 0.05", dict(eta_th=0.05)),
             ("R2 column built over the rise, work lost", dict(t1=0.5, keep_flow=False)),
             ("R3 converter + reverse recovery", dict(eta_conv=0.93, Q_rr=5e-3)),
             ("R4 y on FuZE trend", dict(y="trend"))]
    c = dict(base)
    print("--- nominal, corrections applied cumulatively")
    for label, d in steps:
        c.update(d)
        if label.startswith("R0 "):
            print(f"  {label}: Q_eng {prop['nominal']['Q_eng']:.4f}, Q_sci {prop['nominal']['Q_sci']:.2e}")
            continue
        with contextlib.redirect_stdout(io.StringIO()):
            q = corrected("nominal", p, c, verbose=False)
        print(f"  {label}: Q_eng {q['Q_eng']:.4f}, Q_sci {q['Q_sci']:.2e}, floor {q['floor']:.4f},"
              f" fusion-attributable {q['q_fus']:.1e}, build work {q['E_mech'] / 1e3:.1f} kJ, recovery {q['rec']:.3f}")

    res = {k: corrected(k, M.POINTS[k], CORR[k]) for k in ("pessimistic", "nominal", "optimistic")}
    ratchet()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.4f} Q_sci {v['Q_sci']:.2e} fusion-attributable {v['q_fus']:.1e}"
                                  for k, v in res.items()))
