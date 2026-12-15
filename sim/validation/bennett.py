#!/usr/bin/env python3
"""Bennett pinch equilibrium hold, WarpX hybrid-PIC (kinetic D ions, isothermal fluid electrons), RZ m=0.

Deuterium Bennett column n(r) = n0/(1+r^2/a^2)^2 + n_bg, Te = Ti = T, periodic in z, ions at rest
(the electrons carry the current). B_theta = mu0 I/(2 pi) r/(r^2+a^2) with the Bennett current
mu0 I_B^2/(8 pi) = N k (Te+Ti), N = pi a^2 n0. With I = I_B this is an exact equilibrium of the hybrid model:
the ions are a Maxwellian in the self-consistent E_r (Boltzmann), the electrons balance J x B - grad p_e.

  hold    : I = I_B.  The z-averaged column must stay put: a_eff, the core density and B_theta(a) within
            tolerance of their t=0 values over the run, and the radial profile within a few % RMS.
  control : I = fB I_B (default 0.7), a 30 % current deficit. The column is pressure-overbalanced and must
            expand; the same diagnostics must show a drift well outside the hold tolerances (this shows the
            test can fail).
  both    : runs both in subprocesses (one WarpX instance per process) and merges the result.

The run is short against the m=0 instability (a/rho_i ~ 3, strong FLR; the sfs-pinch Stage C runs saw
gamma t_A <= 0.18) and no seed is applied, so over ~10 t_A the z-average is a clean equilibrium test.
Deck based on research/novel/r2/sfs-pinch/src/stage_c_warpx.py.
"""
import argparse, json, math, os, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(HERE, "..", "lib")))
import simlab

ap = argparse.ArgumentParser()
ap.add_argument("--case", default="both", choices=["hold", "control", "both"])
ap.add_argument("--fB", type=float, default=0.7, help="current factor for the control case")
ap.add_argument("--n0", type=float, default=1e23)
ap.add_argument("--T", type=float, default=1000.0, help="Te = Ti, eV")
ap.add_argument("--a", type=float, default=3e-3)
ap.add_argument("--nbg", type=float, default=0.1, help="background density / n0")
ap.add_argument("--nr", type=int, default=48)
ap.add_argument("--nz", type=int, default=32)
ap.add_argument("--rmax_a", type=float, default=3.0)
ap.add_argument("--ppc", type=int, default=256)
ap.add_argument("--tA", type=float, default=10.0, help="run length in a/v_A")
ap.add_argument("--dt", type=float, default=5e-11)
ap.add_argument("--substeps", type=int, default=20)
ap.add_argument("--n_diag", type=int, default=20)
ap.add_argument("--tol_a", type=float, default=0.02, help="hold tolerance on a_eff and B_theta(a), relative")
ap.add_argument("--tol_core", type=float, default=0.04, help="hold tolerance on the core density, relative")
ap.add_argument("--tol_prof", type=float, default=0.04, help="hold tolerance on the RMS profile change / n0")
ap.add_argument("--out", default="result.json")
A = ap.parse_args()

if A.case == "both":
    outs = {}
    for case in ("hold", "control"):
        o = os.path.splitext(os.path.abspath(A.out))[0] + f"_{case}.json"
        argv = [a for a in sys.argv[1:]]
        i = argv.index("--case") if "--case" in argv else None
        if i is not None:
            del argv[i:i + 2]
        argv = [x for j, x in enumerate(argv) if not (x == "--out" or (j > 0 and argv[j - 1] == "--out"))]
        subprocess.run([sys.executable, os.path.abspath(__file__), *argv, "--case", case, "--out", o], check=True)
        outs[case] = json.load(open(o))
    h, c = outs["hold"], outs["control"]
    checks = list(h["checks"])
    # sensitivity: the control drift must exceed 3x the hold tolerance on a_eff
    drift_c = c["drift"]["a_eff_max"]
    checks.append(dict(name=f"control (I = {c['fB']} I_B) a_eff drift exceeds 3x hold tolerance",
                       measured=drift_c, expected=3 * A.tol_a, rel_err=None, rel_tol=None, abs_tol=None,
                       passed=bool(drift_c > 3 * A.tol_a)))
    simlab.write_result(A.out, dict(test="bennett", hold=h, control=c, checks=checks,
                                    passed=all(x["passed"] for x in checks),
                                    note=h["note"]))
    for x in checks:
        print(("PASS " if x["passed"] else "FAIL ") + x["name"], x["measured"], x["expected"])
    sys.exit(0 if all(x["passed"] for x in checks) else 1)

