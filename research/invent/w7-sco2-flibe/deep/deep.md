# W7 deep simulation: does a direct FLiBe-to-sCO2 heater stay unfrozen?

Scope: the refuter's spec in `../critique.md`. Two coupled parts, numpy/scipy/CoolProp, CPU only.
1. A real-gas recompression cycle. It has UA-sized LTR, HTR and salt heater, a scaled published sCO2 compressor map, a mechanical-loss model, and inventory or throttle control from 30 to 100 % load.
2. A 200-cell 1-D transient conjugate heater model (salt film, wall, real-gas CO2 film) with a Stefan frozen-salt front. The cycle's T4 and flow histories drive it.

Decisive question: does the salt-side wall stay above 732 K plus a margin at every load without an intermediate loop? And what does the needed recirculation or loop cost?

Run with `python3 run_deep.py` (181 s on one core; tables of a few MB, well under 1 GB). Then run `python3 validate.py` (under 1 min). Outputs are `results.json`, `results_steady.json` and `validate.json`.

## Files

| file | content |
|---|---|
| `co2.py` | CoolProp HEOS states and transport for CO2, 1-D per-pressure tables h(T), T(h), h(s); FLiBe properties |
| `cycle.py` | recompression cycle design, UA sizing, design-point optimiser, off-design plant solve with maps |
| `heater1d.py` | PCHE heater: steady RK2 march, 200-cell transient with Stefan crust, recirculation and loop options |
| `run_deep.py` | calibration, design, load sweeps, margin fixes, transients, ledger |
| `validate.py` | solver checks (table below) |

## Model and assumptions

Cycle (`cycle.py`):
- Layout and design values come from Dostal, Driscoll and Hejzlar (2004), MIT-ANP-TR-100: 20 MPa, CIT 305.15 K, turbine 0.90, compressors 0.89, recuperator eps 0.95, pinch 5 K. [extrapolated: values as used by the proposer and refuter]
- CO2 properties are the Span and Wagner (1996) EOS, J. Phys. Chem. Ref. Data 25, 1509, via CoolProp HEOS. [measured]
- A lumped pressure-drop fraction d is calibrated so that eta = 45.3 % at 550 C, Dostal's figure. That gives d = 0.00855. [extrapolated]
- Compressor maps use the Dyreby (2014, PhD thesis, Univ. Wisconsin-Madison, ch. 4) non-dimensional map of the Sandia main compressor, rescaled to each machine's design point. The same small-compressor map is used for the recompressor. [extrapolated]
  - Surge is taken at the psi maximum, phi = 0.0225 (design phi 0.0297).
  - All machines sit on one constant-speed synchronous shaft. [invented]
- Turbine: Stodola ellipse law plus a velocity-ratio efficiency curve. [extrapolated]
- Recuperator UA scales as m^0.8 on each side, and dP as m^1.8/P. [extrapolated: turbulent correlations]
- The cooler holds CIT at every load. [invented]
- Two load controls are modelled:
  - inventory control: low-side pressure scales with load, at fixed TIT;
  - turbine-inlet throttle.
- Two salt-side policies are modelled: constant salt dT (salt flow follows load) and constant salt flow.

Heater (`heater1d.py`):
- PCHE with 1 mm semicircular channels on both sides and an Alloy 617 wall 0.6 mm thick. [invented: typical PCHE]
  - Wall properties: k 22 W/m/K, rho 8360 kg/m3, cp 500 J/kg/K. [extrapolated: Special Metals data sheet]
- CO2 mass flux is 600 kg/m2/s at design. This sets the number of channel pairs, and the length is solved so CO2 leaves at the design TIT.
- Salt film: laminar flow (Re ~ 50), Nu = 4.09 for a fully developed semicircular duct at constant flux (Shah and London 1978, Laminar Flow Forced Convection in Ducts). [extrapolated] Nu_T = 2.92 is run as a sensitivity.
- CO2 film: Gnielinski (1976), Int. Chem. Eng. 16, 359, with the Petukhov friction factor and local HEOS properties. [measured correlation, +-10-20 %]
- FLiBe properties from Romatoski and Hu (2017), Ann. Nucl. Energy 109, 635. [measured]
  - Liquidus 732 K. [measured]
  - Heat of fusion 4.4e5 J/kg, solid k 1.0 W/m/K, solid density 2200 kg/m3. [extrapolated]
