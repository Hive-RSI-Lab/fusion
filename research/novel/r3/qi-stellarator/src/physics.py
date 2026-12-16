"""Local physics kernels for the QI-stellarator 1-D model.

Sources (see README footnotes):
  Bosch-Hale D-T reactivity: coefficients as coded in cfspopcon 9.0.2
      (cfspopcon/formulas/fusion_power/fusion_data.py, DTFusionBoschHale) [X].
  Coronal cooling rates: Mavrin 2018 polynomial fits as coded in cfspopcon 9.0.2
      (cfspopcon/formulas/radiated_power/mavrin_coronal.py) [X].
  Bremsstrahlung: NRL formulary 5.35e-37 Z n_e^2 sqrt(T_keV) W m^-3 [X].
  Synchrotron: Stellaris Eq. (A.4) (local model used by the Stellaris 0.5-D study) [X];
      Albajar 2001 global fit as coded in PROCESS is the cross-check (synch_check.py).
  Equipartition and Stix alpha split: textbook (Wesson, Tokamaks; Stix 1972) [X].
"""
import numpy as np
from scipy.special import erf

E = 1.602176634e-19
ME = 9.1093837e-31
MP = 1.67262192e-27
EPS0 = 8.8541878128e-12
MU0 = 4e-7 * np.pi
E_ALPHA = 3.52e6 * E          # J
E_FUS = 17.59e6 * E           # J


# ---------------------------------------------------------------- D-T reactivity (Bosch-Hale)
_BH_C = [0.0, 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5]
_BH_BG = 34.3827
_BH_MRC2 = 1124656.0


def sigmav_dt(T_keV):
    """Maxwellian <sigma v> for D-T, m^3/s (Bosch & Hale 1992, valid 0.2-100 keV)."""
    T = np.clip(np.asarray(T_keV, float), 0.2, 100.0)
    c = _BH_C
    theta = T / (1 - T * (c[2] + T * (c[4] + T * c[6])) / (1 + T * (c[3] + T * (c[5] + T * c[7]))))
    xi = (_BH_BG ** 2 / (4 * theta)) ** (1 / 3)
    sv = c[1] * theta * np.sqrt(xi / (_BH_MRC2 * T ** 3)) * np.exp(-3 * xi)   # cm^3/s
    return sv * 1e-6


# ---------------------------------------------------------------- Mavrin 2018 coronal Lz
_MAVRIN = {
    "W": ([0.1, 1.5, 4.0, 100.0],
          [[-3.0374e1, 3.8304e-1, -9.5126e-1, -1.0311, -1.0103e-1],
           [-3.0238e1, -2.9208, 2.2824e1, -6.3303e1, 5.1849e1],
           [-3.2153e1, 5.2499, -6.274, 2.6627, -3.6759e-1]]),
    "O": ([0.1, 0.3, 100.0],
          [[-3.7257e1, -1.5635e1, -1.7141e1, -5.3765, 0.0],
           [-3.364e1, -7.6211e-1, 7.9655e-1, -2.085e-1, 1.436e-2]]),
    "He": ([0.1, 100.0],
           [[-3.5551e1, 3.1469e-1, 1.0156e-1, -9.373e-2, 2.502e-2]]),
}


def Lz(species, T_keV):
    """Coronal radiated power coefficient, W m^3 (line + recombination + bremsstrahlung of the impurity)."""
    edges, coeffs = _MAVRIN[species]
    T = np.clip(np.asarray(T_keV, float), edges[0], edges[-1])
    x = np.log10(T)
    out = np.zeros_like(T)
    for i, c in enumerate(coeffs):
        m = (T >= edges[i]) & (T <= edges[i + 1]) if i == 0 else (T > edges[i]) & (T <= edges[i + 1])
        out[m] = 10 ** np.polynomial.polynomial.polyval(x[m], c)
    return out


def p_brems(ne, Te_keV, Z2sum_over_ne):
    """Bremsstrahlung of the hydrogenic ions only, W/m^3: 5.35e-37 sum(n_j Z_j^2)/n_e n_e^2 sqrt(T)."""
    return 5.35e-37 * Z2sum_over_ne * ne ** 2 * np.sqrt(np.maximum(Te_keV, 1e-3))


