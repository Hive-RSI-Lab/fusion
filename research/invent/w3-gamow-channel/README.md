# W3: Gamow channel (alpha channeling into fast fuel ions, scored on ARC)

**Label: speculative.** The nominal result is Q_eng 2.07, the range is 1.75 to 2.43, and the bar is 2.0. The nominal clears the bar by only 0.07, and it depends on a channeling efficiency that has never been shown.

**Kind:** a multiplier on the ARC V0 bar. ARC itself scores Q_eng 1.84 on `common/ledger.py`.

## The mechanism in one sentence

A wave takes a share f_ch of the alpha power out of the alphas (alpha channeling) and deposits it on deuterons at about 100 keV. That is close to the peak of sigma_DT times v in the Gamow window, and below the deuteron critical energy, so the tail slows mainly on ions. The fuel ions run hotter than the electrons, the tail makes beam-target fusion, and the channeled alphas no longer take up beta. At fixed plasma pressure, P_fus rises.

## Prior art, stated first

This is not a new idea. Fisch & Herrmann, Nucl. Fusion 34 (1994) 1541, propose exactly this: divert alpha power by waves to fast fuel ions. They report that the non-thermal fuel tail raises reactivity, and that reactors with about twice the power density follow if a substantial share of the alpha power is captured. Fisch & Rax, PRL 69 (1992) 612, is the channeling concept itself.

What this folder adds:
1. A self-consistent 0-D two-temperature model on ARC's own operating point.
2. Every energy channel put into the ledger, including the seed wave and its wall-plug cost.
3. A scan showing that the "Gamow targeting" part (picking the deposit energy) is worth almost nothing (see step 4).

The idea is still worth scoring, because nobody has run it through this plant ledger. But it should be read as a ledger check of a 1994 proposal, not as an invention.

## Physics chain, with the numbers model.py prints

1. **ARC baseline in the model.**
   - 0-D, flat profiles; R0 3.3 m, a 1.13 m, kappa 1.84, B 9.2 T, Ip 7.8 MA, V 141 m3, <n_e> 1.3e20, <T> 14 keV (Sorbom et al. 2015).
   - A fusion-power constant is calibrated so that 14 keV and 1.3e20 give 525 MW.
   - The model finds the ratio of ion to electron energy confinement time that makes ARC's assumption Ti = Te self-consistent. That ratio is 3.10, and it is used as the reference transport.
   - With the operator free to choose density along the fixed-pressure line (capped at 1.5e20), the nominal baseline settles at Ti 12.5 / Te 12.6 keV, n_e 1.48e20, 537 MW, H98 1.03.
2. **Alpha slowing.**
   - In the baseline only 20% of alpha power reaches ions. The alpha critical energy is E_c,alpha = 407 keV, against a 3.52 MeV birth energy (Stix 1972).
   - So ions are heated mainly through equilibration.
3. **Channeling at the nominal point.**
   - f_ch = 0.5 of the alpha power goes into the wave.
   - eta_wave = 0.85 of that lands on deuterons at E0; the rest damps on electrons.
   - The wave needs a launched seed equal to 5% of the channeled power, made at a wall-plug efficiency of 0.6. That is 2.8 MW absorbed, which the ledger counts as heating with its wall-plug cost.
   - Tail power is 60 MW.
4. **Tail energy scan (nominal).**

   | tail | E0 keV | P_fus ratio | Ti/Te | Q_tail (beam-target) | tail share to ions |
   |---|---|---|---|---|---|
   | D | 60 | 1.245 | 1.20 | 0.10 | 0.94 |
   | D | **107** | **1.248** | 1.18 | 0.54 | 0.87 |
   | D | 200 | 1.206 | 1.14 | 0.95 | 0.75 |
   | D | 400 | 1.077 | 1.06 | 0.77 | 0.54 |
   | T | 80 | 1.236 | 1.20 | 0.07 | 0.95 |
   | T | 160 | 1.221 | 1.17 | 0.54 | 0.87 |
   | T | 300 | 1.158 | 1.12 | 0.94 | 0.74 |
   | T | 600 | 1.016 | 1.06 | 0.76 | 0.54 |

   - The critical energies are E_c ≈ 199 keV for D and 296 keV for T.
   - Beam-target Q_tail peaks near E_c, at 0.95. But above E_c the tail gives its energy to electrons, and the lost hot-ion effect outweighs the extra beam-target fusion.
   - The 107 keV D deposit (the sigma_DT peak at 64 keV CM) beats a plain 60 keV deposit by only 0.3%. **Resonance targeting is worth almost nothing. The gain is the hot-ion mode plus the alpha-beta relief.**
5. **Nominal result.**
   - Ti 14.5 / Te 12.3 keV, n_e 1.38e20, P_fus(model) 669 MW (637 thermal, 32.5 beam-target).
   - Equilibration ions-to-electrons is 30 MW.
   - Tail beta share is 0.022; alpha beta share drops from 0.059 to 0.038.
   - H98 needed is 0.95, below the baseline's 1.03.
   - P_fus ratio is 1.248, giving a plant P_fus of 655 MW.
