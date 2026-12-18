# m = 0 stability of a sheared-flow Z-pinch (hybrid-PIC, first look)

**Three seeds per shear on two grids. The runs show smaller ripples with increasing shear through 13 t_A. They cannot establish a stability threshold.**

Question (`research/novel/r1/SUMMARY.md`, rank 1): does axial flow shear hold down the sausage mode of a Bennett
pinch when the ions are kinetic? Not settled here.

```
heavy timeout 3600 ../../../.envs/warpx/bin/python sfs_m0.py --I_kA 450 --Vs 0.2 --seed 2 --out I450_Vs0.2_s2.json  # 15-27 min CPU, 4 threads
OMP_NUM_THREADS=2 ../../../.envs/warpx/bin/python collect.py I450_Vs*.json > tables.md   # results.json and tables.md
../../../.envs/warpx/bin/python linear_m0.py --selftest         # checks of the ideal-MHD solver
```

Set-up of the runs:
- Bennett pinch, a = 1 mm, 450 kA, Te = Ti = 1 keV, D ions, background density 0.01 n0. The ion gyro-radius is a/9.85.
- Flow u_z = Vs·v_A·min(r/a, 2). Times are in t_A = a/v_A = 2.33 ns, with v_A taken at r = a.
- Box 4a long and 4a in radius, 64 × 64 cells (a/dr = 16), 256 ions per cell, 15 t_A = 2400 steps.
- Modes 1 to 4 are seeded at 0.5 % of the radius each. Modes 5 to 8 start from particle noise.
- Ions are kinetic and electrons an isothermal fluid. `linear_m0.py` gives the ideal-MHD rates with the same wall,
  background and shear, for γ = 5/3 and γ = 1. Neither is the hybrid model's own linear theory.
- Seed 1 is WarpX's default random seed (the first runs). Seeds 2 and 3 set `warpx_random_seed`, which changes
  the particle noise. The seeded ripples are the same in every run.

## Coarse grid: three seeds per shear, 450 kA

Amplitude is the relative ripple of the column's rms radius. "Resolved" means a growth fit with r² ≥ 0.8 and at
least 1.5 e-folds. Values are per seed, in the order 1 / 2 / 3. `tables.md` has every mode of every run next to
the ideal-MHD rates, and `results.json` the time series.

| Vs | largest m=1 amplitude | same, up to 14 t_A | largest seeded amplitude (m 1-4) | change of mean radius (max) | m=1 fit resolved |
|---|---|---|---|---|---|
| 0 | 0.035 / 0.094 / 0.054* | 0.035 / 0.068 / 0.054 | 0.065 / 0.094 / 0.054* | 15.1 / 14.3 / 13.2* % | 3 of 3 |
| 0.2 | 0.048 / 0.016 / 0.050 | 0.041 / 0.011 / 0.040 | 0.048 / 0.028 / 0.050 | 7.1 / 9.4 / 6.0 % | 2 of 3 |
| 0.4 | 0.015 / 0.014 / 0.009 | 0.007 / 0.009 / 0.009 | 0.015 / 0.014 / 0.009 | 1.9 / 1.6 / 1.3 % | 1 of 3 |

\* Vs = 0, seed 3 ran to 14 t_A, not 15. At 15 t_A it fails at 14.1 t_A: WarpX stops with "BfieldEvolve: exceeded
max substep attempts" when the halo density has fallen to 0.52 of the background. It fails at the same step with
the substep cap at 250 and at 2000 (`--max_attempts`), so the field advance itself breaks down there and a higher
cap does not help. The run to 14 t_A ends just before that. The "up to 14 t_A" column compares all nine runs over
the same time.

What can be read from this:
- **Vs = 0.4 is calmer in all three seeds.** Every seeded mode stays below 0.016 and the radius changes by under
  2 %, against 0.054 to 0.094 and 13 to 15 % at Vs = 0. The ranges do not overlap.
- **Vs = 0.2 halves the change of radius in all three seeds** (6 to 9 % against 13 to 15 %).
- **Vs = 0.2 does not clearly slow mode 1.** Up to 14 t_A, two seeds reach 0.040 and 0.041, level with the lowest
  Vs = 0 seed (0.035), and one stays at 0.011. The ranges overlap, and three seeds cannot settle it. An earlier
  version of this page said 0.2 does not slow mode 1 at all; that rested on seed 1 alone and does not hold.
- **Seed-to-seed spread is large at this resolution.** At Vs = 0, mode 1 by 14 t_A ranges over a factor of 2
  (0.035 to 0.068). A difference smaller than that between two single runs says nothing.

What cannot:
- **Growth rates.** At Vs = 0 mode 1 barely grows until about 9 t_A, then jumps. That is not one clean
  exponential, so a fitted rate is an average over a slow and a fast phase, even where the fit counts as resolved.
- **A match with MHD.** Seed 1's mode 1 rate (0.238) lies near the γ = 5/3 rate (0.227), but the other modes do
  not follow either curve (`tables.md`).
- **A stability threshold**, for example "shear below 0.2 of v_A does not work". Two shears near the question
  (0.2 and 0.4), three seeds each and one coarse grid cannot place one.

## Limits

- Three seeds, two resolutions and one box length. No convergence study yet.
- On the coarse grid the unseeded modes 5 to 8 reach 1.2 to 4.9 % at Vs = 0 (all three seeds), so particle noise is not small next
  to the seeded modes.
- The column widens while the modes grow. Whether the modes cause that or numerical heating does is not known.
- 450 kA and 1 keV are not the 2 MA concept. No current ramp, no collisions, no end losses, m = 0 only.
- **150 kA (a/ρ_i = 3.3) has no result.** Both tries ended in a heap-corruption abort, the second at about 3.3 t_A
  with all fields finite. The cause is not known. The deck now logs the fastest ion (cells per step) and the lowest
  density to help find it.

## Finer grid and common observation window

At 450 kA the GPU runs used 128 × 128 cells (a/dr 32, 3.25 cells per central ion skin depth),
512 ions per cell and 15 t_A requested. The coarse grid has 1.62 cells per skin depth and 256 ions
per cell. Peak relative mode-1 radius ripple through 13 t_A, in seed order, from the saved histories:

| Vs | coarse | fine |
|---|---|---|
| 0 | 0.0345 / 0.0445 / 0.0425 | 0.0403 / 0.0604 / 0.0643 |
| 0.2 | 0.0287 / 0.0107 / 0.0280 | 0.0104 / 0.0206 / 0.0113 |
| 0.4 | 0.0054 / 0.0059 / 0.0094 | 0.0046 / 0.0068 / 0.0047 |

Both grids separate the three ranges through 13 t_A. The coarse 0 and 0.2 ranges overlap by
14 t_A, so the observation window matters. The fine runs also changed particle count and
hyper-resistivity (four times the grid-dependent default), preventing a convergence claim.

All six fine runs with shear completed. At zero shear WarpX exceeded the magnetic field substep
limit in each rerun. Last saved snapshots were at 13.0, 13.5 and 13.9 t_A. The mean radius drifted
9.3–10.8% before those stops. This solver failure leaves physical disruption unconfirmed.

Add `--a_dr 32 --ppc 512 --hyper 4` to the example deck command for each shear and seed.
After an abort repeat the same arguments with `--replay I450_Vs0_s1.partial.npz` (use the
matching seed file). Replay leaves wall time null. In a directory with only these nine run JSONs,
use `collect.py -o results32.json I450_Vs*.json > tables32.md` with the interpreter above.
