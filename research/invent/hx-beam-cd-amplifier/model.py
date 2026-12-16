"""HX hybrid (recirculating power x reactivity x beta x fuel cycle): replace ARC's lower-hybrid current
drive and ICRF heating with 1 MeV negative-ion neutral beams. The beam that must be paid for anyway as
current drive is also a beam-target fusion source and the core fuelling source. Its fast-ion pressure
competes with the thermal plasma for the beta budget.

Walls touched and how each is modelled:
  W4 (recirculating power): beam current-drive efficiency gamma_NB and beam wall-plug efficiency eta_NB
      set the electric draw that replaces ARC's 25 MW LHCD at 0.36 plus 13.6 MW ICRF at 0.70.
  W3 (reactivity): beam-target D-T fusion from a classical slowing-down integral (Stix 1972) with the
      Bosch-Hale D-T cross-section on a cold tritium target.
  W2/beta: fast-ion stored energy from the same integral; if thermal + fast beta_N exceeds the limit, the
      thermal pressure gives way and thermal fusion falls as pressure squared.
  W6 (first wall): beam ducts take breeding blanket area, so M_n falls.
  W5 (fuel cycle): the beam supplies deuterium to the core; the ledger's fuel-cycle load is kept as is.

Run from the repo root:  .envs/sys/bin/python research/invent/hx-beam-cd-amplifier/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402

KEV = 1e3 * ph.E_CH

# ARC V0 design point [measured design values, Sorbom et al. 2015, FED 100, 378, arXiv:1409.3540, Table 1]
R0, A_MIN, IP, F_BS = 3.3, 1.13, 7.8, 0.63
NE_ARC, T_ARC, VOL = 1.3e20, 14.0, 141.0     # volume-average density, temperature (keV), plasma volume m^3
BETAN_ARC = 2.59
P_FUS_ARC, P_LH, P_IC = 525.0, 25.0, 13.6     # MW (ledger.arc_reference)
ETA_LH, ETA_IC = 0.36, 0.70                   # wall-plug, as in ledger.arc_reference
I_CD = (1 - F_BS) * IP                         # MA the drive must carry
GAMMA_LH = NE_ARC / 1e20 * R0 * I_CD / P_LH    # ARC's implied LHCD figure of merit, 1e20 A/W/m^2
F_ION = 0.90                                   # ions per electron [invented, Zeff ~1.5]
W_TH_ARC = 1.5 * NE_ARC * (1 + F_ION) * T_ARC * KEV * VOL / 1e6    # MJ


def sigma_dt(E_cm):
    """D-T cross-section, m^2, centre-of-mass energy in keV.
    Bosch and Hale, NF 32 (1992) 611, Table IV parametrization (fit range 0.5-550 keV; used to 600 keV)."""
    E = np.asarray(E_cm, dtype=float)
    A = [6.927e4, 7.454e8, 2.050e6, 5.2002e4, 0.0]
    B = [6.38e1, -9.95e-1, 6.981e-5, 1.728e-4]
    S = (A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))) / (1 + E * (B[0] + E * (B[1] + E * (B[2] + E * B[3]))))
    return S / (E * np.exp(34.3827 / np.sqrt(E))) * 1e-31


def tau_s(A_f, Z_f, Te, ne):
    """Spitzer slowing time on electrons, s (Stix 1972, Plasma Phys. 14, 367; NRL formulary)."""
    return 6.27e8 * A_f * (Te * 1e3) ** 1.5 / (Z_f ** 2 * ne * 1e-6 * ph.lnlambda_e(ne, Te))


def ions(ne):
    """(density, A, Z): 50:50 D-T fuel, He ash, a little seed; ions/electron 0.90, Zeff about 1.5 [invented]."""
    return [(0.425 * ne, 2.0, 1.0), (0.425 * ne, 3.0, 1.0), (0.04 * ne, 4.0, 2.0), (0.01 * ne, 20.0, 10.0)]


def beam_slowing(E0, Te, ne, n=800):
    """One D ion born at E0 keV: dE/dt = -(2E/tau_s)(1 + (Ec/E)^1.5) (Stix 1972).
    Returns Ec, tau_s, int E dt (keV s), D-T fusions per ion on the cold T target, share of E0 to ions."""
    Ec = ph.stix_Ec(Te, 2.0, ions(ne), ne)
    ts = tau_s(2.0, 1.0, Te, ne)
    E = E0 * np.geomspace(1e-4, 1.0, n)
    dEdt = 2 * E / ts * (1 + (Ec / E) ** 1.5)
    Edt = np.trapezoid(E / dEdt, E)
    v = np.sqrt(2 * E * KEV / (2.0 * ph.AMU))
    Ecm = E * 3.0 / 5.0
    nT = 0.425 * ne
    nfus = np.trapezoid(nT * sigma_dt(np.maximum(Ecm, 0.5)) * v / dEdt, E)
    return Ec, ts, Edt, nfus, float(ph.stix_ion_fraction(E0, Ec))


CASES = {
    # E_b keV, Te_dep keV, ne_dep, gamma_NB, eta_NB, betaN_max, dM_n, NB aux MWe, beta weight of fast ions
    "pessimistic": dict(Eb=1000.0, Te=12.0, ne=1.5e20, gamma=0.20, eta=0.28, bN_max=2.70, dMn=0.02, aux=3.0, wf=1.0),
    "nominal":     dict(Eb=1000.0, Te=16.0, ne=1.5e20, gamma=0.30, eta=0.45, bN_max=3.00, dMn=0.01, aux=2.0, wf=0.8),
    "optimistic":  dict(Eb=1000.0, Te=20.0, ne=1.5e20, gamma=0.40, eta=0.60, bN_max=3.50, dMn=0.005, aux=1.0, wf=0.7),
}


def plant(c, beam_target=True, beta_cost=True, name="HX beam-CD amplifier"):
    Ec, ts, Edt, nfus, f_i = beam_slowing(c["Eb"], c["Te"], c["ne"])
    Q_bt = nfus * ph.Q["DT"] * 1e3 / c["Eb"] if beam_target else 0.0
    # beam power needed to carry ARC's non-bootstrap current
    P_nb = NE_ARC / 1e20 * R0 * I_CD / c["gamma"]
    P_ic = max(P_LH + P_IC - P_nb, 0.0)          # ICRF only tops the heating back up to ARC's 38.6 MW
    # fast-ion stored energy (ions/s x int E dt), weighted for anisotropy, against the beta limit
    W_f = c["wf"] * P_nb / c["Eb"] * Edt          # MW/keV * keV s = MJ
    bN_tot = BETAN_ARC * (W_TH_ARC + W_f) / W_TH_ARC
    W_th = W_TH_ARC
    if beta_cost and bN_tot > c["bN_max"]:
        W_th = c["bN_max"] / BETAN_ARC * W_TH_ARC - W_f
    P_th_fus = P_FUS_ARC * (W_th / W_TH_ARC) ** 2      # thermal D-T at fixed T: P ~ p^2
    P_bt = P_nb * Q_bt
    P_fus = P_th_fus + P_bt
    P_heat = P_nb + P_ic
    P_el = P_nb / c["eta"] + P_ic / ETA_IC
    con = lg.Concept(P_fus=P_fus, M_n=1.2 - c["dMn"], P_heat=P_heat, eta_heat=P_heat / P_el, R_eq=R0,
                     extra_recirc={"NBI beamline cryopumps, cooling, aux": c["aux"]}, name=name)
    r = lg.evaluate(con)
    return dict(Ec=Ec, ts=ts, Edt=Edt, nfus=nfus, f_i=f_i, Q_bt=Q_bt, P_nb=P_nb, P_ic=P_ic, W_f=W_f,
                bN_tot=bN_tot, W_th=W_th, P_th_fus=P_th_fus, P_bt=P_bt, P_fus=P_fus, P_el=P_el, r=r)


def show(label, c):
    o = plant(c, name=f"HX beam-CD amplifier, {label}")
    print(f"\n=== {label}: E_b {c['Eb']:.0f} keV, Te_dep {c['Te']:.0f} keV, ne_dep {c['ne']:.2e}, gamma_NB {c['gamma']:.2f}, "
          f"eta_NB {c['eta']:.2f}, betaN_max {c['bN_max']:.2f}, dM_n {c['dMn']}, aux {c['aux']} MW, fast-beta weight {c['wf']}")
    print(f"  slowing: Ec {o['Ec']:.0f} keV, tau_s {o['ts']:.2f} s, share of E_b to ions {o['f_i']:.2f}, "
          f"fusions per beam ion {o['nfus']:.4f}, Q_bt {o['Q_bt']:.2f}")
    print(f"  beam power for {I_CD:.2f} MA: {o['P_nb']:.1f} MW (ARC LHCD 25 MW at gamma {GAMMA_LH:.2f}); ICRF top-up {o['P_ic']:.1f} MW")
    print(f"  fast-ion W {o['W_f']:.1f} MJ vs thermal {W_TH_ARC:.0f} MJ -> betaN total {o['bN_tot']:.2f}; thermal W kept {o['W_th']:.1f} MJ")
    print(f"  P_fus = thermal {o['P_th_fus']:.0f} + beam-target {o['P_bt']:.1f} = {o['P_fus']:.0f} MW; "
          f"H&CD electric {o['P_el']:.1f} MW (ARC 88.9)")
    print("  " + lg.report(o["r"]).replace("\n", "\n  "))
    nb = plant(c, beam_target=False)["r"]["Q_eng"]
    nbeta = plant(c, beta_cost=False)["r"]["Q_eng"]
    print(f"  split: Q_eng without the beam-target credit {nb:.2f}; with no beta cost {nbeta:.2f}")
    return o


def eta_for_bar(c, target=lg.BAR_Q_ENG):
    lo, hi = 0.2, 1.0
    if plant(dict(c, eta=hi))["r"]["Q_eng"] < target:
        return float("nan")
    for _ in range(40):
        m = 0.5 * (lo + hi)
        if plant(dict(c, eta=m))["r"]["Q_eng"] >= target:
            hi = m
        else:
            lo = m
    return hi


if __name__ == "__main__":
    ref = lg.evaluate(lg.arc_reference())
    print(lg.report(ref).splitlines()[0])
    print(f"ARC LHCD figure of merit gamma = n20 R I_cd / P = {NE_ARC/1e20:.2f} x {R0} x {I_CD:.2f} / {P_LH} = {GAMMA_LH:.3f}; "
          f"thermal W {W_TH_ARC:.0f} MJ at betaN {BETAN_ARC}")
    out = {k: show(k, v) for k, v in CASES.items()}

    print("\nBeam-target gain vs beam energy and deposition Te (ne 1.5e20):")
    print("  E_b keV \\ Te keV " + "".join(f"{T:>8.0f}" for T in (10, 14, 18, 22)))
    for Eb in (150, 300, 500, 750, 1000):
        print(f"  {Eb:>8.0f}         " + "".join(f"{plant(dict(CASES['nominal'], Eb=Eb, Te=T))['Q_bt']:>8.2f}" for T in (10, 14, 18, 22)))

    print("\nNominal Q_eng over (gamma_NB, eta_NB):")
    etas = (0.28, 0.36, 0.45, 0.55, 0.64)
    print("  gamma \\ eta " + "".join(f"{e:>8.2f}" for e in etas))
    for g in (0.15, 0.20, 0.30, 0.40, 0.50):
        print(f"  {g:>6.2f}     " + "".join(f"{plant(dict(CASES['nominal'], gamma=g, eta=e))['r']['Q_eng']:>8.2f}" for e in etas))
    for k, c in CASES.items():
        print(f"  {k}: beam wall-plug efficiency needed for Q_eng 2.0 = {eta_for_bar(c):.3f}")
    print("\nNominal Q_eng vs the beta limit (fast-ion pressure displacing thermal):")
    for b in (2.59, 2.7, 2.8, 2.9, 3.0, 3.5):
        o = plant(dict(CASES["nominal"], bN_max=b))
        print(f"  betaN_max {b:.2f}: thermal P_fus {o['P_th_fus']:.0f} MW, beam-target {o['P_bt']:.1f} MW, Q_eng {o['r']['Q_eng']:.2f}")
