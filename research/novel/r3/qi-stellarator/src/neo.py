"""Monoenergetic neoclassical transport for a stellarator: 1/nu regime with the E_r-driven sqrt(nu)
reduction, capped by a plateau value, convolved over a Maxwellian; ambipolar E_r root.

Two options: a DKES table (NeoParams.table, see dkes.py), or this analytic model (prefactors assumed):
  D_1/nu(v) = (4 / 9 pi) (2 eps_eff)^1.5 v_d^2 / nu_D(v),   v_d = K / (|Z| e B R)      (Nemov et al. 1999 form)
  sqrt(nu) reduction  S = 1 / (1 + c_sqrt (|Omega_E| / nu_eff)^1.5),  Omega_E = E_r/(r B),  nu_eff = nu_D/(2 eps_t)
  plateau cap  D_pl = (sqrt(pi)/2) v_d^2 R / (iota v)  ;  D = (D_1/nu S) D_pl / (D_1/nu S + D_pl)
  axisymmetric-like floor  + c_pl D_pl nu*/(nu* + eps_t^1.5) (1 + nu*);  c_pl is set in w7x.py so that the published
  W7-X power balance is reproduced (Bozhenkov 2020: neoclassical 40-50% of the ECRH power after pellets)
Thermal coefficients D_j = (2/sqrt(pi)) int sqrt(x) e^-x x^(j-1) D(x) dx,  x = K/T.
Fluxes (Maassberg et al.): Gamma = -n (D1 A1 + D2 A2), Q = -n T (D2 A1 + D3 A2),
  A1 = n'/n - Z e E_r / T - 1.5 T'/T,  A2 = T'/T.
The 1/nu scaling D ~ eps_eff^1.5 v_d^2/nu is in Beidler et al., Nature 596 (2021) 221 [X].
"""
import numpy as np
from scipy.special import roots_genlaguerre, erf
from physics import E, ME, MP, EPS0, chandra_G

XK, WK = roots_genlaguerre(32, 0.5)
WK = WK * 2 / np.sqrt(np.pi)


class NeoParams:
    """table: optional dkes.D11Table; when given, the monoenergetic coefficient is
    D11 = (v/2) (m v/(e B))^2 D11*(r, nu/v, E_r/(v B)) from the published DKES database and eps_eff,
    eps_t, c_sqrt, iota are not used."""
    def __init__(self, R, a, B, A_i, iota_of_r, eps_t=0.05, c_sqrt=1.0, table=None, c_pl=0.0):
        self.R, self.a, self.B, self.A_i, self.iota_of_r = R, a, B, A_i, iota_of_r
        self.eps_t, self.c_sqrt, self.table, self.c_pl = eps_t, c_sqrt, table, c_pl


def _nuD(species, x, n, T, coll0, A, lnL=17.0):
    """Pitch-angle scattering frequency (1/s) at x = K/T. coll0 = sum over field ions n_j Z_j^2 / n
    for electrons (Zeff-like), or sum over impurities n_z Z_z^2 / n_i for fuel ions (impurities treated as
    infinitely heavy); like-particle collisions use erf - G."""
    m = ME if species == "e" else MP * A
    vth = np.sqrt(2 * T * 1e3 * E / m)
    nuhat = n * E ** 4 * lnL / (4 * np.pi * EPS0 ** 2 * m ** 2 * vth ** 3)
    u = np.sqrt(x)
    return nuhat * ((erf(u) - chandra_G(u)) + coll0) / u ** 3


