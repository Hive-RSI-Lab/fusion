# glow-paschen: design

This demo measures the Paschen curve: the voltage at which a gas breaks down between two flat electrodes, as a function of pressure × gap ($pd$).
- **The rig.** A glass tube about 300 mm long, closed by two aluminium end plates, holds two 40 mm disc electrodes 10 or 20 mm apart. A rotary-vane pump takes it down to a few pascals. A needle valve and a solenoid let air, argon or helium back in, a pulse at a time. A 0-2 kV module ramps the voltage on the anode until the gas breaks down.
- **What it measures:**
  - the breakdown voltage $V_b$ at each pressure, a few shots per point, for air, argon and helium, and for two gaps;
  - the Paschen minimum of each gas, and the constants $A$, $B$ and $\gamma$ fitted to the curve;
  - the steady glow's voltage and current (the normal-glow region), and what the discharge looks like: cathode dark space, negative glow, Faraday dark space, positive column.

The reactor question it answers at bench scale: how much voltage does it take to break down a neutral gas? A tokamak starts every pulse this way. The loop voltage from the central solenoid has to drive a Townsend avalanche in the prefill gas before any plasma exists, and the prefill pressure is picked with Paschen's law in mind (`../README.md`, *burn-through* [^iter]). The fusor in `../../fusor/` runs a glow discharge in the same pressure range.

Safety is in `safety.md`, written first. This file is the single spec for the CAD (`cad/`), the board (`pcb/glow-ctl/`), the firmware (`sw/firmware/`) and the host software (`sw/host/`).

## 1. Physics and ranges

**Townsend breakdown.** An electron crossing the gap makes $e^{\alpha d}-1$ ions on the way, where $\alpha = A p\, e^{-B p/E}$ is the first Townsend coefficient. Each ion that hits the cathode frees $\gamma$ new electrons. The discharge becomes self-sustaining when $\gamma\,(e^{\alpha d}-1) = 1$, which in a uniform field $E = V/d$ gives Paschen's law:

$$V_b = \frac{B\,pd}{\ln(A\,pd) - \ln\ln(1 + 1/\gamma)}$$

$V_b$ has a minimum at $pd_{min} = e\,\ln(1+1/\gamma)/A$. To the right of it, more collisions mean each electron gains less energy between them and $V_b$ rises roughly linearly with $pd$. To the left, too few collisions happen in the gap and $V_b$ climbs steeply.

**Reference values** (Chen, Table 2.1 for the minima, Table 4.1 for $A$ and $B$ [^chen]):

| Gas | $V_{b,min}$ (V) | $pd_{min}$ (Torr·cm) | $A$ (1/(cm·Torr)) | $B$ (V/(cm·Torr)) |
|---|---|---|---|---|
| Air | 327 | 0.567 | 15 | 365 |
| Argon | 137 | 0.9 | 12 | 180 |
| Helium | 156 | 4.0 | 3 | 34 |

**What the 2 kV module reaches.** Putting the table's $A$ and $B$ into the formula, with $\gamma$ set so the model's minimum lands at the measured $pd_{min}$ (air 0.046, argon 0.019, helium 0.012), gives this (`sw/host/glow_host/paschen.py`; volts, rounded; — means above 2 kV):

| Gas, gap | 10 Pa | 30 Pa | 100 Pa | 300 Pa | 1 kPa | 3 kPa | Minimum at |
|---|---|---|---|---|---|---|---|
| Air, 10 mm | — | 1080 | 210 | 350 | 760 | 1750 | 76 Pa |
| Air, 20 mm | — | 210 | 280 | 530 | 1280 | — | 38 Pa |
| Argon, 10 mm | — | — | 170 | 210 | 430 | 960 | 120 Pa |
| Argon, 20 mm | — | 260 | 180 | 310 | 710 | 1650 | 60 Pa |
| Helium, 10 mm | — | — | — | 180 | 160 | 280 | 533 Pa |
| Helium, 20 mm | — | — | — | 140 | 220 | 450 | 267 Pa |

