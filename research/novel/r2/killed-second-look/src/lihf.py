"""(d) LiHF at R ~ 2.6-3.3 m: is a flowing-Li, low-recycling wall a real Q_eng gain over the ARC-class baseline?

Same 0-D tokamak for both arms (only the wall option changes):
  geometry  A = R/a = 2.92 (ARC), kappa 1.84, V = 2 pi^2 R a^2 kappa * c_V (c_V fitted to ARC's 141 m^3),
            B0 = B_coil (1 - a/R - Delta/R), Delta = 0.85 m (ARC 23 T -> 9.2 T at R 3.3);
  current   ITER q95 formula, q95 scanned 4.5-8;
  limits    beta_N <= 2.6, f_GW <= 0.9;
  transport IPB98(y,2) x H, solved for P_loss;
  CD        fully non-inductive: P_CD = n20 R I_p (1 - f_bs) / gamma_CD;
  plant     lab ledger (reactor/plant.py), CD/heating as LHCD wall plug, fuelling NBI as NBI wall plug.
Li-wall arm adds: LiWF profile (flat T, peaked n), Li loop pumping/cleanup power, and the core fuelling
that a low-recycling, flat-T plasma needs because its edge loss is convective (Gamma * 5T).
"""
import math
import numpy as np
from common import *
from sqwell_qi import ledger_vec

plant = lab_plant()
ASM = plant.Assumptions()
ETA_LH = ASM.eta_wp["LHCD"]
ETA_NBI = ASM.eta_wp["NBI"]

NR = 120
RHO = (np.arange(NR) + 0.5) / NR
W8 = 2 * RHO / NR
A_ASP = 3.3 / 1.13
KAPPA = 1.84
DELTA_TRI = 0.375
C_V = 141.0 / (2 * math.pi ** 2 * 3.3 * 1.13 ** 2 * KAPPA)      # ARC Table 1 volume


def ip_from_q95(R, a, B, q95, kappa=KAPPA, d=DELTA_TRI):
    eps = a / R
    shape = (1 + kappa ** 2 * (1 + 2 * d ** 2 - 1.2 * d ** 3)) / 2 * (1.17 - 0.65 * eps) / (1 - eps ** 2) ** 2
    return 5 * a ** 2 * B / (R * q95) * shape                    # MA


def ipb98(I, B, P, n19, R, a, kappa_a, H, M=2.5):
    return H * 0.0562 * I ** 0.93 * B ** 0.15 * P ** -0.69 * n19 ** 0.41 * M ** 0.19 * R ** 1.97 * (a / R) ** 0.58 * kappa_a ** 0.78


def core(R, a, B, I, nbar20, Tbar, alpha_n, alpha_T, f_dil=0.85, Zeff=1.6):
    """profiles normalised to volume averages nbar, Tbar; arrays broadcast; returns MW / MJ"""
    V = 2 * math.pi ** 2 * R * a ** 2 * KAPPA * C_V
    pn = (1 + alpha_n) * (1 - RHO ** 2) ** alpha_n
    pT = (1 + alpha_T) * (1 - RHO ** 2) ** alpha_T
    n = nbar20[..., None] * 1e20 * pn
    T = np.maximum(Tbar[..., None] * pT, 0.2)
    pbar = (n * T * W8).sum(-1)
    W = 1.5 * (1 + f_dil) * pbar * 1e3 * e * V / 1e6
    P_fus = ((f_dil * n / 2) ** 2 * sigv(T, "DT") * E_DT * W8).sum(-1) * V / 1e6
    P_br = (brems(n, T, Zeff) * W8).sum(-1) * V / 1e6
    beta = 2 * mu0 * (1 + f_dil) * pbar * 1e3 * e / B ** 2
    beta_N = beta * 100 * a * B / I
    return V, W, P_fus, P_br, beta, beta_N


def benchmark_arc():
    """ARC Table 1 [X] (arXiv 1409.3540): R 3.3, a 1.13, kappa 1.84, B0 9.2, I_p 7.8 MA, <n> 1.3e20, <T> 14 keV,
    n0 1.8e20, T0 27 keV, P_fus 525 MW, beta_N 2.59, beta_T 1.9 %, tau_E 0.64 s, H98 1.8, f_BS 0.63, q95 7.2."""
    R, a, B, I = 3.3, 1.13, 9.2, 7.8
    an, aT = 1.8 / 1.3 - 1, 27 / 14 - 1
    V, W, Pf, Pb, beta, bN = core(R, a, B, I, np.array([1.3]), np.array([14.0]), an, aT)
    Pf, Pb, W, beta, bN = float(Pf[0]), float(Pb[0]), float(W[0]), float(beta[0]), float(bN[0])
    P_loss = 0.2 * Pf + 38.6 - Pb
    tau = W / P_loss
    t98 = ipb98(I, B, P_loss, 13.0, R, a, KAPPA * C_V, 1.0)
    led = plant.power_ledger(plant.OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2,
                                                  heating={"LHCD": 25.0, "ICRF": 13.6}))
    gamma_arc = 7.8 * (1 - 0.63) * 1.3 * 3.3 / 25.0
    return dict(V=V, P_fus=Pf, P_fus_pub=525, beta_N=bN, beta_N_pub=2.59, beta_T=beta, beta_T_pub=0.019,
                W_MJ=W, tauE=tau, tauE_pub=0.64, H98=tau / t98, H98_pub=1.8, P_brem=Pb,
                Ip_from_q95_7p2=ip_from_q95(R, a, B, 7.2), Ip_pub=7.8,
                gamma_CD_implied_by_ARC=gamma_arc, Q_eng_lab_ledger=led["Q_eng"], Q_e_pub=3.0)


