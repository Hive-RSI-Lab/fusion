"""Working-fluid properties for the W7 deep simulation.

CO2: CoolProp HEOS (Span and Wagner 1996, J. Phys. Chem. Ref. Data 25, 1509; transport by
Laesecke and Muzny 2017 / Huber et al. 2016 as shipped in CoolProp 8).  The refuter used CoolProp's
BICUBIC&HEOS tables; those are off by 11 kJ/kg at the main-compressor inlet (305 K, 7.7 MPa), so
every state here is HEOS.  Speed comes from 1-D tables built at one exact pressure (PTable): HEOS is
called on a T grid at that pressure, then T(h), h(s) etc. are linear interpolations on the grid.
validate.py checks the tables against direct HEOS calls.

FLiBe (2LiF-BeF2): Romatoski and Hu, Ann. Nucl. Energy 109 (2017) 635, recommended correlations
  rho = 2413 - 0.488 T kg/m3 (Janz), cp = 2386 J/kg/K, k = 1.1 W/m/K, mu = 1.16e-4 exp(3755/T) Pa s
  (Cantor), liquidus 732 K (459 C)                                                   [measured]
  heat of fusion 4.4e5 J/kg, solid k 1.0 W/m/K, solid rho 2200 kg/m3, solid cp 2386  [extrapolated]
  (the freezing ONSET criterion, wall < 732 K, does not depend on these; only frozen-layer speed does)
"""
import numpy as np
import CoolProp.CoolProp as CP

_H = CP.AbstractState("HEOS", "CO2")
T_CRIT, P_CRIT = 304.1282, 7.3773e6

# FLiBe
T_FREEZE = 732.0
CP_SALT = 2386.0
K_SALT = 1.1
L_FUSION = 4.4e5
K_SOLID = 1.0
RHO_SOLID = 2200.0


def rho_salt(T):
    return 2413.0 - 0.488 * T


def mu_salt(T):
    return 1.16e-4 * np.exp(3755.0 / T)


def state(T, P):
    """HEOS state at (T, P): h, s, rho, cp."""
    _H.update(CP.PT_INPUTS, P, T)
    return _H.hmass(), _H.smass(), _H.rhomass(), _H.cpmass()


def transport(T, P):
    _H.update(CP.PT_INPUTS, P, T)
    return _H.viscosity(), _H.conductivity()


def _tgrid(Tlo, Thi):
    Tlo = max(Tlo, T_CRIT + 0.3)
    a = np.arange(Tlo, min(Thi, 420.0), 0.2)
    b = np.arange(max(Tlo, 420.0), Thi + 2.0, 1.5)
    return np.unique(np.concatenate([a, b, [Thi + 2.0]]))


class PTable:
    """All CO2 states at one fixed pressure P on a T grid (HEOS), with linear inverse lookups."""
    _cache = {}

    def __new__(cls, P, Tlo=305.0, Thi=1000.0):
        key = (round(float(P), 3), round(Tlo, 1), round(Thi, 1))
        if key in cls._cache:
            return cls._cache[key]
        self = super().__new__(cls)
        self.P = float(P)
        T = _tgrid(Tlo, Thi)
        hs = np.empty((T.size, 4))
        for i, t in enumerate(T):
            hs[i] = state(t, self.P)
        self.T, self.h, self.s, self.rho, self.cp = T, hs[:, 0], hs[:, 1], hs[:, 2], hs[:, 3]
        if len(cls._cache) > 4000:
            cls._cache.clear()
        cls._cache[key] = self
        return self

    def T_h(self, h):
        return np.interp(h, self.h, self.T)

    def h_T(self, T):
        return np.interp(T, self.T, self.h)

    def h_s(self, s):
        return np.interp(s, self.s, self.h)

    def rho_h(self, h):
        return np.interp(h, self.h, self.rho)

    def s_h(self, h):
        return np.interp(h, self.h, self.s)


class HeaterTable:
    """2-D (P, T) table of CO2 properties for the 200-cell heater model (600-1000 K, 4-26 MPa)."""

    def __init__(self, Tlo=560.0, Thi=1000.0, Plo=4e6, Phi=26e6, nT=221, nP=45):
        self.T = np.linspace(Tlo, Thi, nT)
        self.P = np.linspace(Plo, Phi, nP)
        shp = (nP, nT)
        self.h, self.rho, self.cp, self.mu, self.k = (np.empty(shp) for _ in range(5))
        for i, p in enumerate(self.P):
            for j, t in enumerate(self.T):
                _H.update(CP.PT_INPUTS, p, t)
                self.h[i, j], self.rho[i, j], self.cp[i, j] = _H.hmass(), _H.rhomass(), _H.cpmass()
                self.mu[i, j], self.k[i, j] = _H.viscosity(), _H.conductivity()

    def at(self, P):
        """1-D slice at pressure P (linear in P between grid columns)."""
        f = (P - self.P[0]) / (self.P[1] - self.P[0])
        i = int(np.clip(np.floor(f), 0, self.P.size - 2)); w = f - i
        return {n: (1 - w) * getattr(self, n)[i] + w * getattr(self, n)[i + 1]
                for n in ("h", "rho", "cp", "mu", "k")} | {"T": self.T}