- **The model's minimum is too low.** With these constants the formula's own minimum is 207 V for air, against the measured 327 V. A single $A$, $B$ pair fits only part of the curve, which is a known limit of the simple model. The host fits $A$, $B$ and $\gamma$ to each gas's own data and reports the measured minimum separately (§6).
- **Coverage.** Both gaps cross the minimum of all three gases inside the pump's floor (a few pascals) and the 3 kPa fill limit (`safety.md`, H5). Air and argon pass 1.9 kV on the right branch inside that window (the host stops a sweep at points the table predicts above 1.9 kV, a margin under the 2 kV module); helium's right branch stays under 500 V there, so its curve is shorter.
- **The left branch.** Below the minimum, the gas prefers the longest path it can find, and the formula assumes a uniform field between infinite plates. The discs nearly fill the bore (3 mm gap to the glass) and their stems are sleeved in glass, so the only path from anode to cathode runs through the gap region. Even so, left-branch points are lower bounds; the camera or the photodiode (§4) shows where the glow sits.
- **Statistical lag.** Breakdown waits for a seed electron (from cosmic rays and background radioactivity), so a fast ramp overshoots. The firmware ramps at 50 V/s by default (at most 100 V/s), takes several shots per point and waits between them (§5); the host reports the mean and the spread.
- **Pressure gauge.** A Pirani gauge measures heat loss through the gas, so its reading depends on the gas. It is calibrated for air/N2; argon and helium readings are corrected with the maker's factors (§2), and the correction's uncertainty goes into every reported $pd$.

**Glow region.** After breakdown the discharge settles to a normal glow at a sustaining voltage well under $V_b$ (a few hundred volts), with the current set by the ballast: $I = (V_{out} - V_{glow})/R_b$. At 5 mA (the default limit) the 200 kΩ ballast drops 1000 V, so the module sits near 1.3-1.5 kV.

## 2. Chamber and gas line

| Part | Value | Basis |
|---|---|---|
| Tube | Borosilicate glass, 50-51 mm OD (the priced stock is 51 × 2.0 mm, 47 mm ID), about 2 mm wall, 300 mm long, ends cut square, ground flat and fire-polished | Decided: long enough to see the positive column at a 20 mm gap and at higher pressure; volume about 0.5 L |
| End plates | 6061 aluminium, 100 × 100 × 12 mm. The grounded plate has a blind M6 hole for the cathode stem (from inside, so it is not a leak path) and one 1/4 NPT port; the anode plate has a plain 6.5 mm hole for the anode stem and carries the HV lead | Flat faces, no O-ring groove needed |
| Seals | 3 mm silicone sheet gaskets, 60 mm OD, 44 mm ID, between each tube end and its plate | Atmospheric pressure presses the plates on once pumped: about 20 kg on each (`safety.md`, H2) |
| Tie rods | 4 × M6 nylon 6/6 threaded rods on an 80 mm square, nuts and washers both ends, tightened evenly by hand | Nylon so the rods do not bridge the HV plate to the grounded one; they only hold the stack together at atmosphere |
| Electrodes | Two aluminium discs, 40 mm diameter, 8 mm thick, edges rounded to 2 mm radius, each with a blind M6 hole in the centre of the back, drilled 6.5 mm deep (5 mm of thread on the stem, 1.5 mm of metal left at the face) | Close to the bore so the long path is blocked; rounded edges keep the field uniform at the rim |
| Stems | M6 stainless threaded rod, 153 mm (cathode) and 170 mm (anode), both fixed, sleeved in 8 mm OD borosilicate tube to the back of the disc. The cathode stem screws into the grounded plate's blind hole against a lock nut. The anode stem passes through its plate and is sealed outside by a nut on an M6 bonded (Dowty) washer, with vacuum grease or thread sealant on the thread under the nut | The gap is set with the chamber open by glass spacers on the anode stem between the plate and the disc's sleeve: none for 20 mm, one 10 mm for 10 mm, 5 + 10 mm for 5 mm (`cad/README.md`). Only that stack sets the gap: the outside nut pulls the disc back onto it and cannot change it. Check it with the slotted printed gauge block, measure with calipers and enter the gap in the host run |
| Port | One 1/4 NPT hole in the grounded plate, 12 mm below centre, with a 1/4 NPT male to KF16 adapter (PTFE tape) to a KF16 cross | The bore leaves no room for three ports inside the seal. At 12 mm the port's edge is 3.1 mm inside the gasket's bore and 2 mm of metal is left to the stem hole |
| KF16 cross | Under the cover: the Pirani gauge on one arm, a blank with the KF earth lug on the second, a KF16 bellows hose on the third. The hose leaves through the slot in the rim to a second KF16 cross on a printed stand beside the base, which carries the manual isolation valve (pump), the gas inlet and the vent valve | Every valve is worked with the cover on: the cover never has to come off while the tube is under vacuum (`safety.md`, H2) |
| Vent | A 1/4 NPT needle valve with an inlet filter on the stand's third arm | Lets room air in slowly, with the cover on |
| Pump | Two-stage rotary-vane pump with an oil-mist filter, 1/4 SAE flare inlet, a flare-to-KF16 adapter and a vacuum hose to the isolation valve | The fusor's pump (`../../fusor/BOM.csv`) is the same class |
| Gas inlet | Cylinder (Ar or He) → cylinder regulator at its lowest setting → a 0-15 psi second-stage regulator (Dwyer MPR1-1) set to 20 kPa gauge (3 psi) → 35 kPa (5 psi) relief valve, which stays shut at that setting → quarter-turn ball valve tee (cylinder or room air through a particulate filter) → needle valve → 24 V normally closed solenoid → KF16 cross | `safety.md`, H3-H5. Air runs take room air through the tee. Decided: a cheap welding regulator plus a small 0-15 psi regulator, because a lab regulator with a 0-15 psig range costs over CAD 1,500 |
| Pressure gauge | Thyracont VCP63MV Pirani transducer, DN16 ISO-KF, 0-10 V analog output, 24 V supply | See *Pirani gauge* below |

