# Fusor F1 HV supply: design and calculations

Status: *unreviewed* until the independent Opus review note at the end is filled in.

The fusor's cathode is driven to -40 kV at 10-20 mA, as `fusor/INTERFACES.md` sets. The chain is sized for INTERFACES' 50 kV / 20 mA maximum, but hardware trips hold the F1 build to 44 kV (48 kV at most after the lead wrap and a new survey, `fusor/safety.md` s.3.5).
This file holds every number behind the HV chain:

```
mains -> [48 V PSU, mains-isolated] -> hv-inverter board: buck pre-regulator (0-35.2 V)
      -> fixed 30 kHz full bridge -> UU93 ferrite transformer 4:920 (in oil)
      -> 3-stage Cockcroft-Walton, negative (in oil) -> ballast 98.7 kOhm (hv-ballast board, in oil)
      -> bushing -> HV cable -> fusor feedthrough -> cathode grid
CW low end (COM) -> 100 Ohm shunt (hv-metering) -> earth          => I_MON
cathode node (ballast output) -> 3 GOhm divider (hv-metering) -> TIA on hv-inverter => HV_MON
```

Simulations: `fusor/pcb/hv-inverter/sim/cw/` (ngspice through pcb-flow `sim_run`, report `sim_report.json`, all pass).

## 1. Topology decision

Decided: a 48 V mains-isolated off-the-shelf PSU feeds a synchronous buck pre-regulator. The buck feeds a fixed-frequency, fixed-duty full bridge that drives a ferrite step-up transformer and a 3-stage half-wave Cockcroft-Walton (CW).

Why this topology:
- The output voltage is set by the bus voltage alone. A CW is a peak-detecting load, so varying the bridge duty cycle does not set its output reliably at light load. Varying the bus does, linearly, at every load. That makes the control loop simple, and an ngspice model of it is honest.
- The only mains-side part is a certified Mean Well PSU. Every board is low voltage (≤ 48 V) apart from the parts in oil. No home-built board touches mains. The exceptions in the wiring are the contactor ahead of the PSU and the pump relay, each a certified part in its own grounded box.
- 30 kHz instead of 50/60 Hz cuts the CW capacitance about 500-fold, so the stored energy is about 1.5 J at the 44 kV trip (2.7 J at the 50 kV design corner, §5) rather than hundreds of joules. That is the main safety gain over the classic garage supplies.

Rejected:

| Option | Why not |
|---|---|
| Neon-sign transformer (NST) + 60 Hz CW | 15 kV / 30-60 mA is fine, but at 60 Hz the multiplier needs about 1 µF class 30 kV caps. The stored energy (hundreds of J) is lethal and the caps are heavy and dear. |
| Microwave-oven transformers (MOT) | 2 kV per MOT, so 25+ stages or a series stack of floating MOTs. 60 Hz energy storage again, and primary-to-core insulation not rated for stacking. |
| TV flyback (FBT) | About 25-30 kV at 1-2 mA: an order of magnitude short of 20 mA. |
| Used X-ray / Spellman / Glassman supply | Best if one turns up cheap, but not a design anyone can rebuild, and used units are unpredictable. Section 10 notes it as a drop-in alternative behind the same signals. |
| Full-wave (symmetric) CW | Half the ripple and about one-eighth of the droop, but it needs a centre-tapped secondary at twice the turns, or two windings, and twice the diodes. Half-wave already meets ≤ 3 % ripple. |

## 2. The 48 V bus supply

Decided: **Mean Well SE-1000-48** (48 V, 20.8 A, 1 kW, enclosed, 115/230 VAC). It is certified (UL/CB) and sits in the earthed metal HV box.
- The F1 operating point (-40 kV at 10-20 mA) draws about 0.48-0.97 kW from it: 0.4-0.8 kW into the fusor, up to 40 W in the ballast, about 10 % in the bridge, transformer and CW, and about 4 % in the buck (estimates; bring-up measures them). The 20 mA end is therefore about 97 % of rating: inside the rating, with no margin.
- 44 kV at 20 mA would need about 1.06 kW. The PSU's own overload limit then sags the bus, which lowers the output; nothing unsafe happens. For long runs at 20 mA, a 1.5 kW 48 V unit is the better buy (not priced).
- Cheaper alternative: SE-600-48 (600 W). It limits the operating point to about 0.5 kW out (for example -40 kV at 12 mA). Section 9 has the prices.
- The 24 V controller supply is a separate DIN Mean Well HDR-30-24 in the controller enclosure. It powers logic and the interlock loop only.

## 3. Inverter (hv-inverter board)

