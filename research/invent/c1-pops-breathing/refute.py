"""Refutation of c1-pops-breathing (wall C1). Imports the proposer's model.py unchanged and adds what it leaves out.

Run from the repo root:  .envs/sys/bin/python research/invent/c1-pops-breathing/refute.py   (a few seconds)

Corrections:
  P1 No axial well inside a magnetised electron plasma. The proposer sets n_e by the Brillouin limit, so the
     electron sphere sits in a Penning trap with B along z. Electrons that are Boltzmann along the field with a
     uniform density keep the potential constant along each field line: E_z = 0 everywhere inside the plasma.
     For a uniform rigid-rotor plasma, -e phi + m_e w_r (W_e - w_r) r^2 / 2 = const (Dubin & O'Neil, Rev. Mod.
     Phys. 71 (1999) 87, sec. II, thermal equilibrium) [measured: Penning-trap rigid-rotor equilibria]. Any
     axial field applied from outside is Debye-screened (lambda_D/a 0.002 in the proposer's own run) on the
     time 1/w_pe (about 3e-11 s), far faster than the breathing. The ions therefore see
     a 2-D radial well w_r^2 = (m_e/m_i) w_pe^2 / 2 = w_pi^2 / 2 (plus a magnetic term) and NO axial well.
     Outside the plasma the trap's own quadrupole repels ions axially toward the end electrodes, which are
     biased negative to hold the electrons. Positive ions co-located with a Penning-trap electron plasma are
     lost along B on an axial transit; that is why antihydrogen traps need nested wells (Gabrielse et al.,
     Phys. Lett. A 129 (1988) 38). The 3-D isotropic harmonic well, the precondition for the undamped
     breathing mode (Guery-Odelin 2002), does not exist in this geometry. The loss is charged as the
     replacement of N_i ions at their mean energy once per axial transit 2a / v_i [extrapolated].
  P2 The unmagnetised alternative is the original POPS (Barnes & Nebel, PoP 5 (1998) 2498; Park et al., PRL 95
     (2005) 015003): a gridded IEC with injected electrons. There is no Brillouin limit and no cyclotron
     cooling, but the electrons that make the well are lost to the grid at (1 - T_g) per pass and each carries
     about e Phi. P_inj >= N_e e Phi (1 - T_g) v_e / (4 a), with T_g 0.95 [extrapolated, IEC grid transparency
     0.90-0.98, Miley & Murali 2014, Inertial Electrostatic Confinement (IEC) Fusion, Springer, ch. 2] and
     v_e at e Phi (relativistic). Electron drag on the ions is dropped here, which favours the concept.
  P3 Larmor anisotropy (only if P1 could somehow be beaten). In the frame rotating at w_ci/2 the radial
     ion frequency is sqrt(w0^2 + w_ci^2/4) against w0 axially, so the axial and radial breathing dephase after
     about 1/(2 dw) and the 3-D compression is lost [Larmor theorem; Goldstein, Classical Mechanics].
  P4 Electrode field. The sphere surface sits 2 Phi above infinity (uniform sphere: phi(0)-phi(a) = Phi,
     phi(a) = n e a^2/(3 eps0) = 2 Phi). The electrodes must therefore hold about 2 Phi across a gap of order a.
     The practical vacuum-insulation limit at cm gaps is about 10 MV/m (Latham 1995, High Voltage Vacuum
     Insulation, Academic Press, ch. 1) [measured].
  P5 Ledger artefact. Once the ion loss is charged, the ledger turns the drive power into heat and converts it
     at eta_th. Q_eng then depends only on how many cells are packed in, not on fusion. The fusion-attributable
     Q_eng is printed beside it.
"""
import importlib.util
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("pops", os.path.join(HERE, "model.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
ph, E_CH, ME, M_D, EPS0 = M.ph, M.E_CH, M.ME, M.M_D, M.EPS0
C_LIGHT = M.C_LIGHT
T_GRID = {"pessimistic": 0.90, "nominal": 0.95, "optimistic": 0.98}
E_VAC_MAX = 10e6   # V/m, Latham 1995 practical cm-gap limit


def wci(B):
    return E_CH * B / M_D


def v_rel(E_eV, m):
    g = 1 + E_eV * E_CH / (m * C_LIGHT ** 2)
    return C_LIGHT * np.sqrt(1 - 1 / g ** 2)


def ledger(p, P_fus_cell, P_abs_cell, a):
    """Proposer's device() with the corrected per-cell powers; returns (r, r_nofusion)."""
    q = dict(P_fus=P_fus_cell, P_abs=P_abs_cell, a=a)
    r, n_cells, P_coil = M.device(p, q, "refute")
    r0, _, _ = M.device(p, dict(q, P_fus=0.0), "refute no fusion")
    return r, r0, n_cells


def main():
    print("== refute c1-pops-breathing ==")
    out = {}
    for pname, p in M.POINTS.items():
        q = M.cell(p)
        r_prop, _, _ = M.device(p, q, "proposer")
        w0, B, a = q["omega"], p["B"], q["a"]
        print(f"\n-- {pname}: proposer Q_sci {q['Q_sci']:.3g}, Q_eng {r_prop['Q_eng']:.3g}")
        print(f"   trap frequency w0 {w0:.3g} rad/s ({w0/2/np.pi:.3g} Hz); breathing is at 2 w0 = {2*w0/2/np.pi:.3g} Hz "
              f"(README prints w0/2pi as the breathing frequency)")
        # P1: Penning geometry
        w_pi2 = 3 * w0 ** 2                               # w0^2 = w_pi^2 / 3 for a uniform sphere
        w_r_pen = np.sqrt(w_pi2 / 2)
        print(f"   P1 Penning trap: radial ion well {w_r_pen:.3g} rad/s, axial ion well 0 (E_z = 0 inside, "
              f"Debye/a {q['lamD_a']:.3g}); w_ci {wci(B):.3g} rad/s")
        K = q["K"]
        v_i = np.sqrt(2 * K / M_D)
        t_ax = 2 * a / v_i
        P_ax = q["N_i"] * K / t_ax                         # replacement of every ion each axial transit
        Q1 = q["P_fus"] / (q["P_abs"] + P_ax)
        print(f"      ion mean energy {K/E_CH/1e3:.3g} keV, v_i {v_i:.3g} m/s, axial transit {t_ax:.3g} s, "
              f"axial loss {P_ax:.3g} W per cell (proposer P_abs {q['P_abs']:.3g} W)")
        # and the fusion would be lower still (no axial compression: C^2, not C^3); kept at the proposer's value
        r1, r1_0, n_cells = ledger(p, q["P_fus"], q["P_abs"] + P_ax, a)
        print(f"      Q_sci {Q1:.3g}; ledger Q_eng {r1['Q_eng']:.3g} (no-fusion {r1_0['Q_eng']:.3g}; fusion-attributable "
              f"{r1['Q_eng'] - r1_0['Q_eng']:.2g}), {n_cells:.3g} cells, array P_abs {n_cells*(q['P_abs']+P_ax)/1e3:.3g} kW")
        # P2: IEC version (no B): electron injection loss
        Tg = T_GRID[pname]
        Phi = q["Phi"]
        N_e = q["ne"] * 4 / 3 * np.pi * a ** 3
        v_e = v_rel(Phi, ME)
        P_inj = N_e * E_CH * Phi * (1 - Tg) * v_e / (4 * a)
        Q2 = q["P_fus"] / P_inj
        # Q2 ~ n_e^0.5 at fixed Phi (P_fus ~ n_e^0.5, P_inj independent of n_e): n_e for Q_sci 1
        ne_need = q["ne"] / Q2 ** 2
        print(f"   P2 IEC (no B): N_e {N_e:.3g}, v_e {v_e/C_LIGHT:.3f} c, grid T {Tg}; electron injection loss "
              f"{P_inj:.3g} W per cell; Q_sci {Q2:.3g}; n_e for Q_sci 1 at the same well {ne_need:.3g} m^-3")
        # P3: Larmor anisotropy if an axial well matched w0 existed
        w_rL = np.sqrt(w0 ** 2 + wci(B) ** 2 / 4)
        dw = w_rL - w0
        print(f"   P3 Larmor anisotropy (if an axial well w0 existed): radial {w_rL:.4g} vs axial {w0:.4g} rad/s, "
              f"delta {dw/w0:.2e}; axial/radial breathing dephase in {1/(2*dw):.3g} s = "
              f"{(1/(2*dw))*2*w0/2/np.pi:.3g} breathing periods, vs ion-ion time {1/q['nu']:.3g} s")
        # P4: electrode field
        E_req = 2 * Phi / a
        print(f"   P4 electrode field: sphere surface at 2 Phi = {2*Phi/1e3:.0f} kV, gap ~ a = {a*1e3:.2f} mm: "
              f"{E_req/1e6:.3g} MV/m (practical cm-gap limit ~{E_VAC_MAX/1e6:.0f} MV/m); "
              f"gap needed at 10 MV/m {2*Phi/E_VAC_MAX*1e3:.0f} mm against cell pitch {2*a*1e3:.1f} mm")
        out[pname] = dict(Q1=Q1, Q2=Q2, QE=r1["Q_eng"], QE0=r1_0["Q_eng"], qsci_prop=q["Q_sci"], qe_prop=r_prop["Q_eng"])

    print("\n-- summary (fusion-attributable Q_eng = ledger Q_eng minus the same ledger with P_fus = 0)")
    for pname, o in out.items():
        print(f"   {pname:12s} proposer Q_sci {o['qsci_prop']:.3g} Q_eng {o['qe_prop']:.3g} | Penning corrected Q_sci {o['Q1']:.3g}, "
              f"ledger Q_eng {o['QE']:.3g} (no-fusion {o['QE0']:.3g}, fusion part {o['QE']-o['QE0']:.2g}) | IEC Q_sci {o['Q2']:.3g}")
    return out


if __name__ == "__main__":
    main()