**Pressure sweep.** A sweep goes up in pressure:
1. Pump to base with the isolation valve open; close it. Watch the rise for 2 min (the leak and outgassing rate; the host logs it).
2. For argon or helium, flush: admit to about 1 kPa, pump out, three times.
3. At each point, the firmware admits gas in pulses until the gauge reads the target, waits 10 s for it to settle, then takes the shots.
4. Pump out at the end.

A sweep down (pumping between points) needs a pump-side solenoid; the board's second solenoid output is there for it, but the first build uses the manual valve.

**Pirani gauge.** Thyracont VCP63MV [^vcp]:
- **Supply and connector:** 15-30 V DC, at most 1.5 W at 24 V, on a 6-pin Hirschmann plug: pin 1 identification (3.0 kΩ to ground), pin 2 signal 0-10 V, pin 3 signal ground, pin 4 supply, pin 5 supply ground, pin 6 shield. The load on the signal must be at least 10 kΩ.
- **Characteristic:** $p\,[\text{mbar}] = 10^{\,U - 5.5}$, from 5×10⁻⁴ mbar (2.2 V) to 1000 mbar (8.5 V). The output reads 1.4 V under range and below 0.5 V when the gauge is faulty. Response under 200 ms. Allow 5 min to stabilise after a big pressure change.
- **Accuracy (N2 and air):** 10 % of reading from 0.01 to 10 mbar (1 Pa to 1 kPa), about 30 % from 10 to 1000 mbar. Repeatability 5 %.
- **Other gases:** the maker's factors (Ar 1.6, He 1.0) hold only below 0.1 mbar (10 Pa). Above that, a Pirani's reading in argon or helium departs from the true pressure in a way the maker does not tabulate.

So air is the reference curve: the whole sweep sits inside the gauge's 10 % band up to 1 kPa. For argon and helium, the host records the air-equivalent reading, applies the gauge model (the maker's factor below 10 Pa, the plant's estimate above it), and marks every point above 10 Pa as `pirani_uncorrected`: the shape and the minimum's voltage are good, the minimum's $pd$ is not. Decided: the board takes a second, gas-independent gauge (§4.1, CH4) so a capacitance diaphragm gauge with a 0-10 V linear output can be added later. The host then uses it for every point and keeps the Pirani for the base pressure. That gauge is not in the first BOM (it costs several times the rest of the rig); `BOM.csv` lists it as the upgrade.

## 3. HV chain

| Part | Value | Notes |
|---|---|---|
| Module | Analog Technologies AHV24V2KV10MAW: 24 V ± 1 V in, 0-2 kV at 10 mA out, $V_{out} = 400 \times V_{CTRL}$ for CTRL 0-5 V, 5 V ± 1 % reference out, SDN off below 0.8 V and on when open or above 1.2 V, rise 50 ms (200 V to 1800 V), fall 100 ms (1800 V to 200 V into 200 kΩ), CTRL bandwidth 12 Hz, 82 × 55 × 28 mm [^ahv] | GND is both the 24 V return and the HV return [^ahv] |
| Bleeder | 20 MΩ, 10 × 2 MΩ in series, each ≥ 0.5 W and ≥ 350 V, across the module output | 100 µA at 2 kV. Never removed |
| Dump | Normally closed HV reed relay (≥ 3 kV across the open contact), 24 V coil, in series with 100 kΩ 2 W HV resistor, from the module output to earth | The coil is fed from the module's switched 24 V through the board's dump driver, so it closes whenever the module's power goes |
| Ballast | 200 kΩ, ≥ 25 W, ≥ 3 kV in total: 4 × 51 kΩ 10 W thick-film or wirewound power resistors in series (204 kΩ) on an aluminium heatsink plate. The plate stands on 50 mm nylon standoffs with nylon screws, at least 50 mm from every earthed part, and counts as live: the resistor nearest the module has up to 2 kV between its terminals and its case, more than most such parts are rated for. Alternative: a resistor with a stated case insulation (dielectric strength) of at least 3 kV may sit on an earthed plate | Decided: 200 kΩ, not 100 kΩ, because the module's minimum load is 200 kΩ (2 kV at 10 mA) and its datasheet says a short at the output must be avoided [^ahv]; a dead short across the gap then draws 10 mA at most. 5 W at the 5 mA default. The exact value is measured and entered in firmware config |
| HV dividers | Two, on the board's HV area: OUT (module output, before the ballast) and ANODE (after it). Each 200 MΩ top (a string of HV chip or axial resistors, ≥ 3 kV in total, ≤ 100 ppm/K) and 100 kΩ bottom: 2001:1, so 2 kV reads 1.0 V. The bottoms return to VMID, a buffered 1.000 V, not to ground, and the ADC reads each bottom node against VMID: the reading is $V_{HV}/2001$ for either polarity | 10 µA each at 2 kV. Decided: bipolar, so the same board runs `../mirror-probe/`'s negative module; for this demo the nodes sit between 1.0 and 2.0 V. Each bottom node has a clamp to the ADC rails through 1 kΩ, so an open top leaves it at VMID and reads zero |
| Earth | The grounded end plate, the enclosure base, board GND and module GND to one earth stud | `safety.md`, *HV rules* 5 |

