"""Plasma physics shared by every family: reaction rates, fuel mixes, radiation, collisions.

Formulas and coefficients are copied from round 2 (research/novel/r2/hot-ion-dhe3/physics.py),
which checked them against TORAX and the cited papers; each one is registered as a `Scaling`
with its validity range, so a family model that calls it outside the range gets flagged.

Units: densities m^-3, temperatures keV, powers W (densities W/m^3) unless a name says MW.
"""
from __future__ import annotations

import math
import numpy as np

from .scaling import scaling

E_CH = 1.602176634e-19
MEV = 1e6 * E_CH
KEV = 1e3 * E_CH
MU0 = 4e-7 * math.pi
EPS0 = 8.8541878128e-12
AMU = 1.66053906660e-27
ME = 9.1093837015e-31

# ------------------------------------------------------------------ reaction rates
BH = {  # Bosch-Hale (1992) Table VII: BG (keV^1/2), m_r c^2 (keV), C1..C7
    "DT": (34.3827, 1124656.0, [1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5]),
    "DDn": (31.3970, 937814.0, [5.43360e-12, 5.85778e-3, 7.68222e-3, 0.0, -2.964e-6, 0.0, 0.0]),
    "DDp": (31.3970, 937814.0, [5.65718e-12, 3.41267e-3, 1.99167e-3, 0.0, 1.05060e-5, 0.0, 0.0]),
    "DHe3": (68.7508, 1124572.0, [5.51036e-10, 6.41918e-3, -2.02896e-3, -1.91080e-5, 1.35776e-4, 0.0, 0.0]),
}
S_BH = {r: scaling(f"bosch_hale_{r}", f"Bosch-Hale thermal reactivity, {r}", "BOSCH",
                   {"T_keV": (0.2, 190.0 if r == "DHe3" else 100.0)}, "M", 1.01) for r in BH}
S_PB = scaling("pB11_reactivity", "p-11B thermal reactivity from the Sikora-Weller S-factor", "PB11",
               {"T_keV": (5.0, 500.0)}, "M", 1.15)

Q_MEV = {"DT": 17.59, "DDn": 3.27, "DDp": 4.03, "DHe3": 18.35, "pB": 8.68}
NEUTRON_MEV = {"DT": 14.07, "DDn": 2.45, "DDp": 0.0, "DHe3": 0.0, "pB": 0.0}


