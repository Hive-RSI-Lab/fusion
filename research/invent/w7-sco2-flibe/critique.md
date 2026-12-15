# Critique: w7-sco2-flibe (refuter, W7, round r1)

**Verdict: speculative.** Corrected Q_eng is **2.10 nominal, range 1.83 to 2.22**. The proposer claimed 2.15 (1.92 to 2.18).

The cycle efficiency itself holds up. A real-gas recompression model calibrated to Dostal's 550 C anchor reproduces the proposer's interpolation at 875 K to within 0.13 points.

What does not hold up is the salt-freezing check. The CO2 enters the salt heater at 714 K, not 742 K. That is below FLiBe's 732 K freezing point, so by the proposer's own rule the direct heater needs a fix. The cheapest fix found here (recirculating hot CO2 to the heater inlet) keeps the nominal above the bar. The other fixes put it below:
- an intermediate loop gives 1.96;
- re-optimising the cycle for a hotter heater inlet gives 1.83.

The nominal still rests on cycle-code component efficiencies that no recompression sCO2 plant has measured at scale. So the result is speculative, not credible.

All numbers come from `.envs/process/bin/python research/invent/w7-sco2-flibe/refute.py`. That script needs CoolProp; the run takes about 45 s and about 100 MB.

## What was checked and holds

- **The ledger arithmetic is correct.** Changing only eta_th and the loop pump, model.py's numbers reproduce on research/invent/common/ledger.py: 0.4677 gives Q_eng 2.146, and the bar is crossed at eta_th 0.4358.
- **Dostal's 45.3 % anchor is confirmed.** The figure is for the recompression cycle at 550 C turbine inlet, 32 C compressor inlet and 20 MPa (MIT DSpace record of Dostal, Driscoll, Hejzlar 2004, MIT-ANP series). The "close to 50 %" at 650 C appears there only as a phrase; the 49.5 % is the proposer's pick [invented precision].
- **An independent real-gas cycle model agrees** (CoolProp CO2 Span-Wagner, Bell et al., Ind. Eng. Chem. Res. 53 (2014) 2498):
  - Component values: turbine 0.90, compressors 0.89, recuperator effectiveness 0.95, 5 K pinch [extrapolated, the values the proposer attributes to Dostal; not re-read in the thesis here].
  - Calibration: at 0.8 % pressure loss per component the model gives 0.4533 at 823 K, matching Dostal's anchor.
  - At 875 K it gives **0.4761**; the proposer's interpolation gives 0.4748. At 923 K it gives 0.4939 against the 0.495 anchor. **The interpolation is sound.**
- **The ARC helium fit is fine.** Fitting recuperator effectiveness 0.87 to ARC's 0.40 / 0.46 / 0.50 is a reasonable reading of Sorbom et al. 2015 (sec. 4: "simple, non-ideal Brayton", 95 % turbomachines, verified in the paper text).

## Flaws, each with its Q_eng effect

| # | flaw | effect on nominal Q_eng |
|---|---|---|
| 1 | **The freezing check uses the wrong temperature.** The CO2 heater inlet is the HTR cold outlet. In the real-gas cycle that is 714 K at TIT 875 K, not "turbine outlet 757 K minus 15 K = 742 K". The cold stream has a much larger heat capacity, which opens the HTR hot-end approach to about 46 K. So the CO2 enters **below** FLiBe's 732 K freezing point, and the cold-end wall sits at 757 K with equal film coefficients or 743 K if h_CO2 = 2 x h_salt, a margin of 11 to 25 K, not 40 K. By the README's own rule ("below the freezing point, an intermediate loop is mandatory"), the nominal as written is not a valid design. | fixed by one of three options below |
| 1a | Fix A: recirculate 0.23 of the cycle flow from heater outlet to heater inlet with a blower, which brings T4 to 744 K and leaves the cycle unchanged [design option added here]. The blower costs 0.27 % of net work (0.1 MPa heater pressure drop, 75 % blower) [invented]. The heater LMTD falls, so area grows (capital only). | -0.006 |
| 1b | Fix B: an intermediate loop (TIT 845 K, real-gas eta 0.4628, pump 1 % of P_th as the proposer assumes). Its fluid must stay liquid down to 687 K or be a gas; FLiNaK (about 727 K) does not qualify [extrapolated]. | -> 1.96 |
| 1c | Fix C: re-optimise the cycle with T4 >= 744 K (raise the low pressure to 10.75 MPa). Efficiency falls to 0.414, so this route is a dead end. | -> 1.83 |
| 2 | **Dostal's cycle efficiency omits mechanical, windage, seal-leakage, make-up compression and auxiliary losses.** In a recompression cycle turbine work is about 1.5 x net work, so 1 % of turbine work is about 1.5 % of net. Taken here as 2 % of net work (1 % optimistic, 3 % pessimistic) [extrapolated; not measured for sCO2 at plant scale]. | -0.043 |
| 3 | **The efficiency is overstated as "being shown at MW scale".** STEP Demo (SwRI, 10 MWe) has reported operation of a simple, not recompression, configuration at about 500 C and about 4 MWe (SwRI press release and trade press, 2024). Its recompression phase at 715 C has no published efficiency [checked by web search; UNVERIFIED beyond the press releases]. No measured recompression cycle efficiency exists at any scale near 875 K, so the nominal rests on cycle-code values. | label: credible -> speculative |
| 4 | **Compressor inlet at 32 C needs cold water all year.** A 35 C site average costs 0.65 points of eta. | 2.10 -> 2.07 (sensitivity) |
| 5 | **The fairness of the bar is not addressed.** sCO2 (or an intercooled, 0.95-effectiveness helium cycle, which the README itself puts at 0.466) is open to the ARC-class bar holder too; ARC 2026 already assumes 0.42. The ledger keeps the bar at 2.0, so this changes no number here. But it is a cycle swap, not a fusion mechanism, and it should not be stacked as a unique advantage. The freezing problem is shared: ARC's own 0.87-effectiveness helium cycle returns gas at about 640 K (model.py fit). | none on the ledger |
| 6 | **Tritium and CO2 ingress are not priced.** Tritium permeating the heater into an oxidising CO2 loop forms HTO, and sCO2 dry-gas seals leak continuously. A heater tube failure puts 20 MPa CO2 into the FLiBe tank (BeO and carbon chemistry). Either may force an intermediate loop for isolation, which is case 1b at 1.96 [qualitative; UNVERIFIED]. | 0 to -0.14 |

