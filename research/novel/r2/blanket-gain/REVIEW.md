# Independent review of track `blanket-gain` (round 2)

Reviewer: independent verifier, workflow step. No track file was edited. My own files are `REVIEW.md` and `review/` (`check_m.py`, which writes `check_m.json`).

## Summary

**The verdicts hold.**
- The decisive number is $M_{bb}$ = 1.593 / TBR 1.236 for FLiBe90 + 20 cm Be in the sphere. I rebuilt that sphere from the README text without importing `src/`. At full statistics it gives $M_{bb}$ = 1.5925 ± 0.0018 and TBR 1.2356.
- An energy-balance cross-check that does not use KERMA (Q-values plus net leakage) gives $M_{bb}$ = 1.5907. That is 0.1 % from KERMA, so the heating is not double counted.
- Both benchmarks are real and transcribed correctly:
  - Bae 2022 Table 5 and Table 6, OpenMC column.
  - Pereslavtsev 2016: M = 1.35, TBR = 1.37.
- Every ledger I checked reproduces round 1 at M = 1.1 and gives the stated required-gain changes.
- A `QUICK=1` rerun of `run.sh` completed end to end and agrees within QUICK noise. The full-statistics run was not completed (scheduler queue), and the decisive number was recomputed independently at full statistics instead.
- All post-processing steps rerun byte-identically from the transport CSVs.
- Seven of the eight citations I opened say what the README claims. One cannot be opened, and the README already says that claim is unchecked. There is one minor wording error (B1 is called "OpenMC/MCNP/Serpent"; it was Attila-MCNP, OpenMC and Shift).
- The caveats below are real, and most are already disclosed. None changes a verdict. The one the README states least plainly is C8: the two "still miss" verdicts would just cross 1 if electrode and shield heat ($M_{all}$) were counted at full value.

## 1. Rerun

**Full-statistics `run.sh`: not completed.** I started it through the lab's `heavy` scheduler. Each transport step queues separately, and the queue (shared machine, load and memory gates) held steps for 7-53 min each. I cancelled my own full run and ran `QUICK=1 bash run.sh` instead, in a scratch copy of the repo.
- The full-statistics decisive number was recomputed independently instead (section 5).

**`QUICK=1 run.sh`: completed end to end** ("done: results/ written"). It ran bench, sphere scan, geometry scan, hybrid, pareto, plant, dd_xs and hybrid_post. Agreement with the track's committed `results/`, all within QUICK noise:

| Output | Track (full) | Rerun (QUICK) | Note |
|---|---|---|---|
| B1 six-region heat sum (MW) | 465.4 | 466.7 | published 465.5 |
| B1 TBR | 1.0263 ± 0.0024 | 1.0622 ± 0.0085 | published 1.054. Both within 3 %; the gap is about 4σ on the quoted std (see note) |
| B2 M / TBR | 1.3456 / 1.489 | 1.3487 / 1.4895 | match |
| `sphere_scan.csv` (82 cases) | — | max abs dM 0.0155, mean dM −0.0027, max abs dTBR 0.026 | |
| Sphere FLiBe90+Be20 M_bb / TBR | 1.5926 / 1.236 | 1.5873 / 1.230 | |
| `geom_scan.csv` (65 rows) | — | max abs dM 0.0134, max abs dTBR 0.026 | |
| Torus Be20 | 1.5964 / 1.177 | 1.5916 / 1.168 | |
| Electrode pinch Be20 | 1.4076 / 1.172 | 1.4042 / 1.153 | still above the 1.15 floor, but only just |
| Mirror rod HCPB60 | 1.173 / 1.346 | 1.166 / 1.332 | |
| `plant.csv` (109 rows), SFS 3 µs required $Q_d$ | 1.341 (−18.6 %) | 1.343 (−18.4 %) | |
| SFS 1 µs $Q_{eng}$ | 0.966 | 0.965 | still < 1 |
| Mirror η_dc = 0, TBR ≥ 1.15 | 0.918 | 0.915 | still < 1 |
| ARC required Q | 4.431 (−26.9 %) | 4.443 (−26.7 %) | |
| QI / LiquidLine / UV-FI / SteadyMag / MagFuse required gain | 2.906 / 1.675 / 21.54 / 17.34 / 15.95 | 2.914 / 1.680 / 21.60 / 17.39 / 15.99 | |
| Hybrid (side study) Th keff at 0 / 5 / 10 % fissile | 0.0310 / 0.3452 / 0.5880 | 0.0309 / 0.3455 / 0.5884 | DU k at 0 %: 0.2097 vs 0.2084 |

