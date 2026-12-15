"""Independent recheck for the focus-jets-ct track (reviewer's own code).

Does not import the track's src/; re-implements the round-1 ledger, the
Bosch-Hale D-T reactivity and a 0-D liner-compression integrator from the
equations stated in the README, then:
  A. DPF best measured shot: Q_eng vs zero-fusion Q_eng.
  B. PJMIF Q_eng at the LH17 gains (text 23.5 at 31.3 MJ; Table II 22.0).
  C. CT PCS corner: reproduce Q_sci ~6.3, then make flux loss cost confinement
     (chi grows as the field falls below the flux-conserving value), and
     report formation energy W0/E_L.
  D. RCL: size of the alpha-energy double count in the recovered fraction.
Run: python -I review/fjct_recheck.py   (stdlib + numpy only)
"""
import math, json
import numpy as np

QE = 1.602176634e-19; MEV = 1e6 * QE; MU0 = 4e-7 * math.pi
E_DT = 17.59 * MEV

# ---- round-1 ledger (from the README / round-1 constants) ----
ETH, MULT, ECH, ERT, FAUX = 0.40, 1.15, 0.90, 0.85, 0.05
def qeng(E_bank, E_ch, E_fus, fn, r=0.0):
    heat = MULT * fn * E_fus + (1 - fn) * E_fus + (1 - r) * E_ch
    return (ETH * heat + r * ERT * E_ch) / (E_bank / ECH + FAUX * ETH * heat)

def g_needed(eta, fn=0.8):
    lo, hi = 0.0, 1e4
    for _ in range(200):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if qeng(1 / eta, 1.0, m, fn) < 1 else (lo, m)
    return hi

# ---- Bosch-Hale 1992 D-T (written out from the paper's Table VII) ----
def sv_dt(T):
    T = min(max(T, 0.2), 100.0)
    BG, mrc2 = 34.3827, 1124656.0
    C1, C2, C3, C4, C5, C6, C7 = 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C1 * th * math.sqrt(xi / (mrc2 * T ** 3)) * math.exp(-3 * xi) * 1e-6

out = {}

# A. DPF: FF-1 2.5e11 D-D neutrons, 60 kJ bank; D-D energy per neutron (3.27+4.03 MeV)
Y, Eb = 2.5e11, 60e3
Q_dd = Y * 7.30 * MEV / Eb
Q_dt = Q_dd * 250 * 17.59 / 7.30
out["A_dpf"] = dict(Q_DD=Q_dd, Q_DT_x250=Q_dt, Q_eng=qeng(Eb, Eb, Q_dt * Eb, 0.8), Q_eng_zero=qeng(Eb, Eb, 0.0, 0.8))

# B. PJMIF
B = {}
for G in (23.5, 22.0):
    for eta in (0.5, 0.34, 0.25, 0.24):
        B[f"G{G}_eta{eta}"] = qeng(1 / eta, 1.0, G, 0.8)
B["G_needed"] = {str(e): g_needed(e) for e in (0.3, 0.5, 0.7)}
out["B_pjmif"] = B

# C. CT 0-D compression (own integrator, u = ln C)
VOLC, GL, QB, ZEFF = 50.0, 2.6, 2.1, 1.5
def ct(E_L, a0, n0, T0, beta0, v0, chi0, bfl, chi_mode="const", p=2.1, du=0.001, f_reb=2.0):
    V0 = VOLC * a0 ** 3; R0 = GL * a0
    B0 = math.sqrt(2 * MU0 * 2 * n0 * T0 * QE / beta0)
    Wth = 3 * n0 * T0 * QE * V0; WB0 = B0 ** 2 / (2 * MU0) * V0
    W0 = Wth + WB0
    K = E_L; M = 2 * K / v0 ** 2; u = 0.0; Ef = 0.0
    while u < math.log(300):
        C = math.exp(u); V = V0 * C ** -p; n = n0 * C ** p
        phi = C ** -bfl; Bf = B0 * phi * C ** QB; WB = WB0 * phi ** 2 * C ** (2 * QB - p)
        T = Wth / (3 * n * QE * V); a = a0 / C
        if chi_mode == "const":
            chi = chi0
        elif chi_mode == "bohm_like":      # chi ~ 1/B relative to flux-conserving field
            chi = chi0 / phi
        elif chi_mode == "gyrobohm_like":  # chi ~ 1/B^2 relative to flux-conserving field
            chi = chi0 / phi ** 2
        tau = a ** 2 / (5.76 * chi)
        Pf = 0.25 * n ** 2 * sv_dt(T / 1e3) * E_DT * V
        Pb = 5.35e-37 * ZEFF * n ** 2 * math.sqrt(T / 1e3) * V
        dW = (2 / 3) * p * Wth * du + (2 * QB - p) * WB * du
        v = math.sqrt(2 * max(K, 0) / M)
        if K - dW <= 0:
            fr = K / dW; dt = 2 * R0 * fr * du / (C * v); dud = fr * du
        else:
            dt = R0 * du / (C * v); dud = du
        heat = (2 / 3) * p * Wth * dud + 0.2 * Pf * dt - Pb * dt
        Wth = max((Wth + heat) * math.exp(-dt / tau), 1e-12)
        Ef += Pf * dt
        if K - dW <= 0:
            return dict(C=C, T_keV=T / 1e3, B=Bf, Q_sci=f_reb * Ef / E_L, W0_over_EL=W0 / E_L,
                        Wth_stag=Wth, WB_stag=WB, alpha_in_stag_upper=0.2 * Ef)
        K -= dW; u += du
    return None

