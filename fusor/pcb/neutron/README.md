# neutron: He-3/BF3 counter front end, its bias, and a GM channel

One board in a die-cast aluminium box at the chamber. It takes +12 V from the
controller on J_CTL and sends back two 3.3 V pulse lines: NEUTRON_PULSE and
GM_PULSE. Spec: `fusor/pcb/README.md`, section "neutron".

This is revision 2. It is a re-layout after an independent review; the
changes are listed under "Review fixes".

## Function

- **Main bias, 0.86–2.0 kV.**
  - A UC3843 boost (U3, Q1) runs at 52 kHz, with a 1 mH inductor and an
    800 V DPAK FET. It makes VB1 (≤ 390 V; OVP through the FB pin).
  - A 5-stage Cockcroft-Walton runs from the switch node: HVRAW = 6 × VB1,
    so the OVP ceiling is about 2.34 kV.
  - An MCP6001 error amp (U4) regulates it. Its divider is 1.2 GΩ
    (16 × 75 MΩ 1206) over 1.5 MΩ plus a 2 MΩ 25-turn trimmer (RV1,
    HV SET). The amp pulls COMP down through a diode.
  - Filter: two RC stages (10 MΩ + 1 nF 3 kV each), then 200 MΩ
    (2 × 100 MΩ 3 kV 2512) to the anode. That gives ≤ 10 µA into a short at
    2 kV.
  - **Bleeder:** 5 × 20 MΩ 3 kV 2512 (100 MΩ) from HVRAW to GND, separate
    from the divider. It still bleeds the supply if a divider resistor opens.
- **He-3/BF3 channel.**
  - C31, a 3.3 nF 3 kV polypropylene film cap, couples the anode to CPL.
  - Arc clamp: D21, a 90 V GDT from CPL to the CSA ground, before the input
    resistor.
  - Input: R32, 2.2 kΩ MELF 0207 (pulse-rated), then a BAV199 low-leakage
    clamp to GND and +12A.
  - Charge amp: TLC2272A unit A (U5), Cf 10 pF ‖ Rf 100 MΩ.
  - Shaper: CR-RC with time constants 1 µs and 1.03 µs, gain 47 (TLC2272A
    unit B). The output peaks about 3.75 µs after the charge edge, not at
    1 µs. The amp's bandwidth stretches the CR-RC peak (sim, see below).
  - Comparator: LM393 unit A, with 4.7 MΩ hysteresis. The threshold is set
    by RV2 (25-turn), from VMID − 0.52 V to VMID.
  - A retriggerable 74LVC1G123 at 3.3 V stretches each pulse to 22 µs. That
    is also the holdoff against ringing and double counts. A 33 Ω
    back-termination drives NEUTRON_PULSE.
- **GM channel.**
  - A second UC3843 boost (U9, Q2) makes VB2 (≤ 316 V OVP). A voltage
    doubler then gives GMRAW.
  - An MCP6001 of its own (U10) regulates it on a 375 MΩ divider
    (5 × 75 MΩ), with RV3 (GM SET) for 337–523 V. The filter is
    1 MΩ + 2.2 nF 2 kV film (C53).
  - The anode resistor is 4 × 1.2 MΩ (4.8 MΩ).
  - A 10 pF 3 kV pick-off feeds LM393 unit B (4.7 MΩ hysteresis, BAT54S
    Schottky clamp on its input). A second 74LVC1G123 (100 µs, also the
    holdoff) drives GM_PULSE.
- **Rails.** +12 V in, through an SS14 and an SMAJ15A. A 78L05 makes +5 V and
  an XC6206 makes +3.3 V.

The schematic and board come from code:

- `kicad/gen/root.py` writes the schematic.
- `kicad/gen/hv_rules.py` writes the HV net classes and clearances, using
  `kicad/hv_nets.json`.
- `kicad/gen/layout.py` places every part, the outline, the slots, the HV
  copper and the CSA input copper. It strips the old tracks and zones first.
- The other LV nets are routed by `route_auto`, with the HV classes
  excluded. `planes_gen` then adds the GND pours from
  `kicad/constraints.json`.
- Rerunning `layout.py` deletes every track and zone, so the route,
  planes and silk steps must follow it.

## Connectors

All positions are in mm from the board's top-left corner (x right, y down).
They are unchanged from revision 1.

