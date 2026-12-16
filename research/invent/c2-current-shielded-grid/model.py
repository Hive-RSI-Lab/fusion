"""c2-current-shielded-grid: a fusor cathode grid made of current-carrying copper tubes, so the
azimuthal field round each wire turns the ions away before they strike it (magnetic insulation of the
grid against ions, the ion analogue of the Polywell MaGrid).

Run from the repo root:  .envs/sys/bin/python research/invent/c2-current-shielded-grid/model.py   (~1 s)

Chain:
 1. exact insulation condition from canonical momentum: an ion with no initial momentum along the wire
    cannot reach the wire surface if e*mu0*I*ln(L/a)/(2*pi) >= p  (Hull-type cutoff, ion version);
 2. the ohmic power and the melt time of the wire at that current;
 3. the passes that remain: grid crossings (transparency raised by the field) and charge exchange on
    the fill gas, which no field stops (a fast neutral flies straight to the wall);
 4. the yield per ion, capped by the thick-target yield (the gas target stops the ion anyway), so the
    best any grid shielding can do is Q_sci = Y_thick * E_fus / E_ion;
 5. the whole-plant ledger with the coil, the HV supply, secondaries and the bench balance of plant.
"""
import os
import sys

import numpy as np
from scipy.integrate import quad

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph  # noqa: E402
from ledger import Concept, evaluate, report  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

M_D = 2.01410 * ph.AMU
F_N_DD = 0.5 * 2.45 / (0.5 * 3.27 + 0.5 * 4.03)    # neutron share of prompt D-D energy (equal branches)
E_DD = 0.5 * (3.27 + 4.03) * ph.MEV                 # mean prompt energy per D-D reaction, J
RHO_CU = 1.72e-8                                     # copper resistivity at 293 K, ohm m (CRC Handbook)
ACTION_CU = 8.0e16                                   # copper adiabatic melt action integral, A^2 s / m^2 (fuse data, see README)
K_B = 1.380649e-23

# bench balance of plant, kW electric (README table): same items as the garage fusor (fusor/BUILD.md)
BOP_KW = {"bench: turbo + rough pump": 0.8, "bench: chiller for grid feed and supply": 1.0,
          "bench: controls, DAQ, diagnostics": 0.5, "bench: HV supply idle": 0.1,
          "bench: D2 gas handling": 0.05}

# Bosch & Hale, NF 32 (1992) 611, Table IV: S(E) = A1 + E(A2 + E(A3 + E(A4 + E A5))) keV mb, E = CM keV.
BHS = {"DDn": (31.3970, [5.3701e4, 3.3027e2, -1.2706e-1, 2.9327e-5, -2.5151e-9]),
       "DDp": (31.3970, [5.5576e4, 2.1054e2, -3.2638e-2, 1.4987e-6, 1.8181e-10])}

# H+ + H2 electron capture (= D+ + D2 at the same energy per nucleon), cm^2, read from the
# Barnett 1990 ORNL-6086 recommended curve to about +-30 % [extrapolated]
CX_EU = np.array([1.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0])          # keV/u
CX_S = np.array([9e-16, 8e-16, 6.5e-16, 4e-16, 1.0e-16, 2.5e-17, 4e-18])


def sigma_dd(E_cm_keV):
    """Total D-D cross-section, both branches, m^2 (Bosch-Hale 1992 Table IV, valid 0.5-5000 keV)."""
    E = max(E_cm_keV, 0.5)
    s = 0.0
    for r in ("DDn", "DDp"):
        BG, A = BHS[r]
        S = A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))
        s += S / (E * np.exp(BG / np.sqrt(E))) * 1e-31
    return s


def eps_stop(E_lab_keV, scale=1.0):
    """Electronic stopping cross-section of D in D2 gas per molecule, eV m^2.
    Bethe at 100 keV/u gives 1.16e-14 eV cm^2 per H2 molecule (I = 19.2 eV); below the Bragg peak the
    stopping falls as velocity (Lindhard-Scharff), so eps = 1.0e-14 * min(1, sqrt(E_u / 50 keV)) eV cm^2
    [extrapolated, +-30 % via `scale`]."""
    Eu = E_lab_keV / 2.0
    return scale * 1.0e-14 * min(1.0, np.sqrt(Eu / 50.0)) * 1e-4


def sigma_cx(E_lab_keV):
    return np.exp(np.interp(np.log(E_lab_keV / 2.0), np.log(CX_EU), np.log(CX_S))) * 1e-4


def thick_target_yield(E0_keV, scale=1.0):
    """Fusions per deuteron stopped in D2 gas (2 target D per molecule). Density-independent."""
    f = lambda E: 2.0 * sigma_dd(E / 2.0) / eps_stop(E, scale) * 1e3   # per keV
    return quad(f, 1.0, E0_keV, limit=200)[0]


