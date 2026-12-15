# Independent review: round-2 track `sfs-pinch`

Reviewer scripts and outputs are in `research/novel/r2/sfs-pinch/review/`. The track's own files were not edited.
Tags: [M] measured/published, [X] external projection or model, [N] number computed here, [A] assumption.

## Bottom line

**The headline verdict does not hold.** The short column "survives at Q_eng 5.8" result comes from a modelling error. The `clamped` grid is described as "radius floor = formation adiabat", but it does not hold the column on that floor. Losses at fixed N crush the column 9x below its formation adiabat during the current rise (297 µm → 33 µm, 80x density). With the floor actually enforced, the verdict point gives Q_eng 0.62 [N]. Even letting the heat needed to stay on the adiabat come for free, the upper bound is 1.26 [N].

The two kill verdicts hold, and the y ≤ 3 % kill holds more strongly than the README says. The long-column "survives" verdict depends on which adiabat is chosen. On the verdict case's own (FuZE) adiabat it falls just below Q = 1 at ℓ = 5 m, τ ≤ 3 µs.

| README verdict | holds? | reviewer number [N] (r = 0.6, ≤ 3 MV, valid runs, end-of-adiabat floor enforced, heater energy charged) |
|---|---|---|
| Short column (0.75 m, 1.5 MA) **survives**, Q 5.8 | **no** | Verdict point: 0.62 (FuZE adiabat; 1.26 if the floor heat is free); 1.88 on the anchor adiabat. Best at ℓ = 0.75 m on any grid point: 0.76 (FuZE), 3.0 (anchor) at y = 1; 0.51 / 0.80 at y = 0.15 |
| Long column (3-5 m) with recovery **survives**, 2.1 at 5 m, τ ≤ 3 µs | **not as stated** | ℓ = 5 m, τ ≤ 3 µs: 0.97 (FuZE adiabat), 2.03 (anchor) at y = 1; 0.57 / 1.00 at y = 0.15 |
| Recovery **killed as a lever** | holds (not rechecked under the floor) | the track's own r = 0 → 0.9 effect is +0.2; the conclusion does not depend on the collapse |
| y ≤ 3 % **killed** | **holds** | y = 0.03: best 0.53 (FuZE), 0.62 (anchor). The Q = 1 threshold moves from the README's 4.2-7 % to about 10 % (anchor) or 30-50 % (FuZE) |
| family "not killed by this model" | **only at near-Bennett-ideal reactivity** | FuZE adiabat: best over the whole grid 1.99 at y = 1, 0.76 at y = 0.3, 0.61 at y = 0.15. The benchmark puts FuZE at y = 0.003-0.15 (200 kA) and < 0.001 (370 kA) |

## 1. Rerun

- **Downstream steps reproduced byte for byte.** In a scratch copy, with the track's committed Stage A/B inputs, I reran steps 3, 4, 6 and 7. These were `stage_a_bench.py`, `stage_a_analysis.py`, `stage_a_yfac.py` (24,640 runs), `stage_a_pressure.py`, `stage_c_linear.py` and `engineering.py`. Every regenerated file in `results/` is identical to the committed one, including `stageA_summary.json` (best Q 5.82), `stageA_sensitivity.csv` (which re-simulates the verdict point), `stageA_yfac_threshold.json`, `engineering.json` and `stageC_summary.json`.
- **Verdict point reproduced.** I loaded the track's own `stage_a_qmap.py` unchanged in `review/trueclamp.py` (variant `track`). It gives Q_r0.6 = 5.821, a_pk_ad 296.6 µm, a_min 33.08 µm, n_max 3.19e27, closure −0.0002. That matches README line 319.
- **Not rerun.**
  - Step 1, Stage B (about 260 s): the quick lane killed it on its limit. The plain `heavy` queue did not start it in about 20 minutes, so I stopped my own queued run.
  - Step 2, the full 179,200-run Stage A grid: the original log shows 1317 s. The shared queue did not reach it.
  - Step 5, WarpX: not attempted.
  - The original Stage A log's fail counts [142742, 11120, 25338] agree with the README.
  - The Stage B code was read in full (birth CDF, τ(r), Ω(r), Boris rotation) and no error was found.

## 2. Major finding: the radius floor is not applied during the current rise

`src/stage_a_qmap.py`, clamp block:

```
cl = clamp[ii] & (ph >= 1) & (a <= a_ad) & (g < 0)
```

