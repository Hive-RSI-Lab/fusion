"""Refutation of w4-inductive-ignited-arc (W4, round r1).

Reuses the proposer's model.run() unchanged and adds the energy channels the inductive ARC creates
but the model does not charge:

  1. Flat-top MHD control by ECCD (sawteeth and NTMs). Removing LHCD leaves a monotonic inductive
     q-profile with q0 < 1, so sawteeth exist and seed 3/2 and 2/1 NTMs. The ITER baseline and
     EU-DEMO inductive scenarios both carry ECCD for this in flat-top. The proposer's 5 MW ICRF
     "burn control" cannot stabilise NTMs (it drives no localised current). ECCD is charged at
     plant.py's ECRH wall-plug 0.35, not at the ICRF 0.70.
  2. Flux used while heating to burn. After the current ramp the plasma is still at a few keV, with
     little bootstrap current and a resistance (T^-1.5) several times the burn value. Ejima's 0.45
     covers the current ramp only, so this flux comes out of the flat-top.
  3. H-mode access power. Martin 2008 P_LH at the inductive machine's size is about 50-66 MW, far
     above the 13.6 MW ICRF the model keeps for burn access, so the access phase needs more power.
     That energy is charged at the ICRF wall-plug.
  4. CS AC loss. The model uses 1e-3 of the swing energy [invented]. The estimate here is REBCO
     hysteresis in the perpendicular-field share of the winding.

Implementation: corrections 1-3 enter through the proposer's own case keys, and the thermal
over-credit from charging ECCD through P_ctrl is then removed. Corrections 1 and 3 use P_ctrl and
P_IC_ramp, both charged at eta_IC 0.70 inside run(), so P_ctrl is inflated by eta_IC/eta_EC to give
the right electricity and extra_thermal is cut by the inflated part. Correction 2 enters as an added
Ejima-like coefficient, and correction 4 as ac_frac.

Run from the repo root:  .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/refute.py
"""
import copy
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as m          # noqa: E402  (puts common/ and reactor/ on the path)
import ledger as lg        # noqa: E402

MU0 = m.MU0


# ------------------------------------------------------------------ 2. burn-access flux
def burn_access_flux(case, R0=4.35, T_start=4.0, f_bs_start=0.25, N=60):
    """Flux (Wb) used during t_burn_access while T_avg rises from T_start to the burn value and the
    bootstrap fraction rises with beta_p. Linear ramps in time [invented shape]; resistance from the
    proposer's Sauter model. Returned also as an Ejima-like coefficient C = phi / (mu0 R0 Ip), which is
    nearly independent of R0 because R_p ~ R0 at fixed a."""
    p = dict(m.ARC)
    p.update(case)
    t = np.linspace(0, 1, N)
    T = T_start + (p["T_avg"] - T_start) * t
    fbs = f_bs_start + (p["f_bs"] - f_bs_start) * t
    V = np.array([m.plasma_resistance(R0, p["a"], p["kappa_a"], p["n_avg"], Ti, p["Zeff"])[0]
                  * p["Ip"] * 1e6 * (1 - fb) for Ti, fb in zip(T, fbs)])
    phi = np.trapezoid(V, t) * p["t_burn_access"]
    return phi, phi / (MU0 * R0 * p["Ip"] * 1e6), V[0]


# ------------------------------------------------------------------ 3. H-mode threshold
def p_lh_martin(n20, B, S):
    """Martin et al., J. Phys. Conf. Ser. 123, 012033 (2008), Eq. 3 (MW; n in 1e20 m^-3, B in T, S in m^2)."""
    return 0.0488 * n20 ** 0.717 * B ** 0.803 * S ** 0.941


def surface(R0, a, kappa):
    return 4 * np.pi ** 2 * R0 * a * np.sqrt((1 + kappa ** 2) / 2)


