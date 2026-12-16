"""Refutation of c3-xray-tpv-blanket: corrected whole-plant ledger for the incandescent-shell TPV converter.

Run from the repo root:  .envs/sys/bin/python research/invent/c3-xray-tpv-blanket/refute.py   (~5 s)

Imports the proposer's model.py unchanged. Corrections, applied one at a time on the nominal point and then together:
  1. TPV data: Fan et al. 2020 measured 32 % at a 1455 K emitter, not 1728 K; LaPotin 2022 adds 39.3 % at 2400 K.
  2. Cavity limit: a finned surface inside an envelope cannot emit more than a blackbody of the envelope area,
     eps * f_A <= 1 (Kirchhoff; second law). The proposer has eps*f_A = 1.27 (nominal) and 3.48 (optimistic).
  3. Spectral consistency: the measured 30-41 % efficiencies need the cell to reflect sub-gap photons back to the
     emitter (R ~ 0.95-0.98). Then the net power the cells take is at most
         q_cap = sigma T^4 [F_in(x) + (1 - R)(1 - F_in(x))],   x = E_g / kT,
     with a black emitter, view factor 1 and a black above-gap cell (all generous). The proposer used the
     full-spectrum balance eps sigma T^4 with the filtered efficiency: the two cannot hold together.
  4. Tungsten evaporation: the emitter coats the cells (and the filter); the lifetime-limited emitter temperature
     is ~2100 K, not 2400-2673 K.
  5. Heating wall-plug 0.6 (range 0.4-0.9), not 0.9: the host is unspecified; 0.9 holds only for a DC-biased host.
  6. Coil outside the shell: bore radius >= 0.65 m, length >= 1.3 m, finite-solenoid field factor.
  7. Neutron heat: a 1 m device with no blanket captures ~20 % of the 2.45 MeV neutron energy, not 100 %.
  8. Heat rejection fans for the cell loop, 1.5 % of rejected heat [invented].
"""
import os
import sys

import numpy as np
from scipy.integrate import quad

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as M  # noqa: E402  (proposer's file, not edited)
from ledger import Concept, evaluate  # noqa: E402
from reactor.plant import Assumptions  # noqa: E402

SIG = M.SIGMA_SB
KB_EV = 8.617333e-5
MU0 = M.MU0

# corrected TPV efficiency envelope (best measured cell efficiency vs emitter temperature), each point sourced:
#   1455 K 0.32  Fan et al. 2020, Nature 586, 237 (air-bridge InGaAs, SiC emitter at 1455 K) [measured]
#   1480 K 0.291 Omair et al. 2019, PNAS 116, 15356 (1207 C emitter) [measured; below the envelope, dropped]
#   2123 K 0.388 Tervo et al. 2022, Joule 6, 2566 (1850 C emitter, 3.78 W/cm^2 electric) [measured]
#   2400 K 0.393 LaPotin et al. 2022, Nature 604, 287 (2127 C, tandem cell) [measured]
#   2673 K 0.411 LaPotin et al. 2022, Nature 604, 287 (2400 C, 2.39 W/cm^2 electric) [measured]
#   800 K 0 floor kept from the proposer [invented]
TPV_K = np.array([800.0, 1455.0, 2123.0, 2400.0, 2673.0])
TPV_ETA = np.array([0.0, 0.32, 0.388, 0.393, 0.411])
# measured net heat flux into the cell at those efficiencies (electric density / efficiency) [measured]
Q_NET_TERVO = 3.78e4 / 0.388      # W/m^2 at 2123 K
Q_NET_LAPOTIN = 2.39e4 / 0.411    # W/m^2 at 2673 K


def eta_cell(T, corrected=True):
    if not corrected:
        return M.eta_tpv(T)
    return float(np.interp(T, TPV_K, TPV_ETA, left=0.0, right=TPV_ETA[-1]))


def f_inband(x):
    """Fraction of blackbody power above photon energy x kT (Planck)."""
    v, _ = quad(lambda t: t ** 3 / np.expm1(t), x, 60)
    return 15 / np.pi ** 4 * v


def q_cap(T, x=5.0, R=0.95):
    """Upper bound on the net radiative flux into a spectrally selective TPV cell (W/m^2): black emitter, view 1."""
    F = f_inband(x)
    return SIG * T ** 4 * (F + (1 - R) * (1 - F))


# tungsten vapour pressure: Szwarc, Plante & Diamond 1965, J. Res. NBS 69A, 417: log10 P(atm) = 7.933 - 45087/T,
# measured 2574-3183 K; below 2574 K it is [extrapolated]
M_W = 183.84 * 1.66054e-27
N_W = 19250.0 / M_W                 # atoms/m^3, solid W