- **Where the clamp works.** It acts only in the flat-top and ramp (`ph >= 1`). During the rise (`ph == 0`) the fixed-N energy equation 4Wg + 6W İ/I = P_net drives the column inward whenever P_net < 0. This is the case at the verdict point, where end enthalpy at f_end 0.2 v_A plus bremsstrahlung exceeds the alpha heating. By the time the flat-top starts, a < a_ad, and the clamp then only stops further shrinking.
- **The README's own adiabat contradicts its compression claim.** Line 255 says the clamped grid has a "radius floor = formation adiabat". The verdict row (line 10) says "3 mm → 33 µm along its formation adiabat". But the track's own FuZE adiabat gives a_pk_ad = 296.6 µm at 1.5 MA / 32 keV. The reviewer's stand-alone script `review/independent_point.py` (no track imports; own Bennett, own Bosch-Hale) gets the same: N = 1.097e19 /m, a_ad = 296.6 µm [N]. 33 µm is 9x below the adiabat (80x in density).
- **What the collapse buys.** The independent script gives the following [N]:

  | column radius | n (m⁻³) | p | P_fus | E_fus (10 µs) |
  |---|---|---|---|---|
  | on the adiabat, 297 µm | 3.97e25 | 0.41 TPa | 0.16 TW | 1.6 MJ |
  | at 33 µm | 3.19e27 | 33 TPa | 13 TW | 130 MJ |

  The track's 52 MJ lies in between because the collapse is progressive. The verdict's Q exists only because of the collapse.
- **The README's robustness claim is an artifact.** "Letting losses shrink the column further changes the best Q by less than 5 %" (line 24, table at line 300) compares two grids that both collapse during the rise.
- **The model rewards losses.** Higher end loss gives *higher* Q (f_end 0.5 → 6.08-6.39 against 5.82). Full alpha deposition *lowers* Q (f_dep = 1: 5.8 → 2.4, README line 391). Both are symptoms of the same mechanism: more loss means more compression, which means more fusion. The model also books the lost end enthalpy and radiation as recaptured heat in E_heat. With the floor enforced, the sign is normal again: f_end 0.5 gives a lower Q than 0.2 (1.89 against 1.99 on the FuZE adiabat).

**The reviewer's fix** (`review/trueclamp.py`, variant `floor`) enforces a ≥ a_ad(I) in every phase. On the floor with P_net < 0, the column moves along the adiabat: g = −1.5 İ/I, and the circuit gives İ = (V − RI)/(L + 1.5Λ). The missing power −P_net is booked as heater energy E_make. That energy is either charged to the driver (floorC) or left free (floorF, an upper bound). The energy closure stays within 0.0044 on all valid runs.

| verdict point (1.5 MA, 0.75 m, 10 µs, 32 keV, f_end 0.2) | t_sw 1 / 2 / 5 / 10 µs |
|---|---|
| track, FuZE adiabat | 0.82 / 1.36 / 4.89 / **5.82** |
| floor charged, FuZE | 0.63* / 0.63* / 0.62 / **0.62** |
| floor free, FuZE | 1.14* / 1.15* / 1.19 / 1.26 |
| track, anchor adiabat | 3.87 / 4.57 / 5.14 / 5.78 |
| floor charged, anchor | 1.84* / 1.84 / 1.86 / 1.88 |
| floor free, anchor | 3.11* / 3.15 / 3.28 / 3.50 |

(*invalid on the g/v_A cut.) The heater energy needed to hold the floor is 1.4-1.9 MJ at the FuZE point, about the whole driver energy (1.6-1.7 MJ). That is: at 32 keV on its formation adiabat, this column loses more than it makes. Results: `review/trueclamp_point.json`, `review/trueclamp_grid.json` (AXES_CAL grid, 67,200 runs, 28,141 valid, no fails), `review/trueclamp_yscan.json`.

## 3. Other physics and unit checks

