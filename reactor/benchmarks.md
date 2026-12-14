# Benchmark machines: published design points

Targets for the systems-code runs (ladder rung R1). Compiled 2026-12-14 from the papers linked at the bottom; every number carries its source and table. These are **design projections, not measurements**: none of these four machines has run its design point.

- "not given" = not in the pages opened for this file. Do not fill it in from memory.
- "derived" = computed here from published numbers.
- Density is in 1e20 m^-3, temperatures in keV.

## Read before comparing codes

1. **Q means different things.** SPARC and ARC V3A count ohmic plus RF power in the denominator (ARC V3A states `Q = Pfus / (Pohm + PRF,launched)` [ARC3]). ARC V0's plasma gain 13.6 is `525 / (25 + 13.6)`, external RF only [ARC1]. ITER counts added heating [ITER]. STEP quotes `Qsci` against EC + EBW power [STEP1].
2. **κ and δ at the separatrix or at the 95% surface** differ by about 10% and 30%. Each table says which.
3. **H98 above 1 leaves the validated scaling.** ARC V0 (1.8) and every STEP point (1.19 to 1.62 with radiation correction; 1.03 to 1.43 uncorrected) do. Per `goals.md`, any design of ours that does the same is flagged.
4. **IPB98(y,2)**, as printed in [ITER]: `τE = 0.0562 H Ip^0.93 BT^0.15 P^-0.69 n19^0.41 M^0.19 R^1.97 ε^0.58 κa^0.78` (Ip MA, BT T, P MW, n19 density in 1e19 m^-3, line-average by the usual definition of this scaling, M in amu, `κa = V / (2π² R a²)`); RMS error 0.13 [ITER] (14.5% quoted in [ARC3]).

## SPARC (V2 primary reference discharge, full-field H-mode)

| Parameter | Value | Source |
|---|---|---|
| R0, a (m) | 1.85, 0.57 | [SPARC] T1 |
| κ | 1.97 separatrix; κa ≈ κ95 = 1.75 | [SPARC] T1, text |
| δ | 0.54 separatrix; δ95 ≈ 0.45 | [SPARC] T1, text |
| B0 (T) | 12.2 | [SPARC] T1 |
| Ip (MA) | 8.7 | [SPARC] T1 |
| q95 | ≈ 3.4 (q* Uckan 3.05) | [SPARC] T2, text |
| <ne>, fG | 3.1, 0.37 | [SPARC] T2 |
| <ni> | 2.7 | [SPARC] T2 |
| <Te> = <Ti> | 7.3 | [SPARC] T2 |
| Zeff; main-ion dilution | 1.5; 0.85 | [SPARC] T2 |
| P_RF, P_ohmic (MW) | 11.1, 1.7 (25 MW max installed ICRH) | [SPARC] T1, T2 |
| P_fus (MW) | 140 | [SPARC] T2 |
| Q | 11.0 | [SPARC] T2 |
| H98(y,2) | 1.0 | [SPARC] T2 |
| τE (s) | 0.77 | [SPARC] T2 |
| β_N | 1.0 | [SPARC] T2 |
| P_sep (MW) | ≈ 29, derived from Psep·B0/R0 = 191 MW T/m | [SPARC] T2 |
| Fuel | D-T 50:50; 6% He, W ≈ 1.5e-5, plus a lumped Z=8 impurity | [SPARC] text |
| Flat-top (s) | 10 | [SPARC] T1 |
| Code | POPCON 0-D; TSC time-dependent; FreeGS equilibrium | [SPARC] |
| Confinement; L-H | IPB98(y,2), H = 1; Martin threshold | [SPARC] |
| Profiles | Angioni density peaking | [SPARC] |

Sensitivity the paper states: Q > 2 still holds at H98 = 0.7; flat density gives Q ≈ 4; the L-mode column at 12.2 T gives 55 MW, Q 2.2 (H89 = 1.0); the 8 T H-mode gives 17 MW, Q 1.6 [SPARC].

## ARC V0 (Sorbom 2015)

