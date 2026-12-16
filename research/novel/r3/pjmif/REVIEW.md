# Independent review: round-3 track `pjmif`

Reviewer: independent verifier (did not build the track). Date 2026-12-16.
Scope: rerun, code read, benchmark check against the published papers, citation check, and an independent recompute of the decisive number (`review/thick_check.py`, numpy only, own code).

## Bottom line

**Both kills hold.** The reason is different from the one the track leads with.

- **Verdict 1 (killed: PJMIF at the LH17 case 2a point with jets as delivered): HOLDS.** The robust reason is **liner thickness on arrival**, not the asymmetry numbers.
  - A perfectly symmetric shell of 18.19 g Xe launched at Mach 28.7 from R_w = 5 m is 42-48 cm thick (10-90 % of mass) when it reaches the target. My own 1-D Lagrangian code reproduces the track's numbers to 1 % (table below).
  - LH17's own code gives G = 0.100 at just 2 cm (Table III, case 2e). At G ≤ 0.1 my own ledger gives Q_eng 0.094 (-121 MWe); the track gives 0.103 (-120 MWe).
  - Measured gun velocity scatter (120 ± 7 km/s, 5.8 %) alone spreads arrival radius by σ_r = 29 cm. That independently rules out a 1-2 cm liner.
  - So the kill does not depend on jet3d's merging or asymmetry results at all.
- **Verdict 2 (killed: ideal uniform 1 cm liner, G 22): HOLDS.**
  - Nominal Q_eng 2.22 (+163 MWe) is below the lab gate of 3, and adverse 0.21 (-158 MWe) is below 1. My own ledger reproduces 2.217 / +162.8 MWe.
  - The adverse corner fails on end loss alone (0.33). That uses LH17's own Table II case 2d (G 2.41 at doubled end loss), so it does not rest on the uncited gun-efficiency input.
- **Parts of the track's decisive-numbers list should not be quoted as physics.** These are the jet-count scan, "no jet count up to 4800 gives under 10 %", "fuel rms at stagnation 0.27-0.40 for every seed", and "Q_eng 1 needs an arriving pattern ≤ 0.5 %". They are unconverged or coarse-grid artifacts (details below). They do not change either verdict, because the thickness leg kills on its own.

## 1. Reproduction

- **Rerun: PASS.**
  - I copied the track to scratch, rebuilt `jet3d` and `lh17` with `run.sh`'s compile lines, and ran the four quick steps (`src/lh17_runs.py`, `src/bench_report.py`, `src/athena_xcheck.py`, `src/qeng.py`), each under `heavy --quick`. All returned rc 0.
  - All 17 `results/*.json` files came out byte-identical to the committed ones.
  - The full jet3d rerun (hours under `heavy`) was not repeated; its JSON caches were taken as given and their numbers checked for internal consistency.
- **Reproduced numbers match the README:**
  - LH17 benchmark: rms ln gain 1.181 at the LH17 default end loss and 0.380 at the fitted fend 0.0025. Case 2a: 17.15 vs 22.
  - Gain vs liner thickness at fixed mass: 0.5 cm 45.3, 1 cm 17.2, 1.5 cm 0.27, 2 cm 0.075, 3 cm 0.011, 10 cm 1.2e-6, 20 cm 4.3e-9.
  - Q_eng best nominal 0.103, ideal 2.217. Operations: 189 gun swaps/yr, 459 t/yr Xe, 2.03 MW/m2. Plant radius 4/9 m gives 2.55/1.71.
  - Athena++ impulse rms 0.44-0.58.

## 2. Code read

