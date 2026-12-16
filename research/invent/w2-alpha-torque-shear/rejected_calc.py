"""Numbers for research/invent/rejected/w2.md: W2 mechanisms that miss the bar.

Every row is scored on the same ARC V0 plasma and plant ledger as the two W2 mechanisms (arc_h.py, ledger.py).
plant() below is arc_h.solve with the extra channels a row needs (beams, added fusion, isotope mix).
Run from the repo root:  .envs/sys/bin/python research/invent/w2-alpha-torque-shear/rejected_calc.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "w2-tuned-tail-icrf"))
sys.path.insert(0, HERE)
import arc_h  # noqa: E402
from arc_h import ARC, E, AMU, lg, ph  # noqa: E402
import model as m2  # noqa: E402  (alpha-torque model: profiles, moment of inertia)

E_FUS = 17.59e6 * E
B = arc_h.base_point()


# ---------------------------------------------------------------- plant
def plant(h=1.0, beta_N_max=3.0, P_IC_floor=5.0, P_NB=0.0, eta_NB=0.33, I_NB_per_MW=0.0, P_fus_add=0.0,
          eta_IC=None, name=""):
    """arc_h.solve plus: P_NB absorbed beam power (heats, drives I_NB_per_MW MA/MW), P_fus_add extra fusion
    (its alphas heat the plasma). ARC's H0 calibration is held fixed."""
    p = ARC
    eta_IC = eta_IC or p["eta_IC"]
    best = None
    for Ip in np.linspace(p["Ip0"], 0.55 * p["Ip0"], 300):
        bN = B["beta_N0"] * p["Ip0"] / Ip
        if bN > beta_N_max + 1e-9:
            continue
        I_bs = min(Ip, B["I_bs0"] * p["Ip0"] / Ip)
        P_LH = max(0.0, Ip - I_bs - I_NB_per_MW * P_NB) / B["gamma"]
        C = ph.tau_ipb98(Ip, p["B0"], 1.0, p["n_avg"] / 1e19, p["M_ion"], p["R0"], p["a"], p["kappa_a"])
        P_need = (B["W"] / 1e6 / (h * B["H0"] * C)) ** (1 / 0.31)
        P_alpha = B["P_alpha"] + 0.2 * P_fus_add
        P_IC = max(P_IC_floor, P_need + B["P_rad"] - P_alpha - P_LH - P_NB)
        P_heat = P_LH + P_IC + P_NB
        el = P_LH / p["eta_LH"] + P_IC / eta_IC + P_NB / eta_NB
        c = lg.Concept(P_fus=p["P_fus"] + P_fus_add, P_heat=P_heat, eta_heat=P_heat / el, name=name)
        r = lg.evaluate(c)
        if best is None or r["Q_eng"] > best[0]["Q_eng"]:
            best = (r, dict(Ip=Ip, P_LH=P_LH, P_IC=P_IC, beta_N=bN))
    return best


def q(*a, **k):
    return plant(*a, **k)[0]["Q_eng"]


# ---------------------------------------------------------------- D-T cross-section and slowing down
def sigma_dt(E_cm_keV):
    """Bosch & Hale 1992, NF 32 611, Eq. 8-9, Table IV, T(d,n)4He [measured fit, 0.5-550 keV]. m^2."""
    Ecm = np.asarray(E_cm_keV, dtype=float)
    A = (6.927e4, 7.454e8, 2.050e6, 5.2002e4, 0.0)
    Bc = (6.38e1, -9.95e-1, 6.981e-5, 1.728e-4)
    S = (A[0] + Ecm * (A[1] + Ecm * (A[2] + Ecm * (A[3] + Ecm * A[4])))) / \
        (1 + Ecm * (Bc[0] + Ecm * (Bc[1] + Ecm * (Bc[2] + Ecm * Bc[3]))))
    return S / (Ecm * np.exp(34.3827 / np.sqrt(Ecm))) * 1e-31          # mb -> m^2


def stix(A_b, Te_keV, ne):
    """Stix 1972 (Plasma Phys. 14 367): tau_s (s) and critical energy E_c (keV) for a fast ion of mass A_b
    on electrons, D-T background (f_dil 0.85, 50:50), lnLambda 17 [measured formulae]."""
    tau_s = 6.27e8 * A_b * (Te_keV * 1e3) ** 1.5 / (ne * 1e-6 * 17.0)
    s = 0.5 * ARC["f_dil"] * (1 / 2.0 + 1 / 3.0)
    E_c = 14.8 * A_b * Te_keV * s ** (2 / 3)
    return tau_s, E_c


def beam_Q(E_b_keV, A_b=3.0, A_t=2.0, Te=14.0, ne=1.3e20):
    """Fusion energy per beam energy for a beam ion slowing down in a cold target of the other fuel ion."""
    tau_s, E_c = stix(A_b, Te, ne)
    n_t = 0.5 * ARC["f_dil"] * ne
    Eg = np.linspace(1.0, E_b_keV, 4000)
    v = np.sqrt(2 * Eg * 1e3 * E / (A_b * AMU))
    dEdt = 2 * Eg / tau_s * (1 + (E_c / Eg) ** 1.5)                  # keV/s
    sig = sigma_dt(Eg * A_t / (A_b + A_t))
    f_fus = np.trapezoid(n_t * sig * v / dEdt, Eg)
    return f_fus * 17.59e3 / E_b_keV, f_fus, tau_s, E_c