| Parameter | Value | Source |
|---|---|---|
| R0, a (m) | 3.3, 1.13 | [ARC1] T1 |
| κ | 1.84 | [ARC1] T1 |
| δ | 0.375 | [ARC2], which cites [ARC1] |
| Plasma volume (m^3) | 141 | [ARC1] T1 |
| B0, peak on coil (T) | 9.2, 23 | [ARC1] T1 |
| Ip (MA), bootstrap fraction | 7.8, 0.63 ([ARC2] uses 8.0) | [ARC1] T1 |
| q95 | 7.2 | [ARC1] T1 |
| <n>, n0, fG | 1.3, 1.8, 0.67 | [ARC1] T1 |
| <T>, T0 (Te = Ti) | 14, 27 | [ARC1] T1, text |
| Zeff | not given for the plasma point; ≈ 1.2 assumed in the current-drive estimate | [ARC1] |
| P_aux (MW) | 25 LHCD + 13.6 ICRF = 38.6 coupled | [ARC1] T1 |
| P_fus (MW) | 525 | [ARC1] T1 |
| Q (plasma); Q electric | 13.6; 3.0 | [ARC1] |
| H98(y,2); H89 | 1.8; 2.8 | [ARC1] T1 |
| τE (s) | 0.64 | [ARC1] T1 |
| β_N | 2.59 | [ARC1] T1 |
| P_sep (MW) | not given (total plasma heating 143 MW; divertor exhaust up to ≈ 105 MW) | [ARC1] T7, [ARC2] |
| Fuel | D-T (FLiBe blanket, TBR 1.1) | [ARC1] |
| Net electric (MW) | 190 at ≈ 40% thermal conversion | [ARC1] |
| Code | 0-D scoping; ACCOME (current drive, equilibrium); MCNP; COMSOL | [ARC1] |
| Confinement | **no global scaling law drives the point**: Te, ne profiles from Alcator C-Mod I-mode gradient scalings, H factors reported after | [ARC1] |

Inductive variants in the same paper, both 525 MW, Qp 13.5, fG 0.9 [ARC1]:

| Variant | Ip (MA) | qa | <n> | <T> |
|---|---|---|---|---|
| H89 = 2 | 10.8 | 3.6 | 1.9 | 10.5 |
| H98 = 1 | 12 | 3.3 | 2.1 | 9.4 |

## ARC V3A (2026 physics basis, the current CFS design)

| Parameter | Value | Source |
|---|---|---|
| R0, a (m) | 4.62, 1.18 | [ARC3] T2 |
| κ, δ (separatrix) | 1.8, 0.65 | [ARC3] T2 |
| Volume (m^3), surface (m^2) | 189, 257 | [ARC3] T2 |
| B0 (T) | 11.4 | [ARC3] T2 |
| Ip (MA) | 12.0 | [ARC3] T2 |
| q95 | ≈ 3.4 to 3.6 (q* = 3.23) | [ARC3] T3, text |
| <ne>, fG | 2.44, 0.9 | [ARC3] T4 |
| Te, Ti | 11.4, 10.3 (Ti/Te = 0.9) | [ARC3] T3, T4 |
| Zeff; dilution (nD+nT)/ne | 1.52; 0.85 | [ARC3] T3 |
| a/LTe; νne; νni | 1.8; 1.52; 1.42 | [ARC3] T3 |
| P_RF absorbed, P_ohmic (MW) | 21.5, 0.8 (RF limit 50 MW coupled, maximum) | [ARC3] T4, T2 |
| P_fus; P_alpha (MW) | 1133; 227 | [ARC3] T4 |
| Q | 51 | [ARC3] T2 |
| H98(y,2) | 0.9 | [ARC3] T3 |
| τE (s); Wth (MJ) | 0.93; 231 | [ARC3] T4 |
| β_N (thermal) | 1.8 | [ARC3] T4 |
| P_sep (MW) | 120 reference, Psep/P_LH ≈ 1.2 | [ARC3] text, T4 |
| L-H threshold | `P_LH = 0.049 ne^0.72 B0^0.8 Sp^0.94` (MW, 1e20 m^-3, T, m^2) | [ARC3] eq. 3.1 |
| Fuel | D-T 50:50 | [ARC3] text |
| Flat-top (s); net electric (MW) | 900; 400 (≈ 1260 MW thermal, 42% Rankine, ≈ 100 MW plant load) | [ARC3] T2, text |
| Code | cfsPOPCON (open source), with FreeGS; higher-fidelity models in a companion paper | [ARC3] |
| Confinement | IPB98(y,2) with H = 0.9 | [ARC3] |

