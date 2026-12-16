"""c4-twin-bank-shuttle: a bench sheared-flow Z-pinch fired by a resonant shuttle between two capacitor banks.

Run from the repo root:  .envs/sys/bin/python research/invent/c4-twin-bank-shuttle/model.py   (~30 s)

The idea: a normal pinch bank is crowbarred or rings down, so the field energy it puts into the load
inductance (several times what the plasma absorbs) ends as heat. Here bank A (charged to V0) discharges
through a thyristor stack, the load and into bank B (empty). With equal banks, a lossless half-cycle moves
the whole charge: A ends at 0 V, B at V0, and the thyristors turn off at current zero, so no voltage reversal
and no crowbar. The next shot fires B back into A through an anti-parallel stack. The charger only tops up
what the shot lost: plasma absorption, ESR, bus, switch drop and electrode drop.

The model: (1) a lumped circuit ODE (bank C, bus L, column L, loop R, switch drop, electrode drop, plasma as
an effective resistor) integrated to current zero; (2) a Bennett column on the FuZE formation adiabat with a
reactivity multiplier y calibrated on FuZE yields; (3) the whole-plant ledger with a bench balance of plant.
"""
import os
import sys

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

KEV = 1e3 * ph.E_CH
E_DD_PER_N = (3.27 + 4.03) * ph.MEV        # prompt D-D energy per n-branch event (equal branches), J
F_N_DD = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)

# FuZE anchor [measured]: 200 kA, Te + Ti = 1.8 keV, a = 3 mm (Zhang et al. PRL 122 (2019) 135001, arXiv:1806.05894)
I0, TSUM0, A0 = 200e3, 1.8, 3e-3
N_LINE = ph.MU0 * I0 ** 2 / (8 * np.pi * TSUM0 * KEV)   # Bennett line density, held fixed on the adiabat
# FuZE yields [measured]: 1.25e5 at 200 kA (Zhang 2019); 4e7 at 370 kA (as cited in research/novel/r2/sfs-pinch)
Y_MEAS = {200e3: 1.25e5, 370e3: 4e7}

BOP_KW = {"bench: turbo + scroll pump": 0.8, "bench: controls, DAQ, diagnostics": 0.5,
          "bench: charger idle, trigger": 0.5, "bench: D2 gas puff valves and handling": 0.1}
COP_CHILLER = 3.0          # [extrapolated] water chiller class
FAN_FRAC = 0.02            # dry-cooler fans per W of ORC heat [invented]

POINTS = {
    "pessimistic": dict(I=300e3, l=0.5, b=0.05, T_half=15e-6, L_ext=150e-9, R_loop=6e-3, V_dev=6.0, V_el=300.0,
                        k_rep=5.0, f_flow=2.0, y="cal370", rep=0.2, eta_th=0.05),
    "nominal": dict(I=500e3, l=0.5, b=0.05, T_half=30e-6, L_ext=100e-9, R_loop=3e-3, V_dev=4.0, V_el=200.0,
                    k_rep=2.0, f_flow=1.0, y=1e-3, rep=1.0, eta_th=0.10),
    "optimistic": dict(I=800e3, l=0.5, b=0.05, T_half=60e-6, L_ext=60e-9, R_loop=1.5e-3, V_dev=3.0, V_el=100.0,
                       k_rep=0.5, f_flow=0.3, y=1.0, rep=5.0, eta_th=0.15),
}
V_DEV_RATED, DERATE = 4.5e3, 0.6     # press-pack pulse thyristor class, series derating [extrapolated]


def column(I):
    """Bennett column on the FuZE adiabat at fixed line density: T ~ I^2, a ~ I^-1.5."""
    tsum = TSUM0 * (I / I0) ** 2
    a = A0 * (I0 / I) ** 1.5
    n = N_LINE / (np.pi * a * a)
    return tsum, a, n


