"""W5 multiplier on the ARC bar: a helium-selective burial pump behind a hydrogen-only membrane stage.

Mechanism. The sibling folder (w5-dir-ash-pump) lowers ash by raising the He pumping speed S by k, which
needs k times the duct conductance (port space taken from the blanket). This folder asks whether the
same He removal can come from a higher capture probability per He atom at the SAME conductance: after
superpermeable metal-foil pumps (MFP) take out the hydrogen, the residual gas is ionised and the ions are
driven at E_acc into a hot tungsten cathode (a noble-gas 'burial' ion pump, as in sputter-ion pumps).
He is buried (trapping p_trap = (1 - R_N(E_acc)) * f_ret), D/T re-emit from hot W and go back to the MFP loop.

Paid channels: ionisation cost W_ion per ion pair and E_acc per ion for EVERY molecule that reaches the
burial stage (hydrogen the MFP missed, plus He), supply efficiency, cathode erosion by sputtering (mass
flow and tritium co-deposition), and the same DIR and atomiser loads as the sibling.
Run from the repo root:  .envs/sys/bin/python research/invent/w5-he-burial-pump/model.py
"""
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402

_spec = importlib.util.spec_from_file_location("dirpump", os.path.join(HERE, "..", "w5-dir-ash-pump", "model.py"))
dp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dp)

AVOG = 6.02214076e23


# Ion-solid data vs ion energy on W, from the Eckstein tables (IPP 9/132, 2002; and Eckstein, 'Sputtering,
# reflection and range values for plasma edge codes', IPP 9/117, 1998), read approximately [extrapolated]:
# He particle reflection R_N; sputter yields of W by D and by He (thresholds ~200 eV and ~110 eV).
E_TAB = np.array([100.0, 300.0, 1000.0, 2000.0])
R_HE_TAB = np.array([0.60, 0.50, 0.40, 0.33])
Y_D_TAB = np.array([0.0, 3e-4, 3e-3, 6e-3])
Y_HE_TAB = np.array([0.0, 1e-2, 3e-2, 5e-2])
RANGE_NM_TAB = np.array([1.0, 2.0, 5.0, 9.0])        # He mean depth in W [extrapolated]
N_W = 6.3e28                                          # W atoms per m3


def ion_solid(E_acc):
    return (float(np.interp(E_acc, E_TAB, R_HE_TAB)), float(np.interp(E_acc, E_TAB, Y_D_TAB)),
            float(np.interp(E_acc, E_TAB, Y_HE_TAB)), float(np.interp(E_acc, E_TAB, RANGE_NM_TAB)))


def burial_plant(c, rho_core, f_DIR, e_mfp_eV, g_vac, g_iss, f_duct0, p_cHe, p_cD, f_ret, W_ion, E_acc,
                 eta_ps, f_He_WW=0.1, t_reg=600.0, mix=dp.MIX0, label="", verbose=False):
    """c: duct conductance multiplier. He pumping speed multiplier k = c * p_trap / p_cHe,
    p_trap = (1 - R_N(E_acc)) * f_ret (f_ret: share of implanted He that stays buried)."""
    R_N, Y_D, Y_He, rng_nm = ion_solid(E_acc)
    p_trap = (1 - R_N) * f_ret
    k = c * p_trap / p_cHe
    b = dp.baseline(mix)
    eps0 = rho_core / b["rho0"]
    eps = dp.eps_of_k(k, eps0)
    rho = rho_core / eps
    p = dp.low_ash_point(rho, mix)
    L0 = lg.Assumptions().p_fuel_cycle * p["P_fus"]
    # pumped D-T throughput scales with conductance c (the D capture is still the MFP's), not with k
    L_new = L0 * ((1 - g_vac - g_iss) + g_vac * c + g_iss * c * (1 - f_DIR))
    P_mfp = c * dp.GAMMA0 * f_DIR * e_mfp_eV * ph.E_CH / 1e6
    # gas crossing the burial stage: hydrogen the MFP did not take, counted per crossing (pumped / capture)
    G_H = (1 - f_DIR) * c * dp.GAMMA0 / p_cD
    S_al = p["P_al"] * 1e6 / (3.52 * ph.MEV)   # He made = He removed in steady state, /s
    G_He = S_al / p_trap
    G_burial = G_H + G_He
    P_ion = G_burial * (W_ion + E_acc) * ph.E_CH / 1e6 / eta_ps
    # cathode erosion: sputter yields Y_D, Y_He per ion at E_acc on W -> W atoms/s; T co-deposited at
    # (D+T)/W 1e-2 in the redeposited film, half of it T
    W_rate = G_H * Y_D + G_He * Y_He
    # burial capacity: the cathode surface must be renewed with fresh W at >= S_alpha / f_He_WW atoms/s
    W_need = S_al / f_He_WW
    W_need_kg = W_need / AVOG * 0.18384 * 3.156e7
    # batch alternative: regenerate (anneal) the cathode every t_reg s; saturated areal density He/W f_He_WW
    # over the implantation depth -> cathode area needed
    sigma_sat = f_He_WW * N_W * rng_nm * 1e-9
    A_cath = S_al * t_reg / sigma_sat
    W_kg_per_yr = W_rate / AVOG * 0.18384 * 3.156e7
    T_g_per_yr = W_rate * 1e-2 * 0.5 / AVOG * 3.016 * 3.156e7
    M_scale = 1 - f_duct0 * (c - 1)
    extra = {"fuel cycle: extra throughput": L_new - L0, "MFP atomiser (DIR)": P_mfp,
             "burial pump ionise + accelerate": P_ion}
    r = dp.ledger_point(p, label, extra, M_scale)
    if verbose:
        print(f"  c {c:.1f} -> k {k:.1f}: rho* {b['rho0']:.2f}->{rho:.2f}, f_He {p['f_He']*100:.2f} %, P_fus {p['P_fus']:.0f} MW, "
              f"P_IC {p['P_IC']:.1f}; burial stage gas {G_burial:.2e} /s, power {P_ion:.1f} MW; "
              f"cathode erosion {W_kg_per_yr:.0f} kg W/yr, T co-deposited {T_g_per_yr:.0f} g/yr; "
              f"W renewal needed to hold the ash at He/W {f_He_WW}: {W_need_kg/1000:.1f} t/yr\n"
              f"      (E_acc {E_acc:.0f} eV: R_N {R_N:.2f}, p_trap {p_trap:.2f}, Y_D {Y_D:.1e}, Y_He {Y_He:.1e}; "
              f"or batch regeneration every {t_reg:.0f} s needs {A_cath:.0f} m2 of cathode at {sigma_sat:.1e} He/m2)")
    r["A_cath"] = A_cath
    r["k"] = k
    return r, p


