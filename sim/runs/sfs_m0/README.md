# m = 0 stability of a sheared-flow Z-pinch (hybrid-PIC, first look)

**One seed per case, so no growth rate and no stability threshold can be taken from these runs.** They show that the
deck runs and what it costs, and give a first set of numbers.

Question (`research/novel/r1/SUMMARY.md`, rank 1): does axial flow shear hold down the sausage mode of a Bennett
pinch when the ions are kinetic? Not settled here.

```
heavy timeout 3600 ../../../.envs/warpx/bin/python sfs_m0.py --I_kA 450 --Vs 0.2 --out I450_Vs0.2.json  # 18-27 min CPU, 4 threads
../../../.envs/warpx/bin/python collect.py I450_Vs*.json        # results.json and the tables below
../../../.envs/warpx/bin/python linear_m0.py --selftest         # checks of the ideal-MHD solver
```

Set-up of the three runs:
- Bennett pinch, a = 1 mm, 450 kA, Te = Ti = 1 keV, D ions, background density 0.01 n0. The ion gyro-radius is a/9.85.
- Flow u_z = Vs·v_A·min(r/a, 2). Times are in t_A = a/v_A = 2.33 ns, with v_A taken at r = a.
- Box 4a long and 4a in radius, 64 × 64 cells (a/dr = 16), 256 ions per cell, 15 t_A = 2400 steps.
- Modes 1 to 4 are seeded at 0.5 % of the radius each. Modes 5 to 8 start from particle noise.
- Ions are kinetic and electrons an isothermal fluid. `linear_m0.py` gives the ideal-MHD rates with the same wall,
  background and shear, for γ = 5/3 and γ = 1. Neither is the hybrid model's own linear theory.

## Result (one seed each)

Amplitude is the relative ripple of the column's rms radius. "Resolved" means r² ≥ 0.8 and at least 1.5 e-folds.

| Vs | mode (ka) | hybrid γ t_A | r² | fit | largest amplitude | MHD γ=5/3 | MHD γ=1 |
|---|---|---|---|---|---|---|---|
| 0 | 1 (1.57) | 0.238 | 0.89 | resolved | 0.035 | 0.227 | 0.546 |
| 0 | 2 (3.14) | 0.227 | 0.88 | resolved | 0.065 | 0.300 | 0.664 |
| 0 | 3 (4.71) | 0.169 | 0.65 | not resolved | 0.029 | 0.330 | 0.712 |
| 0 | 4 (6.28) | 0.248 | 0.85 | resolved | 0.033 | 0.345 | 0.737 |
| 0.2 | 1 (1.57) | 0.291 | 0.75 | not resolved | 0.048 | 0.145 | 0.487 |
| 0.2 | 2 (3.14) | 0.209 | 0.52 | not resolved | 0.031 | 0.068 | 0.501 |
| 0.2 | 3 (4.71) | 0.212 | 0.60 | not resolved | 0.033 | 0.033 | 0.436 |
| 0.2 | 4 (6.28) | 0.157 | 0.62 | not resolved | 0.017 | 0.038 | 0.333 |
| 0.4 | 1 (1.57) | 0.078 | 0.15 | not resolved | 0.015 | 0.010 | 0.318 |
| 0.4 | 2 (3.14) | 0.172 | 0.73 | not resolved | 0.015 | 0.015 | 0.222 |
| 0.4 | 3 (4.71) | 0.156 | 0.63 | not resolved | 0.013 | 0.019 | 0.268 |
| 0.4 | 4 (6.28) | 0.057 | 0.17 | not resolved | 0.006 | 0.022 | 0.297 |

| Vs | change of mean radius by 15 t_A (max) | change of core density (max) |
|---|---|---|
| 0 | 15.1 % | 16.7 % |
| 0.2 | 7.1 % | 9.0 % |
| 0.4 | 1.9 % | 2.1 % |

What can be read from this:
- **Vs = 0.4 is calmer over 15 t_A.** Every seeded mode peaks at less than half its Vs = 0 amplitude, and the
  column keeps its radius.
- **Vs = 0.2 does not slow mode 1.** It peaks higher than at Vs = 0.

What cannot:
- **Growth rates.** At Vs = 0 mode 1 barely grows until about 9 t_A (0.3 % to 0.5 %), then jumps to 3 % by 12 t_A.
  That is not one clean exponential, so the fitted rate is an average over a slow and a fast phase.
- **A match with MHD.** 0.238 lies near the γ = 5/3 rate for mode 1, but the other modes do not follow either curve.
- **A stability threshold.** There is one seed per shear, and the spread between seeds is not known.

## Limits

- One seed, one resolution and one box length. No convergence study yet.
- The unseeded modes 5 to 8 reach 1.3 to 1.9 % at Vs = 0, so particle noise is not small next to the seeded modes.
- The column widens while the modes grow. Whether the modes cause that or numerical heating does is not known.
- 450 kA and 1 keV are not the 2 MA concept. No current ramp, no collisions, no end losses, m = 0 only.
- **150 kA (a/ρ_i = 3.3) has no result.** Both tries ended in a heap-corruption abort, the second at about 3.3 t_A
  with all fields finite. The cause is not known. The deck now logs the fastest ion (cells per step) and the lowest
  density to help find it.

Next: several seeds at each shear, then a/dr 32 and 512 ions per cell, on the GPU build.