corner = dict(E_L=1e9, a0=1.0, n0=3e20, T0=300.0, beta0=0.4, v0=300.0)
Cres = {}
Cres["PCS_chi0.52_bflux0.53_const"] = ct(**corner, chi0=0.52, bfl=0.53)
Cres["PCS_chi0.52_bflux0_const"] = ct(**corner, chi0=0.52, bfl=0.0)
Cres["PCS_chi0.52_bflux0.53_chi_over_B"] = ct(**corner, chi0=0.52, bfl=0.53, chi_mode="bohm_like")
Cres["PCS_chi0.52_bflux0.53_chi_over_B2"] = ct(**corner, chi0=0.52, bfl=0.53, chi_mode="gyrobohm_like")
Cres["PCScompression_chi5_bflux0.53_const"] = ct(**corner, chi0=5.0, bfl=0.53)
Cres["LM26_chi4_bflux0.53_const"] = ct(**corner, chi0=4.0, bfl=0.53)
# lowest constant chi giving Q_eng>=1 at eta 0.7 and 0.5 with bflux 0.53 (no B-cost)
for c in (0.52, 0.8, 1.0, 1.5, 2.0):
    Cres[f"scan_chi{c}_bflux0.53_const"] = ct(**corner, chi0=c, bfl=0.53)
for bf in (0.3, 0.4, 0.7, 0.9):
    Cres[f"PCS_chi0.52_bflux{bf}_const"] = ct(**corner, chi0=0.52, bfl=bf)
# threshold constant chi for Q_eng = 1 at eta 0.7 (bflux 0.53), by bisection
def _qe(c, eta=0.7):
    r = ct(**corner, chi0=c, bfl=0.53, du=0.002)
    return qeng(corner["E_L"] / eta, corner["E_L"], r["Q_sci"] * corner["E_L"], 0.8)
lo, hi = 0.52, 0.8
for _ in range(14):
    m = 0.5 * (lo + hi)
    lo, hi = (m, hi) if _qe(m) >= 1 else (lo, m)
out["C_chi_threshold_Qeng1_eta0.7"] = lo
for k, r in Cres.items():
    if r:
        for eta in (0.5, 0.7):
            r[f"Q_eng_eta{eta}"] = qeng(corner["E_L"] / eta, corner["E_L"], r["Q_sci"] * corner["E_L"], 0.8)
out["C_ct"] = Cres

# D. RCL: alpha energy sitting in Wth_stag is both counted in E_fus heat and recovered via r
r0 = Cres["PCS_chi0.52_bflux0.53_const"]
W0 = r0["W0_over_EL"] * 1e9
for eps, eta in ((0.9, 0.7), (0.7, 0.3)):
    r_full = eps * max(r0["Wth_stag"] + r0["WB_stag"] - W0, 0) / 1e9
    r_noalpha = eps * max(r0["Wth_stag"] - r0["alpha_in_stag_upper"] + r0["WB_stag"] - W0, 0) / 1e9
    out[f"D_rcl_eps{eps}_eta{eta}"] = dict(
        r_full=r_full, r_minus_alpha_upper=r_noalpha,
        Q_eng_full=qeng(1e9 / eta, 1e9, r0["Q_sci"] * 1e9, 0.8, r=min(r_full, 1)),
        Q_eng_minus_alpha=qeng(1e9 / eta, 1e9, r0["Q_sci"] * 1e9, 0.8, r=min(max(r_noalpha, 0), 1)))

print(json.dumps(out, indent=1, default=float))
