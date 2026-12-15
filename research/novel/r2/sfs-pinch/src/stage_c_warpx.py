"""Stage C: WarpX hybrid-PIC (kinetic ions, fluid electrons, Ohm's law) in RZ geometry,
azimuthal mode m=0 only (the sausage mode is the only one WarpX hybrid RZ can represent).

Scaled sheared-flow Z-pinch column (FuZE-like, not the reactor point):
  deuterium Bennett profile n(r) = n0/(1+r^2/a^2)^2 + n_bg, Te = Ti = T, periodic in z.
  B_theta from the Bennett current I_B (mu0 I_B^2 / 8 pi = N k (Te+Ti)), multiplied by f_B.
  f_B = 1   : equilibrium column (does the m=0 mode grow? does shear slow it?)
  f_B = 0.7 : sudden 30 % current drop -> the column is pressure-overbalanced and expands,
              a proxy for the reactor ramp-down / energy-recovery phase.
  Axial ion flow v_z(r) = V_s * min(r/a, 2)  (linear shear dv_z/dr = V_s/a inside 2a).
  Seed: density modulation eps*sum_m cos(2 pi m z/Lz + phi_m), m = 1..6.
Diagnostics (python callback): Fourier amplitudes in z of the column radius a_eff(z)
(second radial moment of excess ion density) and of B_theta at r = a, every n_diag steps.

Usage: python stage_c_warpx.py --fB 1.0 --Vs 0.2 --out results/stageC_fB1.0_Vs0.2.json
"""
import argparse, json, math, os, sys, time
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--fB", type=float, default=1.0)
ap.add_argument("--Vs", type=float, default=0.0, help="shear flow amplitude in units of v_A")
ap.add_argument("--n0", type=float, default=1e23)
ap.add_argument("--T", type=float, default=1000.0, help="Te = Ti in eV")
ap.add_argument("--a", type=float, default=3e-3)
ap.add_argument("--nbg", type=float, default=0.1, help="background density / n0")
ap.add_argument("--nr", type=int, default=48)
ap.add_argument("--nz", type=int, default=128)
ap.add_argument("--rmax_a", type=float, default=3.0)
ap.add_argument("--Lz_a", type=float, default=8.0)
ap.add_argument("--ppc", type=int, default=128)
ap.add_argument("--tA", type=float, default=15.0, help="run length in a/v_A")
ap.add_argument("--dt", type=float, default=5e-11)
ap.add_argument("--substeps", type=int, default=20)
ap.add_argument("--eps", type=float, default=0.01)
ap.add_argument("--n_diag", type=int, default=10)
ap.add_argument("--out", required=True)
args = ap.parse_args()

from pywarpx import picmi, callbacks, fields

c = picmi.constants
QE, MU0, KB = 1.602176634e-19, 4e-7 * math.pi, 1.602176634e-19  # eV -> J
M_D = 2.01410177811 * 1.66053906660e-27

a, n0, T = args.a, args.n0, args.T
nbg = args.nbg * n0
N_line = math.pi * a * a * n0
I_B = math.sqrt(8 * math.pi * N_line * 2 * T * KB / MU0)          # Bennett current (Te+Ti)
I = args.fB * I_B
B_a = MU0 * I_B / (4 * math.pi * a)                                 # B_theta(a) for equilibrium
rho_a = (n0 / 4 + nbg) * M_D
vA = B_a / math.sqrt(MU0 * rho_a)                                   # local v_A at r=a
vA_bennett = math.sqrt(4 * T * KB / M_D)
d_i = c.c / math.sqrt(n0 * QE**2 / (c.ep0 * M_D))
tA = a / vA
rmax, Lz = args.rmax_a * a, args.Lz_a * a
vth = math.sqrt(T * KB / M_D)
Vs = args.Vs * vA
t_end = args.tA * tA
nsteps = int(math.ceil(t_end / args.dt))

rng = np.random.default_rng(12345)
phis = rng.uniform(0, 2 * math.pi, 6)
seed = "+".join(f"cos({2*math.pi*(m+1)/Lz:.8e}*z+{phis[m]:.6f})" for m in range(6))
r_expr = "sqrt(x*x+y*y)"
dens = (f"({n0:.6e}/(1+({r_expr})**2/{a*a:.6e})**2)*(1+{args.eps}*({seed}))+{nbg:.6e}")
uz = f"{Vs:.6e}*min({r_expr}/{a:.6e},2.0)"

grid = picmi.CylindricalGrid(
    number_of_cells=[args.nr, args.nz], n_azimuthal_modes=1,
    lower_bound=[0.0, 0.0], upper_bound=[rmax, Lz],
    lower_boundary_conditions=["none", "periodic"],
    upper_boundary_conditions=["dirichlet", "periodic"],
    lower_boundary_conditions_particles=["none", "periodic"],
    upper_boundary_conditions_particles=["reflecting", "periodic"],
    warpx_max_grid_size=max(args.nr, args.nz), warpx_blocking_factor=8)

