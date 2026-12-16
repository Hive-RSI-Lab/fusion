# R2 be20 check

An independent check of the thick-beryllium blanket rows (`reactor/neutronics.md`, code 4843cde, results e96bbca) and the plant rows built on them (commit 9096705; `reactor/plant.py`, `reactor/results/what_if_blankets.md`, `research/ideas.md`), asked for by the lab lead before the lead idea is taken further. The checker wrote the R1 to R4 review and the rescan check, and built none of this. Checked 2026-12-16 against commits 8412be1 and b2c902f (main at the time of the check).

## Verdicts

| # | Item | Verdict |
|---|---|---|
| 1 | Geometry and materials against the radial build | **Pass, with notes.** The 20 cm of Be is in the transport model where the plant puts it, and the inboard build grows by the 17 cm the plant charges. The model is 2-D axisymmetric (not 3-D), at ARC size, with solid uncooled Be over the whole wall and no divertor. |
| 2 | Be cross sections and temperature | **Pass, with one caveat.** ENDF/B-VIII.0 at 900 K for every blanket material; M at blanket temperature is summed over the right regions. The Be benchmark quoted as ±4 % is one-sided at this thickness: at 19.8 cm the code over-predicts neutron multiplication by 3.6 %. That is worth about 1.2 % of M and does not flip the result. |
| 3 | Tallies behind TBR, M and coil fluence | **Pass.** A hand energy balance from my own reaction-rate tally gives 21.8 MeV per source neutron against the heating tally's 21.81. The neutron balance closes with no leakage. |
| 4 | Statistical convergence | **Pass.** TBR ±0.001, M ±0.001 at 10⁶ histories; coil fluence ±6 to 8 % with both halves of the run agreeing. |
| 5 | Independent rerun | **Pass.** be20, be20out and the 3 cm design case rerun on new seeds: TBR and M within 1.3σ of the stored rows. |
| 6 | Plant rows: M, inboard build, Be mass and cost | **Pass as coded, with a reservation on cost.** All six rows reproduce to the printed digit at both commits. The Be is costed at 85 % of the mass the transport model holds, at a raw-material price with no fabrication, and 270 t is 63 % of a year's world mine output. |
| 7 | Port factor applied once and only once | **Pass.** It appears only in the two `_ports4` rows, once each on hot M, first-wall M and TBR. Its source is a sphere with empty cone ports, not this tokamak. |
| 8 | The claim on the ideas page | **Holds as coded.** be20 all round with ports: 3.06 / 1.98 on IPB98 and 3.12 / 2.73 on the 2026 fit, passing (2.99 was the adverse figure before commit b2c902f). be20out with ports: 2.96, failing. |

**Bottom line.** The numbers are right for the model as built: the blanket rows reproduce on independent seeds and the plant rows to the printed digit. be20 all round passes at M 1.437 against a threshold of 1.382, a margin of 3.8 % in M (1.9 % in Q_eng). The port-free row has 10.6 % to give before it fails, and the losses I could put a number on take 9.6 of that: ports 7 % as coded, Be at the 90 % density the plant costs 1.5 %, the Be benchmark 1.2 %, machine shape 0.2 %. Be thermal scattering costs nothing (+0.1 %). Together they leave M at 1.397, which is 1.1 % above the threshold, a Q_eng of about 3.02 against 3 (read off my M sweep). At 80 % Be density with the same losses it fails (1.376); the break-even is about 83 %. So it passes by a thin margin, and "lead, not yet proven" is the right label. What is not in the model and could flip it: a divertor (the model has Be over 100 % of the wall; the pass survives about 17 % uncovered), a real port layout, and the structure and coolant a 20 cm Be layer needs to carry 58 % of the neutron power. be20out fails for any port loss above 3.6 %.

## How it was run

- **Code.** Clean exports of commits 8412be1 and b2c902f (`git archive`), not the working tree. Between the two, only the scan side changed (adverse loads held at the larger size); `neutronics.md`, `plant.py` and the neutronics code are identical. No commit landed on main after b2c902f during the check.
- **Unit tests** on the b2c902f export: `test_plant` 39, `scan.test_scan` 31, `neutronics.test_neutronics` 9, all passed.
- **Neutronics.** The committed `tokamak.py` and case files, driven by my own runner (same model builder and post-processing, my own seed, and optional changes to one thing at a time). OpenMC 0.16.0, ENDF/B-VIII.0, coupled neutron-photon, 10⁶ histories per rerun (5×10⁵ for the balance run).
- **Plant rows.** The committed `plant.py` and `run_scan.py` with the lab's POPCON cache read only (four machines of that cache were rerun afresh in the rescan check). The full scan was rerun for the four blanket rows at both commits.
- **Port model.** The 3-D port model had not landed when this was written. One interim number from it is quoted in section 5 and is not checked.