def w_vapour_Pa(T):
    return 10 ** (7.933 - 45087.0 / T) * 101325.0


def w_deposit_nm_per_year(T, area_ratio=1.0):
    """Hertz-Knudsen evaporation (alpha = 1) from the emitter outer face, all landing on the cells."""
    flux = w_vapour_Pa(T) / np.sqrt(2 * np.pi * M_W * 1.380649e-23 * T)
    return flux / N_W * area_ratio * 3.156e7 * 1e9


def t_for_deposit(nm_per_year):
    lo, hi = 1500.0, 3000.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if w_deposit_nm_per_year(mid) < nm_per_year:
            lo = mid
        else:
            hi = mid
    return lo


def richardson_A_m2(T, phi=4.54, A_G=60e4):
    """Thermionic emission of W (Richardson-Dushman, A_G 60 A cm^-2 K^-2, phi 4.54 eV; Herring & Nichols 1949,
    Rev. Mod. Phys. 21, 185) [measured]."""
    return A_G * T ** 2 * np.exp(-phi / (KB_EV * T))


def solenoid_MW(B, a, L, t=0.10, finite=True):
    """Copper solenoid ohmic power; the finite-length factor sqrt(L^2 + 4a^2)/L on the current for the centre field."""
    k = np.sqrt(L ** 2 + 4 * a ** 2) / L if finite else 1.0
    return M.copper_solenoid_MW(B, a=a, L=L, t=t) * k ** 2


DEFAULT = dict(eta_corr=False, cavity=False, cap=False, x=5.0, R_bsr=0.95, q_override=None, T_life=None,
               eta_heat=0.9, coil=(0.30, 1.0, False), M_n=1.0, fan=0.0)


def host(p, fix=None, Q_sci=None, P_fus=None):
    """Proposer's host with the corrections in `fix` switched on. Returns (ledger dict, info dict)."""
    f = dict(DEFAULT, **(fix or {}))
    Q = p["Q_sci"] if Q_sci is None else Q_sci
    Pf = p["P_fus_MW"] if P_fus is None else P_fus
    P_heat = Pf / Q
    P_nonn = (1 - M.F_N_DD) * Pf + P_heat
    P_on = p["coverage"] * P_nonn * 1e6                     # W the proposer sends to the shell
    T_max = p["T_max"] if f["T_life"] is None else f["T_life"]
    R_cell = p["R_shell"] + 0.05
    A_shell = 4 * np.pi * p["R_shell"] ** 2
    A_cell = 4 * np.pi * R_cell ** 2
    if f["cap"] or f["q_override"] is not None:
        qf = (lambda T: f["q_override"] * (T / 2123.0) ** 4) if f["q_override"] is not None else \
             (lambda T: q_cap(T, f["x"], f["R_bsr"]))
        if qf(T_max) * A_cell >= P_on:                      # cells can take it all below T_max
            lo, hi = 300.0, T_max
            for _ in range(60):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if qf(mid) * A_cell < P_on else (lo, mid)
            T, P_tpv = hi, P_on
        else:
            T, P_tpv = T_max, qf(T_max) * A_cell
        fA = 1.0
    else:
        T, fA = M.shell_temperature(P_on, p["R_shell"], p["eps"], T_max=T_max)
        P_tpv = P_on
        if f["cavity"]:                                     # eps*f_A <= 1: at most a blackbody of the envelope
            P_tpv = min(P_on, SIG * A_shell * (T ** 4 - 320.0 ** 4))
    eta_sys = eta_cell(T, f["eta_corr"]) * p["f_cav"]
    P_tpv_MW = P_tpv * 1e-6
    P_cell_heat = P_tpv_MW * (1 - eta_sys)
    a, L, fin = f["coil"]
    bop = {"host: vacuum (turbo + roots)": 5e-3, "host: controls, diagnostics": 5e-3,
           "host: TPV cell cooling loop": 0.02 * P_cell_heat, "host: cell heat rejection fans": f["fan"] * P_cell_heat}
    c = Concept(P_fus=Pf, f_n=M.F_N_DD, M_n=f["M_n"], P_heat=P_heat, eta_heat=f["eta_heat"],
                f_dc=P_tpv_MW / P_nonn, eta_dc=eta_sys, dc_waste_to_turbine=0.0,
                P_coil_resistive=solenoid_MW(p["B"], a, L, finite=fin), superconducting=False, R_eq=0.5,
                eta_th=p["eta_th"], extra_recirc=bop, name="TPV host corrected")
    r = evaluate(c, Assumptions(P_site_ref=0.0))
    info = dict(T=T, fA=fA, eta_sys=eta_sys, P_tpv=P_tpv_MW, P_nonn=P_nonn, P_on=P_on * 1e-6, A_cell=A_cell,
                epsfA=p["eps"] * fA, Q_sci=Q)
    return r, info


