# c5-catdd-classical-beta1: a β ≈ 1 catalyzed-D-D column in a bench HTS solenoid, scored on the transport it needs

**Label: fails.** Q_eng **0.284** nominal (range 0.146 to 0.661), Q_sci **4.76e-4** nominal (2.51e-6 to 2.59).
Fuel: catalyzed D-D (the T and He-3 the D-D reactions make are burned in place; no outside He-3). Size: plasma
column 0.21 m across and 1.0 m long; with a 0.2 to 0.3 m neutron shield the HTS solenoid bore is 0.70 to 0.90 m
across and the machine is about 1.9 m long. The D-T row is a physics reference only.

Run: `.envs/sys/bin/python research/invent/c5-catdd-classical-beta1/model.py` (under 1 s).

## Mechanism

Two facts point the same way. First, with **classical** cross-field ion heat transport, χ⊥ = 2ρ_i²/τ_i, and
pressure balance at β ≈ 1, the energy confinement of a closed-field plasma gives n·τ_E ∝ (B_int r_s)² √T, with no
dependence on density (both ρ_i² and 1/τ_i scale as 1/B² and n). A column with B_int·r_s ≈ 1 T m therefore
reaches n·τ_E ≈ 1e21 m⁻³ s whatever its size, which is about what catalyzed D-D needs. Second, at β ≈ 1 the fusion
power density is (B²/2μ0)² times ⟨σv⟩/T², about 1000× a β = 3 % tokamak at the same field, so a 35-litre column
in a 15 to 20 T HTS solenoid makes megawatts. Catalyzed D-D burns the 1 MeV T and 0.8 MeV He-3 in place. At full
burn that is 21.6 MeV per D-D reaction, not 3.65, and 38 % of it is in neutrons. The obvious host is an FRC
(closed field, β ≈ 1, steady-state sustainment with a rotating magnetic field, RMF), so the model takes the FRC
geometry and asks what transport multiplier f_anom = χ / χ_classical a bench device would need.

Nobody has written this up as a bench concept because measured FRCs sit near the Slough empirical scaling, which at
these parameters is **452×** worse than classical. The model computes the full plant at the Slough value, at
Bohm and at classical, and finds the f_anom at which Q_eng = 1.

## Physics chain, nominal point (15 T, T = 50 keV, Slough transport)

1. **Equilibrium.** x_s = r_s/r_w = 0.7 and ⟨β⟩ = 1 − x_s²/2 = **0.755** (rigid rotor). Pressure balance with
   T_e = T_i = 50 keV gives n = **4.22e21 m⁻³**. The volume is π r_s² L = **34.6 L** with r_s = 0.105 m. The mean
   internal field is B√(1−β) = **7.42 T**, so B_int r_s = **0.78 T m**.
2. **Classical confinement.** χ_classical = **9.634e-3 m²/s**, τ_classical = r_s²/(5.8 χ) = **0.1973 s**, n τ =
   **8.32e20**. The B scan at f_anom = 1 gives 9.25e19 / 3.70e20 / 8.32e20 / 1.48e21 at B_ext 5 / 10 / 15 / 20 T.
3. **The transport actually measured in FRCs.** The Slough scaling gives τ = **4.362e-4 s**, so
   f_anom = **452** and n τ = **1.84e18**.
4. **Burn.** At τ = 0.44 ms the T burn fraction is **0.002** and the He-3 burn fraction 0.000, so E per D-D
   reaction is **3.66 MeV** and the neutron share **0.337**. Catalysis needs τ_p ≳ 1/(n⟨σv⟩_DT), about 0.3 s at
   these densities, which is classical confinement.
5. **Power.** P_fus is **3.831 MW** (1.11e8 W/m³). The charged power deposited (f_dep 0.5) is **1.269 MW**. The losses
   are transport **8.05 GW**, bremsstrahlung **2.938 MW** and synchrotron **0.150 MW**.
6. **Heating.** The heating needed is **8.052 GW**. The RMF ohmic drive (f_anom × Spitzer dissipation of the
   diamagnetic current) is **28.8 MW**, so P_abs = **8.052 GW** and **Q_sci = 4.758e-4**.