## 1. Rerun of the blanket rows

Each cell: stored row / my rerun (new seed 20261216, 10⁶ histories). Heat by region in MW of the 419.6 MW neutron power.

| | be20 (20 cm all round) | be20out (20 cm out, 3 cm in) | design (3 cm) |
|---|---|---|---|
| TBR | 1.4651 ± 0.0011 / 1.4660 ± 0.0009 | 1.4036 ± 0.0011 / 1.4059 ± 0.0015 | 1.1863 ± 0.0016 / 1.1883 ± 0.0011 |
| M total | 1.5490 ± 0.0009 / 1.5492 ± 0.0006 | 1.4457 ± 0.0008 / 1.4472 ± 0.0008 | 1.2005 ± 0.0008 / 1.2013 ± 0.0006 |
| M at blanket temperature | 1.5457 / 1.5459 | 1.4348 / 1.4363 | 1.1894 / 1.1903 |
| First wall | 8.12 / 8.09 | 8.05 / 8.04 | 7.85 / 7.81 |
| Inner vessel | 37.09 / 37.12 | 36.88 / 36.88 | 36.13 / 36.19 |
| FLiBe channel (2 cm) | 188.6 / 188.7 | 157.2 / 157.6 | 91.96 / 91.90 |
| Be multiplier | 245.6 / 245.6 | 189.1 / 189.4 | 60.22 / 60.17 |
| Outer vessel | 64.64 / 64.69 | 64.44 / 64.48 | 67.64 / 67.71 |
| FLiBe tank | 103.4 / 103.4 | 144.4 / 144.4 | 233.4 / 233.7 |
| Tank wall | 1.13 / 1.14 | 2.00 / 2.00 | 1.99 / 1.99 |
| Shield | 1.41 / 1.39 | 4.57 / 4.56 | 4.65 / 4.63 |

- The largest difference is 1.3σ (be20out, TBR and M). The large regions (vessel, channel, Be, tank) agree within 0.3 %; the small ones (first wall, tank wall, shield) within 1.3 %, which is their own statistical error.
- `plant.py` carries hot M 1.545 and 1.434 and TBR 1.465 and 1.404: the stored values, rounded down.
- `neutronics.md`, the stored `results.json` and `coil_fast.json`, and `summary.csv` agree with each other on every be20 figure.
- **Coil fluence** was not rerun. The stored runs give 4.79e16 n/cm² per full-power year for be20 (±7.5 %, halves 4.72e16 and 4.85e16) and 3.22e17 for be20out (±6.1 %, halves 3.27e17 and 3.17e17), which are the page's 63 and 9.3 years.

## 2. Geometry, materials and cross sections

**The stack, plasma outward** (from the model my rerun built): 0.1 cm tungsten first wall, 1 cm Inconel 718, 2 cm FLiBe channel, 20 cm Be, 3 cm Inconel, FLiBe tank (18.9 cm inboard, 116 cm outboard), 3 cm tank wall, 3 cm gap, 51 cm WC+B4C shield inboard, coil. FLiBe at 90 % Li-6, all at 900 K.

