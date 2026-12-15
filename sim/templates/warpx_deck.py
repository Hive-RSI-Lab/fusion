"""Template WarpX deck for the fusion sim lab: copy it, change the physics, submit with sim/run.py.

    python3 sim/run.py submit sim/templates/warpx_deck.py --cpu --quick           # seconds on the CPU build
    python3 sim/run.py submit my_deck.py --notify THREAD --timeout 3600 -- --nx 256   # GPU, with a board post at the end

What it does as shipped: a 2-D periodic electrostatic plasma (electrons + deuterons) with a small
cos(kx) density ripple, so the Langmuir wave rings at omega ~ omega_p sqrt(1 + 3 k^2 lambda_D^2).
Every step it records the field energy; at the end it writes result.json (the lab's convention:
inputs, measured values, wall time, and a 'resolution' note saying if the run is short or coarse).

Keep the conventions when you edit it:
  - pass **simlab.warpx_kwargs() to picmi.Simulation (caps the GPU memory arena on the shared card);
  - write numbers to result.json with simlab.write_result, never only to stdout;
  - say in 'resolution' what is under-resolved (cells per Debye length, particles per cell, run length).
"""
import argparse, math, os, sys, time
import numpy as np

sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")))
import simlab
from pywarpx import picmi, callbacks, fields

ap = argparse.ArgumentParser()
ap.add_argument("--n0", type=float, default=1e16, help="plasma density, m^-3")
ap.add_argument("--Te_eV", type=float, default=10.0)
ap.add_argument("--nx", type=int, default=64, help="cells per side (2-D, nx by nx)")
ap.add_argument("--ppc", type=int, default=16, help="macroparticles per cell per species")
ap.add_argument("--klam", type=float, default=0.3, help="k lambda_D of the seeded ripple")
ap.add_argument("--ripple", type=float, default=0.05, help="seeded density ripple, delta n / n")
ap.add_argument("--tmax", type=float, default=60.0, help="end time, 1/omega_p")
ap.add_argument("--out", default="result.json")
a = ap.parse_args()

wp = math.sqrt(a.n0 * simlab.QE**2 / (simlab.EPS0 * simlab.ME))
vth = math.sqrt(a.Te_eV * simlab.QE / simlab.ME)
lamD = vth / wp
k = a.klam / lamD
L = 2 * math.pi / k                      # one wavelength across the box
dx = L / a.nx
dt = 0.1 / wp
nsteps = int(a.tmax / 0.1)

grid = picmi.Cartesian2DGrid(number_of_cells=[a.nx, a.nx], lower_bound=[0, 0], upper_bound=[L, L],
                             lower_boundary_conditions=["periodic"] * 2, upper_boundary_conditions=["periodic"] * 2,
                             lower_boundary_conditions_particles=["periodic"] * 2,
                             upper_boundary_conditions_particles=["periodic"] * 2)
solver = picmi.ElectrostaticSolver(grid=grid, method="Multigrid", required_precision=1e-8)
sim = picmi.Simulation(solver=solver, time_step_size=dt, max_steps=nsteps, verbose=0,
                       particle_shape=1, **simlab.warpx_kwargs())

u = vth
elec = picmi.Species(particle_type="electron", name="electrons",
                     initial_distribution=picmi.AnalyticDistribution(
                         density_expression=f"{a.n0}*(1+{a.ripple}*cos({k}*x))", rms_velocity=[u, u, u]))
ions = picmi.Species(particle_type="D", charge_state=1, name="deuterons",
                     initial_distribution=picmi.UniformDistribution(density=a.n0))
for s in (elec, ions):
    sim.add_species(s, layout=picmi.PseudoRandomLayout(n_macroparticles_per_cell=a.ppc, grid=grid))

t, WE = [], []
def record():
    n = a.nx   # staggered arrays carry a guard node on some axes; keep n by n
    Ex = np.asarray(fields.ExWrapper()[...])[:n, :n]; Ez = np.asarray(fields.EzWrapper()[...])[:n, :n]
    WE.append(0.5 * simlab.EPS0 * float(np.sum(Ex**2 + Ez**2)) * dx * dx)
    t.append(len(t) * 0.1)
callbacks.installafterstep(record)

t0 = time.time()
sim.step(nsteps)
wall = time.time() - t0

# Langmuir frequency from the field-energy oscillation (W_E rings at 2 omega)
t, WE = np.array(t), np.array(WE)
f = np.fft.rfftfreq(len(WE), 0.1)
spec = abs(np.fft.rfft(WE - WE.mean()))
spec[f < 0.5 / (2 * math.pi)] = 0
w_meas = math.pi * f[np.argmax(spec)]    # 2 pi f / 2
w_bg = math.sqrt(1 + 3 * a.klam**2)       # Bohm-Gross, omega/omega_p
res = dict(inputs=vars(a), wall_s=wall, steps=nsteps,
           checks=[simlab.check("Langmuir omega/omega_p (Bohm-Gross)", w_meas, w_bg, rel_tol=0.1)],
           resolution=f"dx/lambda_D = {dx/lamD:.2f}, {a.ppc} ppc, {a.tmax:.0f}/omega_p; "
                      f"frequency resolution {math.pi/(a.tmax):.2f} omega_p, so the check is coarse")
res["passed"] = all(c["passed"] for c in res["checks"])
simlab.write_result(a.out, res)
print(f"omega/omega_p measured {w_meas:.3f}, Bohm-Gross {w_bg:.3f}; wall {wall:.1f} s")