def q_needed(p, fix):
    lo, hi = 1e-3, 1e5
    if host(p, fix, Q_sci=hi)[0]["Q_eng"] < 1:
        return np.inf
    for _ in range(80):
        mid = np.sqrt(lo * hi)
        lo, hi = (mid, hi) if host(p, fix, Q_sci=mid)[0]["Q_eng"] < 1 else (lo, mid)
    return hi


T_LIFE = 2100.0
COIL_OUT = (0.65, 1.3, True)
LADDER = [
    ("proposer nominal (model.py)", {}),
    ("1 TPV data corrected (Fan at 1455 K, LaPotin 2400 K)", dict(eta_corr=True)),
    ("2 cavity limit eps*f_A <= 1", dict(cavity=True)),
    ("3 spectral flux cap on the cells (x 5, R 0.95)", dict(cap=True)),
    ("4 emitter at 2100 K (W evaporation life)", dict(T_life=T_LIFE)),
    ("5 heating wall-plug 0.6", dict(eta_heat=0.6)),
    ("6 coil outside the shell (a 0.65, L 1.3, finite)", dict(coil=COIL_OUT)),
    ("7 neutron capture 20 % (no blanket)", dict(M_n=0.2)),
    ("8 cell-loop fans 1.5 %", dict(fan=0.015)),
]
NOMINAL_FIX = {}
for _, d in LADDER:
    NOMINAL_FIX.update(d)
LOW_FIX = dict(NOMINAL_FIX, cap=False, q_override=Q_NET_TERVO, T_life=2000.0, eta_heat=0.4)
HIGH_FIX = dict(NOMINAL_FIX, T_life=2200.0, R_bsr=0.98, eta_heat=0.9, coil=(0.30, 1.0, False), M_n=1.0, fan=0.0)


def pb11_corrected():
    r, Ti, Te, xB, Zeff, pb, W = M.pb11_hot_ion_state()
    eta_sys = eta_cell(T_LIFE) * M.POINTS["nominal"]["f_cav"]
    print(f"  hot-ion p-11B P_fus/P_br {r:.3f}; corrected system TPV efficiency at {T_LIFE:.0f} K {eta_sys:.3f}")
    for eh in (0.9, 0.6, 0.4):
        for s in (0.0, 5.6, 23.1):                         # P_syn/P_br from the proposer's own Albajar runs
            q = r / (1 - r + s)
            print(f"   eta_heat {eh}: P_syn/P_br {s:4.1f} (perfect transport) -> Q_sci {q:.2f}, Q_eng ceiling"
                  f" eta_heat eta_sys (1 + Q_sci) = {eh * eta_sys * (1 + q):.2f}")


