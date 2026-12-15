"""Shared plasma physics for research/invent (numpy only).

Copied (frozen) from research/novel/r2/hot-ion-dhe3/physics.py, which is still being edited:
a copy keeps invent's numbers stable. Sources are cited per formula below and in that folder's
README footnotes. Units: SI unless the name says otherwise (T in keV, n in m^-3, P in W).

Added here (end of file): cross-section-free helpers that invent's mechanisms share.
"""
import numpy as np

E_CH = 1.602176634e-19        # J per eV
MEV = 1e6 * E_CH              # J per MeV
MU0 = 4e-7 * np.pi
EPS0 = 8.8541878128e-12
AMU = 1.66053906660e-27
ME = 9.1093837015e-31
ME_G = ME * 1e3
AMU_G = AMU * 1e3

# ---------------------------------------------------------------- reactivities
# Bosch & Hale, Nucl. Fusion 32 (1992) 611. DT, DDn, DDp coefficients as listed
# in the tokamak-neutron-source reactivity_data page and TORAX fusion source;
# D-3He from the same paper (checked here against Snyder 1994 and Mitarai 2005
# fusion power densities, see benchmarks.py).
BH = {
    "DT":   (34.3827, 1124656.0, [1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5]),
    "DDn":  (31.3970, 937814.0,  [5.43360e-12, 5.85778e-3, 7.68222e-3, 0.0, -2.964e-6, 0.0, 0.0]),
    "DDp":  (31.3970, 937814.0,  [5.65718e-12, 3.41267e-3, 1.99167e-3, 0.0, 1.05060e-5, 0.0, 0.0]),
    "DHe3": (68.7508, 1124572.0, [5.51036e-10, 6.41918e-3, -2.02896e-3, -1.91080e-5, 1.35776e-4, 0.0, 0.0]),
}


