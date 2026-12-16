# C3 / X-ray TPV shell: turn bremsstrahlung into light, then into electricity

**Label: fails** as a route to Q_eng > 1 for a compact device. The multiplier itself is credible physics, but only
at MW power. Kind: multiplier on a 1 m D-D host. With an assumed host Q_sci of 1, Q_eng is 0.436 nominal (0.133 to
0.580), against 0.158 with a small ORC. Size: a 0.5 m radius shell plus a cell layer, about 1.1 m across.

Run from the repo root: `.envs/sys/bin/python research/invent/c3-xray-tpv-blanket/model.py` (about 1 s). Every
number below is printed by that script.

## The mechanism

A 1 m device cannot reabsorb its bremsstrahlung: the absorption length is 6e19 m at n 1e21, T 20 keV, hν = T
(research/invent/rejected/c3-compact.md row 10). So the shell takes it instead. A tungsten shell of radius 0.5 m
stops the X-rays, the escaping charged products and the transport losses in its inner tens of micrometres to
millimetres. At 100 keV, W has μ/ρ about 4.4 cm²/g, so the 1/e depth is 0.12 mm (NIST XCOM, UNVERIFIED). The shell
then runs white-hot. Its outer face radiates a near-blackbody spectrum to thermophotovoltaic cells with
band-edge-filtered back-surface reflectors. These have measured 29-41% at 1480-2673 K emitters, which is 3-8 times
a small ORC.

Thermally, the inner face is no loss. It radiates back across the optically thin plasma onto the opposite side of
the shell, so in steady state everything leaves through the outer face. The point is to take every non-neutron
watt a small device makes, bremsstrahlung included, and convert it at TPV efficiency rather than small-heat-engine
efficiency. No physical law is bent. It is a heat engine with a 2400 K source and a 320 K sink (Carnot 0.87), run
at 0.32 system efficiency.

## Physics chain

1. **Shell temperature.** The outer face balances P_abs = ε σ A f_A (T⁴ − T_cell⁴), with A = 4π(0.5 m)² and T_cell 320 K. Here is the shell temperature against non-neutron power (ε 0.5, coverage 0.9):

   | P_nonneutron (W) | 1e-5 to 1 | 1e3 | 1e4 | 1e5 | 3e5 | 1e6 | 3e6 | 1e7 |
   |---|---|---|---|---|---|---|---|---|
   | T (K) | 320 | 379 | 578 | 1005 | 1321 | 1783 | 2347 | 3171 |
   | Cell efficiency | 0 | 0 | 0 | 0.088 | 0.223 | 0.330 | 0.397 | 0.411 |

   A 1480 K shell, the lowest measured high-efficiency TPV point, needs **474 kW** of non-neutron power. That is a D-D P_fus of 285 kW at Q_sci 1. The measured compact D-D device CMFX gives 1.5e7 n/s, or P_fus **1.75e-5 W** (arXiv:2603.10134), which leaves the shell at **320 K** with **zero** TPV efficiency. At any power a bench device makes, the shell stays at room temperature and the multiplier is 0.
2. **Temperature cap.** Above about 2400-2700 K, tungsten evaporation and recrystallisation, and the end of the TPV data, set the limit. The model caps the shell at T_max (2000 / 2400 / 2673 K at the three points). Above the cap it corrugates or fins the outer face, giving an area factor f_A of 2.54 at nominal and 4.35 at optimistic. That is optimistic: fins partly view each other, so the effective radiating area grows more slowly than the geometric area.
3. **Conversion.** System efficiency = η_cell(T) × f_cav. Here f_cav covers sub-bandgap photons that are not recycled, cavity view factor and edge losses. At nominal it is 0.400 × 0.8 = **0.320**. Coverage is the fraction of the shell the cells face. The remainder, and the cells' waste heat, are rejected at 320 K and not reused (dc_waste_to_turbine 0).
4. **Host.** A generic 1 m DC-heated D-D host: P_heat = P_fus/Q_sci at η_heat 0.9, and a copper solenoid at 1-1.5 T (bore 0.3 m, 1 m long, 0.1 m winding) of 237 kW at 1 T and 533 kW at 1.5 T. Host BOP is 5 kW of vacuum, 5 kW of controls, and a cell-cooling pump at 2% of the heat the cells reject. Neutrons (33.6% of D-D power) go to the ORC side at eta_th.
5. **Neutrons on the cells.** At a cell radius of 0.55 m, 5 MW of D-D puts **1.12e14 n/cm²/s** on the cells. That reaches 1e14 n/cm² in 1 s and 1e15 in 9 s. Even the pessimistic 0.5 MW point reaches 1e15 in 89 s. III-V cells lose much of their output at displacement-damage fluences of about 1e14-1e15 n/cm² (fast-neutron and proton damage studies on GaAs; order of magnitude from memory, UNVERIFIED). In a 1 m D-D device the cells would last seconds to minutes. Moving them behind a mirror labyrinth and a neutron shield costs f_cav, and the tens of centimetres of polyethylene needed per decade of fast-neutron attenuation push the device past 1 m.

