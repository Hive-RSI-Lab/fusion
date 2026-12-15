# W5 multiplier: helium burial pump behind a hydrogen membrane, on ARC

**Label: fails.** At the nominal point Q_eng is 2.002, level with the bar of 2.0 (ARC V0 1.836) within any model error, and *below* the plain hard-pumping sibling at the same duct size (2.088, folder `w5-dir-ash-pump`). Each of the eight single adverse assumptions tested takes it under the bar, and the pessimistic point is 1.417. The idea only gains on its sibling in a corner: the duct cannot be widened, the membrane takes at least 90 % of the hydrogen, and ions are driven at about 300 eV.

| Point | duct conductance c | He pumping speed k | Q_eng | sibling at the same c |
|---|---|---|---|---|
| pessimistic | 2 | 3.3 | 1.417 | 2.088 at nominal costs |
| nominal | 2 | 4.0 | 2.002 | 2.088 |
| optimistic | 2 | 3.3 | 2.257 | 2.093 at f_DIR 0.95 |

Run from the repo root (under a second):

```
.envs/sys/bin/python research/invent/w5-he-burial-pump/model.py
```

## The mechanism

The sibling folder lowers ash by pumping helium k times faster. That needs about k times the duct conductance, which comes out of blanket port space. This folder asks a different question: can the same helium removal come from a higher capture probability per helium atom, through the duct ARC already has?

The proposed chain:

1. Superpermeable metal-foil pumps (MFP) in the divertor duct take out the hydrogen and return it straight to fuelling (direct internal recycling, as in the sibling).
2. The residual gas, meant to be mostly helium, is ionised and the ions are driven at E_acc into a hot tungsten cathode. Noble gases are buried there, as in a sputter-ion pump.
3. D and T do not stay in hot W. They re-emit and go back round the MFP loop.
4. A conventional cryopump captures a He atom per wall hit with p_cHe ≈ 0.3. The burial stage captures with p_trap = (1 - R_N(E_acc))·f_ret: 0.6 at 1 keV. At fixed conductance c the He pumping speed becomes k = c·p_trap/p_cHe, which is 2c at nominal.

Channels paid in the ledger:

- ionisation (W_ion per ion pair) plus acceleration (E_acc per ion), through a supply of efficiency η_ps. This is paid for **every** molecule that reaches the burial stage: hydrogen the MFP missed, counted per pass (1/p_cD), plus the helium;
- the MFP atomiser and the fuel-cycle throughput, as in the sibling;
- blanket coverage for the wider duct.

Two more channels are printed but not put in the ledger as power: cathode erosion with its tritium co-deposition, and the fresh tungsten needed to keep burying helium.

No physical law is at stake. The sorting is done on neutral gas and on ions with paid energy, not by sorting a thermal plasma.

## Physics chain (as printed)

1. **Plasma side.** This is the same model as the sibling: ARC V0 at 6 % ash, ρ* = 6.86, bar 1.836. The plant is held at fixed β, T, W and H98, so less ash raises P_fus and the extra alpha heating replaces ICRF.
2. **The burial stage sees mostly hydrogen.** At c = 2 the duct pumps 2 × 6.4e22 hydrogen atoms/s, and the MFP lets through (1 - f_DIR) = 20 % of them. The helium made is S_α = 2.1e20 /s.
   - The burial stage therefore takes 8.57e22 particles/s, of which helium is 0.4 %.
   - At (100 + 1000) eV per ion and η_ps 0.9, that costs **16.8 MWe**, which eats most of the gain from the lower ash.
3. **Same duct, sibling vs burial pump** (nominal costs):

   | c | k (burial) | f_He | P_fus | burial power | W eroded | T co-deposited | Q sibling (k = c) | Q burial |
   |---|---|---|---|---|---|---|---|---|
   | 1.0 | 2.0 | 3.76 % | 568 | 8.4 MW | 1330 kg/yr | 109 g/yr | 1.846 | **1.999** |
   | 1.5 | 3.0 | 2.92 % | 584 | 12.6 MW | 1950 kg/yr | 160 g/yr | 2.004 | 2.025 |
   | 2.0 | 4.0 | 2.48 % | 593 | 16.8 MW | 2568 kg/yr | 211 g/yr | 2.088 | 2.002 |
   | 3.0 | 6.0 | 2.02 % | 602 | 25.1 MW | 3803 kg/yr | 312 g/yr | 2.161 | 1.883 |

   - The burial stage cost grows with the hydrogen slip, which grows with c. The plasma gain saturates at k ≈ 4 instead.
   - Only at c ≤ 1.5 does the burial pump beat the sibling.