def insulation_current(E_keV, L_over_a):
    p = np.sqrt(2 * M_D * E_keV * 1e3 * ph.E_CH)
    return 2 * np.pi * p / (ph.E_CH * ph.MU0 * np.log(L_over_a)), p


POINTS = {
    # V kV, I_beam A, fill pressure Pa, geometric transparency, secondary yield gamma, I_wire / I_crit,
    # grid radius m, chamber radius m, wire tube outer radius m, wires, eta_th, stopping scale
    "pessimistic": dict(V=40.0, I=0.010, p_Pa=1.0, T=0.95, gamma=3.0, f_I=0.1, Rg=0.025, Rc=0.075,
                        a=2e-3, n_w=8, eta_th=0.03, s_stop=1.3),
    "nominal": dict(V=60.0, I=0.020, p_Pa=0.1, T=0.95, gamma=2.0, f_I=0.5, Rg=0.025, Rc=0.10,
                    a=2e-3, n_w=8, eta_th=0.05, s_stop=1.0),
    "optimistic": dict(V=150.0, I=0.050, p_Pa=1e-3, T=0.97, gamma=0.0, f_I=1.0, Rg=0.05, Rc=0.25,
                       a=3e-3, n_w=6, eta_th=0.08, s_stop=0.7),
}


def run(name, P, verbose=True):
    V, I = P["V"], P["I"]
    E0 = V                                  # keV, singly charged D accelerated through V
    n_mol = P["p_Pa"] / (K_B * 300.0)       # D2 molecules / m^3 at 300 K
    lam_cx = 1.0 / (n_mol * sigma_cx(E0))
    # 1. insulation current. L/a: ion starts unmagnetised at the grid-cell half width ~ pi*Rg/n_w
    L = np.pi * P["Rg"] / P["n_w"] * 2
    Icrit, p = insulation_current(E0, L / P["a"])
    Iw = P["f_I"] * Icrit
    B_surf = ph.MU0 * Iw / (2 * np.pi * P["a"])
    # 2. ohmic power (thin tube: wall 0.5 mm; the current flows in the wall at these ms pulse widths)
    l_w = np.pi * P["Rg"]                  # half great circle per wire
    t_wall = 0.5e-3
    A_cu = np.pi * (P["a"] ** 2 - (P["a"] - t_wall) ** 2)
    R_w = RHO_CU * l_w / A_cu
    P_coil_W = P["n_w"] * Iw ** 2 * R_w * 1.5        # x1.5 for feeds and the isolation transformer [invented]
    t_melt = ACTION_CU / (Iw / A_cu) ** 2 if Iw > 0 else np.inf
    # 3. passes. Effective per-crossing transparency: the field removes the intercept linearly up to I_crit [invented]
    T_eff = 1 - (1 - P["T"]) * max(0.0, 1 - P["f_I"])
    s_grid = T_eff ** 2                                   # one pass = in and out through the grid
    s_cx = np.exp(-2 * P["Rc"] / lam_cx)                  # charge exchange anywhere along the 2*Rc chord
    s = s_grid * s_cx
    N_pass = 1.0 / (1.0 - s) if s < 1 else np.inf
    ell = 2 * P["Rc"] * N_pass + P["Rc"] * (1 - s_cx) / (1 - s)    # ion path + mean fast-neutral flight
    f_end_grid = (1 - s_grid) / (1 - s)                    # share of ions that end on the grid
    # 4. yield per ion
    sig_mol = 2 * sigma_dd(E0 / 2)
    Y_path = n_mol * sig_mol * ell
    Y_thick = thick_target_yield(E0, P["s_stop"])
    range_m = E0 * 1e3 / (n_mol * eps_stop(E0, P["s_stop"]))      # rough range at the entry stopping
    Y = Y_path if ell < 0.3 * range_m else min(Y_path, Y_thick)
    E_per_ion = E0 * 1e3 * ph.E_CH * (1 + P["gamma"] * f_end_grid * (1 - P["f_I"]))   # secondaries magnetically held
    Qsci = Y * E_DD / E_per_ion
    Qsci_ceiling = Y_thick * E_DD / (E0 * 1e3 * ph.E_CH)
    # rates
    ions = I / ph.E_CH / (1 + P["gamma"] * f_end_grid * (1 - P["f_I"]))
    P_beam_W = I * V * 1e3
    rate = ions * Y
    P_fus_W = rate * E_DD
    # 5. ledger, MW
    bop = {k: v * 1e-3 for k, v in BOP_KW.items()}
    c = Concept(P_fus=P_fus_W * 1e-6, f_n=F_N_DD, M_n=1.0, P_heat=P_beam_W * 1e-6, eta_heat=0.85,
                superconducting=False, P_coil_resistive=P_coil_W * 1e-6, R_eq=P["Rc"] * 2, eta_th=P["eta_th"],
                extra_recirc=bop, name=f"current-shielded grid {name}")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    c.P_fus = 0.0
    r0 = evaluate(c, Assumptions(P_site_ref=0.0))
    if verbose:
        print(f"--- {name}: V {V:.0f} kV, I {I * 1e3:.0f} mA, fill {P['p_Pa']:.0e} Pa, grid T {P['T']}, gamma {P['gamma']},"
              f" I_wire/I_crit {P['f_I']}")
        print(f"  ion momentum p/e {p / ph.E_CH:.4f} T m; insulation current per wire I_crit {Icrit / 1e3:.1f} kA"
              f" (L/a {L / P['a']:.1f}); run at {Iw / 1e3:.1f} kA, B at wire surface {B_surf:.1f} T")
        print(f"  per-wire resistance {R_w * 1e3:.3f} mOhm; coil power ({P['n_w']} wires, x1.5 feeds) {P_coil_W / 1e3:.3e} kW;"
              f" copper melt time at that current {t_melt * 1e3:.3g} ms")
        print(f"  D2 {n_mol:.2e} m^-3; charge-exchange mean free path {lam_cx:.3g} m vs chord {2 * P['Rc']:.2f} m;"
              f" slowing range {range_m:.3g} m")
        print(f"  per-crossing transparency {T_eff:.4f}; survival per pass grid {s_grid:.4f} x cx {s_cx:.4f};"
              f" passes {N_pass:.3g}; ions ending on grid {f_end_grid:.2f}")
        print(f"  yield per ion: path {Y_path:.3e}, thick-target ceiling {Y_thick:.3e} -> used {Y:.3e}")
        print(f"  fusion rate {rate:.3e} /s, P_fus {P_fus_W:.3e} W, beam {P_beam_W:.0f} W")
        print(f"  Q_sci {Qsci:.3e}   (ceiling with a perfect grid: {Qsci_ceiling:.3e})")
        print(report(r))
        print(f"  [kW scale] gross {r['P_gross'] * 1e3:.3e} kW, recirc {r['P_recirc'] * 1e3:.4g} kW, Q_eng {r['Q_eng']:.3e}"
              f"  (fusion-off floor {r0['Q_eng']:.3e}; fusion share of gross {1 - r0['P_gross'] / r['P_gross']:.1e})")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
            if v > 1e-12:
                print(f"      {k:36s} {v * 1e3:12.5g} kW")
    return dict(Q_eng=r["Q_eng"], Q_eng_nofus=r0["Q_eng"], Q_sci=Qsci, Q_ceiling=Qsci_ceiling, Icrit=Icrit,
                P_coil=P_coil_W, P_fus=P_fus_W, N=N_pass)


