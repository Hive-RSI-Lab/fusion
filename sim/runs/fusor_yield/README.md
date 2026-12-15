# Fusor beam-target neutron yield (garage fusor, `fusor/`)

A 1-D Monte Carlo of the ion and fast-neutral cascade in the gridded fusor, giving D-D neutrons per second from fast
particles fusing with the D2 fill gas. Model, assumptions and omissions: the docstring of `fusor_yield.py`.
Cross sections: Tabata & Shirai, At. Data Nucl. Data Tables 76, 1 (2000), from the QST numerical tables
(`fetch_xs.py` builds `xs_h2.csv`); D-D: Bosch-Hale, the same coefficients WarpX uses.

```
../../../.envs/warpx/bin/python fusor_yield.py --V_kV 40 --p_mTorr 10 --I_mA 15 --gamma 1.5   # ~5 s, CPU
../../../.envs/warpx/bin/python scan.py 8000      # all cases below, ~2 min; writes results.json
```

## Check

With collisions off, the code reproduces the analytic sum over grid passes (A + (T B + 2T^2 A)/(1 - T^2)) to
0.5-3 % at N = 2000-4000 (statistical). Halving the step (0.25 -> 0.1 mm) moves the yield 2 %; a second seed 4 %.

## Result (N = 8000 primaries per case; `results.json`, `scan_log.txt`)

Baseline: 40 kV, 10 mTorr D2 at 300 K, cathode radius a = 19 mm, wall b = 49 mm, grid transparency T = 0.9 per
crossing, slow ions all D2+, Lotz birth profile. One knob changed per row. Yield = I / (e(1+gamma)) x fusions per
cathode ion.

| case | fusions / cathode ion | n/s at 15 mA, gamma 1.5 | n/s over 10-20 mA, gamma 1-2 | share from fast neutrals |
|---|---|---|---|---|
| baseline | 4.2e-13 | 1.6e4 | 8.7e3 - 2.6e4 | 44 % |
| p 5 mTorr | 2.5e-13 | 9.5e3 | 5.3e3 - 1.6e4 | 30 % |
| p 20 mTorr | 6.3e-13 | 2.3e4 | 1.3e4 - 3.9e4 | 63 % |
| b 75 mm | 6.8e-13 | 2.5e4 | 1.4e4 - 4.2e4 | 55 % |
| b 100 mm (*) | 1.0e-12 | 3.8e4 | 2.1e4 - 6.2e4 | 60 % |
| T 0.95 | 4.9e-13 | 1.8e4 | 1.0e4 - 3.1e4 | 47 % |
| T 0.80 | 3.2e-13 | 1.2e4 | 6.6e3 - 2.0e4 | 45 % |
| slow ions D+ | 1.7e-12 | 6.3e4 | 3.5e4 - 1.1e5 | 50 % |
| slow ions D3+ | 3.5e-13 | 1.3e4 | 7.3e3 - 2.2e4 | 49 % |
| slow ions 20/30/50 % D+/D2+/D3+ | 6.6e-13 | 2.5e4 | 1.4e4 - 4.1e4 | 48 % |
| birth uniform in volume | 7.5e-13 | 2.8e4 | 1.6e4 - 4.7e4 | 46 % |
| V 30 kV | 1.2e-13 | 4.3e3 | 2.4e3 - 7.2e3 | 47 % |
| V 44 kV (hardware trip) | 6.2e-13 | 2.3e4 | 1.3e4 - 3.9e4 | 44 % |

(*) At b = 100 mm each ion makes about 1.07 new ions (the ion cascade alone would run away; the supply sets the
current). Fusions per hit is then taken from generation 8, where it has settled (whole-tree value within 3 %).

**Reading.** At the planned point (-40 kV, 10-20 mA, 5-20 mTorr) the volume beam-target yield is about 1e4-6e4 n/s
over the knobs that matter (pressure, wall distance, ion species); the extremes of single knobs span 5e3-1e5.
That is the low end of the 1e4-1e6 planning range. The ion species is the biggest single lever: a fusor whose slow
ions stay D+ gives about 4x a D2+ or D3+ one, because a molecular ion shares its energy among its nuclei. About half
the fusions come from fast neutrals made by charge exchange, so a beam-only estimate undercounts by about 2x.

**Against measured fusors** (`fusor/safety.md` points; other machines, so run with our grid and wall):

| point | model, gamma 1.5 | measured |
|---|---|---|
| 38 kV, 8 mA, 5.9 mTorr | 4.7e3 | 1.25e4 |
| 34 kV, 30 mA, 2 mTorr | 4.9e3 | 1.2e6 |
| 30 kV, 30 mA, 1 mTorr | 1.6e3 | 7.2e4 |

The model is 2.6x low at 5.9 mTorr and 40-250x low at 1-2 mTorr. Volume beam-target yield falls with pressure,
measured yields do not, so at low pressure something this model leaves out dominates; the usual candidate is fusion
of fast ions and neutrals on deuterium embedded in the cathode and wall (UNVERIFIED here: no loading model). Read
the table above as a floor for the volume part, not the total.

**Left out / not resolved:** embedded-target fusion; non-radial orbits (real ions miss the centre, which lowers
the grid loss per pass but also the energy at the centre); the chamber is a 6-way cross, not a sphere (wall
distance 49 mm toward the tube walls, an assumed 4 in. tube, up to 135 mm along the arms: the b rows bracket it);
electron multiplication by ion-impact electrons; gas heating (hotter gas = fewer targets); space charge (hand estimate at 15 mA:
~4e16 ions/s x ~0.5 us life = ~2e10 ions in the chamber, mean density ~4e13 m^-3, potential e n b^2/6 eps0
~300 V = under 1 % of V before any electron neutralisation, though the converging core is denser); beam-beam fusion, ~1e-6 of beam-target (ion density ~1e14 vs gas ~1e20 m^-3).
