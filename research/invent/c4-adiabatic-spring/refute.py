"""Refutation of c4-adiabatic-spring: recompute the reversible-decompression FRC with the channels it leaves out.

Run from the repo root:  .envs/sys/bin/python research/invent/c4-adiabatic-spring/refute.py   (~1 s)

Corrections (each is described in critique.md):
  R1  heat-to-electric efficiency of a 10-100 kW low-temperature ORC: 0.05 nominal (0.03-0.08), not 0.10;
  R2  flux-consistent geometry. The proposer compresses by C_B = 9 in one fixed coil but keeps x_s = r_s/r_c = 0.7
      at peak field. At fixed trapped flux, x_s falls as the field rises (Spencer law, as used in
      research/novel/r2/frc-pulsed: x_s = x_s1 [B1/B]^(1/(3+eps)), x_s1 0.8, eps 0.25 from Ma 2022). For the same
      1 cm peak plasma the coil is wider, so the bore field energy, its round-trip loss and the coil skin loss grow,
      and the Slough time (proportional to x_s^0.8) falls; <beta> = 1 - x_s^2/2 rises a little;
  R3  tilt cap on the field compression ratio: 5.3 with rotation, 3.6 without (Ma et al. 2025 NIMROD, as summarised
      in research/novel/r2/frc-pulsed), against the proposer's 9 (pessimistic 4, optimistic 16);
  R4  formation efficiency 0.3 (0.15-0.6), the range research/novel/r2/frc-pulsed uses, against 0.6;
  R5  energy confinement shorter than particle confinement: tau_E = 0.5 tau_N [extrapolated], as extra conduction;
  R6  losses during the 5 us compression and decompression ramps (tau over the ramp = 2 tau_E at peak [invented],
      since the plasma is larger off peak), and the returned work pays the one-way circuit loss sqrt(eta_rt);
  R7  peak temperature from a measured formation temperature: T_peak = T_1 C_B^0.8 with T_1 = 0.75 keV per species
      (the >1.5 keV total of the C-2W merged FRC, a multi-metre beam-heated machine, so generous for a 3 cm bench
      plasma), against the proposer's invented 10 keV.
  plus a fusion-attributable Q_eng (gross minus fusion-off gross, over recirculating) and coil engineering checks.
"""
import contextlib
import io
import os
import sys

