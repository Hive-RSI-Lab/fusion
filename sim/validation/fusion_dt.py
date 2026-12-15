#!/usr/bin/env python3
"""WarpX nuclear-fusion module, D-T and D(d,n)He-3, against Bosch & Hale (1992).

Two cases, both 1-D, no fields, particles frozen (do_not_push), so only the binary fusion collision acts:
  --case beam     one deuteron beam energy per cell on a tritium target at rest; the alpha (He-4) weight
                  made in each cell over the run is compared with n_D n_T sigma(E_cm) v_rel dz t.
                  With --reaction ddn the beam is deuterium on a second, resting deuterium species (beam-target
                  D-D as in a fusor) and the product counted is He-3 from the D(d,n)He-3 branch.
  --case thermal  (D-T only) Maxwellian D and T at temperature T; the alpha weight is compared with
                  n_D n_T <sigma v>(T) L t (Bosch-Hale reactivity fit).
The products are made with a huge event multiplier that WarpX caps per pair (it lowers the multiplier until the per-pair
probability is probability_target_value and divides product weights by it), so the alpha weight is an unbiased
estimate of the physical yield; its statistical error is sqrt(sum w^2)/sum w over the alpha macroparticles.
Tolerance per cell: 4 sigma (statistical) + 1 %; for the mean over cells 4 sigma + 0.5 %. WarpX uses the same
Bosch-Hale fits, so this checks the Monte-Carlo pairing, weights, frame transforms and (thermal) the sampling of
relative velocities, not the nuclear data.
"""
import argparse, math, os, sys
import numpy as np
sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simlab, theory
import pywarpx
import warnings
from pywarpx import picmi, particle_containers
warnings.filterwarnings("ignore", message=".*is deprecated.*")

ap = argparse.ArgumentParser()
ap.add_argument("--case", choices=["beam", "thermal"], default="beam")
ap.add_argument("--reaction", choices=["dt", "ddn"], default="dt", help="dt, or ddn = D(d,n)He-3 beam-target")
ap.add_argument("--Ecm", default="5,10,20,40,64,100,200,400", help="beam case: CM energies, keV (one per cell)")
ap.add_argument("--T_keV", default="10", help="thermal case: temperature(s), keV (one per cell)")
ap.add_argument("--n", type=float, default=1e20, help="D and T density, m^-3")
ap.add_argument("--ppc", type=int, default=4000, help="macroparticles per cell per species")
ap.add_argument("--steps", type=int, default=1000)
ap.add_argument("--ptarget", type=float, default=0.002, help="fusion probability_target_value; "
                "the yield is biased low by (1-exp(-p))/p, 1 %% at 0.02, 0.1 %% at the default 0.002")
ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--out", default="result.json")
a = ap.parse_args()
if a.reaction == "ddn" and a.case != "beam":
    sys.exit("--reaction ddn supports --case beam only")
DD = a.reaction == "ddn"

mD, mT = simlab.M_D - simlab.ME, simlab.M_T - simlab.ME      # nuclear masses (as WarpX's species_type uses)
if DD:
    mT = mD                                    # the target is the resting deuterium species
mu = mD * mT / (mD + mT)
keV = 1e3 * simlab.QE
c = simlab.C
levels = [float(x) for x in (a.Ecm if a.case == "beam" else a.T_keV).split(",")]
ncell = len(levels)
dz = 1e-3
L = ncell * dz
dt = 1e-9
rng = np.random.default_rng(a.seed)

grid = picmi.Cartesian1DGrid(number_of_cells=[ncell], lower_bound=[0.0], upper_bound=[L],
                             lower_boundary_conditions=["periodic"], upper_boundary_conditions=["periodic"],
                             lower_boundary_conditions_particles=["periodic"],
                             upper_boundary_conditions_particles=["periodic"], warpx_max_grid_size=ncell)
sim = picmi.Simulation(solver=None, grid=grid, time_step_size=dt, max_steps=a.steps, verbose=0,
                       particle_shape=1, warpx_random_seed=a.seed, **simlab.warpx_kwargs())
names = ["d", "t", "prod", "n"]
for nm in names:
    sim.add_species(picmi.Species(particle_type="unspecified", name=nm, mass=1.0, charge=0.0), layout=None)
sim.initialize_inputs()
for nm, st in zip(names, ["deuterium", "deuterium" if DD else "tritium", "helium3" if DD else "alpha", "neutron"]):
    sp = pywarpx.Particles.particles_list[[s.instancename for s in pywarpx.Particles.particles_list].index(nm)]
    sp.species_type = st
    sp.mass = None
    sp.charge = None
    sp.do_not_push = 1
    sp.do_not_deposit = 1
col = pywarpx.Collisions.newcollision("dtf")
col.type = "nuclearfusion"
col.species = ["d", "t"]
col.product_species = ["prod", "n"]
col.event_multiplier = 1e50                # capped back down per pair so the probability is ~ptarget
col.probability_target_value = a.ptarget
col.create_products = 1
pywarpx.collisions.collision_names = ["dtf"]
sim.initialize_warpx()