**Current.** The module has no current monitor. The gap current comes from the two dividers:

$$I_{gap} = \frac{V_{OUT} - V_{ANODE}}{R_b} - \frac{V_{ANODE}}{R_{div}}$$

The second term is the anode divider's own 10 µA at 2 kV. At 1 mA the ballast drops 200 V, a tenth of full scale; the ADC (§4) resolves it to well under 1 µA. Before breakdown $I_{gap}$ reads zero (the dark current is nanoamps); the firmware's offset calibration at arm zeroes it.

**Stored energy.** The datasheet's fall time (1800 V to 200 V in 100 ms into 200 kΩ, that is $2.2\,\tau$) gives $\tau \approx 45$ ms and an output capacitance near 0.23 µF: 0.46 J at 2 kV. The firmware's `decay` command measures it at bring-up (§5), and the value goes here.

## 4. Board (`pcb/glow-ctl/`)

Supply: 24 V DC from the certified supply on a 2-pin pluggable terminal block, through reverse-polarity protection, a 3 A fuse and a TVS. Rails:
- 5 V buck, about 1 A, for the DAC, the analog buffers and the relay logic.
- 3.3 V LDO for the logic and the ADC.
- The ADC's internal reference (1.2 V).

**Microcontroller.** ESP32-S3-WROOM-1-N8, as in `../hts-coil/`. Native USB on GPIO 19/20 (USB-C, data only; the board runs from 24 V) for the host link and the console. Boot and reset buttons.

**Board layout.** Everything above 50 V (the two divider tops and their HV entries) sits in a marked HV area at one edge, with at least 10 mm creepage to low-voltage copper, routed slots under the divider strings, and conformal coating (`safety.md`). The board lives inside the HV enclosure.

### 4.1 Signals