## Ledger (research/invent/common/ledger.py, R_eq 0.5 m, P_site_ref 0)

Mapping: f_dc = coverage, eta_dc = system TPV efficiency, dc_waste_to_turbine = 0, P_coil_resistive from the
solenoid formula, and host BOP in extra_recirc. All points use an assumed host Q_sci of 1.

| Point | P_fus (MW) | ε | f_cav | Coverage | T_max (K) | Shell T (K) | f_A | η_sys | eta_th | Q_eng with TPV | Q_eng, ORC only | Ratio | Q_eng, ORC at 0.25 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Pessimistic | 0.5 | 0.35 | 0.6 | 0.8 | 2000 | 1808 | 1.00 | 0.200 | 0.05 | **0.133** | 0.044 | 3.04 | 0.218 |
| Nominal | 5 | 0.5 | 0.8 | 0.9 | 2400 | 2400 | 2.54 | 0.320 | 0.10 | **0.436** | 0.158 | 2.75 | 0.396 |
| Optimistic | 20 | 0.8 | 0.95 | 0.95 | 2673 | 2673 | 4.35 | 0.390 | 0.15 | **0.580** | 0.244 | 2.37 | 0.407 |

Gross and recirculating power, kW:

| Point | Gross | TPV share | Recirc | Heating | Coils | Site fraction | Cell cooling | Vacuum + controls |
|---|---|---|---|---|---|---|---|---|
| Pessimistic | 150.2 | 133.3 | 1130.6 | 555.6 | 532.7 | 14.5 | 10.6 | 10 |
| Nominal | 2647.5 | 2394.2 | 6076.5 | 5555.6 | 236.7 | 109.2 | 101.9 | 10 |
| Optimistic | 13615.1 | 12347.3 | 23454.6 | 22222.2 | 236.7 | 364.4 | 385.5 | 10 |

**Dominant load: the host's heating power.** At Q_sci 1 the plasma must be fed P_fus/0.9 of electricity. Q_eng
against host Q_sci at 5 MW:

| Host Q_sci | 0.01 | 0.1 | 0.3 | 1 | 3 | 10 |
|---|---|---|---|---|---|---|
| With TPV | 0.266 | 0.282 | 0.318 | 0.436 | 0.715 | 1.311 |
| ORC only (0.10) | 0.087 | 0.094 | 0.110 | 0.158 | 0.270 | 0.489 |

Q_eng = 1 needs host Q_sci of **5.73** at 5 MW and **2.93** at 20 MW with TPV, against infinite and **13.01** with
the ORC alone. The multiplier lowers the Q_sci a compact host must reach by about 4.4 times at 20 MW. But no compact
D-D device is anywhere near Q_sci 3. The best measured compact D-D Q_sci is many orders of magnitude lower, and
research/invent/c3-electron-lag-pinch puts the radiation-limited ceiling of a bench D-D burn at 1.65.

Note that Q_eng tends to η_heat × coverage × η_sys ≈ 0.26 (0.266 at Q_sci 0.01) as Q_sci → 0. That is the fusion-off floor: a resistive heater
whose heat is read out by TPV.

## The aneutronic bound

Without neutrons, all of P_fus and P_heat reach the shell, so Q_eng = η_heat η_sys (1 + Q_sci) before coils and
BOP. For hot-ion p-11B, with electrons heated only by the ions and cooled only by bremsstrahlung, the best
P_fus/P_br is **0.871**, at Ti 320 keV, Te 159 keV, n_B/n_p 0.15, Z_eff 2.71. research/novel/r2/hot-ion-dhe3
found 0.85. With every charged product deposited, Q_sci = r/(1 − r + P_tr/P_br):

| P_tr/P_br | 0 | 0.05 | 0.10 | 0.30 | 1.00 |
|---|---|---|---|---|---|
| Q_sci | 6.76 | 4.87 | 3.81 | 2.03 | 0.77 |
| Q_eng ceiling with TPV | 2.24 | 1.69 | 1.38 | 0.87 | 0.51 |
| Q_eng ceiling with ORC at 0.10 | 0.70 | 0.53 | 0.43 | 0.27 | 0.16 |

On paper, TPV closes p-11B at P_tr/P_br ≤ 0.224, which means n_e τ_E ≥ 1.3e22 m⁻³ s at n_e 1e20. This is the one
place on wall C3 where the shell turns a no into a "maybe". **Synchrotron then kills it.** In a 1 m torus (R 0.3,
a 0.2, κ 1.5, β 0.5) at Te 159 keV, the Albajar fit gives:

| n_e (m⁻³) | B (T) | P_syn/P_br at R_w 0.9 | P_syn/P_br at R_w 0.99 | Q_sci at perfect transport | Q_eng ceiling with TPV |
|---|---|---|---|---|---|
| 1e20 | 5.45 | 23.1 | 7.3 | 0.037 / 0.117 | 0.30 / 0.32 |
| 1e21 | 17.25 | 17.7 | 5.6 | 0.049 / 0.153 | 0.30 / 0.33 |