The paper's own spread: P_fus about 600 to 1300 MW; medium-fidelity models give ≈ 900 MW (up to 1.3 GW depending on assumptions), gyrokinetic modelling lower; pedestal height is the largest lever; the L-H threshold is uncertain by about a factor of two [ARC3].

## ITER (inductive Q = 10, 500 MW)

| Parameter | Value | Source |
|---|---|---|
| R0, a (m) | 6.2, 2.0 | [ITER] T1.2.1-1 |
| κ95 / κx; δ95 / δx | 1.70 / 1.85; 0.33 / 0.48 (T1.2.1-1 has δsep 0.49) | [ITER] T4.3.1-1 |
| Volume (m^3) | 831 (837 in T1.2.1-1) | [ITER] |
| B0 (T) | 5.3 | [ITER] |
| Ip (MA) | 15.0 | [ITER] |
| q95; li | 3.0; 0.84 | [ITER] T4.3.1-1 |
| <ne>, fG | 1.13, 0.94 | [ITER] T4.3.1-1 |
| <Te>, <Ti> | 8.9, 8.1 | [ITER] T4.3.1-1 |
| Zeff | 1.72 (He 4.4% axis, Be 2%, Ar 0.14%) | [ITER] T4.3.1-1 |
| P_aux, P_ohmic (MW) | 17 RF + 33 NB = 50, 1 (73 installed) | [ITER] |
| P_fus (MW); Q | 500; 10 | [ITER] T4.3.1-1 |
| HH98(y,2); τE (s) | 1.0; 3.4 | [ITER] T4.3.1-1 |
| β_N | 2.0 | [ITER] T4.3.1-1 |
| P_brem, P_syn, P_line, P_rad (MW) | 26, 8, 27, 61 | [ITER] T4.3.1-1 |
| P_loss / P_LH (MW) | 104 / 51. P_sep is not tabulated for this case | [ITER] T4.3.1-1 |
| Fuel | D-T 50:50 | [ITER] |
| Burn (s) | > 400 | [ITER] T1.2.1-1 |
| Code | 0-D operating-domain scans; 1.5-D PRETOR and ASTRA | [ITER] |
| Confinement; L-H | IPB98(y,2); that edition's threshold is `2.84 M^-1 BT^0.82 ne20^0.58 R a^0.81` | [ITER] |

The same table's 400 MW case (often quoted by mistake as the 500 MW one): <ne> 1.01 (fG 0.85), <Te>/<Ti> 8.8/8.0, P_aux 40 MW, Zeff 1.66, τE 3.7 s, β_N 1.8, P_loss 87 MW, with P_SOL ≈ 75 MW in the text [ITER].

## STEP

STEP is a spherical tokamak with a fully non-inductive flat top. Two published generations:

**SPP-1** (R 3.6 m). Fixed: Rgeo 3.6 m, A 1.8 (a = 2.0 m), κ 2.8 at ψN = 0.95, Bgeo 3.2 T [STEP1]; δ ≈ 0.5, κ ≈ 3 in the overview [STEP2]. Four candidate flat-top points [STEP1] T4, T5:

| Parameter | EC-HD | EC-LD | EB-CC | EB-HQ |
|---|---|---|---|---|
| Ip (MA) | 21.2 | 25.1 | 22.7 | 21.3 |
| q95 | 9.07 | 7.93 | 8.03 | 8.84 |
| <ne> (1e20) | 1.51 | 1.16 | 1.64 | 1.56 |
| fG | 0.948 | 0.612 | 0.964 | 0.978 |
| <Te> | 11.0 | 18.1 | 9.69 | 10.1 |
| Ti/Te | 1.07 | 1.24 | 1.04 | 1.06 |
| Zeff | 2.72 | 4.58 | 2.31 | 2.43 |
| P_ECCD + P_EBW (MW) | 150 + 0 | 160 + 0 | 9.0 + 120 | 6.3 + 48.2 |
| P_rad (MW) | 343 | 321 | 297 | 252 |
| P_fus (GW) | 1.68 | 1.51 | 1.56 | 1.62 |
| Qsci | 11.1 | 9.22 | 12.0 | 29.1 |
| H98*, radiation corrected | 1.35 | 1.62 | 1.19 | 1.36 |
| H98(y,2), uncorrected | 1.15 | 1.43 | 1.03 | 1.18 |
| τE (s) | 1.24 | 1.67 | 1.30 | 1.53 |
| β_N | 4.50 | 5.10 | 3.93 | 4.30 |
| Bootstrap fraction | 0.895 | 0.811 | 0.812 | 0.897 |
| P_sep/Rgeo (MW/m) | 39.0 | 40.1 | 39.9 | 34.9 |
| P_sep (MW), derived | 140 | 144 | 144 | 126 |

