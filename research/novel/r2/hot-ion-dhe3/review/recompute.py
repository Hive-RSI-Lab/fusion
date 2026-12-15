"""Independent recompute of the decisive D-He3 ST numbers (reviewer script).

Does NOT import any track module. Own code for: Bosch-Hale D-He3 / D-D,
radial quadrature (Gauss-Legendre in u = sqrt(1 - rho^2), so profiles are smooth
polynomials), Wesson-form e-i exchange with Wesson Coulomb log, analytic Stix
ion share, Albajar synchrotron (coded from the paper's formula), IPB98(y,2),
ITER q95 current, and the closure (CD burden, least extra heating to meet H_max,
required channelled proton fraction, engineering gain).
Same machine and closure assumptions as the track so the numbers are comparable.
Writes review/recompute_out.json next to this file.
"""
import json
import os
import numpy as np

e = 1.602176634e-19
amu = 1.66053906660e-27
me = 9.1093837015e-31
mu0 = 4e-7 * np.pi

# ---------------- machine (track's round-1 ST, same assumption)
R, a, kap, dlt, B, q95 = 3.0, 1.875, 2.5, 0.4, 4.3, 4.0
an, aT = 0.5, 1.0
V = 2 * np.pi ** 2 * R * a ** 2 * kap


def Ip_MA(q, Rr=R, aa=a, k=kap, d=dlt, BB=B):
    eps = aa / Rr
    F = 0.5 * (1 + k ** 2 * (1 + 2 * d ** 2 - 1.2 * d ** 3)) * (1.17 - 0.65 * eps) / (1 - eps ** 2) ** 2
    return 5 * aa ** 2 * BB * F / (Rr * q)


# ---------------- Bosch & Hale 1992 (NF 32 611), coded from the paper table
def bh(T, BG, mrc2, c):
    T = np.asarray(T, float)
    num = T * (c[1] + T * (c[3] + T * c[5]))
    den = 1 + T * (c[2] + T * (c[4] + T * c[6]))
    th = T / (1 - num / den)
    xi = (BG * BG / (4 * th)) ** (1 / 3)
    return 1e-6 * c[0] * th * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi)


C_DHE3 = (68.7508, 1124572.0, [5.51036e-10, 6.41918e-3, -2.02896e-3, -1.91080e-5, 1.35776e-4, 0, 0])
C_DDN = (31.3970, 937814.0, [5.43360e-12, 5.85778e-3, 7.68222e-3, 0, -2.964e-6, 0, 0])
C_DDP = (31.3970, 937814.0, [5.65718e-12, 3.41267e-3, 1.99167e-3, 0, 1.05060e-5, 0, 0])

# ---------------- quadrature: s = 1 - rho^2, dV = V ds; s = u^2 -> dV = 2 V u du
gx, gw = np.polynomial.legendre.leggauss(64)
u = 0.5 * (gx + 1)
wV = V * 2 * u * 0.5 * gw            # volume weights, sum = V
s = u ** 2
rho = np.sqrt(1 - s)
# line average int_0^1 n drho: rho in [0,1], n ~ (1-rho^2)^0.5 -> use rho = sin(t)
tx, tw = np.polynomial.legendre.leggauss(64)
tt = 0.25 * np.pi * (tx + 1)
wl = 0.25 * np.pi * tw * np.cos(tt)   # drho = cos t dt
sl = np.cos(tt) ** 2

SP = {"D": (2.0141, 1), "He3": (3.0160, 2), "a": (4.0026, 2), "p": (1.0073, 1), "Be": (9.0122, 4)}


def comp(x, fa, fp, fBe):
    fD = (1 - 2 * fa - fp - 4 * fBe) / (1 + 2 * x)
    return {"D": fD, "He3": x * fD, "a": fa, "p": fp, "Be": fBe}


