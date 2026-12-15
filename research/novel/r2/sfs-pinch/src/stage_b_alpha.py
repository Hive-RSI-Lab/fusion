"""Stage B: Boris-pusher alpha tracer in a Bennett Z-pinch field.

Dimensionless units: length a_B (Bennett radius), speed v_alpha(3.52 MeV),
time a_B/v_alpha. Field: pure B_theta of a Bennett current profile,
  B_theta(r) = mu0 I r / (2 pi (r^2 + a_B^2)),
so the gyro-frequency is Omega(r) = (1/kappa) r/(1+r^2) with
  kappa = 2 pi m v_alpha / (q mu0 I)      (gyroradius / r far outside the core).
Density n(r) = n0/(1+r^2)^2; uniform-equivalent radius a_u = sqrt(3) a_B
(same int n^2 dA). Drag (Stix): dv/dt = -(v/tau(r)) (1 + (v_c/v)^3),
tau(r) = tau_u (1+r^2)^2/3 where tau_u = tau_s at n_u = N/(pi a_u^2).
Pitch-angle scattering off ions: Lorentz operator with rate
  nu = beta (v_c/v)^3 / tau(r),  beta = 0.31 (alpha in 50/50 D-T) [N].

z-translation invariance: one run gives the axial excursion history of every
alpha; f_dep(ell) is then evaluated for any column length ell by placing the
birth point uniformly in z and finding the first exit through |z| = ell/2.
X = ell / (v_alpha tau_u) is the only length parameter that matters when the
drag is adiabatic (D = v_alpha tau_u / a_B >> 1); convergence in D is checked.
"""
import json
import os
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import phys as P  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', 'results')


def kappa_of_I(I):
    return 2 * np.pi * P.M_ALPHA * P.V_ALPHA / (P.Q_ALPHA * P.MU0 * I)


