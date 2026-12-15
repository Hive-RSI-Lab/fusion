# W1: thermionic topping cycle on the photon heat load (multiplier)

**Wall:** W1, radiation (bremsstrahlung and synchrotron). **Kind:** multiplier on the ARC V0 bar.
**Label: fails.** Nominal Q_eng **1.85** (pessimistic 1.82, optimistic 1.91) against the bar of 2.0.
It cannot reach the bar at any coverage: that needs η_TI × f_B ≥ 0.26, i.e. a thermionic converter working at
the best laboratory efficiency with *no* loss from the 9.2 T field, which crosses its gap.
It is delivered as the strongest "convert the radiation itself" version on this wall. That way the dead end
is numerical, not asserted.

Run: `.envs/sys/bin/python research/invent/w1-photon-topping/model.py` (under 1 s). Every number below is printed by it.

## 1. Mechanism

In a power plant with a detached divertor, most of the non-neutron power (alpha plus auxiliary heating,
143.6 MW on ARC) has to be radiated, from core, mantle and divertor impurity radiation. Only 13 % of it is core
bremsstrahlung plus synchrotron. This radiated power reaches the first wall as a *surface* heat flux of about
0.5 MW/m². The 14 MeV neutrons, by contrast, deposit their energy in the volume of the blanket. A surface flux
can drive a high-temperature topping stage. The idea is to tile the first wall with thermionic converters:
a W/Re emitter at about 1900 K facing the plasma, Cs-vapour gap, a collector at blanket temperature. The waste
heat from the collector goes into the blanket coolant and on to the turbine. The topping electricity is a
gain only on the part the turbine would have lost: ΔP = η_TI·(1 − η_th)·P_photon.

## 2. Physics chain (nominal numbers, from model.py)

1. Non-neutron power: 0.2 × 525 + 25 + 13.6 = **143.6 MW**. Core bremsstrahlung is 7.0 MW and net synchrotron 12.0 MW (R_w 0.8),
   which is 0.13 of it. Nominal radiated fraction f_ph = 0.8, coverage of the wall by converter tiles f_cov = 0.6:
   **68.9 MW** reaches converters.
2. Wall area is about 218 m², so the mean photon load is **0.53 MW/m²**. A blackbody emitter at 1900 K re-radiates 0.74 MW/m²
   (1700 K: 0.47, 2100 K: 1.10). So the emitter only holds about 1900 K if the cavity sends most of its own
   re-radiation back, which it does, since the opposite wall is at the same temperature.
3. **The field problem.** The electron Larmor radius at 1 eV in 9.2 T is **0.37 µm** (0.26 µm at 0.5 eV, 0.52 µm at 2 eV).
   Thermionic gaps are 10-500 µm. Any field component normal to the tile blocks the transport across the gap.
   Even with the gap aligned exactly parallel to B, magnetized Cs-plasma transport is reduced. The model applies a
   derate f_B = 0.5 at nominal (0.2 pessimistic, 1.0 optimistic) [invented].
4. Electric: 68.9 × η_TI 0.10 × f_B 0.5 × inverter 0.97 = **3.3 MW**. The turbine loses 0.4 × 3.3 = 1.3 MW of that heat.
   Cs reservoir, heaters and controls take 0.5 MWe. The net gain is **+1.5 MWe**.
5. Ledger: gross 261 → 263 MW (3 MW direct), recirc 142 → 143 MW. **Q_eng 1.846.**

## 3. Inputs