| Ref | What | Footprint | Position |
|---|---|---|---|
| J1 | J_CTL: 1 +12 V, 2 GND, 3 NEUTRON_PULSE, 4 GM_PULSE | JST B4B-XH-A, 2.5 mm | (40, 95) |
| J2 | SHV centre (ANODE, 0.86–2.0 kV) | 4 mm THT pad, 2 mm hole | (172, 20) |
| J3 | SHV shield (GND, returned straight to the CSA ground) | 4 mm THT pad, 2 mm hole | (165, 62) |
| J4 | GM tube anode (via 4.8 MΩ, 337–523 V) | 4 mm THT pad, 2 mm hole | (60, 22) |
| J5 | GM tube cathode (GND) | 4 mm THT pad, 2 mm hole | (50, 62) |

- **SHV.** No SHV connector is on LCSC. J2/J3 are solder pads that take
  short flying leads to a panel-mount SHV bulkhead in the box wall. Buy the
  bulkhead separately: an SHV panel jack rated ≥ 5 kV, e.g. a Kings or Amphenol
  SHV bulkhead (no part chosen, UNVERIFIED).
- **Pad cover.** After the leads are soldered, cover J2 and J4 and their
  lead ends with an insulating boot (silicone sleeve or HV heat-shrink over
  the pad, then coating). No bare HV metal may stay exposed inside the box.
- **Lead insulation.** Sleeve the anode lead with ≥ 3 kV silicone wire.
- **J_CTL cable.** A shielded 4-core cable. The shield goes to the box at the
  cable gland. The pinout matches the spec's J_NEU/J_CTL table.

## Outline, holes, height

- **Outline.** 180 × 100 mm, 1.6 mm FR-4, 2 layers. Unchanged.
- **Holes.** H1 (4, 4), H2 (176, 4), H3 (4, 96), H4 (176, 96). All are M3,
  3.2 mm and unplated. Unchanged.
- **The HV band** is the top 49 mm (y 0–49). All nodes above 500 V are there.
  The LV parts sit below y 49, apart from the SW1/SW2 boost nodes, which have
  keepouts of their own.
- **Slots.** 2 mm routed slots under the HV-to-LV bridge parts: C53
  (x 30–42, y 37.75–39.75), C39 (x 54–66), C29 + C30 (x 137–158) and C31
  (x 167–177), the last three at y 38.5–40.5. Elsewhere the 10 mm comes from
  spacing alone.
- **Max part height.** The tallest parts are the two film caps: C31 (box
  18 × 8 mm) and C53 (17 × 6 × 10 mm in its 3D model). C31's height is not in
  its footprint; a 3 kV box of that size is typically 14–16 mm (UNVERIFIED).
  The 3296W trimmers are about 10 mm, and C29/C30 about 8.5 mm plus lead
  standoff.
- **Recommended enclosure envelope** (inside): ≥ 195 × 115 × 45 mm.
  - That is the board plus 7 mm around it, 8 mm nylon standoffs, 1.6 mm of
    board, about 16 mm of parts, and ≥ 15 mm of air above the HV band to the
    grounded lid.
  - Fit the SHV bulkhead in the wall nearest J2 (the right-hand end). Fit the
    J_CTL gland near J1 (bottom edge, left).

## Build gates (hard requirements)

These are not optional. A board built without them must not be powered.

1. **Conformal coating** over the whole HV band (y 0–49 mm) and the
   SW1/SW2 boost areas, both sides, after the HV caps are fitted and the
   leads soldered. Use an HV-rated acrylic or silicone coating.
   - Why: the uncoated surface gaps are about 10.0–10.4 mm. That meets
     IPC-2221 B2 (external, uncoated) at 2.0 kV, which asks 10.0 mm, but
     not at the 2.34 kV OVP ceiling, which asks 11.7 mm. The SW1/SW2,
     VB1/VB2 nets (≤ 390 V) have 1.5–1.7 mm gaps where uncoated B2 asks
     2.5 mm. Coated (IPC-2221 A5/B4) both pass with margin. The gaps were
     kept, not widened, so the coating carries the margin.
2. **Nylon screws and standoffs** in all four holes. H1 is about 9.5 mm from
   GA1's pad edge (GM divider, ≤ 640 V at GMRAW), and H2 is about 13 mm from
   J2 (ANODE).
3. **The pad cover** over J2 and J4 (see Connectors).
4. **Hand-fit HV caps.** C29, C30, C31, C39 and C53 are fitted by hand, not
   by the assembler: they are left out of the CPL (position file) and kept in
   the BOM. C29, C30 and C39 have their leads formed to a 12 mm pitch
   (`*-FORMED12` footprints from `kicad/gen/formed_caps.py`); C31 and C53 sit
   on their own 15 mm pitch.