solver = picmi.HybridPICSolver(
    grid=grid, gamma=1.0, Te=T, n0=n0, n_floor=0.01 * nbg,
    plasma_resistivity=2.5e-8, plasma_hyper_resistivity=1e-13,
    substeps=args.substeps)

dist = picmi.AnalyticDistribution(
    density_expression=dens,
    momentum_expressions=[None, None, uz],
    warpx_momentum_spread_expressions=[f"{vth:.6e}", f"{vth:.6e}", f"{vth:.6e}"])
ions = picmi.Species(name="ions", charge="q_e", mass=M_D, initial_distribution=dist)

# The RZ build ignores parsed Bx/By grid functions (only Bz is read), so B_theta is
# written from python into the external-field multifab (component y = theta in RZ).
def bth_of_r(r):
    return MU0 * I / (2 * math.pi) * r / (r * r + a * a)


def load_B():
    dr_, dz_ = rmax / args.nr, Lz / args.nz
    for wr in (fields.BxFPExternalWrapper(), fields.BzFPExternalWrapper()):
        wr[...] = 0.0
    wy = fields.ByFPExternalWrapper()
    shp = np.asarray(wy[...]).shape
    nr_ = shp[0]
    r_ = (np.arange(nr_) + (0.5 if nr_ == args.nr else 0.0)) * dr_
    arr = np.broadcast_to(bth_of_r(r_)[:, None], shp[:2]).copy()
    if len(shp) == 3:
        arr = arr[..., None] * np.ones(shp[2])[None, None, :]
        arr[..., 1:] = 0.0
    wy[...] = arr


init_B = picmi.LoadInitialFieldFromPython(load_from_python=load_B, load_E=False, load_B=True)

sim = picmi.Simulation(solver=solver, time_step_size=args.dt, max_steps=nsteps,
                       verbose=0, particle_shape="linear", warpx_serialize_initial_conditions=True,
                       warpx_use_filter=True)
sim.add_species(ions, layout=picmi.PseudoRandomLayout(n_macroparticles_per_cell=args.ppc, grid=grid))
sim.add_applied_field(init_B)

dr, dz = rmax / args.nr, Lz / args.nz
rec = {"t": [], "a_mean": [], "amp_a": [], "amp_B": [], "vz_shear": [], "Bth_a_mean": []}


def snapshot():
    step = sim.extension.warpx.getistep(lev=0)
    t = step * args.dt
    rho = np.asarray(fields.RhoFPWrapper()[...])
    Bt = np.asarray(fields.ByFPWrapper()[...])
    if rho.ndim == 3:
        rho = rho[..., 0]
    if Bt.ndim == 3:
        Bt = Bt[..., 0]
    nr_ = rho.shape[0]
    r_n = np.arange(nr_) * dr
    n = rho / QE
    nex = np.clip(n - nbg, 0, None)
    w1 = (nex * r_n[:, None]).sum(0)
    w3 = (nex * r_n[:, None] ** 3).sum(0)
    aeff = np.sqrt(np.maximum(w3, 1e-300) / np.maximum(w1, 1e-300)) / math.sqrt(1.0)
    nzz = aeff.size - (1 if aeff.size > args.nz else 0)
    aeff = aeff[:nzz]
    Fa = np.abs(np.fft.rfft(aeff)) / nzz * 2
    off = 0.5 if Bt.shape[0] == args.nr else 0.0
    ia = min(int(round(a / dr - off)), Bt.shape[0] - 1)
    bt = Bt[ia, :nzz] if Bt.shape[1] > nzz else Bt[ia]
    Fb = np.abs(np.fft.rfft(bt)) / bt.size * 2
    rec["t"].append(t)
    rec["a_mean"].append(float(aeff.mean()))
    rec["amp_a"].append([float(x) for x in (Fa[1:9] / aeff.mean())])
    rec["amp_B"].append([float(x) for x in (Fb[1:9] / max(abs(bt.mean()), 1e-30))])
    rec["Bth_a_mean"].append(float(bt.mean()))


callbacks.installafterstep(lambda: snapshot() if sim.extension.warpx.getistep(lev=0) % args.n_diag == 0 else None)

t0 = time.time()
sim.initialize_inputs()
sim.initialize_warpx()
sim.step(nsteps)
wall = time.time() - t0

meta = dict(fB=args.fB, Vs_over_vA=args.Vs, n0=n0, nbg=nbg, T_eV=T, a=a, I_B=I_B, I=I,
            B_a=B_a, vA=vA, vA_bennett=vA_bennett, d_i=d_i, a_over_di=a / d_i, tA=tA,
            shear_rate=Vs / a, nr=args.nr, nz=args.nz, rmax=rmax, Lz=Lz, ppc=args.ppc,
            dt=args.dt, substeps=args.substeps, nsteps=nsteps, eps=args.eps,
            k_modes_a=[2 * math.pi * (m + 1) / Lz * a for m in range(8)], wall_s=wall)
os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
with open(args.out, "w") as f:
    json.dump({"meta": meta, "series": rec}, f)
print(json.dumps({k: meta[k] for k in ("fB", "Vs_over_vA", "I", "vA", "a_over_di", "tA", "nsteps", "wall_s")}))
