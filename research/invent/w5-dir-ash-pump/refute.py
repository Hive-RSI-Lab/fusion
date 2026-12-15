"""Refuter's recompute for w5-dir-ash-pump (W5, round r1). Imports the proposer's model unchanged.

Corrections (each tagged; see critique.md):
 C1 ICRF is current drive, not heating. Sorbom et al. 2015 (FED 100, 378; arXiv:1409.3540), Sec. 3.4:
    "a required coupled power, P_IC, of 13.6 MW to drive 1.1 MA of ICRF current", and in the 0-D scan
    "The external power ... is assumed to be used entirely for current drive." So alpha heating cannot
    replace P_IC. At fixed beta (fixed pressure profile -> fixed bootstrap) the driven current is fixed;
    both LH and IC power scale as n_e (5 + Zeff) (Fisch 1987 RMP 59 175) [measured scaling].
    Surplus alpha heating buys H98 margin only, no Q_eng credit.
 C2 Baseline ash. Sorbom 2015 states no He ash fraction for the 525 MW point; the 6 % in the proposer's
    model is the SPARC V2 / ARC V3A H-mode input (reactor/fit_cases.py), not ARC V0. ARC V0 is I-mode with
    L-mode-like particle transport (Sorbom 2015 Sec. 3.2), and the repo's own benchmark note takes
    Zeff ~ 1.2 for ARC V0 (reactor/benchmarks.md), which with the O and W of MIX0 leaves room for < 1 % He.
    Nominal 3 % (ITER-like, rho* ~ 5) [invented]; range 0-6 %.
 C3 No DIR credit on the baseline throughput. The ledger's fuel-cycle load is EU-DEMO's (reactor/plant.py,
    p_fuel_cycle), and the EU-DEMO fuel cycle is the KALPUREX architecture that already has DIR
    (Day & Giegerich 2013 FED 88 616) [extrapolated]. Only the increment (k - 1) is credited with DIR.
 C4 MFP energy per permeated atom: proposer's 100 eV is [invented]; nominal 300 eV, range 100-1000 eV
    [invented]: plasma-driven MFP needs ~30-50 eV per ion pair plus partial permeation probability.
 C5 Neutron streaming through k-times wider pump ducts into the HTS cold mass: coil nuclear heat
    +x (k - 1) of the ledger's f_coil_nuc term, x = 0.3 nominal [invented].
Run from the repo root:  .envs/sys/bin/python research/invent/w5-dir-ash-pump/refute.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402

_spec = importlib.util.spec_from_file_location("dirpump", os.path.join(HERE, "model.py"))
dp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dp)

BAR = lg.evaluate(lg.arc_reference())["Q_eng"]


def cd_point(rho, mix):
    """Proposer's low-ash plasma point, but with all 38.6 MW kept as current drive (C1)."""
    b = dp.baseline(mix)
    p = dp.low_ash_point(rho, mix)
    s = (p["ne"] / dp.ARC["n_e"]) * (5 + p["zeff"]) / (5 + b["zeff"])
    q = dict(p)
    q["P_LH"] = dp.ARC["P_LH"] * s
    q["P_IC"] = dp.ARC["P_IC"] * s
    q["slack"] = p["P_al"] - p["P_br"] + q["P_LH"] + q["P_IC"] - b["P_loss"]   # MW of excess heating
    return q


def corrected(k, f_He0=0.03, rho_core=1.0, f_DIR=0.8, e_mfp_eV=300.0, g_vac=0.2, g_iss=0.5,
              f_duct0=0.005, x_stream=0.3, keep_cd=True, dir_base_credit=False, label=""):
    mix = dict(dp.MIX0, f_He=f_He0)
    b = dp.baseline(mix)
    if f_He0 <= 0:
        p = cd_point(1e-9, mix) if keep_cd else dp.low_ash_point(1e-9, mix)
        rho = 0.0
    else:
        eps0 = min(rho_core / b["rho0"], 0.999)
        rho = rho_core / dp.eps_of_k(k, eps0)
        p = cd_point(rho, mix) if keep_cd else dp.low_ash_point(rho, mix)
    L0 = lg.Assumptions().p_fuel_cycle * p["P_fus"]
    if dir_base_credit:     # proposer's form
        dL = L0 * ((1 - g_vac - g_iss) + g_vac * k + g_iss * k * (1 - f_DIR)) - L0
    else:                   # C3: baseline already DIR'd, increment only
        dL = L0 * (g_vac + g_iss * (1 - f_DIR)) * (k - 1)
    P_mfp = (k - (0 if dir_base_credit else 1)) * dp.GAMMA0 * f_DIR * e_mfp_eV * ph.E_CH / 1e6
    asm = lg.Assumptions()
    ww = (asm.T_amb - asm.T_cold) / asm.T_cold / asm.f_carnot
    P_stream = x_stream * (k - 1) * asm.f_coil_nuc * (14.07 / 17.59) * p["P_fus"] * ww
    extra = {"fuel cycle: extra throughput": dL, "MFP atomiser (DIR)": P_mfp,
             "duct neutron streaming -> cryo": P_stream}
    r = dp.ledger_point(p, label, extra, 1 - f_duct0 * (k - 1))
    return r, p, rho


