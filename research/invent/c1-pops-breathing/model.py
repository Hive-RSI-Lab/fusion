"""c1-pops-breathing: an ion cloud breathing in the harmonic well of a uniform electron sphere (POPS), the one
known ion state that Coulomb collisions do not relax, with the electron background and the anharmonicity charged.

Run from the repo root:  .envs/sys/bin/python research/invent/c1-pops-breathing/model.py   (~2 s)

The loophole. In an exactly harmonic, isotropic well a Maxwellian ion cloud can breathe (contract to a hot core,
expand to a cold halo) for ever: the breathing mode is an exact solution of the Boltzmann equation with
collisions, so ion-ion collisions do not damp it (Boltzmann 1876; Guery-Odelin, Phys. Rev. A 66 (2002) 033613).
A uniform electron sphere makes such a well; POPS (Barnes & Nebel, Phys. Plasmas 5 (1998) 2498; Park et al.,
Phys. Rev. Lett. 95 (2005) 015003) uses it. Here Rider's ion-ion relaxation cost is removed by construction.
What is charged instead:
  1. the electrons that make the well are also a drag medium for the ions (Chandrasekhar drag at any v/v_te);
  2. the well stays harmonic only while the ion charge is a small fraction eps_sc of the electron charge at
     peak compression: n_i,peak <= eps_sc n_e, and n_e <= f_B n_Brillouin;
  3. residual anharmonicity (ion space charge, electron Debye edge) damps breathing at eps_anh x nu_ii;
  4. evaporation of the ion tail over the well edge (Ketterle & van Druten 1996);
  5. the electrons' own cyclotron cooling, the magnet, the drive, and the bench plant.
Size: cells of radius a (millimetres to centimetres) packed in a 0.1 m^3 bore inside a ~1 m magnet.
"""
import importlib.util
import os
import sys

import numpy as np
from scipy.optimize import brentq
from scipy.special import erf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import physics as ph                                    # noqa: E402
from ledger import Concept, evaluate                     # noqa: E402
from reactor.plant import Assumptions                    # noqa: E402

_spec = importlib.util.spec_from_file_location("hrb", os.path.join(HERE, "..", "c1-held-resonant-beam", "model.py"))
hrb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hrb)                            # reuse the copper-solenoid model

EPS0, E_CH, AMU, ME, MU0 = ph.EPS0, ph.E_CH, ph.AMU, ph.ME, ph.MU0
C_LIGHT = 2.99792458e8
KE2 = E_CH ** 2 / (4 * np.pi * EPS0)
M_D = 2.014 * AMU
E_DD = (0.5 * (3.27 + 4.03)) * ph.MEV                    # mean energy per D-D reaction (two branches ~equal)
F_N_DD = 0.5 * 2.45 / 3.65                               # neutron share of D-D energy


def drag_e(K, Te_keV, ne, Z=1, m_i=M_D):
    """Energy loss rate (W) of an ion of kinetic energy K (J) on Maxwellian electrons, any v/v_te:
    dE/dt = -4 pi n_e (e^2/4pi eps0)^2 Z^2 lnL / (m_e v) [erf x - (2x/sqrt pi)(1 + m_e/m_i) exp(-x^2)],
    x = v / sqrt(2 Te/m_e)  (Chandrasekhar 1943; NRL Plasma Formulary 2019 p. 31 energy-loss rate).
    Slow limit -> 4x^3/(3 sqrt pi), the Stix (1972) form."""
    v = np.sqrt(2 * K / m_i)
    x = v / np.sqrt(2 * Te_keV * 1e3 * E_CH / ME)
    lnL = ph.lnlambda_e(ne, max(Te_keV, 1e-3))
    G = erf(x) - 2 * x / np.sqrt(np.pi) * (1 + ME / m_i) * np.exp(-x * x)
    return 4 * np.pi * ne * KE2 ** 2 * Z ** 2 * lnL / (ME * v) * G


def nu_ii(n, T_keV, lnL=20.0, A=2.014):
    """Ion-ion collision rate 1/tau_i, tau_i = 2.09e7 T[eV]^1.5 sqrt(A) / (n[cm^-3] lnL) s (NRL Formulary 2019 p. 37)."""
    return n * 1e-6 * lnL / (2.09e7 * (T_keV * 1e3) ** 1.5 * np.sqrt(A))


