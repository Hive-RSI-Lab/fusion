"""Refuter's recompute for w5-he-burial-pump (W5, round r1). Imports the proposer's model unchanged and
the sibling refute (research/invent/w5-dir-ash-pump/refute.py) for the shared corrections.

Shared corrections (see the sibling critique.md): C1 ICRF is current drive, kept, scaled n_e (5 + Zeff);
C2 ARC V0 baseline ash nominal 3 % (range 0-6 %) [invented]; C3 no DIR credit on the baseline
throughput; C4 MFP 300 eV per atom [invented]; C5 duct neutron streaming [invented].
Burial-specific:
 B1 Retention f_ret. Hot W under He ion bombardment above ~1000 K and > ~20-30 eV grows He nano-'fuzz'
    and blisters, and He retention saturates (Baldwin & Doerner 2008 NF 48 035001) [measured, linear
    devices]. f_ret = 1 is the upper bound; nominal 0.6, range 0.4-0.9 [invented].
 B2 Ion cost W_ion: 100 eV per ion is a low-pressure discharge value (collisional energy loss per ion
    created ~ 50-300 eV, Lieberman & Lichtenberg 2005, Fig. 3.17) [measured]; nominal 150 eV.
 B3 The burial stage is a consumable: the proposer's own numbers need ~20 t/yr of fresh W or thousands of
    m2 of annealed cathode, with tritium co-deposition; no cost is booked. Not priced here (cost, not Q_eng).
Run from the repo root:  .envs/sys/bin/python research/invent/w5-he-burial-pump/refute.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, rel))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


bp = _load("burial_model", "model.py")
rf = _load("dir_refute", os.path.join("..", "w5-dir-ash-pump", "refute.py"))
dp = bp.dp
BAR = rf.BAR


def corrected(c, f_He0=0.03, rho_core=1.0, f_DIR=0.8, e_mfp_eV=300.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005,
              p_cHe=0.3, p_cD=0.3, f_ret=0.6, W_ion=150.0, E_acc=1000.0, eta_ps=0.9, x_stream=0.3):
    mix = dict(dp.MIX0, f_He=f_He0)
    b = dp.baseline(mix)
    R_N, _, _, _ = bp.ion_solid(E_acc)
    p_trap = (1 - R_N) * f_ret
    k = c * p_trap / p_cHe
    if f_He0 <= 0:
        p = rf.cd_point(1e-9, mix)
    else:
        eps0 = min(rho_core / b["rho0"], 0.999)
        p = rf.cd_point(rho_core / dp.eps_of_k(k, eps0), mix)
    L0 = lg.Assumptions().p_fuel_cycle * p["P_fus"]
    dL = L0 * (g_vac + g_iss * (1 - f_DIR)) * (c - 1)
    P_mfp = (c - 1) * dp.GAMMA0 * f_DIR * e_mfp_eV * ph.E_CH / 1e6
    # burial stage sees all hydrogen the MFP missed (whole flow, also the baseline c = 1 part) plus He
    G_H = (1 - f_DIR) * c * dp.GAMMA0 / p_cD
    G_He = (p["P_al"] * 1e6 / (3.52 * ph.MEV)) / p_trap
    P_ion = (G_H + G_He) * (W_ion + E_acc) * ph.E_CH / 1e6 / eta_ps
    asm = lg.Assumptions()
    ww = (asm.T_amb - asm.T_cold) / asm.T_cold / asm.f_carnot
    P_stream = x_stream * (c - 1) * asm.f_coil_nuc * (14.07 / 17.59) * p["P_fus"] * ww
    extra = {"fuel cycle: extra throughput": dL, "MFP atomiser (DIR)": P_mfp,
             "burial pump ionise + accelerate": P_ion, "duct streaming -> cryo": P_stream}
    r = dp.ledger_point(p, "", extra, 1 - f_duct0 * (c - 1))
    return r, p, k, P_ion


def main():
    print(f"ARC V0 bar (ledger): {BAR:.3f}")
    r0, _ = bp.burial_plant(2.0, rho_core=1.0, f_DIR=0.8, e_mfp_eV=100.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005,
                            p_cHe=0.3, p_cD=0.3, f_ret=1.0, W_ion=100.0, E_acc=1000.0, eta_ps=0.9)
    print(f"proposer nominal (c 2): {r0['Q_eng']:.3f}\n")
    print("Stepwise at c = 2")
    steps = [("+C1-C5 at 6 % ash, f_ret 1, W_ion 100", dict(f_He0=0.06, f_ret=1.0, W_ion=100.0)),
             ("+B1 f_ret 0.6", dict(f_He0=0.06, W_ion=100.0)),
             ("+B2 W_ion 150", dict(f_He0=0.06)),
             ("+C2 baseline ash 3 %", dict())]
    for name, kw in steps:
        r, p, k, P_ion = corrected(2.0, **kw)
        print(f"  {name:40s} Q_eng {r['Q_eng']:.3f} (k {k:.2f}, burial {P_ion:.1f} MW, P_fus {p['P_fus']:.0f})")
    print("\nCorrected Q_eng vs c and E_acc (nominal)")
    for c in [1.0, 1.5, 2.0, 3.0]:
        row = [corrected(c, E_acc=E)[0]["Q_eng"] for E in [100.0, 300.0, 1000.0, 2000.0]]
        print(f"  c {c:.1f}: " + "  ".join(f"E {E:5.0f}: {q:.3f}" for E, q in zip([100, 300, 1000, 2000], row)))
    grid = [(c, E) for c in [1.0, 1.25, 1.5, 2.0, 3.0] for E in [100.0, 300.0, 1000.0, 2000.0]]
    nom = max((corrected(c, E_acc=E)[0]["Q_eng"], c, E) for c, E in grid)
    hi = max((corrected(c, E_acc=E, f_He0=0.06, rho_core=0.7, f_DIR=0.95, e_mfp_eV=100.0, f_ret=0.9,
                        W_ion=60.0, f_duct0=0.003, x_stream=0.1)[0]["Q_eng"], c, E) for c, E in grid)
    lo = max((corrected(c, E_acc=E, f_He0=0.0, rho_core=1.5, f_DIR=0.6, e_mfp_eV=1000.0, f_ret=0.4,
                        W_ion=300.0, f_duct0=0.01, x_stream=1.0)[0]["Q_eng"], c, E) for c, E in grid)
    print(f"\nSUMMARY best-of-grid corrected Q_eng low {lo[0]:.3f} (c {lo[1]}, E {lo[2]:.0f}), "
          f"nominal {nom[0]:.3f} (c {nom[1]}, E {nom[2]:.0f}), high {hi[0]:.3f} (c {hi[1]}, E {hi[2]:.0f}); "
          f"bar {BAR:.3f}, nominal multiplier x{nom[0]/BAR:.3f}")


if __name__ == "__main__":
    main()