def coefficients(species, Er, r, n, T, coll0, p: NeoParams, eps_eff):
    """Thermal coefficients D1, D2, D3 (m^2/s). Er may have shape (G, M) or (M,); r, n, T, coll0,
    eps_eff shape (M,). Returns arrays with the shape of Er."""
    Er = np.asarray(Er, float)
    m = ME if species == "e" else MP * p.A_i
    x = XK.reshape((-1,) + (1,) * Er.ndim)
    w = WK.reshape((-1,) + (1,) * Er.ndim)
    nuD = _nuD(species, x, n, T, coll0, p.A_i)
    K = x * T * 1e3 * E
    v = np.sqrt(2 * K / m)
    if p.table is not None:
        Dm = 0.5 * v * (m * v / (E * p.B)) ** 2 * p.table(r, nuD / v, Er / (v * p.B))
        return np.sum(w * Dm, axis=0), np.sum(w * x * Dm, axis=0), np.sum(w * x * x * Dm, axis=0)
    vd = K / (E * p.B * p.R)
    D1nu = 4 / (9 * np.pi) * (2 * eps_eff) ** 1.5 * vd ** 2 / nuD
    OmE = np.abs(Er) / (np.maximum(r, 1e-3) * p.B)
    nu_eff = nuD / (2 * p.eps_t)
    S = 1.0 / (1.0 + p.c_sqrt * (OmE / nu_eff) ** 1.5)
    Dpl = np.sqrt(np.pi) / 2 * vd ** 2 * p.R / (p.iota_of_r(r) * v)
    Dm = (D1nu * S) * Dpl / (D1nu * S + Dpl)
    nus = nuD * p.R / (p.iota_of_r(r) * v)                      # banana-plateau-PS floor, not reduced by E_r
    Dm = Dm + p.c_pl * Dpl * nus / (nus + p.eps_t ** 1.5) * (1 + nus)
    return np.sum(w * Dm, axis=0), np.sum(w * x * Dm, axis=0), np.sum(w * x * x * Dm, axis=0)


def fluxes(species, Er, r, n, T, dlnn, dlnT, coll0, p, eps_eff):
    Z = -1.0 if species == "e" else 1.0
    D1, D2, D3 = coefficients(species, Er, r, n, T, coll0, p, eps_eff)
    A1 = dlnn - Z * Er / (T * 1e3) - 1.5 * dlnT
    A2 = dlnT
    G = -n * (D1 * A1 + D2 * A2)
    Q = -n * T * 1e3 * E * (D2 * A1 + D3 * A2)
    return G, Q, (D1, D2, D3)


ER_GRID = np.concatenate([-np.logspace(5.5, 2, 45), [0.0], np.logspace(2, 5.5, 45)])


def ambipolar(r, ne, Te, ni, Ti, dlnne, dlnTe, dlnni, dlnTi, coll_e, coll_i, p, eps_eff, prefer="ion"):
    """Ambipolar E_r (V/m) at every point (arrays of shape (M,)). Returns (Er, n_roots, Er_ion, Er_elec).
    Roots are bracketed on a fixed grid and refined by vectorized bisection; with three roots the ion
    root (most negative) is taken unless prefer='electron'; prefer='maxwell' takes the root with the lower
    generalized heat production, i.e. the electron root where int_ion^el (Gamma_i - Gamma_e) dE_r < 0."""
    G = ER_GRID[:, None] * np.ones_like(r)[None, :]
    def f(Er):
        Ge, _, _ = fluxes("e", Er, r, ne, Te, dlnne, dlnTe, coll_e, p, eps_eff)
        Gi, _, _ = fluxes("i", Er, r, ni, Ti, dlnni, dlnTi, coll_i, p, eps_eff)
        return (Gi - Ge) / ne
    F = f(G)
    sgn = np.sign(F)
    change = sgn[:-1] != sgn[1:]
    nroots = change.sum(axis=0)
    M = r.size
    idx_ion = np.where(change.any(axis=0), np.argmax(change, axis=0), 0)
    idx_el = np.where(change.any(axis=0), change.shape[0] - 1 - np.argmax(change[::-1], axis=0), 0)
    def refine(idx):
        a_ = ER_GRID[idx].copy(); b_ = ER_GRID[idx + 1].copy()
        fa = F[idx, np.arange(M)]
        for _ in range(22):
            mid = 0.5 * (a_ + b_)
            fm = f(mid)
            same = np.sign(fm) == np.sign(fa)
            a_ = np.where(same, mid, a_); fa = np.where(same, fm, fa); b_ = np.where(same, b_, mid)
        return 0.5 * (a_ + b_)
    Er_ion, Er_el = refine(idx_ion), refine(idx_el)
    none = nroots == 0
    edge_val = np.where(F[0] < 0, ER_GRID[0], ER_GRID[-1])
    Er_ion = np.where(none, edge_val, Er_ion); Er_el = np.where(none, edge_val, Er_el)
    if prefer == "maxwell":
        mid = 0.5 * (ER_GRID[1:] + ER_GRID[:-1])[:, None]
        seg = 0.5 * (F[1:] + F[:-1]) * np.diff(ER_GRID)[:, None]
        area = np.sum(np.where((mid > Er_ion) & (mid < Er_el), seg, 0.0), axis=0)
        Er = np.where((nroots >= 3) & (area < 0), Er_el, Er_ion)
    else:
        Er = Er_ion if prefer == "ion" else Er_el
    return Er, nroots, Er_ion, Er_el
