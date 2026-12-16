# Validation record

Each test is a script in `validation/` that runs a code, writes a JSON with `measured`, `expected`,
tolerance and `passed` per check, and exits non-zero on a FAIL. `validation/test_validation.py` wraps
them for pytest (slow; run one at a time through `heavy`). Theory values are computed in
`validation/theory.py`, not copied from tables.

Codes: WarpX 26.12 (CPU build from conda-forge, double precision; the CUDA build is not finished yet,
so every WarpX number below is CPU), AthenaK (CUDA build, RTX 5060 Ti). Runs are from 2026-12-14.

A threshold marked *after first look* was set after seeing a first run; every other threshold was
written into the script before its first run.

## Summary

| Test | Code | Measured vs theory | Tolerance | Result |
|---|---|---|---|---|
| Landau damping, k lambda_D = 0.5, quiet start | WarpX 1-D ES | omega/wp 1.4199 vs 1.4157; gamma/wp -0.1526 vs -0.1534 | 2 %; 10 % | PASS |
| Landau damping, random start, alpha 0.05 | WarpX 1-D ES | omega 1.4015 vs 1.4157; gamma -0.1301 vs -0.1534 | 2 %; 10 % | FAIL (gamma, see note) |
| Cold two-stream growth | WarpX 1-D ES | gamma/wp 0.3587 vs 1/sqrt(8) = 0.3536 | 5 % | PASS |
| Mirror loss cone, R = 4 | WarpX 3-D test particles | loss fraction 0.1372 vs 1-sqrt(1-1/R) = 0.1340 | 3 binomial sigma (0.0072) | PASS |
| same, vs each particle's own pitch angle | | 0.1372 vs 0.1373 | 0.0023 | PASS |
| D-T beam-target, E_cm 5-400 keV (8 cells) | WarpX fusion module | yield / Bosch-Hale 0.969-1.021 | 4 sigma + 1 % per cell | PASS |
| D-T thermal, T 2-50 keV (5 cells) | WarpX fusion module | yield / Bosch-Hale 0.941-1.021, mean 0.993 | 4 sigma + 1 %; mean 4 sigma + 0.5 % | PASS |
| D(d,n)He-3 beam-target, E_cm 5-400 keV | WarpX fusion module | yield / Bosch-Hale 0.969-1.021, mean 1.002 | same | PASS |
| Bennett pinch hold, 10 t_A | WarpX hybrid-PIC RZ | a_eff drift 0.65 %, core n 1.4 %, profile 1.6 % RMS | 2 %, 4 %, 4 % | PASS |
| same, B_theta(a) drift | | 3.2 % (first above 2 % at 7.9 t_A) | 2 % | FAIL |
| Bennett control, I = 0.7 I_B (must expand) | | a_eff drift 31 % | > 3 x hold tolerance | PASS |
| Bennett pinch hold at a/dr 32, 512 ppc, GPU | WarpX hybrid-PIC RZ | a_eff 0.24 %, core n 0.80 %, B_theta(a) 0.81 %, profile 0.43 % RMS | 2 %, 4 %, 2 %, 4 % | PASS |
| same, control I = 0.7 I_B | | a_eff drift 32 % | > 3 x hold tolerance | PASS |
| MHD linear waves, PLM + RK2 | AthenaK | order 1.61-1.68 (fast, Alfven, slow, entropy) | >= 1.5 *after first look* | PASS |
| MHD linear waves, WENO-Z + RK3 | AthenaK | order 2.04-2.24, entropy 4.4 | >= 1.8 *after first look* | PASS |
| MHD linear waves, PPMX + RK3 | AthenaK | fast 2.53, Alfven 2.13, entropy 3.97, **slow -1.25** | >= 1.8 | FAIL (slow) |
| Orszag-Tang, N = 128-1024 | AthenaK | mass, energy, momentum change < 4e-16; div B < 3e-14; symmetry < 6e-8; L1 order 1.07 | 1e-11, 1e-5, 1e-4, >= 0.7 | PASS |
| Fusor model, collisions off | `runs/fusor_yield` | MC yield / closed-form integral, N = 20000: 0.995 (D2+, r0 30 mm), 1.004 (D2+, 45 mm), 1.003 (D+, 40 mm) | 3 % | PASS |

## Notes per test

