# W5 multiplier: hard helium pumping with a direct-internal-recycling bypass, on ARC

**Label: speculative.** The nominal Q_eng is 2.16, above the bar of 2.0 (ARC V0 1.836). The result rests on two things nobody has shown at reactor scale: that ARC really carries about 6 % helium ash, and that a tokamak divertor can pump helium three times faster than the ITER-class design without breaking detachment. If ARC's ash is below about 4 %, the gain falls under the bar.

| Point | k (He pumping speed ×) | baseline ARC ash | Q_eng |
|---|---|---|---|
| pessimistic | 2 | 4.5 % | 1.925 |
| nominal | 3 | 6.0 % | 2.161 |
| optimistic | 4 | 6.0 % | 2.242 |

Run from the repo root (under a second):

```
.envs/sys/bin/python research/invent/w5-dir-ash-pump/model.py
```

## The mechanism

Helium ash dilutes the fuel. ARC-class designs carry 6 % He (dilution 0.855). At fixed plasma pressure, removing ash puts D-T in its place, and fusion power goes as the square of the fuel density.

The ash level is set by the ash confinement ratio ρ* = τ_He*/τ_E:

- f_He = S_α · τ_E · ρ* / (n_e V).
- ρ* has a core part and an exhaust part: ρ* = ρ_core / ε (Reiter, Wolf and Kever 1990).
  - ρ_core = τ_He,core/τ_E ≈ 1: in TFTR, helium diffused like heat (Synakowski et al. 1995).
  - ε = S/(S + L) is the chance that a He atom leaving the core is pumped before it leaks back. S is the pumping speed, L the back-leak of divertor neutrals into the core.
- Raising S by a factor k gives ε(k) = k·s0/(k·s0 + 1), with s0 = ε0/(1 - ε0).

The catch is that the pump does not choose. Raising the pumping speed by k pumps k times more D-T gas. In a plain plant every pumped molecule goes through the tritium plant, and fuelling has to replace it.

This design puts superpermeable metal-foil pumps (MFP) in the divertor duct. They pass only hydrogen atoms, and that hydrogen goes straight back to fuelling. This is direct internal recycling (DIR) from the EU KALPUREX scheme (Day and Giegerich 2013), with no isotope separation. Helium stays behind for a small helium pump.

Channels paid in the ledger:

- the extra vacuum and fuelling throughput (×k);
- the D-T share that still reaches the tritium plant, (1 - f_DIR)·k;
- the MFP atomiser, at e_mfp per hydrogen atom;
- the wider ducts, taken out of blanket coverage as a lower M.

### Plant response

The model holds plasma pressure (β), temperature, stored energy W and H98 fixed.

- Less ash means more D-T per unit pressure, so P_fus goes up.
- P_loss = W/τ_E is fixed. The extra alpha heating therefore replaces ICRF. LHCD stays, because it drives the current.
- Lower Zeff and lower n_e cut the LH power needed per amp. The LH current-drive efficiency goes as 1/(n_e(5 + Zeff)) (Fisch 1987).
- P_loss is fixed, so divertor power is unchanged. Neutron wall load rises with P_fus, by 11 % at the nominal point.

### Not a re-proposal

The r1 Astra B ash-breathing QI stellarator was killed in r2 on stellarator energy confinement (research/novel/r2/recent-results/README.md: τ_E 0.02-0.41 s at the measured f_ren), not on ash physics. This multiplier is applied to the ARC tokamak bar, which keeps ARC's τ_E. It switches no confinement regime and does not breathe.

## Physics chain (as printed)

1. **ARC V0 baseline**, from flat averages of Sorbom 2015 Table 1:
   - V 136 m³, W 114 MJ, P_α 105 MW, P_brem 6.2 MW, P_loss 137 MW, τ_E = W/P_loss = 0.83 s;
   - dilution 0.855, Zeff 1.32, S_α 1.86e20 /s.
   - The 6 % ash then implies **ρ* = 6.86**, or 8.90 with Sorbom's quoted τ_E of 0.64 s. ITER designs to ρ* ≈ 5, and DIII-D ELMy H-mode measured ρ* ≈ 8 (Wade 1995). The CFS 6 % figure is consistent with a conservative ρ*.
   - The ledger bar is 1.836.
2. **What ash removal is worth, at no exhaust cost** (self-consistent points):
   - ρ* 4.0: f_He 3.82 %, P_fus 567 MW, Q_eng 2.105;
   - ρ* 3.0: f_He 2.96 %, P_fus 584, P_IC 2.0, Q_eng 2.225;
   - ρ* 2.0: 2.05 %, 602 MW, Q_eng 2.324;
   - ρ* 1.0: 1.06 %, 621 MW, Q_eng 2.380;
   - zero ash (the ceiling): P_fus 642 MW, Q_eng 2.440.
   - Below ρ* ≈ 2.5 the ICRF reaches zero. Any further alpha heating is surplus, a margin on H98 that is not credited.
