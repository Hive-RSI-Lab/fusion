"""Deep simulation (W6 r1), part B: 2-D porous-medium thermal-hydraulics of one hot bed module.

Plane 2-D finite-volume model of a slice through one bed module: x = depth (radial, the helium flow
direction, 0 at the inlet plenum behind the first wall, L = 0.30 m at the outlet collector), y = toroidal
half-width, from the module side wall that faces a port slot (y = 0) to the module mid-plane (y = H,
symmetry).  Same physics applies to the module's poloidal ends at the divertor and ICRF edges.

  Momentum:  Ergun (1952) Darcy-Forchheimer  -grad p = (A mu + B rho |u_p|) u_p,
             A = 150 (1-e)^2/(e^3 d^2), B = 1.75 (1-e)/(e^3 d)   [Ergun, Chem. Eng. Prog. 48 (1952) 89]
             u_p = superficial velocity in the pebble zone = G / (rho f_flow)  (plates and canisters take
             1 - f_flow of the cross-section)
  Mass:      div(rho u) = 0  -> pressure equation, Picard on the Forchheimer term and on mu(T), rho(T)
  Energy:    div(cp G T) - div(k_eff grad T) = q'''(x)   (local thermal equilibrium, upwind convection)
  k_eff:     Zehner-Schluender (1970) stagnant bed conductivity [Chem. Ing. Tech. 42 (1970) 933], with
             radiation added to the gas conductivity as k_r = 4 sigma T^3 d (2/e_r - 1)^-1 (e_r 0.6)
             [extrapolated], plus transverse thermal dispersion Pe_p k_f / 8 (Yagi-Kunii / Bauer form, VDI
             Heat Atlas sec. M7) [extrapolated]; steel plates and SiC canisters added in parallel or in series.
  Wall:      side wall to a coolant at T_c through 1/U = 1/h_w + R_ins + t_w/k_w + 1/h_c, h_w from
             Martin & Nilles (1993) [Chem. Ing. Tech. 65, 1468] Nu_w = (1.3 + 5 d/D) k_eff/k_f + 0.19 Re^0.75 Pr^(1/3).
  Pebbles:   centre temperature = local T + film q_p d/(6 h_p) + intra-pebble q_p d^2/(24 k_s), h_p from
             Wakao & Kaguei (1982) Nu = 2 + 1.1 Re^0.6 Pr^(1/3).
  Helium:    KTA 3102.1 (1978) correlations: rho = 48.14 p/T (1 + 0.4446 p/T^1.2)^-1 (p in bar),
             cp 5195, mu = 3.674e-7 T^0.7, k = 2.682e-3 (1 + 1.123e-3 p) T^(0.71 (1 - 2e-4 p)) [measured fits].

Validation (`th2d.py --check`): (1) pure conduction slab with uniform source vs the parabola; (2)
isothermal flow vs the Ergun formula; (3) plug flow past a cold wall (axial conduction off, constant
properties) vs the erf solution and its wall heat q = 2 dT sqrt(k G cp L / pi); (4) heated bed with
adiabatic walls: outlet mixed temperature vs the energy balance.

Heat input: the 3-D OpenMC bed-layer heating of torus3d.py (results/torus3d_hot.json), divided by the
layer volumes (geom3d.py), scaled to ARC's 525 MW like the ledger (x 1.2 / M_ref,3D).
Run: .envs/sys/bin/python research/invent/w6-hot-beryllide-multiplier/deep/th2d.py [--check]
"""
import json
import math
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

SIGMA = 5.670e-8
P_BAR = 80.0
CP = 5195.0


def he(T, p_bar=P_BAR):
    rho = 48.14 * p_bar / T / (1 + 0.4446 * p_bar / T ** 1.2)
    mu = 3.674e-7 * T ** 0.7
    k = 2.682e-3 * (1 + 1.123e-3 * p_bar) * T ** (0.71 * (1 - 2e-4 * p_bar))
    return rho, mu, k


def zs_ratio(eps, lam):
    """Zehner-Schluender k_bed/k_f for spheres, lam = k_s/k_f."""
    B = 1.25 * ((1 - eps) / eps) ** (10.0 / 9.0)
    li = 1.0 / lam
    s = math.sqrt(1 - eps)
    term = ((1 - li) * B / (1 - li * B) ** 2 * math.log(1 / (li * B)) - (B + 1) / 2 - (B - 1) / (1 - li * B))
    return 1 - s + 2 * s / (1 - li * B) * term