- Every verdict row in `plant.csv` comes out the same in the QUICK rerun. The only row whose stack changed is a downside row: "lowest M_bb, TBR ≥ 1.15" for the 1-D concepts flips from FLiBe7.5_t100 to FLiBe90+Pb10_t100. Both sit near the TBR threshold, and this is not a verdict row.
- The near-critical hybrid rows (k = 0.95) move by up to 10 % (M 219 → 233 for DU, 199 → 178 for Th). That is expected, because 1/(1 − k) amplifies noise. It is a side study only.
- Post-processing (pareto, plant, dd_xs, hybrid_post) rerun separately on the track's committed transport CSVs: `pareto.csv`, `plant.csv`, `plant_check.csv`, `m_by_geometry.csv`, `dd_xs.json` and `hybrid_meaning.csv` are **byte-identical** to the committed files.
- Statistics note (minor): QUICK runs use 3-5 batches, so the quoted per-case std is unreliable; per-case TBR z-scores of 6-8 occur while the absolute differences stay ≤ 0.026. The full-run B1 TBR (1.026) sits 2.6 % under the published 1.054, and the QUICK value 0.8 % over. That spread is larger than the track's quoted ±0.0024 suggests, but it is small next to the 0.92 1-D → 3-D factor and changes no verdict.

## 2. Code review: physics and units

| Item | Finding | Status |
|---|---|---|
| Source energy | 14.06 MeV (point/line/annular sources); M = heat / 14.06 MeV | OK |
| Heating | OpenMC `heating` (KERMA) score in a coupled n-γ run, MeV per source neutron; no eV/keV mixing (`1e-6` used once, eV → MeV) | OK |
| Energy balance | My Q-value balance (14.06 + Σ R·Q − net n+γ energy current out of the blanket) agrees with summed KERMA to 0.1 %. No missing channel and no double counting | OK |
| M_bb definition | Roles fw, mult, bz, back, fission; shield, rod, electrode ends and coils excluded. M_all − M_bb is reported separately (README "Open machines" table) | OK, conservative |
| Fission heating (side study) | OpenMC coupled fission heating includes EFR + EB but not delayed gammas; `hybrid_post.py` adds EGD once | OK |
| Plant ledgers | F(M) = 0.8M + 0.2 for the neutron-bearing share; required-gain change = 1 − F(1.1)/F(M). Hand checks: SFS $Q_d$ = 1.7778 / F(1.4076) = 1.341; ARC F(1.1)/F(1.596) = 0.731 → −26.9 %; D-He3 1.35 × (0.95 + 0.05 × 1.596) = 1.39 | OK |
| Round-1 reproduction | `results/plant_check.csv` matches the r1 values to the 3rd digit (SFS 1.721 vs 1.72; mirror 0.888 vs 0.89; ARC 2.079 vs 2.08; SteadyMag 1.315 vs 1.31). UV-FI is 1.361 vs 1.38 because r1 multiplied by M rather than F(M); the README discloses this | OK |
| Selection rule | `plant.py` takes the best $M_{bb}$ per geometry under a TBR ≥ 1.15 (1-D) floor from `geom_scan.csv`. It is not tuned per concept. The worst breeding stack is also reported (the downside row) | OK |
| 1-D → 3-D TBR | Factor 1.37/1.489 = 0.92 from B2 (HCPB). Applied to FLiBe+Be it gives TBR_3D ≈ 1.08 for the torus (1.177) and the electrode pinch (1.172) | OK, thin margin (caveat C4) |
| Tuned parameters | None found. Densities (FLiBe Janz at 900 K; Be 1.85 × 0.9), steel fractions and Li-6 enrichment are tagged [A] and scanned. Be thickness is the scanned variable, and the Be scan is non-monotonic in TBR as expected (Be10 1.365 → Be30 1.024) | OK |

