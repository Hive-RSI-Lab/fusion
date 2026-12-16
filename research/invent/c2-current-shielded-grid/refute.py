"""Refutation of c2-current-shielded-grid (wall C2, grid and electrode loss).

Run from the repo root:  .envs/sys/bin/python research/invent/c2-current-shielded-grid/refute.py   (~2 s)

Imports the proposer's model.py and changes only what critique.md lists:
 F1  intercept law. For a straight wire with azimuthal field B = mu0 I / (2 pi r) the force has no
     azimuthal component, so both p_z + e A_z and the angular momentum about the wire are conserved. An ion
     starting at r = L with p_z = 0, speed v and impact parameter b reaches r = a only if
         b <= a * sqrt(1 - (I / I_crit)^2)        (derived here from the two invariants)
     so the intercept fraction is (1 - T) sqrt(1 - f_I^2), not the proposer's (1 - T)(1 - f_I) [invented].
 F2  secondary electrons: an electron leaving the wire has momentum sqrt(m_e/m_D) ~ 1/60 of the ion's, so
     its own Hull cutoff is about 2 kA. Above that the wire holds its secondaries (favourable to the
     proposer: the gamma term is dropped whenever I_w > I_crit,e).
 F3  steady cooling limit: a water-cooled bore removes at most q_max ~ 10 MW/m^2 (ITER-class swirl-tube
     divertor targets, Raffray et al. 2010, Fusion Eng. Des. 85, 93: 10 MW/m^2 steady, 20 MW/m^2 slow
     transient) [extrapolated to a 3 mm bore at -60 kV]; that caps the steady wire current.
 F4  self-pinch: n_w wires on a sphere of radius R_g each feel B_others ~ mu0 (n_w - 1) I / (4 pi R_g)
     (half the field just outside a current sheet), an inward line load w = I B_others; a meridian arch
     carries hoop compression N = w R_g, so sigma = mu0 (n_w - 1) I^2 / (4 pi A_cu), independent of R_g.
     Copper yield 69 MPa annealed, about 250-330 MPa hard drawn (Copper Development Association,
     C10100 data sheet) [measured].
 F5  pulsed mode: full insulation (f_I = 1) only in pulses, average coil heat capped by F3; beam and
     fusion run only during the pulse; the bench balance of plant runs all the time.
 F6  fusion-attributable Q_eng = (gross - gross with fusion off) / recirc: the ledger's Q_eng here is beam
     heat recycled through a small ORC, not fusion.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402
from model import ph, Concept, evaluate, Assumptions  # noqa: E402

Q_MAX = 10e6          # W/m^2, steady water-cooled heat flux (F3) [extrapolated]
SIG_Y = 300e6         # Pa, hard-drawn copper yield (F4) [measured, CDA C10100]
ME_C2 = 0.51099895e3  # keV


def electron_icrit(V_keV, L_over_a):
    pc = np.sqrt(V_keV ** 2 + 2 * V_keV * ME_C2) * 1e3 * ph.E_CH    # J (relativistic p c)
    p = pc / 2.99792458e8
    return 2 * np.pi * p / (ph.E_CH * ph.MU0 * np.log(L_over_a))


def geometry(P):
    L = np.pi * P["Rg"] / P["n_w"] * 2
    Icrit, p = M.insulation_current(P["V"], L / P["a"])
    t_wall = 0.5e-3
    A_cu = np.pi * (P["a"] ** 2 - (P["a"] - t_wall) ** 2)
    l_w = np.pi * P["Rg"]
    R_w = M.RHO_CU * l_w / A_cu
    A_bore = 2 * np.pi * (P["a"] - t_wall) * l_w            # cooled inner surface per wire
    return L, Icrit, A_cu, R_w, A_bore


def run_c(P, law="sqrt", e_insul=True, duty=1.0):
    """Proposer's chain with the F1/F2 changes; duty < 1 averages beam, fusion and coil over the pulse train."""
    V, I = P["V"], P["I"]
    E0 = V
    n_mol = P["p_Pa"] / (M.K_B * 300.0)
    lam_cx = 1.0 / (n_mol * M.sigma_cx(E0))
    L, Icrit, A_cu, R_w, A_bore = geometry(P)
    Iw = P["f_I"] * Icrit
    P_coil = P["n_w"] * Iw ** 2 * R_w * 1.5
    if law == "linear":
        T_eff = 1 - (1 - P["T"]) * max(0.0, 1 - P["f_I"])
    else:
        T_eff = 1 - (1 - P["T"]) * np.sqrt(max(0.0, 1 - P["f_I"] ** 2))
    s_grid = T_eff ** 2
    s_cx = np.exp(-2 * P["Rc"] / lam_cx)
    s = s_grid * s_cx
    N_pass = 1.0 / (1.0 - s) if s < 1 else np.inf
    ell = 2 * P["Rc"] * N_pass + P["Rc"] * (1 - s_cx) / (1 - s)
    f_end_grid = (1 - s_grid) / (1 - s)
    Y_path = n_mol * 2 * M.sigma_dd(E0 / 2) * ell
    Y_thick = M.thick_target_yield(E0, P["s_stop"])
    range_m = E0 * 1e3 / (n_mol * M.eps_stop(E0, P["s_stop"]))
    Y = Y_path if ell < 0.3 * range_m else min(Y_path, Y_thick)
    Ice = electron_icrit(V, L / P["a"])
    if e_insul:
        g_eff = 0.0 if Iw >= Ice else P["gamma"] * f_end_grid
    else:
        g_eff = P["gamma"] * f_end_grid * (1 - P["f_I"])
    E_per_ion = E0 * 1e3 * ph.E_CH * (1 + g_eff)
    Qsci = Y * M.E_DD / E_per_ion
    ions = I / ph.E_CH / (1 + g_eff)
    P_beam = I * V * 1e3 * duty
    P_fus = ions * Y * M.E_DD * duty
    P_coil_avg = P_coil * duty
    bop = {k: v * 1e-3 for k, v in M.BOP_KW.items()}
    c = Concept(P_fus=P_fus * 1e-6, f_n=M.F_N_DD, M_n=1.0, P_heat=P_beam * 1e-6, eta_heat=0.85,
                superconducting=False, P_coil_resistive=P_coil_avg * 1e-6, R_eq=P["Rc"] * 2, eta_th=P["eta_th"],
                extra_recirc=bop, name="refute")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    c.P_fus = 0.0
    r0 = evaluate(c, Assumptions(P_site_ref=0.0))
    Q_fus = (r["P_gross"] - r0["P_gross"]) / r["P_recirc"]
    sigma = ph.MU0 * (P["n_w"] - 1) * Iw ** 2 / (4 * np.pi * A_cu)
    I_steady = np.sqrt(Q_MAX * A_bore / (R_w * 1.0))       # per wire, bore heat flux cap
    return dict(Q_eng=r["Q_eng"], Q_floor=r0["Q_eng"], Q_fus=Q_fus, Q_sci=Qsci, P_fus=P_fus, P_coil=P_coil,
                Icrit=Icrit, Iw=Iw, Ice=Ice, T_eff=T_eff, N=N_pass, sigma=sigma, I_steady=I_steady,
                P_beam=P_beam, A_bore=A_bore, R_w=R_w)