# ------------------------------------------------------------------------------------------ solver
class Bed:
    """Parameters of the bed slice; defaults are the eng_br05 module."""

    def __init__(self, **kw):
        self.L = 0.30            # bed depth [m] (proposer / refuter)
        self.H = 0.735           # half-width: 18 slot sectors at R 4.5 m, (2 pi 4.5/18 - 0.10)/2 [invented]
        self.d = 1.0e-3          # pebble diameter [m] (model.py D_PEB) [measured]
        self.eps = 0.40          # void in the pebble zone: 0.525 solid / 0.88 zone [refuter's fractions, invented]
        self.f_flow = 0.88       # cross-section open to pebbles (8 % plates, 4 % SiC canisters) [invented]
        self.f_pl = 0.08         # steel plate fraction
        self.k_pl = 28.0         # plate (EUROFER/ODS-class) conductivity [W/m K] [extrapolated]
        self.f_sic = 0.04
        self.k_sic = 10.0        # irradiated SiC/SiC [W/m K] [extrapolated]
        self.plates = "parallel"  # plates in the x-y plane ("parallel") or normal to y ("series")
        self.k_peb = 15.0        # Be12Ti pebble conductivity at 900-1300 K [W/m K] [extrapolated]
        self.e_rad = 0.6         # pebble emissivity [extrapolated]
        self.T_in, self.T_c = 810.0, 900.0
        self.R_wall = 0.005 / 25.0 + 1 / 2000.0   # 5 mm wall + FLiBe film 2000 W/m2K [invented]
        self.R_ins = 0.0         # side-wall insulation resistance [m2 K/W]
        self.nx, self.ny = 60, 70
        self.y_first = 4e-4      # first cell width at the wall [m]
        self.const = None        # (rho, mu, k_eff, kx_factor) constant-property override (validation)
        self.walls = "cold"      # "cold" (y=0 to T_c), "adiabatic"
        self.x_bc = "flow"       # "flow" (inlet Dirichlet T_in) or "adiabatic" (conduction checks)
        self.axial = True        # axial conduction on/off (off for the erf check)
        self.__dict__.update(kw)

    def grid(self):
        dx = np.full(self.nx, self.L / self.nx)
        # geometric stretch in y from the wall
        n, H, h0 = self.ny, self.H, self.y_first
        lo, hi = 1.0 + 1e-9, 2.0
        for _ in range(200):
            r = 0.5 * (lo + hi)
            s = h0 * (r ** n - 1) / (r - 1)
            lo, hi = (r, hi) if s < H else (lo, r)
        dy = h0 * r ** np.arange(n)
        dy *= H / dy.sum()
        return dx, dy

    def keff(self, T, G):
        """Effective conductivity (kx, ky) [W/m K] of the homogenised bed at T [K], mass flux G [kg/m2 s]."""
        if self.const is not None:
            k = np.full_like(T, self.const[2])
            return k * self.const[3], k
        rho, mu, kf = he(T)
        kr = 4 * SIGMA * T ** 3 * self.d / (2 / self.e_rad - 1)
        kg = kf + kr
        zs = np.array([zs_ratio(self.eps, self.k_peb / g) for g in np.ravel(kg)]).reshape(T.shape) * kg
        Re = np.abs(G) / self.f_flow * self.d / mu
        Pe = Re * mu * CP / kf
        kpeb = zs + Pe * kf / 8.0                     # transverse dispersion
        kax = zs + Pe * kf / 2.0                      # axial dispersion (Pe/2) [extrapolated]
        par = self.f_pl * self.k_pl + self.f_sic * self.k_sic
        kx = self.f_flow * kax + par
        if self.plates == "parallel":
            ky = self.f_flow * kpeb + par
        else:
            ky = 1.0 / (self.f_flow / kpeb + self.f_pl / self.k_pl + self.f_sic / self.k_sic)
        if not self.axial:
            kx = kx * 0.0
        return kx, ky

    def props(self, T):
        if self.const is not None:
            return np.full_like(T, self.const[0]), np.full_like(T, self.const[1])
        rho, mu, _ = he(T)
        return rho, mu

    def wall_U(self, T, G, k_y, dy0):
        """Conductance [W/m2 K] from the first cell centre to the coolant."""
        if self.walls != "cold":
            return 0.0
        if self.const is not None:
            return 1.0 / (0.5 * dy0 / k_y + self.R_wall + self.R_ins)
        rho, mu, kf = he(T)
        Re = abs(G) / self.f_flow * self.d / mu
        Pr = mu * CP / kf
        kst = zs_ratio(self.eps, self.k_peb / kf)
        nuw = (1.3 + 5 * self.d / (2 * self.H)) * kst + 0.19 * Re ** 0.75 * Pr ** (1 / 3)
        hw = nuw * kf / self.d
        return 1.0 / (0.5 * dy0 / k_y + 1 / hw + self.R_wall + self.R_ins)