The same gates are in `fab/neutron_fab_notes.txt`, which goes to the
assembler with the fab zip (the zip holds only the gerbers and drill files).

## Safety

- **Stored energy at 2.0 kV** (hand computed, ½CV²):
  - C31, 3.3 nF at the anode voltage: 6.6 mJ;
  - C29 + C30, 1 nF each: 4.0 mJ;
  - CW stack: about 0.55 mJ; boost output caps: about 0.6 mJ;
  - tube plus 1 m cable, about 100 pF: 0.2 mJ.
  - Total about 12 mJ at 2.0 kV and about 16 mJ at the 2.34 kV OVP ceiling.
- C31 raised the energy at J2 against revision 1 (1 nF there). Shorting J2
  dumps C31 straight into the short with no series limit; on the CSA side a
  fault discharges through the GDT. Whether this meets the IEC 61010-1
  accessible-energy limits is UNVERIFIED. Treat J2 as hazardous.
- **Bleed-down** (sim `bias_bleed`, supply switched off at 2 kV): HVRAW is
  below 60 V after 3.2 s and the anode after 4.4 s. The anode is at 0.47 V
  after 10 s. The bleeder (100 MΩ) does most of this; with the bleeder open,
  the 1.2 GΩ divider alone is about 12 times slower.
- **Before handling:** switch off, wait at least 10 s, then short J2 to J3
  with an insulated shorting lead, and leave it on while you work. Do the same
  for J4 to J5.
- Bond the box to protective earth through the J_CTL cable shield and the
  controller.

## Review fixes (revision 2)

| Item | What changed |
|---|---|
| C1 front end | U5, R32, D15, C33, R33 and D21 sit next to C31 and J3, at x 166–179, y 52–62. /CPL is 9.3 mm and /CSA_IN 14.2 mm of copper (CSA_IN includes the feedback pair), both on F.Cu inside an F.Cu GND zone (x 158–179.4, y 48.6–82) with the B.Cu GND pour under it. The guard is these two pours, not a closed ring. J3 goes by its own track to the CSA ground. The nearest noisy net (CMP1) is 15.9 mm away; THR 16.3 mm, GMP 33 mm, the boost and TAP nets more than 50 mm. U9 now sits right at Q2's gate pins (/GATE2 is 4.8 mm of copper, was 13.8 mm; OUT2 from U9 pin 6 to R56 is about 5 mm, was 4 mm plus the long gate run). |
| C2 input | R32 is a 2.2 kΩ MELF 0207 (pulse-rated). D21, a 90 V GDT, clamps CPL to the CSA ground before R32. |
| C3 coupling cap | C31 is a 3.3 nF 3 kV polypropylene film cap (was a 1 nF Y5P ceramic). |
| S1 bleeder | An independent 100 MΩ bleeder; energy and bleed-down figures recomputed (Safety); a "short J2 to J3" step and a pad cover note. |
| S2 divider margin | 16 × 75 MΩ (was 12 × 100 MΩ): 125 V per 1206 resistor at 2.0 kV (62 % of 200 V), 146 V at the OVP ceiling (73 %). GM divider 5 × 75 MΩ, about 105 V each at 523 V (52 %). Bleeder 20 MΩ 3 kV parts: 400 V each at 2.0 kV. |
| S3, S4 holdoff | Both channels have comparator hysteresis (4.7 MΩ) and a retriggerable stretcher that doubles as holdoff: 22 µs (neutron), 100 µs (GM). |
| S5 creepage | Coating and nylon hardware are hard build gates (above), in the README and the fab notes. |
| S6 ripple | `bias_ripple` now has a real bound: < 1 µV at the anode and < 33 µV at the CSA output for 10 V of 52 kHz on HVRAW. The README no longer quotes ripple or noise figures from the full-loop benches. |
| S7 CPL | The hand-fit HV caps are out of the CPL, kept in the BOM. |
| S8 TAP2 | C27 moved next to R62 and U10; /TAP2 is 25.0 mm (was 31.9). Its four pads (U10, R62, C27, the divider foot R72) span about 15 mm, so it is shorter but not short; it stays in the LV half, away from the SW2 node (distance not measured). |
| S9 HVM gaps | Kept at 1.5–1.7 mm and documented; the coating gate carries them. |
| S10 hv_rules label | The docstring now says A6 is for uncoated component leads, and bare traces fall under B2. |
| S11 DC margin | BAV199 (low-leakage) instead of BAV99; TLC2272A instead of TL072. The 34 fC pulse is now 37 mV against a 26.7 mV threshold depth (was 19.6 vs 13 mV), so offsets of a few mV leave margin. |
| Minor | Shaper timing corrected (above); BAT54S Schottky clamp on GMP; C53 is a film part; slots are 2 mm. |

