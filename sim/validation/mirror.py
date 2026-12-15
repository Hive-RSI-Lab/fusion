#!/usr/bin/env python3
"""Magnetic-mirror loss cone, WarpX 3-D test particles (no self fields, Boris pusher).

B_z = B0 [1 + (R-1) z^2/Lm^2], B_x,y = -(x,y)/2 dB_z/dz (div B = 0). Isotropic mono-energetic protons start
at the mirror midplane; the throats at z = +-Lm are absorbing. A particle is lost when sin^2(theta) <
B_start/B_max, so the isotropic loss fraction is 1 - sqrt(1 - 1/R) (R = 4: 0.1340).
Checks: measured loss fraction vs (a) that formula, within 3 binomial sigma, and (b) the per-particle
prediction from each particle's own pitch angle (adiabatic-invariant check, exact sample, no sampling noise).
"""
import argparse, math, os, sys
import numpy as np
sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simlab, theory
from pywarpx import picmi, particle_containers

ap = argparse.ArgumentParser()
ap.add_argument("--R", type=float, default=4.0)
ap.add_argument("--B0", type=float, default=1.0, help="midplane field, T")
ap.add_argument("--Lm", type=float, default=1.0, help="midplane-to-throat length, m")
ap.add_argument("--E_keV", type=float, default=10.0)
ap.add_argument("--N", type=int, default=20000)
ap.add_argument("--steps_per_gyro", type=int, default=40, help="steps per gyro-period at the throat")
ap.add_argument("--transits", type=float, default=4.0, help="run time in midplane-to-throat transit times")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--out", default="result.json")
a = ap.parse_args()

m, q = simlab.MP, simlab.QE
v = math.sqrt(2 * a.E_keV * 1e3 * q / m)
rho = m * v / (q * a.B0)
dt = 2 * math.pi * m / (q * a.B0 * a.R) / a.steps_per_gyro
tmax = a.transits * a.Lm / v
nsteps = int(math.ceil(tmax / dt))

rng = np.random.default_rng(a.seed)
mu = rng.uniform(-1, 1, a.N)                 # cos(pitch angle), isotropic
ph = rng.uniform(0, 2 * math.pi, a.N)
st = np.sqrt(1 - mu**2)
vx, vy, vz = v * st * np.cos(ph), v * st * np.sin(ph), v * mu
g = 1 / math.sqrt(1 - (v / simlab.C) ** 2)

W = 4 * rho
grid = picmi.Cartesian3DGrid(number_of_cells=[8, 8, 32], lower_bound=[-W, -W, -a.Lm], upper_bound=[W, W, a.Lm],
                             lower_boundary_conditions=["open"] * 3, upper_boundary_conditions=["open"] * 3,
                             lower_boundary_conditions_particles=["absorbing"] * 3,
                             upper_boundary_conditions_particles=["absorbing"] * 3)
sim = picmi.Simulation(solver=None, grid=grid, time_step_size=dt, max_steps=nsteps, verbose=0,
                       particle_shape=1, **simlab.warpx_kwargs())
p = picmi.Species(particle_type="proton", name="p", initial_distribution=picmi.ParticleListDistribution(
    x=np.zeros(a.N), y=np.zeros(a.N), z=np.zeros(a.N), ux=g * vx, uy=g * vy, uz=g * vz, weight=np.ones(a.N)))
sim.add_species(p, layout=None)
k = a.B0 * (a.R - 1) / a.Lm**2
sim.add_applied_field(picmi.AnalyticAppliedField(Bx_expression=f"-x*{k}*z", By_expression=f"-y*{k}*z",
                                                 Bz_expression=f"{a.B0}+{k}*z*z"))
sim.initialize_inputs(); sim.initialize_warpx()
pc = particle_containers.ParticleContainerWrapper("p")
n0 = pc.get_particle_count()
sim.step(nsteps)
n1 = pc.get_particle_count()

f_meas = 1 - n1 / n0
f_th = theory.mirror_loss_fraction(a.R)
sig = math.sqrt(f_th * (1 - f_th) / a.N)
# Exact-sample prediction: B at the start point is B0 (particles start on axis); B_max = R B0 on axis. Off-axis
# gyration (r ~ 2 rho) raises |B| at the throat by (1 + (k r Lm / (R B0))^2 / 2) - include it as a band.
f_samp = float(np.mean(st**2 < 1 / a.R))
rmax = 2 * rho
dB = 0.5 * (k * rmax * a.Lm / (a.R * a.B0)) ** 2
f_samp_hi = float(np.mean(st**2 < (1 + dB) / a.R))
res = dict(R=a.R, B0=a.B0, Lm=a.Lm, E_keV=a.E_keV, N=a.N, rho_over_Lm=rho / a.Lm, dt=dt, nsteps=nsteps,
           measured=dict(loss_fraction=f_meas, lost=int(n0 - n1)),
           theory=dict(isotropic=f_th, binomial_sigma=sig, this_sample=f_samp, this_sample_offaxis=f_samp_hi))
res["checks"] = [simlab.check("loss fraction vs 1-sqrt(1-1/R)", f_meas, f_th, abs_tol=3 * sig),
                 simlab.check("loss fraction vs this sample's pitch angles", f_meas, f_samp,
                              abs_tol=max(f_samp_hi - f_samp, 0) + 5.0 / a.N)]   # off-axis band + a few edge particles
res["passed"] = all(c["passed"] for c in res["checks"])
simlab.write_result(a.out, res)
for c in res["checks"]:
    print(f"{c['name']}: measured {c['measured']:.4f} theory {c['expected']:.4f} "
          f"tol {c['abs_tol']:.4f} {'PASS' if c['passed'] else 'FAIL'}")