def stix_share(E0, Ec):
    """Analytic (1/X) int_0^X du/(1+u^1.5), X = E0/Ec."""
    X = E0 / Ec
    y = np.sqrt(X)
    F = (-(2 / 3) * np.log(1 + y) + (1 / 3) * np.log(y * y - y + 1)
         + (2 / np.sqrt(3)) * (np.arctan((2 * y - 1) / np.sqrt(3)) + np.pi / 6))
    return F / X


def albajar_MW(ne0_20, Te0, Rw):
    pa0 = 6.04e3 * a * ne0_20 / B
    K = ((an + 3.87 * aT + 1.46) ** -0.79 * (1.98 + aT) ** 1.36 * 2.0 ** 2.14
         * (2.0 ** 1.53 + 1.87 * aT - 0.16) ** -1.33)
    G = 0.93 * (1 + 0.85 * np.exp(-0.82 * R / a))
    return (3.84e-8 * np.sqrt(1 - Rw) * R * a ** 1.38 * kap ** 0.79 * B ** 2.62 * ne0_20 ** 0.38
            * Te0 * (16 + Te0) ** 2.61 * (1 + 0.12 * Te0 / pa0 ** 0.41) ** -1.51 * K * G)


def state(Ti0, r, beta, x=0.6, ash=(0.03, 0.03, 0.005), exch="wesson"):
    f = comp(x, *ash)
    Te0 = r * Ti0
    fsum = sum(f.values())
    pav = beta * B ** 2 / (2 * mu0)
    ne0 = pav / (e * 1e3 * Ti0 * (r + fsum) / (1 + an + aT))
    ne = ne0 * s ** an
    Ti = Ti0 * s ** aT
    Te = Te0 * s ** aT
    n = {k: f[k] * ne for k in f}
    Zeff = sum(f[k] * SP[k][1] ** 2 for k in f)
    MeV = 1e6 * e
    rDH = n["D"] * n["He3"] * bh(Ti, *C_DHE3)
    rDn = 0.5 * n["D"] ** 2 * bh(Ti, *C_DDN)
    rDp = 0.5 * n["D"] ** 2 * bh(Ti, *C_DDP)
    vol = lambda q: float(np.sum(q * wV))
    P_fus = vol(rDH * 18.35 * MeV + rDn * 3.27 * MeV + rDp * 4.03 * MeV)
    P_n = vol(rDn * 2.45 * MeV)
    # Stix critical energy
    zz = sum(f[k] * SP[k][1] ** 2 / SP[k][0] for k in f)
    Ec = lambda Af: 14.8 * Af * Te * zz ** (2 / 3)
    P_p = vol(rDH * 14.68 * MeV)
    P_p_ion = vol(rDH * 14.68 * MeV * stix_share(14680.0, Ec(1.0)))
    other = [(rDH, 3.67, 4.0), (rDn, 0.82, 3.0), (rDp, 3.02, 1.0), (rDp, 1.01, 3.0)]
    P_oth_ion = sum(vol(rr * E0 * MeV * stix_share(E0 * 1e3, Ec(Af))) for rr, E0, Af in other)
    # bremsstrahlung, Rider form (arXiv 2601.00241 Eq. 10) and Stott form
    t = Te / 511.0
    P_br = vol(5.172e-37 * ne ** 2 * np.sqrt(Te) * (Zeff * (1 + 0.7936 * t + 1.874 * t ** 2) + 2.1213203 * t))
    P_br_st = vol(5.35e-37 * Zeff * ne ** 2 * np.sqrt(Te) * (1 + 1.78 * t ** 1.34))
    # e-i exchange: Wesson tau_e = 1.09e16 Te^1.5/(n_j Z_j^2 lnL) per species,
    # P = 3 (me/m_j) n_e e (Ti-Te)/tau_ej ; Wesson lnL_e = 15.2 - 0.5 ln(n20) + ln(T_keV)
    lnL = 15.2 - 0.5 * np.log(ne / 1e20) + np.log(Te)
    if exch == "nrl":
        lnL = 24.0 - np.log(np.sqrt(ne * 1e-6) / (Te * 1e3))
    pie = 0.0
    for k in f:
        A, Z = SP[k]
        tau = 1.09e16 * Te ** 1.5 / (n[k] * Z ** 2 * lnL)
        pie = pie + 3 * me / (A * amu) * ne * (Ti - Te) * 1e3 * e / tau
    P_ie = vol(pie)
    ni = sum(n.values())
    W_i = vol(1.5 * ni * Ti * 1e3 * e)
    W_e = vol(1.5 * ne * Te * 1e3 * e)
    ne_avg = vol(ne) / V
    ne_line = float(np.sum(ne0 * sl ** an * wl))
    M = (f["D"] * 2.0141 + f["He3"] * 3.0160) / (f["D"] + f["He3"])
    return dict(Ti0=Ti0, r=r, beta=beta, ne0=ne0, Zeff=Zeff, P_fus=P_fus, P_n=P_n, P_ch=P_fus - P_n,
                P_p=P_p, fcoll_p=P_p_ion / P_p, P_oth_ion=P_oth_ion, P_br=P_br, P_br_stott=P_br_st,
                P_ie=P_ie, W_i=W_i, W_e=W_e, ne_avg=ne_avg, ne_line=ne_line, M=M)


