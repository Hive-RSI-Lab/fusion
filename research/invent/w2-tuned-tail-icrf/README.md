# W2 multiplier: tuned-tail ICRF (fast ions placed in the ITG resonance window)

**Label: fails.** Nominal Q_eng is **1.90**, below the bar of 2.0. The pessimistic point gives 1.83 and the optimistic point 2.12. The optimistic point clears the bar only on an invented stabilisation strength, so it is speculative at best.

| Point | Q_eng | h (confinement multiplier) | best tail power |
|---|---|---|---|
| pessimistic | 1.83 | 1.001 | 5.0 MW |
| nominal | 1.90 | 1.011 | 10.0 MW |
| optimistic | 2.12 | 1.129 | 27.5 MW |
| control: ARC with only a 5 MW ICRF floor, h = 1 | 1.84 | 1 | none |

Run from the repo root (about a second):

```
.envs/sys/bin/python research/invent/w2-tuned-tail-icrf/model.py
.envs/sys/bin/python research/invent/w2-tuned-tail-icrf/arc_h.py     # the shared h -> Q_eng solver and its table
```

## The mechanism

ARC already spends 13.6 MW of absorbed ICRF on bulk heating. This invention spends that ICRF power differently. A hydrogen minority is held at a deliberately **moderate** tail temperature, T_tail ≈ 15 T_e (about 370 keV). It does not run at the usual MeV tail or at a low-temperature bulk-heating setting. The tail is confined to the core, ρ < 0.4.

Gyrokinetic work found that fast ions stabilise ion-temperature-gradient (ITG) turbulence through a wave-particle resonance. It works only when the fast-ion energy and gradients sit in a window relative to T_e (Di Siena et al. 2018, 2019†). The same effect is behind the record core ion temperatures in these experiments:

- JET, with ICRF-heated MeV ³He ions (Mazzi et al. 2022†);
- KSTAR, the beam-heated FIRE mode (Han et al. 2022†);
- the GENE-designed F-ATB regime (Di Siena et al. 2021†).

The alphas in ARC are fast ions too, but they are far too hot for the window. With E_α,mean/T_e ≈ 46, the model's window factor is F = 0.28. The tail is the one fast-ion population that can be tuned. The minority fraction sets T_tail at fixed power (Stix 1975), so the window can be hit on purpose.

The turbulence drive is not removed. The core critical gradient R/L_T,crit is raised, and in a stiff core a raised threshold means a steeper profile and more stored energy at the same pedestal.

The gain is cashed in on the ledger by `arc_h.solve`. Better confinement holds the same pressure (same P_fus) at lower plasma current. That raises the bootstrap fraction (I_BS ∝ p/I_p), cuts the LHCD current, and cuts the heating that IPB98 asks for.

## Physics chain (nominal numbers as printed)

1. **The ARC V0 point through the solver:**
   - Q_eng 1.84, matching `ledger.arc_reference()` at 1.836;
   - implied H98 1.60, τ_E 0.81 s;
   - LHCD efficiency γ = I_CD/P_LH = 0.115 MA/MW.
2. **The core**, ρ < 0.40: V_c 21.8 m³, ⟨T_e⟩ 24.8 keV, n_e 1.50e20 m⁻³, thermal energy W_th,core 35.9 MJ.
3. **The tail:**
   - slowing-down time τ_s 0.92 s; Stix critical energy E_crit 179 keV;
   - the target T_tail/T_e = 15 needs a minority fraction of 1.70 % at 10 MW absorbed, giving T_tail 373 keV;
   - fast-ion energy W_f 4.94 MJ, so x = W_f/W_th,core = 0.137.
4. **Stabilisation:** Δ = Δ_sat · min(1, F·x/x_ref) = 0.5 · 0.137/0.5 = 0.137. That is a 13.7 % rise of R/L_T,crit inside ρ < 0.4.
5. **Stiff-profile gain:** with R/L_T clamped at threshold and the pedestal fixed, W(Δ)/W(0) = **h = 1.011**. The gain is small for two reasons:
   - the core is only 16 % of the plasma volume;
   - the profile from ρ = 0.4 to the pedestal is unchanged.
6. **Plant:**
   - I_p 7.79 MA, β_N 2.69 (fast ions included), f_bs 0.63;
   - P_LH 24.9 MW;
   - P_IC 10.0 MW (the tail itself; the bulk ICRF need falls below it);
   - 5 % of the tail power is lost on orbits.