def main():
    nom = dict(rho_core=1.0, f_DIR=0.8, e_mfp_eV=100.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005,
               p_cHe=0.3, p_cD=0.3, f_ret=1.0, W_ion=100.0, E_acc=1000.0, eta_ps=0.9)
    pes = dict(nom, rho_core=1.5, f_DIR=0.6, e_mfp_eV=300.0, f_ret=0.75, W_ion=200.0, E_acc=2000.0)
    opt = dict(nom, rho_core=0.7, f_DIR=0.95, e_mfp_eV=50.0, W_ion=40.0, E_acc=300.0, t_reg=3600.0)
    print("Same conductance c, conventional He pump (sibling) vs burial pump")
    for c in [1.0, 1.5, 2.0, 3.0]:
        rs, _, _ = dp.dir_plant(c, rho_core=1.0, f_DIR=0.8, e_mfp_eV=100.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005)
        r, p = burial_plant(c, **nom, verbose=True)
        print(f"     Q_eng: sibling (k = c) {rs['Q_eng']:.3f}   burial pump {r['Q_eng']:.3f}")
    print("\nBurial pump with no ionisation cost at all (upper bound of the capture gain), c = 2")
    r, _ = burial_plant(2.0, **dict(nom, W_ion=0.0, E_acc=0.0), verbose=True)
    print(f"     Q_eng {r['Q_eng']:.3f}")
    print("\nE_acc and MFP capture needed for the burial pump to beat the sibling at c = 2 (p_trap follows E_acc)")
    rs, _, _ = dp.dir_plant(2.0, rho_core=1.0, f_DIR=0.8, e_mfp_eV=100.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005)
    for f_DIR in [0.8, 0.9, 0.95, 0.99]:
        row = []
        for E in [100.0, 300.0, 1000.0]:
            r, _ = burial_plant(2.0, **dict(nom, f_DIR=f_DIR, E_acc=E))
            row.append(f"E_acc {E:5.0f} eV: {r['Q_eng']:.3f}")
        rsf, _, _ = dp.dir_plant(2.0, rho_core=1.0, f_DIR=f_DIR, e_mfp_eV=100.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005)
        print(f"  f_DIR {f_DIR}: " + ",  ".join(row) + f"   (sibling at this f_DIR {rsf['Q_eng']:.3f})")
    print("\nSame table at c = 1 (no extra duct; the case where the burial pump is meant to help)")
    rs1, _, _ = dp.dir_plant(1.0, rho_core=1.0, f_DIR=0.8, e_mfp_eV=100.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005)
    for f_DIR in [0.8, 0.9, 0.95]:
        row = []
        for E in [100.0, 300.0, 1000.0]:
            r, _ = burial_plant(1.0, **dict(nom, f_DIR=f_DIR, E_acc=E))
            row.append(f"E_acc {E:5.0f} eV: {r['Q_eng']:.3f}")
        print(f"  f_DIR {f_DIR}: " + ",  ".join(row))
    print(f"  (sibling at c = 1 is the ARC baseline pump: {rs1['Q_eng']:.3f})")
    print("\nSingle assumptions at nominal, c = 2 (nominal 2.002)")
    for key, val in [("f_ret", 0.75), ("f_ret", 0.5), ("W_ion", 200.0), ("eta_ps", 0.6), ("p_cD", 0.1),
                     ("p_cHe", 0.5), ("f_DIR", 0.6), ("rho_core", 1.5)]:
        r, _ = burial_plant(2.0, **dict(nom, **{key: val}))
        print(f"  {key} {val}: Q_eng {r['Q_eng']:.3f}")
    pts = {}
    for tag, asm in [("pessimistic", pes), ("nominal", nom), ("optimistic", opt)]:
        print(f"\n=== {tag}: c = 2 ===")
        r, p = burial_plant(2.0, **asm, label=f"ARC + He burial pump ({tag})", verbose=True)
        print(lg.report(r))
        pts[tag] = r["Q_eng"]
    print("\nSUMMARY Q_eng pessimistic %.3f nominal %.3f optimistic %.3f (bar %.1f); sibling at c = 2: %.3f" %
          (pts["pessimistic"], pts["nominal"], pts["optimistic"], lg.BAR_Q_ENG, rs["Q_eng"]))


if __name__ == "__main__":
    main()