- **Inboard build: pass.** Plasma edge to coil front is 83.0 cm with 3 cm Be and 103.0 cm with 20 cm; the plant's `d_in` goes 0.85 to 1.02 m. The peak field follows by hand: 11 × 7.5 / (7.5 − 1.92 − 1.02) = 18.07 T, against 17.43 T before.
- **Outboard build: noted.** The plant's outboard build is 1.75 m (1.92 m with Be) against the transport model's 1.57 m (1.74 m). The plant side is the larger, so it is not kind to the claim. It moves cost only.
- **Machine size: no effect.** The rows are computed at ARC size (R 3.3 m, 525 MW) and applied to machines of R 7.5 m and up. I reran be20 at the R7.5 shape (R 7.5 m, a 1.92 m, κ 1.8): hot M 1.5426 against 1.5457, 0.2 % lower, TBR 1.4666.
- **Coil life is quoted at ARC wall load.** The mean neutron wall load is 1.96 MW/m² in the model and about 1.5 MW/m² at the R7.5 design, so 63 years is on the safe side there.
- **The Be is solid, full density, and cools itself.** The model's multiplier is pure Be at 1.85 g/cm³ with no coolant or structure in it, and it takes 245 MW of the 420 MW of neutron power (58 %), about 5 MW/m³ on average and more at the front. A 20 cm slab cannot shed that by conduction to its faces without the middle running several hundred kelvin hotter, so a real layer needs coolant and structure inside it. The plant already costs the Be at 90 % packing; the transport model does not. I reran be20 with the Be thinned to 80 % density and nothing put in its place: hot M 1.5008 against 1.5457 (−2.9 %), TBR 1.4660 ± 0.0015 (unchanged, the tank makes up what the channel loses). Read linearly, the plant's 90 % costs 1.5 % of M. A real filler (FLiBe, helium, steel) would not behave like empty space, so this is a size-of-effect figure, not a design number.
- **Where the tritium is made.** 1.04 of the 1.465 comes from the 2 cm FLiBe channel in front of the Be and 0.41 from the tank; 0.017 is tritium born in the Be itself, which a FLiBe loop does not collect. Dropping that last part leaves 1.448, so nothing turns on it.
- **Cross sections: pass.** ENDF/B-VIII.0 has 900 K data for Be, Li, F, Ni and W, so no interpolation is involved. M "at blanket temperature" is first wall + vessel + channel + Be + tank (the regions ARC cools with FLiBe); shield heat is left out. Region sums by hand match `M_hot` in both rows.
- **No thermal scattering law for Be.** The model treats Be as a free gas. With the Be-metal S(α,β) added (same seed as my be20 rerun): hot M 1.5479 against 1.5459 (+0.1 %), TBR 1.4593 ± 0.0014 against 1.4660 ± 0.0009 (−0.5 %, about 4σ). Nothing is lost on M; TBR drops by 0.007.
- **The benchmark band is one-sided at 20 cm.** `neutronics.md` says "allow about ±4 %" from Be-sphere C/E of 0.97 to 1.04. The blanket-gain table behind it (`research/novel/r2/blanket-gain/results/review_be_bench.csv`) rises with thickness: 0.973 at 3.2 cm, 1.007 at 10.3 cm and 1.036 ± 0.033 at 19.8 cm, the one point outside the experiment's error. So at this thickness the code makes about 0.07 too many neutrons per source neutron. From the reaction rates in my balance run, each one less costs 3 to 4 MeV of heat (a capture lost, less the 1.6 MeV the (n,2n) reaction no longer takes), which is 1.0 to 1.3 % of M, and about 0.05 of TBR.

## 3. Tallies and convergence

- **TBR** is the `H3-production` score over all cells. **M** is neutron plus photon heating over all cells divided by 14.06 MeV (the plant uses 14.07/17.59 for the neutron share; the 0.07 % difference is nothing).
- **Energy balance by hand.** My own tally of reaction rates by nuclide (5×10⁵ histories, seed 7) gives per source neutron: Be (n,2n) 1.076; Li-6 (n,t) 1.444; radiative capture 0.490, of which Ni-58 0.156 and Be 0.064. Multiplying each by its Q-value and adding the 14.06 MeV source gives about 21.8 MeV. The heating tally gives 21.81 (M 1.551 in that run). The heat is not double counted.
- **Neutron balance.** 1 source + 1.143 from (n,2n) = 2.143 neutrons; absorptions 2.144. Nothing leaks, as it should not from a port-free model with a thick shield.
- **Statistics.** 10⁶ histories give ±0.001 on TBR and M, twenty times smaller than any margin in question. The coil runs (weight windows, fast neutrons only) have 6 to 10 % errors and their half-runs agree within that.
- **be20out's "about 51 years with the 60 cm shield"** is carried over from the 3 cm design case's 60 cm run, not run for be20out. It is labelled so.

## 4. Plant rows

All at the closest design (PT R7.5 B11 q\*3.36, pulsed, 50 MW), rerun from the committed code at b2c902f. Each of these equals the ideas page and `what_if_blankets.md` to the printed digit. Q_eng (net MWe).

