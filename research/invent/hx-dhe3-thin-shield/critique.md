# Critique: hx-dhe3-thin-shield (HX, round r1)

Refuter checks are in `research/invent/hx-dhe3-thin-shield/refute.py`. It imports the proposer's `model.py` and leaves it unchanged. Run it from the repo root with `.envs/sys/bin/python research/invent/hx-dhe3-thin-shield/refute.py`.

**Verdict: killed.** My corrected Q_eng is **0.21** (range 0.20-0.39). Even the radiation-limited ceiling with zero transport loss stays below 0.4. The bar is 2.0, and ARC V0 scores 1.84 on the same ledger.

The proposer's own label is "fails", and I agree. The model reproduces exactly: 0.206 / 0.220 / 0.231 for the three cases. This critique adds three things the README does not say:
- why the failure cannot be fixed;
- that the reported 0.22 is not fusion at all;
- a fuel-supply wall.

## Flaws and their effect on Q_eng

1. **Almost none of the 0.22 comes from fusion. It is heating power recycled through the turbine.** (refute.py [3])
   - Set P_fus to zero in the same plant, keeping 235 MW of heating at a 0.54 blended wall-plug: Q_eng is still **0.207**.
   - Fusion adds 0.014.
   - A plant dominated by heating tends to Q_eng → η_th × η_wallplug ≈ 0.40 × 0.54 = 0.22, whatever the plasma does.
   - So the honest fusion figure of merit is Q_plasma = 0.069, as the README itself reports. The headline Q_eng of 0.22 overstates the concept. Effect: the fusion contribution is about 0.01, not 0.22.

2. **The plasma cannot hold even its radiation. Confinement and β_N cannot save it.** (refute.py [2])
   - Test setup:
     - transport off (H98 × 50);
     - β_N from 2.6 to 10;
     - wall reflectivity Rw from 0.6 to 0.9;
     - T0 re-optimised with the proposer's own `best_T`.
   - Result: bremsstrahlung plus synchrotron (Rider brems and Albajar synchrotron, as coded in common/physics.py) always exceeds the charged fusion power. At β_N 6, T0 70 keV and Rw 0.9, P_charged is 124 MW against 63 MW of brems and 255 MW of synchrotron.
   - The best ceiling is **Q_eng 0.39**, at β_N 6 [extrapolated: NSTX-class spherical tokamak; Sabbagh et al. 2006 NF 46 635, not re-checked] with Rw 0.9 [invented].
   - β_N 10, which no device has shown, scores 0.37, because synchrotron loss grows faster than fusion at the higher optimal T.
   - The README's "Q_eng ≤ 0.31 at β_N 10 with H × 2" is consistent with this; I confirm it and extend it to zero transport.

3. **The direct-conversion escape does not apply.** The README bounds direct conversion at "below about 0.6" by putting a converter on all non-neutron power, returned heating included. In a tokamak, charged-fusion energy leaves the core as transport and radiation, not as a directed stream.
   - With transport at zero (flaw 2), nothing is left to convert except radiation.
   - Converting the returned heating power is a recirculation loop, not a gain.
   - A previous HX row (rejected/hx.md row 3) already bounded direct conversion at 0.42-0.56.
   - Effect: the "<0.6" upper end should read "<0.4".

4. **The H98 table invites misreading.** In the README table, Q_eng falls as H rises (0.233 at H 0.85, 0.183 at H 2.0). P_net rises from -467 to -218 MW over the same range (refute.py [4]). This is the ratio artefact from flaw 1, not physics. The concept should be judged by P_net, which is negative in every case.

5. **He-3 fuel wall (omitted channel, no effect on Q_eng, fatal for a plant).**
   - The nominal point burns 0.7 kg/yr of He-3 for 13 MW of D-He3 power. At ARC's 525 MW that is about 28 kg/yr.
   - Terrestrial supply is of order 1e4 litres STP per year (1-3 kg/yr) [extrapolated: Shea & Morgan 2010, Congressional Research Service R41419, order of magnitude]. The README's own table says 2-3 kg/yr.
   - That makes the fuel roughly 10× short of world supply for one ARC-sized plant.

6. **The thin-shield credit is counted generously, but it does not matter.**
   - The shield is cut to match ARC's coil neutron *number*. 2.45 MeV D-D neutrons attenuate faster per metre than 14 MeV neutrons, which favours the concept.
   - The cut also ignores the D-T neutrons from bred tritium (f_Tburn 0.5).
   - Either way, the field gain (12.68/9.2)^4 = 3.6× is set against the 81× lower fusion power per p² of D-He3 relative to D-T, which I re-ran and confirmed. Effect on Q_eng: nil.

## Citation checks
- Bosch-Hale parametrisation in common/physics.py: correct. Rider and Albajar are used as coded.
- Sabbagh NSTX β_N: the README marks it "not checked". It does not change the verdict, because the ceiling in flaw 2 is computed for β_N 6 and 10 anyway.
- I found no misquoted rate.

## Corrected numbers
| case | Q_eng | note |
|---|---|---|
| proposer nominal (re-run) | 0.220 | 0.207 of it comes from recycled heating |
| corrected nominal | 0.21 | fusion share ~0.01 |
| ceiling: zero transport, β_N 6, Rw 0.9 | 0.39 | [extrapolated] β, [invented] Rw |

## Decisive uncertainty
None that could reach the bar. Q_eng 2 at zero transport would need radiation below charged fusion power, at β_N near 15 with Rw close to 1. That is outside every measured tokamak.

## Cheapest experiment
None is worth running for this concept. The kill comes from published cross-sections and radiation formulas, which refute.py already evaluates in seconds.

## Deeper simulation
None (killed).
