"""c4-adiabatic-spring: get the plasma's own compression work back from a bench pulsed FRC compression.

Run from the repo root:  .envs/sys/bin/python research/invent/c4-adiabatic-spring/model.py   (~5 s)

The idea: in a magnetic compression scheme the driver does pdV work on the plasma. Every pulsed ledger in
this repo books the peak plasma energy W_pk as spent. But adiabatic compression is reversible: if the
compression coil is left in the circuit and the field is let down slowly, the plasma pushes back, its
pressure does work on the field, and that work returns to the capacitor as back-EMF. Only the irreversible
part (formation, entropy made by shocks, energy and particles lost during the dwell, radiation) has to be
paid by the wall plug. This turns the pulsed gain E_fus/W_pk into something close to the steady-state
ratio P_fus/P_loss at the same n tau_E. The model:
  1. FRC adiabatic compression scalings (n ~ B^6/5, T ~ B^4/5, W ~ B^4/5);
  2. a 0-D burn at peak field with Slough particle confinement (as in c3-electron-lag-pinch), Te = Ti,
     Rider bremsstrahlung, charged products escaping (3 MeV p Larmor radius > r_s);
  3. re-expansion returning (1 - C_B^-0.8)(1 - f_irr) of the energy left at the end of the dwell;
  4. a circuit with round-trip efficiency eta_rt and the copper coil's skin-diffusion loss;
  5. the whole-plant ledger with a bench balance of plant, compared with the same shot without the spring.
"""
import os
import sys

import numpy as np
from scipy.integrate import solve_ivp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

KEV = 1e3 * ph.E_CH
F_N_DD = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)
X_S = 0.7                    # separatrix / coil radius [measured, as in research/novel/r2/frc-pulsed]
BETA = 1 - 0.5 * X_S ** 2    # rigid-rotor average beta (Tuszewski 1988)
RHO_CU = 1.7e-8              # copper at 293 K, Ohm m [measured]
F_EXT = 0.5                  # bus/feed field energy per J of coil-bore field energy [invented]

BOP_KW = {"bench: turbo + scroll pump": 0.8, "bench: controls, DAQ, diagnostics": 0.5,
          "bench: charger idle, trigger": 0.5, "bench: D2 gas handling": 0.1}
COP_CHILLER = 3.0
FAN_FRAC = 0.02

POINTS = {
    "pessimistic": dict(B=10.0, C_B=4.0, T=3.0, f_tau=0.5, r_s=0.01, L=0.30, eta_form=0.4, eta_rt=0.85,
                        f_irr=0.3, t_ramp=5e-6, rep=1.0, eta_th=0.05),
    "nominal": dict(B=15.0, C_B=9.0, T=10.0, f_tau=1.0, r_s=0.01, L=0.30, eta_form=0.6, eta_rt=0.92,
                    f_irr=0.1, t_ramp=5e-6, rep=1.0, eta_th=0.10),
    "optimistic": dict(B=25.0, C_B=16.0, T=30.0, f_tau=3.0, r_s=0.01, L=0.30, eta_form=0.6, eta_rt=0.96,
                       f_irr=0.03, t_ramp=3e-6, rep=10.0, eta_th=0.15),
}


def p_fus_dd(n, T):
    return 0.5 * n * n * (ph.sigv_bh("DDn", T) * 3.27 + ph.sigv_bh("DDp", T) * 4.03) * ph.MEV


def tau_slough(n, r_s, L, f_tau):
    """Slough FRC particle confinement, eq. 3 (SI), as coded in c3-electron-lag-pinch."""
    return f_tau * 3.2e-15 * (L / (2 * r_s)) ** 0.5 * X_S ** 0.8 * r_s ** 2.1 * n ** 0.6


def burn(n0, T0, V, tau, t_d):
    """0-D dwell at peak field: particles leave with tau (carrying their energy), electrons radiate.
    Returns E_fus, E_brems, plasma energy at end, n at end (all J or m^-3)."""
    def rhs(t, y):
        n, T = max(y[0], 1.0), max(y[1], 0.05)
        pbr = ph.brems_rider(n, T, 1.0)
        dn = -n / tau
        dT = -pbr / (3 * n * KEV)            # particle loss at fixed T; radiation cools Te = Ti together
        return [dn, dT, p_fus_dd(n, T) * V, pbr * V]
    sol = solve_ivp(rhs, (0, t_d), [n0, T0, 0.0, 0.0], method="LSODA", rtol=1e-8, atol=[1e10, 1e-6, 1e-9, 1e-9])
    n1, T1 = sol.y[0, -1], sol.y[1, -1]
    return sol.y[2, -1], sol.y[3, -1], 3 * n1 * T1 * KEV * V, n1