7. **Ledger:** **Q_eng 1.90**. P_net 123 MW, gross 260 MW, recirculating 137 MW.

Scanning tail power does not help. Above 10 MW absorbed, every extra MW of ICRF costs 1.43 MWe and buys too little h. The optimum is at 10 MW, and Q_eng falls to 1.52 at 40 MW.

| Load (nominal) | MW |
|---|---|
| heating and current drive | 83.4 |
| cooling water, air, BOP | 28.0 |
| buildings, site, control | 9.6 |
| coolant pumps | 6.4 |
| fuel cycle, vacuum | 4.0 |
| cryoplant | 3.2 |
| magnet supplies | 2.0 |

**The dominant load is still heating and current drive, at 83.4 MWe.** Almost all of it is the 24.9 MW of LHCD at a wall-plug efficiency of 0.36. The mechanism saves 3.6 MW of absorbed ICRF and almost no LHCD.

## The h → Q_eng lever (shared solver, `arc_h.py`)

All W2 multipliers pass through this lever. Its output, with a 5 MW ICRF control floor:

| h | Q_eng, β_N ≤ 2.8 | Q_eng, β_N ≤ 3.0 | Q_eng, β_N ≤ 3.5 |
|---|---|---|---|
| 1.05 | 2.10 | 2.10 | 2.10 |
| 1.10 | 2.31 | 2.31 | 2.31 |
| 1.20 | 2.41 | 2.85 | 2.85 |
| 1.30 | 2.41 | 2.98 | 3.63 |
| 1.50 | 2.41 | 2.98 | 4.21 |

**The confinement multiplier that reaches Q_eng 2.0 is h = 1.024**, that is, a 2.4 % gain in H98. This is the main honest finding of this folder.

The ARC bar is extremely sensitive to H because of IPB98's P^-0.69: a few % in H removes most of the 13.6 MW of bulk ICRF. ARC's own H98 = 1.6 is uncertain by much more than 2.4 %. Any W2 claim of a few % gain is inside the error bar of the reference design. It should be read as "removes some of ARC's confinement risk", not as a new plant.

## Inputs

† = reference recalled, not re-checked against the paper in this round.

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| ARC R0, a, B0, I_p, n, T, β_N, f_bs | 3.3 m, 1.13 m, 9.2 T, 7.8 MA, 1.3e20, 14 keV, 2.59, 0.63 | Sorbom et al. 2015, Fus. Eng. Des. 100, 378 (arXiv:1409.3540), Table 1 | measured (design) |
| areal elongation | 1.636 | reactor/cases ARC entry | measured (design) |
| P_fus, P_LH, P_IC of ARC V0 | 525, 25, 13.6 MW | common/ledger.py `arc_reference` | measured (design) |
| LH and ICRF wall-plug efficiency | 0.36, 0.70 | reactor/plant.py | extrapolated |
| Z_eff, n_i/n_e | 1.5, 0.85 | assumed for ARC | extrapolated |
| IPB98(y,2) scaling | exponents as in common/physics.py | ITER Physics Basis, NF 39 (1999) 2175, Eq. 20 | measured |
| I_BS ∝ p/I_p at fixed pressure | f_BS ∝ √ε β_p | Wesson, *Tokamaks* (4th ed.), Sec. 4.9 | measured |
| β_N limit | 2.8 / 3.0 / 3.5 | Troyon 1984 PPCF 26 209; 3.0 is a conservative AT value | extrapolated |
| T(ρ) = T0(1 − ρ²), T0 27 keV | | Sorbom 2015 profiles | measured (design) |
| density peaking n0/⟨n⟩ | 1.15 | Angioni et al. 2007 NF 47 1326† | extrapolated |
| slowing-down time | 6.27e8 A T_e^1.5/(Z² n_e lnΛ) | NRL Plasma Formulary (2019), p. 37 | measured |
| tail temperature | T_tail = T_e(1 + ξ), ξ = ⟨P⟩τ_s/(3 n_min T_e) | Stix 1975, NF 15, 737, Eq. 52† | measured |
| critical energy E_crit | common/physics.py `stix_Ec` | Stix 1972, Plasma Phys. 14, 367 | measured |
| target T_tail/T_e | 15 | placement of the resonance window, Di Siena et al. 2018 NF 58 054002†, 2019 PoP 26 052504† | extrapolated |
| window shape F | log-normal, peak 30 / 15 / 15, width 0.7 in ln | none | invented |
| Δ_sat (max rise of R/L_T,crit) | 0.25 / 0.5 / 1.0 | anchored on F-ATB (Di Siena et al. 2021 PRL 127 025002†), JET ³He (Mazzi et al. 2022 Nat. Phys. 18 776†), KSTAR FIRE (Han et al. 2022 Nature 609 269†), all at x of order 0.2-0.5 | invented |
| x_ref (W_f/W_th for saturation) | 1.0 / 0.5 / 0.3 | same anchors | invented |
| R/L_T,crit | 5 (4 tested) | Jenko, Dorland & Hammett 2001 PoP 8 4096† (ETG form, applied to ITG by symmetry) | extrapolated |
| stiff core, fixed pedestal | | standard stiff-transport assumption, e.g. Garbet et al. 2004 PPCF 46 1351† | extrapolated |
| stabilised radius ρ_s | 0.30 / 0.40 / 0.45 | ICRF deposition width | invented |
| tail orbit loss | 15 / 5 / 2 % | | invented |
| ICRF burn-control floor | 13.6 / 5 / 5 MW | same floor as w4-inductive-ignited-arc | invented |