def sigv_bh(reac, T):
    """Maxwellian <sigma v>, m^3/s."""
    BG, mrc2, c = BH[reac]
    T = np.maximum(np.asarray(T, dtype=float), 0.2)
    th = T / (1 - T * (c[1] + T * (c[3] + T * c[5])) / (1 + T * (c[2] + T * (c[4] + T * c[6]))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return c[0] * th * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6


def _S_pb(E):
    """p-11B astrophysical S factor, MeV barn (Nevins-Swain / Sikora-Weller fit in keV of E), E in MeV (CM)."""
    Ek = E * 1e3
    out = np.empty_like(Ek)
    lo, mid, hi = Ek <= 400, (Ek > 400) & (Ek <= 700), Ek > 700
    e = Ek[lo]
    out[lo] = 197 + 0.240 * e + 2.31e-4 * e ** 2 + 1.82e4 / ((e - 148) ** 2 + 2.35 ** 2)
    x = (Ek[mid] - 400) / 100
    out[mid] = 330.2 + 102.436 * x - 58.481 * x ** 2 + 0.0933 * x ** 5
    e = Ek[hi]
    A = [2.0235e6, 4.0102e6, 1.3220e6, 4.9451e6, 4.3430e5]
    Ec = [622.2, 1388.4, 2492.4, 3528.6, 4703.6]
    dE = [99.6, 449.9, 238.6, 398.5, 152.5]
    out[hi] = 0.209689 + sum(a / ((e - c) ** 2 + d ** 2) for a, c, d in zip(A, Ec, dE))
    return out


_MU_PB = 1.007276 * 11.009305 / (1.007276 + 11.009305) * AMU


def _sigv_pb_direct(T):
    E = np.linspace(1e-3, min(40 * T, 10000.0), 6000)           # keV
    Em = E / 1e3
    sig = _S_pb(Em) / Em * np.exp(-np.sqrt(22.589 / Em)) * 1e-28   # m^2 (S in MeV b, E in MeV)
    f = np.sqrt(8 / (math.pi * _MU_PB)) * (T * KEV) ** -1.5 * sig * (E * KEV) * np.exp(-E / T)
    return np.trapezoid(f, E * KEV)


_PB_T = np.logspace(np.log10(2.0), np.log10(1000.0), 160)
_PB_LOG = np.log([_sigv_pb_direct(t) for t in _PB_T])


def sigv_pb(T):
    return np.exp(np.interp(np.log(np.maximum(T, 2.0)), np.log(_PB_T), _PB_LOG))


# ------------------------------------------------------------------ fuels
FUELS = ("DT", "DDcat", "DHe3", "pB11")
S_SPIN = scaling("spin_polarised", "Spin-polarised fuel raises D-T and D-He3 reactivity by up to 1.5x",
                 "LAB", {}, "S", 1.5, "Kulsrud 1982; never shown to survive in a reactor plasma")


def fuel_power(fuel, n_e, Ti, *, f_He=0.05, Zimp=18, Zeff=1.5, mix=1.0, spin=False):
    """Fusion power density for a fuel at electron density n_e, ion temperature Ti (arrays OK).

    Impurities: one species of charge Zimp set by Zeff; ash helium at f_He = n_He/n_e.
    mix: D-He3 n_He3/n_D; p-B11 n_B/n_p (both by number); unused for DT and DD.
    Returns dict: p_fus (W/m^3), p_n (neutron part), p_ch (charged part), n_i (total ion
    density), n_fuel, Zeff, A_mean (mean fuel ion mass number), ions [(n, A, Z)].
    """
    n_e = np.asarray(n_e, dtype=float)
    Ti = np.asarray(Ti, dtype=float)
    if fuel == "pB11":
        # fuel charge per fuel ion: (1 + 5 mix)/(1 + mix); Zeff from fuel alone is high already
        zf = (1 + 5 * mix) / (1 + mix)
        z2f = (1 + 25 * mix) / (1 + mix)
        Af = (1 + 11 * mix) / (1 + mix)
    elif fuel == "DHe3":
        zf = (1 + 2 * mix) / (1 + mix)
        z2f = (1 + 4 * mix) / (1 + mix)
        Af = (2 + 3 * mix) / (1 + mix)
    else:
        zf, z2f, Af = 1.0, 1.0, 2.5 if fuel == "DT" else 2.0
    # quasineutrality and Zeff with fuel (zf, z2f), He (2, 4) and impurity (Z, Z^2):
    #   n_f zf + 2 f_He n_e + Z n_z = n_e ;  n_f z2f + 4 f_He n_e + Z^2 n_z = Zeff n_e
    Zeff_min = (z2f / zf) * (1 - 2 * f_He) + 4 * f_He
    Zeff = max(Zeff, Zeff_min)
    Z = Zimp
    det = zf * Z ** 2 - z2f * Z
    nf_frac = ((1 - 2 * f_He) * Z ** 2 - (Zeff - 4 * f_He) * Z) / det
    nz_frac = (zf * (Zeff - 4 * f_He) - z2f * (1 - 2 * f_He)) / det
    nf = np.maximum(nf_frac, 0.0) * n_e
    nz = np.maximum(nz_frac, 0.0) * n_e
    nHe = f_He * n_e
    # spin: False/True, or the boost factor itself (the hybrid passes it through ctx.use so the
    # sensitivity push reaches it)
    boost = 1.5 if spin is True else (float(spin) if spin else 1.0)
    if fuel == "DT":
        nD = nT = nf / 2
        r = nD * nT * sigv_bh("DT", Ti) * boost
        p = r * Q_MEV["DT"] * MEV
        pn = r * NEUTRON_MEV["DT"] * MEV
        ions = [(nD, 2, 1), (nT, 3, 1)]
    elif fuel == "DDcat":
        # catalysed D-D: the T and He3 from both branches burn promptly with D
        nD = nf
        rn = 0.5 * nD ** 2 * sigv_bh("DDn", Ti)
        rp = 0.5 * nD ** 2 * sigv_bh("DDp", Ti)
        p = rn * (3.27 + 18.35) * MEV + rp * (4.03 + 17.59) * MEV
        pn = rn * 2.45 * MEV + rp * 14.07 * MEV
        ions = [(nD, 2, 1)]
    elif fuel == "DHe3":
        nD = nf / (1 + mix)
        n3 = nf - nD
        r = nD * n3 * sigv_bh("DHe3", Ti) * boost
        rn = 0.5 * nD ** 2 * sigv_bh("DDn", Ti)
        rp = 0.5 * nD ** 2 * sigv_bh("DDp", Ti)
        # D-D side reactions; their T is pumped out unburnt (best case for neutrons), the He3 from
        # the p branch is counted as fuel supply
        p = r * Q_MEV["DHe3"] * MEV + rn * Q_MEV["DDn"] * MEV + rp * Q_MEV["DDp"] * MEV
        pn = rn * 2.45 * MEV
        ions = [(nD, 2, 1), (n3, 3, 2)]
    elif fuel == "pB11":
        npr = nf / (1 + mix)
        nB = nf - npr
        r = npr * nB * sigv_pb(Ti)
        p = r * Q_MEV["pB"] * MEV
        pn = 0.001 * p                       # 11B(alpha,n) side reactions, ~0.1 % of the power
        ions = [(npr, 1, 1), (nB, 11, 5)]
    else:
        raise ValueError(fuel)
    ions = ions + [(nHe, 4, 2), (nz, 2 * Z, Z)]
    n_i = sum(x[0] for x in ions)
    return dict(p_fus=p, p_n=pn, p_ch=p - pn, n_i=n_i, n_fuel=nf, Zeff=Zeff, A_mean=Af, ions=ions)


def check_rates(ctx, fuel, Ti):
    """Record the reactivity scalings a fuel uses at (peak) ion temperature Ti."""
    if fuel == "DT":
        ctx.use(S_BH["DT"], 1.0, T_keV=Ti)
    elif fuel == "DDcat":
        ctx.use(S_BH["DDn"], 1.0, T_keV=Ti)
        ctx.use(S_BH["DT"], 1.0, T_keV=Ti)
    elif fuel == "DHe3":
        ctx.use(S_BH["DHe3"], 1.0, T_keV=Ti)
        ctx.use(S_BH["DDn"], 1.0, T_keV=Ti)
    elif fuel == "pB11":
        ctx.use(S_PB, 1.0, T_keV=Ti)


def neutron_fraction(fuel, Ti=20.0, mix=1.0):
    r = fuel_power(fuel, 1e20, Ti, f_He=0.0, Zeff=1.0, Zimp=6, mix=mix)
    return float(r["p_n"] / r["p_fus"])


# ------------------------------------------------------------------ radiation
S_BREMS = scaling("brems_rider", "Bremsstrahlung with relativistic and electron-electron terms (Rider form)",
                  "RIDER", {"Te_keV": (0.01, 300.0)}, "M", 1.1)
S_SYN = scaling("synchrotron_albajar", "Net synchrotron loss with wall reflection, Albajar 2001 fit (toroidal)",
                "ALBAJAR", {"Te0_keV": (1.0, 100.0), "aspect": (1.5, 10.0)}, "M", 1.3)
S_SYN_LIN = scaling("synchrotron_linear", "Synchrotron loss in an open or compact geometry: Albajar's fit at "
                    "the device's own length-to-radius ratio", "ALBAJAR,LAB",
                    {"Te0_keV": (1.0, 100.0)}, "E", 2.0,
                    "the fit was made for tori; applied to cylinders it is an estimate")
S_LINE = scaling("line_radiation", "Impurity line radiation coefficient L_z(Te) (coarse table, W and Ar)",
                 "PUTTERICH", {"Te_keV": (0.1, 100.0)}, "E", 2.0)


def brems(n_e, Te, Zeff):
    """W/m^3."""
    t = Te / 511.0
    return 5.172e-37 * n_e ** 2 * np.sqrt(Te) * (Zeff * (1 + 0.7936 * t + 1.874 * t ** 2) + 3 / math.sqrt(2) * t)


def synchrotron(R, a, kappa, B, ne0, Te0, Rw=0.6, an=0.5, aT=1.5, bT=2.0):
    """Net synchrotron power, W (Albajar et al. NF 41 (2001) 665 as coded in TORAX)."""
    ne20 = ne0 / 1e20
    pa0 = 6.04e3 * a * ne20 / B
    G = 0.93 * (1 + 0.85 * np.exp(-0.82 * R / a))
    K = ((an + 3.87 * aT + 1.46) ** -0.79 * (1.98 + aT) ** 1.36 * bT ** 2.14
         * (bT ** 1.53 + 1.87 * aT - 0.16) ** -1.33)
    return (3.84e-2 * np.sqrt(1 - Rw) * R * a ** 1.38 * kappa ** 0.79 * B ** 2.62 * ne20 ** 0.38
            * Te0 * (16 + Te0) ** 2.61 * (1 + 0.12 * Te0 / pa0 ** 0.41) ** -1.51 * K * G)


# Tungsten-like cooling curve, W m^3 (coarse reading of Puetterich 2019 Fig. 2; argon similar
# magnitude above 1 keV). Multiplied by the impurity fraction c_z = n_z/n_e and n_e^2.
_LZ_T = np.array([0.1, 0.3, 1, 2, 3, 5, 10, 20, 50, 100.0])
_LZ_W = np.array([5e-32, 2e-31, 1.5e-31, 1e-31, 6e-32, 3.5e-32, 2.5e-32, 2.5e-32, 3e-32, 4e-32])


def line_rad(n_e, Te, c_W):
    return c_W * n_e ** 2 * np.exp(np.interp(np.log(np.maximum(Te, 0.1)), np.log(_LZ_T), np.log(_LZ_W)))


# ------------------------------------------------------------------ collisions
def lnlambda(n_e, Te):
    return 24.0 - np.log(np.sqrt(n_e * 1e-6) / (Te * 1e3))


def tau_ii(n_i, Ti, A=2.5, Z=1.0, lnL=17.0):
    """Braginskii ion-ion collision time, s."""
    m = A * AMU
    T = Ti * KEV
    return 12 * math.pi ** 1.5 * EPS0 ** 2 * np.sqrt(m) * T ** 1.5 / (math.sqrt(2) * n_i * Z ** 4 * E_CH ** 4 * lnL)


def tau_ee(n_e, Te, lnL=17.0):
    T = Te * KEV
    return 12 * math.pi ** 1.5 * EPS0 ** 2 * math.sqrt(ME) * T ** 1.5 / (math.sqrt(2) * n_e * E_CH ** 4 * lnL)


S_ALPHA_ION = scaling("alpha_ion_share", "Share of fusion-product energy given to ions while slowing down, "
                      "from the Stix critical energy (classical slowing-down, no anomalous alpha transport)",
                      "STIX", {"Te_keV": (1.0, 100.0)}, "M", 1.15)


def alpha_ion_fraction(n_e, Te_keV, ions, E0_keV=3520.0, A_b=4.0):
    """Share of a fast ion's energy that goes to the plasma ions (the rest heats electrons)."""
    zz = sum(float(np.mean(n)) * Z ** 2 / A for n, A, Z in ions) / max(float(np.mean(n_e)), 1.0)
    Ec = 14.8 * A_b * Te_keV * zz ** (2 / 3)
    x = E0_keV / max(Ec, 1e-6)
    u = np.linspace(0.0, x, 400)
    g = 1.0 / (1.0 + u ** 1.5)
    return float(np.sum((g[1:] + g[:-1]) / 2 * np.diff(u)) / x)


def p_ie(n_e, Te, Ti, ions):
    """Ion-to-electron power density (W/m^3), NRL equilibration rate summed over ion species."""
    lnL = lnlambda(n_e, Te)
    meg = ME * 1e3
    nu = 0.0
    for n, A, Z in ions:
        mj = A * AMU * 1e3
        nu = nu + 1.8e-19 * np.sqrt(meg * mj) * Z ** 2 * (n * 1e-6) * lnL / (mj * Te * 1e3 + meg * Ti * 1e3) ** 1.5
    return 1.5 * n_e * nu * (Ti - Te) * 1e3 * E_CH


# ------------------------------------------------------------------ profiles
_RHO = (np.arange(24) + 0.5) / 24           # radial midpoints, normalised minor radius
_DV = 2 * _RHO / 24                          # d(rho^2): volume weight for a cylinder/torus


def profile(avg, alpha):
    """Parabolic profile (1 - rho^2)^alpha scaled so its volume average is `avg`; returns values on _RHO."""
    shape = (1 - _RHO ** 2) ** alpha
    return avg * shape / np.sum(shape * _DV)


def vol_avg(f):
    return float(np.sum(f * _DV))