def ceiling_scan():
    print("--- thick-target ceiling: Q_sci with zero grid loss, gas target, vs ion energy")
    for E in (20, 40, 60, 100, 150, 300, 1000):
        Y = thick_target_yield(E)
        Ycx = 2 * sigma_dd(E / 2) / sigma_cx(E)     # fusions per ion before its first charge exchange, any density
        print(f"  E {E:5d} keV  Y_thick {Y:.3e}/ion  Q_sci,max {Y * E_DD / (E * 1e3 * ph.E_CH):.3e}"
              f"  | before first cx: Y {Ycx:.3e}, Q_sci {Ycx * E_DD / (E * 1e3 * ph.E_CH):.3e}"
              f"  I_crit(L/a=20) {insulation_current(E, 20)[0] / 1e3:.1f} kA")


def multiplier():
    """Gain over the unshielded grid at the same point (f_I = 0)."""
    print("--- multiplier on the plain fusor (same point, coil off)")
    for k, P in POINTS.items():
        base = run(k, dict(P, f_I=0.0), verbose=False)
        sh = run(k, P, verbose=False)
        print(f"  {k:11s}: Q_sci plain {base['Q_sci']:.3e} -> shielded {sh['Q_sci']:.3e} (x{sh['Q_sci'] / base['Q_sci']:.2f});"
              f" passes {base['N']:.3g} -> {sh['N']:.3g}")


if __name__ == "__main__":
    res = {k: run(k, P) for k, P in POINTS.items()}
    ceiling_scan()
    multiplier()
    print("SUMMARY  " + "  ".join(f"{k}: Q_eng {v['Q_eng']:.2e} (floor {v['Q_eng_nofus']:.2e}) Q_sci {v['Q_sci']:.2e}"
                                  for k, v in res.items()))