def p_fus_line(I):
    """Bennett-ideal (uniform column) D-D fusion power per metre and n-branch rate per metre."""
    tsum, a, n = column(I)
    Ti = tsum / 2
    rate_n = 0.5 * n * n * ph.sigv_bh("DDn", Ti) * np.pi * a * a
    rate_p = 0.5 * n * n * ph.sigv_bh("DDp", Ti) * np.pi * a * a
    return (rate_n * 3.27 + rate_p * 4.03) * ph.MEV, rate_n


def y_cal(I_meas, l=0.5, t_burn=5e-6):
    """Reactivity multiplier implied by a FuZE yield: measured / Bennett-ideal over l and t_burn [r2 method]."""
    _, rn = p_fus_line(I_meas)
    return Y_MEAS[I_meas] / (rn * l * t_burn)


def shuttle(C, L, R, V_drop, V0):
    """Integrate L dI/dt = V_A - V_B - R I - V_drop until current zero. Returns energies and waveform."""
    def rhs(t, s):
        qa, qb, i = s           # charge on A, on B, current A->B
        va, vb = qa / C, qb / C
        di = (va - vb - R * i - (V_drop if i > 0 else 0.0)) / L
        return [-i, i, di]

    T_est = np.pi * np.sqrt(L * C / 2)

    def zero(t, s):
        return s[2] if t > 0.05 * T_est else 1.0
    zero.terminal, zero.direction = True, -1
    sol = solve_ivp(rhs, (0, 3 * T_est), [C * V0, 0.0, 0.0], events=zero, max_step=T_est / 400,
                    rtol=1e-9, atol=[1e-9, 1e-9, 1e-3])
    t, i = sol.t, sol.y[2]
    i2dt = np.trapezoid(i * i, t)
    qdt = np.trapezoid(i, t)
    E0 = 0.5 * C * V0 ** 2
    E_end = 0.5 * sol.y[0, -1] ** 2 / C + 0.5 * sol.y[1, -1] ** 2 / C
    return dict(t=t, i=i, i2dt=i2dt, q=qdt, E0=E0, E_end=E_end, I_pk=i.max(), t_end=t[-1],
                VA=sol.y[0, -1] / C, VB=sol.y[1, -1] / C)