| Input | Value (pess / nom / opt) | Source | Tag |
|---|---|---|---|
| ARC P_fus, heating, geometry | 525 MW, 25 + 13.6 MW, R 3.3, a 1.13, κ 1.84, V 141 m³ | Sorbom et al., FED 100 (2015) 378, arXiv:1409.3540, Table 1 | [measured] (design values) |
| Bremsstrahlung, synchrotron | 7.0, 12.0 MW | physics.brems_stott, physics.p_syn_albajar (Albajar et al., NF 41 (2001) 665) | [extrapolated] |
| Radiated fraction of non-neutron power f_ph | 0.6 / 0.8 / 0.9 | detached-divertor reactor designs need f_rad ≳ 0.8-0.9 (for example Kallenbach et al., PPCF 55 (2013) 124041, UNVERIFIED detail) | [extrapolated] |
| Converter coverage of the wall f_cov | 0.4 / 0.6 / 0.85 | none (ports, divertor, limiters excluded) | [invented] |
| Thermionic efficiency η_TI | 0.05 / 0.10 / 0.15 | Hatsopoulos & Gyftopoulos, Thermionic Energy Conversion, MIT Press (1973/1979): lab Cs-diode converters 10-15 % at 1800-2000 K emitter. Space reactors (TOPAZ) ran at about 5 % system level, about 5.5 kWe from about 115 kWt (UNVERIFIED) | [measured] for lab diodes, [extrapolated] at 1900 K in a fusion wall |
| Magnetic-field derate f_B | 0.2 / 0.5 / 1.0 | Larmor radius computed above. There is no measured converter performance at 9 T | [invented] |
| Inverter efficiency | 0.95 / 0.97 / 0.98 | commercial DC-AC | [measured] |
| Converter aux (Cs, heaters, controls) | 1.0 / 0.5 / 0.3 MWe | none | [invented] |
| Converter waste heat to turbine | 100 % at η_th 0.40 | research/invent/common/ledger.py dc_waste_to_turbine | [extrapolated] |
| W blackbody check | σT⁴ | Stefan-Boltzmann | [measured] |

Not counted, all of which would make it worse: neutron damage to the Cs gap and insulating seals; the higher first-wall temperature
(about 1900 K against about 900 K) driving W recrystallization and tritium permeation; and the breeding lost to thicker
tile structure. With these left out, the result is a ceiling.

## 4. Ledger result

| Point | On converters | Electric | Net gain | Q_eng | P_net |
|---|---|---|---|---|---|
| ARC bar | n/a | n/a | n/a | 1.84 | 119 MW |
| Pessimistic | 34.5 MW | 0.3 MW | −0.8 MWe | **1.825** | 118 MW |
| Nominal | 68.9 MW | 3.3 MW | +1.5 MWe | **1.846** | 121 MW |
| Optimistic | 109.9 MW | 16.1 MW | +9.4 MWe | **1.911** | 129 MW |

The dominant load is unchanged: heating and current drive at 88.9 MWe. The mechanism creates two new
channels, the converter electric and its auxiliary load, and both are counted.

## 5. Sensitivity

- The bar needs **η_TI·f_B ≥ 0.260** even with 90 % radiated and 100 % coverage. That is about twice the best
  laboratory Cs-diode, with no field penalty at all. No single assumption gets there. The mechanism fails on every axis.
- Simpler version: a photon-only hot helium loop (a higher-temperature first-wall coolant on the radiated heat)
  adding +0.05/0.10/0.15 to the cycle efficiency on 0.8 × 0.6 of the photons gives Q_eng 1.854 / 1.873 / 1.891.
  That also fails.
- The structural reason: the topping stage only harvests (1 − η_th) of 69-110 MW, at 10 % efficiency.
  A Q_eng lift of 0.16 needs about 20 MWe net.

## 6. Decisive uncertainty

Thermionic converter output with a 9 T field at a grazing angle across a 10-500 µm Cs gap. The Larmor radius
is 0.37 µm, so any normal field component kills the current. Even an exactly parallel field changes the
Cs-plasma (ignited-mode) transport, and that change has not been measured. It does not matter for the
verdict: the optimistic point with f_B = 1 still fails.

## 7. Cheapest experiment

Put a laboratory Cs thermionic diode (planar, about 100 µm gap, about 1800 K emitter) in the bore of a
superconducting lab magnet (about 9 T) and measure the I-V curve against field angle. This is a few weeks at a
high-field user facility. Rough cost is USD 20-50k for the diode, Cs handling and magnet time. Since the mechanism fails even at
f_B = 1, the experiment is not recommended for this purpose.

## 8. Honest status

Fails. Converting fusion radiation at a surface is thermodynamically allowed. But the radiation is
about 27 % of fusion power, the turbine already takes 40 % of it, and the best surface converter adds about
10 % of the remaining 60 %. Wall W1 cannot be crossed by converting photons on ARC. The levers that
work there act on heating power (research/invent/w1-thz-mirror-wall, research/invent/w1-syncd-arc).