# ------------------------------------------------------------------ 4. CS AC loss
def cs_ac_frac(W_cs, h, r_o, r_i, B, w_tape=4e-3, f_perp=0.2, ic_over_iop=2.0):
    """REBCO hysteresis per full +B -> -B -> +B cycle, thin strip in high perpendicular field:
    Q per metre ~ Ic * w * dB (Brandt & Indenbom, Phys. Rev. B 48, 12893 (1993), high-field limit)
    [extrapolated]. Total tape-metres = (ampere-turns x mean circumference) / I_op, so
    Q_total ~ NI * circ * w * dB * (Ic/I_op) * f_perp, with f_perp the share of the winding that sees
    a perpendicular field (solenoid body field is mostly parallel to the tape face; ends are not)
    [invented 0.1-0.3]. Returned as a fraction of the 2 W_cs swing energy, the model's ac_frac."""
    NI = B * h / MU0
    circ = 2 * np.pi * 0.5 * (r_o + r_i)
    Q = NI * circ * w_tape * (2 * B) * ic_over_iop * f_perp
    return Q / (2 * W_cs), Q


def corrected(case, P_ec=7.5, eta_ec=0.35, P_access=50.0, T_start=4.0, f_perp=0.2, label="", verbose=False):
    eta_ic = case["eta_IC"]
    phi_acc, dC, V0 = burn_access_flux(case, T_start=T_start)
    t_ramp = case["Ip"] / case["dIdt"] if "Ip" in case else m.ARC["Ip"] / case["dIdt"]
    t_up = t_ramp + case["t_burn_access"]
    # ramp heating: proposer's 13.6 MW during the current ramp, P_access during burn access
    P_ramp_eff = (case["P_IC_ramp"] * t_ramp + max(P_access, case["P_IC_ramp"]) * case["t_burn_access"]) / t_up
    # first pass for the CS geometry, then the AC-loss fraction from it
    c0 = dict(case, C_ejima=case["C_ejima"] + dC, P_IC_ramp=P_ramp_eff,
              P_ctrl=case["P_ctrl"] + P_ec * eta_ic / eta_ec, name=label)
    b0 = m.run(c0, verbose=False)[0][0]
    ac, Q_ac = cs_ac_frac(b0["W_cs"], b0["h_cs"], b0["r_o"], b0["r_i"], case["B_cs"], f_perp=f_perp)
    c1 = dict(c0, ac_frac=max(ac, case["ac_frac"]))
    best, Hr, _ = m.run(c1, verbose=False)
    b, r, con = best
    # remove the thermal over-credit: run() put P_ec*eta_ic/eta_ec MW into the plasma, the plasma gets P_ec
    over = P_ec * (eta_ic / eta_ec - 1.0) * (b["t_flat"] + case["t_down"]) / b["tc"]
    con = copy.deepcopy(con)
    con.extra_thermal -= over
    # relabel the heating line so the ECCD share is visible
    E_ec_el = P_ec / eta_ec * (b["t_flat"] + case["t_down"]) / b["tc"]
    con.extra_recirc["heating (ramp + burn control)"] -= E_ec_el
    con.extra_recirc["flat-top ECCD (sawtooth/NTM)"] = E_ec_el
    rr = lg.evaluate(con)
    out = dict(Q=rr["Q_eng"], R0=b["R0"], t_flat=b["t_flat"], duty=b["duty"], phi_acc=phi_acc, dC=dC, V0=V0,
               ac=c1["ac_frac"], Q_ac=Q_ac, P_ramp_eff=P_ramp_eff, E_ec_el=E_ec_el, recirc=rr["P_recirc"]
               if "P_recirc" in rr else None, res=rr)
    if verbose:
        print(f"\n===== {label} =====")
        print(f"  burn-access flux {phi_acc:.1f} Wb (V_loop at start {V0*1e3:.0f} mV) -> Ejima-like +{dC:.2f}")
        print(f"  ramp heating effective {P_ramp_eff:.1f} MW over {t_up:.0f} s (access at {P_access:.0f} MW)")
        print(f"  CS AC loss {Q_ac/1e6:.0f} MJ per cycle at 20 K -> ac_frac {c1['ac_frac']:.4f}")
        print(f"  flat-top ECCD {P_ec:.1f} MW absorbed at {eta_ec:.2f} -> {E_ec_el:.1f} MWe cycle-average")
        print(f"  best R0 {b['R0']:.2f} m, flat-top {b['t_flat']/3600:.2f} h, duty {b['duty']:.3f}")
        print("  " + lg.report(rr).replace("\n", "\n  "))
    return out


