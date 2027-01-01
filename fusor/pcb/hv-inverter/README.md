# hv-inverter (rev 2)

The board that turns the 48 V supply into the transformer primary drive for the fusor's HV stack, and holds the hardware trips. The spec is `fusor/pcb/README.md` ("hv-inverter") and `fusor/pcb/HV-DESIGN.md` §3. It sits in an earthed metal box in air, next to the oil tank.

Built with the pcb-flow module: `kicad/gen/root.py` → netlist → board_init → rules_gen → placement → route_auto → drc_routed → verify → fab_export → dfm.

Rev 2 is the revision after an independent review. It fixes six critical items (DC-block bank, primary/return copper, shunt returns, heatsinking, the second shutdown channel, anti-windup), the ten should-fix items and the doc mismatches, and adds a bus bleeder. The values that differ from `HV-DESIGN.md` and `pcb/README.md` are listed at the end ("Values that differ from the spec").

## What it does

- **Buck pre-regulator**: LM5116 (U11), Q5/Q6 IPP045N10N3G TO-220 FETs with 2.2 Ω gate resistors (R71/R72) and 15 V gate-source zeners, L2 10 µH flat-wire (FC-SE2920D-100M-60A, Isat 65 A), 2 mΩ sense (R34) read through a Kelvin net tie (NT1, net BK_CSG to U11 CSG), CRAMP 2.2 nF C0G (C37) with RRAMP 121 k (R64) to the 12 V VCC. Output: 48 V → 0-35.2 V bus (BUS). Its ceiling is the bus at Vc = 0, set by **R_CEIL** (R36). A local 100 nF 100 V (C74) sits at U11 pin 1.
- **Full bridge**: SG3525A (U12) at a fixed 30 kHz with about 1 µs dead time, 2× IR2110 (U13/U14, COM on BR_RTN), 4× IRFB4110 (Q7-Q10) with 10 Ω gate resistors and 15 V gate-source zeners, an RC snubber (4.7 Ω + 2.2 nF C0G) on each bridge node, and a **2 × 50 µF 600 V polypropylene DC-block bank (C59 + C73, 100 µF)** in series with the primary. The 2 mΩ bridge-return shunt (R49) is read through a Kelvin net tie (NT2, net OCP_K).
- **Bulk caps**: +48V has 4 × 470 µF 63 V electrolytics plus 6 × 100 µF 63 V polymers; BUS has 3 × 470 µF plus 6 × 100 µF polymers; 2.2 µF 100 V MLCCs at the FETs. The bus total is about 2.02 mF.
- **Bus bleeder**: R75 + R76, 2 × 4.7 kΩ 1 W in series from BUS to GND (9.4 kΩ, τ = 19 s on 2.02 mF; 0.13 W total at 35.2 V, 0.25 W at 48 V).
- **2.5 V reference**: TL431 (U3).
- **Setpoint path**: HV_SETPOINT and I_LIMIT PWM (1 kHz) are re-buffered by 74LVC1G17 (U6/U7), powered from the 2.5 V reference, then a 2-pole RC (10 k / 1 µF twice): V_SP = D × 2.5 V, I_SP = D × 2.0 V.
- **Control**: kV and mA integrators (TLV9062) with anti-windup: each integrator cap and its reset 2N7002 sit between the min-select node N and the amplifier's inverting input (KV_INV / MA_INV), as the loop sim models it. The diode min-select drives Vc, injected into the LM5116 FB summing node. The integrators are reset while HV_ENABLE is low.
- **Monitors**: HV_MON TIA (Rf 150 kΩ, 1 kΩ in series and a BAT54S clamp at the input; 20 µA → 3.0 V ideally, 2.938 V at 60 kV with hv-metering's 100 k DIV_LO leg, about 2 % low; the trips are set in true kV with this taken in). I_MON buffer.
- **Trips** (LM393 ×3) into one 74LVC1G74 latch (U20):

  | Trip | Threshold |
  |---|---|
  | OVP | HV_MON > 2.153 V (44.0 kV true) |
  | Bus OVP (load-compensated, own LM393) | V_bus > 31.4 V + 0.278 V/mA × I_MON |
  | OCP | bridge shunt > 100 mV (49.3 A) |
  | Hard OC | I_MON > 2.8 V |
  | Aux UVLO | 12 V rail low |

  The latch drives SHUT (SG3525A SHDN and LM5116 EN/SS, through U21), FAULT_n (2N7002 open drain), and, through Q12, the second channel (below). Its active-low CLR is HV_ENABLE, so it is held clear while enable is low.
- **HV_ENABLE, two channels**: two EL357N optos (U4, U22) with their LEDs in series between J_CTRL pins 11 and 12: **2 LEDs in series on this board** (U4 pin 1-2, then U22 pin 1-2). D2 (1N4148W) is antiparallel across pins 11-12 for reverse voltage, not in series.
  - Channel 1: U4 → HV_EN_N → U5 → HV_EN, which clears the latch and lets SHUT go low.
  - Channel 2: U22's transistor pulls the IR2110 SD pins (net SD) low to enable. Its emitter returns to GND through Q12 (2N7002), whose gate is the latch's clear output: when the latch is set Q12 turns off and SD goes high through the pull-ups, so a fault drops the bridge drivers through a part separate from U21. SD and HV_EN_N each have two pull-ups, so one open resistor does not enable anything.
- **Aux supply**: 48 → 12 V buck (LM5017, local 100 nF 100 V C75 at pin 2), then a 5 V LDO. The 12 V also goes out on J_CTRL pin 2 as +12V_F, through a PTC.

## The three set resistors (R_CEIL and R_BUSOVP labelled on the silkscreen; R_OVP's label had no free spot, find R51 by refdes)

| Label | Ref | Value | Sets |
|---|---|---|---|
| R_OVP | R51 | 3.48 kΩ (LCSC C2998120) | OVP 2.5 V × 22k/(22k + 3.48k) = 2.159 V; sim 2.153 V = 43.97 kV true. The only allowed later change is 1.37 kΩ (C22839, not fitted): 47.94 kV true (sim), after the lead shield is fitted and surveyed. |
| R_BUSOVP | R53 | 158 kΩ (C22883), over R54 11 kΩ | Bus OVP: 15.36 × (0.819 × 2.5 V + 0.181 × V_IMON) = 31.46 V + 0.278 V/mA (sim 31.38 / 34.16 / 36.94 V at 0 / 10 / 20 mA). It bounds the output with no part shared with the HV divider or the TIA. |
| R_CEIL | R36 | 6.98 kΩ (C2930122) | LM5116 ceiling at Vc = 0 with R35 100 k and R37 7.32 k: 35.22 V (hand), 35.17 V (sim), 48.2 kV in the loop model; the double-fault bound, under the 50 kV feedthrough rating. |

**Buck current limit** (LM5116 datasheet SNVS499I, hand calculation): RS 2 mΩ, CRAMP 2.2 nF, RRAMP 121 k to the 12 V VCC (VCCX = +12 V), giving (12 − 1) V / 121 k ≈ 91 µA plus the internal 25 µA ≈ 116 µA. That is between gm·VOUT/2 (88 µA, the minimum for D > 0.5 at 35 V) and gm·VOUT (176 µA). At a 34.7 V bus the inductor peak at the cycle limit is about 36 A minimum, 44 A typical, 52 A maximum, under L2's 65 A Isat. The 40 kV / 20 mA point needs about 27 A average and 29.3 A peak. The Kelvin tie removes rev1's 13 % sense error.

## Connectors (from the board's top-left corner, mm)

| Ref | Name | Position | What |
|---|---|---|---|
| J1 | J_48V + | (8, 20), left edge | +48 V in, M5 lug pad (10.6 mm, via-stitched) |
| J2 | J_48V − | (8, 46), left edge | GND, M5 lug pad |
| J3 | J_PRI A | (182, 45), right edge | primary, PRI_AC side (after the DC-block bank), M5 lug |
| J4 | J_PRI B | (182, 104), right edge | primary, PRI_B, M5 lug |
| J5 | J_CTRL | (48, 116.78), bottom edge | 2×10 IDC 2.54 mm shrouded (BH254V-20P) |
| J6 | J_MON | (96, 114.04), bottom edge | 4-pin 5.08 mm spring terminal (KF142V-5.08-4P): MON_HV, MON_I, EARTH (GND), SHIELD (open here; tied at the tank end only) |

J5 pins: 1 GND, 2 +12V_F, 3 HV_MON, 4 GND, 5 I_MON, 6 GND, 7 HV_SETPOINT, 8 I_LIMIT, 9 FAULT_n, 10 GND, 11 EN_LED_A, 12 EN_LED_K, 13-20 GND.

## Mechanical and heatsinking

- Outline **190 × 120 mm**, 2 layers, 2 oz copper, 1.6 mm FR4.
- 4 × M4 holes (8.6 mm pad, GND) at (4.65, 4.65), (185.35, 4.65), (185.35, 115.35), (4.65, 115.35).
- Tallest parts on top: C59/C73 (C3D, 46 mm), electrolytics (about 27 mm), L2 (21.0 mm max per the FANGCHENG drawing).
- **FETs**: Q5, Q6 and Q7-Q10 lie flat under the board, tab down, leads bent up 90° into the board. A B.Cu keepout rule area (`fet_body_*`) under each body keeps THT pads and back-side parts off it. Each tab is screwed to the **aluminium box floor** (≥ 3 mm, flat under the FET area) through a Sil-Pad 900S insulator and a Keystone 3049 shoulder washer: M3 screw up from under the floor, nut on top of the tab. The board stands on 8 mm M4 standoffs, which leaves about 3 mm over the washer and nut stack.
- **Heatsink**: a Fischer SK 89/150 SA (150 mm finned extrusion, 0.7 K/W quoted by the distributor[^sk89]) bolted with thermal grease to the outside of the box floor, under the FET region (x 44-130, y 16-56).

**Thermal budget** (full load, 40 kV / 20 mA; sink at 50 °C, i.e. about 25 W × 0.8 K/W over a 30 °C room):

| FET | Loss (hand) | RθJC | Sil-Pad 900S (50 psi) | Tj |
|---|---|---|---|---|
| Q5 buck high side | 8.6 W | 0.70 K/W | 2.90 K/W | 81 °C |
| Q6 buck low side | 2.0 W | 0.70 K/W | 2.90 K/W | 57 °C |
| Q7-Q10 bridge, each | 3.5 W | 0.41 K/W | 2.90 K/W | 62 °C |

RθJC is from the datasheet Pd (IPP045N10N3G 214 W, IRFB4110 370 W at 25 °C case, 175 °C Tj max); the pad value is Bergquist's TO-220 table[^sp900]. All are far under 175 °C.

**Mechanical parts** (not LCSC SMT; per board):

| Part | Qty | Source |
|---|---|---|
| Fischer SK 89/150 SA heatsink | 1 | [element14 4621499](https://my.element14.com/fischer-elektronik/sk-89-150-sa/heat-sink-150mm/dp/4621499) |
| Bergquist SP900S-0.009-00-104 TO-220 pad | 6 | [Digi-Key](https://www.digikey.ca/en/products/detail/bergquist/SP900S-0-009-00-104/307800) |
| Keystone 3049 shoulder washer | 6 | LCSC C3029533 (USD 0.1871, only 3 in stock) or [Digi-Key](https://www.digikey.com/en/products/detail/keystone-electronics/3049/40010) |
| M3 × 12 screw + M3 nut, M4 × 8 standoffs, M5 lug hardware | 6 / 4 / 4 | hardware stock |

- **Enclosure envelope**: inside 200 × 130 × 65 mm (board on 8 mm standoffs, 46 mm parts, 10 mm air over them), aluminium, floor ≥ 3 mm. Outside about 210 × 140 × 72 mm, plus the SK 89 under the floor (about 80 × 78.6 × 150 mm[^sk89]). Put J3/J4 toward the tank (primary run ≤ 0.3 m), J1/J2 and J5/J6 away from it. Not checked against the tank CAD.

## Sims (ngspice through `pcb-flow sim_run`; every `sim/*/sim_report.json` passes)

| Bench | Result |
|---|---|
| `sim/tia` | 30 kV → 1.469 V; 60 kV → 2.938 V; pole 1.07 kHz; rise 0.33 ms; input node within ±0.44 V |
| `sim/trips` trip_thresholds | OVP 2.153 V (43.97 kV); with 1.37 k 47.94 kV. Bus OVP 31.38 / 34.16 / 36.94 V (0.278 V/mA). HV_MON stuck at 0: trips at a 31.62 V bus. OCP 98.7 mV (49.3 A). Hard OC 2.792 V. UVLO 10.58 V. |
| `sim/trips` trip_latch | trips in 0.50 µs and holds; held clear while EN is low; re-arms on enable; enabling into a fault re-trips. SD (second channel) is 12 V with EN off, 0.35 V running, 12 V after the trip, 0.35 V after re-arm. |
| `sim/trips` trip_latch_u21stuck | the same with U21's SHUT output stuck low: SHUT stays 0 V, but the latch still drives SD to 12 V (bridge drivers off) through Q12. |
| `sim/primary` primary_bank | 100 µF bank (C59 + C73): 29.35 A RMS ripple, 4.6 V p-p on the bank (10 µF: 42.1 V p-p). Output ratio 1.014 against no cap (280 µF: 1.005). With 2 % duty imbalance the DC magnetizing current is 0.0095 A (19.5 A without the cap). Bank/leakage resonance 9.2 kHz (11.3 kHz low case), below 30 kHz. Model: 3 µH leakage, 100 µH magnetizing, 1.6 µF reflected secondary capacitance, CW load 1.2 Ω referred. |
| `sim/primary` primary_bus / _lag | the buck, the bus caps and the bridge together at 900 W: electrolytic 1.14 A RMS each, polymer 1.21 A, MLCC 1.75 A; bus ripple 33 mV p-p, spike 36.17 V; bank 29.4 A RMS; shunt peak 38.8 A. Detuned (5 µH, 0.8 Ω): electrolytic 1.82 A each, spike 36.58 V, shunt peak 40.1 A. |
| `sim/primary` input_caps | +48V electrolytics 1.11 / 1.47 A RMS each (rated 2.46 A); input ripple 4.4-6.7 mV; spike 48.54 V |
| `sim/loop` cv_light | enable to 40 kV: overshoot 0.0 % (limit 5 %), t90 76 ms, bus 29.8 V; bus OVP margin 1.71 V |
| `sim/loop` cv_heavy | overshoot 0.0 %, bus max 33.1 V; margin 2.88 V |
| `sim/loop` hold 0 / 10 / 20 mA | bus 29.7 / 31.8 / 33.9 V against 31.4 / 34.3 / 37.1 V bus OVP; margin 1.68 / 2.43 / 3.17 V |
| `sim/loop` cc_strike | strike at 40 kV: I_MON peaks 59 % over the 10 mA limit for a few ms, then the mA loop takes over; settles in 92 ms; no trip (margin 1.72 V) |
| `sim/loop` hvmon_fail | HV_MON stuck at 0: the bus OVP latches 43 ms after enable at 31.6 V; HV peaks at 39.3 kV; bridge off afterwards |
| `sim/loop` dropout | 20 mA at 40 kV, then the load drops to 0: the bus OVP latches 0.3 ms later (bus 34.0 V above the 0 mA threshold); HV peaks 41.3 kV; bridge off |
| `sim/loop` ceiling | latch disabled, setpoint at full: bus stops at 35.17 V, 48.2 kV |

The loop sims are an averaged model (bus → 230:1 transformer → 3-stage CW slope, source resistance from `sim/cw`), with the board's anti-windup integrator topology, the 2.02 mF bus, the 9.4 k bleeder and self-holding latch flags. The buck is a current source at 50 A/V of Vc above 1 V, clamped at 33.8 A average. `sim/cw` is unchanged.

**Latch on dropout** (by design): when the plasma goes out at high current the bus is above the 0 mA bus OVP threshold, so the bus OVP latches and the bridge stops. Firmware sees FAULT_n low and must drop and re-assert HV_ENABLE to restart. A dropout never restarts by itself.

## Decided

Rev 2:
- Decided: DC-block bank 2 × Faratronic C3D1U506KFAA382 (C783662: 50 µF 600 V DC PP, 28.7 A RMS and ESR 4.2 mΩ each, 42 × 35 × 46 mm)[^c3d] in parallel as C59 + C73 = 100 µF, rated 57.4 A RMS against 29.4 A in the sim. 100 µF rather than the review's 280 µF: the sim gives a 4.6 V p-p bank swing and a 1.4 % output loss against 280 µF's 0.5 %, and the DC blocking (0.0095 A) is the same. Rev1's pin map had shorted PRI_A to PRI_AC through the capacitor footprint (pins 1+2 and 3+4 are the two terminals); that is corrected.
- Decided: outline from 160 × 120 to 190 × 120 to fit the bank; H2/H3 to x 185.35, J3 to (182, 45), J4 to (182, 104).
- Decided: PRI_B runs on both layers (F.Cu x 99-106 and a B.Cu strip to J4), stitched by 41 vias (1.0/0.5 mm), by hand measure at least 7.1 mm on F.Cu plus about 8.5 mm on B.Cu in most slices; check_current finds an F.Cu neck of 3.8 mm at (104.6, 56.6) and the B.Cu strip cut by the +12V track at (107.4, 43.4) (see Status). BR_RTN is an F.Cu strip x 101.6-131, y 57.6-68 plus a B.Cu pour (PLANE_/BR_RTN_B, x 109.8-131, y 56.8-64) over its narrow part, joined by 20 stitching vias 0.8/0.4 mm; F + B copper is at least 9.3 mm in every vertical slice by hand measure (check_current, per layer: 3.5 mm F.Cu at (126.7, 61.2), 2.1 mm B.Cu at the pour's end via (110.1, 57.1)) (narrowest single layer: 5.2 mm F.Cu at the R49 pad, where the GND return pour starts at y 64.3).
- Decided: D6 (bootstrap diode) moved to (117.55, 54.8) rotated 270°, and the /A_VB, /A_LG, +12V and /PRI_A tracks that crossed the BR_RTN strip were rerouted around it (A_LG to Q8 on B.Cu at y 56.2, PRI_A on B.Cu at y 51.3). Before this the BR_RTN F.Cu pour was cut in two at x 116 and the Q8 side reached the shunt only through a 0.2 mm track. D6's silkscreen outline and refdes were removed for lack of room (its cathode is in the CPL rotation and the fab layer).
- Decided: the shunt returns: GND islands on B.Cu under R34 (40 vias, 0.9/0.5 mm) and R49 (30 vias), and Kelvin net ties NT1 (BK_CSG, U11 CSG to R34 pad 2) and NT2 (OCP_K, the OCP comparator reference to R49).
- Decided: FETs lie flat under the board on the box floor with a finned heatsink outside (see Mechanical). Rev1's clip-on heatsinks are gone.
- Decided: the second shutdown channel uses Q12 (2N7002) in U22's emitter, gated by the latch's clear output. U21 is no longer the only path from the latch to the bridge.
- Decided: anti-windup integrators (cap and reset FET between N and KV_INV / MA_INV), matching the loop model, so the board needed no deck change.
- Decided: IR2110 COM (U13/U14 pin 2) on BR_RTN, not GND, so the gate drive returns at the low-side sources.
- Decided: 15 V gate-source zeners (MMSZ5245B, D8-D13) on all six FETs; 2.2 Ω buck gate resistors (R71/R72); RC snubbers 4.7 Ω + 2.2 nF 100 V C0G (R73/C88, R74/C89) on the bridge nodes.
- Decided: 12 × 100 µF 63 V polymers (C76-C87), six on +48V and six on BUS, for ripple current.
- Decided: redundant pull-ups on SD and HV_EN_N. No SD readback: J5 has no spare pin (pins 13-20 are GND in the spec).
- Decided: L2 footprint checked against the FANGCHENG drawing[^l2] (land pattern 28.0 mm, pitch 10.43 mm, matching IND-SMD_3P-L27.9-W19.7-P10.43). The board's L2 courtyard was stale (it left out pads 1-2) and was rebuilt from the library (x 64.05-91.95, y 1.55-29.6); R75 moved to clear it.
- Decided: the U11 creepage exception (0.2 mm `package_ratings` inside its courtyard) stays: its 0.65 mm pitch puts VIN/HB/HO/SW next to low-voltage pins by TI's design; outside the courtyard the 0.6 mm HV rule holds.
- Decided: LM5116 slope compensation kept: RRAMP 121 k is sized for the 12 V VCC (see "Buck current limit"). The 180 k / 2.2 nF / 100 pF error-amp compensation is unchanged.
- Decided: local 100 nF 100 V (C74 at U11 pin 1, C75 at U1 pin 2).
- Decided: a 2 × 4.7 kΩ 1 W bus bleeder (R75, R76), so the bus discharges with the 48 V off (τ 19 s).

Kept from rev 1:
- Decided: IPP045N10N3G (UMW, C18209203) for Q5/Q6, IRFB4110PBF (C2650) for the bridge.
- Decided: L2 FC-SE2920D-100M-60A (C51940308), RS 2 mΩ, CRAMP 2.2 nF C0G, RRAMP 121 k.
- Decided: the bus OVP is load-compensated, on its own LM393 (U15B), sharing no part with the HV_MON path.
- Decided: R_OVP 3.48 k; R_CEIL is R36 (R35 100 k top, R37 7.32 k injects Vc).
- Decided: J1-J4 are bare M5 lug pads, `exclude_from_bom`, THT; hardware from stock.
- Decided: J_MON is a 4-pin 5.08 mm spring terminal, SHIELD open on this end.
- Decided: 2-layer 2 oz board (stackup 0.07 mm copper), power pours on F.Cu, solid GND on B.Cu; HV-side clearance 0.6 mm.
- Decided: exposed-pad thermal vias numbered as the EP (U1 pin 9, U11 pin 21), 0.81/0.30 mm, tented; U11 paste in three windows between the vias.
- Decided: the 12.5 mm radial electrolytic courtyard is one 6.5 mm radius circle.
- Decided: U11's support parts sit next to it; its pin escapes, the +48V feed, the aux buck, both bridge gate loops and the buck control nets are hand routes (`kicad/gen/hand_routes.py`); route_auto routes the rest.
- Decided: silkscreen by `silk_place` then `silk_fix`; refdes with no free spot are hidden (positions in the CPL and the assembly drawing). R_CEIL and R_BUSOVP have their own 0.8 mm labels; R_OVP's was removed (it overlapped). C19, C62 and D6 refdes are hidden.

## Values that differ from the spec (`HV-DESIGN.md` §3, `pcb/README.md`)

| Item | Spec | Board |
|---|---|---|
| DC-block cap | C59 10 µF film | C59 + C73, 2 × 50 µF 600 V PP (C3D1U506KFAA382, C783662) |
| Board outline | 160 × 120 mm | 190 × 120 mm |
| Holes H2 / H3 | x 155.35 | x 185.35 (y unchanged) |
| J3 / J4 | (153, 57) / (153, 75) | (182, 45) / (182, 104) |
| Bus ceiling | 35.5 V | 35.2 V (R36 6.98 k) |
| Ceiling resistor name | R2 | R36 (R_CEIL) |
| R_OVP | 3.0 k | 3.48 k (44.0 kV true with the 2 % low HV_MON) |
| Buck RS | 3 mΩ | 2 mΩ, Kelvin via NT1 |
| L2 | 28 A Isat part | FC-SE2920D-100M-60A, Isat 65 A |
| Bus OVP | fixed trip | load-compensated, 31.4 V + 0.278 V/mA, own LM393 |
| Primary RMS budget | 28 A | 30 A |
| Bus bleeder | none | 2 × 4.7 kΩ 1 W |
| Enable path | one opto | 2 EL357N LEDs in series (U4, U22), D2 antiparallel |
| Heatsinking | clip-on | box floor + Fischer SK 89/150 SA, Sil-Pad 900S, Keystone 3049 |

## Not verified

- No board has been built. Every number is from sims and hand calculation.
- FET losses and the thermal budget are hand calculations; the SK 89/150 SA's 0.7 K/W is a distributor figure (Buerklin lists a 0.4-1.3 K/W range by length and mounting); the SK 89 profile orientation in the envelope is not checked against Fischer's drawing. Check case temperatures at bring-up.
- The transformer leakage (3 µH, 5 µH in the detuned case) and the reflected load in `sim/primary` are model values, not measured.
- The LM5116 error-amp compensation (180 k / 2.2 nF / 100 pF) was not re-tuned for 2 mΩ; only the averaged loop model covers it, and it has no inner current loop. Check the buck step response at bring-up.
- The L2 core temperature at 27 A average (about 40 °C rise at 30 A RMS per the datasheet curve).
- At 40 kV / 20 mA the loop model needs 30 A average against 33.8 A at the minimum current limit: small margin at a low-end LM5116.
- The tank gain above 230:1 is unmeasured (HV-DESIGN §3 bring-up step 3).
- No sim covers the 10 % duty → V_SP check; by construction 0.25 V.
- The enable loop current with 2 board LEDs plus the controller's (hand calculation) and the EL357N CTR at that current were not checked against the controller board.
- The enclosure envelope is not checked against the tank CAD.
- LM393 comparators have no hysteresis (the latch makes this harmless); SG3525A is a 0-70 °C part.

## Status

Revision 2 (after the independent review), 2026-12-16:

- **DRC**: kicad-cli `pcb drc --refill-zones --severity-all --schematic-parity`: **0 violations, 0 unconnected, 0 parity**.
- **Fab**: `fab/hv-inverter_gerbers.zip` (12 files, newer than the board), `fab/BOM.csv` (77 lines, 217 parts), `fab/CPL.csv`. Parts kit USD 34.14 at LCSC qty-1 prices; PCB about USD 14 (order_quote estimate × 3.1, 1 oz; the 2 oz adder is not quoted).
- **Sims** (`sim_run`): loop, primary, tia and trips all pass their `.bounds.json`.
- **verify_all** exits 1. Its errors, none waived, and why they stay:
  - check_current, 4: the PRI_B and BR_RTN pours neck to 3.5-3.8 mm on F.Cu and 0-2.1 mm on B.Cu against 8.74 mm for 28 A. The checker judges each layer alone; both nets run on both layers with about 26 stitching vias, the "stitch both layers" option the review allowed, so the summed width is what carries the current. I did not attempt a relayout to 9 mm per layer. Open: a bench temperature check at 30 A, or a relayout.
  - check_decoupling, 1: U1 (LM5017 aux buck) pin 2 has no ≤ 1 µF ceramic within 7.5 mm of copper path: C75 (100 nF) reaches it over 11.2 mm and 2 vias, C8 (2.2 µF) sits 3.4 mm away. Open: move C75 next to pins 1-2 (a first try broke clearance to C8 and was reverted).
  - check_courtyard, 94: library 0603/0805/SOT footprints whose courtyards are smaller than their pads (a library fix, fpfix rule E); KiCad's own courtyard check passes.
  - check_route_style, 16: segments off the 45° grid; cosmetic.
  - check_esd, 9: J5/J6 lines leave the board with no TVS. J5 and J6 go only to the controller board inside the same box; open whether to add clamps or list them as internal.
  - check_creepage, 4: +48V to BK_UV at 0.38-0.40 mm and BK_HB to +12V at 0.49 mm, against IPC-2221 0.60 mm for 60-72 V. Under the U11 pins (0.65 mm pitch, so this cannot be met at the pads) and on the routes next to them. Open: conformal coat this area, or reroute the tracks.
- Decided (by the F3 owner, on the open items above):
  - Necks: keep the two-layer stitched pours. In the first 20 mA run on the fusor, read the PRI_B and BR_RTN neck temperatures with thermocouples fitted beforehand, from outside the cage; above 40 °C over ambient, solder a 2.5 mm² bare copper wire along each neck on B.Cu, pad to pad over the stitching vias.
  - Creepage under U11: conformal-coat the U11 area (IPC-2221 B4, coated, allows 0.13 mm at up to 100 V). The pin pitch makes 0.6 mm impossible at the pads anyway.
  - J5/J6: internal links to the controller in the same earthed box, no clamps on this board. The controller clamps its end of the link (U21 ESDA6V1-5SC6 on the J_HV signal lines, D32 SMAJ15A on +12V_F, D33/D34 PESD15VL1BA on EN_LED_A/K, R86 1k ahead of its FAULT input).
  - U1 pin 2 decoupling: C8 (2.2 µF) sits 3.4 mm away and C75 within 11.2 mm; accepted for the 12 V aux buck. If it rings at bring-up, tack a 100 nF 0603 across pins 1-2.
- **dfm_check** exits 1 on one item: the PRI_B zone sits 0.10 mm from Q10 pad 2, which is also PRI_B (the same net, a fill sliver, and no short).
- Revision-2 placement changes: D6 moved to (117.55, 54.8) and D11 to (120.2, 53.5), both at rot 270, clear of the FET bodies. The BK_CS Kelvin sense now runs from R34 pad 1 as its own 0.2 mm track; D9 joins it only through the pour.

[^sk89]: [element14: Fischer SK 89/150 SA, 80 × 78.6 × 150 mm, 0.7 °C/W](https://my.element14.com/fischer-elektronik/sk-89-150-sa/heat-sink-150mm/dp/4621499)
[^sp900]: [Bergquist Sil-Pad 900S datasheet (TO-220 thermal performance vs pressure)](https://www.farnell.com/datasheets/57348.pdf)
[^c3d]: [Faratronic C3D1U506KFAA382 datasheet (LCSC C783662)](https://datasheet.lcsc.com/datasheet/pdf/701c04a5fcf5e54456ef254a7c93dd54.pdf?productCode=C783662)
[^l2]: [FANGCHENG FC-SE2920D-100M-60A datasheet (LCSC C51940308)](https://datasheet.lcsc.com/datasheet/pdf/adf17460ed85cebfccfe5a2d6d29a39e.pdf?productCode=C51940308)