def solve(bed, q_of_x, m_target=None, dp=None, T_out_target=None, iters=60, verbose=False):
    """Steady solution. q_of_x: array (nx,) of volumetric heat [W/m3] per x cell (uniform in y).
    Either dp [Pa] fixed, or m_target [kg/s per m of module length] (half module), or T_out_target
    (mixed outlet temperature; the mass flow is adjusted).  Returns a dict of fields and integrals."""
    dx, dy = bed.grid()
    nx, ny = bed.nx, bed.ny
    xc = np.cumsum(dx) - dx / 2
    yc = np.cumsum(dy) - dy / 2
    N = nx * ny
    idx = np.arange(N).reshape(nx, ny)
    V = np.outer(dx, dy)
    q = np.repeat(np.asarray(q_of_x, float)[:, None], ny, axis=1)
    Qtot = float((q * V).sum())
    T = np.full((nx, ny), bed.T_in if bed.x_bc == "flow" else bed.T_c, float)
    G = np.zeros((nx, ny))
    dp_cur = 1000.0 if dp is None else dp
    mflow = 0.0
    m_old = -1.0
    hist = []
    e, d = bed.eps, bed.d
    A = 150 * (1 - e) ** 2 / (e ** 3 * d ** 2)
    B = 1.75 * (1 - e) / (e ** 3 * d)
    up = None
    for it in range(iters):
        rho, mu = bed.props(T)
        if up is None:     # 1-D Ergun estimate from the applied dp
            g = dp_cur / bed.L
            up = (-A * mu + np.sqrt((A * mu) ** 2 + 4 * B * rho * g)) / (2 * B * rho)
        else:              # geometric relaxation of the Forchheimer Picard step
            up = np.sqrt(up * np.maximum(np.abs(G) / (rho * bed.f_flow), 1e-12))
        # superficial (whole-section) mass flux G = rho f_flow u_p = -rho f_flow K grad p
        cK = rho * bed.f_flow / (A * mu + B * rho * up)
        if bed.x_bc == "flow" and (dp_cur != 0.0):
            # pressure equation
            rows, cols, vals = [], [], []
            b = np.zeros(N)
            diag = np.zeros(N)
            for i in range(nx):
                for j in range(ny):
                    n = idx[i, j]
                    # x faces
                    if i < nx - 1:
                        cf = 2 / (1 / cK[i, j] + 1 / cK[i + 1, j]) * dy[j] / (0.5 * (dx[i] + dx[i + 1]))
                        diag[n] += cf
                        rows.append(n); cols.append(idx[i + 1, j]); vals.append(-cf)
                    else:
                        cf = cK[i, j] * dy[j] / (0.5 * dx[i])
                        diag[n] += cf                       # p = 0 at outlet face
                    if i > 0:
                        cf = 2 / (1 / cK[i, j] + 1 / cK[i - 1, j]) * dy[j] / (0.5 * (dx[i] + dx[i - 1]))
                        diag[n] += cf
                        rows.append(n); cols.append(idx[i - 1, j]); vals.append(-cf)
                    else:
                        cf = cK[i, j] * dy[j] / (0.5 * dx[i])
                        diag[n] += cf
                        b[n] += cf * dp_cur
                    for jj in (j - 1, j + 1):
                        if 0 <= jj < ny:
                            cf = 2 / (1 / cK[i, j] + 1 / cK[i, jj]) * dx[i] / (0.5 * (dy[j] + dy[jj]))
                            diag[n] += cf
                            rows.append(n); cols.append(idx[i, jj]); vals.append(-cf)
            Mp = sp.csr_matrix((vals + list(diag), (rows + list(range(N)), cols + list(range(N)))), shape=(N, N))
            p = spl.spsolve(Mp, b).reshape(nx, ny)
            # face mass flows [kg/s per m]: x faces (nx+1, ny), y faces (nx, ny+1)
            Fx = np.zeros((nx + 1, ny))
            Fy = np.zeros((nx, ny + 1))
            for i in range(nx + 1):
                if i == 0:
                    Fx[i] = cK[0] * dy * (dp_cur - p[0]) / (0.5 * dx[0])
                elif i == nx:
                    Fx[i] = cK[-1] * dy * (p[-1] - 0.0) / (0.5 * dx[-1])
                else:
                    cf = 2 / (1 / cK[i - 1] + 1 / cK[i]) * dy / (0.5 * (dx[i - 1] + dx[i]))
                    Fx[i] = cf * (p[i - 1] - p[i])
            for j in range(1, ny):
                cf = 2 / (1 / cK[:, j - 1] + 1 / cK[:, j]) * dx / (0.5 * (dy[j - 1] + dy[j]))
                Fy[:, j] = cf * (p[:, j - 1] - p[:, j])
            G = 0.5 * (Fx[:-1] + Fx[1:]) / dy[None, :]
            mflow = float(Fx[-1].sum())
        else:
            p = np.zeros((nx, ny))
            Fx = np.zeros((nx + 1, ny))
            Fy = np.zeros((nx, ny + 1))
            G = np.zeros((nx, ny))
            mflow = 0.0
        # energy equation
        kx, ky = bed.keff(T, G)
        rows, cols, vals = [], [], []
        b = (q * V).ravel().copy()
        diag = np.zeros(N)
        Uw = np.array([bed.wall_U(T[i, 0], G[i, 0], ky[i, 0], dy[0]) for i in range(nx)])
        for i in range(nx):
            for j in range(ny):
                n = idx[i, j]
                # x direction: diffusion + upwind convection (flow in +x)
                for ii, sgn in ((i - 1, -1), (i + 1, +1)):
                    face = i if sgn < 0 else i + 1
                    F = CP * Fx[face, j]
                    if 0 <= ii < nx:
                        kf = 2 / (1 / max(kx[i, j], 1e-30) + 1 / max(kx[ii, j], 1e-30)) if bed.axial else 0.0
                        D = kf * dy[j] / (0.5 * (dx[i] + dx[ii]))
                        a = D + (max(F, 0.0) if sgn < 0 else max(-F, 0.0))
                        diag[n] += D + (max(-F, 0.0) if sgn < 0 else max(F, 0.0))
                        rows.append(n); cols.append(idx[ii, j]); vals.append(-a)
                    else:
                        if sgn < 0 and bed.x_bc == "flow":         # inlet face: Danckwerts, convective only
                            D = 0.0
                            diag[n] += D + max(-F, 0.0)
                            b[n] += (D + max(F, 0.0)) * bed.T_in
                        elif sgn > 0 and bed.x_bc == "flow":       # outlet: outflow, no diffusion
                            diag[n] += max(F, 0.0)
                # y direction
                for jj, sgn in ((j - 1, -1), (j + 1, +1)):
                    face = j if sgn < 0 else j + 1
                    F = CP * Fy[i, face]
                    if 0 <= jj < ny:
                        kf = 2 / (1 / ky[i, j] + 1 / ky[i, jj])
                        D = kf * dx[i] / (0.5 * (dy[j] + dy[jj]))
                        a = D + (max(F, 0.0) if sgn < 0 else max(-F, 0.0))
                        diag[n] += D + (max(-F, 0.0) if sgn < 0 else max(F, 0.0))
                        rows.append(n); cols.append(idx[i, jj]); vals.append(-a)
                    elif sgn < 0:                                   # side wall y = 0
                        diag[n] += Uw[i] * dx[i]
                        b[n] += Uw[i] * dx[i] * bed.T_c
        Me = sp.csr_matrix((vals + list(diag), (rows + list(range(N)), cols + list(range(N)))), shape=(N, N))
        Tn = spl.spsolve(Me, b).reshape(nx, ny)
        dT = float(np.max(np.abs(Tn - T)))
        T = Tn if it < 3 else 0.5 * T + 0.5 * Tn
        Qwall = float((Uw * dx * (T[:, 0] - bed.T_c)).sum())
        if mflow > 0:
            Tmix = float((Fx[-1] * T[-1]).sum() / mflow)
        else:
            Tmix = float("nan")
        # flow control
        if dp is None and bed.x_bc == "flow":
            if T_out_target is not None:
                m_t = (Qtot - Qwall) / (CP * (T_out_target - bed.T_in))
            else:
                m_t = m_target
            if mflow > 0:
                dp_cur *= (m_t / mflow) ** 0.9
        hist.append((dT, mflow, dp_cur, Tmix))
        if verbose:
            print(it, dT, mflow, dp_cur, Tmix, Qwall / max(Qtot, 1e-30))
        dm = abs(mflow - m_old) / max(abs(mflow), 1e-30)
        m_old = mflow
        ok_m = True
        if dp is None and bed.x_bc == "flow":
            ok_m = abs(mflow / m_t - 1) < 1e-5
        if it > 8 and dT < 1e-3 and dm < 1e-6 and ok_m:
            break
    rho, mu = bed.props(T)
    return dict(T=T, p=p, G=G, xc=xc, yc=yc, dx=dx, dy=dy, Qtot=Qtot, Qwall=Qwall, mflow=mflow,
                dp=dp_cur, Tmix=Tmix, iters=it + 1, hist=hist, kx=bed.keff(T, G)[0], ky=bed.keff(T, G)[1])