- Fuel: D-T (equal D and T at the separatrix) [STEP1].
- Codes: JETTO (1.5-D, transport rescaled to hit targets: the paper calls this assumption integration, not prediction), PROCESS, FIESTA/ESCO, SOLPS-ITER, MARS, Europed, SANCO. IPB98(y,2) is used to judge the confinement assumed, not to predict it [STEP1].

**SPP-2** (R 4.3 m). The team reports that SPP-1's 1.5 m inner build made shielding the TF coils very hard, and moved to explore [STEP3]: Rgeo 4.3 m, A 1.8 (a ≈ 2.4 m, derived), Bgeo 3.0 T, Ip ≈ 21 MA, P_aux ≈ 150 MW, P_fus 1.5 to 1.8 GW at fG ≈ 1, Zeff 3.3 (≈ 1.4 in runs without argon seeding in the model), Ti < Te in the core. A variant with current drive mostly by electron Bernstein waves (EB-HQ) runs at fG 1.4 with Qfus about 30. A low-radiation variant gives ≈ 1.3 GW at P_sep/R ≈ 47 MW/m. It is an exploration, not a frozen design point.

## Suggested acceptance checks

Decided: R1 compares against **SPARC V2 full-field H-mode, ARC V3A and ITER 500 MW**, which all use IPB98(y,2) with H ≤ 1, so a 0-D POPCON can reproduce them from the tables above.

Decided: **ARC V0 is a secondary check.** Run it with its H98 = 1.8 or with the inductive H98 = 1 variant; a 0-D run at H = 1 and 7.8 MA should not be expected to reach 525 MW.

Decided: **STEP is not a 0-D target.** Its confinement is assumed, above IPB98(y,2), and its profiles come from a 1.5-D code.

Decided: the ARC design tracked here is V3A (2026), with V0 (2015) kept because the ladder's "published ARC design points" may mean it.

## Sources

- [SPARC] Creely et al., "Overview of the SPARC tokamak", J. Plasma Phys. 86, 865860502 (2020). https://doi.org/10.1017/S0022377820001257
- [ARC1] Sorbom et al., "ARC: a compact, high-field, fusion nuclear science facility and demonstration power plant with demountable magnets", Fusion Eng. Des. (2015). https://arxiv.org/abs/1409.3540
- [ARC2] Kuang et al., "Conceptual design study for heat exhaust management in the ARC fusion pilot plant" (2018). https://arxiv.org/abs/1809.10555
- [ARC3] Hillesheim et al., "Overview of the physics basis for the ARC fusion power plant", J. Plasma Phys. 92, E69 (2026). https://doi.org/10.1017/S0022377826101706
- [ITER] ITER Technical Basis, ITER EDA Documentation Series No. 24, IAEA, Vienna (2002). https://www.osti.gov/etdeweb/servlets/purl/20238294
- [STEP1] Tholerus et al., "Flat-top plasma operational space of the STEP power plant". https://arxiv.org/abs/2403.09460
- [STEP2] Meyer and the STEP Team, "Plasma burn: mind the gap", preprint UKAEA-STEP-PR(24)04. https://scientific-publications.ukaea.uk/wp-content/uploads/UKAEA-STEP-PR2404.PDF
- [STEP3] Meyer et al., IAEA FEC 2025, IAEA-CN-316/2940. https://conferences.iaea.org/event/392/papers/35746/files/13475-Meyer_IAEA_FEC25_paper_v2.pdf

ITER's 2002 technical basis is the design that the Q = 10 figure comes from. ITER has revised its schedule and first-wall material since; those revisions were not opened for this file.