def line(tag, x):
    print(f"  {tag:46s} Q_sci {x['Q_sci']:.3e}  Q_eng {x['Q_eng']:.3e}  (fusion-attributable {x['Q_fus']:.1e})"
          f"  coil {x['P_coil'] / 1e3:9.3g} kW  passes {x['N']:.3g}")


if __name__ == "__main__":
    out = {}
    for name, P in M.POINTS.items():
        print(f"=== {name}")
        ref = M.run(name, P, verbose=False)
        lin = run_c(P, law="linear", e_insul=False)
        assert abs(lin["Q_eng"] / ref["Q_eng"] - 1) < 1e-9 and abs(lin["Q_sci"] / ref["Q_sci"] - 1) < 1e-9
        line("proposer (reproduced)", lin)
        plain = run_c(dict(P, f_I=0.0), law="sqrt", e_insul=True)
        line("plain grid, coil off", plain)
        c1 = run_c(P, law="sqrt", e_insul=True)
        line(f"F1+F2 at proposer f_I {P['f_I']}", c1)
        print(f"    wire {c1['Iw'] / 1e3:.1f} kA vs electron cutoff {c1['Ice'] / 1e3:.2f} kA; T_eff {c1['T_eff']:.4f};"
              f" pinch hoop stress {c1['sigma'] / 1e6:.0f} MPa (yield {SIG_Y / 1e6:.0f}); steady cooling cap"
              f" {c1['I_steady'] / 1e3:.2f} kA/wire = f_I {c1['I_steady'] / c1['Icrit']:.3f}")
        # F3: steady operation at the cooling cap
        f_st = min(P["f_I"], c1["I_steady"] / c1["Icrit"])
        st = run_c(dict(P, f_I=f_st), law="sqrt", e_insul=True)
        line(f"F3 steady, cooling-capped f_I {f_st:.3f}", st)
        # F4: stress-capped f_I (any mode)
        f_sy = np.sqrt(SIG_Y / (c1["sigma"] / P["f_I"] ** 2)) if P["f_I"] > 0 else 1.0
        sy = run_c(dict(P, f_I=min(1.0, f_sy)), law="sqrt", e_insul=True)
        line(f"F4 stress-capped f_I {min(1.0, f_sy):.3f}", sy)
        # F5: pulsed full insulation, duty set by the average cooling cap
        full = run_c(dict(P, f_I=1.0), law="sqrt", e_insul=True)
        D = min(1.0, P["n_w"] * Q_MAX * full["A_bore"] / (full["P_coil"] / 1.5))
        pu = run_c(dict(P, f_I=1.0), law="sqrt", e_insul=True, duty=D)
        line(f"F5 pulsed f_I 1 at duty {D:.2e} (stress ignored)", pu)
        print(f"    full insulation: coil {full['P_coil'] / 1e6:.1f} MW in pulse, pinch stress {full['sigma'] / 1e6:.0f} MPa,"
              f" Q_sci {full['Q_sci']:.3e} (proposer ceiling {ref['Q_ceiling']:.3e})")
        out[name] = dict(prop=ref, plain=plain, c1=c1, st=st, sy=sy, pu=pu, full=full)
    n = out["nominal"]
    print("SUMMARY corrected nominal (F1+F2+F4, stress-capped):"
          f" Q_sci {n['sy']['Q_sci']:.2e}, Q_eng {n['sy']['Q_eng']:.2e} (fusion-attributable {n['sy']['Q_fus']:.1e});"
          f" pulsed best Q_eng {n['pu']['Q_eng']:.2e} (fusion {n['pu']['Q_fus']:.1e});"
          f" coil-off plain fusor floor {n['plain']['Q_eng']:.2e} (fusion {n['plain']['Q_fus']:.1e})")
    lo = min(v["sy"]["Q_fus"] for v in out.values())
    hi = max(v["plain"]["Q_eng"] for v in out.values())
    print(f"RANGE Q_eng: fusion-attributable low {lo:.1e} ... coil-off recycled-heat ceiling {hi:.2e}")