def run_tracer(kappa, T_keV, D=1500.0, n_part=3000, n_save=1500, t_max_tau=8.0,
               scatter=True, beta=0.31, seed=1):
    rng = np.random.default_rng(seed)
    # birth: radial weight n^2 dA -> u=r^2 with CDF 1-(1+u)^-3
    xi = rng.random(n_part)
    u = (1 - xi) ** (-1 / 3) - 1
    r = np.sqrt(u)
    ph = rng.random(n_part) * 2 * np.pi
    x = r * np.cos(ph); y = r * np.sin(ph); z = np.zeros(n_part)
    mu = 2 * rng.random(n_part) - 1
    ph2 = rng.random(n_part) * 2 * np.pi
    s = np.sqrt(1 - mu ** 2)
    vx = s * np.cos(ph2); vy = s * np.sin(ph2); vz = mu.copy()
    vc3 = (P.e_crit_alpha(T_keV) / 3520.0) ** 1.5
    v_th = np.sqrt(2.0 * T_keV / 3520.0)          # stop at E = 2 T (thermalised)
    dt = min(0.1, 0.3 * kappa)
    t_max = t_max_tau * D
    n_steps = int(np.ceil(t_max / dt))
    save_every = max(1, n_steps // n_save)
    zmax = np.zeros(n_part); zmin = np.zeros(n_part)
    alive = np.ones(n_part, bool)
    hist_zmax, hist_zmin, hist_E, hist_t = [], [], [], []
    inv_k = 1.0 / kappa
    for it in range(n_steps):
        r2 = x * x + y * y
        f = 0.5 * dt * inv_k / (1 + r2)
        tx = -y * f; ty = x * f
        # v' = v + v x t   (t has no z component)
        vpx = vx - vz * ty
        vpy = vy + vz * tx
        vpz = vz + vx * ty - vy * tx
        t2 = tx * tx + ty * ty
        sf = 2.0 / (1 + t2)
        sx = tx * sf; sy = ty * sf
        vx = vx - vpz * sy
        vy = vy + vpz * sx
        vz = vz + vpx * sy - vpy * sx
        # drag
        v = np.sqrt(vx * vx + vy * vy + vz * vz)
        tau = D * (1 + r2) ** 2 / 3.0
        rate = (1 + vc3 / np.maximum(v, 1e-6) ** 3) / tau
        fac = np.clip(1 - dt * rate, 0.0, 1.0)
        fac = np.where(alive, fac, 1.0)
        vx *= fac; vy *= fac; vz *= fac
        if scatter:
            v = np.sqrt(vx * vx + vy * vy + vz * vz)
            nu = beta * vc3 / np.maximum(v, 1e-6) ** 3 / tau
            sig = np.sqrt(2 * nu * dt)
            sig = np.where(alive, np.minimum(sig, 0.5), 0.0)
            # two orthogonal unit vectors perpendicular to v
            ux, uy, uz = vx / v, vy / v, vz / v
            ax = np.where(np.abs(uz) < 0.9, 0.0, 1.0); az = 1 - ax
            # e1 = u x a  with a=(ax,0,az)
            e1x = uy * az; e1y = uz * ax - ux * az; e1z = -uy * ax
            n1 = np.sqrt(e1x ** 2 + e1y ** 2 + e1z ** 2)
            e1x /= n1; e1y /= n1; e1z /= n1
            e2x = uy * e1z - uz * e1y; e2y = uz * e1x - ux * e1z; e2z = ux * e1y - uy * e1x
            g1 = rng.standard_normal(n_part) * sig
            g2 = rng.standard_normal(n_part) * sig
            nx = ux + g1 * e1x + g2 * e2x
            ny = uy + g1 * e1y + g2 * e2y
            nz = uz + g1 * e1z + g2 * e2z
            nn = np.sqrt(nx * nx + ny * ny + nz * nz)
            vx = v * nx / nn; vy = v * ny / nn; vz = v * nz / nn
        v = np.sqrt(vx * vx + vy * vy + vz * vz)
        alive &= v > v_th
        m = alive.astype(float)
        x += vx * dt * m; y += vy * dt * m; z += vz * dt * m
        np.maximum(zmax, z, out=zmax); np.minimum(zmin, z, out=zmin)
        if (it + 1) % save_every == 0:
            E = np.where(alive, v * v, 0.0)
            hist_zmax.append(zmax.copy()); hist_zmin.append(zmin.copy())
            hist_E.append(E); hist_t.append((it + 1) * dt)
            if not alive.any():
                break
    return dict(zmax=np.array(hist_zmax), zmin=np.array(hist_zmin),
                E=np.array(hist_E), t=np.array(hist_t), D=D, kappa=kappa,
                T=T_keV, rmax_final=float(np.sqrt(x * x + y * y).max()),
                frac_alive_end=float(alive.mean()))


def fdep_of_X(h, X_list, n_z0=64, seed=2):
    """Fraction of birth alpha energy deposited before exit for ell = X * D."""
    rng = np.random.default_rng(seed)
    zmax, zmin, E, D = h['zmax'], h['zmin'], h['E'], h['D']
    ns, npart = E.shape
    E_pad = np.vstack([np.ones((1, npart)), E])       # E at exit (save index)
    out = []
    for X in X_list:
        ell = X * D
        z0 = (rng.random((n_z0, npart)) - 0.5) * ell
        hi = ell / 2 - z0; lo = -ell / 2 - z0
        dep = np.zeros((n_z0, npart))
        for k in range(n_z0):
            ex = (zmax > hi[k][None, :]) | (zmin < lo[k][None, :])
            anyx = ex.any(axis=0)
            idx = np.argmax(ex, axis=0)                 # first save after exit
            # energy at the save before the exit (conservative upper bound on
            # remaining energy is E at idx; use mean of idx and idx+1 pads)
            Eex = 0.5 * (E_pad[idx, np.arange(npart)] + E_pad[idx + 1, np.arange(npart)])
            dep[k] = np.where(anyx, 1 - Eex, 1 - E[-1])   # still-alive, not exited: lower bound
        out.append(float(dep.mean()))
    return np.array(out)


def _job(args):
    kappa, T, D, scatter, seed, npart = args
    t0 = time.time()
    h = run_tracer(kappa, T, D=D, n_part=npart, scatter=scatter, seed=seed)
    return args, h, time.time() - t0


X_GRID = np.array([0.003, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 5.0])
I_GRID = np.array([0.5e6, 1e6, 2e6, 4e6, 6e6])
T_GRID = np.array([12.0, 32.0])


def main():
    from multiprocessing import Pool
    quick = '--quick' in sys.argv
    npart = 600 if quick else 2500
    D0 = 600.0 if quick else 1500.0
    jobs = [(kappa_of_I(I), T, D0, True, 11, npart) for I in I_GRID for T in T_GRID]
    k2 = kappa_of_I(2e6)
    extra = [(k2, 32.0, D0 / 2, True, 12, npart), (k2, 32.0, D0 * 2, True, 13, npart),
             (k2, 32.0, D0, False, 14, npart)]
    with Pool(4) as pool:
        outs = pool.map(_job, jobs + extra)
    grid = np.zeros((len(I_GRID), len(T_GRID), len(X_GRID)))
    meta = {}
    for (args, h, dtw) in outs[:len(jobs)]:
        kappa, T = args[0], args[1]
        i = int(np.argmin(np.abs(kappa_of_I(I_GRID) - kappa))); j = int(np.argmin(np.abs(T_GRID - T)))
        grid[i, j] = fdep_of_X(h, X_GRID)
        meta[f'I{I_GRID[i]/1e6:g}MA_T{T:g}'] = dict(kappa=kappa, rmax_over_aB=h['rmax_final'],
                                                   wall_s=dtw, alive_end=h['frac_alive_end'])
    conv = {}
    names = ['D/2', '2D', 'no_scatter']
    for name, (args, h, dtw) in zip(names, outs[len(jobs):]):
        conv[name] = fdep_of_X(h, X_GRID).tolist()
    base = grid[list(I_GRID).index(2e6), list(T_GRID).index(32.0)]
    conv['D'] = base.tolist()
    # anchor: 2 MA, 32 keV, a_u = 120 um (Shumlak 2020 [X])
    N = P.bennett_N(2e6, 32.0); a_u = 120e-6
    n_u = N / (np.pi * a_u ** 2)
    tau_u = P.tau_s_alpha(n_u, 32.0)
    Ls = np.array([0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0])
    Xs = Ls / (P.V_ALPHA * tau_u)
    fL = np.interp(np.log(Xs), np.log(X_GRID), base)
    res = dict(description='f_dep(I,T,X): fraction of alpha birth energy deposited in the column; '
                           'X = ell/(v_alpha tau_s(n_u,T)).',
               X_grid=X_GRID.tolist(), I_grid=I_GRID.tolist(), T_grid=T_GRID.tolist(),
               fdep=grid.tolist(), meta=meta, convergence=conv,
               anchor=dict(I=2e6, T_keV=32.0, a_u=a_u, n_u=n_u, tau_s_u=tau_u,
                           L_m=Ls.tolist(), X=Xs.tolist(), fdep=fL.tolist()),
               D_used=D0, n_part=npart, quick=quick)
    os.makedirs(RES, exist_ok=True)
    with open(os.path.join(RES, 'stageB_fdep.json'), 'w') as f:
        json.dump(res, f, indent=1)
    with open(os.path.join(RES, 'stageB_fdep_anchor.csv'), 'w') as f:
        f.write('L_m,X,f_dep\n')
        for L, X, fd in zip(Ls, Xs, fL):
            f.write(f'{L:g},{X:.4f},{fd:.4f}\n')
    print('anchor tau_s(n_u) us', tau_u * 1e6)
    for L, X, fd in zip(Ls, Xs, fL):
        print(f'L={L:4.2f} m X={X:.3f} f_dep={fd:.3f}')
    print('convergence', json.dumps({k: np.round(v, 3).tolist() for k, v in conv.items()}))
    for i, I in enumerate(I_GRID):
        print(f'I={I/1e6:g} MA', np.round(grid[i], 3).tolist())


if __name__ == '__main__':
    main()