def run(name, p):
    I, l, b, T_half = p["I"], p["l"], p["b"], p["T_half"]
    tsum, a, n = column(I)
    L_col = ph.MU0 / (2 * np.pi) * np.log(b / a) * l
    L = p["L_ext"] + L_col
    C = 2 * (T_half / np.pi) ** 2 / L               # each bank; series pair C/2 rings with L
    Z = np.sqrt(L / (C / 2))
    V0 = I * Z
    n_ser = int(np.ceil(V0 / (DERATE * V_DEV_RATED)))
    V_sw = n_ser * p["V_dev"]                        # thyristor stack on-state drop
    W_p = 1.5 * N_LINE * tsum * KEV * l               # Bennett thermal energy in the column
    E_flow = p["f_flow"] * W_p                        # sheared axial flow and gun acceleration work
    E_abs_target = W_p * (1 + p["k_rep"]) + E_flow    # formation + energy replaced over the pulse + flow

    # plasma as an effective resistor: R_p chosen so its I^2 R integral equals E_abs_target, and V0 raised
    # until the damped current still peaks at I (heavy absorption damps the shuttle and lowers the peak)
    R_c, V_d = p["R_loop"], V_sw + p["V_el"]
    for _ in range(60):
        def f(Rp):
            return Rp * shuttle(C, L, R_c + Rp, V_d, V0)["i2dt"] - E_abs_target
        if f(1.0) < 0:
            V0 *= 1.3
            continue
        R_p = brentq(f, 1e-8, 1.0, xtol=1e-9, rtol=1e-7)
        s = shuttle(C, L, R_c + R_p, V_d, V0)
        if abs(s["I_pk"] / I - 1) < 1e-4:
            break
        V0 *= I / s["I_pk"]
    n_ser = int(np.ceil(V0 / (DERATE * V_DEV_RATED)))
    if n_ser * p["V_dev"] != V_sw:          # stack length follows the final V0; one more pass if it changed
        V_sw = n_ser * p["V_dev"]
        R_p = brentq(lambda Rp: Rp * shuttle(C, L, R_c + Rp, V_sw + p["V_el"], V0)["i2dt"] - E_abs_target,
                     1e-8, 1.0, xtol=1e-9, rtol=1e-7)
    s = shuttle(C, L, R_c + R_p, V_sw + p["V_el"], V0)
    E_abs = R_p * s["i2dt"]
    E_R = p["R_loop"] * s["i2dt"]
    E_sw = V_sw * s["q"]
    E_el = p["V_el"] * s["q"]
    E_lost = s["E0"] - s["E_end"]
    assert abs(E_lost - (E_abs + E_R + E_sw + E_el)) < 1e-3 * s["E0"], "circuit energy does not close"

    # fusion: column at > 87 % of peak current for the middle third of the half-cycle
    t_burn = s["t_end"] / 3
    y = y_cal(370e3) if p["y"] == "cal370" else p["y"]
    I_burn = 0.95 * s["I_pk"]
    P_line, rn = p_fus_line(I_burn)
    E_fus = y * P_line * l * t_burn
    Y_n = y * rn * l * t_burn
    Qsci = E_fus / E_abs

    # crowbarred reference: same bank, same plasma, but all unabsorbed field energy dumped as heat
    E_crowbar_lost = s["E0"]

    # ledger, per second
    rep = p["rep"]
    E_wallheat = E_abs + E_el                         # plasma and electrode heat reach the cooled walls/electrodes
    E_cct_heat = E_R + E_sw                           # bank, bus and switch heat: chiller, not ORC
    P_fus = E_fus * rep * 1e-6
    loads = {k: v * 1e-3 for k, v in BOP_KW.items()}
    loads["bench: chiller for bank and switch heat"] = (E_cct_heat * rep / COP_CHILLER) * 1e-6
    loads["bench: ORC dry-cooler fans"] = FAN_FRAC * (E_wallheat + E_fus) * rep * 1e-6
    kw = dict(f_n=F_N_DD, M_n=1.0, E_driver_MJ=s["E0"] * 1e-6, rep_Hz=rep, eta_driver=0.90,
              f_recover=s["E_end"] / s["E0"], driver_to_heat=E_wallheat / E_lost, superconducting=False,
              R_eq=max(l, 2 * b), eta_th=p["eta_th"], extra_recirc=loads)
    asm = Assumptions(P_site_ref=0.0)
    r = evaluate(Concept(P_fus=P_fus, name=f"c4 twin-bank shuttle [{name}]", **kw), asm)
    r0 = evaluate(Concept(P_fus=0.0, name="fusion off", **kw), asm)
    kw_cb = dict(kw, f_recover=0.0, driver_to_heat=E_wallheat / E_crowbar_lost)
    rcb = evaluate(Concept(P_fus=P_fus, name="crowbarred reference", **kw_cb), asm)

    # Q_sci bar with zero bench BOP: eta_th (E_fus + E_wallheat) = (E_lost)/0.9
    bar = (E_lost / 0.9 / p["eta_th"] - E_wallheat) / E_abs
    bar_cb = (E_crowbar_lost / 0.9 / p["eta_th"] - E_wallheat) / E_abs

    print(f"--- {name}: I {I / 1e3:.0f} kA, column {l} m, electrode radius {b * 100:.0f} cm, half-cycle {T_half * 1e6:.0f} us,"
          f" y {y:.2e}, rep {rep} Hz, eta_th {p['eta_th']}")
    print(f"  column: Te+Ti {tsum:.2f} keV, a {a * 1e3:.3f} mm, n {n:.2e} m^-3, N {N_LINE:.2e} /m, W_p {W_p:.0f} J")
    print(f"  circuit: L_col {L_col * 1e9:.0f} nH + L_ext {p['L_ext'] * 1e9:.0f} nH, each bank {C * 1e6:.1f} uF at {V0 / 1e3:.1f} kV"
          f" ({s['E0'] / 1e3:.1f} kJ), Z {Z * 1e3:.1f} mOhm, I_pk {s['I_pk'] / 1e3:.0f} kA, di/dt {np.pi * I / T_half / 1e9:.0f} kA/us,"
          f" stack {n_ser} in series ({V_sw:.0f} V), R_plasma_eff {R_p * 1e3:.2f} mOhm")
    print(f"  per shot: absorbed {E_abs:.0f} J, loop R {E_R:.0f} J, switch {E_sw:.0f} J, electrode drop {E_el:.0f} J;"
          f" bank energy recovered {s['E_end'] / s['E0']:.4f} (A ends {s['VA'] / 1e3:.2f} kV, B {s['VB'] / 1e3:.2f} kV)")
    print(f"  overhead (lost - absorbed)/absorbed: shuttle {(E_lost - E_abs) / E_abs:.3f}, crowbarred {(E_crowbar_lost - E_abs) / E_abs:.3f}")
    print(f"  fusion: burn {t_burn * 1e6:.1f} us at {I_burn / 1e3:.0f} kA, Bennett-ideal {P_line:.2e} W/m, E_fus {E_fus:.3e} J,"
          f" neutrons/shot {Y_n:.2e}")
    print(f"  Q_sci = E_fus/E_abs {Qsci:.3e}; Q_sci bar (zero BOP): shuttle {bar:.1f}, crowbarred {bar_cb:.1f}")
    print(report(r))
    print(f"  [kW scale] gross {r['P_gross'] * 1e3:.4f} kW, recirc {r['P_recirc'] * 1e3:.3f} kW, Q_eng {r['Q_eng']:.3e}"
          f"  (fusion-off floor {r0['Q_eng']:.3e}; crowbarred {rcb['Q_eng']:.3e})")
    for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
        if v > 1e-9:
            print(f"      {k:40s} {v * 1e3:9.4f} kW")
    return dict(Q_eng=r["Q_eng"], Q_sci=Qsci, Q_eng_cb=rcb["Q_eng"], floor=r0["Q_eng"], bar=bar, bar_cb=bar_cb)