**`src/lh17.cpp` (1-D liner plus isobaric target after LH17): no unit or formula error found.**
- It includes conduction (with Hall factors), end loss, Nernst, implicit radiation, magnetised alpha deposition and alpha escape into the liner.
- One fitted parameter, fend = 0.0025 (half LH17's 0.005), was chosen by the best rms over the 8 published cases. The README discloses it.
- This is a parameter tuned to match the benchmark. It is not tuned to close the ledger: it raises the model's 2a gain toward 22, which helps the concept, not the kill.

**`src/jet3d.cpp` (3-D sector Euler, HLLC/MC/SSP-RK2):**
- The Bosch-Hale reactivity and the µs-to-s factor in the target-mode yield are correct.
- The chirp sign is correct (the rear moves faster).
- The Mach-cap "cooling" `p = min(p, max(pfl, rho*ccap^2))` is applied only in jets mode, not in target mode. That is a constraint applied in one phase and not the other, but it does not matter for the verdict:
  - The target-mode results only feed the stagnation leg, which I set aside below.
  - The arrival thickness is computed in jets/shell mode, where the cap does act.
- At M 28.7 with Mcap 37 the jets are effectively isothermal at 1.5 eV (adiabatic cs 1.92 km/s, isothermal 1.48 km/s). That matches LH17's TL = 1.5 eV. The README never states where M 28.7 comes from; it should.

**Jet initial condition (affects only the asymmetry leg):**
- Jets are fat pancakes of radius rj = fr·R_w·a: 22-72 cm at N = 150 against real muzzles of about 4-5 cm, with length 10 cm.
- Physical jet radii are reached only at N ≥ 2400 with fr 0.3.

**Resolution of the arrival asymmetry (affects only the asymmetry leg):**
- The asymmetry is not converged, and it changes non-monotonically with grid:
  - N 150: rms_q 1.68 (nt 6-16) → 1.27 (nt 24), and f_far 0.98 → 0.80.
  - N 600 fr 0.3: 0.73 (nt 6) → 1.19 (nt 10).
  - N 1200: 0.17 → 0.46.
- The 2x2-quadrant rms saturates at 1.73, so values of 1.66-1.69 mean "all impulse in one quadrant", which is a junction-collection signature.
- The jet-count curve (1.66 at N 36-150, 0.17 at N 1200-2400) is therefore not a physical result. It supports only the qualitative statement "well above 10 %".

**Stagnation leg:**
- The fuel-boundary rms is 0.27-0.40 for every imposed seed from 0.5 % to 575 %, on the coarse nt 6 grid. A result that does not respond to its input over three decades is a resolution floor, not physics.
- So "Q_eng 1 needs an arriving pattern ≤ 0.5 %" and "YOC 0.44 at 0.5 %" are not trustworthy. The track itself names this as its weakest leg.

**`src/qeng.py` (ledger): PASS.**
- Checked line by line against `reactor/plant.py` conventions.
  - House loads are held at the G 22 design size (77.0 MW): pumping 7.35, tritium/vacuum 4.63, site fixed 31.8 scaled by (R/8.94)^2, site thermal 4.35 % of P_th 32.2, Xe plant 1.0.
  - Driver: 27.7 MJ / 0.5 + target 0.133 MJ / 0.1 = 56.7 MWe.
- No house load is zeroed. No energy channel is counted twice: liner kinetic energy is recovered as heat once, and the blanket gain applies to the 80 % neutron share only.
- Small convention: at G ≈ 0 the track recovers the design-size pump heat as thermal output. That gives 0.103 instead of my 0.084. It does not matter.

**Uncited input (minor):** the adverse gun wall-plug 0.227 comes from "1 mg at 55 km/s from 6 kJ" with no source given for 6 kJ per gun. The adverse verdict does not need it: end loss alone gives 0.33.

**Housekeeping:** `results/calibration.json` holds a failed early calibration with negative G. The README says it is unused, and grep confirms that no script reads it.

## 3. Benchmarks against the published sources (opened and compared myself)

**LH17 (arXiv 1612.07368), PDF fetched by me; byte-identical to the track's copy:**
- Table I case 2: 27.6 MJ, rhoL 0.09 g/cc, TL 1.5 eV, LL 1 cm, uL 5.5 cm/µs, Xe, rhoT 6e-5, RT 3.5 cm, B 10.8 T.
- Table II: 2a CR 12.5, Ti 20.8 keV, P 1330 Mbar, gain 22.0; 2b 0.577; 2c 0.84; 2d (end loss 0.010) 2.41.
- Table III: 2e (2x liner thickness) CR 17.9, P 107 Mbar, **gain 0.100**; 2f 0.276; 2g 0.867; 2h (Ar) 3.33.
- All match `src/bench_lh17.py`'s PUB table exactly.
- Sec. III C confirms the following.
  - "at the energy of 31.3 MJ, the gain of 23.5 ... 1-Hz ... 2.5-MW/m2 ... first-wall radius is 5 m".
  - "liner Mach number of 63, the estimated radial expansion of the liner is 15 cm by the time of the target encounter. Clearly, such a liner would achieve much lower stagnation pressures than the liners of 1-2 cm".
- So the source of the thickness kill is LH17's own text.

**Samulyak 2015 (arXiv 1512.01518):**
- Confirmed: 90 Ar jets placed by SCVT; jet density 8.04e-4 g/cc, 100 km/s, M 60, inner radius 137.2 cm, outer 162.7 cm.
- Confirmed: "pressure of 3-dimensional uniform case is almost 80 times higher than that of the 90 jets case" (with target), and "about 50 times" for self-implosion without target.
- The track's jet3d gives a ratio of 1.48-1.59. So jet3d is strongly optimistic about merging, as the README says.
- Note: `runs.py` bench_sam uses v0 = 10 cm/µs (100 km/s), Rw 137.2, Lj 25.5, which is consistent.

**Yates 2020 (arXiv 2002.03006) Table I:**
- Confirmed: highest-to-lowest chord ratios average N 2.9, Ar 4.2, Kr 6.1, Xe 6.6, with sd 0.8 / 1.1 / 1.4 / 3.1.
- The track's Ar 1.45-6.13 (6 of 9 within 2 sd) and Xe 8.9-22 are a fair comparison of the same quantity. The Xe overshoot is consistent with jet3d having no radiation.

**Verdict on benchmarks:** they are real and honestly reported. The jet3d merging benchmark fails in the optimistic direction (merging too gentle). That strengthens rather than weakens a kill. It also means jet3d's asymmetry numbers cannot be used quantitatively.

## 4. Citations (opened)

| claim in README | source opened | what it says | status |
|---|---|---|---|
| LH17 case 2a G 22, 2e G 0.100, R_w 5 m, 15 cm at M 63 | arxiv.org/pdf/1612.07368 | as quoted in section 3 | correct |
| Samulyak 50x / 90 Ar jets | arXiv 1512.01518 (track's download; text checked) | 80x with target, about 50x self-implosion | correct |
| Yates Ar 4.2±1.1, Xe 6.6±3.1 | arXiv 2002.03006 Table I | exactly so | correct |
| HyperJet velocity 5.8 %, mass 12 % | osti.gov/biblio/1808879 | **landing page does not give these**. The full report (the track's downloaded PDF) says "average velocity of 120±7.0 km/s ... mass of 106±13µg" and Fig. 92: "Velocity shows a 5.8% variance and mass shows a 12% variance over these 15 shots". 7/120 = 5.8 %, so it is a standard deviation despite the word "variance". | correct, but the cite should name the full report and Fig. 92 |
| 20 M shots (~7 months), 1 Hz, up to 600 jets | openaccessgovernment.org/...47442/ | "the guns and the first wall to be replaced and recycled after approximately every 20 million shots (~7 months)"; "If the pulse is repeated at 1 Hz"; "up to perhaps 600 in total" | correct (it also gives a chamber radius of about 3 m against LH17's 5 m; the track's R_plant sensitivity covers 4-9 m) |
| world Xe 12 million L | USGS MCS 2026 helium sheet (my fetch got 403; the track's downloaded text checked) | rare-gas table: Xe world total 12 / 12 million L (2024 / 2025) | correct; 12e6 L × 5.894 g/L = 70.7 t |
| gun wall-plug 6 kJ per 1 mg jet | none given | — | uncited assumption; not verdict-bearing |

## 5. Independent recompute (`review/thick_check.py`, output `review/thick_check.json`)

My own 1-D spherical Lagrangian code. It is not derived from jet3d.
- Staggered mesh, quadratic plus linear artificial viscosity, γ 5/3.
- Same temperature cap, same mass (18.19 g), same R_w (500 cm), v 55 km/s, vacuum inner edge.
- Zones are removed at 4.5 cm, with the same trigger: snapshot when 0.5 % of the mass has crossed.
- Command: `heavy --quick python review/thick_check.py` (a few seconds).

| case | mine: 10-90 % thickness at arrival | track (`results/shell.json`) |
|---|---|---|
| M 28.7, cap 37, L 10 cm | **47.6 cm** | 47.1 cm |
| M 28.7, cap 37, L 30 cm | 42.7 cm | 42.1 cm |
| M 28.7, no cap, L 10 cm | 54.4 cm | 53.7 cm |
| M 63, cap 63, L 10 cm | 24.3 cm | (track's M 63 range 9-26 cm) |
| M 28.7, cap 37, L 30, chirp 0.05 | 30.1 cm | (track's timed chirps 24-30 cm) |

- Arrival time is 84-87 µs. My M 63 value is 24 cm, of the same order as LH17's own 15 cm estimate.
- Every case is more than 10 times the 1-2 cm LH17 needs. LH17 gives G = 0.100 at 2 cm and the trend only falls with thickness, so G ≤ 0.1.
- Ledger, my own code, house loads held at the G 22 design size (77.0 MW):

| G | Q_eng | net MWe |
|---|---|---|
| 22 | 2.217 | +162.8 |
| 9.3 | 0.986 | -1.9 |
| 0.1 | 0.094 | -121.2 |
| 0 | 0.084 | -122.5 |

- Jitter: σ_v/v = 5.8 % gives σ_r = 29 cm (a top-hat-equivalent width of 100 cm). An effective width of 1.1 cm needs σ_v/v ≤ 2.6e-4, which reproduces the track's 2.7e-4.

## 6. Verdict by verdict

1. **PJMIF at the LH17 2a point with jets as delivered — killed: HOLDS.**
   - Nominal Q_eng 0.10 (-120 MWe); adverse 0.07 (-187 MWe).
   - The decisive, robust number is the arrival thickness of 42-54 cm against the 1 cm needed. It is reproduced by independent code and agrees with LH17's own Sec. III C. Measured gun jitter is a second, independent kill.
   - The track's asymmetry figures should not be quoted as physics: arrival rms_q 1.66 at N 150, the jet-count curve, stagnation rms 0.27-0.40 and the "≤ 0.5 % seed" threshold are unconverged or coarse-grid floors with fat-jet initial conditions.
   - The kill criterion as briefed ("asymmetry > 10 % at stagnation") is therefore not actually measured reliably. The kill rests on thickness and jitter instead, which is a stronger base.
2. **Ideal uniform 1 cm liner, G 22 — fails the gate: HOLDS.**
   - Nominal 2.22 (+163 MWe); adverse 0.21 (-158 MWe).
   - G ≥ 30 is needed for nominal 3. The adverse corner fails on LH17's own doubled-end-loss case alone.

## 7. What would change this

- Only a jet design that delivers a liner of 2 cm or less at the target could reopen the concept. That needs Mach of about 200 or more, meaning sub-eV Xe at 55 km/s, plus a designed velocity chirp, and shot-to-shot velocity control near 3e-4 against the measured 5.8 %. No published or measured gun is near that.
- A converged MHD and radiation merging run would settle the asymmetry question that the track's runs leave open, but it cannot rescue the concept unless the thickness problem is solved first.
