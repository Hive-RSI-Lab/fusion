"""Refutation of c2-kingdon-counterorbit (wall C2, grid and electrode loss).

Run from the repo root:  .envs/sys/bin/python research/invent/c2-kingdon-counterorbit/refute.py   (~1 s)

Imports the proposer's model.py and changes only what critique.md lists:
 K1  virial theorem. The vacuum potential energy of a deuteron is U(r) = e Phi ln(r/R) / ln(R/r_w) (wall 0,
     wire -Phi), so r dU/dr = e Phi / ln(R/r_w) is the same at every radius and the virial theorem gives the
     time-averaged kinetic energy of EVERY bound orbit exactly:  <E_kin> = e Phi / (2 ln(R/r_w)).
     kappa is therefore 1/(2 ln(R/r_w)) = 0.109 / 0.128 / 0.094 at the three points, not the
     proposer's 0.4 / 0.5 / 0.6 [invented]. (Goldstein, Classical Mechanics, 3rd ed., sec. 3.4, virial
     theorem for a power-law or log potential; the circular-orbit case m v^2 = e Phi / ln(R/r_w) checks it.)
 K2  wall loss. A circular orbit at r_o is bound to the grounded wall by only
         E_b = e Phi (ln(R/r_o) - 1/2) / ln(R/r_w)
     (0.049 e Phi at r_o = R/2, against <E_kin> = 0.128 e Phi). Energy scattering moves an ion over E_b to
     the wall or the end plates. The proposer's model has no wall channel at all; only angular-momentum
     scattering into the wire loss cone. Energy-diffusion time to cross E_b:
         tau_wall ~ (E_b / <E_kin>)^2 / (nu_counter + nu_co)        [extrapolated, order unity]
     (equal-mass energy exchange runs at the 90-degree deflection rate; NRL Plasma Formulary 2019, p. 31).
     The orbit radius r_o is then chosen to maximise 1/(1/tau_wire + 1/tau_wall) (favourable to the
     proposer). Each wall loss is booked at the proposer's per-ion cost e Phi (1 + gamma): the ion that
     gained energy leaves, its partner sinks and ends on the wire.
 K3  fusion-attributable Q_eng = (gross - gross with fusion off) / recirc. The optimistic Q_eng of 4e-3 is
     field-emission heat put in by the supply and taken back out by the ORC.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402
from model import ph, Concept, evaluate, Assumptions  # noqa: E402


def kappa_virial(P):
    return 1.0 / (2.0 * np.log(P["R"] / P["r_w"]))


def corrected(P, wall=True, ro_frac=None):
    """Proposer's physics with kappa from the virial theorem and (optionally) the wall energy-loss channel."""
    Pk = dict(P, kappa=kappa_virial(P))
    x = M.physics(Pk)
    lnR = np.log(P["R"] / P["r_w"])
    nu = x["nu_counter"] + x["nu_co"]
    best = None
    grid = [ro_frac] if ro_frac else np.geomspace(1.5 * P["r_w"] / P["R"], 0.95, 400)
    for fr in grid:
        r_o = fr * P["R"]
        tau_wire = np.log(r_o / P["r_w"]) / nu
        Eb_over_T = 2.0 * (np.log(P["R"] / r_o) - 0.5)
        if Eb_over_T <= 0:
            continue
        tau_wall = Eb_over_T ** 2 / nu if wall else np.inf
        tau_c = 1.0 / (1.0 / tau_wire + 1.0 / tau_wall)
        if best is None or tau_c > best[0]:
            best = (tau_c, fr, tau_wire, tau_wall, Eb_over_T)
    tau_c, fr, tau_wire, tau_wall, EbT = best
    eV = P["Phi"] * 1e3 * ph.E_CH
    g, k = P["gamma"], Pk["kappa"]
    E_coul = eV * (1 + g)
    E_cx = eV * (1 + g * (1 - k))
    p_loss = E_coul / tau_c + E_cx / x["tau_cx"] + E_cx * x["nu_ionz"]
    Qsci = 0.5 * x["nu_fus"] * M.E_DD / p_loss
    Qcoul = 0.5 * x["nu_fus"] * tau_c * M.E_DD / E_coul
    P_ion = x["N_ions"] * p_loss
    P_fus = 0.5 * x["nu_fus"] * x["N_ions"] * M.E_DD
    bop = {kk: v * 1e-3 for kk, v in M.BOP_KW.items()}
    bop["field emission from the wire (supply side)"] = x["P_fe"] / 0.85 * 1e-6
    c = Concept(P_fus=P_fus * 1e-6, f_n=M.F_N_DD, M_n=1.0, P_heat=P_ion * 1e-6, eta_heat=0.85,
                superconducting=False, R_eq=2 * P["R"] if P["L"] < 2 * P["R"] else P["L"], eta_th=P["eta_th"],
                extra_thermal=x["P_fe"] * 1e-6, extra_recirc=bop, name="refute")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    c.P_fus = 0.0
    r0 = evaluate(c, Assumptions(P_site_ref=0.0))
    return dict(kappa=k, E_ion=x["E_ion"], sig=x["sig"], tau_c=tau_c, ro_frac=fr, tau_wire=tau_wire,
                tau_wall=tau_wall, EbT=EbT, tau_cx=x["tau_cx"], Qsci=Qsci, Qcoul=Qcoul, P_fus=P_fus, P_ion=P_ion,
                P_fe=x["P_fe"], Q_eng=r["Q_eng"], Q_floor=r0["Q_eng"],
                Q_fus=(r["P_gross"] - r0["P_gross"]) / r["P_recirc"], n=x["n"])


