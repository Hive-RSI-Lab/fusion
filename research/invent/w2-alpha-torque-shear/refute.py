"""Refutation of w2-alpha-torque-shear (wall W2, round r1). Imports the proposer's model.py unchanged and the
corrected whole-plant solver solve_cd from research/invent/w2-tuned-tail-icrf/refute.py (FWCD kept as Sorbom
2015 Sec. 3.3 has it, Troyon cap beta_N <= 4 l_i = 2.68). Corrections listed in critique.md.

Main correction (energy-momentum of a single wave): a resonant wave of frequency omega and toroidal mode
number n_phi exchanges energy and canonical toroidal momentum with any particle in the fixed ratio
dE/dP_phi = omega/n_phi (resonance condition omega - n_phi omega_phi - l omega_b = 0; Fisch & Rax 1992,
PRL 69, 612 use the same diffusion-path constraint for alpha channelling) [measured physics]. So the share of
the wave's momentum that damps outside the confinement zone (1 - f_core_damp), which is the only share that
leaves a net core torque, carries the same share of the channelled alpha energy P_ch out with it. The
proposer books P_ch as fully "re-deposited in the plasma by the wave" and charges only f_hot P_alpha.
The corrected alpha heating loss is f_hot P_alpha + (1 - f_core_damp) P_ch.

Run from the repo root:  .envs/sys/bin/python research/invent/w2-alpha-torque-shear/refute.py
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as at  # noqa: E402  (puts w2-tuned-tail-icrf and common on the path)
_spec = importlib.util.spec_from_file_location(
    "w2_tuned_tail_refute", os.path.join(HERE, "..", "w2-tuned-tail-icrf", "refute.py"))
tref = importlib.util.module_from_spec(_spec)   # the tuned-tail refutation; provides solve_cd
_spec.loader.exec_module(tref)
from arc_h import E, lg  # noqa: E402

solve_cd = tref.solve_cd

# Refuted parameter sets: proposer's physics inputs, plus my plant-side choices.
NOM = dict(at.NOMINAL, name="refuted nominal", beta_N_max=tref.BETA_TROYON, axis="prop", waves=1)
PES = dict(at.PESS, name="refuted pessimistic", beta_N_max=2.59, axis="prop", waves=1)
OPTI = dict(at.OPT, name="refuted optimistic", beta_N_max=2.8, axis="fixed", waves=1)


def plant(cs, o=None):
    """o: output of the proposer's chain (h, P_ch, P_hot). waves=1: single-wave energy-momentum link;
    waves=2: a second, low-frequency mode carries the momentum (omega/n ~ 0) so no energy leaves with it
    [invented: no such two-wave design exists for ARC; Herrmann & Fisch 1997 PRL 79 1495 proposed multi-wave
    channelling for energy, not for torque, citation not re-checked in this round]."""
    o = o or at.chain(cs)
    lost = o["P_hot"] + (1 - cs["f_core_damp"]) * o["P_ch"] * (cs["waves"] == 1)
    r, d = solve_cd(o["h"], cs["beta_N_max"], P_extra=cs["P_seed"], alpha_heat_loss=lost, axis=cs["axis"],
                    name=cs["name"])
    return r, d, o, lost


def report(cs):
    r, d, o, lost = plant(cs)
    om_n = o["P_ch"] * 1e6 / o["torque_gross"]                  # rad/s, = omega/n_phi of the wave
    print(f"\n===== {cs['name']} (bN<= {cs['beta_N_max']:.2f}, waves {cs['waves']}, on-axis {cs['axis']}) =====")
    print(f"  proposer chain: h {o['h']:.4f}, Mach {o['M']:.3f}, omega_E/gamma_ITG {o['om_E']/o['gam_itg']:.3f}, "
          f"P_ch {o['P_ch']:.1f} MW, gross torque {o['torque_gross']:.1f} N m, net {o['torque']:.1f} N m")
    print(f"  wave phase-velocity ratio omega/n_phi = P_ch / torque_gross = {om_n:.2e} rad/s "
          f"-> n_phi {2*np.pi*50e6/om_n:.0f} at 50 MHz, {2*np.pi*100e6/om_n:.0f} at 100 MHz")
    print(f"  alpha heating lost: f_hot P_alpha {o['P_hot']:.1f} MW + edge-damped wave energy "
          f"{lost - o['P_hot']:.1f} MW = {lost:.1f} MW")
    print(f"  plant: Ip {d['Ip']:.2f}, bN {d['beta_N']:.2f}, P_LH {d['P_LH']:.1f}, P_FW {d['P_FW']:.1f}, "
          f"seed {d['P_extra']:.1f}, bulk top-up {d['P_add']:.1f} MW -> Q_eng {r['Q_eng']:.3f}")
    r0 = solve_cd(1.0, cs["beta_N_max"], axis=cs["axis"])[0]["Q_eng"]
    print(f"  ARC alone at the same cap: {r0:.3f}")
    return r["Q_eng"]


if __name__ == "__main__":
    q_prop = {cs["name"]: at.chain(cs)["sol"][0]["Q_eng"] for cs in (at.NOMINAL, at.PESS, at.OPT)}
    print("proposer:", {k: round(v, 3) for k, v in q_prop.items()})

    print("\nStep-by-step from the proposer's nominal:")
    o = at.chain(at.NOMINAL)
    steps = [
        ("FWCD kept, seed extra, bN<=3.0, 2 waves", dict(NOM, beta_N_max=3.0, waves=2)),
        ("+ Troyon cap bN<=2.68", dict(NOM, waves=2)),
        ("+ single-wave energy loss", dict(NOM)),
    ]
    print(f"  {'proposer (arc_h.solve)':42s} Q_eng {q_prop['nominal']:.3f}")
    for lab, cs in steps:
        print(f"  {lab:42s} Q_eng {plant(cs, o)[0]['Q_eng']:.3f}")

    out = {cs["name"]: report(cs) for cs in (NOM, PES, OPTI)}

    print("\nTwo-wave variant (momentum carried by a separate omega/n ~ 0 mode, energy damped in the core) [invented]:")
    for cs in (NOM, PES, OPTI):
        print(f"  {cs['name']:22s} Q_eng {plant(dict(cs, waves=2))[0]['Q_eng']:.3f}")
    print("  optimistic two-wave at bN<=3.0:", round(plant(dict(OPTI, waves=2, beta_N_max=3.0))[0]["Q_eng"], 3))

    print("\nc_M sensitivity (counter- vs co-rotation calibration) at refuted nominal:")
    for c in (0.0, 0.1, 0.3, 0.5, 1.0):
        print(f"  c_M {c:.1f}: Q_eng {plant(dict(NOM, c_M=c))[0]['Q_eng']:.3f}")
    print("\nBest case under the corrected solver: f_core_damp swept (energy loss tracks momentum lost), opt inputs, bN<=2.8")
    for f in (0.0, 0.1, 0.3, 0.5, 0.7, 0.9):
        r, d, oo, lost = plant(dict(OPTI, f_core_damp=f))
        print(f"  f_core_damp {f:.1f}: h {oo['h']:.4f}, lost {lost:5.1f} MW, Q_eng {r['Q_eng']:.3f}")
    print("\nSummary corrected Q_eng:", {k: round(v, 3) for k, v in out.items()})