# -------------------------------------------------------------------------------------- validation
def check():
    from math import erf, pi, sqrt
    out = {}
    # (1) conduction: uniform q, wall at T_c, symmetry at y = H, x boundaries adiabatic, constant k
    b = Bed(const=(1.0, 1e-5, 2.0, 1.0), x_bc="adiabatic", R_wall=0.0, nx=6, ny=80, H=0.2, y_first=2e-4)
    b.R_ins = 0.0
    q0 = 1.0e6
    r = solve(b, np.full(b.nx, q0), iters=4)
    Tmax_an = b.T_c + q0 * b.H ** 2 / (2 * 2.0)
    y = r["yc"]
    an = b.T_c + q0 / (2 * 2.0) * (2 * b.H * y - y ** 2)
    err = float(np.max(np.abs(r["T"][3] - an)))
    out["conduction"] = dict(Tmax=float(r["T"][3].max()), Tmax_an=Tmax_an, max_err_K=err,
                             rel_err_of_rise=err / (Tmax_an - b.T_c),
                             wall_heat_frac=r["Qwall"] / r["Qtot"])
    # (2) Ergun: isothermal, uniform, fixed dp -> mass flux vs Ergun formula
    b = Bed(walls="adiabatic", const=None, nx=30, ny=10, T_in=1000.0)
    r = solve(b, np.zeros(b.nx), dp=5000.0, iters=40)
    G = r["mflow"] / b.H
    rho, mu, _ = he(1000.0)
    u = G / (rho * b.f_flow)
    e, d = b.eps, b.d
    dp_an = (150 * mu * (1 - e) ** 2 * u / (e ** 3 * d ** 2) + 1.75 * rho * (1 - e) * u ** 2 / (e ** 3 * d)) * b.L
    out["ergun"] = dict(dp_set=5000.0, dp_ergun_at_solved_flow=dp_an, rel_err=dp_an / 5000.0 - 1, G=G)
    # (3) plug flow past a cold wall, no axial conduction, constant properties: erf profile
    kc, G0 = 3.0, 1.0
    b = Bed(const=(5.0, 4e-5, kc, 0.0), axial=False, R_wall=0.0, T_in=1.0, T_c=0.0, nx=200, ny=120,
            H=0.15, y_first=5e-5)
    # set dp to give G0: Darcy-Forchheimer with constants
    e, d = b.eps, b.d
    up = G0 / (5.0 * b.f_flow)
    dpL = 150 * 4e-5 * (1 - e) ** 2 * up / (e ** 3 * d ** 2) + 1.75 * 5.0 * (1 - e) * up ** 2 / (e ** 3 * d)

    class _B(Bed):
        def wall_U(self, T, G, k_y, dy0):
            return 1.0 / (0.5 * dy0 / k_y)
    b.__class__ = _B
    r = solve(b, np.zeros(b.nx), dp=dpL * b.L, iters=6)
    Gs = r["mflow"] / b.H
    x = r["xc"][-1]
    an = np.array([erf(yy / (2 * sqrt(kc * x / (Gs * CP)))) for yy in r["yc"]])
    err = float(np.max(np.abs(r["T"][-1] - an)))
    Qw_an = 2 * 1.0 * sqrt(kc * Gs * CP * b.L / pi)
    out["erf_wall"] = dict(G=Gs, max_profile_err=err, Qwall=r["Qwall"], Qwall_an=Qw_an,
                           rel_err=r["Qwall"] / Qw_an - 1)
    # (4) heated bed, adiabatic walls, real properties: energy balance
    b = Bed(walls="adiabatic", nx=40, ny=20, T_in=810.0)
    qx = np.linspace(9e6, 3e6, b.nx)
    r = solve(b, qx, T_out_target=1250.0, iters=80)
    Tbal = b.T_in + r["Qtot"] / (r["mflow"] * CP)
    out["energy_balance"] = dict(Tmix=r["Tmix"], T_balance=Tbal, err_K=r["Tmix"] - Tbal, dp_Pa=r["dp"])
    ok = (out["conduction"]["rel_err_of_rise"] < 1e-3 and abs(out["conduction"]["wall_heat_frac"] - 1) < 1e-6 and abs(out["ergun"]["rel_err"]) < 0.01
          and out["erf_wall"]["max_profile_err"] < 0.02 and abs(out["erf_wall"]["rel_err"]) < 0.03
          and abs(out["energy_balance"]["err_K"]) < 0.5)
    out["PASS"] = bool(ok)
    return out