def main():
    print(f"ARC V0 bar (ledger): {BAR:.3f}\n")
    print("C1 alone: proposer's nominal (6 % ash, k 3, 100 eV, DIR base credit) with ICRF kept as CD")
    r0, p0, _ = corrected(3, f_He0=0.06, e_mfp_eV=100, x_stream=0, keep_cd=False, dir_base_credit=True)
    r1, p1, _ = corrected(3, f_He0=0.06, e_mfp_eV=100, x_stream=0, keep_cd=True, dir_base_credit=True)
    print(f"  proposer {r0['Q_eng']:.3f} (P_fus {p0['P_fus']:.0f}, P_LH {p0['P_LH']:.1f}, P_IC {p0['P_IC']:.1f})")
    print(f"  ICRF kept as CD {r1['Q_eng']:.3f} (P_LH {p1['P_LH']:.1f}, P_IC {p1['P_IC']:.1f}, "
          f"excess heating {p1['slack']:.1f} MW -> H98 margin, no credit)")
    print("  zero-ash ceiling at 6 % baseline, ICRF kept: "
          f"{corrected(1, f_He0=0.06, x_stream=0, e_mfp_eV=0, f_DIR=0)[0]['Q_eng']:.3f} at k 1 is the bar;")
    pz = cd_point(1e-9, dict(dp.MIX0, f_He=0.06))
    rz = dp.ledger_point(pz, "")
    print(f"  ash-free plasma, CD kept, no exhaust cost: P_fus {pz['P_fus']:.0f} MW, Q_eng {rz['Q_eng']:.3f}")

    print("\nStepwise from proposer nominal (k 3, 6 % ash):")
    steps = [("proposer", dict(f_He0=0.06, e_mfp_eV=100, x_stream=0, keep_cd=False, dir_base_credit=True)),
             ("+C1 ICRF is CD", dict(f_He0=0.06, e_mfp_eV=100, x_stream=0, keep_cd=True, dir_base_credit=True)),
             ("+C3 no base DIR credit", dict(f_He0=0.06, e_mfp_eV=100, x_stream=0)),
             ("+C4 MFP 300 eV", dict(f_He0=0.06, x_stream=0)),
             ("+C5 duct streaming", dict(f_He0=0.06)),
             ("+C2 baseline ash 3 %", dict(f_He0=0.03))]
    for name, kw in steps:
        r, p, rho = corrected(3, **kw)
        print(f"  {name:26s} Q_eng {r['Q_eng']:.3f}  x bar {r['Q_eng']/BAR:.3f}  (P_fus {p['P_fus']:.0f})")

    print("\nCorrected Q_eng vs baseline ash and k (C1-C5 nominal)")
    print("  f_He0 \\ k " + "".join(f"{k:8.0f}" for k in [1, 2, 3, 4, 6]))
    for f in [0.0, 0.01, 0.02, 0.03, 0.04, 0.06]:
        row = [corrected(k, f_He0=f)[0]["Q_eng"] for k in [1, 2, 3, 4, 6]]
        print(f"  {f*100:5.1f} %   " + "".join(f"{q:8.3f}" for q in row))

    print("\nBest k per baseline ash (nominal C1-C5), and optimistic corner (6 %, MFP 100 eV, rho_core 0.7, f_DIR 0.9)")
    for f in [0.0, 0.02, 0.03, 0.06]:
        best = max(((corrected(k / 2, f_He0=f)[0]["Q_eng"], k / 2) for k in range(2, 17)))
        print(f"  f_He0 {f*100:3.0f} %: best Q_eng {best[0]:.3f} at k {best[1]:.1f}")
    hi = max(((corrected(k / 2, f_He0=0.06, e_mfp_eV=100, rho_core=0.7, f_DIR=0.9, f_duct0=0.003,
                         x_stream=0.1)[0]["Q_eng"], k / 2) for k in range(2, 17)))
    lo = max(((corrected(k / 2, f_He0=0.0, e_mfp_eV=1000, rho_core=1.5, f_DIR=0.6, f_duct0=0.01,
                         x_stream=1.0)[0]["Q_eng"], k / 2) for k in range(2, 17)))
    nom = max(((corrected(k / 2)[0]["Q_eng"], k / 2) for k in range(2, 17)))
    print(f"\nSUMMARY corrected Q_eng low {lo[0]:.3f} (k {lo[1]}), nominal {nom[0]:.3f} (k {nom[1]}), "
          f"high {hi[0]:.3f} (k {hi[1]});  bar {BAR:.3f}, multiplier nominal x{nom[0]/BAR:.3f}")


if __name__ == "__main__":
    main()