| Block | Parts | Notes |
|---|---|---|
| Voltage setpoint | 16-bit SPI DAC with an internal 2.5 V reference and gain 2 (e.g. DAC80501, 0-5.0 V on 5 V) → 1 kΩ → J_HVM CTRL, with a 100 kΩ pull-down and a clamp to 5 V at the connector | 5.0 V = 2000 V, so the DAC's full scale is the 2 kV cap. 1 LSB = 0.03 V of HV. Powers up at zero |
| Module shutdown | SDN held low by an NMOS whose gate is pulled up to 3.3 V (SDN_HOLD). Firmware drives SDN_HOLD low to let the module run. The watchdog's timeout also pulls the gate high | `safety.md`, *Shutdown pin*. A reset, a dead ESP or a watchdog timeout holds the module off |
| Interlock relay | 24 V coil relay (≥ 3 A contacts) that switches the module's 24 V. Coil: +24 V → arm loop (J_LOOP: key, lid reed, E-stop in series) → coil → low-side NMOS gated by ARM_EN AND WDOG_OK. The contact feeds J_LIDB, the lid's positive-opening switch, which returns on J_HVM VPS | The board can drop it but cannot hold it with the loop open. The relay's 24 V side after the lid switch is VPS |
| VPS sense | VPS → divider → ESP ADC (VPS_MON) | Reads 24 V only with the relay closed and the lid switch closed |
| HV-live lamp | 24 V lamp on J_LAMP, fed straight from VPS | On whenever the module has power, independent of firmware |
| Dump driver | Low-side NMOS on the dump relay coil, fed from VPS, gated by DUMP_EN AND WDOG_OK, with a flyback diode | Energised = dump open. No VPS means the dump is closed |
| Divider buffers | The two divider bottoms, each through 1 kΩ and the clamp, into a low-bias op-amp follower (e.g. OPA2391, pA bias) and an RC anti-alias (about 1 kHz). VMID: a 1.000 V reference node (e.g. a 2.048 V reference halved by a 0.1 % pair) buffered by a third low-bias follower that can sink and source 50 µA; it feeds both divider bottoms and, Kelvin-routed, the negative inputs of CH0 and CH1 | The ADC's input impedance would otherwise load the 100 kΩ bottom. With the bottoms on VMID the nodes span 0-2 V for ±2 kV, so single-supply parts read a negative module |
| Precision ADC | 6-channel simultaneous 24-bit delta-sigma, ±1.2 V (e.g. ADS131M06), 4 kSPS, on SPI with an 8.192 MHz oscillator: CH0 OUT divider and CH1 ANODE divider (each differential against VMID), CH2 Pirani (0-10 V through a 9:1 divider, 10 V reads 1.0 V, buffered), CH3 photodiode, CH4 second gauge (0-10 V, same front end), CH5 spare (to a test pad) | Simultaneous sampling so the ballast drop is not smeared by sample skew. Each gauge input's divider loads the gauge with at least 10 kΩ |
| Photodiode | A silicon PIN photodiode (e.g. BPW34) on a 2-wire shielded lead, looking at the gap through the glass, into a transimpedance amplifier (about 1 MΩ) | Sees breakdown independently of the current; also shows the glow brightness |
| Gauge supplies | 24 V to J_GAUGE through a 200 mA PTC fuse, to J_GAUGE2 through a 500 mA one | |
| Solenoid drivers ×2 | Low-side logic NMOS, flyback diode, 1 A PTC fuse, gated by SOLx_EN AND WDOG_OK | SOL1 is the gas inlet. SOL2 is spare (a pump-side valve or a UV seed LED) |
| Watchdog | A retriggerable monostable (e.g. 74LVC1G123), 100 ms, kicked by edges on WDOG_KICK. Its output WDOG_OK is low at power-up and after a timeout | `safety.md`, *Watchdog*. A timeout drops the interlock relay, closes the dump, holds SDN low and shuts both solenoids |
| Arm loop sense | J_LOOP's return, after the loop, through a divider and Schmitt trigger to LOOP_OK | HIGH when the loop is closed |
| Supply monitor | 24 V in → divider → ESP ADC (VIN_MON) | Arming needs 23-25 V (the module's input range) |
| Buzzer | Small magnetic buzzer with a driver | A beep at arm and at the start of every ramp |
| Buttons and LEDs | LEDs: power, armed (green), fault (red) | |

### 4.2 Connectors (off-board)

| Connector | Pins | Type |
|---|---|---|
| J_PWR | +24 V, 0 V | 2-pin pluggable terminal block |
| J_USB | USB-C | Data only |
| J_EARTH | Board GND to the earth stud | Ring-tongue tab or M4 screw terminal |
| J_HVM | VPS (switched 24 V), GND, SDN, CTRL, 5VR | 5-pin pluggable terminal block to the module's flying leads |
| J_HV_OUT | Module output (HV) into the OUT divider | HV-rated entry in the HV area: a soldered flying lead with strain relief or a header rated ≥ 3 kV |
| J_HV_AN | Anode (HV, after the ballast) into the ANODE divider | Same |
| J_DUMP | Dump relay coil + (VPS), coil − | 2-pin JST-XH |
| J_LOOP | Loop out, loop return | 2-pin JST-XH |
| J_LIDB | Relay contact out, lid switch return | 2-pin pluggable terminal block (carries the module's 1.2 A) |
| J_GAUGE | +24 V, 0 V, signal, signal ground, shield | 5-pin pluggable terminal block, wired to the Pirani's 6-pin plug (pin 1 left open) |
| J_GAUGE2 | +24 V, 0 V, signal, signal ground, shield | Same, for the optional capacitance gauge |
| J_SOL | SOL1 ±, SOL2 ± | 4-pin pluggable terminal block |
| J_PD | Photodiode anode, cathode, shield | 3-pin JST-XH |
| J_LAMP | Lamp +, lamp − | 2-pin JST-XH |

### 4.3 ESP32-S3 pin map

| GPIO | Signal | Dir |
|---|---|---|
| 1 | VIN_MON (ADC1) | in |
| 2 | VPS_MON (ADC1) | in |
| 4 | LOOP_OK | in |
| 5 | DUMP_EN | out |
| 6 | ARM_EN | out |
| 7 | SDN_HOLD | out |
| 8 | WDOG_KICK | out |
| 9 | WDOG_OK | in |
| 10 | ADC_CS | out |
| 11 | SPI MOSI | out |
| 12 | SPI SCLK | out |
| 13 | SPI MISO | in |
| 14 | ADC_DRDY | in |
| 15 | ADC_SYNC_RST | out |
| 16 | DAC_CS | out |
| 17 | SOL1_EN | out |
| 18 | SOL2_EN | out |
| 21 | BUZZER | out |
| 38 | LED_ARMED | out |
| 39 | LED_FAULT | out |
| 35, 36, 37, 40, 41, 42, 47, 48 | spare, brought to a test header | 35-37 only on the N8 (no PSRAM); on R8/R16V modules they carry the PSRAM bus |

Do not use: GPIO 0, 3, 45, 46 (strapping), 19/20 (USB), 26-34 (flash), or 43/44 (UART0 console, kept spare).

**Polarities:**
- SDN_HOLD has a pull-up: HIGH (or floating) holds the module off. Firmware drives it LOW to run.
- ARM_EN, DUMP_EN, SOL1_EN, SOL2_EN have pull-downs: HIGH turns the relay or valve on (dump open, valve open).
- WDOG_OK is HIGH while the watchdog is kicked; LOW at power-up and after a 100 ms gap.
- LOOP_OK is HIGH when the loop is closed.

## 5. Firmware (`sw/firmware/`)
- **Platform.** ESP-IDF v5.5.6, target esp32s3, laid out like `../hts-coil/sw/firmware/`:
  - `components/glow_core`: the controller, pure C with no IDF calls. Its limits are in `gc_config.h`, defaults in `gc_core.c`.
  - `components/glow_plant`: a model of the module, ballast, dividers, chamber, gas and gauge (§5, *Plant*) for host tests and the QEMU build.
  - `main/`: the IDF glue. `hal_esp.c` drives the board; `hal_sim.c` wires the controller to the plant when `CONFIG_GLOW_SIM` is set (the QEMU build).
  - `test/host`: Unity tests that wire the controller to the plant at 1 kHz. `fw.json` holds the six QEMU scenarios (arm, shot, trip-reset, loop-open, host-lost, fill-refused).
- **States.** SAFE (relay off, dump closed, SDN held) → ARMED (relay on, dump open, SDN still held, CTRL 0) → RAMP → after a breakdown, back to ARMED (a Paschen shot) or GLOW (a held discharge) → ARMED. FILL runs only from ARMED or SAFE with the module off. TRIP on any fault. After any reset that is not a normal power-on, it starts in TRIP (fault `reboot`).
- **Arming** needs: LOOP_OK, VIN 23-25 V, the gauge reading valid, no fault, no latched dump fault, OUT and ANODE under 50 V. The firmware closes ARM_EN, waits for VPS (fault `vps` if not there in 200 ms), opens the dump after 50 ms, and zeroes the divider offsets with SDN still held.
- **Tests the controller runs:**
  - `shot`: ramp from a start voltage (default 0) at the set rate (default 50 V/s, at most 100 V/s) until breakdown or the cap (default 2000 V). On breakdown, CTRL to 0 and SDN held at once, then a deionisation wait (default 5 s) before the next shot is accepted. The record holds $V_b$ (the highest ANODE reading in the 20 ms before detection), the time, the ramp rate and the pressure. No breakdown by the cap is reported as `no_breakdown` with the cap voltage.
  - `series`: N shots (default 5) at one pressure with the deionisation wait between them.
  - `glow`: ramp to breakdown, then hold the gap current at a setpoint (default 2 mA, at most the current limit) with a slow PI loop on CTRL, for at most the glow limit (default 60 s, at most 300 s). The record adds $V_{glow}$ and $I_{gap}$ at 10 Hz.
  - `fill`: admit gas in pulses (default 50 ms, at most 200 ms, at least 1 s apart) until the gauge reads the target pressure. Allowed only with the module held off and the gauge under 3 kPa; stops at the target, at 3 kPa, or after 50 pulses, whichever comes first (a gauge that reads low in argon or helium cannot keep the valve pulsing). The pressure checked is the larger of the Pirani reading times a fill factor for the gas (air 1.0, argon 2.6, helium 1.0; the Pirani under-reads argon above about 10 Pa) and the second gauge if fitted (`sw/README.md`).
  - `decay`: ramp to a set voltage (at most 1000 V) with the dump open, hold SDN and CTRL 0, and log OUT at 1 kHz for 10 s. The host fits τ and gives C as the charge that left, $\int (V_{OUT}/R_{parallel} + I_{gap})\,dt$, over the fall in OUT; with nothing on the anode that is $\tau / R_{parallel}$ ($R_{parallel}$: bleeder and two dividers, about 16.7 MΩ, τ about 3.8 s).
- **Breakdown detection.** On every ADC sample (4 kSPS): $I_{gap}$ above 200 µA for two samples in a row (a 1 % mismatch between the two dividers reads about 100 µA at 2 kV), or ANODE falling more than 15 % below its highest value in the last 20 ms. Either one counts.
- **Limits.** Each is a trip:
  - Setpoint at most 2000 V (the DAC's full scale), ramp at most 100 V/s.
  - Gap current above the limit (default 5 mA, settable to at most 10 mA) for 50 ms. In the first 300 ms after a breakdown the module's output is still falling and the current can pass the limit; the ballast holds it under 10 mA, so the trip is blanked for that time only.
  - Glow longer than the glow limit.
  - OUT more than 100 V from the setpoint for 500 ms with no breakdown (`track`: module fault, an open divider, or the dump closed).
  - ANODE over 100 V with OUT under 20 V for 5 ms, or ANODE above OUT by more than 20 V plus 25 % of ANODE for 20 ms, in any state (`div_open`: the OUT divider is open, so OUT reads low).
  - Dump test: every time the dump closes with OUT above 200 V, OUT and ANODE must fall below 50 V within 300 ms (the dump's τ is about 23 ms; the bleeder alone takes seconds). If not, fault `dump`, and arming and `reset` are refused until a power cycle.
  - LOOP_OK low, VPS lost while armed, VIN outside 22-26 V.
  - The ADC not reading for 20 ms (`adc`).
  - No command from the host for 3 s while the module is running (`host_lost`).
  - Pirani faulty (signal under 0.5 V or over 10.2 V; fault `gauge`).
- **Reset.** `reset` is accepted only when the cause has cleared, OUT and ANODE read under 50 V and no `dump` fault is latched. It returns to SAFE.
- **Watchdog.** Kicked every 10 ms only while the control loop runs. A stall over 100 ms drops everything in hardware.
- **Host link.** Newline-delimited JSON over USB serial (USB-Serial-JTAG), as in hts-coil:
  - a record at 10 Hz (state, fault, test, setpoint, OUT, ANODE, $I_{gap}$, pressure in pascals (the Pirani corrected for the gas by the gauge model, see Plant) and its raw volts, photodiode, VIN, VPS, loop and watchdog bits, shot count, lines lost on the board (`drops`)), one line per shot, and 1 kHz bursts during `decay` and for 200 ms around each breakdown;
  - commands in, one JSON object per line, e.g. `{"cmd":"shot","rate":50,"vmax":2000}`: `ping`, `arm`, `disarm`, `shot`, `series`, `glow`, `stop`, `fill`, `decay`, `set` (limits and calibration: ballast ohms 180000-230000, divider ratios 1800-2200, gauge gas, polarity; calibration, gas and polarity only while SAFE), `trip`, `reset`, `status`. Each command except `ping` gets `{"reply":..,"ok":..}` with an `err` text on refusal.
- **Plant.** The sim's model: the module as a first-order lag on CTRL (τ 23 ms rising) driving 0.23 µF; bleeder, dump, dividers and ballast as resistors; the gap breaks down when the anode voltage exceeds the Paschen voltage at the current $pd$ and gas, after a random lag (exponential, mean 0.2 s); the glow holds a sustaining voltage of about 300 V with a small positive slope; the chamber is 0.5 L with a leak of 0.05 Pa/s, and each solenoid pulse adds gas through the needle valve; the Pirani outputs the maker's characteristic for the true pressure divided by a gas factor (air 1; argon 1.6 and helium 1.0 up to 10 Pa, above it argon 1.6 + 0.4 log10(p/10 Pa) and helium 1.0 - 0.1 log10(p/10 Pa), a model and not maker data; the firmware's reported pressure inverts it); the second gauge, when enabled, outputs the true pressure linearly.

## 6. Host software (`sw/host/`)
- **Package.** `glow_host`, in Python:
  - `paschen.py`: the formula and the table in §1, which the tests check against this file;
  - `gauge.py`: the Pirani characteristic (volts to pascals) and the gas correction factors, with their uncertainty;
  - `link.py`: serial, TCP or `exec:` (the sim);
  - `log.py`: every line from the board into a JSONL run log, with CSV export of the records, shots and bursts;
  - `analysis.py`: groups shots by pressure, takes the mean and spread of $V_b$ per point, fits $B$ and $c = \ln A - \ln\ln(1+1/\gamma)$ to $V_b(pd)$ by least squares (only that combination of $A$ and $\gamma$ enters the curve, so the two cannot be separated; $A$ is quoted for the table's $\gamma$) on the right branch and around the minimum (left-branch points can be excluded), finds the measured minimum by a local parabola, fits τ and C from a `decay` burst, and compares with Chen's table;
  - `plot.py`: writes the Paschen curve as a standalone SVG (measured points with error bars, the fitted curve, Chen's minimum), no plotting library;
  - `cli.py`: `python3 -m glow_host run LINK` for typed commands; `sweep LINK --gas ar --gap 20 --from 20 --to 3000 --points 15 --shots 5` runs a whole sweep (fill, series, next point); `report LOG` prints the fit; `export LOG` writes the CSVs; `plot LOG` writes the SVG; `table` prints the table in §1.
- **Sim.** `sw/sim/` builds the controller and the plant into a desktop program, so the host runs with no board (`exec:` link).
- **Tests.** Python's unittest, standard library only: synthetic curves from the same formula with noise, and whole sweeps against the sim, where the fit has to land within 10 % of the plant's constants.

## 7. Mechanics (`cad/`)
Every part is drawn and placed in one bench frame (`cad/glow_cad/assembly.py`): x along the tube axis, z up, the bench top at z = 0, the base's front-left corner at the origin. `cad/build.sh` builds the parts, the assembly, drawings and renders, and runs the geometry checks (no two parts overlap, HV clearances, tube inside the enclosure, every printed part printable). See `cad/README.md`.

- **Base.** A 3 mm aluminium plate, 600 × 350 mm, on four rubber feet, with the earth stud near the board end. It carries everything at HV.
- **Enclosure.** A polycarbonate cover, 3 mm sheet, 600 × 350 × 250 mm outside, open at the bottom, sitting on the base in a printed rim. It lifts off, but only with the HV off and the tube vented: every valve is outside it. The lid reed's magnet and the D4NS actuator key are on the cover; the reed and the D4NS switch are on the base, at opposite corners. Two cable glands in the rim (24 V, USB, loop, solenoid); one slot with a grommet passes the KF16 bellows hose, which is clamped to the base just inside it so a pull on the hose does not reach the glass.
- **Chamber.** The tube stack (§2) lies along x, 120 mm above the base, in two printed PETG cradles with silicone pads, the grounded end plate toward the pump. The KF16 cross hangs off the grounded plate's port and is supported by a printed bracket. A ring lug under one of its KF clamps is wired to the earth stud, because PTFE tape on the 1/4 NPT thread is not a bond. The anode end plate is at least 50 mm from the cover and from any grounded part other than the tube.
- **Valve stand.** A printed stand on the bench at the low-x end, outside the cover: it holds the second cross, with the isolation valve toward the pump, the solenoid and gas needle valve on one side and the vent valve with its filter on the other.
- **HV module and ballast.** The module (82 × 55 × 28 mm) on four standoffs; the ballast's four resistors on a 6 mm aluminium heatsink plate, 150 × 100 mm, on 50 mm nylon standoffs, at least 50 mm from the polycarbonate and from every earthed part. The dump relay and bleeder on a small perfboard on standoffs beside the module. HV wire (silicone, ≥ 10 kV) from module to ballast to anode plate, with at least 30 mm from any grounded metal along its run, and at least 10 mm over the last 30 mm at each end, where it comes down to a terminal.
- **Board.** On four standoffs at the low-voltage end, its HV edge facing the module.
- **Control box.** A printed box outside the enclosure with the key switch and E-stop, on a cable to J_LOOP.
- **Gauge blocks.** Printed blocks, 5, 10 and 20 mm, with a slot for the stem, to check the gap the spacers set.
- **Catalogue.** `cad/glow_cad/catalog.py` records every bought part's dimensions, with sources, as in hts-coil.

[^iter]: [Plasma burn-through simulations using the DYON code and predictions for ITER, arXiv 1403.0380](https://arxiv.org/pdf/1403.0380)
[^chen]: [Chen, MS thesis, Auburn University, Tables 2.1 and 4.1](https://etd.auburn.edu/bitstream/handle/10415/5207/Chen_Thesis%205.13.2016.pdf?sequence=2)
[^vcp]: [Thyracont, VSP/VCP 0-10 V operating manual](https://thyracont-vacuum.com/download/243306)
[^ahv]: [Analog Technologies, AHV24V2KV10MAW datasheet](https://www.analogtechnologies.com/document/AHV24V2KV10MAW.pdf)