if __name__ == "__main__":
    out = {}
    for name, P in M.POINTS.items():
        ref = M.run(name, P, verbose=False)
        xp = M.physics(P)
        k1 = corrected(P, wall=False, ro_frac=0.5)
        k2 = corrected(P, wall=True)
        out[name] = (ref, k1, k2)
        print(f"=== {name}: Phi {P['Phi']:.0f} kV, ln(R/r_w) {np.log(P['R'] / P['r_w']):.2f}")
        print(f"  proposer : kappa {P['kappa']:.3f}, E_ion {xp['E_ion']:.1f} keV, tau_coul {xp['tau_coul']:.3e} s,"
              f" Q_sci {ref['Q_sci']:.3e} (Coulomb ceiling {ref['Q_coul']:.3e}), P_fus {ref['P_fus']:.3e} W,"
              f" Q_eng {ref['Q_eng']:.3e}")
        print(f"  K1 virial: kappa {k1['kappa']:.3f}, E_ion {k1['E_ion']:.1f} keV, sigma_DD {k1['sig']:.2e} m^2,"
              f" tau {k1['tau_c']:.3e} s, Q_sci {k1['Qsci']:.3e} (ceiling {k1['Qcoul']:.3e}), P_fus {k1['P_fus']:.3e} W")
        print(f"  K1+K2 wall: best r_o/R {k2['ro_frac']:.3f}, E_b/<E_kin> {k2['EbT']:.2f}, tau_wire {k2['tau_wire']:.3e} s,"
              f" tau_wall {k2['tau_wall']:.3e} s -> tau {k2['tau_c']:.3e} s (cx {k2['tau_cx']:.3e} s)")
        print(f"     Q_sci {k2['Qsci']:.3e} (Coulomb ceiling {k2['Qcoul']:.3e}), P_fus {k2['P_fus']:.3e} W,"
              f" Q_eng {k2['Q_eng']:.3e} (floor {k2['Q_floor']:.3e}, fusion-attributable {k2['Q_fus']:.1e});"
              f" FE {k2['P_fe']:.3g} W")
    print("--- corrected density-free Coulomb ceiling vs supply voltage (nominal geometry, f_s 1, gamma 0, no gas)")
    base = M.POINTS["nominal"]
    for Phi in (100.0, 200.0, 400.0, 800.0, 1600.0):
        k = corrected(dict(base, Phi=Phi, f_s=1.0, gamma=0.0, p_Pa=1e-30))
        print(f"  Phi {Phi:6.0f} kV  E_ion {k['E_ion']:6.1f} keV  Q_sci ceiling {k['Qcoul']:.3e}"
              f"  (no wall channel {corrected(dict(base, Phi=Phi, f_s=1.0, gamma=0.0, p_Pa=1e-30), wall=False, ro_frac=0.5)['Qcoul']:.3e})")
    n = out["nominal"][2]
    print(f"SUMMARY corrected nominal Q_sci {n['Qsci']:.2e}, Q_eng {n['Q_eng']:.2e} (fusion-attributable {n['Q_fus']:.1e});"
          f" pessimistic Q_eng {out['pessimistic'][2]['Q_eng']:.2e} Q_sci {out['pessimistic'][2]['Qsci']:.2e};"
          f" optimistic Q_eng {out['optimistic'][2]['Q_eng']:.2e} (fusion {out['optimistic'][2]['Q_fus']:.1e})"
          f" Q_sci {out['optimistic'][2]['Qsci']:.2e}")