- **Checked with no error found:**
  - Bennett N and T, v_A = sqrt(4kT/m_i).
  - D-T and D-D Bosch-Hale (the D-D neutron branch with the ½ n_D² factor).
  - Bremsstrahlung 5.35e-37 n² Z √T_keV with relativistic correction.
  - Spitzer resistivity, Stix τ_s, the adiabat exponent a ∝ I^−3/2 at fixed N (matches the Shumlak poster's scaling at γ = 5/3).
  - The energy-closure bookkeeping.
  - Stage B geometry.
  - The Stage C linear criterion as coded (C0 = 1 and S_c 0.1-0.4 are [A], which the README states).
- **End-loss model.** P_end = 5 N T v_z removes enthalpy at fixed N, with no particle loss and no cold refuelling. That is what turns end loss into compression. Real particle loss at fixed I would raise T at lower N, not shrink a. Whatever the right model is, the verdict should not rest on it.
- **E_heat** counts end enthalpy, bremsstrahlung, synchrotron, escaped alphas and end Poynting flux as thermal heat at η_th = 0.4. This is a generous ledger [A], but it is stated, and it is not the decisive error.
- **About 40 % of E_fus at the verdict point comes outside the flat-top** (52 MJ total, 31 MJ in the flat-top), during the collapsed ramp. The README says recovery "puts the riskiest phase inside the pulse", and the Q relies on that phase.

## 4. The benchmark is real but undercuts the premise

`stage_a_bench.py` and the README table are honest:
- The model reproduces the Shumlak 2020 anchor to within 0.5 %. That poster point is itself an adiabatic-scaling projection [X] ("sample instantaneous conditions" scaled at fixed linear density from 50 kA), so the match is a consistency check, not validation.
- It over-predicts the FuZE yield 7-350x at 200 kA.
- At 370 kA it over-predicts 1e3-1e4x: 4.7e10-6.7e11 against 4e7 measured [M].

The 370 kA miss is the most direct test of "compress along the adiabat and reactivity follows", and it fails by three to four orders of magnitude. In that light, the README's y = 1 "Bennett-ideal" rows are not a defensible case. The anchor adiabat is also 3.3x tighter at 1.5 MA than the FuZE-derived one (90 µm against 297 µm). Which one is physical is exactly the open question, and the Q depends on it by a factor of 3.

## 5. Citations opened

1. **Zhang et al. 2019, arXiv:1806.05894** (opened). It gives 200 kA, (1.25 ± 0.45)e5 n/pulse, a ≈ 0.3 cm, n ~ 1e17 cm⁻³, T 1-2 keV, a 20 % D / 80 % H mix, and about 5 µs of emission. It matches the README.
2. **arXiv:2408.05171** (abstract opened). It gives −25 kV, about 370 kA, about 4e7 D-D n/discharge, mostly thermonuclear. This matches. The gas composition is not in the abstract. The benchmark assumes pure D [A]; a D/H mix would shrink the 370 kA gap by up to 1/f_D².
3. **Zap Energy, Dec 2026 milestone release** (opened). It gives FuZE-3 at 2.4 GPa peak, > 1 keV, 20x previous density, and FuZE-Q shear of 200,000 mph edge-to-centre with flows near 500,000 mph, stable > 15 µs. This matches. The 1 keV used to turn that shear into Δv/v_A = 0.20 is [A], not from the release. The EurekAlert copy was not opened.
4. **ZaP-HD, arXiv:2511.00354** (abstract opened). It gives 0.01-0.1 mg/C graphite erosion, dominated by sputtering. This matches. The 0.25 mg/C and 8 mg/C comparison values were not checked.
5. **Shumlak IAEA FEC 2020 poster** (PDF downloaded and read as text). It gives 2 MA, 32 keV, 75 cm, 120 µm, Q = 29, 3.1 TW, FuZE a ≈ 3 mm, Bθ ≈ 10 T. These match. The poster gives Te + Ti ≈ 1.8 keV where the README says Te ≈ Ti ≈ 1 keV (close). It labels the reactor point as an adiabatic-scaling projection, and the README should say so where it calls the point a benchmark.

Not opened: Century, the liquid-metal paper, OSTI Thomson, P3 slides, EurekAlert.

## 6. What the README should say instead

The SFS D-T pinch reaches Q_eng > 1 in this 0-D model only under the following conditions:
- the reactivity is within a few tens of percent of Bennett-ideal,
- the column is held on the tighter (Shumlak-anchor) adiabat, or
- loss-driven collapse well below the formation adiabat is allowed and believed.

On the FuZE-derived adiabat with an enforced floor, the best Q anywhere is 2.0 at y = 1 (6 MA, 3 m) and below 1 for y ≤ 0.3. The short column at 1.5 MA is below 1 there. The weakest input is still the reactivity factor y. Second is the 9x loss-driven compression that the verdict silently relies on.
