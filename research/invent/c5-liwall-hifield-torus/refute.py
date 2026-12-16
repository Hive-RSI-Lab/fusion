"""Refutation of c5-liwall-hifield-torus (wall C5 refuter, round c1).

Run from the repo root:  .envs/sys/bin/python research/invent/c5-liwall-hifield-torus/refute.py   (~3 s)

Imports the proposer's model.py unchanged. Corrections (critique.md gives sources):
  F1  H factor: TFTR lithium supershots reached about 2 to 3 times the L-mode (ITER89-P) time; IPB98(y,2) is an
      H-mode scaling already about 2x L-mode, so the cited evidence supports H98 ~ 1 to 1.5, not 2 (and 4 is
      invented). LTX-beta's 2-4x over scalings is at Te 0.3-0.4 keV, ne ~ 1e19, a 0.4 m device.
  F2  charged-product deposition: 3 MeV proton poloidal gyroradius vs a = 0.2 m -> f_dep 0.3-0.5, not 0.7.
  F3  LHCD wall plug: CW klystron at 5-8 GHz (~0.5) x transmission/coupling (~0.7) x supply (~0.9) ~ 0.30.
  F4  checks the 0-D model does not enforce: LH accessibility and the 2 f_LH density limit at 8.9e20 m^-3,
      exhaust P_sep/R against the ITER design value (~15 MW/m), first-wall load, HTS life, inductive flux.
"""
import importlib.util
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("liwall_model", os.path.join(HERE, "model.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
ph = M.ph
E, ME, MD, EPS0 = ph.E_CH, 9.109e-31, 2.014 * ph.AMU, 8.854e-12


def lh_checks(ne, B, f_GHz=8.0):
    w = 2 * np.pi * f_GHz * 1e9
    wpe = np.sqrt(ne * E ** 2 / (EPS0 * ME))
    wce = E * B / ME
    wpi = np.sqrt(ne * E ** 2 / (EPS0 * MD))
    wlh = wpi / np.sqrt(1 + wpe ** 2 / wce ** 2)
    nacc = wpe / wce + np.sqrt(max(1 + wpe ** 2 / wce ** 2 - wpi ** 2 / w ** 2, 0))
    return wlh / (2 * np.pi * 1e9), nacc


def checks(p, s):
    R, a, kap = M.GEOM["R"], M.GEOM["a"], M.GEOM["kappa"]
    f_lh, nacc = lh_checks(s["ne"], p["B"])
    S_wall = 4 * np.pi ** 2 * R * a * np.sqrt((1 + kap ** 2) / 2)
    P_sep = s["P_abs"] + s["P_dep"] - s["P_br"] - s["P_syn"]
    Bp = ph.MU0 * s["Ip"] * 1e6 / (2 * np.pi * a * np.sqrt((1 + kap ** 2) / 2))
    rho_p = np.sqrt(2 * 1.6726e-27 * 3.02 * ph.MEV) / (E * Bp)
    # inductive flux to ramp the current: internal+external inductance and Ejima resistive term (C_E 0.4)
    Lp = ph.MU0 * R * (np.log(8 * R / (a * np.sqrt(kap))) - 2 + 0.8 / 2)
    flux = Lp * s["Ip"] * 1e6 + 0.4 * ph.MU0 * R * s["Ip"] * 1e6
    r_cs = R - a - 0.05 - 0.12 - 0.03          # plasma edge, shield, TF inner leg, gap [invented build]
    B_cs = flux / (2 * np.pi * r_cs ** 2)       # double swing
    print(f"    LH: f_LH {f_lh:.2f} GHz (2 f_LH {2 * f_lh:.1f} GHz), n_par,acc at 8 GHz {nacc:.2f}"
          f" (LHCD database max ne ~ 1.5e20; here {s['ne']:.2e})")
    print(f"    exhaust: P_sep {P_sep / 1e6:.2f} MW, P_sep/R {P_sep / 1e6 / R:.1f} MW/m (ITER ~15-20); wall area {S_wall:.2f} m^2,"
          f" radiated {s['P_br'] / S_wall / 1e6:.2f} MW/m^2")
    print(f"    3 MeV proton poloidal gyroradius {rho_p * 100:.1f} cm vs a {a * 100:.0f} cm (B_p {Bp:.2f} T)")
    print(f"    inductive ramp flux {flux:.2f} Wb -> double-swing CS field {B_cs:.1f} T in r_cs {r_cs:.2f} m")


def main():
    print("=== proposer's points (reproduced) ===")
    base = {k: M.run(k, v, verbose=False) for k, v in M.POINTS.items()}
    for k, q in base.items():
        print(f"  {k:12s} Q_sci {q['Q_sci']:.3e}  Q_eng {q['Q_eng']:.4f}")
    print("\n=== corrected points ===")
    corr = {
        "pessimistic": dict(M.POINTS["pessimistic"], H=1.0, f_dep=0.3, eta_cd=0.25),
        "nominal": dict(M.POINTS["nominal"], H=1.5, f_dep=0.4, eta_cd=0.30),
        "optimistic": dict(M.POINTS["optimistic"], H=2.0, f_dep=0.5),
    }
    out = {}
    for k, p in corr.items():
        q = M.run(k, p, verbose=False)
        out[k] = q
        s = q["s"]
        print(f"  {k:12s} H {p['H']} f_dep {p['f_dep']} eta_cd {p['eta_cd']}: T {s['T']:.1f} keV ne {s['ne']:.2e}"
              f" P_fus {s['P_fus'] / 1e3:.1f} kW P_abs {s['P_abs'] / 1e6:.2f} MW  Q_sci {q['Q_sci']:.3e}  Q_eng {q['Q_eng']:.4f}")
        checks(p, s)
    print("\n=== single-flaw sensitivity on the nominal point ===")
    p0 = M.POINTS["nominal"]
    for lab, d in (("H98 1.5", dict(H=1.5)), ("f_dep 0.4", dict(f_dep=0.4)), ("eta_cd 0.30", dict(eta_cd=0.30)),
                   ("eta_th 0.08", dict(eta_th=0.08))):
        q = M.run("s", dict(p0, **d), verbose=False)
        print(f"  {lab:12s} Q_sci {q['Q_sci']:.3e}  Q_eng {q['Q_eng']:.4f}")
    print("\n=== the fusion-off floor: Q_eng of the nominal machine with P_fus forced to ~0 ===")
    pz = dict(corr["nominal"])
    s = M.plasma(pz, 7.5)
    c = M.Concept(P_fus=0.0, f_n=s["f_n"], M_n=1.0, P_heat=s["P_abs"] * 1e-6, eta_heat=pz["eta_cd"], superconducting=False,
                  P_magnet_ps=0.0, R_eq=M.GEOM["R"], eta_th=pz["eta_th"],
                  extra_recirc={k: v * 1e-3 for k, v in M.BOP_KW.items()})
    r0 = M.evaluate(c, M.Assumptions(P_site_ref=0.0))
    print(f"  floor Q_eng {r0['Q_eng']:.4f} (eta_th x eta_cd = {pz['eta_th'] * pz['eta_cd']:.4f})")
    print("\nSUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.4f} Q_sci {v['Q_sci']:.2e}" for k, v in out.items()))


if __name__ == "__main__":
    main()
