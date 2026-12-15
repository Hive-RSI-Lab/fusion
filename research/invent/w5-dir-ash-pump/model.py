"""W5 multiplier on the ARC bar: hard He pumping with a direct-internal-recycling (DIR) bypass.

Mechanism. ARC-class designs carry 6 % helium ash (dilution 0.85). Ash content is
f_He = S_alpha * tau_E * rho* / (n_e V), with rho* = tau_He*/tau_E. rho* has a core floor
rho_core = tau_He,core/tau_E (~1, He diffuses like heat) and an exhaust part: a He atom that leaves the
core is removed with probability eps per exit, so rho* = rho_core / eps. eps = S/(S+L): pumping speed S
against the leak L of divertor neutrals back to the core. Raising S by k lowers rho* but multiplies the
D-T gas pumped (throughput) by k, and in a plain plant every pumped molecule goes through the tritium
plant. Here the duct carries superpermeable metal-foil pumps (MFP) that pass only hydrogen atoms and
return them straight to fuelling (DIR, no isotope separation); He stays behind for the small He pump.
The paid channels: pump power x k, MFP atomiser power x k, the DT share that still goes to the tritium
plant, the duct area taken from the blanket.

Plant response at fixed plasma pressure (beta), fixed T, fixed W and fixed H98: less ash -> more D-T
per unit pressure -> P_fus up; P_loss = W/tau_E is fixed, so the extra alpha heating replaces ICRF
(LHCD stays, it drives the current); lower Zeff and n_e cut LH power per amp (Fisch).
Run from the repo root:  .envs/sys/bin/python research/invent/w5-dir-ash-pump/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402

E_ALPHA_MEV, E_DT_MEV = 3.52, 17.59
# ARC V0 design point, Sorbom et al. FED 100 (2015) 378, Table 1 [measured design values]
ARC = dict(R0=3.3, a=1.13, kappa_a=1.636, n_e=1.3e20, T=14.0, P_fus=525.0, P_LH=25.0, P_IC=13.6,
           eta_LH=0.36, eta_IC=0.70)
# ARC-class impurity mix: He 6 %, O 3.1e-3, W 1.5e-5 (Hillesheim et al. 2026 JPP Table 3 / Creely 2020
# JPP p.13 via reactor/fit_cases.py) [extrapolated: CFS assumption, applied to ARC V0]
MIX0 = dict(f_He=0.06, f_O=3.1e-3, f_W=1.5e-5)
Z_O, Z_W = 8.0, 45.0                     # W mean charge at 14 keV ~45 (Putterich 2010 NF 50 025012) [extrapolated]
GAMMA0 = 6.4e22                          # D+T atoms/s pumped at k=1: ITER ~120 Pa m3/s (Kukushkin 2011 JNM 415 S497)
#                                          taken unchanged for ARC [extrapolated]


def comp(f_He, mix=MIX0):
    d = 1 - 2 * f_He - Z_O * mix["f_O"] - Z_W * mix["f_W"]
    ntot = 1 + d + f_He + mix["f_O"] + mix["f_W"]           # (n_e + n_i)/n_e
    zeff = d + 4 * f_He + Z_O ** 2 * mix["f_O"] + Z_W ** 2 * mix["f_W"]
    return d, ntot, zeff


def volume(a=ARC):
    return 2 * np.pi ** 2 * a["R0"] * a["a"] ** 2 * a["kappa_a"]


def baseline(mix=MIX0):
    """ARC V0 power balance with flat averages; returns tau_E, implied rho*, brems."""
    V = volume()
    d, ntot, zeff = comp(mix["f_He"], mix)
    W = 1.5 * ntot * ARC["n_e"] * ARC["T"] * 1e3 * ph.E_CH * V / 1e6          # MJ
    P_al = ARC["P_fus"] * E_ALPHA_MEV / E_DT_MEV
    P_br = ph.brems_stott(ARC["n_e"], ARC["T"], zeff) * V / 1e6
    P_loss = P_al + ARC["P_LH"] + ARC["P_IC"] - P_br
    tau_E = W / P_loss
    S_al = ARC["P_fus"] * 1e6 / (E_DT_MEV * ph.MEV)
    rho0 = mix["f_He"] * ARC["n_e"] * V / (S_al * tau_E)
    return dict(V=V, W=W, P_al=P_al, P_br=P_br, P_loss=P_loss, tau_E=tau_E, S_al=S_al, rho0=rho0,
                d=d, ntot=ntot, zeff=zeff)


def low_ash_point(rho_star, mix=MIX0):
    """Self-consistent fixed-beta, fixed-T, fixed-W, fixed-H point at a new rho*."""
    b = baseline(mix)
    f_He = mix["f_He"]
    for _ in range(60):
        d, ntot, zeff = comp(f_He, mix)
        ne = ARC["n_e"] * b["ntot"] / ntot                       # fixed beta and T
        P_fus = ARC["P_fus"] * (d * ne / (b["d"] * ARC["n_e"])) ** 2
        S_al = P_fus * 1e6 / (E_DT_MEV * ph.MEV)
        f_new = S_al * b["tau_E"] * rho_star / (ne * b["V"])
        f_He = 0.5 * f_He + 0.5 * f_new
    d, ntot, zeff = comp(f_He, mix)
    ne = ARC["n_e"] * b["ntot"] / ntot
    P_fus = ARC["P_fus"] * (d * ne / (b["d"] * ARC["n_e"])) ** 2
    P_al = P_fus * E_ALPHA_MEV / E_DT_MEV
    P_br = ph.brems_stott(ne, ARC["T"], zeff) * b["V"] / 1e6
    # LH power for the same current: eta_CD ~ 1/(n_e (5+Zeff)) (Fisch 1987 RMP 59 175, eq. for LH) [measured scaling]
    P_LH = ARC["P_LH"] * (ne / ARC["n_e"]) * (5 + zeff) / (5 + b["zeff"])
    P_aux_need = b["P_loss"] - P_al + P_br                     # fixed W and H -> fixed P_loss
    P_IC = max(P_aux_need - P_LH, 0.0)
    slack = max(P_LH - P_aux_need, 0.0)                         # surplus heating -> H98 margin
    return dict(f_He=f_He, d=d, zeff=zeff, ne=ne, P_fus=P_fus, P_al=P_al, P_br=P_br, P_LH=P_LH,
                P_IC=P_IC, slack=slack, rho_star=rho_star)


def eps_of_k(k, eps0):
    """Removal probability per core exit when the He pumping speed is multiplied by k (S/(S+L))."""
    s0 = eps0 / (1 - eps0)
    return k * s0 / (k * s0 + 1)


def ledger_point(p, name, extra=None, M_scale=1.0, verbose=False):
    P_heat = p["P_LH"] + p["P_IC"]
    P_el = p["P_LH"] / ARC["eta_LH"] + p["P_IC"] / ARC["eta_IC"]
    c = lg.Concept(P_fus=p["P_fus"], P_heat=P_heat, eta_heat=P_heat / P_el, R_eq=ARC["R0"],
                   M_n=1.2 * M_scale, extra_recirc=extra or {}, name=name)
    return lg.evaluate(c)


def dir_plant(k, rho_core, f_DIR, e_mfp_eV, g_vac, g_iss, f_duct0, mix=MIX0, label="", verbose=False):
    b = baseline(mix)
    eps0 = rho_core / b["rho0"]
    eps = eps_of_k(k, eps0)
    rho = rho_core / eps
    p = low_ash_point(rho, mix)
    L0 = lg.Assumptions().p_fuel_cycle * p["P_fus"]            # ledger's own fuel-cycle load at this P_fus
    # fuel-cycle split [invented]: g_vac scales with all gas pumped, g_iss with gas sent to the tritium plant
    # DIR returns a share f_DIR of all pumped D-T straight to fuelling, so only (1 - f_DIR) of it reaches the
    # tritium plant (Day & Giegerich, FED 88 (2013) 616: KALPUREX) [extrapolated: not yet built]
    L_new = L0 * ((1 - g_vac - g_iss) + g_vac * k + g_iss * k * (1 - f_DIR))
    P_mfp = k * GAMMA0 * f_DIR * e_mfp_eV * ph.E_CH / 1e6     # atomiser / plasma driver of the MFP
    M_scale = 1 - f_duct0 * (k - 1)                             # blanket area given to wider ducts
    extra = {"fuel cycle: extra throughput": L_new - L0, "MFP atomiser (DIR)": P_mfp}
    r = ledger_point(p, label, extra, M_scale)
    if verbose:
        print(f"  k {k:.1f}: eps {eps0:.3f}->{eps:.3f}, rho* {b['rho0']:.2f}->{rho:.2f}, f_He {p['f_He']*100:.2f} %, "
              f"Zeff {p['zeff']:.2f}, P_fus {p['P_fus']:.0f} MW, P_LH {p['P_LH']:.1f}, P_IC {p['P_IC']:.1f}, "
              f"slack {p['slack']:.1f} MW, fuel-cycle +{L_new-L0:.1f}, MFP {P_mfp:.1f}, M x{M_scale:.3f}")
    return r, p, rho


def main():
    b = baseline()
    print("ARC V0 baseline, flat averages")
    print(f"  V {b['V']:.0f} m3, W {b['W']:.0f} MJ, P_alpha {b['P_al']:.0f} MW, P_brem {b['P_br']:.1f} MW, "
          f"P_loss {b['P_loss']:.0f} MW, tau_E = W/P_loss {b['tau_E']:.2f} s")
    print(f"  dilution {b['d']:.3f}, Zeff {b['zeff']:.2f}, S_alpha {b['S_al']:.2e} /s, implied rho* {b['rho0']:.2f} "
          f"(with Sorbom's tau_E 0.64 s: {b['rho0']*b['tau_E']/0.64:.2f})")
    print(f"  ARC V0 bar: {lg.evaluate(lg.arc_reference())['Q_eng']:.3f}")
    print("\nSelf-consistent low-ash points (no exhaust cost): rho* -> f_He, P_fus, Q_eng")
    for rho in [b["rho0"], 4.0, 3.0, 2.0, 1.5, 1.0, 0.7]:
        p = low_ash_point(rho)
        r = ledger_point(p, "")
        print(f"  rho* {rho:5.2f}: f_He {p['f_He']*100:5.2f} %, Zeff {p['zeff']:.2f}, P_fus {p['P_fus']:5.0f} MW, "
              f"P_IC {p['P_IC']:5.1f}, P_LH {p['P_LH']:.1f}, slack {p['slack']:4.1f}, Q_eng {r['Q_eng']:.3f}")
    print("  zero ash (f_He = 0) gives the ceiling: ", end="")
    p = low_ash_point(1e-6)
    print(f"P_fus {p['P_fus']:.0f} MW, Q_eng {ledger_point(p, '')['Q_eng']:.3f}")

    nom = dict(rho_core=1.0, f_DIR=0.8, e_mfp_eV=100.0, g_vac=0.2, g_iss=0.5, f_duct0=0.005)
    pes = dict(rho_core=1.5, f_DIR=0.6, e_mfp_eV=300.0, g_vac=0.3, g_iss=0.6, f_duct0=0.01)
    opt = dict(rho_core=0.7, f_DIR=0.9, e_mfp_eV=50.0, g_vac=0.2, g_iss=0.5, f_duct0=0.003)
    print("\nScan of pumping-speed multiplier k (nominal assumptions), DIR vs no-DIR")
    for k in [1, 2, 3, 4, 6, 8]:
        r, p, rho = dir_plant(k, **nom, verbose=True)
        rn, _, _ = dir_plant(k, **dict(nom, f_DIR=0.0, e_mfp_eV=0.0))
        print(f"     Q_eng with DIR {r['Q_eng']:.3f}   brute force (no DIR) {rn['Q_eng']:.3f}")
    pts = {}
    mixes = dict(pessimistic=dict(MIX0, f_He=0.045), nominal=MIX0, optimistic=MIX0)
    for tag, asm, k in [("pessimistic", pes, 2.0), ("nominal", nom, 3.0), ("optimistic", opt, 4.0)]:
        print(f"\n=== {tag}: k = {k}, baseline ARC ash {mixes[tag]['f_He']*100:.1f} % ===")
        r, p, rho = dir_plant(k, **asm, mix=mixes[tag], label=f"ARC + DIR ash pump ({tag})", verbose=True)
        print(lg.report(r))
        pts[tag] = r["Q_eng"]
    # pessimistic f_He baseline: ARC V0 carried less ash than the CFS 6 % (ITER's 3.2 %)
    mix_low = dict(MIX0, f_He=0.032)
    print("\nSensitivity: ARC-class baseline ash 3.2 % (ITER Q10) instead of 6 %")
    for k in [1, 3, 6]:
        r, p, rho = dir_plant(k, **nom, mix=mix_low, verbose=True)
        # the baseline P_fus stays 525 MW; the bar does not move, only the gain shrinks
        print(f"     Q_eng {r['Q_eng']:.3f}")
    print("\nBaseline ARC ash level vs Q_eng at nominal k = 3 (where the gain crosses the bar)")
    for fhe in [0.03, 0.035, 0.04, 0.045, 0.05, 0.06, 0.08]:
        r, p, rho = dir_plant(3.0, **nom, mix=dict(MIX0, f_He=fhe))
        print(f"  f_He,ARC {fhe*100:4.1f} %: rho*0 {baseline(dict(MIX0, f_He=fhe))['rho0']:.2f}, Q_eng {r['Q_eng']:.3f}")
    print("\nSingle-assumption sensitivity at nominal k=3 (Q_eng)")
    for key, val in [("rho_core", 1.5), ("rho_core", 2.0), ("f_DIR", 0.0), ("e_mfp_eV", 500.0),
                     ("g_vac", 0.5), ("f_duct0", 0.03)]:
        r, _, _ = dir_plant(3.0, **dict(nom, **{key: val}))
        print(f"  {key} = {val}: {r['Q_eng']:.3f}")
    print("\nSUMMARY Q_eng pessimistic %.3f nominal %.3f optimistic %.3f (bar %.1f)" %
          (pts["pessimistic"], pts["nominal"], pts["optimistic"], lg.BAR_Q_ENG))


if __name__ == "__main__":
    main()
