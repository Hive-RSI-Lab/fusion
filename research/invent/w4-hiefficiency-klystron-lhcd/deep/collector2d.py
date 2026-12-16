"""2-D (r, z) electrostatic trajectory solver for a multi-stage depressed collector (MSDC).

Method (EGUN / DEMEOS class, steady state):
  * Poisson  (1/r) d/dr (r dphi/dr) + d2phi/dz2 = -rho/eps0  on a uniform (r, z) grid, 5-point finite
    differences, axis row from the L'Hopital limit 4 (phi_1 - phi_0)/hr^2.  Electrodes are Dirichlet node
    sets; boundaries not covered by an electrode are Neumann (mirror).  One sparse LU per geometry.
  * Rays: relativistic Boris push in 3-D Cartesian coordinates, E from the bilinear-interpolated grid
    field, B from the on-axis solenoid fringe  Bz(z), Br = -(r/2) dBz/dz  (paraxial).
  * Space charge: each ray carries current I_k; it deposits I_k dt per step on the grid (cloud in cell
    with ring volumes), the field is re-solved and the rays re-traced; under-relaxed, 8 passes.
    The spent beam is treated as DC (bunch-averaged) -- the usual collector-design approximation.
  * Accounting: a ray landing on electrode k (potential -D_k V0 relative to the body; the body is the
    tube at ground, D = 0) returns D_k V0 I_k to the supply.  Rays that come back out of the entrance
    tunnel (z < 0, r < a) are backstreaming; they are charged to the body (no recovery).
     P_DC = sum_k I_k V0 (1 - D_k)  (all electron energy that the supplies have to provide).
Validation: validate_collector.py.
"""
from __future__ import annotations

import math

import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

C = 299792458.0
QE = 1.602176634e-19
ME = 9.1093837015e-31
EPS0 = 8.8541878128e-12
MC2 = 510998.95


class Grid:
    def __init__(self, R, Z, nr, nz):
        self.R, self.Z, self.nr, self.nz = R, Z, nr, nz
        self.hr, self.hz = R / (nr - 1), Z / (nz - 1)
        self.r = np.linspace(0, R, nr)
        self.z = np.linspace(0, Z, nz)
        self.fixed = np.zeros((nr, nz), bool)
        self.val = np.zeros((nr, nz))
        self.eid = -np.ones((nr, nz), int)      # electrode id per fixed node
        # ring volume of each node's cell
        vol = 2 * math.pi * self.r * self.hr * self.hz
        vol[0] = math.pi * (self.hr / 2) ** 2 * self.hz
        self.vol = np.repeat(vol[:, None], nz, 1)
        self._lu = None

    def set_electrode(self, mask, V, eid):
        self.fixed |= mask
        self.val[mask] = V
        self.eid[mask] = eid
        self._lu = None

    def _build(self):
        nr, nz, hr, hz = self.nr, self.nz, self.hr, self.hz
        idx = np.arange(nr * nz).reshape(nr, nz)
        rows, cols, vals = [], [], []
        for i in range(nr):
            for j in range(nz):
                k = idx[i, j]
                if self.fixed[i, j]:
                    rows.append(k); cols.append(k); vals.append(1.0)
                    continue
                diag = 0.0
                # z neighbours (Neumann mirror at the ends)
                for jj in (j - 1, j + 1):
                    jm = jj if 0 <= jj < nz else (j + 1 if jj < 0 else j - 1)
                    rows.append(k); cols.append(idx[i, jm]); vals.append(1 / hz ** 2)
                    diag -= 1 / hz ** 2
                if i == 0:
                    rows.append(k); cols.append(idx[1, j]); vals.append(4 / hr ** 2)
                    diag -= 4 / hr ** 2
                else:
                    rp = self.r[i] + hr / 2
                    rm = self.r[i] - hr / 2
                    ip = i + 1 if i + 1 < nr else i - 1          # Neumann at r = R if free
                    rows.append(k); cols.append(idx[ip, j]); vals.append(rp / (self.r[i] * hr ** 2))
                    rows.append(k); cols.append(idx[i - 1, j]); vals.append(rm / (self.r[i] * hr ** 2))
                    diag -= (rp + rm) / (self.r[i] * hr ** 2)
                rows.append(k); cols.append(k); vals.append(diag)
        A = sp.csc_matrix((vals, (rows, cols)), shape=(nr * nz, nr * nz))
        self._lu = splu(A)

    def solve(self, rho=None):
        if self._lu is None:
            self._build()
        b = np.where(self.fixed, self.val, 0.0 if rho is None else -rho / EPS0)
        self.phi = self._lu.solve(b.ravel()).reshape(self.nr, self.nz)
        Er = np.zeros_like(self.phi)
        Ez = np.zeros_like(self.phi)
        Er[1:-1] = -(self.phi[2:] - self.phi[:-2]) / (2 * self.hr)
        Er[-1] = -(self.phi[-1] - self.phi[-2]) / self.hr
        Ez[:, 1:-1] = -(self.phi[:, 2:] - self.phi[:, :-2]) / (2 * self.hz)
        Ez[:, 0] = -(self.phi[:, 1] - self.phi[:, 0]) / self.hz
        Ez[:, -1] = -(self.phi[:, -1] - self.phi[:, -2]) / self.hz
        self.Er, self.Ez = Er, Ez
        return self.phi

    def interp(self, F, r, z):
        fr = np.clip(r / self.hr, 0, self.nr - 1.000001)
        fz = np.clip(z / self.hz, 0, self.nz - 1.000001)
        i, j = fr.astype(int), fz.astype(int)
        u, v = fr - i, fz - j
        return ((1 - u) * (1 - v) * F[i, j] + u * (1 - v) * F[i + 1, j]
                + (1 - u) * v * F[i, j + 1] + u * v * F[i + 1, j + 1])

    def deposit(self, rho, r, z, q):
        """Add charge q [C] per particle into rho [C/m^3] (cloud in cell, ring volumes)."""
        fr = np.clip(r / self.hr, 0, self.nr - 1.000001)
        fz = np.clip(z / self.hz, 0, self.nz - 1.000001)
        i, j = fr.astype(int), fz.astype(int)
        u, v = fr - i, fz - j
        for di, dj, w in ((0, 0, (1 - u) * (1 - v)), (1, 0, u * (1 - v)), (0, 1, (1 - u) * v), (1, 1, u * v)):
            np.add.at(rho, (i + di, j + dj), q * w / self.vol[i + di, j + dj])


