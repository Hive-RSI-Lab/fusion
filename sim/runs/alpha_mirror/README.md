# Alpha-orbit loss in a magnetic mirror (full orbits)

How many 3.5 MeV D-T alphas a simple mirror loses promptly, and how that grows when the alpha gyro-radius is no
longer small against the plasma. Optional rigid rotation (centrifugal mirror) through a radial electric field.
This is a collisionless, vacuum-field model. Model, push and omissions are described in the docstring of `alpha_mirror.py`.

```
../../../.envs/warpx/bin/python alpha_mirror.py --B0 3 --R 10 --N 20000 --transits 300   # ~1 min CPU (numba, 4 threads)
RUN_PREFIX="heavy --quick" ../../../.envs/warpx/bin/python scan.py run OUT    # every case below, ~25 min serial
../../../.envs/warpx/bin/python scan.py table OUT                            # writes results.json, prints the table
```

Geometry (all cases):
- Two throat coils of radius 0.4 m at z = ±5 m and 11 central coils of radius 1.4 m. Their currents are solved so
  that B(0) = B0 and B(±L) = R·B0 on axis. At B0 3 T, R 10 that takes 18.5 MA in each throat coil, so this is not
  an engineering design.
- Plasma: the flux tube through a = 0.5 m at the midplane. Wall: the flux surface through 0.8 m.
- Alpha speed 1.30e7 m/s, so one transit (L/v) is 0.385 µs and 300 transits are 0.115 ms.

## Checks

- **Field table:** dψ/dr = r·B_z to 1e-7, and the on-axis mirror ratio is R to 3 digits in every case.
- **Energy:** the largest relative energy error over 300 transits is below 2e-13 without rotation. With rotation it
  is 1e-4 to 1e-3: the potential is interpolated bicubically, and bilinear interpolation gave 1e-2.
- **Adiabatic limit:**
  - Each particle has an adiabatic reference: it counts as lost if sin²θ < B_gc / B_max(ψ_gc) at its guiding centre.
  - Where ρ/a is small, the full-orbit loss has to reproduce that reference, and it does:
    - B0 5 T (ρ/a 0.11): 0.0478 against 0.0476;
    - R 4: 0.1318 against 0.1318;
    - R 20: 0.0224 against 0.0224;
    - an earlier 3.5 keV run: 0.0520 against 0.0520.
  - The reference is below the on-axis isotropic cone 1 − sqrt(1 − 1/R) (0.0513 at R 10) because alphas are born
    in |z| ≤ L/2, where B is already above B0.
- **Coil bore:**
  - With R 4 and the 0.4 m throat coils, the wall flux surface passes the throat at r = 0.92 m, outside the coil.
    The tube then threads the winding and B_max along a surface is wrong (that run gave an "adiabatic" loss of 0.89).
  - The code now flags this (`checks.wall_in_coil_bore`). The R 4 case runs with 1.0 m throat coils instead.
  - All other cases pass the throat at r ≤ 0.24 m.
- **Convergence (the `conv_*` rows):** doubling steps per gyro-period (40 to 80), halving the table spacing (4 to 2 mm)
  and changing the seed were each tried at B0 0.5 T and 3 T. At 0.5 T the total moves by 0.0002 at most. At 3 T the
  largest move is the seed change, 0.0490 to 0.0518, or 1.3 standard errors of the difference; the adiabatic
  reference moves with it (0.0476 to 0.0507), so this is sampling noise in the birth population.
  - At 0.5 T the split between end and wall loss is not converged: end loss is 0.025 to 0.034 across the three
    changes. Read only the total there.
- **Step cap:** no particle hit the step cap in any case.

## Result (N = 20000 per case, 300 transits; `results.json`)

Columns:
- ρ/a: gyro-radius at the midplane field over the plasma radius.
- lost: lost fraction ± its standard error.
- non-adiabatic: end losses that the adiabatic reference says should have stayed confined.
- adiabatic: the reference's end-loss fraction.
- V0: the potential across the plasma radius that gives an edge E×B speed v_rot.

