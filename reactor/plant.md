# R4 plant energy ledger and cost model

**Status: reviewed.** An independent Opus agent that did not build the model checked the numbers against the sources. It raised 13 findings; each is listed under Review at the end with what was done about it.

`plant.py` turns a tokamak operating point into three numbers that R2's design scan can rank on: **cycle-averaged net electric power, Q_eng and cost of electricity (COE)**. It covers both steady-state and pulsed operation. Every input carries a tag and a source: [M] measured on a built system, [E] extrapolated from a design study or a measured system, [A] an assumption with its reason. The full table is at the end of this file.

```
from plant import OperatingPoint, Assumptions, CostAssumptions, evaluate, r2_corner
op = OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2,
                    t_flat=1800, t_dwell=300, t_ramp_up=60, t_ramp_down=60)   # t_flat=None: steady state
r = evaluate(op)                       # optional: Assumptions(...), CostAssumptions(...)
r["P_net"], r["Q_eng"], r["COE"]       # MWe cycle average, -, $/MWh; r["breakdown"], r["cost"] hold the detail
nominal, adverse = r2_corner(op, P_fus_adverse=..., P_heat_adverse=...)   # R2's engineering corner
```

```
cd reactor
../.envs/sys/bin/python plant.py                  # this file's tables
../.envs/sys/bin/python plant.py --assumptions    # assumption table
../.envs/sys/bin/python plant.py --P_fus 700 --P_heat 35 --t_flat 1800 --t_dwell 300 --dwell_mode grid
../.envs/sys/bin/python -m unittest test_plant    # 33 tests
```

## Result in one paragraph

Taken over the loads the paper counts (heating, magnet cooling and coil supplies), ARC 2015's published power flow is reproduced within 1% on every quantity. ARC 2026's physics side (thermal power, gross electric and net electric) comes within 10%. ARC 2026's recirculating power does **not** match: the ledger finds 135 MWe against the paper's unitemised ~100 MWe, so Q_eng comes out at 3.7 against 5. The gap is in the site and cooling loads, which are scaled from EU-DEMO's itemised list. The ledger keeps those loads rather than tuning them away, so "two designs within tolerance" is met in full for ARC 2015 and only on the physics side for ARC 2026. Counting every load the plant needs (FLiBe pumps, tritium plant, site, cooling water) moves ARC 2015 from the paper's Q_eng 3.0 to **1.97**. On ARC V0's geometry the ledger gives **Q_eng 2.41 at the nominal point, which fails R2's ≥ 3 gate, and 0.89 at the adverse corner, which fails > 1**. R2 has to find more fusion power per MW of heating, or less site load, than ARC V0 offers. COE is $255 to 413/MWh first-of-a-kind on the default (lean) cost basis (ARC 2026 to ARC 2015). Pricing every machined part the way ARC itself did makes overnight cost 4 to 5 times higher (4.0× for ARC 2015, 5.2× for ARC 2026), and that spread is the largest single uncertainty in the cost.

## What the ledger counts