| Row | Hot M | IPB98 nominal / adverse | 2026 fit nominal / adverse | Gate | Be | Inboard build, peak field |
|---|---|---|---|---|---|---|
| assumed | 1.200 | 2.80 (455) / 1.79 (245) | 2.86 (408) / 2.49 (459) | fail | none | 0.85 m, 17.4 T |
| design (3 cm) | 1.190 | 2.79 / 1.79 | 2.85 / 2.48 | fail | 40 t, $65M | 0.85 m, 17.4 T |
| be20out | 1.434 | 3.05 (552) / 1.98 (316) | 3.12 (493) / 2.73 (563) | pass | 176 t, $281M | 0.85 m, 17.4 T |
| be20 | 1.545 | 3.17 (597) / 2.06 (350) | 3.23 (534) / 2.83 (612) | pass | 270 t, $432M | 1.02 m, 18.1 T |
| be20out, 4 % ports | 1.348 | 2.96 (516) / 1.91 (290) | 3.03 (462) / 2.64 (525) | fail | 176 t, $281M | 0.85 m, 17.4 T |
| **be20, 4 % ports** | 1.437 | **3.06 (553) / 1.98 (317)** | **3.12 (494) / 2.73 (564)** | **pass** | 270 t, $432M | 1.02 m, 18.1 T |

- **Commit b2c902f changed one figure in these rows:** the 2026-fit adverse, from 2.99 to 2.73 for be20 with ports (2.89 to 2.64 for be20out), because adverse loads are now held at the larger size. No pass or fail moved.
- **Full scan: pass.** Rerun at both commits: be20 with ports 33 designs on 6 machines, cheapest PT R9.5 B9 q\*3.36 at 75 MW with 3.12 / 3.04 nominal and 1.58 / 1.74 adverse; be20out with ports 0; be20 port-free 83 on 15; be20out port-free 33 on 6. All as in the lab's table.
- **M reaches the plant as the blanket says.** `M_hot` = 0.019 + 0.245 + 1.281 = 1.545 (be20) and 0.019 + 0.246 + 1.169 = 1.434 (be20out): first wall, vessel and blanket columns of the region table. Shield heat (0.003 and 0.011) goes to `M_low`.
- **The inboard build** adds 0.17 m for be20 and nothing for be20out; both add 0.17 m outboard. Taking the extra build out changes cost and peak field only, not Q_eng.
- **Be mass by hand: pass.** Plasma surface 810 m² × 0.20 m × 1665 kg/m³ = 270 t; × $1,600/kg = $432M.
- **No unit test covers these rows.** `test_plant.py` tests only the `_provisional` rows. Nothing pins `be20`, `be20out` or the `_ports4` rows to the neutronics results.

## 5. Port factor

- **Applied once: pass.** The factor is in `plant.py` only, in the two `_ports4` rows: ×0.93 on `M_hot`, `M_fw` and TBR for be20, ×0.94 on M and ×0.955 on TBR for be20out. `M_low` is not cut (it is 0.2 % of M). Nothing in `run_scan.py`, `what_if.py` or the ledger applies it again, and the neutronics rows are port-free.
- **Where it comes from.** `research/novel/r2/blanket-gain/src/review_runs.py` (`port_sphere`): a 5 m sphere of the layer stack with an empty double-cone port of 4 % of the solid angle and a vacuum boundary. Its results table gives M ×0.934 and TBR ×0.955 for the FLiBe + 20 cm Be stack. The blanket-gain README calls it "a pessimistic bound because a real port is not empty". The ideas page calls it "an estimate from 1-D void studies", which is fair.
- **The range in `neutronics.md` mixes stacks.** "TBR ×0.93 to 0.955, M ×0.93 to 0.94" spans four different stacks. For the Be20 stack alone it is TBR ×0.955 and M ×0.934. The be20 row's TBR ×0.93 is harsher than its own stack's figure; nothing turns on it (TBR 1.36 against 1.1).
- **Be mass is not reduced for ports.** Small, and against the claim.
- **Interim 3-D port figure, not checked.** The port model's first run (be20out, 4 % open area with plugs and divertor slots, 5×10⁵ histories, posted as interim) gives hot M 1.376 and TBR 1.350, ratios 0.959 and 0.962 to the port-free row. If it stands, be20out still fails, by 0.4 % in M. The same ratio on be20 would give 1.48, or about 1.44 with the other losses of section 6 taken off as well.

## 6. What changes the claim

**The threshold.** At the closest design Q_eng rises 0.0105 per 0.01 of hot M, and the binding condition is the IPB98 nominal ≥ 3. My M sweep on the be20 build passes from 1.39 and fails at 1.38; by interpolation the threshold is 1.382. The lab's "passes start at M 1.39" agrees.