def push(grid, x, y, z, ux, uy, uz, dt, Bz_fn=None, dBz_fn=None, sign=-1.0):
    """One relativistic Boris step for electrons (u = gamma v).  Returns new state."""
    qm = sign * QE / ME
    r = np.hypot(x, y)
    Er = grid.interp(grid.Er, r, z)
    Ez = grid.interp(grid.Ez, r, z)
    with np.errstate(invalid="ignore", divide="ignore"):
        cx = np.where(r > 0, x / r, 0.0)
        cy = np.where(r > 0, y / r, 0.0)
    Ex, Ey = Er * cx, Er * cy
    h = 0.5 * qm * dt
    ux, uy, uz = ux + h * Ex, uy + h * Ey, uz + h * Ez
    if Bz_fn is not None:
        g = np.sqrt(1 + (ux * ux + uy * uy + uz * uz) / C ** 2)
        Bz = Bz_fn(z)
        Br = -0.5 * r * dBz_fn(z)
        Bx, By = Br * cx, Br * cy
        tx, ty, tz = h * Bx / g, h * By / g, h * Bz / g
        t2 = tx * tx + ty * ty + tz * tz
        upx = ux + (uy * tz - uz * ty)
        upy = uy + (uz * tx - ux * tz)
        upz = uz + (ux * ty - uy * tx)
        s = 2 / (1 + t2)
        ux = ux + s * (upy * tz - upz * ty)
        uy = uy + s * (upz * tx - upx * tz)
        uz = uz + s * (upx * ty - upy * tx)
    ux, uy, uz = ux + h * Ex, uy + h * Ey, uz + h * Ez
    g = np.sqrt(1 + (ux * ux + uy * uy + uz * uz) / C ** 2)
    x, y, z = x + ux / g * dt, y + uy / g * dt, z + uz / g * dt
    return x, y, z, ux, uy, uz