- **Thermal side.** P_th = M_n·F_n·P_fus + (1−F_n)·P_fus + P_heat + pump heat, with F_n = 14.07/17.59. Blanket multiplication M_n applies to neutron power only. Gross electric is η_th·P_th.
- **Pulses.** A cycle is ramp-up + flat-top + ramp-down + dwell. Fusion and heating count over the flat-top plus half of each ramp. Two dwell modes are available:
  - `storage` (default, EU-DEMO's approach [MINUCCI]): a thermal store carries the turbine through the dwell at η_store 0.95.
  - `grid`: the turbine follows the burn and the grid covers the dwell.

  Q_eng = E_gross/E_recirc and P_net = (E_gross − E_recirc)/t_cycle, both over the whole cycle.
- **Recirculating loads** (rows of the power-flow table):
  - Heating and current drive at wall-plug efficiency, by system.
  - Cryoplant: 20 K coil heat (neutron heating, joints, radiation and AC loss per pulse) at a Carnot fraction of 0.20, plus the 80 K shield loop. Heat loads scale with R0² from ARC's Table 4, and the plant is sized for peak load.
  - FLiBe pumping.
  - CS/PF recharge over the dwell.
  - Tritium plant, fuelling and vacuum, per MW of fusion [MINUCCI].
  - Magnet supplies (ARC's 2 MW AUX load).
  - Buildings, site and control: EU-DEMO's figures scaled by (R0/8.94)².
  - Cooling water, air and BOP: per MW of thermal power, from EU-DEMO.
- **Cost.** FECONs code-of-accounts (CAS) layout using PyFECONs coefficients (commit be2d6ef) or ARC's own figures, in 2024 dollars (CPI 1.325 from 2014).
  - Fusion-island quantities come from the geometry. The TF coil uses a model with an elliptical bore: stored energy, ampere-turns and conductor length.
  - Interest during construction (IDC) assumes even spend.
  - COE = (CRF·total capital + O&M + replacements)/(8760·CF·P_net).
  - Learning gives the COE of the 10th unit at 2, 5 and 8% per doubling [LEARN].
  - The default basis is `lean`: PyFECONs material × manufacturing factor. The other basis, `fabricated`, prices every machined part at ARC's 1.06 M$/t (2014); it is reported as a sensitivity.

## Validation

Each design gets its published plasma and thermal inputs: P_fus, heating, M_n (backed out from the paper's thermal power) and η_th. The loads are the model's own estimates. Tolerances:
- ±5% on thermal and gross electric, which test the physics side;
- ±10% on net electric;
- ±20% on recirculating power and Q_eng, since loads are estimates and Q_eng is a ratio of two uncertain numbers.

ARC 2015 counts only heating, magnet cooling and coil supplies (Tables 2 and 4), and the paper gives no FLiBe pump power. The comparison is therefore taken over those three ledger rows with f_pump = 0. ARC 2026 gives 1180 MW time-averaged thermal, which equals 1260 × 900/960, so the 60 s between flat-tops carry no heat. It is run in `grid` mode with no ramps.


| Design | Quantity | Published | Model | Error | Tolerance | Pass |
|---|---|---|---|---|---|---|
| ARC 2015 (paper's load scope) | P_th_burn | 708 | 708 | -0.0% | ±5% | yes |
| ARC 2015 (paper's load scope) | P_gross | 283 | 283.2 | +0.1% | ±5% | yes |
| ARC 2015 (paper's load scope) | P_recirc | 93 | 93.84 | +0.9% | ±20% | yes |
| ARC 2015 (paper's load scope) | P_net | 190 | 189.4 | -0.3% | ±10% | yes |
| ARC 2015 (paper's load scope) | Q_eng | 3 | 3.018 | +0.6% | ±20% | yes |
| ARC 2026 | P_th_burn | 1260 | 1254 | -0.4% | ±5% | yes |
| ARC 2026 | P_th_avg | 1180 | 1187 | +0.6% | ±5% | yes |
| ARC 2026 | P_gross | 500 | 498.7 | -0.3% | ±5% | yes |
| ARC 2026 | P_recirc | 100 | 135.4 | +35.4% | ±20% | NO |
| ARC 2026 | P_net | 400 | 363.3 | -9.2% | ±10% | yes |
| ARC 2026 | Q_eng | 5 | 3.683 | -26.3% | ±20% | NO |

The ARC 2026 failure is deliberate and tested. `test_arc2026_physics_side_within_tolerance` asserts that exactly P_recirc and Q_eng fail, so the test flags it if the gap ever closes or widens. Of the 135 MWe the ledger finds:
- 55 MWe is EU-DEMO's cooling water, chilled water, compressed air and BOP per MW thermal;
- 19 MWe is buildings and site.

ARC 2026 does not itemise its ~100 MWe, so it can't be said which side is wrong. Until a compact-plant load list is published, the lab's position is to keep the heavier, itemised DEMO basis: it is the conservative side for an engineering gate.

## Power flow (cycle averages, full ledger)

Columns:
- **ARC 2015 and ARC 2026:** the validation inputs, with every load counted. ARC 2015 here includes FLiBe pumping at the default 1%.
- **Astra default, adverse and target:** Astra's screening cases (research/reviews/astra-concept-2026-12-14.md, calculation 1) on ARC V0 geometry, with Astra's hand-set heating efficiency (0.50 / 0.40 / 0.50) and cryoplant (10 / 20 / 10 MWe).


| Quantity | ARC 2015 | ARC 2026 | Astra default | Astra adverse | Astra target |
|---|---|---|---|---|---|
| Fusion power, flat-top (MW) | 525.0 | 1133.0 | 525.0 | 525.0 | 700.0 |
| Heating absorbed (MW) | 38.6 | 21.5 | 38.6 | 105.0 | 35.0 |
| Q plasma | 13.6 | 52.7 | 13.6 | 5.00 | 20.0 |
| Duty (burn-equivalent / cycle) | 1.00 | 0.94 | 1.00 | 1.00 | 1.00 |
| Thermal, flat-top (MW) | 708.0 | 1254.5 | 647.6 | 714.0 | 847.0 |
| Thermal, cycle average (MW) | 714.4 | 1187.4 | 653.4 | 720.4 | 854.6 |
| Gross electric, cycle average (MWe) | 285.7 | 498.7 | 261.4 | 288.2 | 341.8 |
|   heating and current drive (MWe) | 88.6 | 28.8 | 77.2 | 262.5 | 70.0 |
|   cryoplant (MWe) | 3.24 | 6.61 | 10.0 | 20.0 | 10.0 |
|   coolant pumps (MWe) | 7.08 | 12.5 | 6.48 | 7.14 | 8.47 |
|   CS/PF recharge (MWe) | 0.00 | 3.42 | 0.00 | 0.00 | 0.00 |
|   tritium, fuelling, vacuum (MWe) | 3.99 | 8.61 | 3.99 | 3.99 | 5.32 |
|   magnet supplies (MWe) | 2.00 | 2.00 | 2.00 | 2.00 | 2.00 |
|   buildings, site, control (MWe) | 9.62 | 18.9 | 9.62 | 9.62 | 9.62 |
|   cooling water, air, BOP (MWe) | 30.8 | 54.6 | 28.2 | 31.1 | 36.8 |
| Recirculating, cycle average (MWe) | 145.3 | 135.4 | 137.5 | 336.3 | 142.3 |
| **Net electric, cycle average (MWe)** | 140.4 | 363.3 | 123.9 | -48.1 | 199.6 |
| **Q_eng, cycle average** | 1.97 | 3.68 | 1.90 | 0.86 | 2.40 |
| Net during dwell (MWe, negative = import) | - | -158.0 | - | - | - |

## Astra's adverse case and the screening model

Astra's screening model counted heating, cryo and a lumped auxiliary load. The full ledger adds FLiBe pumping, the tritium plant, site and cooling loads, and lands 26 to 31 MWe lower on every case. **Astra's adverse case** has 525 MW fusion, 105 MW heating at 40% wall-plug and 20 MWe cryo. It goes from −21 MWe to **−48 MWe net, Q_eng 0.86**: the plant imports power. Heating alone takes 263 MWe of the 288 MWe gross. That one case shows how much rides on heating power and wall-plug efficiency.


| Case | Astra P_net | Ledger P_net | Astra Q_eng | Ledger Q_eng |
|---|---|---|---|---|
| Astra default | 149.9 | 123.9 | 2.30 | 1.90 |
| Astra adverse | -21.0 | -48.1 | 0.93 | 0.86 |
| Astra target | 230.4 | 199.6 | 2.99 | 2.40 |

## R2 gate on ARC V0 geometry

R2's rule is that a design survives only with Q_eng ≥ 3 at its nominal point and Q_eng > 1 at the adverse corner. The adverse corner is heating wall-plug 40% and cryoplant ×2 on this side, plus R2's own plasma-side corner. Here it is run on ARC V0 geometry with the ledger's default assumptions. The plasma side of the corner is taken from Astra's adverse case: 525 MW of fusion with 105 MW of heating.


| Case | P_net (MWe) | Q_eng | Gate |
|---|---|---|---|
| nominal | 152.7 | 2.41 | Q_eng >= 3: FAIL |
| adverse corner | -34.6 | 0.89 | Q_eng > 1: FAIL |
**ARC V0 fails both gates once every load is counted.** The paper's Q_eng of 3.0 covers only heating, magnet cooling and coil supplies. The extra loads are:
- FLiBe pumping, 6.5 MWe;
- tritium plant, 4.0 MWe;
- site, 9.6 MWe;
- cooling water and BOP, 28.2 MWe.

Two defaults also differ from ARC's own figures. Blanket multiplication is 1.2 against ARC's 1.34, which alone costs 21 MWe (Q_eng 2.55 → 2.41). Heating is taken at 70% wall-plug efficiency, 55 MWe against ARC's 88.6 MWe, which pushes the other way. With all of this the nominal point falls to 2.4 (108.6 MWe recirculating, 261.4 MWe gross). To clear 3 at the same recirculating power an R2 candidate needs about 25% more gross electric (326 MWe), which is about 40% more net, or less heating power. `r2_corner()` gives each candidate the same treatment.

## Pulsed operation

This example is an ARC-sized machine (R0 3.3 m, B0 9.2 T) at 700 MW: 1800 s flat-top, 60 s ramps and a 300 s dwell. The CS/PF swing is 0.03 GJ per m³ of R0³ (a LAB assumption: EU-DEMO's coils swing about 0.006 [GAIO], and a compact, high-field CS needs margin), recharged at 90% supply efficiency.


| Quantity | dwell on storage | dwell on grid |
|---|---|---|
| Fusion power, flat-top (MW) | 700.0 | 700.0 |
| Heating absorbed (MW) | 35.0 | 35.0 |
| Q plasma | 20.0 | 20.0 |
| Duty (burn-equivalent / cycle) | 0.84 | 0.84 |
| Thermal, flat-top (MW) | 847.0 | 847.0 |
| Thermal, cycle average (MW) | 718.2 | 718.2 |
| Gross electric, cycle average (MWe) | 285.3 | 287.3 |
|   heating and current drive (MWe) | 43.2 | 43.2 |
|   cryoplant (MWe) | 3.59 | 3.59 |
|   coolant pumps (MWe) | 8.47 | 8.47 |
|   CS/PF recharge (MWe) | 0.54 | 0.54 |
|   tritium, fuelling, vacuum (MWe) | 5.32 | 5.32 |
|   magnet supplies (MWe) | 2.00 | 2.00 |
|   buildings, site, control (MWe) | 9.62 | 9.62 |
|   cooling water, air, BOP (MWe) | 36.8 | 36.8 |
| Recirculating, cycle average (MWe) | 109.6 | 109.6 |
| **Net electric, cycle average (MWe)** | 175.6 | 177.7 |
| **Q_eng, cycle average** | 2.60 | 2.62 |
| Net during dwell (MWe, negative = import) | 215.4 | -69.8 |

Duty is 0.84. In storage mode the plant exports +215 MWe through the dwell; in grid mode it imports 70 MWe. Cycle-averaged net is nearly the same either way (175.6 vs 177.7 MWe). Storage costs about 2 MWe: the store loses 5% of the heat it carries through the dwell, and grid mode carries no penalty for the idle turbine. CS recharge is small (0.5 MWe averaged) at this swing. For pulsed R2 candidates, the cost of pulsing is mostly lost burn time (duty), not recharge energy.

## Cost, lean basis (default)

Figures are M$ in 2024 dollars. FOAK = first of a kind. Capital recovery factor 0.09, capacity factor 0.8, O&M $60/kW·yr, vacuum vessel and divertor replaced every full-power year.


| Account (M$ 2024) | ARC 2015 | ARC 2026 | Astra default | Astra adverse | Astra target |
|---|---|---|---|---|---|
| 22.01.01 vacuum vessel and first wall | 12 | 17 | 12 | 12 | 12 |
| 22.01.01 blanket tank | 13 | 19 | 13 | 13 | 13 |
| 22.01.02 shield | 13 | 19 | 13 | 13 | 13 |
| 22.01.03 TF coils | 680 | 1197 | 680 | 680 | 680 |
| 22.01.03 CS and PF coils | 340 | 599 | 340 | 340 | 340 |
| 22.01.04 heating and current drive | 160 | 89 | 160 | 436 | 145 |
| 22.01.06 cryostat and vacuum pumping | 50 | 98 | 50 | 50 | 50 |
| 22.01.07 power supplies | 241 | 572 | 241 | 241 | 320 |
| 22.01.08 divertor | 15 | 21 | 15 | 15 | 15 |
| 22.01.11 installation | 93 | 107 | 93 | 93 | 93 |
| 22.03 cryoplant | 11 | 22 | 34 | 68 | 34 |
| 22.05 fuel handling | 186 | 186 | 186 | 186 | 186 |
| 22.07 instrumentation and control | 85 | 85 | 85 | 85 | 85 |
| 21 buildings | 204 | 380 | 187 | 206 | 244 |
| 23 turbine plant | 76 | 142 | 70 | 77 | 91 |
| 24 electrical plant | 19 | 35 | 17 | 19 | 23 |
| 25 miscellaneous plant | 13 | 25 | 12 | 13 | 16 |
| 26 heat rejection | 37 | 69 | 34 | 38 | 45 |
| 27 FLiBe inventory | 194 | 311 | 186 | 195 | 213 |
| 29 contingency | 244 | 399 | 243 | 278 | 262 |
| 30 indirect services | 87 | 140 | 82 | 0 | 104 |
| 40 owner's costs | 323 | 527 | 321 | 367 | 346 |
| 50 supplementary | 412 | 494 | 406 | 377 | 432 |
| **Overnight cost (M$)** | 3509 | 5554 | 3479 | 3802 | 3762 |
| Interest during construction (M$) | 675 | 1068 | 669 | 731 | 723 |
| Overnight $/kWe net | 24991 | 15289 | 28077 | inf | 18849 |
| **COE, first of a kind ($/MWh)** | 413 | 255 | 463 | inf | 312 |
| COE, unit 10 at 2% learning ($/MWh) | 388 | 240 | 435 | inf | 294 |
| COE, unit 10 at 5% learning ($/MWh) | 353 | 218 | 396 | inf | 267 |
| COE, unit 10 at 8% learning ($/MWh) | 320 | 198 | 359 | inf | 243 |

Notes:
- **Accounts tied to fusion power or heating** use the PyFECONs rules:
  - power supplies: 269.6 kIUA per 500 MW fusion at 1.55224 EUR per kIUA, learning credit 0.5, converted to dollars by dividing by 0.920015 EUR/USD, giving 0.455 M$/MW; plus $1/W of coil-supply rating. PyFECONs' `conversions.py` multiplies by 0.920015, which converts the wrong way and understates the account by 15%; this model divides.
  - H&CD at 4.15 M$/MW absorbed.
- **Accounts 30, 40 and 50** follow PyFECONs' own rules: indirect services 0.10 × construction years × √(150·P_net); owner's costs 12% of CAS20 (LSA level 2); supplementary 1.1 × (309 M$ fixed for shipping, taxes, insurance and decommissioning + 10% of accounts 23–27 for spares + 34 M$ per 150 MWe of initial fuel). For ARC 2015 they total 822 M$, 0.31 of CAS20, more than any single account (the largest is the TF coils, 680 M$).
- **Divertor** follows ARC's own estimate (s.6.3): 2 cm of tungsten over 20% of the first-wall area, about 16.5 t for ARC 2015 against the 17.2 t implied by ARC's $500k of tungsten (s.6.3) at $29/kg (Table 10). PyFECONs' volume rule gives 181 t, about twice ARC's whole 86 t replaceable vessel, so it is kept only as a sensitivity (`CostAssumptions(divertor="pyfecons")`): it lifts the account to 163 M$ and, through yearly replacement, ARC 2015's COE from 413 to 553 $/MWh.
- **Astra adverse** has no COE because its net power is negative; account 30 is zero there, since PyFECONs' √P_net term has no meaning below zero net.

## Cost sensitivity: ARC's fabricated basis

Coil structure cost is where the lean and fabricated bases split, and that drives the gap in overnight cost (4.0× for ARC 2015, 5.2× for ARC 2026):
- The lean basis prices coils at PyFECONs' conductor × manufacturing factor plus 50% for structure.
- ARC priced every machined part at 1.06 M$/t (2014), an average of FIRE, BPX, PCAST5 and ARIES-RS.

ARC's own Table 11 puts the 4350 t TF structure at $4.6 B (2014), about $6.1 B in 2024. The fabricated basis prices the same structure at 4350 t × 1.06 M$/t × 1.325 = $6.1 B, a like-for-like match; the 6.26 B in the table below also includes the tape. The mass match itself is not independent: k_virial is fitted to ARC's 4350 t. Published design studies support both bases, and this model cannot pick between them. R2 ranks on the lean basis and carries the fabricated basis as an upper bound.


| Design | TF structure (t) | TF coils lean (M$) | TF coils fabricated (M$) | Overnight lean (M$) | Overnight fabricated (M$) | COE lean ($/MWh) | COE fabricated ($/MWh) |
|---|---|---|---|---|---|---|---|
| ARC 2015 | 4350 | 680 | 6261 | 3509 | 14119 | 413 | 1666 |
| ARC 2026 | 9407 | 1197 | 13479 | 5554 | 28676 | 255 | 1283 |

## TF coil check

The TF coil is modelled as a toroidal winding of elliptical cross-section (inboard leg at R0−a−d_in, outboard at R0+a+d_out, half-height κa+d_out) with NI = 2πR0B0/μ0 and stored energy from the 1/R field integrated over that bore. Peak field is at the inboard winding, B0·R0/R1.


| Design | NI (MA-turns) | Conductor (kA.km) | Stored energy (GJ) | Published (GJ) | B at inboard winding (T) |
|---|---|---|---|---|---|
| ARC 2015 | 152 | 3022 | 20.4 | ~18 [ARC1 s.4] | 23.0 |
| ARC 2026 | 263 | 5320 | 44.1 | not given | 20.3 |

ARC 2015 comes within 13% of the published stored energy and matches its 23 T peak. ARC 2026 has no published stored energy to compare against.

## Limitations

1. **Site and cooling loads are DEMO-based.** They decide ARC 2026's failed rows and most of the gap between ARC's Q_eng 3 and the ledger's 1.97. A compact plant may need less. This is the first thing to revisit if a compact-plant load list appears.
2. **FLiBe price.** ARC's $154/kg (2014) does not say whether Li-7 enrichment is included. Enriched Li-7 could raise the account several times over.
3. **Structure cost basis.** Lean and fabricated differ by 4 to 5× on overnight cost (see above).
4. **Divertor and replacement.** The divertor follows ARC's 2 cm estimate. PyFECONs' larger rule would add about a third to ARC 2015's COE through yearly replacement, so a divertor life longer than one full-power year matters as much as its size.
5. **Cryoplant cost** applies PyFECONs' per-MW rule to peak cryoplant electric power rather than to cold-end heat.
6. **LAB assumptions without a source** (each has its reason in the table):
   - f_pf (CS+PF = 0.5 × TF cost);
   - c_cryostat_vac;
   - interest 7%;
   - d_shield;
   - the CS swing scaling e_CS;
   - η_ps and η_store;
   - AC loss per pulse;
   - FLiBe pump fraction f_pump 1% (ARC's in-vessel loops need 0.43% [KUANG]; this doubles that, with margin for the heat exchanger and piping).
7. **ARC 2015 validation** uses f_pump = 0, because the paper does not count pumping. The full-ledger column counts it.
8. **0-D plant.** There are no transients, no availability model beyond a fixed capacity factor 0.8, and no tritium-breeding constraint. R3 (neutronics) owns TBR and M_n. This model takes M_n as an input (default 1.2).
9. **Effect on R1 benchmark.** `benchmark.py` uses the old `Plant` interface, which now runs the full ledger with 50% heating wall-plug (the scan uses ICRF at 70%). `benchmark.md` section 3 and `results/benchmark.json` hold the full-ledger values (regenerated 2026-12-14 in the R5 review, `../review/R-review.md` finding 10); `test_benchmark_json_matches_ledger` fails if a ledger change leaves the stored file behind.

## Review

An independent Opus agent that did not build the model checked plant.py, the tests and this file against the sources. Its 13 findings, and two from a second pass over the fixes, with what was done:

| # | Finding | Done |
|---|---|---|
| 1 | Accounts 30–50 were a flat 25% of CAS20, which is not what PyFECONs does | Implemented PyFECONs' CAS30, CAS40 and CAS50 rules; ARC 2015's total of 822 M$ is close to the reviewer's hand range of 800–838 M$ (worked on the earlier CAS20) |
| 2 | The divertor (181 t of tungsten) was about twice ARC's whole replaceable vessel | Default is now ARC's s.6.3 basis (2 cm W over 20% of the wall, 16.5 t vs the 17.2 t implied by $500k of tungsten (s.6.3) at $29/kg (Table 10)); the PyFECONs rule is kept as a sensitivity |
| 3 | Power supplies converted EUR to USD the wrong way (copied from PyFECONs) | Divides by 0.920015 EUR/USD; the upstream conversion bug is noted in the field note |
| 4 | The cited section for ARC 2015's pump power (s.5.4.5) does not say that | Citation removed; the text says the paper gives no FLiBe pump power |
| 5 | FLiBe density should be 1971 kg/m³ (475 t in 241 m³) | Fixed |
| 6 | TF structure stress cited the wrong section | Now s.4.2.3 |
| 7 | The storage-versus-grid prose had the reason backwards | The prose claimed an idle-turbine offset the model does not contain. Rewritten: storage costs about 2 MWe because grid mode carries no idle-turbine penalty |
| 8 | "Largest single line" was wrong for the indirect accounts | Now: the 30–50 group is larger than any single account (TF coils, 680 M$) |
| 9 | The prose said fabricated pricing was 5× lean, which was wrong (4.4× at the time) | Ratios now stated per design: 4.0× ARC 2015, 5.2× ARC 2026 |
| 10 | The fabricated check compared structure plus tape with structure only | Compared like for like (6.11 B vs 6.1 B) and tested; noted that the mass match is fitted, not independent |
| 11 | "Within 1%" needs its load scope in the same sentence, and the cryo and TF energy tolerances were loose | Sentence rewritten; cryo and TF stored-energy tests tightened to 15% (model +12% and +13%) |
| 12 | Several tests checked the model against itself | Replaced with hand values: storage, power supplies, IDC, accounts 30–50, divertor, replacement, structure price |
| 13 | The storage formula charged the store loss on the wrong term | Now P_turb = E_th/(t_c + (1−η)/η·t_dwell), tested by hand at η = 0.8 |
| 14 | (second pass) ARC 2015's full-ledger power-flow and cost columns reused the validation's f_pump = 0, so they showed no coolant pumping | Pumping set to zero only in the scoped validation; full ledger now 7.1 MWe of pumps, Q_eng 1.97, COE 413 $/MWh; tested |
| 15 | (second pass) Wording: largest group of accounts, the divertor citation, the R2 load list, the review table | Fixed as above and in the R2 section |

## Sources

- **ARC1**: Sorbom et al., Fusion Eng. Des. 100 (2015) 378, arXiv:1409.3540 (ARC V0).
- **ARC3**: Hillesheim et al., J. Plasma Phys. 92 (2026) E69, doi:10.1017/S0022377826101706 (ARC 2026).
- **PYFECONS**: PyFECONs costing code, Woodruff Scientific, github.com/Woodruff-Scientific-Ltd/PyFECONS commit be2d6ef (2026-01-20); FECONs framework arXiv:2601.21724.
- **LEARN**: Experience rates for fusion cost, Nature Energy (2026), doi:10.1038/s41560-026-02023-8.
- **ASTRA**: research/reviews/astra-concept-2026-12-14.md, calculation 1 (screening assumptions).
- **MINUCCI**: Minucci et al., Electrical loads and power systems for the DEMO nuclear fusion project, Energies 13 (2020) 2269, doi:10.3390/en13092269 (Table 2, s.5).
- **SICCINIO**: Siccinio et al., Development of a plasma scenario for the EU-DEMO, EUROfusion WPPMI-CPR(18) 19371 (2018 baseline: R0 8.94 m, 2 GW fusion, 500 MWe net, 2 h burn).
- **BARUCCA**: Barucca et al., Pre-conceptual design of EU DEMO balance of plant systems: objectives and challenges (HCPB thermal 2366.2 MW, Table 1).
- **FRANKE**: Franke et al., Heating & current drive efficiencies, TBR and RAMI considerations for DEMO, EUROfusion WPPMI-CP(16) 15725 (SOFT 2016).
- **BOTTURA**: Bottura et al., HTS internally cooled cable for the Muon Collider target solenoid, arXiv:2410.16779 (cryoplant efficiency at 20 K).
- **STROBRIDGE**: Strobridge, Cryogenic refrigerators: an updated survey, NBS Technical Note 655 (1974), doi:10.6028/NBS.TN.655.
- **KUANG**: Kuang et al., Conceptual design study for heat exhaust management in the ARC fusion pilot plant, Fusion Eng. Des. 137 (2018) 221, arXiv:1809.10555.
- **GAIO**: Gaio and the EU DEMO WPPES team, Electrical power management, 8th IAEA DEMO Programme Workshop (2022) (CS/PF stored energy ~4 GJ).
- **CPI**: US BLS CPI-U annual averages: 2014 236.736, 2024 313.689 (ratio 1.325).
- **LAB**: Lab choice for this model; reason given in the field note.

## Assumption table

Output of `plant.py --assumptions`. Tags: M measured, E extrapolated, A assumption.

| Parameter | Value | Tag | Source | Note |
|---|---|---|---|---|
| `M_n` | 1.2 | E | ASTRA | blanket energy multiplication on neutron power; ARC V0 FLiBe implies 1.34 [ARC1], ARC 2026 1.11 [ARC3], EU-DEMO HCPB ~1.18 [BARUCCA] |
| `eta_th` | 0.4 | E | ARC1 | thermal-to-electric efficiency of the power cycle (ARC 2026 uses 0.42 [ARC3]) |
| `eta_wp` | {'ICRF': 0.7, 'ECRH': 0.35, 'LHCD': 0.36, 'NBI': 0.25} | E | ARC1, FRANKE | ICRF 13.6/19 MW and LHCD 25/69.6 MW from ARC V0; ECRH 35 % and NBI 25 % are the ITER-like system values (DEMO targets ~50 %) |
| `eta_heat` | None | A | LAB | override: one wall-plug efficiency for all heating |
| `hcd_standby` | 0.0 | A | LAB | heating electric draw during dwell, fraction of burn draw; sources are off between pulses |
| `T_cold` | 20.0 | E | ARC1 | HTS magnet operating temperature, K |
| `T_amb` | 300.0 | A | LAB | heat rejection temperature, K (Carnot reference of STROBRIDGE) |
| `f_carnot` | 0.2 | E | BOTTURA, ARC1 | 20 K cryoplant efficiency as a fraction of Carnot: ~19 % for a 20 K HTS plant, ~25 % in ARC's 20 K loop (57 W/W) |
| `f_coil_nuc` | 3.3e-05 | E | ARC1 | share of neutron power deposited in the cold mass: 14 kW at 420 MW of neutrons (Table 4) |
| `q_static_kW` | 10.7 | E | ARC1 | static heat at 20 K, kW at R0 = 3.3 m, scaled by R0^2: joints 10 + radiation 0.7 (Table 4) |
| `E_AC_MJ` | 1.0 | A | LAB | AC loss into the cold mass per pulse, MJ; no source found, small next to the nuclear heat (~13 kW x 900 s = 12 MJ) |
| `q_shield_kW` | 160.0 | E | ARC1 | 80 K thermal-shield heat, kW at R0 = 3.3 m, scaled by R0^2 (Table 4) |
| `T_shield` | 80.0 | E | ARC1 | thermal-shield temperature, K (LN2 loop) |
| `f_carnot_shield` | 0.29 | E | ARC1 | 80 K loop efficiency as a fraction of Carnot: 1.5 MW for 160 kW = 9.4 W/W |
| `P_cryo_override` | None | A | LAB | override: cryoplant electric power, MW |
| `f_pump` | 0.01 | A | KUANG | primary FLiBe pumping power as a fraction of thermal power: ARC's in-vessel loops need 3.05 MW (0.43 % of 708 MW) without the heat-exchanger loop and piping, doubled to cover them. Helium would be ~7 % [MINUCCI] |
| `f_pump_heat` | 0.9 | A | LAB | share of pump work that ends up as heat in the coolant |
| `p_fuel_cycle` | 0.0076 | E | MINUCCI, SICCINIO | tritium plant, fuelling, vacuum and tritium extraction per MW of fusion: 12.2 + 3.0 MW at EU-DEMO's 2000 MW |
| `P_magnet_ps` | 2.0 | E | ARC1 | magnet supplies and steady coil losses, MW (ARC's 2 MW AUX load in Table 4) |
| `P_site_ref` | 70.6 | E | MINUCCI | EU-DEMO buildings 54.8 + site utilities 3.1 + plant control 3.6 + diagnostics 6.1 + radwaste 3.0 MW, scaled by (R0/8.94 m)^2 [SICCINIO] |
| `R0_site_ref` | 8.94 | E | SICCINIO | EU-DEMO major radius for the site-load scaling, m |
| `f_site` | 0.0435 | E | MINUCCI | loads that scale with thermal power: EU-DEMO auxiliaries 90.9 (cooling water, chilled water, compressed air; ITER-extrapolated) + balance of plant 12.0 MW over 2366 MW thermal [BARUCCA] |
| `e_CS_GJ_per_m3` | 0.03 | A | LAB | CS/PF energy swing per pulse per R0^3 when E_CS_GJ is not given; EU-DEMO's coils swing ~4 GJ at R0^3 = 715 m^3 (0.006) [GAIO], 0.03 keeps margin for compact, high-field CS |
| `eta_ps` | 0.9 | A | LAB | CS/PF power supply efficiency, each way; no source found |
| `f_CS_return` | 0.0 | A | LAB | share of CS energy recovered at discharge; 0 = all lost (conservative) |
| `dwell_mode` | storage | E | MINUCCI | 'storage': a thermal store keeps the turbine running through the dwell (EU-DEMO's ESS); 'grid': turbine follows the burn and the grid covers the dwell |
| `eta_store` | 0.95 | A | LAB | round-trip efficiency of the thermal store; no figure found, molten-salt stores lose a few % of heat |
| `basis` | lean | A | LAB | 'lean' = PyFECONs material x manufacturing factor; 'fabricated' = ARC's 1.06 M$/t (2014$) on every machined part, a high-side sensitivity |
| `c21_buildings` | 0.7143 | E | PYFECONS | CAS21 buildings, sum of 17 per-kWe coefficients (cas21_buildings.py) |
| `c23_turbine` | 0.26718 | E | PYFECONS | CAS23 turbine plant, 0.219 M$/MWe (2019$) x 1.22 |
| `c24_electric` | 0.06588 | E | PYFECONS | CAS24 electrical plant |
| `c25_misc` | 0.04636 | E | PYFECONS | CAS25 miscellaneous plant |
| `c26_heat_rej` | 0.13054 | E | PYFECONS | CAS26 heat rejection |
| `d_blanket` | 1.0 | E | ARC1 | first wall + FLiBe blanket thickness, m |
| `d_shield` | 0.4 | A | LAB | shield thickness beyond the blanket, m; sets the shield volume only |
| `d_in` | 0.85 | E | ARC1 | plasma edge to TF winding on the inboard side, m: ARC's 23 T peak at 9.2 T on axis puts the winding at R0/2.5 = 1.32 m |
| `d_out` | 1.75 | E | ARC1 | plasma edge to TF winding outboard and above, m (ARC cross-section) |
| `c_inconel_kg` | 4.6e-05 | E | PYFECONS | Inconel raw, M$/kg (materials.py) |
| `m_inconel` | 3.0 | E | PYFECONS | Inconel manufacturing factor (materials.py) |
| `c_flibe_kg` | 0.00020405897708840228 | E | ARC1 | FLiBe, M$/kg: $154/kg 2014 (Table 10); the quote does not say whether Li-7 enrichment is included |
| `rho_flibe` | 1971.0 | E | ARC1 | FLiBe density, kg/m^3 (Table 11: 475 t in 241 m^3) |
| `c_tih2_kg` | 3.49815389294404e-05 | E | ARC1 | TiH2 shield, M$/kg: $26.4/kg 2014 (Table 10) |
| `c_hts_kAm` | 5e-05 | E | PYFECONS | REBCO tape, M$ per kA.m (inputs/coils.py m_cost_ybco); ARC's 5730 km at $18-36/m is $34-67 per kA.m of TF |
| `mfr_coil` | 3.0 | E | PYFECONS | coil manufacturing factor on conductor (cas220103_coils.py) |
| `f_coil_struct` | 0.5 | E | PYFECONS | coil structure as share of coil cost (cas220103_coils.py) |
| `f_pf` | 0.5 | A | LAB | CS + PF coils as share of TF cost; ARC gives no split and the CS size depends on the pulse, which R2 sets |
| `c_fab_t` | 1.404561790348743 | E | ARC1 | 'fabricated' basis, M$ per tonne of machined part (s.6.2: FIRE, BPX, PCAST5, ARIES-RS average) |
| `sigma_struct` | 500000000.0 | E | ARC1 | TF structure stress, Pa (s.4.2.3) |
| `k_virial` | 13.5 | E | ARC1 | TF structure mass over rho*W/sigma, fitted to ARC's 4350 t (Table 11) at this model's 20.4 GJ; used by the 'fabricated' basis |
| `c_hcd_MW` | 4.149 | E | PYFECONS | heating and current drive, M$ per MW absorbed (ARIES/ITER ICRF average, 2023$) |
| `c_cryo_MWe` | 3.396386287457022 | E | PYFECONS | cryoplant, M$ per MW of cryoplant input: ITER 4 K plant scaled (thermal.py, learning credit 0.5); applied to peak cryo power |
| `c_cryostat_vac` | 50.0 | A | LAB | cryostat + vacuum pumping, M$ at R0 = 3.3 m, scaled R0^2; PyFECONs' ITER-mass vessel rule does not fit a demountable compact machine |
| `divertor` | arc | A | LAB | 'arc' = ARC's own estimate, 2 cm of W over 20% of the first-wall area (s.6.3); 'pyfecons' = PyFECONs' volume rule 8*pi*R0*a*0.5 m * 0.2, a high-side sensitivity that gives about twice ARC's whole replaceable vessel mass |
| `t_divertor` | 0.02 | E | ARC1 | divertor tungsten thickness, m (s.6.3) |
| `f_divertor_area` | 0.2 | E | ARC1 | divertor area as share of the first-wall area (s.6.3) |
| `f_divertor_vol` | 0.2 | E | PYFECONS | 'pyfecons' divertor: W volume 8*pi*R0*a*0.5 m * 0.2 (cas220108_divertor.py) |
| `c_w_kg` | 0.0001 | E | PYFECONS | tungsten raw, M$/kg (materials.py) |
| `m_w` | 3.0 | E | PYFECONS | tungsten manufacturing factor (materials.py) |
| `k_div_complexity` | 3.0 | E | PYFECONS | divertor complexity factor (cas220108_divertor.py) |
| `c_fuel_handling` | 186.04299999999998 | E | PYFECONS | CAS2205 fuel handling and storage, ITER-based 2010 M$ x 1.43 |
| `c_ic` | 85.0 | E | PYFECONS | CAS2207 instrumentation and control, M$ |
| `c_power_supplies_MW` | 0.45486639239577614 | E | PYFECONS | CAS220107 power supplies, M$ per MW fusion: 269.6 kIUA per 500 MW, 1.55224 EUR per kIUA, learning credit 0.5 (cas220107_power_supplies.py, CATF inputs); EUR to USD as /0.920015, since 0.920015 is EUR per USD (PyFECONs conversions.py multiplies by it, which converts the wrong way) |
| `c_coil_ps_MW` | 1.0 | E | PYFECONS | coil power supplies, M$ per MW of coil supply rating ($1/W rule of thumb, CATF inputs); rating = magnet supplies + CS recharge |
| `labour_rate` | 0.0016 | E | PYFECONS | CAS220111 installation: M$ per worker-day, x (6000 x years + 6700 x R0) worker-days (CATF inputs, cas220111) |
| `f_contingency` | 0.1 | E | PYFECONS | CAS29 contingency on CAS21-28, first of a kind |
| `c30_per_yr` | 0.1 | E | PYFECONS | CAS30 indirect services: (P_net/150)^-0.5 * P_net * 0.10 * construction years, M$ (cas30_capitalized_indirect_service.py) |
| `f_owner` | 0.12 | E | PYFECONS | CAS40 owner's cost as share of CAS20: fac_91 at LSA 2 (lsa_levels.py, CATF inputs; cas40_capitalized_owner.py) |
| `c50_fixed` | 309 | E | PYFECONS | CAS50 fixed parts, M$: shipping 8, taxes 100, insurance 1, decommissioning 200 (cas50_capitalized_supplementary.py) |
| `f50_spares` | 0.1 | E | PYFECONS | CAS52 spare parts as share of CAS23-28 |
| `c50_fuel_per_MW` | 0.22666666666666666 | E | PYFECONS | CAS55 initial fuel load, M$ per MW net |
| `f50_contingency` | 0.1 | E | PYFECONS | CAS59 contingency on CAS51-58, first of a kind |
| `construction_years` | 6.0 | E | PYFECONS | construction time (CATF MFE inputs) |
| `interest` | 0.07 | A | LAB | annual interest for capital during construction |
| `crf` | 0.09 | E | PYFECONS | capital recovery factor (inputs/financial.py default) |
| `capacity_factor` | 0.8 | E | ASTRA | share of the year at full power |
| `om_kW_yr` | 60.0 | E | PYFECONS | O&M, $ per kW net per year (cas70) |
| `vv_life_fpy` | 1.0 | E | ARC1 | vacuum vessel + divertor life, full-power years: 'at least 6-12 months' (s.5.6); the upper end |
| `learning_n` | 10 | A | LAB | unit number for the n-th of a kind cost |
| `learning_rates` | (0.02, 0.05, 0.08) | E | LEARN | experience rates per doubling to report |