- Frozen layer: one-phase quasi-steady Stefan front on the salt-side wall, blended over 2 um so the ODEs stay smooth.
  - The channel counts as plugged when the crust reaches 0.5 mm, the inscribed radius of the 1 mm semicircle. [invented criterion]
- "Margin" means the minimum salt-side wall temperature minus 732 K. The minimum is always at the cold end, where the salt leaves at 800 K and CO2 enters at T4.

Plant constants (`run_deep.py`):
- Mechanical losses, as (opt / nom / pess) [invented, inside the extrapolated range for large turbine-generators]:
  - bearings plus windage: 0.3 / 0.5 / 1.0 % of turbine power;
  - generator: 99.0 / 98.5 / 98.0 %;
  - shaft-seal leak: 0.1 / 0.2 / 0.5 % of cycle flow, recompressed from 0.2 MPa to the low-side pressure at 70 % isothermal efficiency.
- Hot recirculation blower: 75 % efficiency, plus 30 kPa for the tee, valve and duct. [invented]
- Salt pump coast-down: e-folding time 5 s (2 s and 20 s also run). CO2 flow after heater isolation decays with tau 3 s. [invented]
- Loss of plasma heating:
  - FLiBe inventory: 241 + 241 m3 from the ARC cost basis in `reactor/plant.py`, treated as one well-mixed loop heat capacity. [extrapolated / invented mixing]
  - Salt and CO2 flows are held until CO2 isolation.

## Validation (`validate.py`, all pass)

| check | result | reference / tolerance |
|---|---|---|
| PTable h(T), 300 random states 306-990 K, 7.4-20.5 MPa | max error 2.2 J/kg | direct HEOS / 300 J/kg |
| PTable T(h) / h(s) | 0.0013 K / 1.0 J/kg | HEOS |
| Heater table T(h) at 19.66 MPa | 0.0007 K | HEOS |
| Cycle first-law closure (Wnet - Qin + Qcool)/Qin | -1.8e-6 | 0 / 1e-4 |
| Recompression eta at 550 C, 20 MPa | 0.45300 | Dostal 2004: 45.3 % (calibration point) |
| Compressor map eta*(phi_d) | 1.000000 | 1 (normalisation) |
| Off-design solve at 100 % load vs design | eta error 8e-8, m ratio error 2e-9, T4 error 2e-7 K | design point |
| Heater march vs analytic counterflow e-NTU (constant properties, NTU 3.176, Cr 0.656) | salt hot end 926.8780 K | analytic 926.8783 K (error 0.00035 K) |
| Transient run to steady state vs march (same hot inlet) | salt outlet 800.31 K | 800.00 K |
| Transient steady energy balance | 6e-12 | 0 |
| Grid: minimum wall, 200 vs 800 cells | 767.21 vs 766.67 K | the 200-cell grid is 0.5 K warm |
| Crust at the cold end after 60 s (forced cold CO2, 650 K) | 3.037 mm | quasi-steady Stefan with series resistances 3.049 mm |
| Neumann exact / quasi-steady front speed, subcooling 20/60/100 K | 0.983 / 0.952 / 0.925 | the quasi-steady model grows crust 2-8 % too fast, so it is conservative |

## Results: steady state

Design point (TIT 875 K, salt 900 to 800 K):
- Real-gas eta is 0.4744: T4 714.8 K, low-side pressure 7.60 MPa, recompressed fraction 0.365, CO2 flow 3299 kg/s.
- At TIT 845 K (an intermediate loop) eta is 0.4622.
- The heater needs 3.5e6 channel pairs, 0.503 m long. dP is 15.7 kPa on the CO2 side and 25.8 kPa on the salt side.
- **The cold-end salt-side wall is 766.5 K, a margin of 34.5 K.**

Heater sensitivities (heater re-sized each time; margin in K):

| case | L, m | margin |
|---|---|---|
| nominal | 0.503 | 34.5 |
| salt Nu_T 2.92 | 0.584 | 27.5 |
| CO2 film x1.2 | 0.456 | 31.0 |
| CO2 film x0.8 | 0.573 | 38.7 |
| wall 1.0 mm | 0.517 | 35.3 |
| G 1000 kg/m2/s | 0.686 | 26.8 |
| Nu_T 2.92 and CO2 film x1.2 | 0.537 | 23.8 |