| B0 T | ρ/a | v_rot m/s | V0 MV | lost | end | wall | ≤ 2 transits | non-adiabatic | adiabatic |
|---|---|---|---|---|---|---|---|---|---|
| 0.5 | 1.08 | 0 | 0 | 0.990 ± 0.001 | 0.064 | 0.927 | 0.806 | 0.034 | 0.047 |
| 0.5 | 1.08 | +1e6 | 0.13 | 1.000 ± 0.000 | 0.032 | 0.968 | 0.926 | 0.013 | 0.047 |
| 0.5 | 1.08 | −1e6 | −0.13 | 0.888 ± 0.002 | 0.089 | 0.799 | 0.632 | 0.055 | 0.047 |
| 1 | 0.54 | 0 | 0 | 0.394 ± 0.003 | 0.330 | 0.064 | 0.099 | 0.283 | 0.048 |
| 1 | 0.54 | +4e5 | 0.10 | 0.437 ± 0.004 | 0.351 | 0.085 | 0.111 | 0.305 | 0.048 |
| 1 | 0.54 | +1e6 | 0.25 | 0.384 ± 0.003 | 0.256 | 0.129 | 0.137 | 0.211 | 0.048 |
| 1 | 0.54 | −1e6 | −0.25 | 0.295 ± 0.003 | 0.258 | 0.038 | 0.079 | 0.211 | 0.048 |
| 2 | 0.27 | 0 | 0 | 0.077 ± 0.002 | 0.077 | 0 | 0.048 | 0.029 | 0.048 |
| 2 | 0.27 | +4e5 | 0.20 | 0.080 ± 0.002 | 0.080 | 0 | 0.046 | 0.033 | 0.048 |
| 2 | 0.27 | +1e6 | 0.50 | 0.060 ± 0.002 | 0.060 | 0 | 0.045 | 0.013 | 0.048 |
| 2 | 0.27 | −1e6 | −0.50 | 0.065 ± 0.002 | 0.065 | 0 | 0.050 | 0.018 | 0.048 |
| 3 | 0.18 | 0 | 0 | 0.054 ± 0.002 | 0.054 | 0 | 0.047 | 0.0066 | 0.048 |
| 3 | 0.18 | +4e5 | 0.30 | 0.054 ± 0.002 | 0.054 | 0 | 0.047 | 0.0060 | 0.048 |
| 3 | 0.18 | +1e6 | 0.75 | 0.049 ± 0.002 | 0.049 | 0 | 0.046 | 0.0021 | 0.048 |
| 3 | 0.18 | −1e6 | −0.75 | 0.050 ± 0.002 | 0.050 | 0 | 0.049 | 0.0024 | 0.048 |
| 5 | 0.11 | 0 | 0 | 0.048 ± 0.002 | 0.048 | 0 | 0.048 | 0.0001 | 0.048 |
| 5 | 0.11 | ±1e6 | ±1.25 | 0.047-0.048 | | 0 | | ≤ 0.0008 | 0.048 |
| 3, R 4 | 0.18 | 0 | 0 | 0.132 ± 0.002 | 0.132 | 0 | 0.128 | 0.0001 | 0.132 |
| 3, R 20 | 0.18 | 0 | 0 | 0.022 ± 0.001 | 0.022 | 0 | 0.022 | 0 | 0.022 |

Loss against time (fraction lost by 50 / 100 / 200 / 300 transits, no rotation):

| B0 | 50 | 100 | 200 | 300 |
|---|---|---|---|---|
| 1 T | 0.250 | 0.301 | 0.357 | 0.394 |
| 2 T | 0.060 | 0.066 | 0.073 | 0.077 |
| 3 T | 0.050 | 0.051 | 0.053 | 0.054 |
| 5 T | 0.048 | 0.048 | 0.048 | 0.048 |

**Reading.**
- **ρ/a ≈ 0.1:** alpha loss is the textbook loss cone, all of it prompt (within 2 transits).
- **ρ/a 0.18 to 0.27:** the adiabatic picture starts to fail. Over 0.1 ms the non-adiabatic loss adds 14 % to the
  cone at ρ/a 0.18 and 60 % at 0.27, and it is still rising at 300 transits, so the long-time loss is larger
  (not resolved here).
- **ρ/a 0.5:** the non-adiabatic loss is 6x the cone and still growing about 0.04 per 100 transits.
- **ρ/a ≈ 1:** alphas strike the wall within two transits.
- **Design rule:** for 3.5 MeV alphas ρ_α·B = 0.27 T·m. A mirror meant to keep its alphas wants a midplane
  ρ_α/a of about 0.1, i.e. B0·a ≈ 2.7 T·m (the 5 T row). B0·a = 1.5 T·m (the 3 T row, ρ/a 0.18) is marginal.
- **Rotation:**
  - At 0.75 MV across the plasma (v_rot 1e6 m/s), rotation cuts the non-adiabatic part about 3x at 3 T and 2x at 2 T.
    Both signs work.
  - At 1 T, ±1e6 m/s cuts the non-adiabatic part by only a quarter (0.283 to 0.211). The total falls to 0.295 with the
    negative sign, but barely moves with the positive one (0.384), because more alphas reach the wall.
  - At 0.5 T the negative sign lowers the total from 0.990 to 0.888 and the positive one raises it to 1.000.
  - The slower 4e5 m/s case does not help: the total is slightly higher at 1 T and unchanged within error at 2 and 3 T.
  - The centrifugal energy of an alpha at 1e6 m/s is about 21 keV, under 1 % of 3.5 MeV. So this is not the
    centrifugal loss cone widening.
  - It must come from the radial E field moving the orbits. The mechanism is UNVERIFIED (no orbit-class diagnosis
    was done).
  - The sign matters only where ρ/a ≈ 0.5-1: there, the negative potential keeps alphas off the wall better.
  - The adiabatic reference column ignores rotation.

**Left out / not resolved:**
- Coulomb drag and pitch-angle scattering. The alpha slowing-down time is of order 0.1-1 s against 0.1 ms
  tracked, so scattering into the cone over the alpha's life is not in these numbers.
- Plasma diamagnetism (beta lowers B inside, which raises ρ/a).
- Fluctuations and an ambipolar end potential (it repels ions, but at 3.5 MeV its effect on alphas is small).
- Real coil engineering: the 18.5 MA throat coils.
- An FRC, where the orbits are betatron and figure-8 and no vacuum field applies. That needs an equilibrium solver,
  which this lab does not have yet.

These are lower bounds on loss over 0.1 ms. They are not a slowing-down-averaged alpha heating fraction.