from pywarpx import picmi, callbacks, fields

QE, MU0 = simlab.QE, simlab.MU0
M_D = simlab.M_D
fB = 1.0 if A.case == "hold" else A.fB
a, n0, T = A.a, A.n0, A.T
nbg = A.nbg * n0
N_line = math.pi * a * a * n0
I_B = math.sqrt(8 * math.pi * N_line * 2 * T * QE / MU0)
I = fB * I_B
B_a = MU0 * I_B / (4 * math.pi * a)
vA = B_a / math.sqrt(MU0 * (n0 / 4 + nbg) * M_D)
tA = a / vA
vth = math.sqrt(T * QE / M_D)
omega_ci = QE * B_a / M_D
rho_i = vth / omega_ci
d_i = simlab.C / math.sqrt(n0 * QE**2 / (simlab.EPS0 * M_D))
rmax = A.rmax_a * a
dr = rmax / A.nr
Lz = A.nz * dr                       # square cells
nsteps = int(math.ceil(A.tA * tA / A.dt))

r_expr = "sqrt(x*x+y*y)"
dens = f"{n0:.6e}/(1+({r_expr})**2/{a*a:.6e})**2+{nbg:.6e}"

grid = picmi.CylindricalGrid(
    number_of_cells=[A.nr, A.nz], n_azimuthal_modes=1,
    lower_bound=[0.0, 0.0], upper_bound=[rmax, Lz],
    lower_boundary_conditions=["none", "periodic"],
    upper_boundary_conditions=["dirichlet", "periodic"],
    lower_boundary_conditions_particles=["none", "periodic"],
    upper_boundary_conditions_particles=["reflecting", "periodic"],
    warpx_max_grid_size=max(A.nr, A.nz), warpx_blocking_factor=8)
solver = picmi.HybridPICSolver(grid=grid, gamma=1.0, Te=T, n0=n0, n_floor=0.01 * nbg,
                               plasma_resistivity=2.5e-8, plasma_hyper_resistivity=1e-13,
                               substeps=A.substeps)
dist = picmi.AnalyticDistribution(density_expression=dens,
                                  warpx_momentum_spread_expressions=[f"{vth:.6e}"] * 3)
ions = picmi.Species(name="ions", charge="q_e", mass=M_D, initial_distribution=dist)


def bth(r):
    return MU0 * I / (2 * math.pi) * r / (r * r + a * a)


def load_B():
    # the RZ build ignores parsed Bx/By, so B_theta (component y in RZ) is written from python
    for wr in (fields.BxFPExternalWrapper(), fields.BzFPExternalWrapper()):
        wr[...] = 0.0
    wy = fields.ByFPExternalWrapper()
    shp = np.asarray(wy[...]).shape
    r_ = (np.arange(shp[0]) + (0.5 if shp[0] == A.nr else 0.0)) * dr
    arr = np.broadcast_to(bth(r_)[:, None], shp[:2]).copy()
    if len(shp) == 3:
        arr = arr[..., None] * np.ones(shp[2])[None, None, :]
        arr[..., 1:] = 0.0
    wy[...] = arr


sim = picmi.Simulation(solver=solver, time_step_size=A.dt, max_steps=nsteps, verbose=0,
                       particle_shape="linear", warpx_serialize_initial_conditions=True,
                       warpx_use_filter=True, **simlab.warpx_kwargs())
sim.add_species(ions, layout=picmi.PseudoRandomLayout(n_macroparticles_per_cell=A.ppc, grid=grid))
sim.add_applied_field(picmi.LoadInitialFieldFromPython(load_from_python=load_B, load_E=False, load_B=True))

rec = dict(t=[], a_eff=[], n_core=[], Bth_a=[])
prof = {}