def breathing_average(Tc, C, n):
    """Time-averaged <n^2 sigma v> factor relative to the peak, for one quarter period.
    sigma_x(t)^2 = r_c^2 cos^2 + r_m^2 sin^2 (exact for free motion in a harmonic well);
    local T = T_c (r_c/sigma)^2 (phase-space area conserved); density ~ sigma^-3."""
    th = np.linspace(0, np.pi / 2, 20001)
    s2 = np.cos(th) ** 2 + C ** 2 * np.sin(th) ** 2       # (sigma/r_c)^2
    T = Tc / s2
    sv = (ph.sigv_bh("DDn", T) + ph.sigv_bh("DDp", T))
    f = s2 ** -1.5 * sv / (ph.sigv_bh("DDn", Tc) + ph.sigv_bh("DDp", Tc))
    return np.trapezoid(f, th) / (np.pi / 2)


POINTS = {   # pessimistic, nominal, optimistic
    "pessimistic": dict(B=1.0, magnet="permanent", f_B=0.05, eps_sc=0.05, eps_anh=0.3, C=10.0, Tc=30.0, eta=4.0,
                        Te=None, eta_rf=0.3, eta_th=0.05, fill=0.2),
    "nominal":     dict(B=1.0, magnet="permanent", f_B=0.1, eps_sc=0.1, eps_anh=0.1, C=30.0, Tc=50.0, eta=5.0,
                        Te=None, eta_rf=0.5, eta_th=0.10, fill=0.3),
    "optimistic":  dict(B=3.0, magnet="copper", f_B=0.5, eps_sc=0.3, eps_anh=0.03, C=100.0, Tc=70.0, eta=6.0,
                        Te=None, eta_rf=0.7, eta_th=0.15, fill=0.5),
}
V_BORE = 0.1      # m^3 of magnet bore filled with cells [invented]
BOP_KW = {"bench: turbo + ion pumps (UHV for a non-neutral trap)": 1.0, "bench: controls, DAQ": 0.5,
          "bench: RF breathing drive idle": 0.5, "bench: D2 gas handling": 0.1}