def close(S, Rw, H_max=1.5, q=q95, f_bs=0.8, fNES=0.25, g=1.0, gam_sy=0.45, gam_ext=0.3,
          eta_th=0.45, eta_CD=0.4, P_aux0=12e6):
    Ip = Ip_MA(q)
    n20 = S["ne_avg"] / 1e20
    Psyn = 1e6 * albajar_MW(S["ne0"] / 1e20, S["r"] * S["Ti0"], Rw)
    I_need = (1 - f_bs) * Ip
    I_sy = min(gam_sy * Psyn / 1e6 / (n20 * R), I_need)
    P_CD = (I_need - I_sy) * n20 * R / gam_ext * 1e6
    W = S["W_i"] + S["W_e"]
    # tau98 = c * P_MW^-0.69 ; H = W/(P tau98) -> P needed for H = H_max
    c = (0.0562 * Ip ** 0.93 * B ** 0.15 * (S["ne_line"] / 1e19) ** 0.41 * S["M"] ** 0.19
         * R ** 1.97 * (a / R) ** 0.58 * kap ** 0.78)
    P_need = 1e6 * (W / (1e6 * c * H_max)) ** (1 / 0.31)
    P0 = S["P_ch"] + P_CD - S["P_br"] - Psyn
    P_x = max(P_need - P0, 0.0)
    P = P0 + P_x
    if P <= 0:
        return None
    H = (W / P) / (c * (P / 1e6) ** -0.69)
    tau_e = (S["W_i"] / g + S["W_e"]) / P
    need_i = S["P_ie"] + S["W_i"] / (g * tau_e)
    b = fNES + (1 - fNES) * S["fcoll_p"]
    f_ch = max((need_i - S["P_oth_ion"] - b * S["P_p"]) / ((1 - b) * S["P_p"]), 0.0)
    P_in = P_CD + P_x
    Q_eng = eta_th * (S["P_fus"] + P_in) / (P_in / eta_CD + P_aux0)
    return dict(Rw=Rw, H=H, f_ch=f_ch, Q_eng=Q_eng, P_syn=Psyn / 1e6, P_CD=P_CD / 1e6, P_x=P_x / 1e6,
                I_sy=I_sy, I_need=I_need, tauE=W / P, Ip=Ip)


MW = lambda S: {k: (S[k] / 1e6 if k.startswith("P_") else S[k]) for k in S}
RWS = [0.80, 0.85, 0.90, 0.95, 0.98, 0.99]
TI = np.arange(30, 151, 10.0)
RR = np.round(np.arange(0.40, 1.001, 0.05), 2)
BETAS = [0.2, 0.3, 0.4]
XS = [0.4, 0.6, 1.0, 1.4]


