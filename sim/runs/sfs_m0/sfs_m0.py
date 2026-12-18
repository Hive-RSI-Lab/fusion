#!/usr/bin/env python3
"""Sheared-flow Z-pinch, m=0 stability: WarpX hybrid-PIC in 2-D r-z (kinetic D ions, isothermal electrons).

The question (research/novel/r1/SUMMARY.md, rank 1, Stage C): how much axial flow shear holds the m=0
(sausage) mode down at our parameters?

Column: deuterium Bennett profile n(r) = n0/(1+r^2/a^2)^2 + n_bg, Te = Ti = T, periodic in z (length Lz).
The deck is set by the radius a, the Bennett current I_B and T; n0 follows from the Bennett relation
mu0 I_B^2/(8 pi) = pi a^2 n0 * 2 T. The default is the scaled Stage C column (a = 1 mm, 150 kA, 1 keV),
which has a/rho_i ~ 3.3: finite ion Larmor radius effects are strong there, as at FuZE (a/rho_i ~ 4) and
the published 2 MA reactor point (a/rho_i ~ 8).

Flow: ions drift along z with u_z(r) = Vs v_A min(r/a, 2), v_A = B_theta(a)/sqrt(mu0 rho(a)). The shear
inside 2a is dV/dr = Vs v_A/a, so at wavenumber k the Stage C measure dV/dr / (k v_A) is Vs/(ka).

Seed: a displacement of the column radius, a(z) = a (1 + eps sum_m cos(2 pi m z/Lz + phi_m)) for the
listed modes, at constant line density. B is loaded uniform in z (the seed is not an exact equilibrium; it
launches the eigenmodes plus fast waves that ring down in ~1 t_A).

Diagnostics, every n_diag steps: the radius profile a_eff(z) (the r^2 moment of n - n_bg in each z column),
its Fourier amplitudes A_m(t) (relative to the mean), and the z-averaged equilibrium drift. Growth rates
come from an exponential fit of A_m(t) over [t_fit0, the first time A_m > 0.1]. A fit is labelled
"resolved" only with r^2 >= 0.8 and at least 1.5 e-folds inside the window; a run that ends before then
says so.

The field substeps are set from the fastest whistler on the grid (B/n is largest in the low-density
halo, so a small n_bg costs substeps), and dt from t_A, the ion cyclotron period and the particle CFL.

Each snapshot also saves the history so far to <out>.partial.npz (removed when the run ends normally). If
WarpX aborts mid-run (for example "BfieldEvolve: exceeded max substep attempts" once a pinch disrupts), the
end-of-run analysis never runs; `--replay <out>.partial.npz` with the same deck options analyses that history
instead, and the result says where the run stopped ("stopped_at" and a line in "limits").

Hyper-resistivity scales as dr^4 from its a/dr 8 value; `--hyper` multiplies it. At a/dr 32 the default
under-damps the grid whistler near the wall and the field advance aborts at 3-4 t_A. With --hyper 4
the sheared runs finish, but zero shear still stops early (see README.md).

Not in this deck: the current ramp-down of Stage C. The periodic RZ hybrid model fixes the total current
through B_theta at the wall; driving it down needs a wall E_z, which is the next step.

Compare with the ideal-MHD linear rates from linear_m0.py (gamma = 1 and 5/3 bracket the isothermal
electrons plus kinetic ions; ideal MHD has no FLR, so at a/rho_i ~ 3 the hybrid rate is expected lower).
"""
import argparse, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(HERE, "..", "..", "lib")))
import simlab

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--a", type=float, default=1e-3, help="Bennett radius, m")
ap.add_argument("--I_kA", type=float, default=150.0, help="Bennett current I_B, kA")
ap.add_argument("--T", type=float, default=1000.0, help="Te = Ti, eV")
ap.add_argument("--nbg", type=float, default=0.01, help="background density / n0")
ap.add_argument("--Vs", type=float, default=0.0, help="flow u_z = Vs v_A min(r/a, 2)")
ap.add_argument("--Lz_a", type=float, default=4.0, help="periodic length / a")
ap.add_argument("--rmax_a", type=float, default=4.0, help="wall radius / a")
ap.add_argument("--a_dr", type=float, default=16.0, help="cells per a (square cells)")
ap.add_argument("--ppc", type=int, default=256)
ap.add_argument("--modes", default="1,2,3,4", help="seeded mode numbers m (k = 2 pi m/Lz)")
ap.add_argument("--eps", type=float, default=0.005, help="seed amplitude per mode, relative radius")
ap.add_argument("--tA", type=float, default=15.0, help="run length in a/v_A")
ap.add_argument("--dt_tA", type=float, default=1 / 160, help="upper bound on dt / t_A")
ap.add_argument("--substeps", type=int, default=0, help="field substeps (0: from the whistler limit)")
ap.add_argument("--max_attempts", type=int, default=2000,
                help="cap on WarpX's adaptive field substeps; it switches to them only when the fixed RK4 substeps hit a NaN")