def cell(p):
    B, Tc, eta = p["B"], p["Tc"], p["eta"]
    n_B = EPS0 * B ** 2 / (2 * ME)                      # Brillouin limit (Davidson 2001, Physics of Nonneutral Plasmas)
    ne = p["f_B"] * n_B
    Phi = eta * Tc * 1e3                                 # well depth in volts: e Phi = eta T_c
    a = np.sqrt(6 * EPS0 * Phi / (ne * E_CH))            # uniform sphere: Phi = n e a^2 / (6 eps0)
    omega = np.sqrt(ne * E_CH ** 2 / (3 * EPS0 * M_D))  # ion breathing (harmonic) frequency
    r_m = np.sqrt(Tc * 1e3 * E_CH / (M_D * omega ** 2))  # rms halo radius per dimension
    r_c = r_m / p["C"]
    n_pk = p["eps_sc"] * ne                              # harmonicity: ion charge << electron charge at the core
    N_i = n_pk * (2 * np.pi) ** 1.5 * r_c ** 3           # Gaussian cloud
    # fusion, identical particles: rate = 1/2 int n^2 dV <sv> = 1/2 N n_pk / 2^1.5 <sv> at the peak
    sv_c = ph.sigv_bh("DDn", Tc) + ph.sigv_bh("DDp", Tc)
    avg = breathing_average(Tc, p["C"], n_pk)
    P_fus = 0.5 * N_i * n_pk / 2 ** 1.5 * sv_c * avg * E_DD
    # electron drag: mean ion kinetic energy over the breathing cycle, flow + thermal, <K> = 3/4 T_c (1 + 1/C^2)
    K = 0.75 * Tc * 1e3 * E_CH * (1 + 1 / p["C"] ** 2)
    tau_c = 3 * np.pi * EPS0 * ME ** 3 * C_LIGHT ** 3 / (E_CH ** 4 * B ** 2)
    N_e = ne * 4 / 3 * np.pi * (np.sqrt(6 * EPS0 * Phi / (ne * E_CH))) ** 3
    cyc = lambda T: N_e * T * 1e3 * E_CH / tau_c          # noqa: E731   perpendicular energy Te per electron
    Te = p.get("Te")
    if Te is None:   # self-consistent: ion drag heating = electron cyclotron cooling (no external electron heat)
        Te = np.exp(brentq(lambda lt: N_i * drag_e(K, np.exp(lt), ne) - cyc(np.exp(lt)), np.log(2.6e-5), np.log(300.0)))
    P_e = N_i * drag_e(K, Te, ne)
    # anharmonic damping and evaporation, both at the (breathing-invariant) ion-ion collision rate
    nu = nu_ii(n_pk, Tc)
    E_br = 3 * Tc * 1e3 * E_CH                           # coherent breathing energy per ion
    P_anh = p["eps_anh"] * nu * N_i * E_br
    nu_ev = nu * eta * np.exp(-eta) / np.sqrt(2)          # tau_ev/tau_col = sqrt2 e^eta/eta (Ketterle & van Druten 1996)
    P_ev = nu_ev * N_i * (eta + 1) * Tc * 1e3 * E_CH
    # electrons: cyclotron cooling tau_c = 3 pi eps0 m_e^3 c^3/(e^4 B^2) (two perpendicular dof; Jackson 1999 ch. 14)
    P_cyc = cyc(Te)
    P_eheat = max(0.0, P_cyc - P_e)                       # extra electron heating if ion drag cannot hold Te
    lamD = np.sqrt(EPS0 * Te * 1e3 * E_CH / (ne * E_CH ** 2))
    P_abs = P_e + P_anh + P_ev + P_eheat
    return dict(n_B=n_B, ne=ne, Phi=Phi, a=a, omega=omega, r_m=r_m, r_c=r_c, n_pk=n_pk, N_i=N_i, sv_c=sv_c,
                avg=avg, P_fus=P_fus, P_e=P_e, P_anh=P_anh, P_ev=P_ev, P_cyc=P_cyc, P_eheat=P_eheat, P_abs=P_abs,
                Q_sci=P_fus / P_abs, Q_ii=P_fus / (P_anh + P_ev), Te=Te, nu=nu, lamD_a=lamD / a, K=K, halo_a=r_m / a)


def device(p, q, name):
    V_cell = (2 * q["a"]) ** 3                           # cubic packing cell
    n_cells = p["fill"] * V_BORE / V_cell
    P_fus = q["P_fus"] * n_cells * 1e-6                  # MW
    P_abs = q["P_abs"] * n_cells * 1e-6
    if p["magnet"] == "copper":
        P_coil = hrb.coil_power(p["B"], 0.35, 0.10, 1.0) * 1e-6
    else:
        P_coil = 0.0                                     # NdFeB Halbach, ~1 T bore, no power [measured class]
    extra = {k: v * 1e-3 for k, v in BOP_KW.items()}
    if P_coil:
        extra["coil cooling water (3 % of coil heat)"] = 0.03 * P_coil
    c = Concept(P_fus=P_fus, f_n=F_N_DD, M_n=1.0, f_dc=0.0, P_heat=P_abs, eta_heat=p["eta_rf"],
                superconducting=False, P_coil_resistive=P_coil, R_eq=1.0, eta_th=p["eta_th"], extra_recirc=extra,
                name=name)
    return evaluate(c, Assumptions(P_site_ref=0.0)), n_cells, P_coil