**Landau damping** (`es1d.py --case landau`). One wavelength, nz 64, omega_p dt 0.05, to 40/omega_p.
With the default quiet start (alpha 0.01, 4000 ppc) both checks pass well inside tolerance. With a
random start at alpha 0.05 and 16000 ppc the damping rate came out 15 % low: the larger amplitude
brings in particle trapping (trapped-particle bounce rate omega_b = sqrt(alpha) omega_p, so 1/omega_b ~ 4.5/omega_p) and the noise floor is high
(5.5 in the run's units against 0.34 for the quiet start), so the fit window ends early. The script's
default is the quiet start; the random case is kept here as the failing setting.

**Two-stream** (`es1d.py --case twostream`): cold symmetric beams at k v0/omega_p = sqrt(3/8), the
fastest-growing mode. Growth 1.4 % above theory over 0.4-16.8/omega_p (R^2 0.98).

**Mirror** (`mirror.py`): 20000 isotropic 10 keV protons from the midplane, R = 4, rho/L_m = 0.014,
40 steps per throat gyro-period, 4 transit times. No collisions or self fields: this checks the pusher
and the adiabatic invariant, not a confined plasma.

**Fusion module** (`fusion_dt.py`): particles frozen, fields off, only binary fusion collisions act.
WarpX uses the same Bosch-Hale fits, so this checks the Monte-Carlo pairing, weights and frame
transforms, not the cross-section data.

**Bennett pinch** (`bennett.py`): D column, n0 1e23 m^-3, background 0.1 n0, T 1 keV, a 3 mm,
I_B 135 kA, nr 48 x nz 32 (a/dr = 16), 256 ppc, 10 Alfven times (1622 steps, 450 s CPU each).
a/rho_i = a/d_i = 2.95. The column holds; B_theta at r = a creeps up 3 % by 10 t_A, which fails the 2 %
tolerance. Read the hold as good to about 8 t_A at this resolution. The same deck on the GPU build
(25 s against 450 s): a_eff 0.71 %, core n 1.7 %, profile 2.0 % (all pass), B_theta(a) 4.5 % (fails, as
on the CPU), control 30.9 % (pass). At twice the resolution (nr 96 x nz 64, a/dr 32, 512 ppc, dt 2.5e-11 s,
40 field substeps; GPU, 102 s for the hold) every hold drift falls by 3 to 6 times and B_theta(a) creeps
only 0.81 %, so all checks pass: the creep at a/dr 16 is a resolution effect. Hybrid-PIC pinch runs
should use a/dr 32 where the result depends on holding the equilibrium past about 8 t_A. The box is short against the m=0
mode (Lz = 2a), so this tests the equilibrium, not m=0 stability.

**Linear waves** (`linwave.py`; Stone et al. 2008, ApJS 178, 137, sect. 8.2): amplitude 1e-6, HLLD,
grids 16-128 on 2:1:1. PPMX converges on the fast, Alfven and entropy waves, but the slow-wave error
*grows* from nx 32 to 128. Probes with amplitude 1e-4, the LLF solver and PPM4 show the same, while
WENO-Z on the same set-up converges at order 2. The density error dominates. Not diagnosed further;
**use `plm` or `wenoz` reconstruction with AthenaK for production runs** until it is.

**Orszag-Tang** (`orszag_tang.py`): no analytic solution, so this is a consistency check (conservation,
constrained-transport div B, point symmetry, self-convergence against the 1024^2 run), not a comparison
with published numbers. Wall time on the GPU at t = 0.5: 128^2 0.7 s, 256^2 1.7 s, 512^2 10.3 s,
1024^2 76.5 s.

**Fusor model** (`runs/fusor_yield/fusor_yield.py --no_coll`): with collisions off, ions born at a single
radius r0 oscillate through the grid until the transparency loss kills them; the beam-target yield
on the gas then has a closed form, which the Monte Carlo matches to 0.5 % at N = 20000, ds = 0.1 mm.
The closed form takes one species, so each case starts every ion as the same species. At N = 4000 the
seed-to-seed scatter is about 2.5 % (five seeds for D+: 0.983-1.046), too close to the 3 % tolerance,
so the test uses N = 20000 (about 1 minute for the three cases).

## Still open

- Re-run every WarpX test on the CUDA build once it finishes (`install.sh warpx`).
- A published Orszag-Tang comparison (cut through y = 0.3125 at t = 0.5) would make the MHD check external.