ap.add_argument("--hyper", type=float, default=1.0, help="multiplier on the hyper-resistivity (base scales as dr^4)")
ap.add_argument("--floor", type=float, default=0.01, help="density floor in Ohm's law / n_bg")
ap.add_argument("--n_diag", type=int, default=0, help="diagnostic interval in steps (0: ~t_A/10)")
ap.add_argument("--t_fit0", type=float, default=1.0, help="growth fit starts at this t/t_A")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--out", default="sfs_m0.json")
ap.add_argument("--replay", default="", help="analyse a saved history (<out>.partial.npz) instead of running, e.g. after the field solver aborted")
A = ap.parse_args()

from pywarpx import picmi, callbacks, fields, particle_containers

QE, MU0, M_D = simlab.QE, simlab.MU0, simlab.M_D
a, T = A.a, A.T
I_B = A.I_kA * 1e3
n0 = MU0 * I_B**2 / (8 * math.pi) / (math.pi * a * a * 2 * T * QE)
nbg = A.nbg * n0
B_a = MU0 * I_B / (4 * math.pi * a)
vA = B_a / math.sqrt(MU0 * (n0 / 4 + nbg) * M_D)
tA = a / vA
vth = math.sqrt(T * QE / M_D)
rho_i = vth / (QE * B_a / M_D)
d_i = simlab.C / math.sqrt(n0 * QE**2 / (simlab.EPS0 * M_D))
dr = a / A.a_dr
nr = int(round(A.rmax_a * A.a_dr))
nz = int(round(A.Lz_a * A.a_dr))
rmax, Lz = nr * dr, nz * dr
modes = [int(m) for m in A.modes.split(",") if m.strip()]

# time step: t_A / 160, a tenth of the ion gyro-period at the peak field, half a cell per step for 4 v_th + flow
vmax = 4 * vth + 2 * abs(A.Vs) * vA
dt = min(A.dt_tA * tA, 0.1 * M_D / (QE * B_a), 0.5 * dr / vmax)
nsteps = int(math.ceil(A.tA * tA / dt))
# whistler omega = k^2 B / (mu0 n e) at the grid scale, largest B/n over the column
x = np.linspace(0, A.rmax_a, 400)
B_over_n = (B_a * 2 * x / (1 + x * x)) / (n0 / (1 + x * x) ** 2 + nbg)
w_wh = 2 * (math.pi / dr) ** 2 * B_over_n.max() / (MU0 * QE)
substeps = A.substeps or 2 * int(math.ceil(dt * w_wh / 1.5 / 2))
n_diag = A.n_diag or max(1, int(round(0.1 * tA / dt)))

rng = np.random.default_rng(A.seed)
phis = {m: float(rng.uniform(0, 2 * math.pi)) for m in modes}
r_expr = "sqrt(x*x+y*y)"
s_expr = "(1+" + "+".join(f"{A.eps:.6e}*cos({2*math.pi*m/Lz:.10e}*z+{phis[m]:.6f})" for m in modes) + ")"
dens = f"{n0:.6e}/({s_expr})**2/(1+({r_expr})**2/({a*a:.6e}*({s_expr})**2))**2+{nbg:.6e}"
uz = f"{A.Vs * vA:.6e}*min({r_expr}/{a:.6e},2.0)"

grid = picmi.CylindricalGrid(
    number_of_cells=[nr, nz], n_azimuthal_modes=1,
    lower_bound=[0.0, 0.0], upper_bound=[rmax, Lz],
    lower_boundary_conditions=["none", "periodic"],
    upper_boundary_conditions=["dirichlet", "periodic"],
    lower_boundary_conditions_particles=["none", "periodic"],
    upper_boundary_conditions_particles=["reflecting", "periodic"],
    warpx_max_grid_size=max(nr, nz), warpx_blocking_factor=8)
solver = picmi.HybridPICSolver(grid=grid, gamma=1.0, Te=T, n0=n0, n_floor=A.floor * nbg,
                               plasma_resistivity=2.5e-8, plasma_hyper_resistivity=A.hyper * 1e-13 * (dr / 1.875e-4) ** 4,
                               substeps=substeps, max_substep_attempts=A.max_attempts)
dist = picmi.AnalyticDistribution(density_expression=dens, momentum_expressions=[None, None, uz],
                                  warpx_momentum_spread_expressions=[f"{vth:.6e}"] * 3)