if __name__ == "__main__":
    q_prop = {c["name"]: m.run(c, verbose=False)[0][1]["Q_eng"] for c in (m.BASE, m.PESS, m.OPT)}
    print("Proposer (reproduced):", {k: round(v, 2) for k, v in q_prop.items()})

    # H-mode threshold at the proposer's nominal size
    for R0 in (3.3, 4.35):
        S = surface(R0, m.ARC["a"], m.ARC["kappa_a"])
        print(f"Martin 2008 P_LH at R0 {R0}: S {S:.0f} m2, n20 0.85 -> {p_lh_martin(0.85, 9.2, S):.0f} MW, "
              f"n20 1.3 -> {p_lh_martin(1.3, 9.2, S):.0f} MW (proposer keeps 13.6 MW ICRF)")

    # ECCD for NTM control: I_cd ~ 1-3 % of Ip at the q=3/2, 2 surfaces, off-axis gamma20 0.10-0.20
    for f_I, gam in [(0.01, 0.20), (0.02, 0.12), (0.03, 0.10)]:
        P = 1.3 * 4.35 * f_I * 7.8 / gam
        print(f"NTM ECCD estimate: I_cd {f_I*100:.0f}% of Ip, gamma20 {gam:.2f} -> {P:.1f} MW absorbed")

    print("\nOne correction at a time on the proposer's nominal case:")
    one = [
        ("flux to burn only", dict(P_ec=0.0, P_access=13.6, f_perp=0.0)),
        ("H-mode access 50 MW only", dict(P_ec=0.0, P_access=50.0, f_perp=0.0, T_start=14.0)),
        ("CS AC loss only (f_perp 0.2)", dict(P_ec=0.0, P_access=13.6, f_perp=0.2, T_start=14.0)),
        ("ECCD 7.5 MW only", dict(P_ec=7.5, P_access=13.6, f_perp=0.0, T_start=14.0)),
    ]
    for nm, kw in one:
        o = corrected(m.BASE, label=nm, **kw)
        print(f"  {nm:30s}: Q_eng {o['Q']:.2f}  (flat-top {o['t_flat']/3600:.2f} h, R0 {o['R0']:.2f})")

    nom = corrected(m.BASE, P_ec=7.5, eta_ec=0.35, P_access=50.0, T_start=4.0, f_perp=0.2,
                    label="corrected nominal (proposer nominal + all four)", verbose=True)
    low = corrected(m.PESS, P_ec=15.0, eta_ec=0.30, P_access=66.0, T_start=3.0, f_perp=0.3,
                    label="corrected low (proposer pessimistic + ECCD 15 MW at 0.30)", verbose=True)
    low_b = corrected(m.BASE, P_ec=15.0, eta_ec=0.30, P_access=66.0, T_start=3.0, f_perp=0.3,
                      label="corrected low-on-nominal (nominal plasma, ECCD 15 MW at 0.30)", verbose=True)
    high = corrected(m.BASE, P_ec=3.0, eta_ec=0.45, P_access=50.0, T_start=5.0, f_perp=0.1,
                     label="corrected high (proposer nominal, ECCD 3 MW at 0.45)", verbose=True)

    # ECCD level at which the corrected nominal falls to the bar
    lo, hi = 0.0, 60.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        q = corrected(m.BASE, P_ec=mid)["Q"]
        lo, hi = (mid, hi) if q > lg.BAR_Q_ENG else (lo, mid)
    print(f"\nFlat-top ECCD (at 0.35) that drops the corrected nominal to the bar: {lo:.1f} MW absorbed")
    print("ECCD scan on corrected nominal:")
    for P in (0, 3, 5, 7.5, 10, 15, 20, 30):
        print(f"  P_ec {P:5.1f} MW -> Q_eng {corrected(m.BASE, P_ec=P)['Q']:.2f}")

    print("\nSummary corrected Q_eng: nominal {:.2f}, low {:.2f} (pessimistic plasma) / {:.2f} (nominal plasma), "
          "high {:.2f}".format(nom["Q"], low["Q"], low_b["Q"], high["Q"]))