## Sensitivity (one input moved from nominal, tail power re-optimised)

| Change | Q_eng | h |
|---|---|---|
| Δ_sat 0.25 | 1.87 | 1.005 |
| Δ_sat 0.10 | 1.84 | 1.003 |
| x_ref 1.0 | 1.87 | 1.005 |
| window peak at 30 | 1.88 | 1.007 |
| window peak at 60 | 1.84 | 1.002 |
| ρ_s 0.30 | 1.89 | 1.009 |
| R/L_T,crit 4 | 1.88 | 1.008 |
| control floor 13.6 MW | 1.87 | 1.014 |
| β_N ≤ 2.8 | 1.90 | 1.011 |
| orbit loss 30 % | 1.86 | 1.011 |

- No single input moved from nominal brings the nominal *to* the bar except the stabilisation strength. Reaching the bar needs **Δ_sat = 1.46**: a 146 % rise in the core critical gradient, beyond anything any of the three experiments claims.
- On the optimistic point, a single input drops it *below* the bar: **Δ_sat below 0.78**.

## Decisive uncertainty

**How large is the rise in R/L_T,crit (Δ) when the fast ions are a ~370 keV minority tail at reactor density, with x = W_f/W_th ≈ 0.1-0.3?**

The experiments that saw large effects ran at lower density and T_e, where fast ions are a larger share of the core pressure. The 1.7 % minority at 10 MW gives x = 0.14. The GENE window placement (T_tail/T_e ≈ 15) also comes from simulations of present devices, not of reactor-grade cores.

A second issue counts against the mechanism. In D-T, the H fundamental resonance coincides with the D second harmonic, so some of the ICRF goes into a D tail with a different T/T_e. Tuning one tail is harder than the model assumes.

## Cheapest experiment

**ASDEX Upgrade or WEST: an ICRF minority tail-temperature scan at fixed absorbed power.**

- Vary the H (or ³He) minority fraction from about 1 % to 10 %, so T_tail/T_e scans from about 5 to 40.
- Hold n_e and the NBI mix fixed.
- Measure the core R/L_Ti (CXRS), the fast-ion distribution (FIDA, NPA) and the stored energy.
- Model each shot with GENE or TGLF-EP.

This is one or two run days plus analysis, about €0.5-1 M of campaign time (rough estimate) [invented]. It settles both Δ_sat and the window placement. If Δ at x ≈ 0.15 is below about 0.5, the mechanism is dead on ARC.

## Why "fails"

At nominal inputs the gain is h = 1.011, worth +0.06 in Q_eng. Two things limit it:

- the core is small;
- a 10 MW tail holds only 5 MJ against 36 MJ of core thermal energy.

The bar needs h = 1.024 net of the tail's own ICRF bill. The optimistic point reaches 2.12 only with Δ_sat = 1, a doubling of the core critical gradient, which is invented. The useful by-product is the solver result above: **2.4 % of H98 is worth the whole bar on ARC.**
