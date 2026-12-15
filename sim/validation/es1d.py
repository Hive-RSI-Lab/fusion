#!/usr/bin/env python3
"""1-D electrostatic PIC validation in WarpX: Langmuir-wave Landau damping and cold two-stream growth.

    python es1d.py --case landau --klam 0.5      # theory: omega/wp = 1.4156, gamma/wp = -0.1533
    python es1d.py --case twostream               # theory: gamma_max/wp = 1/sqrt(8) = 0.3536 at k v0/wp = sqrt(3/8)

One wavelength of the mode in a periodic box. Ions are a uniform, cold, gridded background with
mass 1e6 m_e (immobile on these time scales). The mode-1 Fourier amplitude of E_z is recorded every
step and fitted; result.json holds measured vs theory. Theory comes from sim/validation/theory.py.
"""
import argparse, math, os, sys
import numpy as np

sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simlab, theory
from pywarpx import picmi, callbacks, fields

ap = argparse.ArgumentParser()
ap.add_argument("--case", choices=["landau", "twostream"], default="landau")
ap.add_argument("--klam", type=float, default=0.5, help="k lambda_D (landau)")
ap.add_argument("--alpha", type=float, default=None, help="initial density perturbation")
ap.add_argument("--nz", type=int, default=64)
ap.add_argument("--ppc", type=int, default=None)
ap.add_argument("--wpdt", type=float, default=0.05, help="omega_p * dt")
ap.add_argument("--tmax", type=float, default=None, help="end time in 1/omega_p")
ap.add_argument("--load", choices=["quiet", "random"], default="quiet",
                help="landau electrons: quiet start (even positions, bit-reversed inverse-CDF Maxwellian) or random")
ap.add_argument("--out", default="result.json")
a = ap.parse_args()

n0 = 1.0e14                       # m^-3; the tests are scale-free in omega_p units
wp = math.sqrt(n0 * simlab.QE**2 / (simlab.EPS0 * simlab.ME))
Te_eV = 10.0
vth = math.sqrt(Te_eV * simlab.QE / simlab.ME)
lamD = vth / wp

if a.case == "landau":
    k = a.klam / lamD
    alpha = 0.01 if a.alpha is None else a.alpha
    ppc = a.ppc or 4000
    tmax = a.tmax or 40.0
    w_th, g_th = theory.landau_root(a.klam)
else:
    v0 = 0.05 * simlab.C          # beam speed; non-relativistic enough (gamma = 1.00125)
    k = math.sqrt(3.0 / 8.0) * wp / v0
    alpha = 1e-4 if a.alpha is None else a.alpha
    ppc = a.ppc or 256
    tmax = a.tmax or 40.0
    w_th, g_th = theory.two_stream_root(k * v0 / wp)
L = 2 * math.pi / k
dt = a.wpdt / wp
nsteps = int(round(tmax / a.wpdt))

grid = picmi.Cartesian1DGrid(number_of_cells=[a.nz], lower_bound=[0.0], upper_bound=[L],
                             lower_boundary_conditions=["periodic"], upper_boundary_conditions=["periodic"],
                             lower_boundary_conditions_particles=["periodic"],
                             upper_boundary_conditions_particles=["periodic"])
solver = picmi.ElectrostaticSolver(grid=grid, method="Multigrid", required_precision=1e-10)
sim = picmi.Simulation(solver=solver, time_step_size=dt, max_steps=nsteps, verbose=0,
                       particle_shape=2, **simlab.warpx_kwargs())

pert = f"(1+{alpha}*cos({k}*z))"
quiet = a.case == "landau" and a.load == "quiet"
if quiet:   # loaded from python after init with the electrons, so the init field solve sees no net charge
    ions = picmi.Species(particle_type=None, name="ions", charge="q_e", mass=1e6 * simlab.ME)
    sim.add_species(ions, layout=None)
else:
    ions = picmi.Species(particle_type=None, name="ions", charge="q_e", mass=1e6 * simlab.ME,
                         initial_distribution=picmi.UniformDistribution(density=n0))
    sim.add_species(ions, layout=picmi.GriddedLayout(n_macroparticle_per_cell=[64], grid=grid))
if a.case == "landau" and a.load == "quiet":
    e = picmi.Species(particle_type="electron", name="electrons")
    sim.add_species(e, layout=None)
elif a.case == "landau":
    u = vth  # picmi rms_velocity is u = gamma*v per axis
    e = picmi.Species(particle_type="electron", name="electrons",
                      initial_distribution=picmi.AnalyticDistribution(density_expression=f"{n0}*{pert}",
                                                                      rms_velocity=[u, u, u]))
    sim.add_species(e, layout=picmi.PseudoRandomLayout(n_macroparticles_per_cell=ppc, grid=grid))
else:
    u0 = v0 / math.sqrt(1 - (v0 / simlab.C) ** 2)
    for name, s in (("beam_p", +1), ("beam_m", -1)):
        b = picmi.Species(particle_type="electron", name=name,
                          initial_distribution=picmi.AnalyticDistribution(
                              density_expression=f"{0.5*n0}*(1+{s}*{alpha}*sin({k}*z))",
                              directed_velocity=[0, 0, s * u0]))
        sim.add_species(b, layout=picmi.GriddedLayout(n_macroparticle_per_cell=[ppc], grid=grid))