4. **The ceiling.** With zero ionisation and acceleration cost at c = 2, Q_eng is 2.173. Here R_N is clamped at the 100 eV table value of 0.60, so p_trap is 0.4 and k is 2.7. This is below the sibling's best of 2.180 at k = 4.
5. **What it takes to beat the sibling** (p_trap follows E_acc, Q_eng):

   | f_DIR | c = 2, 100 eV | c = 2, 300 eV | c = 2, 1000 eV | sibling at c = 2 | c = 1, 100 eV | c = 1, 300 eV | c = 1, 1000 eV |
   |---|---|---|---|---|---|---|---|
   | 0.80 | 2.123 | 2.127 | 2.002 | 2.088 | 1.953 | 2.017 | 1.999 |
   | 0.90 | 2.151 | 2.180 | 2.130 | 2.091 | 1.965 | 2.041 | 2.062 |
   | 0.95 | 2.166 | 2.208 | 2.200 | 2.093 | 1.971 | 2.053 | 2.096 |
   | 0.99 | 2.178 | 2.231 | 2.260 | 2.095 | | | |

   The sibling at c = 1 is the ARC baseline pump, 1.846.

   - At 100-300 eV the ion energy is cheap but He reflection is high (R_N 0.5-0.6), so p_trap is only 0.4-0.5.
   - At 1 keV, trapping is better but the hydrogen slip costs more.
6. **Nominal ledger, c = 2: Q_eng 2.002.** P_net 143 MW, gross 286 MW, recirc 143 MW.

| Load (nominal) | MW |
|---|---|
| heating and current drive | 67.7 (ARC V0: 88.9) |
| cooling water, air, BOP | 30.9 |
| **burial pump ionise + accelerate** | **16.8** |
| buildings, site, control | 9.6 |
| coolant pumps | 7.1 |
| fuel cycle, vacuum | 4.5 |
| cryoplant | 3.4 |
| magnet supplies | 2.0 |
| MFP atomiser (DIR) | 1.6 |
| fuel cycle: extra throughput | -0.5 |

The dominant new channel is the burial-stage ion power, 16.8 MWe. It is set by the hydrogen the membrane misses, not by the helium. Heating and current drive falls by 21 MWe as in the sibling, so the net gain over ARC is +0.17 against the sibling's +0.25.

7. **The cathode fills up.** Steady state buries 2.1e20 He/s. To keep the buried layer below He/W = 0.1, beyond which helium bubbles and blisters re-release it, the cathode needs a fresh W surface of **about 20 t/yr** (19.4-20.6 t/yr across the cases above). Sputtering by the ion beam only re-deposits 1.3-3.8 t/yr.
   - The batch alternative is to anneal the cathode every 600 s to release the helium. That needs **about 4000 m² of cathode** at 1 keV (saturated layer 3.2e19 He/m², 5 nm deep). At the optimistic 300 eV with hourly regeneration it needs 60 000 m².
   - Either way the "pump" is a tungsten foundry or a cathode the size of the first wall. Neither appears as power in the ledger. Its energy cost is small, about 0.6 g/s of W, but the hardware is not small.
8. **Pessimistic point** (E_acc 2 keV, W_ion 200 eV, f_DIR 0.6, f_ret 0.75, ρ_core 1.5):
   - burial power 67.0 MWe, erosion 10 t W/yr, T co-deposited 825 g/yr;
   - **Q_eng 1.417**.
9. **Optimistic point** (E_acc 300 eV, W_ion 40 eV, f_DIR 0.95, ρ_core 0.7):
   - burial power 1.3 MWe, erosion 102 kg W/yr, T 8 g/yr;
   - **Q_eng 2.257**, but with 60 000 m² of cyclically annealed cathode or 20 t/yr of fresh W.

## Inputs