## Decided

- Decided: the outline is 180 × 100 mm, not ≤ 120 × 80. The HV band with
  10 mm creepage did not leave room for the LV parts in the smaller box, and
  the coordinator allowed a larger outline. This is a spec deviation.
- Decided: SHV through board pads plus a panel bulkhead, because none is on
  LCSC.
- Decided: the main bias is a UC3843 boost plus a 5-stage CW, not a flyback.
  There is no custom magnetics part; every part is on LCSC.
- Decided: the GM bias comes from a second UC3843 boost plus a doubler, with
  regulation of its own, so the two trimmers are independent.
- Decided: the bias current limit is passive: 200 MΩ in series, so ≤ 10 µA at
  2 kV into a short.
- Decided: shaper gain 47. The 3.4 pC top end (gas gain 1000) gives a 3.70 V
  shaper pulse, which swings from 5.73 V down to 2.03 V and does not
  saturate. The 34 fC bottom end (gas gain 10) gives 37 mV.
- Decided: creepage margin at OVP comes from coating, not wider gaps
  (review S5 offered either). Widening to 12 mm would have meant another
  outline change.
- Decided: no spacing waivers. The HV caps that bridge HV to LV use 12 mm or
  15 mm lead pitch, which leaves 10.1–10.4 mm between pad edges.
- Decided: the LV route is one `route_auto` pass with the Freerouting heap
  capped at 768 MB (`HWDE_FR_HEAP_MB=768`). In revision 1 an uncapped run
  was killed by the memory guard.
- Decided: GND pours on B.Cu over the LV half, and on F.Cu over the CSA
  area only (the F.Cu GND zone is the front-end guard).
- Decided: C37's GND pad joins the F.Cu guard zone solid, not by thermal
  spokes (its spokes were starved by the CSA routing).
- Decided: J2–J5 (bare pads) are excluded from the BOM and the position
  file.
- Decided: R28 and R29 are Bourns CHV2512-JW-106ELF (C2095568, 10 MΩ 3 kV),
  because the first choice was out of stock.

## Detector tubes

UNVERIFIED: typical values, to check on the chosen tube's datasheet.

- **He-3 proportional counter.** Typical anode bias is about 1.0–1.5 kV
  (1–2 inch tubes, 4–10 atm). It gives the cleaner pulse-height spectrum: a
  764 keV full-energy peak with a wall-effect shoulder. It is more sensitive
  per volume, but costly and supply-limited.
- **BF3 proportional counter.** Typical bias is about 1.5–2.5 kV. The board's
  2.0 kV top end covers the lower half of that range. The Q-value is 2.31 MeV,
  so gamma rejection is good. BF3 is toxic and corrosive if the tube is
  breached, and some sites restrict it.
- **The board's range** is 0.86–2.0 kV (sim checked at 1 and 2 kV). That suits
  He-3 fully and low-bias BF3 tubes. A BF3 tube that wants > 2.0 kV needs a
  different divider bottom (R23 / RV1) and stays under the 2.34 kV OVP
  ceiling; that is not simulated.
- **The GM tube** (any halogen-quenched tube, 350–500 V plateau, e.g. the
  common 400 V class) monitors the gamma/X-ray background next to the neutron
  count.

## Sims

ngspice, in `sim/`, each with a `.bounds.json`. They are run by `sim_run`, and
`reports/sim_run.json` shows status pass for all 9.