def tail_Q(T_tail_keV, A_b=3.0, A_t=2.0, Te=14.0, ne=1.3e20):
    """Maxwellian minority tail at T_tail on a cold target; energy held W = P tau_eff, tau_eff from Stix drag
    at the mean energy. Q = fusion power / absorbed wave power."""
    tau_s, E_c = stix(A_b, Te, ne)
    n_t = 0.5 * ARC["f_dil"] * ne
    Eg = np.linspace(0.5, 20 * T_tail_keV, 20000)
    f = np.sqrt(Eg) * np.exp(-Eg / T_tail_keV)
    f /= np.trapezoid(f, Eg)
    v = np.sqrt(2 * Eg * 1e3 * E / (A_b * AMU))
    sv = np.trapezoid(f * sigma_dt(Eg * A_t / (A_b + A_t)) * v, Eg)
    Em = 1.5 * T_tail_keV
    tau_eff = tau_s / 2 / (1 + (E_c / Em) ** 1.5)
    return n_t * sv * tau_eff * 17.59e3 / Em, sv


# ---------------------------------------------------------------- rotation helper (as in model.py)
def mach_from_torque(torque, c_M=0.30, Pr_phi=1.0):
    n, T = m2.profiles()
    dV = B["V"] * 2 * m2.RHO
    I_mom = np.trapezoid(ARC["f_dil"] * n * ARC["M_ion"] * AMU * ARC["R0"] ** 2 * dV, m2.RHO)
    tau_E0 = B["W"] / 1e6 / B["P_loss0"]
    cs = np.sqrt(T[np.searchsorted(m2.RHO, 0.5)] * 1e3 * E / (ARC["M_ion"] * AMU))
    h = 1.0
    for _ in range(60):
        M = torque * Pr_phi * h * tau_E0 / I_mom * ARC["R0"] / cs
        h = 1 + c_M * M
    return M, h