| Change | Hot M, be20 | Result |
|---|---|---|
| Port-free row | 1.545 | pass, 10.6 % above the threshold |
| With the coded ×0.93 port factor (the claim) | 1.437 | pass, 3.8 % above |
| Port loss at which it fails | | 10.6 % of M. The ask to the port modeller says "if the 3-D ports cost more than 7 %, it fails"; as coded it fails only beyond 10.6 %. |
| Be benchmark: code 3.6 % high on multiplication at 20 cm | −1.0 to −1.3 % | with ports 1.420: pass |
| Be at 80 % density (rerun) | 1.501 (−2.9 %) | with ports 1.396: pass, 1.0 % above. At the plant's 90 %, read linearly: 1.523, with ports 1.417 |
| Be S(α,β) (rerun) | 1.548 (+0.1 %) | no change; TBR −0.007 |
| Machine shape R7.5 (rerun) | −0.2 % | no change |
| Ports ×0.93, benchmark −1.2 %, shape −0.2 %, Be at 90 % density | 1.397 | pass, 1.1 % above (Q_eng about 3.02) |
| The same with Be at 80 % density | 1.376 | **fail**, 0.4 % below. Break-even Be density about 83 % |
| Share of the wall without thick Be | | The 20 cm buys 0.357 of hot M over 3 cm. With ports ×0.93 the pass survives about 17 % of the wall falling back to the 3 cm figure (a linear estimate, not a run). be20out is this at about 31 %. |
| Heating floor P_fus/100 instead of P_fus/50 | | be20 with ports passes (3.06 / 3.63); be20out with ports still fails (2.96) |
| Heating floor P_fus/30 | | be20 with ports has no point inside the limits |

**be20out.** It needs hot M 1.382 from 1.434, so it passes only if ports cost under 3.6 %. It fails across the whole 0.93 to 0.94 range quoted, and on the interim 3-D figure.

**Cost and supply, which the gate does not test.**

- `plant.py` costs 270 t at R7.5 (162 m³ at 90 % packing). The transport model at the R7.5 shape holds 171 m³ of solid Be, 317 t. The plant costs 85 % of the Be whose multiplication it takes credit for.
- The price is $1,600/kg, the 2025 unit value of contained Be in beryllium-copper master alloy from the USGS, with a manufacturing factor of 1. `plant.py` says in its own note that fabricated metal costs more and that this is the low side.
- World mine production was 433 t of contained Be in 2024 and an estimated 430 t in 2025 (USGS Mineral Commodity Summaries 2026, Beryllium). One R7.5 machine needs 270 t (63 % of a year's world output); the cheapest passing design, R9.5, needs 433 t (101 %); the port-free pick at R10 needs 480 t (112 %). At those volumes the master-alloy price is not a guide to what the Be would cost.
- $/kWe moves from 20,640 / 22,361 (assumed blanket) to 18,866 / 20,470 with be20 and ports, so the Be pays for itself at this price. Each doubling of the Be price adds $432M at R7.5.

## Suggested changes

None of these is made by me.

1. In `neutronics.md`, replace "allow about ±4 %" with the thickness trend: at 20 cm the code is 3.6 % high on neutron multiplication, about 1.2 % on M, one-sided.
2. Call the model 2-D axisymmetric wherever these rows are called 3-D, until the port model lands.
3. In the ideas page and the ask to the port modeller, state the fail line as coded: hot M below 1.382, which is a port loss above 10.6 % for be20 and above 3.6 % for be20out.
4. Give the port-factor range per stack (Be20: M ×0.934, TBR ×0.955) and say it comes from a sphere with empty cone ports.
5. Run the lead row with the Be at 90 % density and with coolant and structure in the layer, so the transport model and the costed mass describe the same blanket. Add the divertor to the port model at a realistic share of the wall, not only 1.5 %.
6. Add a unit test that pins the `be20`, `be20out` and `_ports4` rows to `runs/scan/*/results.json` and checks the port factor appears once.
7. On the ideas page, put the Be tonnage beside world production, and say the price is raw material in master alloy with no fabrication.

## Not checked

- The 3-D port model (`ports.py`, uncommitted when this was written) and its results.
- `coil_fast.py` was read but not rerun; the coil figures are checked for consistency only.
- The cost columns beyond the Be account, and steady-state mode.
- Be engineering: cooling of the layer, swelling and tritium retention under 14 MeV neutrons, replacement interval, toxicity handling. The plant assumes the Be is bought once and recycled at each vessel change.
- The Kurchatov sphere benchmark itself (taken from the blanket-gain results table, not rerun).
- The scan-wide picks for the port-free rows beyond their counts and headline figures.
- The POPCON cache beyond the four machines rerun in the rescan check.