if __name__ == "__main__":
    nom = M.POINTS["nominal"]
    print("=== check of the measured flux behind the efficiencies, against the generous cap")
    for T, qm, src in ((2123.0, Q_NET_TERVO, "Tervo 2022"), (2673.0, Q_NET_LAPOTIN, "LaPotin 2022")):
        print(f"  {src}: emitter {T:.0f} K, measured net flux into cell {qm / 1e4:.1f} W/cm^2; cap (x 5, R 0.95)"
              f" {q_cap(T) / 1e4:.1f} W/cm^2; full blackbody {SIG * T ** 4 / 1e4:.0f} W/cm^2")
    print(f"  F_in(x=5) = {f_inband(5.0):.3f}, F_in(x=5.5) = {f_inband(5.5):.3f}")

    print("\n=== proposer's own shell: required eps*f_A")
    for k, p in M.POINTS.items():
        _, i = host(p)
        print(f"  {k:11s}: T {i['T']:.0f} K, f_A {i['fA']:.2f}, eps*f_A {i['epsfA']:.2f}"
              f" {'> 1: violates the cavity (Kirchhoff) limit' if i['epsfA'] > 1 else '<= 1 ok'}")

    print("\n=== tungsten emitter: evaporation onto the cells (Szwarc 1965 fit) and thermionic emission")
    for T in (2000, 2100, 2200, 2400, 2673):
        print(f"  {T} K: P_v {w_vapour_Pa(T):.1e} Pa, W film on cells {w_deposit_nm_per_year(T):.2e} nm per full-power year"
              f" (1 nm in {1 / w_deposit_nm_per_year(T) * 8766:.3g} h), thermionic {richardson_A_m2(T):.2e} A/m^2")
    print(f"  emitter T for 5 nm/yr: {t_for_deposit(5.0):.0f} K; for 10 nm/yr: {t_for_deposit(10.0):.0f} K (W 10 nm film absorbs"
          f" ~20 % in the near IR [extrapolated from W optical constants])")

    print("\n=== cumulative correction ladder on the nominal point (P_fus 5 MW, host Q_sci 1 assumed)")
    fix = {}
    for label, d in LADDER:
        fix.update(d)
        r, i = host(nom, fix)
        print(f"  {label:52s}: Q_eng {r['Q_eng']:.3f}  T {i['T']:.0f} K  eta_sys {i['eta_sys']:.3f}  TPV takes"
              f" {i['P_tpv']:.2f} of {i['P_nonn']:.2f} MW  TPV el {r['P_dc_el'] * 1e3:.0f} kW  recirc {r['P_recirc'] * 1e3:.0f} kW")
    print("\n=== each correction alone on the proposer's nominal")
    for label, d in LADDER[1:]:
        print(f"  {label:52s}: Q_eng {host(nom, d)[0]['Q_eng']:.3f}")

    print("\n=== geometry the nominal power would need at the cap (emitter 2100 K)")
    _, i = host(nom, NOMINAL_FIX)
    need = i["P_on"] * 1e6 / q_cap(T_LIFE)
    print(f"  cells needed {need:.1f} m^2 -> sphere radius {np.sqrt(need / 4 / np.pi):.2f} m (proposer: 0.55 m, {i['A_cell']:.1f} m^2);"
          f" at Tervo's measured flux {i['P_on'] * 1e6 / (Q_NET_TERVO * (T_LIFE / 2123) ** 4):.0f} m^2")
    print(f"  wall loading on the 0.5 m shell {i['P_on'] / (4 * np.pi * 0.25):.2f} MW/m^2 vs radiative cap"
          f" {q_cap(T_LIFE) * (0.55 / 0.5) ** 2 / 1e6:.2f} MW/m^2")
    print(f"  coil: proposer {M.copper_solenoid_MW(1.0) * 1e3:.0f} kW at 1 T; outside the shell {solenoid_MW(1.0, COIL_OUT[0], COIL_OUT[1], finite=COIL_OUT[2]) * 1e3:.0f} kW")

    print("\n=== corrected points")
    res = {}
    for name, p, fx in (("low (proposer pessimistic, measured flux, 2000 K, eta_heat 0.4)", M.POINTS["pessimistic"], LOW_FIX),
                        ("nominal (all corrections)", nom, NOMINAL_FIX),
                        ("high (proposer optimistic, 2200 K, R 0.98, eta_heat 0.9, proposer coil, M_n 1)", M.POINTS["optimistic"], HIGH_FIX)):
        r, i = host(p, fx)
        res[name] = (r, i)
        print(f"  {name}: Q_eng {r['Q_eng']:.3f} at host Q_sci {i['Q_sci']:.1f} [invented]; T {i['T']:.0f} K, eta_sys {i['eta_sys']:.3f},"
              f" TPV share of non-neutron power {i['P_tpv'] / i['P_nonn']:.2f}; host Q_sci for Q_eng = 1: {q_needed(p, fx):.3g}")

    print("\n=== Q_eng vs host Q_sci on the corrected nominal (fixed P_fus 5 MW) and the heater round-trip floor")
    for q in (1e-3, 0.1, 1.0, 3.0, 10.0, 100.0, 1e4):
        print(f"  Q_sci {q:7.3g}: Q_eng {host(nom, NOMINAL_FIX, Q_sci=q)[0]['Q_eng']:.3f}")
    print("  (at Q_sci -> 0 the shell only returns heater power: Q_eng -> eta_heat x eta_sys x TPV share, no fusion in it)")

    print("\n=== aneutronic bound with corrected heating and emitter temperature")
    pb11_corrected()

    rn, inom = res["nominal (all corrections)"]
    rl = res[list(res)[0]][0]
    rh = res[list(res)[2]][0]
    print(f"\nSUMMARY corrected: nominal Q_eng {rn['Q_eng']:.3f} (host Q_sci 1 assumed), range {rl['Q_eng']:.3f} - {rh['Q_eng']:.3f};"
          f" proposer 0.436")