def shot(p, t_d, spring=True):
    B, C_B, T, r_s, L = p["B"], p["C_B"], p["T"], p["r_s"], p["L"]
    pB = B * B / (2 * ph.MU0)
    n = BETA * pB / (2 * T * KEV)
    V = np.pi * r_s ** 2 * L
    W_pk = 3 * n * T * KEV * V
    W_p0 = W_pk * C_B ** -0.8                       # same entropy, at the formation field B / C_B
    r_c = r_s / X_S
    E_bore = pB * np.pi * (r_c ** 2 - r_s ** 2) * L
    E_field = E_bore * (1 + F_EXT)
    tau = tau_slough(n, r_s, L, p["f_tau"])
    E_fus, E_br, W_end, n_end = burn(n, T, V, tau, t_d)
    W_ret = W_end * (1 - C_B ** -0.8) * (1 - p["f_irr"]) if spring else 0.0
    t_p = 2 * p["t_ramp"] + t_d
    A_coil = 2 * np.pi * r_c * L
    E_skin = 1.13 * np.sqrt(RHO_CU * t_p / ph.MU0) * (B * B / ph.MU0) * A_coil
    W_comp = W_pk - W_p0
    E_form = W_p0 / p["eta_form"]
    E_out = E_field + W_comp + E_form                         # leaves the stores per shot
    E_loss = (1 - p["eta_rt"]) * (E_field + W_comp) + E_skin + E_form + W_comp - W_ret
    E_abs = W_pk - W_ret                                      # net, irreversible plasma energy
    E_wallheat = E_abs                                        # plasma energy that is not returned ends on the wall
    E_cct = E_loss - E_wallheat                               # circuit, coil, formation-bank heat
    return dict(n=n, V=V, W_pk=W_pk, W_p0=W_p0, E_field=E_field, tau=tau, E_fus=E_fus, E_br=E_br, W_end=W_end,
                W_ret=W_ret, E_skin=E_skin, E_form=E_form, E_out=E_out, E_loss=E_loss, E_abs=E_abs,
                E_wallheat=E_wallheat, E_cct=E_cct, n_end=n_end, t_d=t_d)


def ledger(name, p, s):
    rep = p["rep"]
    loads = {k: v * 1e-3 for k, v in BOP_KW.items()}
    loads["bench: chiller for coil, bank, formation heat"] = s["E_cct"] * rep / COP_CHILLER * 1e-6
    loads["bench: ORC dry-cooler fans"] = FAN_FRAC * (s["E_wallheat"] + s["E_fus"]) * rep * 1e-6
    kw = dict(f_n=F_N_DD, M_n=1.0, E_driver_MJ=s["E_out"] * 1e-6, rep_Hz=rep, eta_driver=0.90,
              f_recover=1 - s["E_loss"] / s["E_out"], driver_to_heat=s["E_wallheat"] / s["E_loss"],
              superconducting=False, R_eq=p["L"], eta_th=p["eta_th"], extra_recirc=loads)
    asm = Assumptions(P_site_ref=0.0)
    r = evaluate(Concept(P_fus=s["E_fus"] * rep * 1e-6, name=name, **kw), asm)
    r0 = evaluate(Concept(P_fus=0.0, name="fusion off", **kw), asm)
    return r, r0


def best_dwell(p, spring=True):
    """Dwell that maximises fusion energy per joule of irreversible store loss, E_fus/E_loss (scan in units
    of tau). Q_eng is not used as the target: at these gains it sits on the fusion-off floor, and the floor
    rewards dumping more energy into the ORC, which is a heater, not a fusion result."""
    s0 = shot(p, 1e-7, spring)
    best = None
    for x in np.geomspace(0.03, 30, 41):
        s = shot(p, x * s0["tau"], spring)
        q = s["E_fus"] / s["E_loss"]
        if best is None or q > best[0]:
            best = (q, s)
    return best[1]