def main():
    print(f"bar {lg.BAR_Q_ENG}; ARC V0 through plant(): Q_eng {q(1.0, 99, P_IC_floor=13.6):.2f}; "
          f"h needed for the bar at the 5 MW ICRF floor: see arc_h (1.024)")
    print(f"check sigma_DT: peak {sigma_dt(np.linspace(20, 200, 2000)).max()*1e28:.2f} b at "
          f"E_cm {np.linspace(20, 200, 2000)[sigma_dt(np.linspace(20, 200, 2000)).argmax()]:.0f} keV "
          f"(Bosch-Hale: ~5.0 b near 64 keV)")

    # 1. NBI torque for shear
    print("\n[1] tangential NBI to spin ARC for ExB shear (1 MeV D, eta_wallplug 0.33, NBCD 0.093 MA/MW)")
    v1 = np.sqrt(2 * 1e6 * E / (2 * AMU))
    t_per_MW = 2e6 / v1 * ARC["R0"]
    gam_NB = 0.40 / (ARC["n_avg"] / 1e20 * ARC["R0"])          # gamma 0.40 -> MA per MW at n20 1.3, R 3.3
    print(f"  torque per absorbed MW {t_per_MW:.2f} N m; NBCD {gam_NB:.3f} MA/MW (LHCD {B['gamma']:.3f})")
    best = None
    for eta in (0.25, 0.33, 0.40):
        for cM in (0.3, 0.5):
            rows = []
            for P in (0, 10, 20, 40, 60, 100, 150):
                M, h = mach_from_torque(t_per_MW * P, c_M=cM)
                rows.append((P, M, h, q(h, 3.0, P_IC_floor=0.0, P_NB=P, eta_NB=eta, I_NB_per_MW=gam_NB)))
            qb = max(r[3] for r in rows)
            best = max(best or 0, qb)
            print(f"  eta_NB {eta:.2f} c_M {cM:.1f}: " + "; ".join(
                f"P {r[0]:.0f} MW M {r[1]:.2f} h {r[2]:.3f} Q {r[3]:.2f}" for r in rows))
    print(f"  best Q_eng over the scan {best:.2f}")
    for eta in (0.33, 0.40):
        print(f"  control, no rotation benefit (h = 1), eta_NB {eta:.2f}: " + "; ".join(
            f"P {P} MW Q {q(1.0, 3.0, P_IC_floor=0.0, P_NB=P, eta_NB=eta, I_NB_per_MW=gam_NB):.2f}"
            for P in (10, 20, 40)))

    # 2. intrinsic rotation: already inside the IPB98 database; low-torque penalty
    print("\n[2] intrinsic rotation (no new torque); ARC's H98 1.6 assumes database-like rotation")
    for h in (0.85, 0.90, 0.95, 1.0):
        print(f"  h {h:.2f}: Q_eng {q(h, 3.0, P_IC_floor=5.0):.2f}")

    # 3. beam-target / two-component torus, and beam-sustained non-thermal ions
    print("\n[3] beam-target fusion gain Q_b (fusion / beam energy), Stix slowing down, cold target")
    Qmax = 0
    for Te in (14.0, 25.0):
        for Eb in (100, 200, 300, 500, 1000):
            Qb, f, ts, Ec = beam_Q(Eb, Te=Te)
            QbD, *_ = beam_Q(Eb, A_b=2.0, A_t=3.0, Te=Te)
            Qmax = max(Qmax, Qb, QbD)
            print(f"  Te {Te:.0f} keV, E_b {Eb:4d} keV: T-beam Q_b {Qb:.2f} (tau_s {ts:.2f} s, E_c {Ec:.0f} keV); "
                  f"D-beam Q_b {QbD:.2f}")
    print(f"  max Q_b in scan {Qmax:.2f}")
    for Qb in (Qmax, 5.0):
        for eta in (0.33, 0.45):
            P = 100.0
            c = lg.Concept(P_fus=Qb * P, P_heat=P, eta_heat=eta, name="beam-sustained")
            print(f"  pure beam-sustained plant Q_b {Qb:.2f}, eta_NB {eta:.2f}: Q_eng {lg.evaluate(c)['Q_eng']:.2f}")
    Qb300, *_ = beam_Q(300, Te=14.0)
    for P in (20, 50, 100):
        print(f"  TCT add-on to ARC, 300 keV T beam Q_b {Qb300:.2f}, P_NB {P} MW, eta 0.33: "
              f"Q_eng {q(1.0, 3.0, P_IC_floor=0.0, P_NB=P, P_fus_add=Qb300 * P):.2f}")

    # 4. ICRF tritium tail: fusion from the tail
    print("\n[4] ICRF tritium tail for extra fusion (eta_IC 0.70)")
    for Tt in (50, 100, 200, 400):
        Qt, sv = tail_Q(Tt)
        line = f"  T_tail {Tt} keV: Q_tail {Qt:.2f};"
        for P in (13.6, 30, 60):
            line += f" P_IC {P} MW -> Q_eng {q(1.0, 3.0, P_IC_floor=P, P_fus_add=Qt * P):.2f};"
        print(line)
    Qbest = max(tail_Q(t)[0] for t in (50, 100, 150, 200, 300, 400))
    r1 = plant(1.0, 3.0, P_IC_floor=13.6, P_fus_add=Qbest * 13.6)[0]
    r2 = plant(1.0, 3.0, P_IC_floor=30.0, P_fus_add=Qbest * 30.0)[0]
    print(f"  best Q_tail {Qbest:.2f}; marginal gross/recirc of ICRF power from 13.6 to 30 MW at that Q: "
          f"{(r2['P_gross']-r1['P_gross'])/(r2['P_recirc']-r1['P_recirc']):.2f} (below the bar, so more power "
          f"lowers Q_eng)")

    # 5. electrode biasing of the core
    print("\n[5] electrode in the core to drive Er (any probe at rho 0.5)")
    n5, T5 = 1.5e20, 20.0
    cs = np.sqrt(T5 * 1e3 * E / (2.5 * AMU))
    q_par = 7.0 * n5 * T5 * 1e3 * E * cs
    print(f"  sheath heat flux 7 n T c_s at n {n5:.1e}, T {T5:.0f} keV: {q_par/1e6:.2e} MW/m2 "
          f"(x{q_par/1e6/20:.0f} the 20 MW/m2 steady divertor limit)")
    M14, h14 = mach_from_torque(14.6)
    print(f"  current needed for the M2 nominal torque 14.6 N m over mean dpsi 1.75 Wb/rad: {14.6/1.75:.1f} A "
          f"(cheap); it gives only M {M14:.3f}, h {h14:.4f}")

    # 6. isotope effect: tritium-rich fuel
    print("\n[6] tritium-rich fuel for the isotope effect, tau ~ M^alpha")
    for alpha in (0.19, 0.5):
        out = []
        for fT in (0.5, 0.6, 0.7, 0.8):
            M = 2 * (1 - fT) + 3 * fT
            k = 4 * fT * (1 - fT)
            h = (M / 2.5) ** alpha
            out.append(f"f_T {fT:.1f} h {h:.3f} P_fus x{k:.2f} Q {q(h, 3.0, P_fus_add=ARC['P_fus']*(k-1)):.2f}")
        print(f"  alpha {alpha}: " + "; ".join(out))

    # 7. negative triangularity (field-geometry TEM/ITG drive change, no H-mode)
    print("\n[7] negative triangularity at ARC size (L-mode edge), h = H98_NT / 1.60")
    for H in (1.0, 1.2, 1.4):
        print(f"  H98 {H:.1f}: h {H/1.6:.3f}, Q_eng {q(H / 1.6, 3.0, P_IC_floor=5.0):.2f}")
    print("  H98 the NT plant would need for the bar: 1.60 x 1.024 = 1.64")


if __name__ == "__main__":
    main()