class Collector:
    """Axisymmetric S-stage collector.

    Body (id 0, D = 0): entrance plate at z in [0, tp] for r >= a_t.
    Stage k = 1..S (potential -D_k V0): outer wall r = R over [z_{k-1} + gap, z_k] plus a plate at z_k
    (thickness tp) with a hole of radius rh_k; the last stage's plate is the end wall (no hole).
    Insulator gaps on the outer wall take the linear potential between neighbours (Dirichlet).
    """

    def __init__(self, V0, D, a_t, R=0.06, L=0.24, zfrac=None, holes=None, nr=61, nz=241, tp=None):
        S = len(D)
        self.V0, self.D, self.S, self.a_t = V0, np.asarray(D, float), S, a_t
        g = Grid(R, L, nr, nz)
        tp = tp or 2 * g.hz
        RR, ZZ = np.meshgrid(g.r, g.z, indexing="ij")
        zfrac = zfrac if zfrac is not None else np.linspace(0.35, 1.0, S) if S > 1 else [1.0]
        zk = [f * L for f in zfrac]
        zk[-1] = L
        holes = holes if holes is not None else [0.45 * R] * (S - 1)
        gapz = 3 * g.hz
        # body
        g.set_electrode((ZZ <= tp) & (RR >= a_t), 0.0, 0)
        z_prev = 0.0
        for k in range(S):
            Vk = -self.D[k] * V0
            wall = (RR >= R - 0.5 * g.hr) & (ZZ >= z_prev + gapz) & (ZZ <= zk[k])
            if k < S - 1:
                plate = (ZZ >= zk[k] - tp) & (ZZ <= zk[k]) & (RR >= holes[k])
            else:
                plate = ZZ >= L - tp
            g.set_electrode(wall | plate, Vk, k + 1)
            # insulator gap on the outer wall: linear potential between the neighbours
            Vprev = 0.0 if k == 0 else -self.D[k - 1] * V0
            gm = (RR >= R - 0.5 * g.hr) & (ZZ > z_prev) & (ZZ < z_prev + gapz) & ~g.fixed
            if gm.any():
                w = (ZZ[gm] - z_prev) / gapz
                g.fixed |= gm
                g.val[gm] = Vprev + w * (Vk - Vprev)
                g.eid[gm] = k if k > 0 else 0
            z_prev = zk[k]
        self.g, self.zk, self.holes, self.tp = g, zk, holes, tp

    def run(self, KE_eV, I_each, r0, vth_over_v=None, B0=0.0, Lb=0.01, z_end_B=0.0, npass=8, relax=0.5,
            dt_frac=0.3, max_steps=20000, space_charge=True, record=False):
        """KE_eV, I_each, r0: per-ray arrays (energy at the entrance z = 0, current, entrance radius).
        Brillouin-type entry: azimuthal velocity r w_L with w_L = e B0/(2 gamma m) (zero cathode flux),
        B on axis falls as 0.5 B0 (1 - tanh((z - z_end_B)/Lb))."""
        g = self.g
        n = len(KE_eV)
        gam = 1 + KE_eV / MC2
        v = C * np.sqrt(1 - 1 / gam ** 2)
        if B0 > 0:
            Bz_fn = lambda z: 0.5 * B0 * (1 - np.tanh((z - z_end_B) / Lb))
            dBz_fn = lambda z: -0.5 * B0 / Lb / np.cosh((z - z_end_B) / Lb) ** 2
            wL = QE * Bz_fn(np.zeros(1))[0] / (2 * gam * ME)
        else:
            Bz_fn = dBz_fn = None
            wL = np.zeros(n)
        vth = r0 * wL
        vz = np.sqrt(np.maximum(v ** 2 - vth ** 2, 0))
        rho = np.zeros((g.nr, g.nz))
        g.solve(None)
        dt = dt_frac * min(g.hr, g.hz) / v.max()
        for p in range(npass if space_charge else 1):
            x, y, z = r0.copy(), np.zeros(n), np.full(n, 1e-9)    # azimuthal velocity along +y at (r0, 0)
            alive = np.ones(n, bool)
            land = -np.ones(n, int)
            E_land = np.zeros(n)
            Ecap = np.zeros(n)
            rho_new = np.zeros_like(rho)
            # KE_eV is the total energy relative to the body (KE - phi, the 1-D code has phi = 0); the
            # launch kinetic energy is reduced by the local potential depression phi(r0, 0) <= 0.
            phi0 = g.interp(g.phi, np.abs(r0), np.zeros(n))
            W0 = KE_eV
            KEl = np.maximum(KE_eV + phi0, 1.0)
            gl = 1 + KEl / MC2
            vl = C * np.sqrt(1 - 1 / gl ** 2)
            vzl = np.sqrt(np.maximum(vl ** 2 - vth ** 2, 0))
            ux, uy, uz = np.zeros(n), gl * vth, gl * vzl
            dWmax = 0.0
            for step in range(max_steps):
                ia = np.nonzero(alive)[0]
                if ia.size == 0:
                    break
                xs, ys, zs, uxs, uys, uzs = push(g, x[ia], y[ia], z[ia], ux[ia], uy[ia], uz[ia], dt, Bz_fn, dBz_fn)
                x[ia], y[ia], z[ia], ux[ia], uy[ia], uz[ia] = xs, ys, zs, uxs, uys, uzs
                r = np.hypot(xs, ys)
                if space_charge:
                    g.deposit(rho_new, np.minimum(r, g.R), np.clip(zs, 0, g.Z), I_each[ia] * dt)
                # landing tests
                back = zs < 0
                out = (r >= g.R) | (zs >= g.Z)
                fr = np.clip(np.rint(r / g.hr).astype(int), 0, g.nr - 1)
                fz = np.clip(np.rint(zs / g.hz).astype(int), 0, g.nz - 1)
                hit = g.fixed[fr, fz] & ~back
                done = back | out | hit
                if done.any():
                    k = ia[done]
                    eid = np.where(back[done], np.where(r[done] < self.a_t, -2, 0), g.eid[fr[done], fz[done]])
                    frc = np.clip(np.rint(np.minimum(r[done], g.R) / g.hr).astype(int), 0, g.nr - 1)
                    fzc = np.clip(np.rint(np.minimum(zs[done], g.Z) / g.hz).astype(int), 0, g.nz - 1)
                    eid_b = np.where(g.fixed[frc, fzc], g.eid[frc, fzc], self.S)
                    eid = np.where(out[done] & ~hit[done] & ~back[done], eid_b, eid)
                    land[k] = eid
                    gg = np.sqrt(1 + (ux[k] ** 2 + uy[k] ** 2 + uz[k] ** 2) / C ** 2)
                    E_land[k] = (gg - 1) * MC2
                    phl = g.interp(g.phi, np.minimum(r[done], g.R), np.clip(zs[done], 0, g.Z))
                    dWmax = max(dWmax, float(np.max(np.abs(E_land[k] - phl - W0[k]) / KE_eV[k])))
                    alive[k] = False
            if space_charge:
                rho = rho_new if p == 0 else (1 - relax) * rho + relax * rho_new
                g.solve(-rho)        # electrons: negative charge density
        D_of = np.concatenate([[0.0], self.D])
        back = land == -2
        lost = land == -1
        Dl = np.where(land >= 0, D_of[np.clip(land, 0, self.S)], 0.0)
        I0 = I_each.sum()
        P_beam = (I_each * KE_eV).sum()                 # (enters at full KE; uses KE at entrance)
        P_rec = (I_each * Dl * self.V0).sum()
        stage_I = np.array([I_each[land == k].sum() for k in range(self.S + 1)])
        res = dict(P_rec=P_rec, f_back=I_each[back].sum() / I0, f_lost=I_each[lost].sum() / I0,
                   stage_I_frac=stage_I / I0, land=land, E_land=E_land, dW_rel_max=dWmax,
                   P_heat=(I_each * E_land).sum(), P_spent=P_beam, steps=step)
        if record:
            res["phi"] = g.phi.copy()
        return res