7. **Coil.** Neutrons through a 0.2 m shield (one decade per 0.17 m) put q20 = **20.9 kW** into the 20 K winding,
   which costs **1251 kW** of cryocooler power at 60 W/W. The fast fluence on the HTS reaches 3e18 n/cm² in **0.0096
   full-power years** (3.5 days).
8. **Ledger.** Gross is 4.635 GW (4.025 GW of it direct conversion of the transport loss) and recirculating is
   16.32 GW, so **Q_eng = 0.284**. The 0.28 is the converter and thermal cycle handing back part of the 8 GW of
   heating, not fusion: the scan over f_anom from 1000 to 0.3 holds Q_eng at 0.26 to 0.28.

## Ledger at the three points

| Point | B_ext, shield, T | f_anom | n τ (m⁻³ s) | P_fus | P_abs | Q_sci | Gross / recirc | Q_eng | Dominant load |
|---|---|---|---|---|---|---|---|---|---|
| pessimistic | 12 T, 0.15 m, 50 keV | 5.46e4 (Bohm) | 9.75e15 | 1.250 MW | 4.976e11 W | 2.512e-6 | 184.4 GW / 1262.7 GW | **0.146** | heating 1244 GW |
| nominal | 15 T, 0.20 m, 50 keV | 452 (Slough) | 1.84e18 | 3.831 MW | 8.052e9 W | 4.758e-4 | 4.635 GW / 16.32 GW | **0.284** | heating 16.10 GW |
| optimistic | 20 T, 0.30 m, 110 keV | 1 (classical) | 2.19e21 | 21.07 MW | 8.131e6 W | **2.592** | 11.01 MW / 16.66 MW | **0.661** | heating 13.55 MW, cryo 1.67 MW |
| D-T reference (nominal machine) | 15 T, 0.20 m, 50 keV | 452 | 1.84e18 | 375.6 MW | 8.015e9 W | 4.69e-2 | 4.686 GW / 16.56 GW | 0.283 | heating; cryo 288 MW |

The optimistic point is the most favourable column the model allows at the classical floor. It has a 20 T solenoid
with a 0.9 m bore (192 MJ of stored field energy), T = 110 keV (the best temperature at f_anom = 1), f_dep 0.7, an
RMF wall-plug efficiency of 0.6, η_dc 0.6 and η_th 0.22. At 2.19e21 m⁻³ s it burns 64 % of the tritium and 29 % of the
He-3 (11.98 MeV per D-D reaction, neutron share 0.480). Its recirculating load is 13.55 MW of heating (8.13 MW
absorbed / 0.6), 1.67 MW of cryocoolers, 1.02 MW of the ledger's cooling and BOP, 0.23 MW of coolant pumps,
0.16 MW of fuel cycle and 20 kW of bench BOP. Against that it has 5.82 MW of direct electricity and 5.19 MW of
thermal electricity. Q_eng = **0.661**.

## The number that decides it: f_anom

| f_anom (optimistic machine, best T) | Best T (keV) | n τ | Q_sci | Q_eng | P_fus (MW) | Cryo (MW) |
|---|---|---|---|---|---|---|
| 3 | 100 | 6.98e20 | 0.444 | 0.445 | 15.2 | 1.22 |
| 1 (classical) | 110 | 2.19e21 | 2.59 | 0.661 | 21.1 | 1.67 |
| 0.5 | 105 | 4.29e21 | 21.5 | 1.524 | 26.7 | 2.04 |
| 0.3 | 70 | 5.84e21 | 1847 | 2.113 | 37.9 | 3.06 |
| 0.1 | 135 | 2.43e22 | 1.11e4 | 1.834 | 28.3 | 1.88 |

The model prints: "optimistic machine reaches Q_eng = 1 only for f_anom ≤ **0.65**". That is χ below the
Braginskii classical value. Classical collisional transport is a floor for a magnetized Maxwellian plasma: it is
the step size ρ_i and step rate 1/τ_i of Coulomb collisions, and turbulence only adds to it. So the bar needs
transport better than collisions allow, on a machine whose best measured relatives are 452× worse than collisions.
On the nominal machine, Q_eng stays at 0.26 to 0.28 for any f_anom from 1000 to 0.3 and never reaches 1.