ions = picmi.Species(name="ions", charge="q_e", mass=M_D, initial_distribution=dist)


def bth(r):
    return MU0 * I_B / (2 * math.pi) * r / (r * r + a * a)


def load_B():
    # the RZ build ignores parsed Bx/By, so B_theta (component y in RZ) is written from python
    for wr in (fields.BxFPExternalWrapper(), fields.BzFPExternalWrapper()):
        wr[...] = 0.0
    wy = fields.ByFPExternalWrapper()
    shp = np.asarray(wy[...]).shape
    r_ = (np.arange(shp[0]) + (0.5 if shp[0] == nr else 0.0)) * dr
    arr = np.broadcast_to(bth(r_)[:, None], shp[:2]).copy()
    if len(shp) == 3:
        arr = arr[..., None] * np.ones(shp[2])[None, None, :]
        arr[..., 1:] = 0.0
    wy[...] = arr


# --seed also sets WarpX's particle noise. Seed 1 keeps WarpX's own default, which the first runs used.
seed_kw = {} if A.seed == 1 else dict(warpx_random_seed=A.seed)
sim = picmi.Simulation(solver=solver, time_step_size=dt, max_steps=nsteps, verbose=0,
                       particle_shape="linear", warpx_serialize_initial_conditions=True,
                       warpx_use_filter=True, **seed_kw, **simlab.warpx_kwargs())
sim.add_species(ions, layout=picmi.PseudoRandomLayout(n_macroparticles_per_cell=A.ppc, grid=grid))
sim.add_applied_field(picmi.LoadInitialFieldFromPython(load_from_python=load_B, load_E=False, load_B=True))

r_n = np.arange(nr + 1) * dr
w_r = r_n <= rmax - 2 * dr                  # the wall nodes carry a deposition artefact
rec = dict(t=[], a_z=[], n_core=[], cell_step=[], n_min=[])
partial = os.path.splitext(A.out)[0] + ".partial.npz"   # history so far, rewritten at each diag


def cell_step():
    """Largest distance an ion covers in one step, in cells. Well above 1, treat the run as suspect: ions then
    cross more than the deposition stencil in a single step."""
    pc = particle_containers.ParticleContainerWrapper("ions")
    u = [pc.get_particle_real_arrays(k, 0, copy_to_host=True) for k in ("ux", "uy", "uz")]
    v2 = max((float((x**2 + y**2 + z**2).max()) for x, y, z in zip(*u) if len(x)), default=0.0)
    return math.sqrt(v2) * dt / dr


def snapshot():
    step = sim.extension.warpx.getistep(lev=0)
    if step % n_diag and step != 1:            # rho is deposited from step 1 on
        return
    rho = np.asarray(fields.RhoFPWrapper()[...])
    rho = rho[..., 0] if rho.ndim == 3 else rho
    n = rho[:, :nz] / QE                       # (r nodes, z)
    nex = np.clip(n - nbg, 0, None)[w_r]
    rr = r_n[w_r][:, None]
    a_z = np.sqrt((nex * rr**3).sum(0) / np.maximum((nex * rr).sum(0), 1e-300))
    rec["t"].append(step * dt / tA)
    rec["a_z"].append(a_z)
    rec["n_core"].append(float(n[r_n <= 0.5 * a].mean()))
    rec["cell_step"].append(cell_step())
    rec["n_min"].append(float(n[w_r].min()))
    print(f"diag step {step}/{nsteps} t/tA {step * dt / tA:.2f} a_mean/a {a_z.mean() / a:.4f} "
          f"n_core/n0 {rec['n_core'][-1] / n0:.3f} n_min/nbg {rec['n_min'][-1] / nbg:.3f} "
          f"at r/a {r_n[w_r][np.unravel_index(n[w_r].argmin(), n[w_r].shape)[0]] / a:.2f} "
          f"cells/step {rec['cell_step'][-1]:.2f} finite {bool(np.isfinite(rho).all())} wall {time.time() - t0:.0f}s",
          flush=True)
    with open(partial + ".tmp", "wb") as fh:
        np.savez(fh, **{k: np.array(v) for k, v in rec.items()})
    os.replace(partial + ".tmp", partial)


callbacks.installafterstep(snapshot)
stopped = None
if A.replay:
    with np.load(A.replay) as z:
        rec = {k: list(z[k]) for k in rec}
    wall = None
    stopped = rec["t"][-1]
else:
    t0 = time.time()
    sim.initialize_inputs()
    sim.initialize_warpx()
    sim.step(nsteps)
    wall = time.time() - t0