Load sweeps (margin in K):

| load | inventory, const salt dT: eta / T4 / margin | inventory, const salt flow: eta / margin | throttle, const dT: eta / margin |
|---|---|---|---|
| 1.00 | 0.4744 / 714.8 / 34.5 | 0.4744 / 34.5 | 0.4744 / 34.5 |
| 0.90 | 0.4720 / 723.7 / 38.7 | 0.4730 / 45.9 | 0.4496 / 38.2 |
| 0.80 | 0.4625 / 732.6 / 42.8 | 0.4643 / 57.4 | 0.4204 / 42.0 |
| 0.70 | 0.4467 / 741.9 / 47.0 | 0.4491 / 69.0 | 0.3838 / 45.9 (recompressor at surge, phi 0.0225) |
| 0.60 | 0.4246 / 751.8 / 51.2 | 0.4277 / 80.9 | no solution below 0.70 (map limit) |
| 0.50 | 0.3947 / 762.1 / 55.4 | 0.3986 / 93.2 | |
| 0.40 | 0.3541 / 772.8 / 59.4 | 0.3593 / 105.7 | |
| 0.30 | 0.2975 / 783.4 / 63.2 | 0.3053 / 118.8 | |

Findings:
- Part load raises T4, so the margin only grows as load falls. **The worst steady case is full load.**
- Inventory control converges from 30 to 100 % load with no surge. Phi stays between 0.0297 and 0.0383.
- Throttle control alone reaches only 70 % load.

## Results: margin fixes and their cost

| target margin | heater case | hot recirculation | cycle re-optimised for hot T4 | salt return raised |
|---|---|---|---|---|
| 25 K | nominal (34.5) | none needed | none needed | none needed |
| 25 K | Nu_T + film x1.2 (23.8) | r 0.014, blower 0.03 MW | - | - |
| 40 K | nominal | r 0.097, heater-in 729.0 K, blower 0.17 MW, area x1.11, d_eta -1e-5 | T4 >= 729 K: eta 0.4421 (-0.032) | 809.1 K: salt flow x1.10, heater 0.473 m |
| 40 K | Nu_T + film x1.2 | r 0.242, heater-in 746.3 K, blower 0.44 MW, area x1.31 | - | - |

Notes on the table:
- r is the recirculated hot CO2 (from the heater exit) per unit main flow, mixed into the heater inlet.
- The blower overcomes the heater dP plus 30 kPa. The main flow pays the heater's extra dP through the cycle model.
- The re-optimisation scans HTR eps 0.75-0.95 and low-side pressure 7.2-11 MPa at each minimum T4.

## Results: transients (200-cell conjugate model with crust)

| event | outcome |
|---|---|
| Ramp 100 to 30 to 100 % at 5 %/min, inventory control | no crust; minimum wall 767.2 K, at full load |
| Salt pump trip, tau 5 s, CO2 not isolated | crust at 8.75 s, plug (0.5 mm) at 28.9 s |
| Same, CO2 isolated at 1 / 2 / 3 / 5 s | no crust; minimum wall 765.3 / 760.4 / 754.3 / 741.8 K |
| Same, CO2 isolated at 10 s | crust to 0.19 mm, no plug, remelts |
| Pump trip tau 2 s: no isolation / isolated at 2 s / at 5 s | plug at 25.3 s / crust 0.017 mm / crust 0.14 mm, no plug |
| Pump trip tau 20 s: no isolation / isolated at 2 s / at 5 s | plug at 42.8 s / no crust / no crust |
| Loss of plasma heating, flows held: CO2 isolated at 30 / 60 / 120 / 300 s | no crust; minimum wall 765.5 / 763.3 / 759.1 / 748.6 K |
| Loss of plasma heating, CO2 never isolated | crust at 753 s, plug at 958 s |
| Recirculation r 0.097 plus pump trip tau 5 s: isolated at 2 / 5 s / never | no crust (766.5 / 749.9 K) / plug at 37.1 s |

Recirculation delays the plug by about 8 s. It does not prevent it.

