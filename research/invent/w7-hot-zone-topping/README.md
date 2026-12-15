# w7-hot-zone-topping: neutron-heated 1200 K zone with its own helium Brayton

**Wall:** W7 (heat to electricity), with an overlap with W6 (moving neutron energy to higher temperature).
**Kind:** multiplier on the ARC bar. **Label:** fails (alone 1.91; on top of w7-sco2-flibe it adds only +0.01).

## Mechanism

A helium-cooled SiC/SiC (or SiC-clad graphite) layer sits between ARC's FLiBe first-wall channel and the FLiBe tank, with an insulating gap on each side.
- The neutrons that deposit their energy in this layer heat it to about 1200 K instead of 900 K.
- A dedicated recuperated helium Brayton cycle converts that heat at ARC's own high-temperature figure (about 50 % at 1200 K).
- The surface heat (105 MW of alphas plus 38.6 MW of auxiliary heating) and the rest of the neutron heat stay in the 900 K FLiBe loop and its cycle.

## Physics chain (numbers printed by `model.py`)

1. ARC deposits P_th = 653.4 MW, of which 503.9 MW is neutron heat (M_n 1.2 in the ledger).
   - ARC's Table 6 puts 114 MW in the coolant channel and multiplier and 158 MW in all front structures.
   - These set the hot share: g = 0.15 / 0.226 / 0.314 (pessimistic / nominal / optimistic).
2. **Hot cycle.** The same ideal-gas helium Brayton as w7-sco2-flibe is used, with recuperator effectiveness 0.87 fitted to ARC's quoted points, 95 % turbomachines, and a 4 % pressure loss (6 % pessimistic, 3 % optimistic) for the blanket channels.
   - The hot outlet is 1100 / 1200 / 1300 K, giving eta_hot = 0.451 / 0.491 / 0.519.
3. **Leak.** Radiation crosses the two gaps back into 850 K FLiBe: eps_eff x sigma x (T_hot_mean^4 - 850^4) x 2 x 1.15 x 154 m².
   - With eps_eff = 0.30 / 0.10 / 0.05, the leak is 4.2 / 2.5 / 1.9 MW. That heat is converted at the cold eta.
4. **Mixed efficiency.**
   - eta_mix = [(P_hot - leak) x eta_hot + (P_th - P_hot + leak) x eta_cold] / P_th.
   - On ARC's 0.40 cold cycle: 0.4056 / 0.4155 / 0.4285.
   - On the nominal sCO2 cold cycle (0.4677): 0.4659 / 0.4716 / 0.4800.
5. **Ledger:** only eta_th changes. A second turbine island adds capital cost but no electric load beyond what the ledger already scales with P_wall.

## Inputs

| input | value (pess / nom / opt) | source | tag |
|---|---|---|---|
| neutron heat in ARC front structures | 26 + 33 + 81 + 18 MW (inner VV, channel, multiplier, outer VV) | Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, Table 6 | [extrapolated] (neutronics calculation) |
| hot share g of neutron heat | 0.15 / 0.226 / 0.314 | nominal = (33+81)/503.9, optimistic = 158/503.9; pessimistic assumes SiC replaces part of the Be multiplication | [invented] (pessimistic), [extrapolated] |
| hot outlet temperature | 1100 / 1200 / 1300 K | ARC 1200 K Pilot figure; ARIES-AT SiC/PbLi at about 1373 K (Raffray et al., FED 80 (2006) 79) | [extrapolated] |
| helium cycle | eps 0.87 fit, 95 % turbomachines | w7-sco2-flibe model, fitted to Sorbom 2015 sec. 4 | [extrapolated] |
| pressure loss | 6 / 4 / 3 % | engineering estimate for blanket channels | [invented] |
| gap emissivity | 0.30 / 0.10 / 0.05 | multi-foil or low-emissivity SiC surfaces | [invented] |
| first-wall area | 154 m² (torus, R 3.3, a 1.13, kappa 1.84), x1.15 for the hot-zone surface | ARC geometry, Sorbom 2015 Table 1 | [extrapolated] |
| cold cycle | 0.40 (ARC) or 0.4677 (w7-sco2-flibe nominal) | as cited there | as there |

## Ledger result (stand-alone on the ARC bar)

| case | eta_th | Q_eng | P_net (MW) | gross (MW) |
|---|---|---|---|---|
| pessimistic | 0.4056 | **1.86** | 123 | 265 |
| nominal | 0.4155 | **1.91** | 129 | 271 |
| optimistic | 0.4285 | **1.97** | 138 | 280 |
| nominal, stacked on sCO2 | 0.4716 | 2.16 (vs 2.15 for sCO2 alone) | 166 | 308 |
| pessimistic, stacked on sCO2 | 0.4659 | 2.14 (worse than sCO2 alone: 0.451 < 0.468) | 162 | 304 |

The dominant load is unchanged: heating and current drive at 88.9 of 142 MW.

## Why it fails, and what it would need

- Only the hot share gains, and it gains only (eta_hot - eta_cold), about 0.09.
- To reach the bar on ARC's helium cycle, the hot zone must take **g = 0.51** of the neutron heat (258 MW) at 1200 K, before leaks. At an ARIES-AT-like 1373 K it would need g = 0.35.
- ARC's whole front structure takes only 0.31.
- Getting more than half of the neutron energy into a thin, insulated front layer is not possible without making the layer the blanket. That would be an ARIES-AT-style all-SiC hot blanket, which belongs to W6 and gives up the FLiBe-tank design that ARC rests on.
- Next to an sCO2 cold cycle (0.468), a 1100 K helium topping zone loses efficiency, and a 1200 K one gains 0.004.

## Decisive uncertainty

The neutron-energy share g that an insulated SiC layer can capture at 1200 K while TBR stays at 1.1 or more. A SiC layer replacing part of the Be multiplier lowers both g and TBR. The coupled neutronics has not been run here.

## Cheapest experiment

An OpenMC run of the repo's FLiBe tokamak model (reactor/neutronics/tokamak.py) with a 10-20 cm SiC/graphite layer behind the first-wall channel. It would tally the heat deposited in that layer and the TBR.
Cost: about one CPU-day, essentially free. A positive answer still needs g ≥ 0.5 with TBR ≥ 1.1. On the ARC Table 6 numbers that looks unreachable.