6. **Ledger (nominal).**
   - Q_eng **2.07**, P_net 167 MW, gross 323, recirculating 156.
   - Loads: heating and current drive 93.5 MW (ARC's 88.9 plus the seed), cooling/BOP 34.9, site 9.6, pumps 8.0, fuel cycle 5.0, cryo 3.5, magnet supplies 2.0.

### Physical laws

- Channeling extracts alpha energy only because the alphas are a population inversion: born hot at the centre, removed cold at the edge. The wave diffuses them along a path that lowers their energy while moving them outward (Fisch & Rax 1992). That is free energy, so the second law is respected.
- The cost is that the wave must have the right phase-space structure. The seed power counted above pays for that.
- Liouville is not violated. The alphas are rearranged in phase space, not compressed.
- The two-temperature state is kept up by continuous power flow from ions to electrons (30 MW nominal). That is ordinary non-equilibrium, and the model counts it.

## Inputs

| input | pess / nom / opt | source | tag |
|---|---|---|---|
| D-T cross-section | Bosch-Hale parametrization | Bosch & Hale, NF 32 (1992) 611 | measured |
| D-T reactivity, brems, P_ie, ln Lambda | common/physics.py | Bosch-Hale; Stott; NRL formulary | measured |
| fast-ion slowing, critical energy | Stix formula | Stix, Plasma Phys. 14 (1972) 367 | measured |
| ARC geometry, B, Ip, <n>, <T>, 525 MW, 25 MW LHCD + 13.6 MW ICRF | — | Sorbom et al., FED 100 (2015) 378 | extrapolated (design) |
| f_ch, share of alpha power into the wave | 0.3 / 0.5 / 0.75 | target values in Fisch & Herrmann 1994; never demonstrated in a burning plasma | invented |
| eta_wave, share of wave power reaching fuel ions | 0.7 / 0.85 / 0.95 | — | invented |
| seed power / channeled power | 0.15 / 0.05 / 0.02 | — | invented |
| seed wall-plug efficiency | 0.5 / 0.6 / 0.7 | ICRF-class sources | extrapolated |
| tau_i/tau_e, as a multiple of the ARC-consistent 3.10 | 0.5 / 1.0 / 1.0 | calibrated so ARC Ti = Te | invented |
| profile factor on P_ie | 1.6 / 1.3 / 1.1 | — | invented |
| share of alpha pressure counted in beta | 0 / 0.5 / 1.0 | — | invented |
| extra prompt alpha loss from the wave | 0.05 / 0 / 0 | — | invented |
| Zeff 1.5, n_fuel/n_e 0.85, density cap 1.5e20 | — | — | invented |
| brems profile factor 1.5 | — | — | invented |
| ARC ICRF share to ions | 0.5 | — | invented |

## Ledger result and sensitivity

| point | P_fus ratio | plant P_fus MW | Q_eng | dominant load |
|---|---|---|---|---|
| pessimistic | 0.984 | 517 | **1.75** | heating/CD 95.1 MW |
| nominal | 1.248 | 655 | **2.07** | heating/CD 93.5 MW |
| optimistic | 1.594 | 837 | **2.43** | heating/CD 92.3 MW |

- The dominant load is still ARC's 88.9 MW of heating and current drive. The mechanism raises gross power; it does not cut recirculating power.
- If the channeled power could also replace ARC's 25 MW of LHCD, the optimistic point would reach 4.09. That belongs to wall W4 and is **not counted**.

Single assumption changed from the nominal (each model run uses its own no-channel baseline):

| change | P_fus ratio | Q_eng |
|---|---|---|
| f_ch 0.3 | 1.139 | 1.97 |
| f_ch 0.2 | 1.090 | 1.93 |
| tau_i/tau_e ×0.6 | 1.167 | 1.98 |
| tau_i/tau_e ×0.3 | 1.049 | 1.85 |
| eta_wave 0.5 | 1.144 | 1.98 |
| seed 0.3 | 1.291 | 1.86 |
| alpha pressure weight 0 | 1.188 | 2.00 |
| C_ie 2.0 | 1.191 | 2.01 |
| extra alpha loss 0.1 | 1.242 | 2.07 |

Each of these alone drops it below the bar: f_ch at or below about 0.4, ion confinement about 40% worse than the ARC-consistent value, eta_wave 0.5, or a seed of 30% of channeled power. With no credit for alpha-beta relief it sits exactly at 2.00. The pessimistic point is worse than ARC itself (1.75 against 1.84): the seed costs more than a weak channel returns.

## Decisive uncertainty

**Can a wave take at least about half of the alpha power and put most of it on fuel ions, with a seed of only a few percent?**

- No experiment has shown channeling from fusion alphas.
- The nearest evidence is in TFTR: ion Bernstein waves ejected fast ions with energy extraction (Darrow et al., NF 36 (1996) 509; citation not checked).
- The second uncertainty is ion heat transport. Reactor ion-temperature-gradient turbulence tends to clamp Ti, and the model's ion confinement is calibrated, not predicted. At ×0.3 the gain is gone.

## Cheapest experiment

Use a deuterium-beam-heated plasma on an existing medium tokamak with ICRF and fast-ion diagnostics, such as DIII-D or ASDEX Upgrade. NBI deuterons at 80 keV stand in for the alphas.

- Launch a mode-converted ion Bernstein wave with the channeling phase-space structure.
- Measure the fast-ion energy and position change (FIDA and fast-ion loss detectors), and whether thermal ion temperature rises with no extra launched power.
- Pass condition: channeled power at least 30% of the beam's slowing-down power, with seed power under 15% of it.
- Rough cost: a 2 to 4 week campaign on an existing facility with existing antennas, on the order of US$2–5M [invented estimate].

## Files

- `model.py` runs in about 20 s and prints every number above.