# ------------------------------------------------------------------------------------------ the bed
S_RATE = 525e6 / (17.59 * 1.602176634e-13)      # D-T neutrons per second at 525 MW
MEV = 1.602176634e-13
Q_LI6 = 4.783                                    # MeV, Li-6(n,t)alpha, deposited inside the pebble
# solid volume fractions of the eng_br05 bed (refute_neutronics.bed_eng(0.64, 0.05)) and densities
VF = dict(be12ti=0.82 * 0.64 * 0.95, li4sio4=0.82 * 0.64 * 0.05, sic=0.04, steel=0.08)
RHO = dict(be12ti=2.26, li4sio4=2.40, sic=2.7, steel=7.8)    # g/cc, as in the OpenMC materials


def bed_inputs(path, scale):
    """Per-layer heat [W/m3] (bed average) and per-pebble-type heat densities, poloidal peaking."""
    import geom3d
    d = json.load(open(path))
    info = d["info"]
    names = [f"bed{k}" for k in range(6)]
    vol = geom3d.cell_volumes(info, names + ["pwall"])          # cm3
    zrows = np.array(info["mesh"]["z"])
    stk = [l[0] for l in info["stacks"]["OUT"]]
    vz = sum(geom3d.layer_volume(info, "OUT", stk.index(n), True, zrows=zrows) for n in names)
    Hz = np.array(d["map_heating_MeV"]).sum(axis=1)
    qz = Hz / vz
    qz_mean = Hz.sum() / vz.sum()
    peak = float(qz.max() / qz_mean)
    mass = {k: VF[k] * RHO[k] for k in VF}
    mtot = sum(mass.values())
    lay = []
    for n in names:
        H = d["cells"][n]["heating"][0]
        nt = d["bed_li6_nt"][n][0]
        V = vol[n] * 1e-6
        w = scale * S_RATE * MEV / V                               # W/m3 per MeV/source-n
        rest = H - nt * Q_LI6
        q_bed = H * w
        q_br = (nt * Q_LI6 + rest * mass["li4sio4"] / mtot) * w / VF["li4sio4"]
        q_be = rest * mass["be12ti"] / mtot * w / VF["be12ti"]
        lay.append(dict(name=n, H_MeV=H, nt=nt, V_m3=V, q_bed=q_bed, q_li4sio4=q_br, q_be12ti=q_be))
    pw = d["cells"]["pwall"]["heating"][0] * scale * S_RATE * MEV / (vol["pwall"] * 1e-6)
    area_front = vol["bed0"] * 1e-6 / 0.05
    return dict(layers=lay, peak=peak, qz_rel=(qz / qz_mean).tolist(), q_pwall=pw, area_front=area_front,
                V_bed=sum(l["V_m3"] for l in lay), P_bed_MW=sum(l["q_bed"] * l["V_m3"] for l in lay) / 1e6)


