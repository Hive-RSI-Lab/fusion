# Schematic review, probe-drv (P4)

Reviewer stance: hostile senior EE, report only. Nothing in the design was changed.
Sources: reports/schematic.pdf (regenerated), a netlist export (kicad/probe-drv.net, regenerated), reports/gate-erc.json, reports/netlist_audit.json, parts/parts.json, and vendor datasheets for LM5164, OPA455, OPA4388, INA149, TLV7022, ADS131M04 and DAC80501. The spec is DESIGN.md sections 4 and 5 and safety.md M6, plus the binding later changes: no GDT, an optocoupler-isolated J4 loop, +20 V needed only at 0.2 mA or less, and firmware handling of the VMID offsets and the ~5 uA divider current.

Result: **0 errors, 8 warnings.** I found nothing that stops bring-up outright. The worst items are abs-max margin on the LM5164 under a sheath touch, and the safe-state claims (a disabled OPA455 is not 0 V, and the DAC's zero code is -52.5 V).

## Inputs missing

- There is no `design/calcs.yaml` (there is no `design/` folder at all), so check_calcs was skipped.
- There is no `requirements.md`, so no build-mode tier applies.
- There is no `architecture/constraints.json`; only `kicad/constraints.json` exists.
- `parts/` holds only `parts.json` (LCSC metadata) and no per-part datasheet extracts. The datasheet values below come from vendor PDFs I fetched myself.
- **ERC 0/0 is weaker evidence than it looks.** 11 symbols have untyped or passive pins: AO3401A, BAV99, BNC, EL357N, MMBT3904, MMBTA92, the headers, the switch, USB-C and USBLC6. ERC cannot see driver conflicts or undriven inputs on those.
- **netlist_audit passes with 0 findings, so there were no pin findings to rule on.** Several of its checkers covered nothing: common_mode_inputs_checked=0, polarized_caps_checked=0, min_gain_loops_checked=0 and latch_enables_checked=0. So the INA149 common-mode range, U7's minimum-gain stability and the U14 latch enable were not machine-checked; I checked them by hand below.

## Findings, worst first

### W1. A sheath touch pumps VNEG toward the LM5164 abs-max (RATE-02)

Path: the -2 kV cathode, through the 200 k ballast, gives about 10 mA. That current runs from PROBE through R34 (1 k, 2 W) and R33 (1 k shunt) to VDRV, then through U7's output ESD diode to V- (VNEG).

That current goes into VNEG. The LM5164 is an inverting buck-boost with diode emulation and PFM, so it cannot sink current. VNEG has no fixed load: the 100k/1M dividers draw microamps, and the OPA455 quiescent current is about 3.2 mA for U7 and 1.5 mA for U9 when disabled. The datasheet gives typical and maximum values only, no minimum.

So VNEG runs negative until the drain matches the injection. With the clamp on PROBE at about -65..-72 V (D10 Vbr plus D9 Vf), it settles around -60..-63 V, and D7 (SMBJ58A) bounds it near -71 V.

U3's VIN-GND is 24 V - VNEG, which comes to 85..96 V against a **100 V abs-max**, only 4% margin at the D7 bound. A 24 V surge at the same moment (D2 clamps at about 38.9 V) takes it past 100 V. The input caps C14/C15/C16 are 250 V parts and are fine.

The arc transient at touch-down is not limited by the ballast, because the cable and sheath capacitance discharge through R34 alone. That can drive U7's output diode well above the 10 mA the OPA455 note (2) allows.

The doubts.md answer "16% at the tightest (rail on)" assumes the regulator holds VNEG while sinking. The LM5164 cannot do that. The question also names "R33/R32", but R32 is the DRV_EN pull-down; the 2 W resistor is R34.

### W2. A disabled OPA455 is not 0 V (CONC-05)

The OPA455 datasheet puts a disabled output at about 160 kOhm with the inputs still active. The VDRV load is R29 (100k bleed) in parallel with R26 (feedback, ~100k), R45 (1M) and the shunt path, about 55 kOhm in all. The disabled amplifier therefore still drives roughly 26% of its commanded voltage from about 45 kOhm.

At the -52.5 V code that is about -13 V on VDRV; at the +21 V code it is about +6 V. DESIGN.md says "A 100k bleed holds a disabled output near 0 V". That is wrong for this part. After a hardware trip the probe still sees tens of microamps and several volts. It is not a hazard at SELV, but the "trip means probe at 0 V" claim is false, and it corrupts any "driver off" current baseline.

### W3. The DAC80501Z zero code means -52.5 V on the probe (RATE-13, FW-08)

The Z variant powers up at zero scale. U7 computes VDRV = 29.48 x VDAC - 52.47, so the power-up code is full negative. DRV_EN is held off at reset (R32, R31), which is correct. However, nothing in hardware requires the DAC to be written before DRV_EN goes high. A firmware ordering bug or a brown-out restart puts -52.5 V on the probe at enable, and through W2 about -13 V even while the driver is disabled.

DESIGN.md says the DAC is "held at the -50 V code ... or above", but that is only a firmware promise. Firmware should write the 0 V code (about 1.78 V) before enabling, and P5 bring-up should test exactly that.

### W4. The DAC80501 resets with BUFF-GAIN=1 (CONC-14)

The GAIN register reset value is BUFF-GAIN=1 and REF-DIV=0, so the output span is 2 x 2.5 V = 0-5 V on the 5 V VDD. DESIGN.md and the U7 scaling assume 0-2.5 V. Until firmware clears BUFF-GAIN, every code gives twice the voltage. U7's output swing stops VDRV near +22.5 V, below the +26 V window, so this is a calibration and bring-up trap, not a hazard.

Note also that the DAC uses its internal reference, while U7's offset and the window thresholds use VREF (U5 REF5025). The two references drift independently, and the error is multiplied by 29.5.

### W5. TVS leakage sits inside the LOW-range measurement (new: protection leakage on a sense node)

D9 (SMBJ26A) and D10 (SMBJ58A) are on PROBE, after the shunt, so their reverse leakage is measured as probe current. SMBJ-family IR is specified up to about 1 uA at VRWM; my datasheet value is unverified. At -50 V, D10 sits at 86% of its VRWM, and leakage rises steeply with temperature.

The firmware subtracts the probe divider's ~5 uA, but not this current, and it changes with voltage. Against the 0.1 uA floor the LOW range is not trustworthy at the sweep ends. The doubts' low_range_floor answer (ilo_off ±6 uA calibration) covers offset, not a voltage-dependent leakage. Calibrate leakage against voltage with the probe disconnected, or say in the spec that the floor holds only mid-sweep.

### W6. INA149 V+ on raw +24 V (RATE-02)

U10 V+ is on +24V, after Q1 and D2 SMBJ24A. D2 clamps at about 38.9 V (unverified): under the INA149's 40 V abs-max (3% margin) but over its 36 V operating maximum. Every other part on +24V is rated 60 V or more. U10 is the weak point on that rail during a surge.

### W7. 74LVC1G74 S#D driven by a 10 ms RC (RATE-05)

TRIP_SD is the TLV7022 open-drain output with R55 100k / C53 100 nF to 3V3. S#D therefore moves at milliseconds per volt, far beyond the LVC transition-rate limit (about 10 ns/V from memory). The input sits in its linear region on each release, which can oscillate internally and draw supply current.

The effect is benign here. The latch powers up set (TRIP_SD starts low with C53 empty), so HWTRIP starts low and the driver starts disabled, which is good. A set S#D overrides CP. Trip delay: the comparator has to discharge C53 through its output, which is fast (tens of microseconds at most). It is a quality issue; a Schmitt buffer or a smaller C would remove it.

### W8. The decision log and the schematic disagree on the U11 supply (CONC-14)

log/decided.jsonl records the OPA4388 (U11) on 5 V; the schematic powers it from +3V3. On 3V3 it works: the supply range is 2.5-5.5 V, the VMID common mode is about 2.2 V inside a rail-to-rail input, the outputs swing within 20 mV of the rails into 10k, and the ADS131M04 inputs stay inside AVDD. Any headroom analysis that assumed 5 V is stale, though, and the record should match the hardware.

## Focus items checked and found correct

- **Hardware VPROBE latch.** U13 TLV7022 compares VPD_C with TH_HI (1.544 V, about +26.1 V at the probe) on side A and with TH_LO (0.565 V, about -56.5 V) on side B; the open-drain outputs are wired-OR onto TRIP_SD. TRIP_SD drives U14 S#D low, so ~Q (HWTRIP) goes low. U8 then computes DRV_ED = HWTRIP AND DRV_EN, so U7 is disabled without firmware. Clear: FAULT_CLR (IO9, R56 pull-down) rising clocks D=GND, so ~Q goes high, and only if TRIP_SD has been released. R#D is tied high. The TLV7022 is Hi-Z at POR and the latch powers up tripped. Both thresholds sit inside the TVS clamp levels (+29.6 V, -65 V), so the window trips before the TVS conducts. This matches DESIGN.md line 117.
- **NEG_EN and DRV_EN off at reset.** R14 100k pulls NEG_EN down through the Q-stage, and R32 100k pulls DRV_EN down. R31 10k holds DRV_ED low until U8 is powered. The OPA455 E/D has a 1 uA internal pull-up, which R31 overrides (10 mV). E/D Com = GND is within the 7 V limit. The LM5164 EN thresholds work out to 13.3 V when on and 4 V at start, against 1.5/1.4 V thresholds: OK. I did not verify the ESP32-S3 IO5/IO6 strap and reset pull states against a datasheet (see OPEN).
- **Shunt amplifier common mode.** The INA149 CM range is about -198..+222 V at VS=24 V, and the VDRV/VSHB range is -52.5..+21 V: OK. REF is V12 (78L12). The REF sink at a +21 V CM is about 45 uA against the 98 uA R38 load, so the V12 net still sources: OK. U9 (OPA455 follower, input through R35 10k) isolates the shunt from the INA's input resistance.
- **Current clamp polarity.** U12 OUTA (CLP_A) feeds D12 with its K on CLP_A and A on DRV_IN. This pulls DRV_IN down for the positive (+9 mA) limit. OUTB (CLP_B) feeds D13 with its A on CLP_B and K on DRV_IN, pulling DRV_IN up. The direction is right for each sense. A side effect: because CLP_A cannot go below 0 V, the sourcing clamp can lower VDRV only to about -35 V. That is enough for the clamp, but note it in the clamp analysis. The doubts' "7 links right" stands.
- **Opamp stability with capacitive loads.** U7: noise gain 29.5 with 6.5 MHz GBW gives about 220 kHz crossover, and the cable is isolated by R33 + R34 (2 k), so the 200 pF CLOAD limit is not reached. The clamp loop crosses at about 23 kHz, well below U7's. U9 drives only U10 and R-loads. The U11/U12 outputs see 1.5k (ADC RC) or 10k series. VMID has no direct capacitor. Acceptable.
- **Abs-max on the other ICs.** U3: BST cap C17 2.2 nF (window 1.5-2.5 nF), FB 1.2 V, RON 499k (tON about 2.6 us, about 273 kHz), VNEG = -55.6 V. U7/U9: VS = 24 + 55.6 = 79.6 V against 160 V. U15 ADS131M04: inputs through 1.5k from 3V3 opamps, within -1.6 V..AVDD+0.3 V. U13: inputs from a 3V3 divider, 7 V tolerant. U6/U5: 5 V. Q3 MMBTA92 sees about 80 V Vce off, rated 300 V. VNEG_MON goes to about -0.17 V at -72 V VNEG, a negligible current.
- **Polarity.** Q1 AO3401A reverse-polarity PFET (D on the fuse side, S on +24V, zener D1 10 V G-S) is right. D2, D5, D6 and D7 are oriented correctly. D3 SS36 catch diode is right. D16 is anti-parallel to the loop opto LED. The D9/D10 anti-series pair is right.
- **Protection under a -2 kV touch.** This is the electrical path and current only; spacing and marking belong to layout review. The current is ballast-limited to 10 mA. The D10/D9 clamp at about -65..-72 V dissipates about 0.7 W during the fault, inside the SMBJ steady rating for the time glow-ctl takes to trip (the duration is not specified anywhere; see OPEN). R34 sees about 0.1 W (fine), and the injection into VNEG is W1. Without the GDT (removed on purpose) the arc's leading edge has to be absorbed by the SMBJs through R34; the 600 W pulse rating covers a cable discharge of tens of millijoules. R42's voltage rating on PROBE was not confirmed.
- **Interfaces.** USB-C: CC 5.1k pull-downs, 22R series, USBLC6 ESD. VBUS does not feed a power rail. The ESP32 straps are fine (IO0 has a pull-up and button, IO3/45/46 are NC, EN has an RC). The J4 loop opto has LOOP_RTN isolated as intended, an emitter-follower output with a 10k/100 nF filter and a 74LVC1G17 buffer, and a safe-low default. This assumes the standard EL357N pinout (1 A, 2 K, 3 E, 4 C).
- **Decoupling.** Every IC supply pin has a local capacitor in the netlist. VNEG decoupling is all 100 V parts. The REF5025 output C29 10 uF is a 10 V 0603 part; DC-bias derating is fine at 2.5 V.

## Verdicts on doubts.md

| Doubt | Board's verdict | Review |
|---|---|---|
| vneg_fault_pulldown | 16% margin, "rail on" | **Rejected.** It assumes the regulator sinks; the real margin is about 4% (W1), and the R32 reference is the wrong part. |
| tvs_standoff | +4% | Stands for standoff, but leakage near VRWM was not considered (W5). |
| low_range_floor | firmware cal ±6 uA | Partial. It covers offset, not voltage-dependent TVS leakage (W5). |
| current_clamp_polarity | right | Confirmed. |
| vneg_enable_levels | answered | Confirmed (13.3 V on, 4 V at start). |
| neg_snubber_power | R12 DNP | Accepted. R12 is DNP in parts.json. Check that the BOM tooling honours the field. |
| lib.ground_ties | LOOP_RTN justified | Confirmed against the binding opto change. |

## Domain checklists applied

- power.md: rail abs-max, EN/FB/BST/RON, input/output caps, reverse polarity, surge.
- mcu.md: straps, reset defaults, EN RC, boot button.
- connector.md: J3 probe, J4 loop, USB-C pin use.
- interface-usb.md: CC, ESD, series R, VBUS handling.