3. **Exhaust leg.** With ρ_core = 1, ε0 = 1/6.86 = 0.146, so the exhaust term dominates ρ*. Better core transport alone cannot reach ρ* 3: it would need ρ_core 0.44.
4. **Pumping speed scan** (nominal costs), Q_eng with DIR / without DIR:

   | k | ε | ρ* | f_He | P_fus | P_IC | fuel cycle extra | MFP | Q (DIR) | Q (no DIR) |
   |---|---|---|---|---|---|---|---|---|---|
   | 1 | 0.146 | 6.86 | 6.00 % | 525 | 13.6 | -1.6 | 0.8 | 1.846 | 1.836 |
   | 2 | 0.254 | 3.93 | 3.76 % | 568 | 5.1 | -0.4 | 1.6 | 2.088 | 2.060 |
   | 3 | 0.338 | 2.95 | 2.92 % | 584 | 1.9 | +0.9 | 2.5 | **2.161** | 2.114 |
   | 4 | 0.406 | 2.47 | 2.48 % | 593 | 0.2 | +2.3 | 3.3 | 2.180 | 2.116 |
   | 6 | 0.506 | 1.98 | 2.02 % | 602 | 0.0 | +5.0 | 4.9 | 2.123 | 2.032 |
   | 8 | 0.577 | 1.73 | 1.79 % | 607 | 0.0 | +7.8 | 6.6 | 2.055 | 1.941 |

   - The fuel-cycle cost of brute-force pumping is small: the whole fuel-cycle load is 4 MW of 142.
   - Most of the gain comes from pumping helium harder. DIR adds about 0.05 at k = 3 and 0.09 at k = 6, and moves the optimum from k ≈ 3.5 to k ≈ 4.
   - The real limit on k is the duct conductance and port space, and whether the divertor stays detached with three times the gas throughput.
5. **Nominal ledger, k = 3: Q_eng 2.161.** P_net 151 MW, gross 282 MW, recirc 130 MW.

| Load (nominal) | MW |
|---|---|
| heating and current drive | 70.3 (ARC V0: 88.9) |
| cooling water, air, BOP | 30.4 |
| buildings, site, control | 9.6 |
| coolant pumps | 7.0 |
| fuel cycle, vacuum | 4.4 |
| cryoplant | 3.3 |
| MFP atomiser (DIR) | 2.5 |
| magnet supplies | 2.0 |
| fuel cycle: extra throughput | 0.9 |

The dominant channel is heating and current drive: ICRF falls from 13.6 to 1.9 MW and LH from 25.0 to 24.4 MW, which together save 18.6 MWe. Gross power rises from 261 to 282 MWe with P_fus. The new loads (MFP plus extra throughput) total 3.4 MWe, and blanket coverage costs 1 % of M.

## Inputs

| Input | Value | Source | Tag |
|---|---|---|---|
| ARC V0: R0, a, κ, n_e, ⟨T⟩, P_fus, P_LH, P_IC, wall-plug 0.36 / 0.70 | 3.3 m, 1.13 m, 1.64, 1.3e20, 14 keV, 525 MW, 25 MW, 13.6 MW | Sorbom et al., Fusion Eng. Des. 100 (2015) 378, arXiv:1409.3540, Table 1; ledger.arc_reference() | [measured] design values |
| Baseline ash 6 %, O 3.1e-3, W 1.5e-5 | 6 % He | Creely et al., J. Plasma Phys. 86 (2020) 865860502, p.13; Hillesheim et al. 2026 JPP Table 3 (via reactor/fit_cases.py) | [extrapolated] CFS assumption applied to ARC V0 |
| ITER ash for the sensitivity row | 3.2 % | ITER Q10 point in reactor/fit_cases.py | [extrapolated] |
| Mean W charge | 45 | Pütterich et al., Nucl. Fusion 50 (2010) 025012 | [extrapolated] |
| Bremsstrahlung | Stott formula | physics.brems_stott | [measured] |
| f_He = S_α τ_E ρ*/(n_e V), ρ* = ρ_core/ε | | Reiter, Wolf and Kever, Nucl. Fusion 30 (1990) 2141 | [measured] definition |
| ρ_core | 1.0 (pes. 1.5, opt. 0.7) | D_He ≈ χ_eff in TFTR: Synakowski et al., Phys. Rev. Lett. 75 (1995) 3689 | [extrapolated] |
| Measured ρ* in a pumped divertor | ≈ 8 | Wade et al., Phys. Rev. Lett. 74 (1995) 2702 (DIII-D) | [measured], used only as a check |
| ε(k) = k s0/(k s0 + 1), i.e. leak L fixed as S rises | | conductance model | [invented] |
| Pumping speed multiplier k | 3 (pes. 2, opt. 4) | | [invented] |
| Pumped D-T at k = 1 | 6.4e22 atoms/s (~120 Pa m³/s) | ITER-class throughput, Kukushkin et al., J. Nucl. Mater. 415 (2011) S497 | [extrapolated] to ARC unchanged |
| DIR share of pumped hydrogen returned by MFP | 0.8 (pes. 0.6, opt. 0.9) | Day and Giegerich, Fusion Eng. Des. 88 (2013) 616 (KALPUREX); MFP superpermeability: Livshits et al., J. Nucl. Mater. 170 (1990) 79 | [extrapolated], not yet built at scale |
| MFP atomiser energy per H atom | 100 eV (pes. 300, opt. 50) | | [invented] |
| Fuel-cycle load per MW fusion | 15.2/2000 MW | EU-DEMO in ledger.Assumptions | [extrapolated] |
| Split of that load: vacuum and fuelling g_vac / tritium plant g_iss / fixed | 0.2 / 0.5 / 0.3 (pes. 0.3 / 0.6) | | [invented] |
| Blanket coverage lost per unit extra duct | 0.5 % of M per k - 1 (pes. 1 %, opt. 0.3 %) | | [invented] |
| LH power ∝ n_e(5 + Zeff) | | Fisch, Rev. Mod. Phys. 59 (1987) 175 | [measured] scaling |
| Fixed β, T, W, H98 response | | modelling choice | [invented] |