def pebble_peaks(r, bed, lay, peak, d_br=1.0e-3, k_br=1.5, k_be=15.0):
    """Peak centre temperature per pebble type over the module [K]."""
    T, G = r["T"], r["G"]
    nx = bed.nx
    zl = np.minimum((r["xc"] / 0.05).astype(int), 5)
    rho, mu, kf = he(T)
    Re = np.abs(G) / bed.f_flow * bed.d / mu
    Pr = mu * CP / kf
    out = {}
    for typ, dd, ks in (("be12ti", bed.d, k_be), ("li4sio4", d_br, k_br)):
        qp = np.broadcast_to(np.array([lay[z]["q_" + typ] for z in zl])[:, None] * peak, T.shape)
        Re_t = np.abs(G) / bed.f_flow * dd / mu
        hp = (2 + 1.1 * Re_t ** 0.6 * Pr ** (1 / 3)) * kf / dd
        Tc = T + qp * dd / (6 * hp) + qp * dd ** 2 / (24 * ks)
        i, j = np.unravel_index(np.argmax(Tc), Tc.shape)
        out[typ] = dict(T_peak=float(Tc.max()), at_x=float(r["xc"][i]), at_y=float(r["yc"][j]),
                        dT_film=float((qp * dd / (6 * hp))[i, j]), dT_intra=float((qp * dd ** 2 / (24 * ks))[i, j]),
                        T_local=float(T[i, j]))
        # depth from which this pebble type exceeds 1190 K (for Li4SiO4 placement)
        hot = np.where((Tc > 1190.0).any(axis=1))[0]
        out[typ]["x_above_1190"] = float(r["xc"][hot[0]]) if len(hot) else None
    return out