## 3. Benchmarks

**B1, Bae et al. 2022, ARC.** I opened the OSTI accepted manuscript (https://www.osti.gov/servlets/purl/1866704).
- Table 5 (heating at 525 MW fusion, OpenMC column): FW 7.96, VV inner 35.59, FLiBe channel 72.39, Be multiplier 21.51, outer VV 75.22, FLiBe blanket 252.84, total 465.50 MW. This is exactly the set in `reactor/neutronics/compare_bae.py` that `bench.py` uses.
- Table 6: TBR 1.05367 ± 0.00014 (OpenMC), 1.05382 (MCNP), 1.05334 (Shift).
- The track gets 465.4 MW in total (0.9997) and TBR 1.026 (0.974).
- Region by region the agreement is 0.96-1.016. The near-perfect total is partly cancellation, but every region is within 4.2 %.
- Wording error: the README calls B1 "a published multi-code OpenMC/MCNP/Serpent result". The codes were Attila4MC-MCNP, OpenMC-DAGMC and Shift-DAGMC. There was no Serpent. This does not affect any number.

**B2, Pereslavtsev et al., SOFT 2016, HCPB.** I opened the EUROfusion preprint (https://scipub.euro-fusion.org/wp-content/uploads/eurofusion/WPBBCP16_15579_submitted.pdf).
- It states TBR 1.37 (3-D MCNP5, JEFF-3.2, 60 % Li-6) and "Global energy multiplication 1.35".
- The track's 1-D model gives M 1.346 (0.997) and TBR 1.489 (1.087).
- The published M covers the whole reactor (blanket, VV and divertor). Comparing it with the 1-D M_all is approximately like-for-like.
- The 8.7 % TBR overshoot is the expected 1-D full-coverage effect, and the track uses it, not hides it (the 0.92 factor).

What the benchmarks do not cover:
- Neither benchmark has a solid Be layer thicker than about 2 cm. B1 is ARC's thin Be multiplier. B2 has a lot of Be, but mixed into pebble beds.
- So the thick-Be (15-20 cm) regime that drives the headline is not benchmarked directly. The README says so.
- The B2 agreement on M (Be-rich pebble beds) and the maturity of the ENDF/B-VIII.0 Be-9 (n,2n) data make a large error unlikely. Still, this remains the largest model-form uncertainty (caveat C1).

## 4. Citations opened

| Ref | Claim in README | What the source says | Result |
|---|---|---|---|
| [^bae] Bae 2022 (OSTI manuscript, ORNL page) | ARC multi-code benchmark, table values | Tables 5 and 6 match `compare_bae.py` exactly; the title, authors and journal match the ORNL page | PASS (one wording error: "Serpent") |
| [^peres] Pereslavtsev 2016 | M = 1.35, TBR = 1.37 (3-D MCNP) | "Global energy multiplication 1.35"; TBR 1.37 at 60 % Li-6; build 45/82 cm | PASS |
| [^fischer] Fischer ISFNT-12 p. 18 | 3-D TBR HCPB 1.12-1.15, HCLL 1.09-1.11, DCLL 1.13, WCLL 1.13 | Same table, "DEMO 2015 current design" | PASS |
| [^llnl] LLNL-TR-522137 | "fraction of fissile in thorium fuel with no reprocessing cannot exceed about 15%" | Verbatim | PASS |
| [^reed] Reed, MIT 2011 | "maximum prudent fission power gain of 7.7" | The thesis abstract says this (S.M. thesis, SLEUTH code) | PASS |
| [^enea] ENEA PbLi review 2024 | PbLi density correlation | Khairulin ρ = 10581.8 − 1.229 T kg/m³ (9.72 g/cc at 700 K) | PASS |
| [^sq] CNS significant quantity | 1 SQ = 8 kg Pu or U-233 | Same | PASS |
| [^kammash] Kammash and Orians (zenodo 1280320) | gasdynamic-mirror Th hybrid, U-232 | The record page has no abstract and the PDF link returned HTML to me | NOT VERIFIED. The README already says the claim is unchecked, and it only touches the side study |

## 5. Independent recomputation of the decisive number

Script: `review/check_m.py` (writes `review/check_m.json`).
- It rebuilds the FLiBe90 + Be20 + 100 cm BZ sphere from the README text only:
  - W armour 0.2 cm; EUROFER FW 2 cm at 75 %; Be 20 cm at 1.85 × 0.9 g/cc.
  - 100 cm FLiBe (Li-6 90 %, Janz at 900 K) with 5 % steel.
  - 5 cm back plate at 50 %; 30 cm 60/40 steel/water shield.
  - R0 = 500 cm, 14.06 MeV point source, 600 K data.
- It computes M in two independent ways:
  - (a) summed KERMA heating.
  - (b) a Q-value energy balance with ground-state Q-values read from the ENDF/B-VIII.0 HDF5 files: E_bb = 14.06 + Σ R·Q − (n + γ energy current out through the back/shield surface). This includes the Li-6/Li-7 breakup channels and the per-nuclide (n,γ), (n,2n), (n,p), (n,α) and (n,t) channels.
- Run: 50 000 × 6 = 300 000 histories, 4 threads.

| Quantity | Track (`sphere_scan.csv`) | This check |
|---|---|---|
| $M_{bb}$ (KERMA) | 1.5926 | **1.5925 ± 0.0018** |
| $M_{bb}$ (Q-balance) | — | **1.5907** |
| M_all | 1.5928 | 1.5927 |
| TBR | 1.236 | 1.2356 |
| Be-9 (n,2n) per source n | 1.1057 | 1.1053 |
| Total capture per source n | 0.8065 | 0.8074 |
| FW / armour heat (MeV/n) | 2.87 / 1.34 (README) | 2.87 / 1.35 |

Where the extra energy comes from (Q·R per source neutron, blanket only, MeV):
- Gains: Li-6 (n,t) +5.80, Fe-56 capture +2.41, W capture +1.98 (all isotopes), Be-9 capture +0.51, Cr capture +0.41.
- Losses: Be-9 (n,2n) −1.74, Fe-56 (n,2n) −0.47.
- Leakage past the back plate is only 0.0017 MeV/n.

The physics is that Be adds about 1.1 neutrons per source neutron at a cost of 1.74 MeV. Each extra neutron is then captured with a positive Q, either in Li-6 (4.78 MeV) or in steel/W (6-10 MeV). Capture in structure (Fe, Cr, Mn, W, Ta) adds about 5.2 MeV/n, close to Li-6 (n,t) at 5.8 MeV/n. That is physical (it is the same nuclear data that passes B1/B2). But much of it is deposited in the FW and armour (see C5), and it depends on how much steel and W sit near the Be.

## 6. Caveats (none changes a verdict)

- **C1. Thick Be is outside the benchmarked range.** Disclosed. The 15-20 cm Be stacks give the headline. Be(n,2n) is well measured, but there is no integral benchmark here for a 20 cm solid Be layer.
- **C2. Be inventory.** About 40 m³ / 70 t in an ARC-size machine. Disclosed. Be cost, supply, toxicity and swelling under irradiation are not part of the verdicts.
- **C3. Torus inboard build.**
  - The ARC-size torus with Be20 has about 102 cm of inboard first wall/blanket/shield plus a 65 cm coil block. The inboard BZ is capped at 45 cm.
  - The track did not check that this fits ARC's inboard radial space. If it does not, the inboard stack must shrink, and torus TBR and M fall slightly.
  - TBR is the tighter limit: 1.177 in 1-D, about 1.08 with the 0.92 factor.
- **C4. 3-D TBR factor.**
  - The 0.92 factor is taken from HCPB and applied to FLiBe+Be. Ports and the divertor are not modelled in any geometry.
  - The torus (1.177) and the electrode pinch (1.172) sit just above the 1.15 floor. If a 3-D penalty is larger than 8 %, those stacks drop below a breeding-feasible TBR, and the concept would fall back to Be15 (M ≈ 1.52 torus, 1.35 pinch).
  - Even then, the required-gain reductions are still −24 % and −15 %, so the verdict direction is unchanged.
- **C5. FW heat load.** FW heat rises from 1.24 to 2.87 MeV per neutron (Be5 → Be20), and armour heat from 0.50 to 1.34. Disclosed. This is an engineering cost of the thick-Be option that the M figure does not charge for.
- **C6. UV-FI r1 form.** The track uses F(M) where r1 used M (1.36 vs 1.38 at r1's point). Disclosed. This is the more correct form.
- **C7. Mirror.** The −4.5 % (−11.1 %) mirror gain uses the open-ended rod geometry. The verdict "survives only with direct conversion" is unchanged either way.
- **C8. The two "still miss" verdicts rest on $M_{bb}$.** If the heat in the electrodes, rod, ends and shield were recovered at full value ($M_{all}$), SFS 1 µs would reach $Q_{eng}$ = 1.019 and the mirror at η_dc = 0 (TBR ≥ 1.05, Be15) 1.022. Both are just above 1. The README shows these rows in its full plant table and says to treat $M_{all}$ as an upper bound, because that heat is low-grade or sits in non-blanket parts (Cu electrodes). The verdicts hold on the stated basis. But headline line 8 ("still miss") would read more honestly as "still miss unless electrode/shield heat is recovered at blanket grade".

## 7. Per-verdict check

| Verdict | Holds? | Basis |
|---|---|---|
| SFS pinch 3 µs survives; required $Q_d$ 1.646 → 1.341 | Yes | Arithmetic reproduced; M from the electrode-pinch geometry (4 m column per r1) |
| SFS 1 µs still < 1 (0.966) | Yes, on the stated $M_{bb}$ basis (see C8) | 0.966 full, 0.965 QUICK. Counting electrode/shield heat ($M_{all}$ = 1.551) gives 1.019 |
| Mirror survives only with direct conversion | Yes, on the stated $M_{bb}$ basis (see C8) | η_dc = 0 gives 0.918 (TBR ≥ 1.15) or 0.968 (TBR ≥ 1.05), both < 1. With $M_{all}$ and Be15 it gives 1.022 |
| ARC, QI, LiquidLine, UV-FI, SteadyMag, MagFuse survive with more margin | Yes | Ledgers reproduce r1; M from the sphere/torus is confirmed independently |
| D-He3 is insensitive | Yes | 5 % neutron share |
| FLiBe + thick Be "promoted" as the M lever | Yes, with C1-C5 | Independent M 1.5925 vs 1.5926 |
| PbLi and Pb multiplier "killed as M lever" | Yes | Scan values are consistent; the Pb(n,2n) threshold cost is physical |
| Li-6 enrichment killed as M lever | Yes | ΔM ≤ 0.02 in the scan |
| DU/Th hybrid side study fenced off | Yes | EGD added once; Pu 0.855/n → about 380 kg/yr per 100 MW checked |
