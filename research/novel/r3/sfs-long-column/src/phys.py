"""Shared physics for the SFS Z-pinch track (SI units unless noted).

All formula sources are given in the README. Tags: [M] measured, [X] a source's
model/extrapolation, [N] new here.
"""
import numpy as np

MU0 = 4e-7 * np.pi
KEV = 1.602176634e-16          # J per keV
QE = 1.602176634e-19
ME = 9.1093837e-31
MP = 1.67262192e-27
AMU = 1.66053907e-27
C = 2.99792458e8
M_DT = 2.5 * AMU * 1.0072     # mean ion mass of 50/50 D-T (≈2.515 amu)
M_D = 2.0136 * AMU
E_FUS = 17.589e3 * KEV          # J per D-T reaction
E_ALPHA = 3.52e3 * KEV
E_NEUT = E_FUS - E_ALPHA
M_ALPHA = 6.6446573e-27
Q_ALPHA = 2 * QE
V_ALPHA = np.sqrt(2 * E_ALPHA / M_ALPHA)   # 1.30e7 m/s


def sigv_dt(T_keV):
    """Bosch-Hale (1992) D-T thermal reactivity, m^3/s. Valid 0.2-100 keV."""
    T = np.asarray(T_keV, dtype=float)
    T = np.clip(T, 0.2, 100.0)
    BG = 34.3827
    mrc2 = 1124656.0
    C1, C2, C3 = 1.17302e-9, 1.51361e-2, 7.51886e-2
    C4, C5, C6, C7 = 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    theta = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG ** 2 / (4 * theta)) ** (1 / 3)
    sv = C1 * theta * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi)   # cm^3/s
    return sv * 1e-6


def sigv_dd_total(T_keV):
    """Bosch-Hale D-D reactivity, both branches, m^3/s; returns (sv_n, sv_p)."""
    T = np.clip(np.asarray(T_keV, dtype=float), 0.2, 100.0)
    out = []
    # D(d,n)He3 then D(d,p)T
    for BG, mrc2, C1, C2, C3, C4, C5, C6, C7 in (
        (31.3970, 937814.0, 5.43360e-12, 5.85778e-3, 7.68222e-3, 0.0, -2.964e-6, 0.0, 0.0),
        (31.3970, 937814.0, 5.65718e-12, 3.41267e-3, 1.99167e-3, 0.0, 1.05060e-5, 0.0, 0.0),
    ):
        theta = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
        xi = (BG ** 2 / (4 * theta)) ** (1 / 3)
        out.append(C1 * theta * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6)
    return out[0], out[1]


def p_brem(ne, T_keV, zeff=1.0):
    """Bremsstrahlung W/m^3 with a relativistic correction (Wesson form 5.35e-37
    n^2 Z sqrt(T_keV); relativistic factor 1+0.7936 t+1.874 t^2, t=T/511 keV)."""
    t = T_keV / 511.0
    return 5.35e-37 * zeff * ne ** 2 * np.sqrt(T_keV) * (1 + 0.7936 * t + 1.874 * t ** 2)


def p_sync_thin(ne, B2mean, T_keV):
    """Optically thin cyclotron emission, W/m^3 (6.2e-17 n B^2 T_keV form, Wesson)."""
    return 6.2e-17 * ne * B2mean * T_keV


def p_sync_rj_surface(B_edge, T_keV, harm=10.0):
    """Rayleigh-Jeans black-body surface flux (W/m^2) up to harmonic `harm` of the
    edge cyclotron frequency: 2 pi k T nu_max^3/(3 c^2). Upper bound on what an
    optically thick column can radiate below nu_max."""
    fce = QE * B_edge / (2 * np.pi * ME)
    nu = harm * fce
    return 2 * np.pi * T_keV * KEV * nu ** 3 / (3 * C ** 2)


def lnlambda_e(ne, T_keV):
    """Electron Coulomb log (NRL, T_e > 10 Z^2 eV)."""
    Te = T_keV * 1e3
    return 24.0 - np.log(np.sqrt(ne * 1e-6) / Te)


def eta_spitzer(ne, T_keV, zeff=1.0):
    """Parallel Spitzer resistivity, ohm m (NRL: 5.2e-5 Z lnL / T_eV^1.5)."""
    return 5.2e-5 * zeff * lnlambda_e(ne, T_keV) / (T_keV * 1e3) ** 1.5


def tau_s_alpha(ne, T_keV):
    """Alpha slowing-down time on electrons (Stix form), s.
    6.27e8 A T_e^1.5/(Z^2 n_e[cm^-3] lnL)."""
    return 6.27e8 * 4.0 * (T_keV * 1e3) ** 1.5 / (4.0 * ne * 1e-6 * lnlambda_e(ne, T_keV))


def e_crit_alpha(T_keV):
    """Critical energy (keV) where alpha drag on ions equals drag on electrons,
    50/50 D-T: 14.8 A_a T_e (sum n_j Z_j^2/(n_e A_j))^(2/3)."""
    return 14.8 * 4.0 * (0.5 / 2.0136 + 0.5 / 3.016) ** (2.0 / 3.0) * T_keV


def bennett_N(I, T_keV):
    """Ion line density for Te=Ti=T, Z=1: mu0 I^2/(8 pi) = 2 N k T."""
    return MU0 * I ** 2 / (16 * np.pi * T_keV * KEV)


def bennett_T(I, N):
    return MU0 * I ** 2 / (16 * np.pi * N * KEV)


def v_alfven_bennett(T_keV, m_i=M_DT):
    """Alfven speed at the column edge for a uniform-current Bennett column:
    v_A = I sqrt(mu0/(4 pi m_i N)) = sqrt(4 k T / m_i) (independent of radius)."""
    return np.sqrt(4 * T_keV * KEV / m_i)