def main():
    print("== c1-pops-breathing (D-D) ==")
    res = {}
    for pname, p in POINTS.items():
        q = cell(p)
        r, n_cells, P_coil = device(p, q, f"POPS array ({pname})")
        res[pname] = (q, r)
        print(f"\n-- {pname}: B {p['B']} T ({p['magnet']}), f_B {p['f_B']}, eps_sc {p['eps_sc']}, eps_anh {p['eps_anh']}, "
              f"C {p['C']}, T_core {p['Tc']} keV, eta {p['eta']}; Te self-consistent {q['Te']*1e3:.3g} eV")
        print(f"   electron sphere: n_Brillouin {q['n_B']:.3g}, n_e {q['ne']:.3g} m^-3, well {q['Phi']/1e3:.0f} kV, "
              f"radius a {q['a']*1e3:.2f} mm, Debye/a {q['lamD_a']:.3f}, ion halo rms/a {q['halo_a']:.3f}")
        print(f"   ions: breathing {q['omega']/2/np.pi:.3g} Hz, core rms {q['r_c']*1e6:.1f} um, peak n_i {q['n_pk']:.3g} m^-3, "
              f"N_i {q['N_i']:.3g} per cell, <sv>_core {q['sv_c']:.3g} m^3/s, cycle-average factor {q['avg']:.3g}")
        print(f"   per cell (W): P_fus {q['P_fus']:.3g}, e-drag {q['P_e']:.3g}, anharmonic {q['P_anh']:.3g}, "
              f"evaporation {q['P_ev']:.3g}, electron cyclotron {q['P_cyc']:.3g} (extra heat {q['P_eheat']:.3g}), "
              f"P_abs {q['P_abs']:.3g}")
        print(f"   Q_sci {q['Q_sci']:.3g}   (e-drag share of P_abs {q['P_e']/q['P_abs']:.3f}; ion-ion nu {q['nu']:.3g} /s)")
        print(f"   ion-only ceiling (electrons free): P_fus/(P_anh+P_ev) = {q['Q_ii']:.3g}; eps_anh for 1 with no evaporation "
              f"{p['eps_anh'] * q['Q_ii'] * (q['P_anh'] + q['P_ev']) / q['P_anh']:.3g}")
        print(f"   array: {n_cells:.3g} cells in {p['fill']*V_BORE:.3g} m^3, P_fus {r['P_fus']*1e6:.3g} W, "
              f"P_abs {n_cells*q['P_abs']:.3g} W, magnet {P_coil*1e3:.3g} kW")
        print(f"   ledger: Q_eng {r['Q_eng']:.3g}, gross {r['P_gross']*1e3:.3g} kW, recirc {r['P_recirc']*1e3:.4g} kW")
        for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
            if v > 1e-12:
                print(f"      {k:50s} {v*1e3:10.4g} kW")

    # what it would take: Q_sci vs Te and eps_sc at the optimistic point (the two inputs that matter)
    print("\n-- scan at the optimistic point: Q_sci if electrons are held hot at Te (extra heat against cyclotron cooling charged)")
    for Te in (0.001, 0.01, 0.1, 1.0, 10.0, 30.0, 100.0):
        q = cell(dict(POINTS["optimistic"], Te=Te))
        print(f"   Te {Te:7.3f} keV: Q_sci {q['Q_sci']:.3g}, e-drag share {q['P_e']/q['P_abs']:+.2g} (negative: electrons heat the ions), Debye/a {q['lamD_a']:.3f}")
    print("-- scan at the optimistic point: Q_sci vs eps_sc (ion/electron charge at the core; 1 = well destroyed)")
    for e in (0.03, 0.1, 0.3, 1.0):
        q = cell(dict(POINTS["optimistic"], eps_sc=e))
        print(f"   eps_sc {e:4.2f}: Q_sci {q['Q_sci']:.3g}")
    print("-- density independence: Q_sci at the nominal point vs B (n_e ~ B^2, cells shrink ~ 1/B)")
    for B in (0.5, 1.0, 3.0, 10.0, 30.0):
        q = cell(dict(POINTS["nominal"], B=B))
        print(f"   B {B:5.1f} T: Q_sci {q['Q_sci']:.3g}, P_fus per m^3 of cells {q['P_fus']/(2*q['a'])**3:.3g} W/m^3")

    print("\n-- summary")
    for pname in POINTS:
        q, r = res[pname]
        print(f"   {pname:12s} D-D  Q_sci {q['Q_sci']:.3g}  Q_eng {r['Q_eng']:.3g}  P_fus {r['P_fus']*1e6:.3g} W")
    return res


if __name__ == "__main__":
    main()