def sigv_bh(reac, T):
    """Maxwellian <sigma v> in m^3/s, T in keV (Bosch-Hale theta/xi form)."""
    BG, mrc2, C = BH[reac]
    T = np.maximum(np.asarray(T, dtype=float), 0.2)
    c1, c2, c3, c4, c5, c6, c7 = C
    th = T / (1 - T * (c2 + T * (c4 + T * c6)) / (1 + T * (c3 + T * (c5 + T * c7))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return c1 * th * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6


# Reaction energies (MeV) and charged products (name, E0 MeV, A, Z)
Q = {"DT": 17.59, "DDn": 3.27, "DDp": 4.03, "DHe3": 18.35, "pB": 8.68}
PRODUCTS = {
    "DHe3": [("p", 14.68, 1.0, 1), ("a", 3.67, 4.0, 2)],
    "DDn": [("He3", 0.82, 3.0, 2)],
    "DDp": [("p", 3.02, 1.0, 1), ("T", 1.01, 3.0, 1)],
    "DT": [("a", 3.52, 4.0, 2)],
}
NEUTRON = {"DHe3": 0.0, "DDn": 2.45, "DDp": 0.0, "DT": 14.07}

# ------------------------------------------------------- p-11B cross-section
# Piecewise S-factor of arXiv:2601.00241 (E = centre-of-mass energy).
E_G_PB = 22.589  # MeV, Gamow energy


def S_pb(E_MeV):
    """Astrophysical S-factor in MeV b, E in MeV (CM)."""
    E = np.asarray(E_MeV, dtype=float)
    Ek = E * 1e3
    s1 = 197 + 0.240 * Ek + 2.31e-4 * Ek ** 2 + 1.82e4 / ((Ek - 148.0) ** 2 + 2.35 ** 2)
    x = (Ek - 400.0) / 100.0
    s2 = 330.2 + 102.436 * x - 58.481 * x ** 2 + 0.0933 * x ** 5
    A = [2.0235e6, 4.0102e6, 1.3220e6, 4.9451e6, 4.3430e5]
    Ec = [622.2, 1388.4, 2492.4, 3528.6, 4703.6]
    dE = [99.6, 449.9, 238.6, 398.5, 152.5]
    s3 = 0.209689 + sum(a / ((Ek - e) ** 2 + d ** 2) for a, e, d in zip(A, Ec, dE))
    s = np.where(E <= 0.4, s1, np.where(E <= 0.7, s2, s3))
    return s  # coefficients are in MeV b (S(0) ~ 197 MeV b)


def sigma_pb(E_MeV):
    """p-11B cross-section in barn, E in MeV (CM)."""
    E = np.maximum(np.asarray(E_MeV, dtype=float), 1e-4)
    return S_pb(E) / E * np.exp(-np.sqrt(E_G_PB / E))


MU_PB = 1.007276 * 11.009305 / (1.007276 + 11.009305)  # amu


def sigv_pb(T_keV, nE=6000):
    """Maxwellian <sigma v> for p-11B (m^3/s) from sigma_pb, T in keV."""
    T = np.atleast_1d(np.asarray(T_keV, dtype=float))
    out = np.empty_like(T)
    mu = MU_PB * AMU
    for i, t in enumerate(T):
        E = np.linspace(1e-3, min(40 * t, 10000.0), nE) * 1e-3  # MeV
        s = sigma_pb(E) * 1e-28
        kT = t * 1e3 * E_CH
        integ = s * (E * MEV) * np.exp(-(E * MEV) / kT)
        out[i] = np.sqrt(8 / (np.pi * mu)) * kT ** -1.5 * np.trapezoid(integ, E * MEV)
    return out


# ---------------------------------------------------------------- radiation
def brems_stott(ne, Te, Zeff):
    """Wesson 5.35e-37 Z n^2 sqrt(Te) x Stott relativistic factor (TORAX). W/m^3."""
    return 5.35e-37 * Zeff * ne ** 2 * np.sqrt(Te) * (1 + 1.78 * (Te / 511.0) ** 1.34)


def brems_rider(ne, Te, Zeff):
    """Rider form with e-e term, Eq. 10 of arXiv:2601.00241. W/m^3."""
    t = Te / 511.0
    return 5.172e-37 * ne ** 2 * np.sqrt(Te) * (Zeff * (1 + 0.7936 * t + 1.874 * t ** 2) + 3 / np.sqrt(2) * t)


def p_syn_albajar(R, a, kappa, B, ne0, Te0, Rw, an, aT, bT=2.0):
    """Net synchrotron loss, Albajar et al. NF 41 (2001) 665, as coded in TORAX
    (cyclotron_radiation_heat_sink.py). Returns W."""
    ne20 = ne0 / 1e20
    pa0 = 6.04e3 * a * ne20 / B
    G = 0.93 * (1 + 0.85 * np.exp(-0.82 * R / a))
    K = ((an + 3.87 * aT + 1.46) ** -0.79 * (1.98 + aT) ** 1.36 * bT ** 2.14
         * (bT ** 1.53 + 1.87 * aT - 0.16) ** -1.33)
    P = (3.84e-2 * np.sqrt(1 - Rw) * R * a ** 1.38 * kappa ** 0.79 * B ** 2.62 * ne20 ** 0.38
         * Te0 * (16 + Te0) ** 2.61 * (1 + 0.12 * Te0 / pa0 ** 0.41) ** -1.51 * K * G)
    return P  # 3.84e-2 prefactor gives W (Albajar's 3.84e-8 gives MW), as in TORAX


# ------------------------------------------------------------ collisions
def lnlambda_e(ne, Te):
    """NRL electron-ion Coulomb log for Te > 10 Z^2 eV."""
    return 24.0 - np.log(np.sqrt(ne * 1e-6) / (Te * 1e3))


def p_ie(ne, Te, Ti, ions):
    """Ion-to-electron power density (W/m^3), positive when Ti > Te.
    NRL formulary equilibration rate, summed over ion species.
    ions: list of (n_j [m^-3], A_j, Z_j)."""
    lnL = lnlambda_e(ne, Te)
    Te_eV, Ti_eV = Te * 1e3, Ti * 1e3
    nu = 0.0
    for n, A, Z in ions:
        mj = A * AMU_G
        nu = nu + 1.8e-19 * np.sqrt(ME_G * mj) * Z ** 2 * (n * 1e-6) * lnL / (mj * Te_eV + ME_G * Ti_eV) ** 1.5
    return 1.5 * ne * nu * (Ti_eV - Te_eV) * E_CH


_u = np.concatenate([[0.0], np.logspace(-4, 4, 4000)])
_g = 1.0 / (1.0 + _u ** 1.5)
_cum = np.concatenate([[0.0], np.cumsum(0.5 * (_g[1:] + _g[:-1]) * np.diff(_u))])


def stix_ion_fraction(E0_keV, Ec_keV):
    """Fraction of a fast ion's energy given to thermal ions while slowing down
    classically (Stix 1972): (1/x) int_0^x du/(1+u^1.5), x = E0/Ec."""
    x = np.asarray(E0_keV / Ec_keV, dtype=float)
    return np.interp(x, _u, _cum) / np.maximum(x, 1e-12)


def stix_Ec(Te, A_f, ions, ne):
    """Critical energy (keV): 14.8 Te A_f [sum n_j Z_j^2/(n_e A_j)]^(2/3)."""
    s = 0.0
    for n, A, Z in ions:
        s = s + n * Z ** 2 / (ne * A)
    return 14.8 * Te * A_f * s ** (2 / 3)


# ----------------------------------------------------------- confinement
def tau_ipb98(Ip_MA, B, P_MW, n19_line, M, R, a, kappa):
    """ITER IPB98(y,2) H-mode scaling, ITER Physics Basis NF 39 (1999) 2175."""
    return (0.0562 * Ip_MA ** 0.93 * B ** 0.15 * P_MW ** -0.69 * n19_line ** 0.41
            * M ** 0.19 * R ** 1.97 * (a / R) ** 0.58 * kappa ** 0.78)


def ip_from_q95(q95, R, a, kappa, delta, B):
    """ITER q95 formula (Uckan / ITER Physics Basis). MA."""
    eps = a / R
    shape = (1 + kappa ** 2 * (1 + 2 * delta ** 2 - 1.2 * delta ** 3)) / 2 * (1.17 - 0.65 * eps) / (1 - eps ** 2) ** 2
    return 5 * a ** 2 * B / (R * q95) * shape


# ---------------------------------------------------------------- invent additions

def fusion_power_density(reac, n1, n2, T_keV, same_species=False):
    """W/m^3 of a binary reaction. same_species halves the pair count (DD)."""
    sv = sigv_pb(T_keV) if reac == "pB" else sigv_bh(reac, T_keV)
    f = 0.5 if same_species else 1.0
    return f * n1 * n2 * sv * Q[reac] * MEV


def neutron_fraction(reac):
    """Share of fusion energy carried by neutrons (prompt only, no secondary reactions)."""
    return NEUTRON.get(reac, 0.0) / Q[reac]
