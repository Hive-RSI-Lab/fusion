# R3-review: independent review of the reactor neutronics

Reviewed 2026-12-15 by an agent on Opus that built none of the model. It was given the files (`reactor/neutronics.md`, `reactor/neutronics/`, `reactor/tools.md`) and the two papers, not the builder's conclusions. It reran the tests, read the code and checked the quoted paper numbers against the papers.

Scope: `reactor/neutronics.md`, `reactor/neutronics/*.py`, `cases/`, `run_coil_fast.sh`, `runs/bae2022/`, `runs/scan/`.

## Verdict

No blocker. The TBR and region-heating benchmark against Bae 2022 holds, the fast-neutron coil method is sound, and the Polygon surface fix is real. The coil-fluence benchmark was not like-for-like (ring source and our own coil fill against Bae's uniform source and their fill), the coupled runs' noisy coil fluence could leak into the scan table, and several sentences in the write-up were wrong or unsupported. All are handled below.

## Findings and how each was handled

| # | Finding | Handling |
|---|---|---|
| 1 | The coil benchmark compares a ring source and our winding pack with Bae's uniform-source Shift result and their coil fill. Also report the other coil cells, and say what the factor-of-2 tolerance covers. | New case `cases/bae2022_uniform.json` (uniform volumetric 14.06 MeV source, Bae's TF fill via `coil_mix: bae2022`), judged in `compare_bae.py`: 5.3e17 ± 9 % n/cm² per FPY against Bae's 6.46e17 (×0.83, within ×0.5 to ×2), coil life 5.6 against 4.64 FPY. The ring run is kept as a sensitivity, not judged. The rest of the front layer and the inboard leg are printed for each run. The write-up says the ×2 covers Bae's "magnet region", whose extent is not given. |
| 2 | Coil heating is not compared with anything; and Sorbom's Table 6 region heating disagrees with this model and is not mentioned. | `compare_bae.py` adds a TF coil heating row against Sorbom's 14 kW (16.5 ± 1.1 kW, ×1.18), marked "different build, not judged". The write-up quotes Sorbom's Table 6 against ours and says why it is not used as a benchmark. |
| 3 | "Neither paper gives the coil mix" is false: Sorbom gives 45.9 % Cu, 8.0 % REBCO tape, 46.1 % steel; Bae a 50/50 copper-steel and SS316L fill at 8.48 g/cm³. | Sentence corrected in Materials and Decisions. `tokamak.bae_tf_coil()` and the `coil_mix` option added; the benchmark coil run uses Bae's fill. Test `test_coil_mix`. |
| 4 | `scan.load_results` let a coupled run's coil fluence (analog or noisy weight windows) into the summary when no `coil_fast.json` existed. | Fixed: fluence fields are blank unless `coil_fast.json` exists; coil heating still comes from the coupled run. Test `test_coil_fluence_only_from_fast_run`. `runs/bae2022/compare.md` and `runs/scan/summary.*` regenerated. |
| 5 | `run_coil_fast.sh` hid failures and used a relative scratch path after `cd`. | Rewritten: absolute scratch path, `FAILED:` lines on stderr, a list of missing cases and exit 1 at the end. |
| 6 | With the ring source, the 5 cm radial window bins straddle the ring radius. | `coil_fast.py` shifts the bin grid so the ring sits at a bin centre. |
| 7 | "Bae's independent models" overstates it: one model through three codes. | Reworded. |
| 8 | Sorbom's TBR 1.1 uses a 1 cm W first wall; Bae and this model use 0.1 cm. | Said in the benchmark section, as a likely part of the gap to Sorbom. |
| 9 | κ 1.84 is Sorbom's; Bae do not list it. | Cited to Sorbom 2015 Table 1. |
| 10 | "Coil life depends far more on the shield than on wall load" is not shown. | Shown with numbers from the scan (coil table and "What it means"). Doubling the wall load from 1.31 to 2.62 MW/m² (R0 4.0 to 2.8 m) raises the hot-spot fluence ×2.25 (4.87e17 to 1.10e18 per FPY). At a fixed 51 cm, changing the shield material (WC+B4C to B4C) raises it ×9 (3.4e17 to 3.0e18). Changing the WC+B4C thickness from 30 to 70 cm changes it ×1700 (1.68e19 to 1.0e16). The claim stands; the write-up now gives these numbers. |
| 11 | The write-up promised a peak heating in mW/cm³ that no table shows; the hot spot is a cell average. | Sentence replaced: coil heating is the inboard-leg total; the hot-spot fluence is called a cell average over 3 cm × 1 m. |
| 12 | The outboard TF leg is not "filled at 35 %": the shell is continuous and only its heating is multiplied by 0.35. | Decisions line corrected. |
| 13 | Borated water: 0.0047 B/H2O by atoms is 0.28 wt %, not 0.35; density assumes cold water. | Code comment and write-up corrected (0.28 wt %, coolant below 100 °C assumed). |
| 14 | No S(α,β) thermal scattering data are used; not disclosed. | Added to Limits (as in Bae 2022; affects thermal neutrons, not the fluence above 0.1 MeV). |
| 15 | `run_or_reuse` reused a statepoint by particle count alone, so a changed case could reuse an old run. | It now also checks a sha256 of the exported model XML (`model.sha256` in the run directory). |
| 16 | The first window pass runs with no windows. | Cost only; noted in Method. |
| 17 | A test docstring said every scan case is checked for duplicate surfaces; three are. | Docstring corrected. |

## After the fixes

State after the fixes, checked by the builder:

- `python -m unittest test_neutronics`: 9 tests OK, including `test_coil_mix` and `test_coil_fluence_only_from_fast_run`.
- The like-for-like coil benchmark (finding 1) gives ×0.83 of Bae's hot-spot fluence, inside the factor-of-2 tolerance.
- Every scan case now has a coil number from its own fast-neutron run (`runs/scan/summary.csv`, 32 cases). The design point gives 9.3 FPY with the 51 cm WC+B4C shield and 51 FPY with 60 cm.
- The blanket-gain cases were added after the review: `be20out_wcb4c` gives TBR 1.404, M 1.446 and 9.3 FPY; `be20_wcb4c` gives 1.465, 1.549 and 63 FPY. These two rows have not been seen by a reviewer.
- The tick labels on the shield-thickness panel of `figures/scan.png` were fixed.
- Code and cases were pushed in 4843cde. The scan results, this review and the write-up follow in the next commit.