ts, amp, re_, im_ = [], [], [], []
step = [0]
zphase = None

def record():
    global zphase
    Ez = np.asarray(fields.EzWrapper()[...]).ravel()
    n = a.nz
    Ez = Ez[:n] if Ez.size > n else Ez
    if zphase is None:
        zphase = np.exp(-1j * 2 * np.pi * np.arange(n) / n)
    c = 2.0 * np.sum(Ez * zphase) / n
    ts.append(step[0] * a.wpdt); amp.append(abs(c)); re_.append(c.real); im_.append(c.imag)
    step[0] += 1

def quiet_electrons():
    """Birdsall-Langdon quiet start: N even positions, velocities from the Maxwellian inverse CDF taken in
    base-2 bit-reversed order, then the displacement z -> z - (alpha/k) sin kz for n0 (1 + alpha cos kz)."""
    from scipy.special import erfinv
    from pywarpx import particle_containers
    N = a.nz * ppc
    i = np.arange(N)
    rev = np.zeros(N)
    f, j = 0.5, i.copy()
    while j.any():
        rev += f * (j & 1); j >>= 1; f /= 2
    q = (rev + 0.5 / N) % 1.0
    uz = vth * math.sqrt(2) * erfinv(2 * q - 1)
    z0 = (i + 0.5) * L / N
    z = (z0 - (alpha / k) * np.sin(k * z0)) % L
    w = np.full(N, n0 * L / N)
    pc = particle_containers.ParticleContainerWrapper("electrons")
    pc.add_particles(z=z, ux=np.zeros(N), uy=np.zeros(N), uz=uz, w=w)
    Ni = a.nz * 64
    zi = (np.arange(Ni) + 0.5) * L / Ni
    particle_containers.ParticleContainerWrapper("ions").add_particles(
        z=zi, ux=np.zeros(Ni), uy=np.zeros(Ni), uz=np.zeros(Ni), w=np.full(Ni, n0 * L / Ni))

if quiet:
    sim.initialize_inputs(); sim.initialize_warpx()
    quiet_electrons()
callbacks.installafterstep(record)
sim.step(nsteps)

t = np.array(ts); A = np.array(amp); R = np.array(re_)
res = dict(load=a.load if a.case == "landau" else "gridded",case=a.case, k_lambda=a.klam if a.case == "landau" else None, alpha=alpha, nz=a.nz, ppc=ppc,
           wpdt=a.wpdt, tmax=tmax, theory=dict(omega=w_th, gamma=g_th))
if a.case == "landau":
    # The cos(kz) seed makes a standing wave: |E_k| = A0 exp(gamma t) |cos(omega t + phi)| peaks every half
    # period. Fit the peaks after the first plasma period (transient) down to 5x the late-time noise floor.
    noise = np.median(A[t > 0.75 * tmax])
    pk = simlab.peaks(t, A)
    pk = pk[(t[pk] > 2.0) & (A[pk] > 5 * noise)]
    cut = np.where(np.diff(A[pk]) > 0)[0]             # stop at the first peak that rises (noise or trapping)
    if len(cut): pk = pk[:cut[0] + 1]
    g, A0, r2 = simlab.fit_exp(t[pk], A[pk])
    w = math.pi / np.mean(np.diff(t[pk])) if len(pk) > 2 else float("nan")
    res.update(measured=dict(omega=w, gamma=g, r2=r2, n_peaks=int(len(pk)), noise_floor=float(noise),
                             fit_window=[float(t[pk][0]), float(t[pk][-1])] if len(pk) else None))
    res["checks"] = [simlab.check("omega/wp", w, w_th, rel_tol=0.02),
                     simlab.check("gamma/wp", g, g_th, rel_tol=0.10)]
else:
    # Linear growth window: before the first saturation (first time |E_k| reaches half its maximum),
    # with amplitude between 1e-4 and 1/30 of the saturated level.
    Amax = A.max(); i_sat = int(np.argmax(A >= 0.5 * Amax)); Asat = A[i_sat]
    m = (A > Asat * 1e-4) & (A < Asat / 30) & (t < t[i_sat])
    g, A0, r2 = simlab.fit_exp(t[m], A[m]) if m.sum() > 3 else (float("nan"),) * 3
    res.update(measured=dict(gamma=g, r2=r2, fit_window=[float(t[m][0]), float(t[m][-1])] if m.any() else None,
                             saturation_amplitude_ratio=float(Amax / A[1])))
    res["checks"] = [simlab.check("gamma/wp", g, g_th, rel_tol=0.05)]
res["passed"] = all(c["passed"] for c in res["checks"])
res["series"] = dict(t=t[::4], amp=A[::4])
simlab.write_result(a.out, res)
for c in res["checks"]:
    print(f"{c['name']}: measured {c['measured']:.4f} theory {c['expected']:.4f} rel err {c['rel_err']:.3f} "
          f"{'PASS' if c['passed'] else 'FAIL'}")