def back_wall(T_gas, q_pw, t_ins, k_ins=0.45, t_w=0.02, k_w=28.0, h_g=1000.0, h_f=2000.0, T_f=900.0):
    """1-D: hot outlet helium | insulation | pressure wall (nuclear heat q_pw) | FLiBe film | T_f.
    Returns (leak flux into FLiBe from the gas [W/m2], wall hot-face temperature, wall peak T)."""
    # unknown q (from gas through insulation into the wall hot face)
    R_hot = 1 / h_g + t_ins / k_ins
    # wall: hot face T_h = T_f + (q + q_pw t_w)/h_f + (q t_w + q_pw t_w^2/2)/k_w
    # gas: q = (T_gas - T_h)/R_hot  -> linear in q
    a = 1 / h_f * 1 + t_w / k_w
    c = q_pw * t_w / h_f + q_pw * t_w ** 2 / (2 * k_w)
    q = (T_gas - T_f - c) / (R_hot + a)
    T_h = T_f + (q + q_pw * t_w) / h_f + (q * t_w + q_pw * t_w ** 2 / 2) / k_w
    # interior maximum if q < 0 (heat flowing back into the gas); else hot face is the peak
    T_pk = T_h if q >= 0 else T_h + q ** 2 / (2 * q_pw * k_w)
    return q, T_h, T_pk


def t_inlet(T_out, dp=0.04):
    """He inlet = recuperator hot-side outlet of the same Brayton cycle (as model.plant, verbose)."""
    sys.path.insert(0, os.path.join(HERE, ".."))
    import model as m
    TIT = T_out - 20.0
    eta, PR = m.helium_brayton(TIT, eps=0.87, dp=dp)
    k = 0.4
    T2 = 308.0 * (1 + (PR ** k - 1) / 0.95)
    T4 = TIT * (1 - 0.95 * (1 - (PR * (1 - dp)) ** -k))
    return T2 + 0.87 * (T4 - T2)