| Input | Value | Source | Tag |
|---|---|---|---|
| Plasma, ash and ARC V0 inputs | as sibling | see `w5-dir-ash-pump/README.md` Inputs | as tagged there |
| Pumped hydrogen at c = 1 | 6.4e22 atoms/s | Kukushkin et al., J. Nucl. Mater. 415 (2011) S497, ITER-class | [extrapolated] |
| Cryopump He capture per wall hit p_cHe; D capture per pass at the burial stage p_cD | 0.3; 0.3 | | [invented] |
| He particle reflection from W, R_N(E) | 0.60 / 0.50 / 0.40 / 0.33 at 100 / 300 / 1000 / 2000 eV | Eckstein, IPP 9/132 (2002) reflection tables; Eckstein, IPP 9/117 (1998) | [extrapolated], read approximately |
| Share of implanted He that stays buried f_ret | 1.0 (pes. 0.75) | | [invented] |
| W sputter yield by D, Y_D(E) | 0 / 3e-4 / 3e-3 / 6e-3 | Eckstein IPP 9/132 (2002); threshold ≈ 200 eV | [extrapolated] |
| W sputter yield by He, Y_He(E) | 0 / 1e-2 / 3e-2 / 5e-2 | Eckstein IPP 9/132 (2002); threshold ≈ 110 eV | [extrapolated] |
| He mean depth in W | 1 / 2 / 5 / 9 nm | SRIM-class range estimate | [extrapolated] |
| Energy per ion pair W_ion | 100 eV (pes. 200, opt. 40) | gas W-value ≈ 36-46 eV in ICRU Report 31 (1979) is the floor; a practical low-pressure ion source costs more | [extrapolated] |
| Ion acceleration energy E_acc | 1000 eV (pes. 2000, opt. 300) | | [invented] |
| Supply efficiency η_ps | 0.9 | | [extrapolated] from power-supply practice |
| Buried He limit He/W | 0.1 | He bubble and blister onset in W, order 0.1-0.3 He/W (e.g. Ueda et al., J. Nucl. Mater. 2009, He on W) | [extrapolated] |
| T co-deposition in sputtered W film | (D+T)/W 1e-2, half T | | [invented] |
| Regeneration period | 600 s (opt. 3600 s) | | [invented] |
| MFP share f_DIR, atomiser energy, fuel-cycle split, blanket loss | 0.8, 100 eV, 0.2/0.5, 0.5 %/unit c | as sibling | as sibling |

Citations are from memory and were not opened this round. Treat them as unverified.

## Sensitivity

Single assumptions at the nominal point, c = 2, where nominal is 2.002:

| Change | Q_eng |
|---|---|
| f_ret 0.75 | 1.949 |
| f_ret 0.5 | 1.852 |
| W_ion 200 eV | 1.980 |
| η_ps 0.6 | 1.891 |
| p_cD 0.1 (hydrogen passes the burial stage 10 times) | 1.623 |
| p_cHe 0.5 (a better reference cryopump) | 1.900 |
| f_DIR 0.6 | 1.787 |
| ρ_core 1.5 | 1.961 |

Every one of these alone puts it below the bar. The strongest lever is the hydrogen the membrane misses: (1 - f_DIR)/p_cD sets the burial-stage gas load.

## Decisive uncertainty

**The hydrogen slip through the membrane stage, (1 - f_DIR)/p_cD.** The burial stage pays ion energy on every hydrogen molecule that reaches it, and at nominal values hydrogen outnumbers helium about 240 to 1.

The mechanism only beats plain hard pumping if:

- the MFP stage removes at least 90 % of the hydrogen from a divertor-pressure He/D mix;
- E_acc can sit near 300 eV while helium trapping stays at 0.5 or above.

Behind that sits the cathode problem: about 20 t/yr of fresh W, or thousands of m² of cyclically annealed cathode, to hold 2.1e20 He/s.

## Cheapest experiment

**A bench test of an MFP stage followed by a hot-cathode noble-gas ion pump on a D₂/He gas mix**, at divertor-like pressures (0.1-10 Pa) and He fractions of 1-5 %:

- Measure the hydrogen fraction left after the MFP stage (residual gas analyser).
- Measure the He capture probability and saturation fluence of a W cathode at 300-1000 eV, using thermal desorption spectroscopy after exposure.
- Measure the electrical power per pumped He atom.

This suits a superpermeation test rig of the kind used for the KALPUREX/DIR development, or a university plasma-surface lab with an MFP sample and an ion source. Rough cost: EUR 100-300 k and a few months.

The first number to check is the joules per buried He atom. At nominal it is 16.8 MW / 2.1e20 /s ≈ 8e-14 J, about 500 keV per He atom. At c = 2, anything above about 320 keV per He atom (10.8 MWe, recirc 286/2.088) makes the mechanism lose to simply widening the duct.