def snapshot(force=False):
    step = sim.extension.warpx.getistep(lev=0)
    if not force and step % A.n_diag and step != 1:   # rho is deposited from step 1 on
        return
    rho = np.asarray(fields.RhoFPWrapper()[...])
    Bt = np.asarray(fields.ByFPWrapper()[...])
    rho = rho[..., 0] if rho.ndim == 3 else rho
    Bt = Bt[..., 0] if Bt.ndim == 3 else Bt
    n = (rho / QE)[:, :A.nz].mean(1)                   # z-averaged, nodal in r
    r_n = np.arange(n.size) * dr
    nex = np.clip(n - nbg, 0, None)
    w = r_n <= rmax - 2 * dr                           # the wall nodes carry a deposition artefact
    aeff = math.sqrt((nex * r_n**3)[w].sum() / (nex * r_n)[w].sum())
    core = n[r_n <= 0.5 * a].mean()
    off = 0.5 if Bt.shape[0] == A.nr else 0.0
    ia = int(round(a / dr - off))
    prof["r_B"] = (ia + off) * dr
    rec["t"].append(step * A.dt / tA)
    rec["a_eff"].append(aeff)
    rec["n_core"].append(float(core))
    rec["Bth_a"].append(float(Bt[ia, :A.nz].mean()))
    prof["last"] = n.copy()
    prof.setdefault("first", n.copy())
    prof["r"] = r_n


callbacks.installafterstep(snapshot)
t0 = time.time()
sim.initialize_inputs()
sim.initialize_warpx()
sim.step(nsteps)
wall = time.time() - t0

# analytic references for the t=0 load (truncated at rmax, nodal sums like the diagnostic)
r_n = prof["r"]
n_an = n0 / (1 + r_n**2 / a**2) ** 2
w = r_n <= rmax - 2 * dr
aeff_an = math.sqrt((n_an * r_n**3)[w].sum() / (n_an * r_n)[w].sum())
core_an = (n_an + nbg)[r_n <= 0.5 * a].mean()
Bth_an = bth(prof["r_B"])

aeff = np.array(rec["a_eff"]); core = np.array(rec["n_core"]); Bta = np.array(rec["Bth_a"])
inner = r_n <= 2 * a
drift = dict(a_eff_max=float(np.max(np.abs(aeff / aeff[0] - 1))),
             a_eff_end=float(aeff[-1] / aeff[0] - 1),
             n_core_max=float(np.max(np.abs(core / core[0] - 1))),
             Bth_a_max=float(np.max(np.abs(Bta / Bta[0] - 1))),
             prof_rms=float(np.sqrt(np.mean(((prof["last"] - prof["first"])[inner] / n0) ** 2))))

checks = [simlab.check("t=0 load: a_eff (m)", aeff[0], aeff_an, rel_tol=0.03),
          simlab.check("t=0 load: core density (m^-3)", core[0], core_an, rel_tol=0.05),
          simlab.check("t=0 load: B_theta(a) (T)", Bta[0], Bth_an, rel_tol=0.01)]
if A.case == "hold":
    checks += [simlab.check(f"hold: max |a_eff/a_eff(0)-1| over {A.tA:g} t_A", drift["a_eff_max"], 0, abs_tol=A.tol_a),
               simlab.check(f"hold: max |n_core/n_core(0)-1| over {A.tA:g} t_A", drift["n_core_max"], 0, abs_tol=A.tol_core),
               simlab.check(f"hold: max |B_theta(a)/B_theta(a,0)-1| over {A.tA:g} t_A", drift["Bth_a_max"], 0, abs_tol=A.tol_a),
               simlab.check("hold: RMS profile change (r<2a) / n0, end vs start", drift["prof_rms"], 0, abs_tol=A.tol_prof)]

note = (f"RZ m=0 hybrid-PIC, nr={A.nr} nz={A.nz} (a/dr={a/dr:.1f}), ppc={A.ppc}, {A.tA:g} t_A = {nsteps} steps. "
        f"a/rho_i={a/rho_i:.2f}, a/d_i={a/d_i:.2f}. Short run against the m=0 mode: tests the equilibrium, "
        "not m=0 stability.")
res = dict(case=A.case, fB=fB, n0=n0, nbg=nbg, T_eV=T, a=a, I_B=I_B, I=I, B_a=B_a, vA=vA, tA=tA,
           rho_i=rho_i, d_i=d_i, nr=A.nr, nz=A.nz, dr=dr, Lz=Lz, ppc=A.ppc, dt=A.dt, substeps=A.substeps,
           nsteps=nsteps, wall_s=wall, series=rec, drift=drift,
           profile=dict(r=r_n, start=prof["first"], end=prof["last"], analytic=n_an + nbg),
           checks=checks, passed=all(x["passed"] for x in checks), note=note)
simlab.write_result(A.out, res)
for x in checks:
    print(("PASS " if x["passed"] else "FAIL ") + x["name"], x["measured"], x["expected"])
print(json.dumps(dict(case=A.case, drift=drift, wall_s=round(wall, 1), nsteps=nsteps)))