Two things keep Q_eng low even at ignition-level Q_sci:

- **Low conversion of the losses.** Q_eng ≈ η_mix (1 + Q_sci) η_heat, where η_mix is about 0.3 to 0.4 (half the
  power goes to a 0.6 converter, half to a 0.22 cycle). Q_eng = 1 therefore needs Q_sci of about 6 to 10.
- **Coil cryogenics against the shield.** At f_anom 0.1 the shield scan gives:

  | Shield (m) | Cryo (MW) | Q_eng | HTS life (fpy) |
  |---|---|---|---|
  | 0.20 | 8.88 | 0.731 | 0.0029 |
  | 0.30 | 2.30 | 1.833 | 0.015 |
  | 0.45 | 0.31 | 3.364 | 0.15 |
  | 0.60 | 0.05 | 3.778 | 1.4 |

  Even the 0.6 m shield wears out the winding in 1.4 full-power years. That shield makes the solenoid bore 1.5 m.

Without catalysis (T and He-3 removed), the nominal machine at classical transport gives Q_sci 0.1945 and Q_eng
0.2687, against 0.4252 and 0.2692 with catalysis. Catalysis only pays once n τ > 1e21.

## Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| D-D, D-T, D-He3 reactivity | Bosch-Hale | common/physics.py (Bosch & Hale, NF 32 (1992) 611) | [measured] |
| Catalyzed burn fraction | f = 1/(1 + 1/(n⟨σv⟩τ_p)), τ_p = τ_E | standard product-burn estimate; product slowing-down time neglected [invented] | [invented] |
| Bremsstrahlung | Rider form, Z_eff 1 | common/physics.py (Rider 1995 thesis / Phys. Plasmas 2, 1873) | [measured] |
| Synchrotron | Albajar, column mapped to a torus R = L/2π, wall reflectivity 0.8 | Albajar et al., NF 41 (2001) 665 (UNVERIFIED citation detail) | [extrapolated] (torus fit applied to a column) |
| ⟨β⟩ | 1 − x_s²/2 = 0.755 | rigid-rotor FRC equilibrium, as in research/novel/r2/frc-pulsed (Slough eq. 1) | [measured] for FRCs |
| x_s | 0.7 | FRC experiments, r2 frc-pulsed | [measured] |
| χ_classical | 2ρ_i²/τ_i | Braginskii, Rev. Plasma Phys. 1 (1965) 205 (UNVERIFIED); τ_i from the NRL Plasma Formulary, lnΛ 20 | [measured] law |
| τ_E | r_s²/(5.8 χ) | flat-source cylinder diffusion, lowest Bessel mode j0,1² = 5.78 | [extrapolated] |
| FRC confinement | 3.2e-15 (L/2r_s)^0.5 x_s^0.8 r_s^2.1 n^0.6 s | Slough scaling, OSTI 1038663 eq. 3, as used in research/novel/r2/frc-pulsed | [extrapolated] to n ~ 4e21, r_s 0.1 m |
| Bohm | D = T/(16B) | NRL Plasma Formulary | [measured] law |
| f_anom | Bohm / Slough (452) / 1 | above | pess and nom [extrapolated], opt [invented] (classical never measured in an FRC) |
| B_ext | 12 / 15 / 20 T | REBCO solenoids at 15 to 20 T exist in small bores (NHMFL 32 T all-SC, bore 34 mm, UNVERIFIED); 0.7 to 0.9 m bore at 15 to 20 T is beyond any built magnet | [extrapolated] |
| T (T_e = T_i) | 50 / 50 / 110 keV | chosen; equal temperatures assumed | [invented] |
| f_dep (charged products kept) | 0.3 / 0.5 / 0.7 | 3 MeV p gyroradius 2.5 cm in 9.9 T vs r_s 10.5 cm; orbits near the field null are not adiabatic | [invented] |
| RMF drive power | f_anom × Spitzer ohmic loss of the diamagnetic current in a layer r_s/2 thick | Spitzer η⊥ (NRL); layer model [invented] | [invented] |
| η_RMF (wall plug to plasma) | 0.4 / 0.5 / 0.6 | solid-state RF at 0.1 to 1 MHz, about 0.7 to 0.8 supply times coupling (UNVERIFIED) | [invented] |
| η_dc (direct conversion of transport loss leaving along open lines) | 0.3 / 0.5 / 0.6 | Moir & Barr, NF 13 (1973) 35 (UNVERIFIED) | [extrapolated] |
| η_th | 0.10 / 0.15 / 0.22 | ORC or small steam at 1 to 20 MW_th: Quoilin et al., RSER 22 (2013) 168 (UNVERIFIED) | [extrapolated] |
| Shield attenuation | one decade per 0.17 m (W / B4C / steel) | about 1e-6 over about 1 m of ITER inboard blanket and vacuum vessel, ITER Physics Basis NF 39 (1999) 2175 (UNVERIFIED) | [extrapolated] |
| Neutron power reaching the winding × deposited share | 0.8 × 0.3 | geometry and deposition | [invented] |
| q20 static | 300 / 200 / 150 W | current leads and radiation for a 1 to 2 m HTS solenoid | [invented] |
| Cryocooler | 100 / 60 / 40 W per W at 20 K | Cryomech AL-series data sheets (UNVERIFIED) | [measured] for small units |
| HTS fluence limit | 3e18 n/cm² (E > 0.1 MeV) | Fischer et al., SuST 31 (2018) 044006 (UNVERIFIED) | [measured] |
| Bench BOP (kW) | turbo + cryopumps 3, chiller 8, controls 1.5, D2 0.3, T/He-3 recovery 5, HTS supplies idle 2 | vendor-class figures for small vacuum and chiller units | [invented] |
| Ledger site fractions | f_pump × P_wall, 0.0435 × P_wall, 0.0076 × P_fus | common/ledger.py | as in the kit |