| Bench | Result |
|---|---|
| bias_1kV | HVRAW 999.5 V (drift 0.08 V over the window), 9.6 V p-p before the filter; anode 998.0 V; 19 mW in |
| bias_2kV | HVRAW 1995.9 V (drift 0.6 V), 15.8 V p-p before the filter; anode 1995.7 V; 84 mW in; VB1 351 V (OVP at 390 V) |
| bias_ripple | 10 V at 52 kHz on HVRAW gives 1.5e-10 V at the anode and 1.9e-8 V at the CSA output (bounds 1 µV and 33 µV) |
| bias_bleed | off at 2 kV: HVRAW < 60 V at 3.2 s, anode < 60 V at 4.4 s, anode 0.47 V at 10 s |
| bias_gm | GM anode 451.6 V (mid trimmer), 0.56 V p-p before the filter, 0.11 V after |
| gm_pulse | a 90 V anode step gives a 27 µs comparator pulse and GM_PULSE 100 µs wide, 3.29 V high, no late retrigger |
| neutron_34fC | CSA step 3.36 mV; shaper 37 mV, peaking 3.75 µs after the edge; threshold 26.7 mV deep; NEUTRON_PULSE 22.1 µs wide |
| neutron_3p4pC | CSA step 336 mV; shaper 3.70 V (minimum 2.03 V, no saturation); NEUTRON_PULSE 22.1 µs wide |
| rails | +5 V within 4.995–4.999 V and +3.3 V within 3.29–3.30 V, with +12 V down to 10.5 V |

- **What the ripple numbers mean.** They are the RC filter's attenuation in
  an ideal circuit. The real ripple at the anode will be set by stray
  coupling across the board, which is not modelled; no noise figure is
  claimed.
- **The 3.96 V NEUTRON_PULSE high** in the bench is the far end of an
  unterminated 1 m 50 Ω line with an ideal 0 Ω driver plus 33 Ω. The real
  LVC1G123's output resistance brings this near 3.3 V. The controller clamps
  its input with a BAT54S.
- **The tube** is modelled as a charge step into 100 pF (tube plus about 1 m
  of cable).

## Status

Checked 2026-12-16 on revision 2.

- **DRC:** `kicad-cli pcb drc --refill-zones --severity-all
  --schematic-parity` gives 0 errors, 0 warnings, 0 unconnected and
  0 parity issues (`reports/drc_final.json`). The pcb-flow `drc_routed` gate
  passes. No rule was waived or loosened.
- **Route:** one `route_auto` pass (Freerouting heap capped at 768 MB),
  completion 1.0 over the 104 LV nets; the HV nets are hand copper from
  `layout.py`. Then `planes_gen`, one dangling 2.5 mm GND stub removed,
  `silk_place` and `silk_fix`.
- **Fab:** `fab/neutron_gerbers.zip` (new), `fab/BOM.csv`, `fab/CPL.csv`
  (the five hand-fit HV caps are not in it), `fab/neutron_fab_notes.txt`.
  `dfm_check` passes (3 info notes).
- **verify_all:** 7 errors, all known and accepted:
  - `check_esd` x4: J1 pins 3/4 (pulse lines, which have 33 Ω series
    resistors and a BAT54S clamp at the controller end) and J2/J4 (the
    2 kV and 500 V anode pads, where a TVS is not possible).
  - `check_model_fit` x3: C29, C30, C39 use 7.5 mm pitch 3D models on the
    12 mm formed-lead footprints, so the model leads miss the pads. The
    footprints are right; the models are only for the 3D view.
  - Warnings: 12 route style, 3 netlist audit, 2 test points, 1 body
    clash, 1 fp_verify; 4 MLCC DC-bias info notes.
- **Parts:** 61 BOM lines, all on LCSC and in stock on 2026-12-16. Parts
  kit USD 16.72 (CAD 24.12 at 1.4428) at qty-1 LCSC prices, plus the PCB
  (USD 11.16 for 5). The SHV bulkhead is extra. Row in
  `fusor/tools/bom/board_neutron.csv`.
- **Sims:** 9 of 9 pass under `sim_run` (`reports/sim_run.json`). The two
  front-end benches are hand-written `.cir` files, one per charge; no
  generator script is needed.

## Unverified

- The tube bias ranges above, and the SHV bulkhead (not chosen).
- C31's height and its exact footprint against the datasheet (the footprint
  is a generic 18 × 8 mm, 15 mm pitch box).
- The TLC2272A's real bandwidth and offset, which set the 3.75 µs peak and
  the DC margin (the model is the vendor's; not measured).
- The stray capacitance from the HV side into CSA_IN (a 0.25 pF estimate was
  used in review); ripple and noise at the anode in hardware.
- The GDT's (D21) clamping in a real arc, and whether R32 survives repeated
  C31 discharges (pulse rating taken from the MELF family, not tested).
- The IEC 61010-1 accessible-energy limits against the ~12–16 mJ stored.
- The part heights (taken from footprint names and 3D models).
- Whether the stock leads of C29, C30 and C39 are long enough to form to
  12 mm.
- Long-term stability of the 75 MΩ divider resistors at 125–146 V each.
- Corona at the HV pads. Coating and rounded solder fillets are assumed.