Citations are from memory and were not opened this round. Treat them as unverified.

## Sensitivity

Single assumptions at nominal k = 3:

| Change | Q_eng |
|---|---|
| ρ_core 1.5 | 2.121 |
| ρ_core 2.0 | 2.083 |
| no DIR (brute force) | 2.114 |
| MFP atomiser 500 eV per atom | 2.009 |
| vacuum/fuelling share g_vac 0.5 | 2.118 |
| blanket loss 3 % per unit k | 2.098 |

None of the cost assumptions alone takes it under the bar. The one that does is the **baseline ash level**:

| ARC ash | ρ*0 | Q_eng at k = 3 |
|---|---|---|
| 3.0 % | 3.39 | 1.924 |
| 3.5 % | 3.96 | 1.960 |
| 4.0 % | 4.53 | 1.997 |
| 4.5 % | 5.11 | 2.036 |
| 5.0 % | 5.69 | 2.076 |
| 6.0 % | 6.86 | 2.161 |
| 8.0 % | 9.23 | 2.273 |

At ITER's 3.2 % the gain is small at every k: 1.846 at k = 1, 1.938 at k = 3 and 1.878 at k = 6.

The pessimistic point combines k = 2 with 4.5 % baseline ash and higher costs:

- ε 0.293 → 0.454, ρ* 5.11 → 3.31, f_He 3.08 %;
- P_fus 551 MW, P_IC 8.4 MW, MFP 3.7 MW;
- **Q_eng 1.925**.

The optimistic point is k = 4 with ρ_core 0.7:

- ρ* 2.24, f_He 2.27 %, P_fus 597 MW, P_IC 0;
- **Q_eng 2.242**.

## Decisive uncertainty

There are two coupled numbers:

1. **ARC's real ash level at its design exhaust.** The gain needs the reference plant to carry more than about 4 % He (ρ* > 4.5).
2. **Whether a reactor divertor can raise its He pumping speed by k ≈ 3** without the ε law saturating. Saturation would happen if the back-leak L grows with throughput, or if detachment and neutral compression change.

The physics laws are not at stake. Sorting is done by a membrane on neutral gas at a cost the ledger pays (atomiser), not by sorting a thermal plasma.

## Cheapest experiment

**A helium-exhaust scan on an existing pumped-divertor tokamak** (ASDEX Upgrade, DIII-D or WEST):

- Hold density and detachment fixed with feedback gas puffing.
- Step the cryopump He pumping speed in 3-4 levels: Ar-frosted cryopanel area, or a throttle on the pump duct.
- At each step, measure τ_He* from the decay of a short He puff with CXRS He²⁺ and edge spectroscopy, and τ_E from the diamagnetic loop.

The test is whether ρ* falls as ρ_core/ε with ε = S/(S + L) up to k ≈ 3, or saturates. Cost: about 3-5 run days on an existing machine, roughly EUR 0.3-1 M including analysis.

A SOLPS-ITER He-compression run on the ARC divertor geometry (a few person-months) would fix the baseline ρ* and is cheaper still.