The shell absorbs the synchrotron too, but that only returns the fusion-off floor. The Albajar fit is calibrated
on large tokamaks, so applying it at R/a 1.5 and 159 keV is [extrapolated]. A factor of 5-20 cannot be closed by
fit error.

## Inputs

| Input | Value | Source | Tag |
|---|---|---|---|
| TPV cell efficiency vs emitter T | 0.291 at 1480 K | Omair et al., PNAS 116 (2019) 15356 (UNVERIFIED) | [measured] |
| | 0.32 at 1728 K | Fan et al., Nature 586 (2020) 237 (UNVERIFIED) | [measured] |
| | 0.388 at 2123 K | Tervo et al., Joule 6 (2022) 2566 (UNVERIFIED) | [measured] |
| | 0.411 at 2673 K | LaPotin et al., Nature 604 (2022) 287 (UNVERIFIED) | [measured] |
| | 0 at 800 K, linear between points | floor | [invented] |
| Cell efficiency at MW-scale area and flux | same as lab cells (cm² scale) | | [extrapolated] |
| W emissivity ε | 0.35 / 0.5 / 0.8 (high values need texturing) | bare W total hemispherical about 0.3-0.35 near 2500 K (handbook value, UNVERIFIED) | [extrapolated] |
| f_cav | 0.6 / 0.8 / 0.95 | cavity, view-factor and edge losses | [invented] |
| Coverage | 0.8 / 0.9 / 0.95 | ports and supports take the rest | [invented] |
| T_max of the shell | 2000 / 2400 / 2673 K | W melts at 3695 K; evaporation and the TPV data end set the limit | [extrapolated] |
| Fin area factor f_A | computed (1.00 / 2.54 / 4.35) | geometric, with no fin-to-fin view loss | [invented], optimistic |
| X-ray stopping in W | μ/ρ about 4.4 cm²/g at 100 keV | NIST XCOM (UNVERIFIED) | [measured] |
| Host Q_sci | 1 | assumed, to show the multiplier | [invented] |
| Host P_fus | 0.5 / 5 / 20 MW | far above any compact D-D device | [invented] |
| η_heat | 0.9 | DC or ohmic heating | [extrapolated] |
| Copper solenoid | ρ 1.7e-8 Ω m, bore 0.3 m, length 1 m, winding 0.1 m | standard ohmic formula | [measured] property |
| Host vacuum, controls | 5 kW, 5 kW | | [invented] |
| Cell-cooling pump | 2% of rejected heat | | [invented] |
| eta_th for the neutron and uncovered heat (small ORC) | 0.05 / 0.10 / 0.15 | Quoilin et al., Renew. Sust. Energy Rev. 22 (2013) 168 (UNVERIFIED) | [extrapolated] |
| CMFX yield | 1.5e7 n/s | arXiv:2603.10134 (research/novel/r1/small-scale.md) | [measured] |
| Bremsstrahlung, exchange, p-11B reactivity | Rider, NRL, S-factor of arXiv:2601.00241 | common/physics.py | [measured] fits |
| Synchrotron | Albajar et al., Nucl. Fusion 41 (2001) 665 | common/physics.py | [extrapolated] to a 1 m torus |

## Sensitivity

- **Power level is the switch.** Below about 0.1 MW of non-neutron power the shell is under 1000 K and the multiplier is zero. A bench device is at microwatts to watts.
- **Against a good heat engine.** At MW power, the fair comparison is a plant-scale cycle, not a 10% ORC. With eta_th 0.25 the ORC-only nominal Q_eng is 0.396, against 0.436 for TPV, a gain of only 10%. At the pessimistic point, ORC at 0.25 (0.218) beats TPV (0.133). The single assumption that removes the multiplier's advantage is η_sys ≤ eta_th of the alternative cycle, which happens at f_cav × η_cell ≤ 0.25.
- **Cell lifetime.** 1e15 n/cm² in 9 s at nominal. Any cell-damage threshold within a factor of 1e5 of the UNVERIFIED figure leaves the cells dead within a day.

## Decisive uncertainty

Two things decide it, both outside the multiplier. The first is whether any compact host reaches Q_sci ≳ 3 at
≳ 5 MW. The answer on this wall is no for D-D (ceiling 1.65 at bench scale), and synchrotron kills p-11B. The
second is whether III-V TPV cells survive about 1e14 n/cm²/s, or can be optically decoupled from the neutron line
of sight inside 1 m. The second is the cheaper question to answer and the one that would matter if a host ever
existed.

## Cheapest experiment

Put a GaAs or InGaAs TPV coupon (a few cm², about 2-5 k$) facing a resistively heated W emitter at 2000-2400 K.
Expose it in steps to a D-D or D-T neutron generator (commercial sealed-tube generators run 1e8-1e10 n/s; at
1-2 cm that is 1e7-1e9 n/cm²/s) and take the I-V curve after each step. Reaching 1e14-1e15 n/cm² takes days to
weeks of generator time. A research-reactor fast-neutron irradiation slot does it in hours. Rough cost: 20-50 k$
including beam time. The result gives the fluence limit that sets cell lifetime in any compact D-D TPV layout.
