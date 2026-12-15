# Review of round-2 track `garage-ladder`

Independent verifier review. Scratch copies and downloads were kept outside the repo. The only files I added in the track folder are this file and `review/check.py`, which is my own numpy-only script and imports none of the track's code.

Tags: [M] measured or read from a file or source, [X] extrapolated, [N] new computation, [A] assumption.

## Summary

The verdicts hold: R2 and R4 promoted; R0, R1 and R3b survive; R3a, Orbitron and R5 killed. The physics I checked is right. The ring-back formula, the bits calculation, the Bosch-Hale and PSTAR use, the PF-400J and HFNG benchmarks and the CNSC quotes all check out.

One substantive error does not flip a verdict but does change the cost claims. **The 100 kA, 5-50 kV FLASH spark gap cannot carry R2, R3b or R4 at the operating points the track itself models.** The README says the gap's rating limits only R4's 150 kA point. In fact the gap is exceeded at R2's 5 kV ring-back and at R4's 100 kA pinch. That makes the pulsed-platform BOM, the CAD 12.6-22.3k ladder cost and the CAD 11.0-19.1k R2+R4 cost too low by roughly one to three switch-equivalents.

R4 stays rank 1 if the shared platform pays for the switch. It falls to rank 2-4 if R4 alone pays.

## 1. Rerun

- **numpy models: reproduced exactly [M].** I ran `src/main.py` (all non-OpenMC steps) from a scratch copy of the track, using the track's existing `shield_openmc.json` as input. It took about 71 s. All 32 result files were byte-identical to the committed `results/`. The one exception is `summary.json`, which differs only in its `step_seconds` timings.
- **OpenMC transport (`src/shield_openmc.py`, 5e4 particles × 10 batches): not rerun.** I launched the full `bash run.sh`. Its `heavy timeout 900` OpenMC job was still waiting in the shared heavy queue when this review was written, behind a host load near the start limit. README open question 7 reports the same queueing.
  - So the ratio openmc/analytic = 0.99991 [M, from file] is checked only for consistency, not reproduced.
  - It is a vacuum point-source fluence check, and the analytic side is 1/(4πr²) per source neutron.
  - The file values agree with that: 8.842e-7 /cm² at 300 cm.
  - Because `dose.json` uses ICRP-116 AP 429.95 pSv·cm² at 2.45 MeV, the analytic dose of 3.80e-4 pSv/n at 3 m follows independently of OpenMC.

## 2. Physics and units

Checked and correct:
- **Bosch-Hale D-D.** E_cm = E_lab/2 for D on D, and keV units are used consistently.
- **Thick-target yield.** PSTAR proton stopping is velocity-scaled to deuterons (same E/A) and converted per atom. The per-molecule versus per-atom handling for D2 is correct. The track's check value for protons in Ti at 15 keV, 229.6 MeV·cm²/g, converts to 1.825e-14 eV·cm²/atom (×47.87/N_A), as `ddphys.json` reports.
- **Series-RLC ring-back.** The track uses k = exp(-πζ/√(1-ζ²)), ζ = R/(2Z0), and E_ret = k². My RK4 ODE integration of the same circuit gives the same answer [N].

  | Quantity | Track | Mine (closed form and ODE) |
  |---|---|---|
  | Z0 at 195 µF / 100 nH | 22.6 mΩ | 22.646 mΩ |
  | R_max for E_ret ≥ 0.6 | 3.67 mΩ | 3.670 mΩ |
  | k at 5 mΩ | — | 0.7054 (E_ret 0.498) |
  | k at 10 mΩ | — | 0.4911 (E_ret 0.241) |

- **R2 bits.** Over the 3-25 mΩ prior, k runs from 0.125 to 0.812. With the stated 50-shot measurement error this gives 4.69 bits, matching the track [N]. The result is sensitive to the assumed systematic error on k: 5.54 bits at 0.005 and 3.15 bits at 0.03. It is the measurement model, not the physics, that sets this number.
- **Snowplow and drive parameter.** The track uses 780 kA/(m·Pa^0.5). It matches PF-400J's 127 kA at 7.4 mbar against a measured 9 mbar, and 9 mbar sits inside the band.
- **PF-400J scaling laws.** E² law: 1.57e6. I^3.3 law: 8.8e6. Both were recomputed and match.
- **R5 gyroradius [N].** I recomputed v_CIV = √(2eφ/m): 51.0 km/s for H and 36.1 km/s for D. At B_mid = 0.0871 T, ρ_i is 6.1 mm for H and 8.6 mm for D. The radial electrode gap is 17 mm (b - a = 20 - 3 mm), so gap/ρ_i = 2.78 for H and 1.97 for D. Both match the track and both are below 3. The R5 kill holds.
  - Note that the 13 mm in `best_gap_over_rho_i_*` is the axial ring gap, not the radial gap used in the ratio. The label is easy to misread, but the number is right.
- **FuZE scaling.** The track uses Y = 4e7·(I/370 kA)^n with n = 4.1-4.9 [X].
  - Taking FuZE's earlier 200 kA, 1e5 n point (20% D, scaled ×25 to 100% D) with 4e7 at 370 kA implies n = 4.51 [N], inside the track's range.