## Corrected ledger (refute.py)

| case | eta_th | Q_eng |
|---|---|---|
| proposer nominal | 0.4677 | 2.146 |
| **nominal: direct heater + recirculation, CIT 32 C, gen 0.985, 2 % mechanical/aux** | 0.4583 | **2.104** |
| nominal with an intermediate loop instead | 0.4467 | 1.960 |
| direct heater, freezing margin by cycle re-optimisation | 0.3996 | 1.834 |
| nominal at CIT 35 C | 0.4517 | 2.073 |
| **pessimistic: intermediate loop, CIT 40 C, gen 0.98, 3 % mechanical/aux** | 0.4166 | **1.828** |
| **optimistic: TIT 885 K, turbine 0.92, compressors 0.90, eps 0.96, gen 0.99, 1 % mechanical/aux, recirculation** | 0.4845 | **2.224** |

The margin to the bar at nominal is +0.10 in Q_eng, or about 2.2 points of eta. It is lost if any one of these happens:
- isolation of the salt from the CO2 is required (an intermediate loop);
- the omitted losses reach about 5 %;
- the compressor inlet runs at about 40 C.

## Decisive uncertainty

Whether a direct FLiBe-to-sCO2 heater is acceptable. Three questions decide it:
- freezing margin at part load and during transients (steady state is only 11 to 25 K without recirculation);
- tritium carry-over into the CO2;
- 20 MPa CO2 ingress into the blanket on a tube failure.

If an intermediate loop is mandatory, the nominal falls to 1.96, below the bar. The second uncertainty is the real, as-built recompression cycle efficiency at 875 K with all mechanical and auxiliary losses: about 47.6 % gross from cycle codes, never measured.

## Cheapest experiment

A transient conjugate heat-transfer model of one FLiBe-to-sCO2 printed-circuit heater channel pair.
- It should run through part load (100 % down to 30 %), loss of salt flow and turbine trip, and report the minimum wall temperature and any frozen-layer growth, with and without the recirculation blower.
- It needs no hardware: published PCHE correlations, FLiBe properties (Romatoski and Hu 2017) and CoolProp CO2.
- The cheapest physical test after that is a small salt-to-sCO2 heater loop with a FLiBe surrogate (e.g. FLiNaK), using existing salt-loop and sCO2-loop facilities.

## Deeper simulation that would test the decisive claim

One script on this machine, numpy + scipy + CoolProp, CPU only, under 1 GB and under 1 h. Two coupled parts:
1. **Cycle part.** A real-gas recompression cycle with UA-sized (not effectiveness-sized) LTR, HTR and salt heater, plus off-design turbomachinery maps (scaled published sCO2 compressor maps). Solve the full-load design point, then part load at 30 to 100 %, with inventory or throttle control.
2. **Heater part.** A 1-D, 200-cell transient conjugate model of the heater (salt film, wall conduction, CO2 film with real-gas properties) with a frozen-layer (Stefan) front on the salt side. Feed it the cycle's T4 and flow histories.

Outputs: cycle eta at design, including a mechanical-loss model; T4 and minimum wall temperature over the load range; and the recirculation fraction or loop needed. The decisive output is whether the wall stays above 732 K plus margin at every load without an intermediate loop, and what that costs in eta.
