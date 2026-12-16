"""c2-kingdon-counterorbit: a grid-free electrostatic ion store. A thin wire at -Phi on the axis of a
grounded cylinder (a Kingdon trap) holds deuterons on orbits round the wire; two populations are
injected with opposite angular momentum so they meet head-on at E_cm = 2 E_ion. No electrode crosses
the ion path; the only ion sink is the wire itself, reached only by ions whose angular momentum has
been scattered into the small loss cone L < m v r_w.

Run from the repo root:  .envs/sys/bin/python research/invent/c2-kingdon-counterorbit/model.py   (~1 s)

Chain:
 1. vacuum field and the wire surface field; Fowler-Nordheim emission from the negative wire;
 2. space-charge cap on the ion line density (the ions must not cancel the wire charge);
 3. ion losses: Coulomb scattering into the wire loss cone (counter- and co-rotating partners) and
    charge exchange on the residual gas;
 4. fusion between counter-rotating ions, Q_sci = fusion energy / ion energy delivered to the wire;
 5. the ledger with the HV supply, field emission, ion source and the bench balance of plant.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

M_D = 2.01410 * ph.AMU
F_N_DD = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)
E_DD = 0.5 * (3.27 + 4.03) * ph.MEV
K_B = 1.380649e-23
LNL = 20.0                                   # Coulomb logarithm for keV ions at 1e12-1e14 m^-3 [extrapolated, NRL]

BOP_KW = {"bench: ion pump + turbo (UHV, baked)": 0.6, "bench: chiller and bake-out average": 0.5,
          "bench: controls, DAQ, diagnostics": 0.5, "bench: HV supply idle": 0.1,
          "bench: RF ion source": 0.2, "bench: D2 gas handling": 0.05}

BHS = {"DDn": (31.3970, [5.3701e4, 3.3027e2, -1.2706e-1, 2.9327e-5, -2.5151e-9]),
       "DDp": (31.3970, [5.5576e4, 2.1054e2, -3.2638e-2, 1.4987e-6, 1.8181e-10])}
CX_EU = np.array([1.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0])          # keV/u, Barnett 1990 ORNL-6086 [extrapolated]
CX_S = np.array([9e-16, 8e-16, 6.5e-16, 4e-16, 1.0e-16, 2.5e-17, 4e-18])   # cm^2, H+ + H2 electron capture

SIG_IONZ = 1.5e-20   # m^2, D+ (25-100 keV/u) + D2 ionisation, Rudd et al. 1983 PRA 28, 3244 (H+ + H2 peak) [extrapolated +-50 %]

# Fowler-Nordheim (Murphy-Good simplified), Latham 1995 "High Voltage Vacuum Insulation" ch. 5
FN_A, FN_B, W_F = 1.54e-6, 6.83e9, 4.5      # A eV V^-2, eV^-1.5 V m^-1, work function eV (W/steel)


def sigma_dd(E_cm_keV):
    E = max(E_cm_keV, 0.5)
    s = 0.0
    for r in ("DDn", "DDp"):
        BG, A = BHS[r]
        S = A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))
        s += S / (E * np.exp(BG / np.sqrt(E))) * 1e-31
    return s


def sigma_cx(E_lab_keV):
    return np.exp(np.interp(np.log(E_lab_keV / 2.0), np.log(CX_EU), np.log(CX_S))) * 1e-4


def fn_current_density(E_mac, beta):
    El = beta * E_mac
    return FN_A * El ** 2 / W_F * np.exp(-FN_B * W_F ** 1.5 / El)


POINTS = {
    # Phi kV, wire radius m, cylinder radius m, length m, kappa = E_ion / e Phi on the orbit,
    # f_sc = ion line charge / wire line charge, f_s = co-rotating relative speed / v,
    # residual pressure Pa, FN enhancement beta, secondary electrons per ion on the wire gamma, eta_th
    "pessimistic": dict(Phi=50.0, r_w=1e-3, R=0.10, L=0.30, kappa=0.4, f_sc=0.1, f_s=0.1, p_Pa=1e-6, beta=100,
                        gamma=3.0, eta_th=0.03),
    "nominal": dict(Phi=100.0, r_w=2e-3, R=0.10, L=0.30, kappa=0.5, f_sc=0.3, f_s=0.2, p_Pa=1e-8, beta=50,
                    gamma=2.0, eta_th=0.05),
    "optimistic": dict(Phi=200.0, r_w=0.5e-3, R=0.10, L=0.30, kappa=0.6, f_sc=0.5, f_s=0.5, p_Pa=1e-10, beta=30,
                       gamma=1.0, eta_th=0.08),
}


def physics(P):
    Phi = P["Phi"] * 1e3
    lnR = np.log(P["R"] / P["r_w"])
    E_surf = Phi / (P["r_w"] * lnR)
    J_fe = fn_current_density(E_surf, P["beta"])
    I_fe = J_fe * 2 * np.pi * P["r_w"] * P["L"]
    # space charge: ion line density limited to f_sc of the wire's line charge 2 pi eps0 Phi / ln(R/r_w)
    N_l = P["f_sc"] * 2 * np.pi * ph.EPS0 * Phi / (ph.E_CH * lnR)
    r_o = P["R"] / 2                                       # typical orbit radius [invented]
    A_cl = np.pi * P["R"] ** 2 * 0.75                       # cloud area between r_w and R, ions fill ~3/4 [invented]
    n = N_l / A_cl
    E_ion = P["kappa"] * P["Phi"]                          # keV
    v = np.sqrt(2 * E_ion * 1e3 * ph.E_CH / M_D)
    # fusion: half the ions counter-rotating, v_rel = 2v, E_cm = 2 E_ion
    sig = sigma_dd(2 * E_ion)
    nu_fus = (n / 2) * sig * 2 * v                         # reactions an ion takes part in, per s
    # Coulomb deflection in the lab frame (equal masses): nu_lab = nu_rel * (v_rel / 2v)^2
    Kc = ph.E_CH ** 4 * LNL / (4 * np.pi * ph.EPS0 ** 2 * M_D ** 2)
    nu_counter = (n / 2) * Kc / v ** 3
    nu_co = (n / 2) * 2 * Kc / (P["f_s"] * v ** 3)
    ln_lc = np.log(r_o / P["r_w"])                         # loss-cone factor, mirror analogue [extrapolated]
    tau_coul = ln_lc / (nu_counter + nu_co)
    n_gas = P["p_Pa"] / (K_B * 300.0)
    tau_cx = 1.0 / (n_gas * sigma_cx(E_ion) * v)
    tau = 1.0 / (1.0 / tau_coul + 1.0 / tau_cx)
    nu_ionz = n_gas * SIG_IONZ * v
    eV = P["Phi"] * 1e3 * ph.E_CH
    g, k = P["gamma"], P["kappa"]
    # energy the supply loses per event: an ion scattered into the wire lands with e*Phi and knocks out gamma
    # electrons that each fall through Phi to the wall; a charge exchange throws away the fast neutral (k e Phi)
    # and leaves a slow ion that falls (1-k) Phi to the wire (plus its secondaries) and an electron that falls k
    # Phi to the wall; an ionisation leaves the same slow pair (fast ion kept)
    E_coul = eV * (1 + g)
    E_cx = eV * (1 + g * (1 - k))
    E_iz = eV * (1 + g * (1 - k))
    p_loss = E_coul / tau_coul + E_cx / tau_cx + E_iz * nu_ionz      # W per stored ion
    Qsci = 0.5 * nu_fus * E_DD / p_loss
    Qsci_coul = 0.5 * nu_fus * tau_coul * E_DD / E_coul    # perfect vacuum: density-independent ceiling
    N_ions = N_l * P["L"]
    P_ion_W = N_ions * p_loss
    P_fus_W = 0.5 * nu_fus * N_ions * E_DD
    P_fe_W = I_fe * Phi
    return dict(E_surf=E_surf, J_fe=J_fe, I_fe=I_fe, P_fe=P_fe_W, N_l=N_l, n=n, E_ion=E_ion, v=v, sig=sig,
                nu_fus=nu_fus, nu_counter=nu_counter, nu_co=nu_co, tau_coul=tau_coul, tau_cx=tau_cx, tau=tau,
                Qsci=Qsci, Qsci_coul=Qsci_coul, nu_ionz=nu_ionz, N_ions=N_ions, P_ion=P_ion_W, P_fus=P_fus_W, n_gas=n_gas)


def run(name, P, verbose=True):
    x = physics(P)
    bop = {k: v * 1e-3 for k, v in BOP_KW.items()}
    bop["field emission from the wire (supply side)"] = x["P_fe"] / 0.85 * 1e-6
    c = Concept(P_fus=x["P_fus"] * 1e-6, f_n=F_N_DD, M_n=1.0, P_heat=x["P_ion"] * 1e-6, eta_heat=0.85,
                superconducting=False, R_eq=2 * P["R"] if P["L"] < 2 * P["R"] else P["L"], eta_th=P["eta_th"],
                extra_thermal=x["P_fe"] * 1e-6, extra_recirc=bop, name=f"Kingdon counter-orbit {name}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    c.P_fus = 0.0
    r0 = evaluate(c, Assumptions(P_site_ref=0.0))
    if verbose:
        print(f"--- {name}: Phi {P['Phi']:.0f} kV, wire {P['r_w'] * 1e3:.2f} mm, R {P['R']} m, L {P['L']} m,"
              f" f_sc {P['f_sc']}, f_s {P['f_s']}, p {P['p_Pa']:.0e} Pa, beta {P['beta']}, gamma {P['gamma']}")
        print(f"  wire surface field {x['E_surf'] / 1e6:.1f} MV/m (x beta {P['beta']} = {x['E_surf'] * P['beta'] / 1e9:.2f} GV/m);"
              f" FN current {x['I_fe']:.3e} A -> {x['P_fe']:.3e} W")
        print(f"  ion line density cap {x['N_l']:.3e} /m, mean density {x['n']:.3e} m^-3, stored ions {x['N_ions']:.3e}")
        print(f"  ion energy on orbit {x['E_ion']:.0f} keV, v {x['v']:.3e} m/s, sigma_DD(E_cm {2 * x['E_ion']:.0f} keV)"
              f" {x['sig']:.3e} m^2")
        print(f"  per ion: fusion {x['nu_fus']:.3e}/s; Coulomb deflection counter {x['nu_counter']:.3e}/s,"
              f" co-rotating {x['nu_co']:.3e}/s; loss time Coulomb {x['tau_coul']:.3e} s, residual-gas cx"
              f" {x['tau_cx']:.3e} s (gas {x['n_gas']:.2e} m^-3); gas ionisation {x['nu_ionz']:.3e}/s")
        print(f"  Q_sci {x['Qsci']:.3e}   (perfect vacuum, Coulomb only, density-free ceiling {x['Qsci_coul']:.3e})")
        print(f"  P_fus {x['P_fus']:.3e} W, ion + secondary + gas loss power {x['P_ion']:.3e} W")
        print(report(r))
        print(f"  [kW scale] gross {r['P_gross'] * 1e3:.3e} kW, recirc {r['P_recirc'] * 1e3:.4g} kW, Q_eng {r['Q_eng']:.3e}"
              f"  (fusion-off floor {r0['Q_eng']:.3e}; fusion share of gross {1 - r0['P_gross'] / r['P_gross']:.1e})")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
            if v > 1e-12:
                print(f"      {k:44s} {v * 1e3:12.5g} kW")
    return dict(Q_eng=r["Q_eng"], Q_eng_nofus=r0["Q_eng"], Q_sci=x["Qsci"], Q_coul=x["Qsci_coul"], P_fus=x["P_fus"])


def scaling():
    """P_fus per metre is set by the line-charge cap alone: (N_l/2)^2 sigma 2v E / A, N_l ~ eps0 Phi."""
    print("--- size scaling at the nominal point (P_fus per metre of wire ~ Phi^2 / R^2 at fixed ratios)")
    base = POINTS["nominal"]
    for R in (0.01, 0.03, 0.1, 0.3, 1.0):
        P = dict(base, R=R, r_w=base["r_w"] * R / base["R"])
        x = physics(P)
        print(f"  R {R:5.2f} m  r_w {P['r_w'] * 1e3:6.2f} mm  n {x['n']:.2e} m^-3  P_fus/L {x['P_fus'] / P['L']:.3e} W/m"
              f"  wire field {x['E_surf'] / 1e6:6.1f} MV/m  FN {x['P_fe']:.2e} W  Q_sci {x['Qsci']:.2e}")
    print("--- wire radius trade at the nominal point (loss cone vs field emission)")
    for rw in (0.1e-3, 0.25e-3, 0.5e-3, 1e-3, 2e-3, 5e-3):
        x = physics(dict(base, r_w=rw))
        print(f"  r_w {rw * 1e3:5.2f} mm  field {x['E_surf'] / 1e6:6.1f} MV/m  FN power {x['P_fe']:.2e} W"
              f"  Coulomb-only Q_sci {x['Qsci_coul']:.3e}  P_fus {x['P_fus']:.2e} W")
    print("--- density-free Coulomb ceiling vs ion energy (f_s = 1, gamma = 0, perfect vacuum)")
    for E in (25, 50, 100, 200, 400):
        x = physics(dict(base, Phi=E / base["kappa"], f_s=1.0, p_Pa=1e-30, gamma=0.0))
        print(f"  E_ion {E:4d} keV (E_cm {2 * E} keV)  Q_sci ceiling {x['Qsci_coul']:.3e}")


if __name__ == "__main__":
    res = {k: run(k, P) for k, P in POINTS.items()}
    scaling()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} (floor {v['Q_eng_nofus']:.2e}) Q_sci {v['Q_sci']:.2e}"
                                  f" (Coulomb ceiling {v['Q_coul']:.2e})" for k, v in res.items()))
