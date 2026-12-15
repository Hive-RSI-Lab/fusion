# Critique: thermionic topping on ARC photon heat (W1, r1)

Script: `research/invent/w1-photon-topping/refute.py` (imports the proposer's `model.py` and leaves it unchanged).
Run: `.envs/sys/bin/python research/invent/w1-photon-topping/refute.py`

**Verdict: killed.** The corrected Q_eng is **1.830**, with a range of 1.823 to 1.839 (ARC 1.836, bar 2.0). The nominal case is a net loss. The proposer had already found it below the bar (1.825 / 1.846 / 1.911), and the corrections remove the remaining margin.

## Flaws and their effect on Q_eng

1. **The field crosses the gap, so the diode is cut off** (fatal).
   - Main-chamber field lines meet the first wall at grazing angles (1-5°). A converter gap normal to the wall therefore has B nearly perpendicular to the emitter-collector direction.
   - The planar magnetron (Hull) cut-off for 1 V is 0.34 T at a 10 µm gap and 0.03 T at 100 µm (Hull, Phys. Rev. 18 (1921) 31) [measured]. The wall field is 6.9-14 T.
   - In ignited Cs mode, cross-field electron mobility falls by 1 + (ω_ce τ)². With σ_e-Cs ≈ 3e-18 m² (order of magnitude, UNVERIFIED) at 1-10 torr, ω_ce τ = 19-190 and mobility drops by 3e-3 to 3e-5.
   - The proposer's f_B of 0.2 / 0.5 / 1.0 implicitly assumes B runs along the gap. Turning a tile so that it does means its emitter face no longer faces the plasma photons.
   - Corrected **f_B 0.02 (0.005-0.10)** [invented, bounded by the mobility factor above]. Effect: the converter output falls from 3.3 MW to about 0.1 MW.
2. **Radiative bypass.**
   - Emissivity of W at 1900 K is about 0.27 (Touloukian & DeWitt, TPRC vol. 7 (1970)) [measured]. The plasma-facing emitter face therefore re-radiates about 0.20 MW/m² through the IR-transparent plasma.
   - The share that lands on non-converter surfaces is 1 − f_cov. It is lost to the converter, although it still reaches the turbine.
   - At the 0.53 MW/m² input this is 15 % nominal (5-30 %, rising to 34 % at 2100 K with 0.4 coverage). Effect: about −15 % on converter output.
3. **Low-voltage bus.** At about 0.6 V per diode, 3.3 MW is 5.5 MA in parallel. Thousands of diodes must therefore be wired in series through the blanket. That puts insulators under radiation-induced conductivity, and puts J×B loads on the leads in 7-14 T. Lead and interconnect loss is set at 10 % (5-20 %) [invented].
4. **Not quantified, all adverse:**
   - Cs leakage into the vessel, a high-Z impurity.
   - Recrystallisation of the 1900 K W emitter, and higher tritium permeation.
   - Lost breeding volume and higher shield cost from thicker tiles.
   - Detachment puts most SOL radiation on the divertor, not the main wall, which lowers the f_ph that reaches converters.

## Corrected numbers

| Case | f_B | Bypass | Lead loss | Thermionic electric (MW) | Net (MWe) | Q_eng |
|---|---|---|---|---|---|---|
| Pessimistic | 0.005 | 0.30 | 0.20 | 0.00 | −1.00 | 1.823 |
| Nominal | 0.02 | 0.15 | 0.10 | 0.10 | −0.44 | 1.830 |
| Optimistic | 0.10 | 0.05 | 0.05 | 1.46 | +0.57 | 1.839 |

## Decisive uncertainty

Cs-diode output in a multi-tesla field lying across the gap. Even at f_B = 1 the proposer's own model fails the bar, because it needs η_TI·f_B ≥ 0.26. So no outcome of this uncertainty revives the mechanism.

## Cheapest experiment

None needed for the verdict. If ever wanted: a planar Cs diode (about 100 µm gap, 1800 K) in a high-field user magnet with B tilted 0-90° to the gap, measuring the I-V curve. That costs roughly tens of kUSD and an afternoon of magnet time.

## Deeper simulation

None, because the mechanism is killed.