**Buck pre-regulator**
- Decided: **LM5116** synchronous buck controller (LCSC C13755), with two external 100 V N-FETs, at about 200 kHz. It runs from 48 V and outputs 0-35.2 V. The ceiling is the bus at Vc = 0 in the formula below, set by one resistor, R_CEIL (the formula's R_2; R36 on the board, 6.98 kΩ, with R35 100 kΩ as R_1 and R37 7.32 kΩ as R_3: 35.22 V by hand, 35.17 V in the sim). The LM5116's maximum duty (about 90 %, about 43 V) is the hard limit above that.
- Inductor: about 10 µH, ≥ 35 A saturation. Ripple: 48·0.25/(200 kHz·10 µH) = 6 A p-p at most (D = 0.5). At the 40 kV, 20 mA point the bus is about 34.7 V (D = 0.72), the average current is about 27 A and the ripple 4.8 A p-p, so the peak is about 29.3 A. Fitted: L2 FC-SE2920D-100M-60A (10 µH, Isat 65 A), current sense R34 2 mΩ read through a Kelvin net tie, CRAMP 2.2 nF, RRAMP 121 kΩ: the cycle limit sits at about 36-52 A peak, under the 65 A Isat. The calculation is in `hv-inverter/README.md`.
- The outer HV loop drives the LM5116 FB pin through a summing resistor:
  $$V_{bus} = V_{ref}\left(1+\frac{R_1}{R_2}\right) + (V_{ref}-V_c)\frac{R_1}{R_3}$$
  Vc = 0 gives the ceiling; a high Vc drives the bus to 0. Either amp saturating can therefore only lower the bus.
- LM5116 EN is pulled low when HV_ENABLE is off, and so is the SS pin, giving a soft start from 0 on every enable.

**Bridge**
- SG3525A at a fixed 30 kHz (2 × 15 kHz per output), COMP tied high for maximum duty (≈ 48 % per output), dead time about 1 µs set by RD.
- Two IR2110s, each driving one leg (leg A HIN = OUTA, LIN = OUTB; leg B the reverse), so diagonal pairs conduct.
- Four 100 V N-FETs.
- A DC-block bank in series with the primary keeps the core from walking: 2 × 50 µF 600 V polypropylene (C59 + C73, 100 µF, each rated 28.7 A RMS against 29.4 A RMS total in the sim). The sim gives 4.6 V p-p on the bank and 0.0095 A DC magnetizing current with a 2 % duty imbalance (19.5 A with no cap); the bank/leakage resonance is 9.2 kHz, below 30 kHz (`hv-inverter/README.md`, sim `primary_bank`).
- The SHDN pin of the SG3525A is common to enable and fault.

**Transformer**
- Decided: 2 × Ferroxcube U93/76/30-3C94 halves as a UU core (the part priced in `fusor/BOM.csv`). Ae = 840 mm². TDK U93/76/30 N87 (B67345B0001X087) has the same size and Ae and is a drop-in alternative.
- Np = 4 turns (copper foil or 4 parallel 2.5 mm² strands), Ns = 920 turns of 0.25 mm enamelled wire in 6 bobbin sections (about 153 turns and 1.6 kV peak per section), 3 × 0.05 mm Kapton between layers.
- Primary and secondary sit on opposite legs, which gives large leakage. The leakage plus the secondary self-capacitance forms the resonant tank, and the bridge frequency is tuned just below that resonance at bring-up so the FETs switch at zero voltage (ZVS).
- Flux at the bus ceiling (square wave):
  $$B_{pk} = \frac{V}{4 f N_p A_e} = \frac{43}{4 \cdot 30\,\text{kHz}\cdot 4 \cdot 840\,\text{mm}^2} = 0.107\ \text{T}$$
  This uses the 43 V max-duty limit as the worst case; at the 35.2 V set ceiling it is 0.087 T. Both are well below saturation for 3C94 or N87 (about 0.38-0.39 T at 100 °C), and the core loss is modest.
- Ratio 230. At a 42.1 V bus the secondary peak is 9.68 kV (the full-load point below). At the 35.2 V set ceiling it is 8.10 kV (9.89 kV at the 43 V max-duty limit).
- The whole transformer is immersed in oil. The core is tied to COM and stands on insulating G10 brackets, never on earthed metal. COM reaches earth only through the 100 Ω shunt and its GDT (§6); a core touching the tank would short the shunt and blind I_MON and the hard over-current trip.
- Primary current at the 40 kV, 20 mA point: about 0.93 kW from a 34.7 V bus, so about 27 A average and about 30 A RMS (estimate). The 2 mΩ bridge-return shunt gives about 60 mV there, against the 100 mV (50 A) OCP.

**Monitoring inputs**
- HV_MON comes from a transimpedance amplifier (TIA): the divider current out of the hv-metering board into a virtual ground, Rf = 150 kΩ, so 20 µA (60 kV) gives 3.0 V.
- I_MON is buffered from the hv-metering shunt node, so 30 mA gives 3.0 V.
- Both go to the controller through J_CTRL and to the local loops.

**Control loop**
- HV_SETPOINT and I_LIMIT arrive as 1 kHz PWM. Each is re-buffered by a 74LVC1G17 (non-inverting; the controller's digital isolator does not invert either) powered from a 2.5 V reference, then passes a 2-pole RC filter (10 kΩ / 1 µF twice, 1 kHz ripple below 1 mV).
  - V_SP = D × 2.5 V, compared with HV_MON: 2.5 V = 50 kV, as INTERFACES sets.
  - I_SP = D × 2.0 V: I_MON 2.0 V = 20 mA. The divider is taken from the same reference.
- Two integrating error amps (about 5 Hz crossover), one for kV and one for mA, are min-selected by diodes onto Vc. Whichever wants the lower bus wins.
- Both integrator capacitors are shorted by a FET while HV_ENABLE is off, so every enable ramps up from 0 kV.

**Trips** (they latch a 74LVC1G74; the latch drives SG3525A SHDN and LM5116 EN, and pulls FAULT_n low through a 2N7002). A second channel does not share those parts: HV_ENABLE drives two optos with their LEDs in series (U4, U22), and the latch also drops the IR2110 SD pins through Q12 in U22's emitter, so the bridge stops even if the SHDN path is stuck (sim `trip_latch_u21stuck`):
- OCP: bridge shunt > 50 A (100 mV) on an LM393.
- OVP: HV_MON > 2.159 V, which is 44.0 kV true. The threshold is 2.5 V × 22k/(22k + R_OVP), with R_OVP = 3.48 kΩ (2.1586 V).
  - HV_MON reads 2.0 % low as built (scale 0.980): the TIA sim gives 2.941 V at 60 kV. About 40 mV sits on DIV_LO across the two 1 kΩ series resistors and drives 0.4 µA into the metering board's 100 kΩ (§6). R_OVP takes that in.
  - After the lead wrap and a new survey, the trip may move to 48 kV by changing R_OVP to 1.37 kΩ (2.3534 V, 48.0 kV true) and R_BUSOVP to 174 kΩ (§7). Never go higher: the feedthrough (SST KT44581) is rated at 50 kV, and X-ray output climbs steeply above 40 kV.
- Bus OVP, the independent backstop: it trips when V_bus > 31.46 V + 0.278 V per mA of I_MON. It reads the LM5116 output through its own divider (R_BUSOVP 158 kΩ over 11 kΩ). It compares that with a threshold summed from the 2.5 V reference (22.1 kΩ) and the buffered I_MON (100 kΩ), on its own comparator into the same latch. It shares no part with the HV divider, the TIA or HV_MON. (Values as sent to the board build; `hv-inverter/README.md` has the fitted ones.)
  - Why it follows the load: at a given bus, the CW output falls with current (droop plus ballast, 0.392 kV/mA). A fixed bus limit low enough to hold the no-load output under 44 kV would hold the 20 mA output to about 37 kV, short of the -40 kV target. Adding I_MON makes the trip follow the output: at every current it sits at about 43.3-43.4 kV ideal output (6 × 230 × V_bus − 0.392 kV/mA × I).
  - So if HV_MON fails low (open divider string, dead TIA) and the kV loop drives the bus up, this trip latches before the output passes 44 kV, at any load.
  - Margin in normal running: 40 kV needs a bus of 29.0 V at 0 mA, 31.8 V at 10 mA and 34.7 V at 20 mA, about 2.5-2.9 V below the trip.
  - If I_MON fails low, the threshold falls and the supply trips (fail safe). If I_MON reads above 28 mA, the hard over-current trip latches.
  - A sudden plasma dropout at high current (20 mA to 0) leaves the bus high for a moment. The output rises toward the no-load value and the OVP or bus OVP latches. That is a nuisance trip, not a hazard; the firmware retries after 2 s as it does after an arc.
- The LM5116 ceiling (the bus at Vc = 0, set by R_CEIL) stays at 35.2 V, down from the 43 V maximum duty.
  - It is the bound for a double fault (HV_MON low and I_MON reading high at the same time): 6 × 230 × 35.2 V = 48.6 kV ideal with no load (47.9 kV on the sim's light-load slope), under the 50 kV feedthrough rating.
  - At 20 mA the ceiling allows about 41.1 kV, so -40 kV is reachable across 10-20 mA.
  - A bus that runs away to the 43 V maximum duty trips the bus OVP at any I_MON below the 28 mA hard over-current trip.
  - At bring-up step 3, measure the no-load kV per bus volt on the dummy load (the resonant tank can add gain above the 230 turns ratio). If it comes out above 1.38 kV/V, scale the R_BUSOVP threshold and the R_CEIL ceiling voltage down by the same factor (a smaller R_BUSOVP, a **larger** R_CEIL resistor). With f = 1.38 ÷ the measured value, in kΩ: R_BUSOVP = 169 × f − 11 (round down) and R_CEIL = 1 ÷ (0.2899 × f − 0.1466) (round up). Do not scale the resistors by f.
- Hard over-current: I_MON > 2.8 V (28 mA). This is the backstop if the I_LIMIT loop is stuck.
- Auxiliary UVLO.
- The latch is held clear while HV_ENABLE is low (HV_ENABLE drives its active-low CLR), so FAULT reads inactive before the firmware enables again after an arc, as `INTERFACES.md` requires. It cannot clear while HV_ENABLE stays high.

**Aux supplies:** 48 V → 12 V buck → 5 V LDO. The 2.5 V reference comes from a TL431-class shunt.

## 4. Cockcroft-Walton multiplier

Decided: N = 3 stages, half-wave, negative output.
- C = 2700 pF per capacitor: 6 × TDK UHV-6A, 30 kV DC.
- 6 × 2CL2030H diodes (30 kV, 200 mA, 80 ns).
- f = 30 kHz.

**Hand calculation at I = 20 mA**

$$\frac{I}{fC} = \frac{0.02}{30\,000 \cdot 2.7\,\text{nF}} = 246.9\ \text{V}$$

$$\Delta V_{droop} = \frac{I}{fC}\left(\frac{2N^3}{3} + \frac{N^2}{2} - \frac{N}{6}\right) = 246.9 \cdot 22 = 5.43\ \text{kV}$$

$$\delta V_{ripple,pp} = \frac{I}{fC}\cdot\frac{N(N+1)}{2} = 246.9 \cdot 6 = 1.48\ \text{kV}$$

For -50 kV at the cathode at 20 mA, the CW top must sit at 50 + 0.02·98.7k = 51.97 kV. That needs

$$6V_{pk} - 5.43 - V_{diodes} = 51.97 \;\Rightarrow\; V_{pk} \approx 9.65\ \text{kV}$$

which means a bus of about 42 V.

**ngspice** (`hv-inverter/sim/cw/`; diodes modelled with 60 Ω series resistance, 100 Ω winding resistance):

| Case | Vpk | CW out | Cathode | Ripple p-p | Load | Max cap V | Max diode V |
|---|---|---|---|---|---|---|---|
| Full load (`cw_full_load`) | 9.68 kV | 52.23 kV | 50.24 kV | 1.41 kV (2.7 %) | 20.1 mA | 16.9 kV | 18.6 kV |
| Worst stress: bus above ceiling, light load (`cw_light_load`) | 10.12 kV | 59.82 kV | 59.58 kV | 0.20 kV | 2.4 mA | 19.9 kV | 20.1 kV |
| Arc: cathode shorted by 1 Ω at full output (`cw_arc`) | 9.68 kV | 52.22 kV before the arc | — | — | 0.534 A peak | — | — |

The simulated droop plus ripple (6 × 9.68 = 58.08 kV ideal, less 52.23 kV: 5.85 kV) agrees with the hand calculation (5.43 kV) within 8 %; the rest is the diode drops and the 60 Ω diode resistance in the model.

**Derating** (target ≤ 70 % of rating at the worst case):

| Part | Rating | Worst case | Use |
|---|---|---|---|
| UHV-6A capacitor | 30 kV DC | 19.9 kV | 66 % |
| 2CL2030H diode, reverse | 30 kV | 20.1 kV | 67 % |
| 2CL2030H diode, average current | 200 mA | 20 mA | 10 % |
| Ballast MOF 470 Ω 3 W (each of 210) | 350 V, 3 W | 248 V (arc at the 50 kV design corner) / 0.19 W (20 mA) | 71 % / 6 % (63 % under the 44 kV trip) |
| Divider CRHV2512 100 MΩ (each of 30) | 3 kV, 1 W | 2.0 kV / 40 mW at 60 kV | 67 % / 4 % |
| Bleeder CRHV2512 100 MΩ (10 per cap) | 3 kV | 2.0 kV | 66 % |

## 5. Ballast resistor (hv-ballast board, in oil)

Decided: 210 × 470 Ω 3 W metal-oxide film (MOF3WS-470Ω, LCSC C121824) in series = **98.7 kΩ**, on its own PCB strip in oil between the CW top (B3) and the cathode node (the HV cable's end in oil; placement in `fusor/cad/boards.md`).
- Normal running: 20 mA × 98.7 kΩ = 1.97 kV drop and 39.5 W of heat (0.19 W per part) into the oil.
  - About 38.7 L of oil (tank 650 × 290 mm at 215 mm deep, 40.5 L gross less 1.8 L displaced; `fusor/cad/boards.md`) holds about 63 kJ/K, so the ballast alone warms it by about 1.1 K in a 30-minute run at full current, before any wall loss.
  - Oil-temperature interlock: a KSD301 bimetal switch, normally closed, opening at 60 °C, bolted to the outside of the tank wall below the oil line (it reads the oil through the steel, and its leads never enter the tank) and wired in series in INTERLOCK_LOOP. It needs no electronics and works with the MCU removed. (INTERFACES.md has no temperature input, so there is no oil-temperature reading; add one there if wanted.)
- On an arc the cathode end falls to earth and the full CW voltage sits across the string. At the 50 kV design corner that is 52.2 kV / 210 = 248 V per part, 71 % of 350 V, a hair over the 70 % target; accepted, because it lasts about 90 µs and the trips hold the CW top to about 46 kV (219 V, 63 %) in the F1 build.
  - Peak current: 52.2 kV / 98.7 kΩ = 0.53 A (the sim gives 0.534 A).
  - Energy: on an arc the whole column discharges through the ballast. All six caps hold about 2.7 J at the 50 kV design corner (1.5 J at the 44 kV trip), almost all of it into the ballast: about 12.7 mJ per part (7 mJ at 44 kV). The arc gap itself takes 9.6×10⁻⁵ J in the sim with a 1 Ω arc.
  - The MOF datasheet gives no single-pulse energy rating. Bring-up step 4 measures the string's resistance before and after the dump tests; a shift over 1 % means the parts are being stressed and the string is replaced with a longer one.
- Rejected:
  - 1 kΩ MOF parts, because 150 parts would each see 350 V, 100 % of rating, on an arc.
  - 1 kV-rated glass-glaze parts (RI40), because they come only in values far too high for 100 kΩ without thousands of parts.
- Cable: the HV cable from the cathode node to the fusor feedthrough is unballasted. At about 150 pF/m, 1.5 m gives 225 pF, and ½·225 pF·(50 kV)² = 0.28 J goes straight into an arc. Keep the cable ≤ 1.5 m.
- A flashover upstream of the ballast (a CW node or B3 to the tank wall) is not limited by it: the column dumps through the diodes in nanoseconds and can pass the 2CL2030H's surge rating. Accepted risk: the gap rules (§8, `tank_layout.py`) make it unlikely, the leads are short, and the BOM carries 2 spare diodes. After any such flashover, check every diode's reverse leakage before the next power-up.

## 6. Metering (hv-metering board, in oil)

**HV_MON**
- 30 × 100 MΩ CRHV2512 (3 kV, 1 W) in series = 3 GΩ from the cathode node (the ballast output) to the bottom node MON_HV, so HV_MON reads the cathode voltage, after the ballast drop.
  - At 60 kV: 20 µA and 2.0 kV per part. At 50 kV: 16.7 µA.
- MON_HV leaves the oil on a shielded cable to the hv-inverter TIA (virtual ground, Rf = 150 kΩ, so 60 kV gives 3.0 V).
- On the metering board, MON_HV also has:
  - 100 kΩ to earth. If the cable is unplugged, the node sits at 20 µA × 100 kΩ = 2 V, not at kilovolts. With the cable plugged in, the two 1 kΩ series resistors to the TIA's virtual ground leave about 40 mV on the node at 60 kV, so this resistor takes 0.4 µA, 2 % of the divider current: HV_MON reads 2 % low (scale 0.980). R_OVP (§3, §7) and the firmware calibration take it in.
  - A 90 V gas-discharge tube (GDT) to earth, then 1 kΩ in series, then an SMBJ5.0CA TVS to earth at the connector.
- Accuracy: the CRHV2512 is ±1 % and ±100 ppm/°C, with a voltage coefficient of a few ppm/V. Calibrate once against a borrowed HV probe, or the 1.00 % mark, and store the factor in firmware.

**I_MON**
- 100 Ω (2 × 200 Ω 1 W in parallel) from COM, the CW low end and secondary low end, to earth.
  - The load current returns through it with COM positive: 30 mA gives 3.0 V, 20 mA gives 2.0 V.
- The bleeders close inside the ladder (each sits across its own cap), so they add nothing on the shunt. The divider current does cross it on its way back to COM: 16.7 µA at 50 kV gives 1.7 mV, 0.08 % of 20 mA, small enough to leave in.
- Protection: a 90 V GDT across the shunt. A flashover that bypasses the ballast (B3 to the tank wall) drives kiloamp, nanosecond current through this loop; the GDT clamps it. Then 1 kΩ in series and an SMBJ5.0CA at the output.
  - An arc at the cathode (0.53 A through the ballast) puts 53 V on the shunt: below the GDT, and absorbed by the 1 kΩ and TVS.
- Earth: COM's shunt return, the tank, the HV-cable shield and the fusor chamber meet at the one earth stud on the tank. The controller's single earth point is the same stud, as INTERFACES sets.

## 7. Bleeders, discharge path and earthing

**Bleeders**
- 1 GΩ across each of the six CW caps: the `cw-bleeder` board, 10 × 100 MΩ CRHV2512 in series, 2.0 kV per part at the worst case.
- τ = 2.7 nF × 1 GΩ = 2.7 s, so a cap left on its own falls below 1 % of its voltage in 12.4 s.
- The divider (3 GΩ) also bleeds the output column. That column is 0.9 nF with 3 GΩ of bleeders across it, so with the divider in parallel τ = 1.35 s. With every bleeder open the divider alone gives 2.7 s, and a good set takes HV_MON from 20 to 1 kV in about 4 s. One open bleeder makes that about 9 s, though the first part of the fall still looks fast, so the pass mark is 5 s or less (`fusor/BUILD.md` s.2).

**Dump**
Decided: a spring-closed earthing contact in oil on the cathode node (the ballast output, where the HV cable ends in oil and the divider top connects).
- It is held open by a 24 V solenoid powered from the interlock loop, mounted on the lid above the oil and driving the contact through an insulating rod. The open gap is ≥ 40 mm in oil, the same as the tank-wall clearance.
- Any opening of the loop (door, key, either of the two E-stops (one at the cage, one at the operator station on the 3 m line), oil temperature, vacuum, or loss of 24 V) lets the spring earth the cathode at once.
- The CW then dumps through the ballast, the same event as the `cw_arc` sim: 0.53 A peak, τ = 0.9 nF × 98.7 kΩ ≈ 90 µs, up to 1.5 J into the ballast at the 44 kV trip (2.7 J at the 50 kV design corner, §5).
- The same opening of the loop also:
  - de-energises K1 on the controller, which drops HV_ENABLE to the inverter;
  - through K1's second contact, drops the 24 V coil of the mains contactor feeding the SE-1000-48.

So three independent means remove or earth the HV: inverter disable, mains off, and the dump. None of them needs the MCU.

**Voltage limit (OVP)**
The hardware OVP on the hv-inverter board latches off at HV_MON > 2.159 V, i.e. 44.0 kV true (HV_MON reads 2 % low, §6). The load-compensated bus OVP backs it at about 43.4 kV ideal output, and the 35.2 V bus ceiling bounds a double fault at 48.6 kV (§3).
- It is set by one resistor, R_OVP, in the divider from the 2.5 V reference: 22 kΩ to ground, R_OVP to the reference.
  - R_OVP = 3.48 kΩ gives 2.1586 V (44.0 kV), the setting as built.
  - R_OVP = 1.37 kΩ gives 2.3534 V (48.0 kV). Fit it only after the lead wrap is on and a new radiation survey passes, and change R_BUSOVP to 174 kΩ with it (bus trip 34.4 V + 0.30 V/mA, about 47.5 kV with no load; above about 3 mA the 35.2 V ceiling is the lower bound).
- Nothing above 48 kV: the feedthrough is rated at 50 kV, and X-ray dose rises steeply above 40 kV.
- The firmware limit on HV_SETPOINT should sit at or below the same value; the hardware trip is the one that counts.

**Manual earthing**
- A grounding hook (bare copper hook on a 1 m insulating pole, braided lead to the earth stud) hangs at the fusor.
- Rule: hook the feedthrough and the tank bushing before touching anything, every time.
- The written procedure belongs to `fusor/safety.md`.

## 8. Clearance and creepage

**In oil**
Transformer oil breaks down at about 12 kV/mm in the standard 2.5 mm gap test for new, dry oil. Design stresses are kept at or below about 1/6 of that, 2 kV/mm across any oil gap; the layout uses 1.5 kV/mm.

| Location | Voltage | Distance | Stress |
|---|---|---|---|
| B3 / ballast / cathode node to tank wall (gap) | 60 kV worst | ≥ 40 mm | 1.5 kV/mm |
| Between adjacent CW stage nodes (gap) | 2 Vpk ≈ 20 kV | ≥ 20 mm | 1.0 kV/mm |
| Along G10/FR4 surfaces (creepage), all HV boards and supports | 60 kV worst | ≥ 1 mm per kV: every support from an HV item to earth ≥ 60 mm | ≤ 1 kV/mm |
| Divider string, along the board | 60 kV over ≥ 270 mm of chain | — | 0.22 kV/mm |
| Divider part, across one 2512 body | 2 kV over 6.3 mm | — | 0.32 kV/mm |
| Ballast rows (arc case) | 15 parts × 248 V = 3.7 kV | ≥ 8 mm with a routed slot | 0.5 kV/mm |
| Transformer: secondary sections to core/primary (in oil) | 9.9 kV | ≥ 10 mm, Kapton + oil | ≤ 1 kV/mm |
| Dump contact, open | 52 kV | ≥ 40 mm | 1.3 kV/mm |

**In air**
- No node of the HV supply above 48 V is in air except the HV cable (rated ≥ 60 kV DC, X-ray-type or silicone test-lead cable) and the feedthrough.
- The neutron board's detector bias (≤ 2 kV, ≤ 10 µA, a few mJ stored) is in air, with ≥ 10 mm slotted creepage on its board.
- Between the controller's field and logic domains: ≥ 8 mm creepage with a routed slot under each isolator.
  - The two domains share one earth in normal running. The isolation keeps a flashover transient (earth bounce of kilovolts for microseconds) out of the MCU and USB.

**Oil handling**
- Clean transformer oil (mineral or natural ester). Degas under rough vacuum before first power. Keep moisture out with a desiccant breather.
- Boards going in oil are washed, baked and conformal-coated (or not coated at all; never partly coated, which traps bubbles).

**Layout in oil**
Item envelopes, which end of each sits at HV, a suggested arrangement and the smallest tank that holds it are in `fusor/cad/boards.md`. `fusor/pcb/tank_layout.py` checks that arrangement against the gap rules above (every pair of items not wired together, all four walls, the floor, the oil cover, the 60 mm support creepage and the 650 × 290 × 250 mm tank as built) and prints PASS or each violation. It passes with the HV items 65-70 mm up on G10 standoffs and the oil 215 mm deep.

The HV cable must keep its full insulation from the fusor feedthrough through the bushing into the oil, ending ≥ 50 mm below the surface (the same cover as any node over 30 kV): the tank's head space is air.

## 9. Costs (from `fusor/BOM.csv`)

The HV chain's dear items:
- the 48 V PSU;
- six 30 kV capacitors;
- six 30 kV diodes;
- the transformer core (two Ferroxcube U93/76/30-3C94 halves);
- about 39 L of transformer oil (three 20 L drums, the third for top-ups).

`fusor/BOM.csv` carries every price with its source URL and the date the page was opened. FX is the Bank of Canada USD/CAD for 2026-12-14 (1.4428).

Cheaper capacitor option, a builder's choice: generic 30 kV CCG81-type doorknob capacitors sold by hobby suppliers cost a fraction of TDK UHV parts, but their ratings are unverified. Use them only after a 1-hour hipot at 1.5× working voltage in oil.

## 10. Alternatives behind the same interface

Any commercial negative-polarity 50-60 kV, ≥ 20 mA supply with 0-10 V program inputs and monitor outputs can replace the inverter, transformer and CW. The hv-inverter board's J_CTRL pinout, scaled to INTERFACES, is the adapter point. Keep the ballast, the metering board and the dump contact either way.

## 11. Bring-up order (hardware is not built yet)

1. Inverter board alone on a current-limited 48 V bench supply with a dummy primary load. Check the SG3525A dead time, the FET gates and the latch trips.
2. Transformer in oil, CW out, the 10 MΩ dummy load (L1 in `fusor/BUILD.md` s.2), the bus capped at 10 V by a jumper on Vc (about 14 kV, about 20 W in the load). Find the resonance; set the bridge frequency just below it.
3. Change to the 100 MΩ load (L2) and raise the setpoint step by step to 40 kV, checking HV_MON against the 1000:1 probe (up to 36 kV). Then test the latches, with the controller unplugged and V_SP from a bench source: ramp the setpoint until one latches. The bus OVP should latch first, at about 42.6-43.4 kV on the calibrated HV_MON reading; the pass mark is a latch between 42 and 44.5 kV. Test the HV_MON OVP by injection before there is any HV: transformer primary leads off, divider cable unplugged, HV_ENABLE on (the latch is held clear while it is low), and a negative bench source through 150 kΩ into the inverter's J_MON MON_HV pin. It must latch at 2.159 ± 0.01 V on HV_MON. Do this test before step 2. Then take the bench source off and refit the primary leads and the divider cable before any HV. With the divider cable off, HV_MON reads 0 and the output runs up to the bus trip. Never go to -50 kV: the trips sit at 43-44 kV and the feedthrough is rated at 50 kV. Also measure the no-load kV per bus volt here, for R_BUSOVP and R_CEIL (§3). The full procedure is `fusor/BUILD.md` s.2.
4. Run arc tests through the dump contact. Check that FAULT latches and that the firmware's retry after 2 s works.
5. Only then, the fusor.

Every step behind the full interlock loop, per `fusor/safety.md`.

## Decided (summary)
- Decided: SE-1000-48 bus PSU (SE-600-48 as the budget option).
- Decided: LM5116 buck pre-regulator plus a fixed 30 kHz SG3525A/IR2110 full bridge; the output is set by the bus voltage.
- Decided: UU93 transformer (3C94, N87 as an alternative), Np 4 : Ns 920.
- Decided: 3-stage half-wave negative CW with 6 × UHV-6A 2700 pF 30 kV capacitors and 6 × 2CL2030H diodes.
- Decided: ballast 210 × 470 Ω 3 W MOF (98.7 kΩ) on its own board in oil.
- Decided: HV_MON divider 30 × 100 MΩ CRHV2512 (3 GΩ) into a 150 kΩ TIA. I_MON shunt 100 Ω.
- Decided: bleeders 1 GΩ per cap (10 × 100 MΩ).
- Decided: dump contact on the cathode side of the ballast, spring-closed and solenoid-held-open from the interlock loop. Mains contactor on K1's second contact.
- Decided: OVP at 44.0 kV true (R_OVP 3.48 kΩ, allowing for HV_MON reading 2 % low; 48 kV after the lead wrap and a new survey, R_OVP 1.37 kΩ and R_BUSOVP 174 kΩ), hard over-current trip at 28 mA, bridge OCP at 50 A, all latched; the latch is held clear while HV_ENABLE is low.
- Decided: a load-compensated bus OVP (V_bus > 31.46 V + 0.278 V/mA) as the backstop for a failed HV_MON, in place of a fixed low bus limit that would have blocked -40 kV at 20 mA. The bus ceiling stays at 35.2 V as the double-fault bound (48.6 kV).
- Decided: the transformer core sits on G10 brackets and is never earthed (§3); buck inductor ≥ 35 A saturation current.
- Decided: the HV items sit ≥ 60 mm up on G10 standoffs (creepage at 1 mm/kV), oil 215 mm deep, three 20 L drums.

## Review

**Part 1** (an Opus agent that did not build this; it read HV-DESIGN, the in-oil board folders, `tank_layout.py`, `cad/boards.md`, `safety.md` and INTERFACES). It found 2 blockers, 9 should-fix items and 2 groups of nits. What was done with each:

| # | Finding | Fix |
|---|---|---|
| 1 | T1 core tied to COM and listed at the earth star point: a path around the I_MON shunt that blinds the current limit and the 28 mA trip | Core on G10 brackets, never earthed; the only COM-earth path is the shunt and its GDT (§3, `cad/boards.md`) |
| 2 | HV_MON failing low let the loop sit at 48-49 kV with no trip | Load-compensated bus OVP (§3); ceiling kept at 35.2 V as the double-fault bound (48.6 kV) |
| 3 | The OVP fired at 44.9 kV because HV_MON reads 2 % low | R_OVP 3.48 kΩ (44.0 kV true), 1.37 kΩ for 48 kV; pass mark at bring-up (§7, §11) |
| 4 | -50 kV at 20 mA is out of reach under the bus limits | Spec restated: -40 kV at 10-20 mA, about 41 kV at most at 20 mA (§3, line 5) |
| 5 | The 48 V PSU runs at about 97 % | Stated; a 1.5 kW unit suggested (§2) |
| 6 | Buck inductor peak 29.4 A against a 25-28 A saturation rating | ≥ 35 A part (§3, `hv-inverter/README.md`) |
| 7 | Stored energy counted only the smoothing column | 2.7 J at the 50 kV corner, 1.5 J at 44 kV, 12.7 mJ per ballast part; MOF pulse check at bring-up (§5, §7) |
| 8 | Divider top at B3 in some files and at the cathode node in others | The cathode node everywhere (§6, `hv-metering/README.md`, `cad/boards.md`) |
| 9 | Supports shorter than 1 mm/kV creepage | HV items ≥ 60 mm up on G10; `tank_layout.py` now checks support creepage and the tank as built (§8) |
| 10 | Connector and feedthrough pins disagreed | One list: MON_HV, MON_I, EARTH, SHIELD; the KSD301 moved outside the tank wall, so no oil-temperature wires cross it (`cad/boards.md`) |
| 11 | No surge limit into the diodes on a flashover before the ballast | Accepted risk with spare diodes and a leakage check after any flashover (§5); per-stage resistors would add droop and heat in oil |
| 12 | Bleeder current shown crossing the shunt | Corrected: the divider current crosses it, 1.7 mV (§6) |
| 13 | Nits: oil volume, 71 % ballast, 57.9 kV, oil stress limit, cable cover | Oil 38.7 L fill, three drums; 71 % accepted with a reason; 58.08 kV; 2 kV/mm limit, 1.5 kV/mm used; cable ≥ 50 mm under the oil (§4, §5, §8) |

**Part 2** (the three boards). A separate Opus agent reviewed each board from its files only (schematic, PCB, sims, README); it built none of them. Each board was then revised, and its README lists the fixes item by item. Summary:

| Board | Review found | Rev 2 fixes (details in the board README) | Left open, with the reason |
|---|---|---|---|
| hv-inverter | 6 critical, 10 should-fix | DC-block bank 100 µF PP (C59 + C73) in the sims; primary and return pours stitched on both layers; shunt return vias widened; FETs under the board on the aluminium box floor plus an SK 89/150 SA heatsink; a second shutdown channel (U22 in series with U4, Q12 pulls IR2110 SD); integrator anti-windup in the loop sims; Kelvin CSG net tie; snubbers, gate zeners and gate resistors; COM at the FET sources; L2 footprint checked; LM5116 ramp retuned (CRAMP 2.2 nF, RRAMP 121 k); bus bleeder | Per-layer necks on PRI_B/BR_RTN (temperature check at §11 step 3, wire strap if over 40 °C rise); 0.38-0.49 mm creepage at U11 pins (conformal coat); J5/J6 without clamps (internal link); buck compensation network not re-simulated (CRAMP and RRAMP were retuned, the 180k / 2.2n / 100p network was kept) |
| neutron | 3 critical, 11 should-fix | CSA front end moved next to J3 inside an F.Cu GND guard pour; 2.2 kΩ MELF and a 90 V GDT at the input; 3.3 nF 3 kV film coupling cap; independent bleeder; 16 × 75 MΩ divider; comparator hysteresis and holdoff on both channels; ripple bench with a real bound; low-leakage clamps and op-amps | Guard is two pours, not a closed ring; /TAP2 still 25 mm; uncoated creepage at the OVP level is met only by the coating gate; 12 mJ stored at 2 kV (bleed and shorting step in the README) |
| controller | 2 critical, 8 should-fix | CONTROLLER_ROW |