- **No parameter tuning found.** I found no parameter tuned to close a ledger.
- **Loss channels.** The obvious ones are present: arc and ESR in R2, and pinch-current fraction in R4 and R3b.

## 3. Findings

### A (major for cost and feasibility; no verdict flips). The FLASH gap is over its rating at the operating points the track models

The BOM (`bom/group_pulsed_platform.csv` line 3) buys one Hofstra FLASH gap, rated 5-50 kV, 100 kA max and 18 nH, at USD 1678 (CAD 2421). I opened the Hofstra page and it confirms those ratings. The other Hofstra model, FLARE, is also 100 kA. The BOM note says "100 kA rating caps R4 at 100 kA", and README lines 17, 379 and 392 say only R4's 150 kA point is affected.

That is not what the track's own numbers show:
- **R2.** `results/r2_ringback.csv` gives I_peak = 229 kA at 5 kV, 80 nH, 2 mΩ [M].
  - My script gives 115-221 kA over 80-100 nH and 3-25 mΩ at 5 kV [N]. Only the 200 nH, 25 mΩ corner is under 100 kA (95 kA).
  - Keeping R2 at 100 kA needs a 2.3-5.3 kV charge, mostly below the gap's 5 kV self-break minimum. A triggered gap near its minimum voltage also has trigger jitter and prefire problems.
- **R4.** The prior is quoted at 100 kA *pinch* current. With the 0.5-0.8 pinch fraction the track itself uses, the switch carries 125-200 kA at the 100 kA point and 188-300 kA at 150 kA [N].
  - `pinch.json` R4 `V0_kV_range` is 3.84-12.0 kV [M]. The low end is below the gap's 5 kV minimum.
- **R3b.** The short-circuit current is 192-300 kA at 6-8 kV and 80-120 nH [N]. `r3b_shared_bank_dpf.csv` has about 146 kA at pinch [M].
- **R3a.** R3a uses its own small bank at 127 kA, which is also over 100 kA. R3a is killed anyway.

Consequences:
- The pulsed platform needs a switch rated for about 250-300 kA (several gaps in parallel, a rail gap, or an ignitron or solid-state switch), or the bank must run well under its design current.
- The quoted costs are low by about CAD 2.4-7.3k: one to three extra gap-equivalents [A], plus parallel-trigger hardware that is not costed. That covers the ladder (12.6-22.3k), R2+R4 (11.0-19.1k) and R2 alone (9.3-14.5k).
- Rank sensitivity [N], ladder-marginal basis, from `review/check.py`:

  | Who pays for the extra switch | Rank order (bits/kCAD) |
  |---|---|
  | R2 (the shared platform), +1 to +3 gaps | R4 1.72 stays first; R2 falls to 0.33-0.25 |
  | R4, +1 gap | R0 1.29, R4 0.89 |
  | R4, +3 gaps | R0 1.29, R1 0.60, R3b 0.59, R4 0.46 (R4 fourth) |

- The verdict "R2 and R4 promoted" still holds as a bench program. The README's "1.72 bits/kCAD, rank 1 in 117 of 162 scan points" is conditional on the switch cost sitting with R2. The README already states R0 goes first in build order.
- **The fix.** Re-cost the switch for at least 250 kA peak and state who carries it. The wording "the spark gap is rated 100 kA" in the R4 row should become "the switch must carry 125-300 kA".

### B (judgment; no verdict flip). R2's gate weight 1 credits a garage loop with reactor-scale information