w = a.n * dz / a.ppc                       # 1-D: weight = number per m^2 of transverse area
zs, uzs, uxs, uys, zt, uxt, uyt, uzt = [], [], [], [], [], [], [], []
for i, lev in enumerate(levels):
    z0 = i * dz + rng.uniform(0, dz, a.ppc)
    z1 = i * dz + rng.uniform(0, dz, a.ppc)
    if a.case == "beam":
        # T at rest, D moving: relativistic CM kinetic energy Ecm -> lab D momentum
        Mi = mD + mT
        s = (Mi * c**2 + lev * keV) ** 2                      # invariant mass^2 (c^4 units, J^2)
        ED = (s - (mD * c**2) ** 2 - (mT * c**2) ** 2) / (2 * mT * c**2)
        pD = math.sqrt(ED**2 - (mD * c**2) ** 2) / c
        uzs.append(np.full(a.ppc, pD / mD)); uxs.append(np.zeros(a.ppc)); uys.append(np.zeros(a.ppc))
        uxt.append(np.zeros(a.ppc)); uyt.append(np.zeros(a.ppc)); uzt.append(np.zeros(a.ppc))
    else:
        for m_, U in ((mD, (uxs, uys, uzs)), (mT, (uxt, uyt, uzt))):
            vth = math.sqrt(lev * keV / m_)
            for comp in U:
                comp.append(rng.normal(0, vth, a.ppc))
    zs.append(z0); zt.append(z1)
cat = np.concatenate
particle_containers.ParticleContainerWrapper("d").add_particles(z=cat(zs), ux=cat(uxs), uy=cat(uys), uz=cat(uzs), w=w)
particle_containers.ParticleContainerWrapper("t").add_particles(z=cat(zt), ux=cat(uxt), uy=cat(uyt), uz=cat(uzt), w=w)

sim.step(a.steps)
pc = particle_containers.ParticleContainerWrapper("prod")
zp = cat([np.asarray(x) for x in pc.get_particle_z()]) if pc.get_particle_count() else np.zeros(0)
wp = cat([np.asarray(x) for x in pc.get_particle_weight()]) if pc.get_particle_count() else np.zeros(0)
nn = particle_containers.ParticleContainerWrapper("n").get_particle_count()
t = a.steps * dt

rows, checks = [], []
for i, lev in enumerate(levels):
    m = (zp >= i * dz) & (zp < (i + 1) * dz)
    Wm, Nm = float(wp[m].sum()), int(m.sum())
    if a.case == "beam":
        Ecm = lev * keV
        vrel = math.sqrt(2 * Ecm / mu)                         # non-relativistic, beta ~ 0.02 at 400 keV
        sig = theory.bosch_hale_ddn_sigma(lev) if DD else theory.bosch_hale_dt_sigma(lev)
        rate = float(sig) * vrel
        label = f"beam-target {'He-3 (D(d,n))' if DD else 'alpha'} yield, E_cm = {lev:g} keV"
    else:
        rate = float(theory.bosch_hale_dt_reactivity(lev))
        label = f"thermal alpha yield, T = {lev:g} keV"
    expect = a.n * a.n * rate * dz * t
    # events carry unequal weights (the multiplier is set per pair), so the error comes from sum(w^2), not N
    rel_sig = math.sqrt(float((wp[m] ** 2).sum())) / Wm if Wm > 0 else 1.0
    rows.append(dict(level=lev, alpha_macro=Nm, alpha_weight=Wm, expected=expect, ratio=Wm / expect, rel_sigma=rel_sig))
    ck = simlab.check(label, Wm / expect, 1.0, abs_tol=4 * rel_sig + 0.01)
    if Nm < 100:                               # too few alphas to say anything: fail, never pass by default
        ck["passed"] = False; ck["note"] = "fewer than 100 alpha macroparticles"
    checks.append(ck)

ratios = np.array([r["ratio"] for r in rows]); sig_mean = math.sqrt(sum(r["rel_sigma"] ** 2 for r in rows)) / len(rows)
mean_ck = simlab.check("mean ratio over all cells", float(ratios.mean()), 1.0, abs_tol=4 * sig_mean + 0.005)
if min(r["alpha_macro"] for r in rows) < 100:
    mean_ck["passed"] = False
checks.append(mean_ck)
res = dict(case=a.case, reaction=a.reaction, n=a.n, ppc=a.ppc, steps=a.steps, dt=dt, dz=dz, ptarget=a.ptarget,
           neutron_macro=int(nn), alpha_macro=int(len(zp)), cells=rows, checks=checks,
           passed=all(c["passed"] for c in checks),
           note="ratio = WarpX alpha weight / (n_D n_T rate dz t); rate = sigma v_rel (beam) or <sigma v> (thermal)")
simlab.write_result(a.out, res)
for r, c_ in zip(rows, checks):
    print(f"{c_['name']}: ratio {r['ratio']:.4f} +- {r['rel_sigma']:.4f} ({r['alpha_macro']} alphas) "
          f"{'PASS' if c_['passed'] else 'FAIL'}")
print(f"mean ratio {mean_ck['measured']:.4f} +- {sig_mean:.4f} {'PASS' if mean_ck['passed'] else 'FAIL'}")
print("PASSED" if res["passed"] else "FAILED")