import numpy as np
from scipy.integrate import solve_ivp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402  (proposer's model, not edited)

ph = M.ph
KEV = M.KEV
RHO_M_CU, CP_CU = 8960.0, 385.0          # copper density kg/m^3, heat capacity J/kg/K [measured, handbook]
SIGMA_Y_CU = 250e6                       # hard-drawn copper yield, Pa [measured, handbook class; annealed ~70 MPa]

# defaults reproduce the proposer exactly
PROPOSER = dict(geom="fixed", x_s1=0.8, eps=0.25, CR_cap=None, eta_form=None, f_E=1.0, ramp=False, m_ramp=2.0,
                ret_loss=False, T1=None, eta_th=None)

CORR = {
    "pessimistic": dict(geom="spencer", x_s1=0.8, eps=0.0, CR_cap=3.6, eta_form=0.15, f_E=0.3, ramp=True,
                        m_ramp=1.0, ret_loss=True, T1=0.25, eta_th=0.03),
    "nominal": dict(geom="spencer", x_s1=0.8, eps=0.25, CR_cap=5.3, eta_form=0.3, f_E=0.5, ramp=True,
                    m_ramp=2.0, ret_loss=True, T1=0.75, eta_th=0.05),
    "optimistic": dict(geom="spencer", x_s1=0.9, eps=1.0, CR_cap=7.0, eta_form=0.6, f_E=1.0, ramp=True,
                       m_ramp=4.0, ret_loss=True, T1=0.75, eta_th=0.08),
}


def burn_E(n0, T0, V, tau_N, f_E, t_d):
    """As model.burn, plus extra energy loss so that 1/tau_E = 1/tau_N + 1/tau_c with tau_E = f_E tau_N."""
    tau_c = tau_N * f_E / (1 - f_E) if f_E < 1 else np.inf

    def rhs(t, y):
        n, T = max(y[0], 1.0), max(y[1], 0.05)
        pbr = ph.brems_rider(n, T, 1.0)
        return [-n / tau_N, -pbr / (3 * n * KEV) - T / tau_c, M.p_fus_dd(n, T) * V, pbr * V]
    sol = solve_ivp(rhs, (0, t_d), [n0, T0, 0.0, 0.0], method="LSODA", rtol=1e-8,
                    atol=[1e10, 1e-6, 1e-12, 1e-9])
    n1, T1 = sol.y[0, -1], sol.y[1, -1]
    return sol.y[2, -1], sol.y[3, -1], 3 * n1 * T1 * KEV * V, n1


def shot(p, c, t_d, spring=True):
    B, r_s, L = p["B"], p["r_s"], p["L"]
    C_B = min(p["C_B"], c["CR_cap"]) if c["CR_cap"] else p["C_B"]
    T = c["T1"] * C_B ** 0.8 if c["T1"] else p["T"]
    eta_form = c["eta_form"] or p["eta_form"]
    x_s = c["x_s1"] * C_B ** (-1.0 / (3 + c["eps"])) if c["geom"] == "spencer" else M.X_S
    beta = 1 - 0.5 * x_s ** 2
    pB = B * B / (2 * ph.MU0)
    n = beta * pB / (2 * T * KEV)
    V = np.pi * r_s ** 2 * L
    W_pk = 3 * n * T * KEV * V
    W_p0 = W_pk * C_B ** -0.8
    r_c = r_s / x_s
    E_field = pB * np.pi * (r_c ** 2 - r_s ** 2) * L * (1 + M.F_EXT)
    tau_N = p["f_tau"] * 3.2e-15 * (L / (2 * r_s)) ** 0.5 * x_s ** 0.8 * r_s ** 2.1 * n ** 0.6
    tau_E = c["f_E"] * tau_N
    f_ramp = np.exp(-p["t_ramp"] / (c["m_ramp"] * tau_E)) if c["ramp"] else 1.0
    # compression-ramp loss: the plasma reaches peak with f_ramp of its particles at the same T
    E_fus, E_br, W_end, n_end = burn_E(n * f_ramp, T, V, tau_N, c["f_E"], t_d)
    eta_ret = np.sqrt(p["eta_rt"]) if c["ret_loss"] else 1.0
    W_ret = W_end * f_ramp * (1 - C_B ** -0.8) * (1 - p["f_irr"]) * eta_ret if spring else 0.0
    t_p = 2 * p["t_ramp"] + t_d
    A_coil = 2 * np.pi * r_c * L
    delta = np.sqrt(M.RHO_CU * t_p / ph.MU0)
    E_skin = 1.13 * delta * (B * B / ph.MU0) * A_coil
    W_comp = W_pk - W_p0
    E_form = W_p0 / eta_form
    E_out = E_field + W_comp + E_form
    E_loss = (1 - p["eta_rt"]) * (E_field + W_comp) + E_skin + E_form + W_comp - W_ret
    E_abs = W_pk - W_ret
    return dict(n=n, T=T, C_B=C_B, x_s=x_s, r_c=r_c, V=V, W_pk=W_pk, W_p0=W_p0, E_field=E_field, tau=tau_N,
                tau_E=tau_E, f_ramp=f_ramp, E_fus=E_fus, E_br=E_br, W_end=W_end, W_ret=W_ret, E_skin=E_skin,
                E_form=E_form, E_out=E_out, E_loss=E_loss, E_abs=E_abs, E_wallheat=E_abs,
                E_cct=E_loss - E_abs, t_d=t_d, delta=delta, A_coil=A_coil)


def best_dwell(p, c, spring=True):
    """Same figure of merit as the proposer: dwell maximising E_fus / E_loss."""
    s0 = shot(p, c, 1e-7, spring)
    best = None
    for x in np.geomspace(0.03, 30, 41):
        s = shot(p, c, x * s0["tau"], spring)
        q = s["E_fus"] / s["E_loss"]
        if best is None or q > best[0]:
            best = (q, s)
    return best[1]


def evaluate(name, p, c, verbose=True):
    pp = dict(p, eta_th=c["eta_th"] or p["eta_th"])
    s = best_dwell(pp, c)
    with contextlib.redirect_stdout(io.StringIO()):
        r, r0 = M.ledger(name, pp, s)
    q_fus = (r["P_gross"] - r0["P_gross"]) / r["P_recirc"]
    q_sci = s["E_fus"] / s["E_abs"]
    # coil engineering: magnetic pressure, skin-layer temperature rise per shot, mean heat flux on the bore
    dT_skin = (s["E_skin"] / s["A_coil"]) / (RHO_M_CU * CP_CU * s["delta"])
    q_mean = s["E_skin"] * p["rep"] / s["A_coil"]
    p_mag = p["B"] ** 2 / (2 * ph.MU0)
    if verbose:
        print(f"--- corrected {name}: B {p['B']} T, C_B {s['C_B']:.1f}, T {s['T']:.2f} keV, x_s at peak {s['x_s']:.3f}"
              f" (coil radius {s['r_c'] * 100:.2f} cm), eta_form {c['eta_form']}, tau_E/tau_N {c['f_E']}, eta_th {pp['eta_th']}")
        print(f"  plasma: n {s['n']:.2e}, W_pk {s['W_pk']:.0f} J (formed at {s['W_p0']:.0f} J), tau_N {s['tau'] * 1e6:.2f} us,"
              f" tau_E {s['tau_E'] * 1e6:.2f} us, kept through each ramp {s['f_ramp']:.3f}")
        print(f"  dwell {s['t_d'] * 1e6:.2f} us: E_fus {s['E_fus']:.3e} J, left {s['W_end']:.0f} J, returned {s['W_ret']:.0f} J;"
              f" field {s['E_field']:.0f} J, skin {s['E_skin']:.0f} J, formation bank {s['E_form']:.0f} J, net loss {s['E_loss']:.0f} J")
        print(f"  Q_sci net {q_sci:.3e}; gross {r['P_gross'] * 1e3:.4f} kW, recirc {r['P_recirc'] * 1e3:.3f} kW,"
              f" Q_eng {r['Q_eng']:.4f} (fusion-off floor {r0['Q_eng']:.4f}; fusion-attributable {q_fus:.2e})")
        print(f"  coil: magnetic pressure {p_mag / 1e6:.0f} MPa (hard copper yield ~{SIGMA_Y_CU / 1e6:.0f}),"
              f" skin-layer rise {dT_skin:.0f} K per shot, mean bore heat flux {q_mean / 1e6:.2f} MW/m^2 at {p['rep']} Hz")
    return dict(Q_eng=r["Q_eng"], Q_sci=q_sci, floor=r0["Q_eng"], q_fus=q_fus, s=s)


if __name__ == "__main__":
    with contextlib.redirect_stdout(io.StringIO()):
        prop = {k: M.run(k, p) for k, p in M.POINTS.items()}
    print("proposer (model.py, unchanged): " + "  ".join(
        f"{k}: Q_eng {v['Q_eng']:.4f} (no spring {v['Q_eng_ns']:.4f}) Q_sci {v['Q_sci']:.2e}" for k, v in prop.items()))

    p = M.POINTS["nominal"]
    steps = [("R0  proposer physics in this code", {}),
             ("R1  eta_th 0.05", dict(eta_th=0.05)),
             ("R2  flux-consistent coil radius (Spencer)", dict(geom="spencer")),
             ("R3  tilt cap CR 5.3", dict(CR_cap=5.3)),
             ("R4  eta_form 0.3", dict(eta_form=0.3)),
             ("R5  tau_E = 0.5 tau_N", dict(f_E=0.5)),
             ("R6  ramp losses, return-path loss", dict(ramp=True, ret_loss=True)),
             ("R7  T from measured formation T (0.75 keV x CR^0.8)", dict(T1=0.75))]
    c = dict(PROPOSER)
    print("--- nominal, corrections applied cumulatively")
    for label, d in steps:
        c.update(d)
        q = evaluate("nominal", p, c, verbose=False)
        s = q["s"]
        print(f"  {label}: Q_eng {q['Q_eng']:.4f}, Q_sci {q['Q_sci']:.2e}, floor {q['floor']:.4f},"
              f" fusion-attributable {q['q_fus']:.1e}; coil r {s['r_c'] * 100:.2f} cm, field {s['E_field'] / 1e3:.1f} kJ,"
              f" net loss {s['E_loss'] / 1e3:.1f} kJ, returned {s['W_ret'] / 1e3:.2f} kJ")

    # what the spring itself is worth after the corrections: same shot with W_ret = 0
    cn = dict(CORR["nominal"])
    s_sp = best_dwell(dict(p, eta_th=0.05), cn, True)
    s_ns = shot(dict(p, eta_th=0.05), cn, s_sp["t_d"], False)
    print(f"--- spring value at the corrected nominal: net store loss {s_sp['E_loss']:.0f} J with spring,"
          f" {s_ns['E_loss']:.0f} J without ({100 * (1 - s_sp['E_loss'] / s_ns['E_loss']):.1f} % saved)")

    res = {k: evaluate(k, M.POINTS[k], CORR[k]) for k in ("pessimistic", "nominal", "optimistic")}
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.4f} Q_sci {v['Q_sci']:.2e} fusion-attributable {v['q_fus']:.1e}"
                                  for k, v in res.items()))