def scan(H_max, **kw):
    """Best Q_eng over the track's grid (base ash), per Te/Ti; also min f_ch per Te/Ti."""
    out = {}
    for r in RR:
        bestQ, bestQ35, minf = None, None, None
        for Ti0 in TI:
            for bt in BETAS:
                for x in XS:
                    S = STATES[(Ti0, r, bt, x)]
                    for Rw in RWS:
                        c = close(S, Rw, H_max=H_max, **kw)
                        if c is None or c["f_ch"] > 1 or c["H"] > H_max * (1 + 1e-9):
                            continue
                        tag = dict(Ti0=Ti0, beta=bt, x=x, Rw=Rw, Q_eng=c["Q_eng"], f_ch=c["f_ch"])
                        if bestQ is None or c["Q_eng"] > bestQ["Q_eng"]:
                            bestQ = tag
                        if c["f_ch"] <= 0.35 and (bestQ35 is None or c["Q_eng"] > bestQ35["Q_eng"]):
                            bestQ35 = tag
                        if minf is None or c["f_ch"] < minf["f_ch"]:
                            minf = tag
        out[float(r)] = dict(best=bestQ, best_fch035=bestQ35, min_fch=minf)
    return out


if __name__ == "__main__":
    res = {"Ip_MA_q95_4": Ip_MA(4.0)}
    # 1. the decisive point: best electron-cool state at H <= 1.5
    S = state(60, 0.9, 0.4)
    res["best_cool_point"] = dict(state=MW(S), closure=close(S, 0.85))
    Sn = state(60, 0.9, 0.4, exch="nrl")
    res["best_cool_point_nrl_lnL"] = dict(P_ie=Sn["P_ie"] / 1e6, closure=close(Sn, 0.85))
    # 2. Te = Ti point
    S1 = state(60, 1.0, 0.4)
    res["TeTi_point"] = dict(state=MW(S1), closure=close(S1, 0.99))
    # 3. scans
    STATES = {(t, r, b, x): state(t, r, b, x) for t in TI for r in RR for b in BETAS for x in XS}
    res["scan_H1.5"] = scan(1.5)
    res["scan_H1.8"] = scan(1.8)
    res["scan_H2.0"] = scan(2.0)
    # 4. sensitivity: higher q95 (lower Ip, less CD) at higher bootstrap fraction
    sens = []
    for q, fb in ((4.0, 0.8), (5.0, 0.85), (6.0, 0.9)):
        c = close(S, 0.85, q=q, f_bs=fb)
        c1 = close(S1, 0.99, q=q, f_bs=fb)
        sens.append(dict(q95=q, f_bs=fb, cool=c, TeTi=c1))
    res["q95_sensitivity_same_state"] = sens
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "recompute_out.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=float)
    bc = res["best_cool_point"]
    print("Ip", round(res["Ip_MA_q95_4"], 2))
    print("best cool:", {k: round(v, 4) for k, v in bc["state"].items() if isinstance(v, float) and k.startswith("P_")})
    print("  closure:", {k: round(v, 4) for k, v in bc["closure"].items()})
    print("  NRL lnL:", {k: round(v, 4) for k, v in res["best_cool_point_nrl_lnL"]["closure"].items()})
    print("TeTi:", {k: round(v, 4) for k, v in res["TeTi_point"]["closure"].items()})
    for H in ("1.5", "1.8", "2.0"):
        print("H", H)
        for r, d in res["scan_H" + H].items():
            b, b35, m = d["best"], d["best_fch035"], d["min_fch"]
            print(f"  r={r:.2f} bestQ={'-' if b is None else round(b['Q_eng'], 3)}"
                  f" bestQ(fch<=.35)={'-' if b35 is None else round(b35['Q_eng'], 3)}"
                  f" minfch={'-' if m is None else round(m['f_ch'], 3)}")
    for d in sens:
        print("q95", d["q95"], "f_bs", d["f_bs"], "cool Q", round(d["cool"]["Q_eng"], 3), "fch", round(d["cool"]["f_ch"], 3),
              "| TeTi Q", round(d["TeTi"]["Q_eng"], 3), "H", round(d["TeTi"]["H"], 2))