t = np.array(rec["t"]); az = np.array(rec["a_z"])
amean = az.mean(1)
F = np.fft.rfft(az / amean[:, None], axis=1) * 2 / nz
fits = []
for m in range(1, nz // 4 + 1):
    Am = np.abs(F[:, m])
    big = np.where((t >= A.t_fit0) & (Am > 0.1))[0]
    t_end = t[big[0]] if big.size else t[-1]
    g, A0, r2 = simlab.fit_exp(t, Am, tmin=A.t_fit0, tmax=t_end)
    efolds = g * (t_end - A.t_fit0) if np.isfinite(g) else float("nan")
    fits.append(dict(m=m, ka=2 * math.pi * m * a / Lz, S=(A.Vs / (2 * math.pi * m * a / Lz)),
                     gamma_tA=g, r2=r2, efolds=efolds, t_end=float(t_end), A_start=float(Am[t >= A.t_fit0][0]) if (t >= A.t_fit0).any() else float("nan"),
                     A_max=float(Am.max()), nonlinear=bool(big.size), seeded=m in modes,
                     resolved=bool(np.isfinite(g) and g > 0 and r2 >= 0.8 and efolds >= 1.5)))
drift = dict(a_mean_end=float(amean[-1] / amean[0] - 1), a_mean_max=float(np.max(np.abs(amean / amean[0] - 1))),
             n_core_max=float(np.max(np.abs(np.array(rec["n_core"]) / rec["n_core"][0] - 1))))
cell_max = float(max(rec["cell_step"]))
res_lim = []
if cell_max > 1:
    res_lim.append(f"fast ions (up to {cell_max:.1f} cells per step)")
if A.a_dr < 16:
    res_lim.append(f"coarse grid (a/dr = {A.a_dr:g} < 16)")
if A.ppc < 128:
    res_lim.append(f"few particles (ppc = {A.ppc})")
if A.tA < 10:
    res_lim.append(f"short run ({A.tA:g} t_A)")
if stopped is not None and stopped < A.tA - 0.05:
    res_lim.append(f"run stopped at {stopped:.1f} of {A.tA:g} t_A (see run.log for why); results to that time")
note = (f"RZ m=0 hybrid-PIC. a = {a*1e3:g} mm, I_B = {A.I_kA:g} kA, T = {T:g} eV, n0 = {n0:.3g} m^-3, "
        f"n_bg = {A.nbg:g} n0, B_a = {B_a:.3g} T, t_A = {tA*1e9:.3g} ns, a/rho_i = {a/rho_i:.2f}, a/d_i = {a/d_i:.2f}. "
        f"Grid {nr}x{nz} (a/dr = {A.a_dr:g}), ppc {A.ppc}, Lz = {A.Lz_a:g} a, wall {A.rmax_a:g} a, "
        f"{A.tA:g} t_A = {nsteps} steps, {substeps} field substeps. Flow Vs = {A.Vs:g} (u_z = Vs v_A min(r/a,2)). "
        + ("Limits: " + "; ".join(res_lim) + "." if res_lim else "")
        + " No current ramp.")
res = dict(test="sfs_m0", a=a, I_B=I_B, T_eV=T, n0=n0, nbg=nbg, nbg_rel=A.nbg, Vs=A.Vs, B_a=B_a, vA=vA, tA=tA,
           rho_i=rho_i, d_i=d_i, a_rho_i=a / rho_i, a_d_i=a / d_i, nr=nr, nz=nz, dr=dr, Lz=Lz, ppc=A.ppc,
           dt=dt, substeps=substeps, nsteps=nsteps, n_diag=n_diag, eps=A.eps, modes=modes, wall_s=wall,
           t=t, a_mean=amean, A_m={str(m): np.abs(F[:, m]) for m in range(1, nz // 4 + 1)},
           a_z_first=az[0], a_z_last=az[-1], fits=fits, drift=drift, floor=A.floor, hyper=A.hyper, seed=A.seed,
           cell_step=rec["cell_step"], n_min=rec["n_min"], limits=res_lim, note=note, stopped_at=stopped)
simlab.write_result(A.out, res)
if not A.replay and os.path.exists(partial):
    os.remove(partial)
print(note)
for f in fits:
    print(f"m={f['m']} ka={f['ka']:.2f} S=Vs/ka={f['S']:.3f} gamma_tA={f['gamma_tA']:.3f} r2={f['r2']:.2f} "
          f"efolds={f['efolds']:.2f} A {f['A_start']:.2e}->{f['A_max']:.2e} "
          + ("resolved" if f["resolved"] else "NOT resolved"))
print(json.dumps(dict(drift=drift, wall_s=None if wall is None else round(wall, 1), nsteps=nsteps, substeps=substeps)))