## Ledger (`research/invent/common/ledger.py`, ARC reference, eta_th replaced by the simulated net eta)

Each row has net eta first, then Q_eng for each option. Every option also pays the seal make-up load (MW, in brackets in the first column) in `extra_recirc`.

| case | eta_net | no fix | recirculation, 40 K | cycle re-opt, 40 K | salt return, 40 K | intermediate loop |
|---|---|---|---|---|---|---|
| opt (seal 1.00 MW) | 0.4677 | 2.132 | 2.129 | 1.986 | 2.100 | 1.986 |
| nom (seal 2.01 MW) | 0.4641 | **2.100** | 2.098 | 1.957 | 2.070 | 1.957 |
| pess (seal 5.02 MW) | 0.4586 | 2.033 | 2.031 | 1.893 | 2.004 | 1.896 |

How the options are modelled:
- The 25 K fixes cost nothing for the nominal heater, so Q equals the "no fix" column.
- With the pessimistic film pair (23.8 K), 25 K needs r 0.014 and a 0.03 MW blower, which changes Q by less than 0.001.
- The salt-return option scales the whole coolant-pump load (6.48 MW) by (flow ratio)^3 - 1. [extrapolated: turbulent loop; an upper bound]
- The intermediate loop uses eta at TIT 845 K plus a pump of 1 % of P_th (6.5 MW), as the proposer assumed.
- The ideal cycle alone (eta 0.4744, no mechanical or seal losses) gives 2.177.

## Outcome

Steady state:
- **Without an intermediate loop, the steady salt-side wall stays above 732 K + 25 K at every load from 30 to 100 %**, under inventory control with either salt policy.
- The margin is smallest at full load:
  - nominal: 34.5 K, which is below the proposer's ~40 K;
  - 23.8-27.5 K with the conservative laminar Nu_T or with G 1000;
  - lowest combined film case: 23.8 K.
- Part load is not the problem. T4 rises from 715 K to 783 K as load falls. This confirms the refuter's T4 = 714 K at full load. Their 11-25 K cold-end margin is reproduced only at the pessimistic film corner (23.8 K).
- **Cost of buying margin:**
  - hot-CO2 recirculation that restores 40 K costs 0.17 MW of blower (0.44 MW in the pessimistic film case) and about 0.002 in Q_eng;
  - the alternatives cost far more: cycle re-optimisation -0.14 Q_eng, salt return raised to 809 K -0.03, intermediate loop -0.14.

Transients:
- Steady margin is not what decides this. **A salt pump trip plugs the heater in 25-43 s unless the CO2 side is isolated within about 5 s** (crust starts at 5.5-21 s).
- Recirculation alone does not prevent it.
- A loss of plasma heating with the flows held is slow: the plug comes at 16 min, and isolation within 5 min avoids any crust.
- So the direct heater needs a fast CO2 isolation/bypass trip, interlocked with salt flow and reaching 2-5 s isolation. That is a requirement, not a cost in the ledger.

Q_eng after the deep run: **2.10 nominal (range 2.03-2.13)**, with recirculation for 40 K at 2.098.
- This is below the proposer's 2.15 (at eta 0.4677). The real-gas cycle alone gives 0.4744, but bearing, windage and generator losses take it to 0.4641 net, and the seal make-up adds a 2 MW load.
- The pessimistic value (2.03) is above the proposer's 1.92, because no intermediate loop is needed.
- It agrees with the refuter's corrected 2.10.
- **Label: speculative.** All mechanical-loss, seal, blower and trip-time numbers are [invented], and the heater geometry is [invented]. The scaled compressor map is from a 100 kW-class machine.

Claim status: **partly holds.**
- The "direct heater, no intermediate loop" part survives at steady state and in slow load-following, at negligible eta cost.
- The proposer's 40 K steady margin is 34.5 K nominal and 24 K pessimistic.
- The plant needs a 2-5 s CO2 isolation on loss of salt flow, which is not yet in the design.

Not modelled:
- startup, fill and drain;
- trace heating, and heat loss to ambient in stagnant salt;
- flow maldistribution between the 3.5e6 channel pairs;
- 2-D wall conduction at headers;
- tritium permeation and corrosion (the README's other two decisive uncertainties);
- the turbine's own trip dynamics (the CO2-side decay is a single tau).