Q95 = np.array([4.5, 5.0, 5.5, 6.0, 7.0, 8.0])
NBAR = np.linspace(0.4, 4.0, 46)
TBAR = np.linspace(5.0, 22.0, 35)


def evaluate(R, H, arm, B_coil=23.0, Delta=0.85, f_bs=0.6, gamma=0.3, beta_N_max=2.6, f_GW_max=0.9,
             P_Li=5.0, f_conv=1.0, A_b=2.0, P_min=5.0, lam_coef=5.5e17, wall_max=None):
    """Best Q_eng at radius R. arm: 'base' (peaked ARC profile), 'li_ideal' (LiWF profile, free core fuelling),
    'li_nbi' (LiWF profile, core fuelling by NBI, self-consistent with convective loss)."""
    a = R / A_ASP
    B = B_coil * (1 - a / R - Delta / R)
    if arm == "base":
        an, aT = 1.8 / 1.3 - 1, 27 / 14 - 1
    else:
        an, aT = 1.0, 0.1                                       # LiWF: flat T, peaked n (proposal / critique)
    best = None
    for q in Q95:
        I = ip_from_q95(R, a, B, q)
        nG = I / (math.pi * a ** 2)
        nn, TT = np.meshgrid(NBAR, TBAR, indexing="ij")
        V, W, Pf, Pb, beta, bN = core(R, a, B, I, nn, TT, an, aT)
        Pa = 0.2 * Pf
        # power balance at given H: P_loss (conducted + convected) from IPB98
        C = ipb98(I, B, 1.0, nn * 10, R, a, KAPPA * C_V, H)
        P_loss = (W / C) ** (1 / 0.31)
        P_heat = np.maximum(P_loss + Pb - Pa, 0.0)             # P_aux needed (ignited points run at P_aux 0)
        P_CD = nn * R * I * (1 - f_bs) / gamma
        P_NBI = np.zeros_like(Pf)
        ok = (bN <= beta_N_max) & (nn <= f_GW_max * nG)
        if arm == "li_nbi":
            # beam must deposit inside rho ~ 0.5: e-fold stopping length lam = c E_b/(A_b n_e) >= a/2
            Eb = np.maximum(100.0, A_b * nn * 1e20 * (a / 2) / lam_coef)          # keV
            x = f_conv * Eb / (5 * TT)                                            # beam power per convected power
            P_rest = np.maximum(P_heat, P_CD)
            P_NBI = np.where(x < 1, x * (Pa - Pb + P_rest) / np.maximum(1 - x, 1e-9), np.inf)
            ok &= x < 1
        P_abs = np.maximum(np.maximum(P_heat, P_CD + P_NBI), P_min)
        fin = np.isfinite(P_abs)
        P_lh = np.where(fin, P_abs - np.where(fin, P_NBI, 0), 0)
        P_el_heat = np.where(fin, P_lh / ETA_LH + np.where(fin, P_NBI, 0) / ETA_NBI, np.inf)
        # ledger: use vectorised lab ledger with an effective eta so that P_abs/eta_eff = P_el_heat
        eta_eff = np.where(np.isfinite(P_el_heat) & (P_el_heat > 0), P_abs / np.where(np.isfinite(P_el_heat), P_el_heat, 1), ETA_LH)
        g, rc, Q = ledger_vec(Pf, np.where(np.isfinite(P_abs), P_abs, 0), R, eta_heat=eta_eff)
        if arm != "base":
            Q = g / (rc + P_Li)
        if wall_max is not None:
            A_w = 4 * math.pi ** 2 * R * a * math.sqrt((1 + KAPPA ** 2) / 2)
            ok &= 0.8 * Pf / A_w <= wall_max
        Q = np.where(ok & np.isfinite(P_abs), Q, -1)
        i = np.unravel_index(np.argmax(Q), Q.shape)
        if best is None or Q[i] > best["Q_eng"]:
            best = dict(R=R, H=H, arm=arm, Q_eng=float(Q[i]), q95=float(q), I_p=float(I), B0=float(B),
                        nbar=float(nn[i]), Tbar=float(TT[i]), P_fus=float(Pf[i]), P_heat=float(P_heat[i]),
                        P_CD=float(P_CD[i]), P_NBI=float(P_NBI[i]), beta_N=float(bN[i]), f_GW=float(nn[i] / nG))
    return best