def run(name, p):
    s = best_dwell(p, True)
    sn = shot(p, s["t_d"], False)                    # same dwell, plasma energy dumped (no spring)
    r, r0 = ledger(f"c4 adiabatic spring [{name}]", p, s)
    rn, _ = ledger("no spring", p, sn)
    q_net, q_gross = s["E_fus"] / s["E_abs"], s["E_fus"] / s["W_pk"]
    lawson = p_fus_dd(s["n"], p["T"]) * s["tau"] / (3 * s["n"] * p["T"] * KEV)
    bar = (s["E_loss"] / 0.9 / p["eta_th"] - s["E_wallheat"]) / s["E_abs"]
    print(f"--- {name}: B {p['B']} T (formation {p['B'] / p['C_B']:.2f} T), T {p['T']} keV, r_s {p['r_s'] * 100:.0f} cm,"
          f" L {p['L']} m, f_tau {p['f_tau']}, f_irr {p['f_irr']}, eta_rt {p['eta_rt']}, rep {p['rep']} Hz, eta_th {p['eta_th']}")
    print(f"  plasma: n {s['n']:.2e} m^-3, V {s['V'] * 1e6:.1f} cm^3, W_pk {s['W_pk']:.0f} J (formed at {s['W_p0']:.0f} J),"
          f" tau (Slough) {s['tau'] * 1e6:.2f} us, n*tau {s['n'] * s['tau']:.2e} m^-3 s")
    print(f"  best dwell {s['t_d'] * 1e6:.2f} us = {s['t_d'] / s['tau']:.2f} tau: E_fus {s['E_fus']:.3e} J, brems {s['E_br']:.2f} J,"
          f" left at end {s['W_end']:.0f} J, returned by the spring {s['W_ret']:.0f} J")
    print(f"  circuit per shot: field {s['E_field']:.0f} J, formation bank {s['E_form']:.0f} J, coil skin loss {s['E_skin']:.0f} J,"
          f" store out {s['E_out']:.0f} J, net loss {s['E_loss']:.0f} J (no spring {sn['E_loss']:.0f} J)")
    print(f"  Q_sci net = E_fus/(W_pk - W_ret) {q_net:.3e}; gross E_fus/W_pk {q_gross:.3e};"
          f" steady-state Lawson P_fus tau/W at peak {lawson:.3e}; bar (zero BOP) {bar:.1f}")
    print(report(r))
    print(f"  [kW scale] gross {r['P_gross'] * 1e3:.4f} kW, recirc {r['P_recirc'] * 1e3:.3f} kW, Q_eng {r['Q_eng']:.3e}"
          f"  (fusion-off floor {r0['Q_eng']:.3e}; same shot without spring {rn['Q_eng']:.3e})")
    print(f"  [kW scale] net electric drawn: spring {(r['P_recirc'] - r['P_gross']) * 1e3:.3f} kW,"
          f" no spring {(rn['P_recirc'] - rn['P_gross']) * 1e3:.3f} kW;"
          f" E_fus per J of store loss {s['E_fus'] / s['E_loss']:.3e} (no spring {sn['E_fus'] / sn['E_loss']:.3e})")
    for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
        if v > 1e-9:
            print(f"      {k:44s} {v * 1e3:9.4f} kW")
    return dict(Q_eng=r["Q_eng"], Q_sci=q_net, Q_gross=q_gross, Q_eng_ns=rn["Q_eng"], bar=bar, floor=r0["Q_eng"],
                Pnet=(r["P_recirc"] - r["P_gross"]) * 1e3, Pnet_ns=(rn["P_recirc"] - rn["P_gross"]) * 1e3)


def spring_ceiling():
    """Perfect spring, perfect confinement, free formation: only bremsstrahlung is lost, so the best net
    gain is P_fus/P_brems at the burn temperature (charged products escape a 1 cm bench FRC)."""
    T = np.array([5, 10, 20, 30, 50, 70, 100, 150, 200, 300.0])
    n = 1e22
    ratio = p_fus_dd(n, T) / ph.brems_rider(n, T, 1.0)
    print("--- spring ceiling P_fus/P_brems (D-D, Te = Ti, n-independent): "
          + "  ".join(f"{t:.0f} keV {q:.2f}" for t, q in zip(T, ratio)))
    print(f"  maximum {ratio.max():.2f} at {T[ratio.argmax()]:.0f} keV")
    return ratio.max()


def ftau_needed(name="nominal", T=None):
    """Confinement multiplier f_tau on Slough scaling: what the spring buys if the plasma were held far longer."""
    p = dict(POINTS[name])
    if T is not None:
        p["T"] = T
    out = []
    for f in (1, 10, 100, 1000, 1e4, 1e5):
        p["f_tau"] = f
        s = best_dwell(p, True)
        bar = (s["E_loss"] / 0.9 / p["eta_th"] - s["E_wallheat"]) / s["E_abs"]
        out.append(f"{f:g}: Q_net {s['E_fus'] / s['E_abs']:.2e} bar {bar:.1f} Q_eng {ledger('x', p, s)[0]['Q_eng']:.3f}")
    print(f"--- {name} at T {p['T']} keV with Slough tau x f_tau: " + "  ".join(out))


if __name__ == "__main__":
    res = {k: run(k, p) for k, p in POINTS.items()}
    ceil = spring_ceiling()
    ftau_needed()
    ftau_needed("optimistic", T=100.0)
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} (no spring {v['Q_eng_ns']:.2e}) Q_sci_net {v['Q_sci']:.2e}"
                                  f" bar {v['bar']:.1f} net draw {v['Pnet']:.2f} kW (no spring {v['Pnet_ns']:.2f})" for k, v in res.items()) + f"  ceiling {ceil:.2f}")