R2 measures the loop resistance of *this* bank, gap and bus (3-25 mΩ prior). A reactor-scale recovery circuit has a different switch, bus and ESR. Giving R2 the full gate weight (1, the same as R4's physics question) inflates its 4.69 bits.

The README's own "R2 demoted" line nearly admits this: a cheap gap at ≤3 mΩ "trivially answers" the question. R2 is still the right first step on the pulsed bank, because R4 cannot run without it. Its promotion is justified as R4's commissioning, not as independent information at weight 1.

### C (minor). The R4 prior mixes two currents

The R4 yield prior spans 4.65 decades over 100-150 kA. At fixed 100 kA it is 3.92 decades (`pinch.json` `prior_width_decades_100kA`) [M]. Part of the width comes from current, which is known on the shot, not from physics. That overstates R4's bits by about 0.24 bits [N]. This does not change the rank.

### D (minor). The FuZE anchor was not opened by the track; it checks out with a small discrepancy

README footnote: "Not reopened here [X]". I opened arXiv:2408.05171 (Ryan et al.).
- The abstract gives "average plasma currents of 370 kA and D-D fusion neutron yields of 4×10^7", with 100% D.
- The body reports 433 discharges at a mean plasma current of 336 kA.
- Anchoring at 336 kA instead of 370 kA raises Y(100 kA) by 1.48x (n = 4.1) to 1.60x (n = 4.9) [N]. That is small against the 3.9-decade prior.

### E (hazard note; already partly flagged). Bank energy and reversal

I opened the CFO 32349 surplus page: "206 µF, 22 kv. Measured capacitance: 195 µF, Equiv. Series Ind.: 0.04 µH", USD 695, used, sold as-is, 350 lbs. It gives no peak-current or reversal rating.
- At 22 kV the bank stores 47 kJ, well above the 1.4-14 kJ the track operates at. Interlocks or charger limits should stop anyone charging it to nameplate.
- R2 rings it through 50-80% reversal by design. README open question 3 already flags the reversal rating. I endorse that flag as a gate before R2.

### F (framing). The promotion of R4 depends on the cost basis

On the alone-on-existing-lab basis (`rank_nominal.csv`, `rank_stability.csv`) R4 is 4th at 0.32-0.33 bits/kCAD and rank 1 in no scan points. The ladder-marginal basis is a reasonable way to rank a ladder, and the README states it. A reader should still know the headline "rank 1" is basis-dependent.

### G (minor). Citation details for the HFNG benchmark

I opened arXiv:1803.03723. It confirms about 3e8 n/s total and Table 1's 1.04e7 (1 aperture) and 2.30e7 (19 apertures), a ratio of about 2.2 against 2.6 expected, attributed to beam spreading. Target bias is up to -120 kV. Three points:
- **Author.** The first author is Ayllon (Waltz is a co-author). The README footnote calls it "Waltz et al.".
- **The 3.7 mA figure.** It is a Child-Langmuir estimate per ion source (observed limit about 3.5 mA). The HFNG has two sources, and the paper gives 7.4 mA for both. The paper does not say clearly which current produced 3e8 n/s.
  - If both sources ran, the model is 0.65-1.9x rather than 1.3-3.8x high.
  - Either way the benchmark is within a factor of about 4 against a 4.7-decade prior. R1's verdict does not change.

Also, the UltraVolt charger line in `bom/group_pulsed_platform.csv` names the 30C24-P125 (30 kV) but its price URL points to the 20c24p125 part page. The price may belong to a different model. This is a minor price-provenance problem.

## 4. Benchmarks are real

- **HFNG, arXiv:1803.03723.** Opened and real. The numbers match, apart from the current ambiguity in G.
- **PF-400J, Silva et al., APL 83, 3269 (2003).** Opened. 880 nF, 38 nH, 20-35 kV, T/4 about 300 ns, 127±6 kA at 9 mbar, about 400 J, Y_max (1.06±0.13)e6, laws Y = 1e7·E² (kJ) and Y ∝ I^3.3 (kA). All match the README table.

## 5. Citations checked

- **Hofstra FLASH and FLARE pages.** The ratings match the BOM. The finding is A, which is about how the rating is applied, not what it is.
- **Surplus CFO 32349 page.** Matches (195 µF, 40 nH, USD 695). No current or reversal rating is listed.
- **FuZE, arXiv:2408.05171.** 4e7 at 370 kA confirmed. See D for the 336 kA mean.
- **CNSC texts (NSCA, SOR/2000-204, -205, -207, consolidated XML).** Every quote in `src/cnsc.py` is verbatim: Class II (d) and Class IB definitions, "nuclear substance (a) deuterium...", "fusion reactor or subcritical nuclear assembly", s.9 "does not contain a nuclear substance", s.15(14)(a) "200 µSv per hour", and SOR/2000-207 s.5(1)(d) "less than 10 kg in any calendar year". The README treats CNSC classification of a D2 pinch as an open question rather than a settled one, which is right.
- **HFNG and PF-400J.** See section 4.

## 6. Independent recomputation of the decisive number

The decisive R2 number is the loop resistance for E_ret ≥ 0.6. The decisive R4 number is whether the switch carries the pinch. `review/check.py` (numpy only) gives:
- R_max = 3.670 mΩ by both the closed form and the RK4 ODE;
- R2 bits = 4.69;
- the peak switch current table that supports finding A.

Run it with `python3 review/check.py` from the track folder. It runs in about 1 s.

## 7. Verdict by verdict

| Rung | Track verdict | Holds? | Note |
|---|---|---|---|
| R2 | promoted | **Holds**, with correction | Physics and bits correct. Cost too low (A). Weight 1 is generous (B). Promote as R4's commissioning step. |
| R4 | promoted | **Holds**, conditional | Rank 1 only on the ladder-marginal basis with the switch cost borne by the platform (A, F). The switch must carry 125-300 kA, not 100 kA. |
| R0 | survives (do first) | Holds | Cheap and calibrates everything downstream. I did not re-derive its counting statistics in detail. |
| R1 | survives | Holds | HFNG benchmark real. The model is within about 4x either way (G). |
| R3b | survives (optional) | Holds | Also over the gap rating (192-300 kA short circuit). Same switch fix as A. |
| R3a | killed | Holds | Replica, 0.60-decade prior, last in 96% of scan points. |
| Orbitron | killed | Holds | Same information as R0. Weight-only value. |
| R5 | killed | Holds | gap/ρ_i of 2.78 (H) and 1.97 (D) independently confirmed, below 3. |

D-D only throughout. No rung uses tritium.