def h_needed(R, target_Q, arm, **kw):
    lo, hi = 0.5, 6.0
    if evaluate(R, hi, arm, **kw)["Q_eng"] < target_Q:
        return None
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        if evaluate(R, mid, arm, **kw)["Q_eng"] >= target_Q:
            hi = mid
        else:
            lo = mid
    return hi


def fuelling_consistency():
    """Fraction of the loss that core-deposited beams can carry convectively: f_conv_max = 5 T / E_b,
    with E_b set by penetration to rho ~ 0.5. Above that, a flat-T low-recycling plasma cannot be fuelled by NBI."""
    out = []
    for R in (2.0, 2.6, 3.0, 3.3):
        a = R / A_ASP
        for n20 in (1.3, 2.0, 2.5):
            for lam in (4.0e17, 5.5e17, 7.0e17):
                Eb = max(100.0, 2.0 * n20 * 1e20 * (a / 2) / lam)
                out.append(dict(R=R, a=a, n20=n20, lam_coef=lam, E_b_keV=Eb,
                                f_conv_max_T10=5 * 10 / Eb, f_conv_max_T14=5 * 14 / Eb, f_conv_max_T20=5 * 20 / Eb))
    return out


if __name__ == "__main__":
    bm = benchmark_arc()
    print("ARC benchmark:", bm)
    fc = fuelling_consistency()
    RS = (2.0, 2.3, 2.6, 3.0, 3.3, 3.6)
    table = []
    cases = [("base", 1.0, {}), ("base", 1.3, {}), ("base", 1.8, {}),
             ("li_ideal", 1.0, {}), ("li_ideal", 1.3, {}), ("li_ideal", 1.8, {}), ("li_ideal", 2.0, {}),
             ("li_ideal", 1.3, dict(P_Li=1.0)), ("li_ideal", 1.3, dict(P_Li=10.0)),
             ("li_nbi", 1.3, dict(f_conv=1.0)), ("li_nbi", 1.8, dict(f_conv=1.0)), ("li_nbi", 2.0, dict(f_conv=1.0)),
             ("li_nbi", 2.0, dict(f_conv=0.5)), ("li_nbi", 2.0, dict(f_conv=0.25)), ("li_nbi", 3.0, dict(f_conv=0.25))]
    for arm, H, kw in cases:
        for R in RS:
            r = evaluate(R, H, arm, **kw)
            r.update({k: v for k, v in kw.items()})
            table.append(r)
            print("%-9s H %.1f %-18s R %.1f  Q_eng %.2f  P_fus %5.0f  T %.1f n %.2f q95 %.1f  P_CD %.0f P_NBI %.0f" % (
                arm, H, kw, R, r["Q_eng"], r["P_fus"], r["Tbar"], r["nbar"], r["q95"], r["P_CD"], r["P_NBI"]))
    # sensitivity of the comparison to CD efficiency and coil field
    sens = []
    for gamma in (0.3, 0.49):
        for Bc in (23.0, 26.0):
            for arm, H in (("base", 1.3), ("li_ideal", 1.3), ("li_ideal", 1.8)):
                for R in (2.6, 3.0):
                    r = evaluate(R, H, arm, B_coil=Bc, gamma=gamma)
                    sens.append(dict(gamma=gamma, B_coil=Bc, arm=arm, H=H, R=R, Q_eng=r["Q_eng"], P_fus=r["P_fus"]))
    # H the Li wall must deliver to equal the baseline at the same R
    hn = []
    for R in (2.6, 3.0, 3.3):
        for H_base in (1.0, 1.3, 1.8):
            Qb = evaluate(R, H_base, "base")["Q_eng"]
            hn.append(dict(R=R, H_base=H_base, Q_base=Qb,
                           H_li_ideal_to_match=h_needed(R, Qb, "li_ideal"),
                           H_li_nbi_fconv1_to_match=h_needed(R, Qb, "li_nbi", f_conv=1.0),
                           H_li_nbi_fconv025_to_match=h_needed(R, Qb, "li_nbi", f_conv=0.25)))
            print("H match:", hn[-1])
    save("lihf.json", dict(benchmark_arc=bm, fuelling_consistency=fc, table=table, sensitivity=sens, H_to_match=hn))
    for s in sens:
        print("sens", s)