def recovery_scan():
    """Shuttle recovery vs loop resistance at the nominal circuit, plasma removed (dummy inductive load)."""
    p = POINTS["nominal"]
    tsum, a, n = column(p["I"])
    L = p["L_ext"] + ph.MU0 / (2 * np.pi) * np.log(p["b"] / a) * p["l"]
    C = 2 * (p["T_half"] / np.pi) ** 2 / L
    V0 = p["I"] * np.sqrt(L / (C / 2))
    row = []
    for R in (0.5e-3, 1e-3, 3e-3, 10e-3, 30e-3):
        s = shuttle(C, L, R, 50.0, V0)
        row.append(f"{R * 1e3:.1f} mOhm: {s['E_end'] / s['E0']:.3f}")
    print("--- recovery vs loop R (nominal circuit, 50 V drop, no plasma): " + "  ".join(row))


def y_needed():
    """Reactivity multiplier at which the nominal point would reach its Q_sci bar (y enters linearly)."""
    print(f"--- FuZE-implied y (this model, 0.5 m, 5 us): {y_cal(200e3):.2e} at 200 kA, {y_cal(370e3):.2e} at 370 kA")


if __name__ == "__main__":
    res = {k: run(k, p) for k, p in POINTS.items()}
    recovery_scan()
    y_needed()
    nom = res["nominal"]
    print(f"--- nominal: Q_sci short of its own bar by {nom['bar'] / nom['Q_sci']:.1e}x; at y = 1 the gap is"
          f" {nom['bar'] / (nom['Q_sci'] / POINTS['nominal']['y']):.1e}x")
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} (crowbar {v['Q_eng_cb']:.2e}) Q_sci {v['Q_sci']:.2e}"
                                  for k, v in res.items()))