def run_bed(path, scale, T_out=1250.0, cases=None):
    inp = bed_inputs(path, scale)
    lay = inp["layers"]
    T_in = t_inlet(T_out)
    res = dict(inputs=inp, T_in=T_in, T_out=T_out, cases={})
    cases = cases or {
        "bare_cold_wall": dict(),
        "insulated_1cm": dict(R_ins=0.01 / 0.45),
        "bare_series_plates": dict(plates="series"),
    }
    for name, kw in cases.items():
        for which, pk in (("mean", 1.0), ("peak", inp["peak"])):
            bed = Bed(T_in=T_in, **kw)
            qx = np.array([lay[min(int(x / 0.05), 5)]["q_bed"] for x in (np.arange(bed.nx) + 0.5) * bed.L / bed.nx]) * pk
            r = solve(bed, qx, T_out_target=T_out, iters=80)
            pp = pebble_peaks(r, bed, lay, pk)
            pp_small = pebble_peaks(r, bed, lay, pk, d_br=0.5e-3)
            # wall heat per m of cold module edge (one side wall per half module)
            res["cases"][f"{name}/{which}"] = dict(
                Qtot_W_per_m=r["Qtot"], Qwall_W_per_m=r["Qwall"], wall_frac_halfmodule=r["Qwall"] / r["Qtot"],
                mflow=r["mflow"], dp_Pa=r["dp"], Tmix=r["Tmix"], T_max_bed=float(r["T"].max()),
                T_exit_min=float(r["T"][-1].min()), T_exit_max=float(r["T"][-1].max()),
                T_wallcell_max=float(r["T"][:, 0].max()),
                G_mid=float(r["G"][bed.nx // 2, -1]), iters=r["iters"],
                pebbles=pp, li4sio4_0p5mm=pp_small["li4sio4"],
                kx_mid=float(r["kx"][bed.nx // 2, -1]), ky_mid=float(r["ky"][bed.nx // 2, -1]))
            if which == "mean" and name == "bare_cold_wall":
                res["profile"] = dict(x=r["xc"].tolist(), T_mid=r["T"][:, -1].tolist(), T_wall=r["T"][:, 0].tolist(),
                                      y=r["yc"].tolist(), T_exit=r["T"][-1].tolist())
    # back wall: hot gas at T_out behind the bed, pressure wall cooled by FLiBe
    bw = {}
    for t_ins in (0.0, 0.01, 0.03):
        q, Th, Tpk = back_wall(T_out, inp["q_pwall"], t_ins)
        bw[f"ins_{t_ins * 100:.0f}cm"] = dict(q_W_m2=q, T_hot_face=Th, T_peak=Tpk)
    res["back_wall"] = bw
    return res


def leak_total(res, cold_edge_m, back_area_m2, case="bare_cold_wall", ins="ins_3cm"):
    """Bed heat lost to the cold (FLiBe/port) side: edges + back, fraction of the bed heat."""
    c = res["cases"][f"{case}/mean"]
    P_bed = res["inputs"]["P_bed_MW"] * 1e6
    edge = c["Qwall_W_per_m"] * cold_edge_m
    back = res["back_wall"][ins]["q_W_m2"] * back_area_m2
    return dict(edge_W=edge, back_W=back, frac=(edge + back) / P_bed, edge_frac=edge / P_bed, back_frac=back / P_bed)


if __name__ == "__main__":
    if "--check" in sys.argv:
        out = check()
        print(json.dumps(out, indent=1))
        os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
        json.dump(out, open(os.path.join(HERE, "results", "th2d_check.json"), "w"), indent=1)
        sys.exit(0 if out["PASS"] else 1)
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results", "torus3d_hot.json")
    scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    T_out = float(sys.argv[3]) if len(sys.argv) > 3 else 1250.0
    res = run_bed(path, scale, T_out)
    tag = os.path.basename(path).replace("torus3d_", "").replace(".json", "")
    outp = os.path.join(HERE, "results", f"th2d_{tag}_T{T_out:.0f}.json")
    json.dump(res, open(outp, "w"), indent=1, default=float)
    print("wrote", os.path.relpath(outp, HERE), " T_in %.1f K  P_bed %.1f MW  poloidal peak %.3f  q_pwall %.2f MW/m3"
          % (res["T_in"], res["inputs"]["P_bed_MW"], res["inputs"]["peak"], res["inputs"]["q_pwall"] / 1e6))
    for k, c in res["cases"].items():
        print("%-26s wall %.4f  dp %6.0f Pa  Tmax %.1f  Be12Ti %.1f  Li4SiO4 %.1f (>1190 K from x=%s m)" % (
            k, c["wall_frac_halfmodule"], c["dp_Pa"], c["T_max_bed"], c["pebbles"]["be12ti"]["T_peak"],
            c["pebbles"]["li4sio4"]["T_peak"], c["pebbles"]["li4sio4"]["x_above_1190"]))
    for k, v in res["back_wall"].items():
        print("back wall %-8s q %.0f W/m2  T_hot_face %.1f K  T_peak %.1f K" % (k, v["q_W_m2"], v["T_hot_face"], v["T_peak"]))
