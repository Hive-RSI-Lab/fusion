# w7-sco2-flibe: recompression sCO2 cycle on ARC's own FLiBe loop

**Wall:** W7 (heat to electricity). **Kind:** multiplier on the ARC bar.
**Label:** credible (known technology; the gain rests on published cycle calculations, not on new physics).

## Mechanism

ARC takes its heat from the FLiBe tank at 800 K in and 900 K out. It converts that heat with a "simple, non-ideal" helium
Brayton cycle at about 40 %. This mechanism keeps the blanket, plasma and magnets exactly as ARC has them and changes only the cycle.
The FLiBe heats a supercritical-CO2 recompression Brayton cycle (Dostal 2004) through a direct salt-to-CO2 heater.
On ARC, Q_eng scales almost linearly with eta_th, because the 89 MW heating and current-drive load and the other loads do not change.
So the whole question is which eta_th a cycle really reaches on a 900 K salt.

## Physics chain (numbers printed by `model.py`)

1. **What ARC's 0.40 assumes.** `model.py` models an ideal-gas helium Brayton (gamma 5/3, 95 % turbine and compressor as ARC states, 3 % pressure loss) and fits it to ARC's three quoted points.
   - ARC quotes 0.40 / 0.46 / 0.50 at 900 / 1100 / 1200 K. The fit gives 0.396 / 0.467 / 0.495 with a recuperator effectiveness of 0.87.
   - So ARC's 0.40 is a moderately recuperated helium cycle.
   - With effectiveness 0.95 and one intercooler, helium at the same 880 K would give 0.466. That is the same gain as sCO2, but it needs 95 % helium turbomachines. With 89/92 % machines it gives only 0.419.
   - sCO2 reaches its efficiency with 89-90 % machines (Dostal's design values), because compression near the critical point takes little work. That is why sCO2 is the robust route.
2. **sCO2 efficiency.** The model interpolates linearly in turbine inlet temperature (TIT) between Dostal's 45.3 % at 550 C and "close to 50 %" (49.5 % taken) at 650 C. Both points have a 32 C compressor inlet.
   - The nominal case has a 25 K heater approach, so TIT = 875 K. Times a generator efficiency of 0.985, this gives **eta_th = 0.4677**.
   - Pessimistic: an intermediate loop (another 30 K, TIT 845 K), a 40 C compressor inlet with twice the Carnot-scaled penalty, a 0.98 generator, and a pump of 1 % of P_th for the extra loop. This gives eta_th = 0.4372.
   - Optimistic: a 15 K approach and a 0.99 generator give eta_th = 0.4742.
3. **Salt-freezing check.**
   - FLiBe freezes at 732 K. CO2 leaves the recuperator and enters the salt heater at about the turbine outlet minus 15 K: 742 K nominal, 751 K optimistic, 716 K pessimistic.
   - The cold-end wall is about 771 K in the nominal case, a steady-state margin of about 40 K.
   - Below the freezing point, an intermediate loop is mandatory (the pessimistic case).
4. **Ledger.** The ARC reference is unchanged except for eta_th and the extra loop pump.

## Inputs

| input | value (pess / nom / opt) | source | tag |
|---|---|---|---|
| FLiBe outlet / inlet temperature | 900 / 800 K | Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, sec. 4 | [measured] design value of the reference |
| ARC helium cycle points | 0.40 @ 900 K, 0.46 @ 1100 K, 0.50 @ 1200 K; 95 % turbomachines | same, sec. 4 (power conversion) | [extrapolated] (ARC's own estimate) |
| sCO2 anchor 1 | 45.3 % at 550 C TIT, 32 C CIT, 20 MPa | Dostal, Driscoll, Hejzlar, MIT-ANP-TR-100 (2004), recompression design point | [extrapolated] (published cycle code) |
| sCO2 anchor 2 | ~50 % (49.5 % used) at 650 C TIT | same, "advanced design" | [extrapolated] |
| heater approach temperature | 25 / 25 / 15 K | typical of printed-circuit heat exchangers | [invented] |
| intermediate loop extra dT | 30 / 0 / 0 K | engineering estimate | [invented] |
| compressor inlet temperature | 40 / 32 / 32 C | Dostal design value 32 C; 40 C stands for a warm site | [invented] for the pessimistic case |
| CIT penalty | Carnot factor scaling x 2 / x 1 / x 1 | model.py `sco2_eta` | [invented] |
| generator efficiency | 0.980 / 0.985 / 0.990 | typical large synchronous generators | [extrapolated] |
| intermediate loop pump | 1 % of P_th / 0 / 0 | same fraction as the FLiBe pump in plant.py | [invented] |
| FLiBe freezing point | 732 K (459 C) | Romatoski and Hu, Ann. Nucl. Energy 109 (2017) 635, review table | [measured] |
| CO2 turbine outlet | ideal gas, cp/cv ~1.2, PR 2.6, eta_t 0.90 | model.py `turbine_outlet` | [extrapolated] |
| everything else | ARC V0 ledger | research/invent/common/ledger.py | as there |

## Ledger result

| case | eta_th | Q_eng | P_net (MW) | gross (MW) | recirc (MW) |
|---|---|---|---|---|---|
| ARC V0 bar | 0.40 | 1.84 | 119 | 261 | 142 |
| pessimistic | 0.4372 | **1.92** | 137 | 286 | 149 |
| nominal | 0.4677 | **2.15** | 163 | 306 | 142 |
| optimistic | 0.4742 | **2.18** | 167 | 310 | 142 |

- **Dominant load:** heating and current drive, 88.9 MW of the 142 MW. W7 cannot touch it. The next loads are site cooling water, air and balance of plant (28.2 MW) and buildings (9.6 MW).
- The pessimistic case fails mainly because of its 6.5 MW intermediate-loop pump. Its eta_th of 0.4372 alone would still sit just above the 0.4358 threshold.

## Sensitivity

The bar is crossed at eta_th = 0.4358, so the nominal case has a margin of 0.032 in eta_th (0.146 in Q_eng). Any one of these drops the nominal case below the bar:
- compressor inlet at 49 C with the 2x penalty (dry cooling in a hot climate);
- salt outlet below 822 K (TIT 797 K);
- Dostal's anchors being 3.3 points too optimistic;
- the need for an intermediate loop with a pump of about 1 % of P_th (the pessimistic case, 1.92).

## Decisive uncertainty

Can FLiBe heat the sCO2 directly? Three things decide it:
- the roughly 40 K steady-state freezing margin at the cold end of the heater, plus transients and startup;
- tritium permeation from FLiBe through the heater into a 20 MPa CO2 loop;
- corrosion of the heater by salt and CO2.

If an intermediate loop is required, the extra loop's pump and temperature drop bring the result down to 1.92. The cycle efficiency itself is the better-known part.

## Cheapest experiment

A small (tens of kW) FLiBe-to-sCO2 printed-circuit heater test on an existing salt and sCO2 loop. It would measure:
- the cold-end wall temperature during load-following and startup transients, against the 732 K freezing point;
- deuterium or tritium permeation into the CO2 side.

Candidate labs: the University of Wisconsin-Madison sCO2 and molten-salt loops, or the Oak Ridge National Laboratory salt loops. Rough cost: USD 1-3 M.
The cycle efficiency at about 600 C is being shown at MW scale by the STEP 10 MWe sCO2 pilot (GTI Energy, DOE), so W7 does not need to pay for it.

## Honest notes

- This is not new: sCO2 for FLiBe and fusion blankets is published (e.g. Linares et al., fusion sCO2 recuperator arrangements, Fusion Eng. Des. 2014). Here it is quantified only against the ARC bar.
- An intercooled, highly recuperated helium cycle gets the same eta_th on paper (0.466), if its turbomachines really reach 95 %.
- No credit is taken for the lower heat rejection of a more efficient cycle. The site-variable load stays proportional to P_wall, which is conservative.

## Deep simulation

The deep simulation is in [deep/deep.md](deep/deep.md). It couples a real-gas recompression cycle (maps, inventory control, 30-100 % load) with a 200-cell transient heater model that has a Stefan frozen layer.
- Steady state: the salt-side wall stays above 732 K at every load without an intermediate loop. The worst case is full load, with a 34.5 K margin (23.8 K with pessimistic films). Part load only raises T4.
- Hot-CO2 recirculation that restores a 40 K margin costs about 0.002 in Q_eng.
- A salt-pump trip plugs the heater in 25-43 s unless the CO2 side is isolated within about 5 s.
- Q_eng is 2.10 nominal (2.03-2.13). This is speculative. Verdict: the claim partly holds.