def p_sync_stellaris(ne, Te_keV, B, a, R):
    """Stellaris Eq. (A.4): 1.32e-7 (B Te)^2.5 sqrt(ne20/a) (1 + 18 a /(R sqrt(Te))).
    The paper prints W m^-3; with n in 1e20 the magnitude only makes sense as MW m^-3 (Stellaris point A
    then radiates 9 MW, against 15 MW from the Albajar fit at 60 % wall reflection). Returned in W/m^3."""
    Te = np.maximum(Te_keV, 1e-3)
    return 1e6 * 1.32e-7 * (B * Te) ** 2.5 * np.sqrt(ne / 1e20 / a) * (1 + 18.0 * a / (R * np.sqrt(Te)))


def p_sync_albajar(ne0, Te0, alpha_n, alpha_T, beta_T, R, a, kappa, B, refl):
    """Albajar et al. NF 41 (2001) 665 global fit as coded in PROCESS radiation_power.py, MW total."""
    A = R / a
    pa0 = 6.04e3 * a * (ne0 / 1e20) / B
    g = 0.93 * (1 + 0.85 * np.exp(-0.82 * A))
    k = ((alpha_n + 3.87 * alpha_T + 1.46) ** -0.79 * (1.98 + alpha_T) ** 1.36 * beta_T ** 2.14
         * (beta_T ** 1.53 + 1.87 * alpha_T - 0.16) ** -1.33)
    dum = (1 + 0.12 * (Te0 / pa0 ** 0.41) * (1 - refl) ** 0.41) ** -1.51
    return (3.84e-8 * (1 - refl) ** 0.62 * R * a ** 1.38 * kappa ** 0.79 * B ** 2.62
            * (ne0 / 1e20) ** 0.38 * Te0 * (16 + Te0) ** 2.61 * dum * g * k)


# ---------------------------------------------------------------- collisions, exchange, alphas
def coulomb_log_e(ne, Te_keV):
    return 31.3 - np.log(np.sqrt(ne) / np.maximum(Te_keV * 1e3, 1.0))


def p_ei(ne, Te_keV, Ti_keV, ions):
    """Electron-to-ion energy exchange, W/m^3. ions = list of (n, Z, A)."""
    lnL = coulomb_log_e(ne, Te_keV)
    s = sum(n * Z ** 2 / A for n, Z, A in ions)
    # tau_e = 6 sqrt(2) pi^1.5 eps0^2 sqrt(me) Te^1.5 / (n e^4 lnL), exchange 3 me/mp * s/ne * ne/tau_e
    Te = Te_keV * 1e3 * E
    nu = (s * E ** 4 * lnL) / (6 * np.sqrt(2) * np.pi ** 1.5 * EPS0 ** 2 * np.sqrt(ME) * Te ** 1.5)
    return 3 * ME / MP * nu * ne * (Te_keV - Ti_keV) * 1e3 * E


def stix_ion_fraction(Te_keV, ions, ne, A_b=4.0, E0_keV=3520.0):
    """Fraction of alpha slowing-down energy given to ions (Stix 1972)."""
    s = sum(n * Z ** 2 / A for n, Z, A in ions) / ne
    Ec = 14.8 * Te_keV * A_b * s ** (2 / 3)
    y = E0_keV / Ec
    sy = np.sqrt(y)
    return (1 / y) * ((1 / 3) * np.log((1 - sy + y) / (1 + sy) ** 2)
                      + (2 / np.sqrt(3)) * (np.arctan((2 * sy - 1) / np.sqrt(3)) + np.pi / 6))


def chandra_G(x):
    x = np.maximum(x, 1e-8)
    return (erf(x) - 2 * x / np.sqrt(np.pi) * np.exp(-x * x)) / (2 * x * x)


# ---------------------------------------------------------------- scalings
def tau_iss04(a, R, ne_line, B, P_MW, iota23, f_ren=1.0):
    """ISS04 (Yamada et al. NF 45 (2005) 1684) as written in Stellaris Eq. (A.7), s."""
    return 0.134 * f_ren * a ** 2.28 * R ** 0.64 * (ne_line / 1e19) ** 0.54 * B ** 0.84 * P_MW ** -0.61 * iota23 ** 0.41