## Sensitivity

- **f_anom (the decisive input).** The optimistic machine crosses Q_eng = 1 at f_anom = 0.65 and is at 0.661 at
  f_anom = 1, so no f_anom ≥ 1 reaches the bar. The nominal machine never reaches it.
- **Shield thickness.** Even at f_anom 0.1, dropping the shield from 0.30 to 0.20 m takes Q_eng from 1.833 to 0.731.
  The machine passes the bar only with a shield that makes it larger than 1 m.
- **T_e = T_i.** If T_e < T_i (as in a hot-ion FRC), brems and synchrotron fall. But in that case electron transport
  and the energy the ions pass to the electrons would need their own model; this one does not credit it.
- **Pessimistic transport (Bohm):** heating of 498 GW, so the column is not a sustained plasma at all.

## Decisive uncertainty

Whether a bench FRC at n ≈ 4e21 m⁻³ and 50 to 100 keV could ever show ion heat transport near the classical value:
the Slough-level f_anom of 452 would have to fall by a factor of 450 or more. Even then the result fails, so the
decisive fact is not open: classical transport (f_anom = 1) is the collisional floor, and it gives 0.661.

## Cheapest experiment

None is needed to rule the concept out. The classical-floor run already fails. The experiment that would test the
transport premise is a measurement of the ion thermal diffusivity against Braginskii in an existing RMF-sustained
FRC (the PFRC-2 class at Princeton PPPL, or the C-2W data at TAE). It would use charge-exchange or neutral-beam
ion-temperature profiles and a power balance over many τ_E, at roughly 0.2 to 1 M$ of diagnostic time on a
machine that already exists. A measured χ_i/χ_classical below about 10 in any FRC would be news. Below 0.65 would
contradict collisional transport.

## Physics-law check

- **Energy.** Every power the concept creates is in the ledger: RMF drive, cryocoolers from neutron heating, coolant
  pumps, T and He-3 recovery, converter loss and the thermal-cycle loss.
- **Second law.** The direct converter acts on a directed exhaust stream along open field lines, not on a thermal
  plasma, at η_dc ≤ 0.6.
- **Classical floor.** No mechanism here claims transport below collisions. The model reports f_anom < 1 as the
  requirement, which is the reason for the **fails** label.

## Not a bench device even if it worked

A 20 T solenoid with a 0.9 m bore stores 192 MJ, costs on the order of tens of M$ in REBCO, and the plasma would
emit about 21 MW of fusion power with about 1e19 neutrons/s. That is a licensed nuclear facility, not something
an individual builds.