def ideal_bound(KE_eV, w, S, V0):
    """Best ideal (1-D, perfect sorting) recovery with S depressed stages + body.
    Returns (P_rec/(I V0) per unit current, D list).  Thresholds at sample energies (optimal)."""
    E = np.sort(np.asarray(KE_eV, float))
    order = np.argsort(KE_eV)
    ws = np.asarray(w, float)[order]
    m = len(E)
    cum = np.cumsum(ws[::-1])[::-1]        # weight of samples with energy >= E[i]
    # choose S thresholds e_1 < ... < e_S among E; electrons with E >= e_k but < e_{k+1} recover e_k.
    # recovered = sum_k e_k * (W(>= e_k) - W(>= e_{k+1})).  DP over thresholds.
    best = np.full((S + 1, m), -np.inf)
    arg = np.zeros((S + 1, m), int)
    # f[s][i] = best recovery from thresholds s..S given that threshold s is at E[i]
    for i in range(m):
        best[S][i] = E[i] * cum[i]
    for s in range(S - 1, 0, -1):
        for i in range(m):
            cand = [E[i] * (cum[i] - cum[j]) + best[s + 1][j] for j in range(i + 1, m)]
            if cand:
                jj = int(np.argmax(cand))
                best[s][i] = cand[jj]
                arg[s][i] = i + 1 + jj
    i = int(np.argmax(best[1]))
    thr = [i]
    for s in range(1, S):
        i = arg[s][i]
        thr.append(i)
    D = [E[t] / V0 for t in thr]
    return float(best[1].max() / (ws.sum() * V0)), D
