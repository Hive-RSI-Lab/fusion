# glow-paschen: independent reviews and fixes

Two agents that did not build the package reviewed it on Opus on 2026-12-14:

1. **Firmware, host software and documents.** It read safety.md, DESIGN.md, BUILD.md, BOM.csv and sw/. It skipped cad/ and pcb/. It found 1 blocker, 7 major and 13 minor problems.
2. **Mechanics.** It read cad/ against DESIGN §2, §3 and §7, safety.md, BUILD.md and BOM.csv (see *Round 2* below).

This file lists each finding and what changed.

**Tests at review 1:**
- Firmware host tests: 4/4 programs, 67 tests.
- The simulator builds.
- Host tests: 38 OK.

**Tests after the fixes:**
- Firmware host tests: 4/4 programs pass.
- The simulator builds.
- Host tests: 43 OK.
- CAD tests: 90 pass (rerun 2026-12-16 after the Round 2 fixes and the tube and feet changes).

## Round 1: firmware, host and documents

### Blocker

| # | Finding | Fix |
|---|---|---|
| B1 | `decay` reported a capacitance about 170 times too high. It divided τ by the dump resistor, but `decay` runs with the dump open, so the output falls through the bleeder and dividers (about 16.7 MΩ, τ about 3.8 s). Every builder would fail BUILD's "C under 1 µF" mark | The firmware puts R_parallel (bleeder ‖ OUT divider ‖ ANODE divider plus ballast) on the `decay` config line. The host gives C as the charge that left, $\int (V_{OUT}/R_{parallel} + I_{gap})\,dt$, over the fall in OUT. The test now uses a 3.8 s decay over 10 s and expects about 230 nF. DESIGN §5 and sw/README agree |

### Major

| # | Finding | Fix |
|---|---|---|
| M1 | `set` could change ballast and divider calibration while ARMED. A wrong value silently disables the overcurrent trip, breakdown detection and the "OUT under 50 V" checks | Calibration, gauge gas and polarity keys are accepted only in SAFE. The ranges are narrowed to ballast 180-230 kΩ and dividers 1800-2200 (DESIGN §5) |
| M2 | An open OUT divider reads 0 V, so the dump test never starts and arm and reset accept a live output | A new `div_open` fault: OUT under 20 V while ANODE is over 100 V. Arming and reset need both OUT and ANODE under 50 V. A test covers it |
| M3 | The dump relay and dump resistor were unsourced | Named parts: Standex-Meder HM24-1B69-06 (Form B, 10 kV, 24 V coil) and Ohmite MOX-2-131003D (100 kΩ, high-voltage film). Neither had a single-unit price on the pages read. Both stay NOT PRICED with an estimate, so they must be priced before ordering |
| M4 | The helium was a balloon-grade disposable tank | It is now a second refillable CGA580 cylinder, filled with helium of 99.99 % or better at a gas supplier (BOM) |
| M5 | The dummy load disagreed between BUILD and BOM | The dummy load is eight of the ballast's 51 kΩ parts (408 kΩ). The ballast line is now 12 parts, and the separate dummy-load line is gone |
| M6 | The electrode stems were too short | They are now 160 mm (cathode) and 165 mm (anode), cut from 1 m of M6 stainless rod. The CAD measured these lengths (DESIGN §2, BOM). Round 2 changed them to 153 and 170 mm |
| M7 | Parts needed by BUILD were missing from the BOM | Added: a second KF16-to-NPT adapter, 1/4-1/8 NPT bushings, an oil-mist filter, a grounding stick, a cylinder strap, the flowmeter outlet adapter and a gauge for the relief-valve test. The ones whose pages refused automated reads are NOT PRICED with estimates |

### Minor

| # | Finding | Fix |
|---|---|---|
| 1 | The X-ray wording said "air" | safety.md H6: photons of 2 keV or less are absorbed within micrometres of glass, so the wall stops them |
| 2 | Regulation was named only through the CNSC | safety.md *Regulation* adds Health Canada's Radiation Emitting Devices Act and provincial electrical rules, in general terms |
| 3 | Bleeder time "a few seconds" | safety.md rule 3: τ about 3-4 s, under 50 V in about 15 s. Shutdown waits a minute, and the grounding stick is still used |
| 4 | The relief valve was set at the regulator's maximum | The second-stage regulator is set to 20 kPa (3 psi) and the relief lifts at 35 kPa. BUILD checks both |
| 5 | DESIGN claimed full coverage up to 2 kV | It now says the sweep skips points predicted above 1.9 kV |
| 6 | A small mismatch between the two dividers could look like a breakdown at 100 µA | The threshold is 200 µA. DESIGN notes the mismatch, and the dummy-load step calibrates the dividers |
| 7 | The firmware logged argon pressure with a fixed factor | Firmware and host share one Pirani gas model, so the logged pressure is corrected the same way |
| 8 | The helium gauge factor differed between host and plant | Fixed by the same shared model |
| 9 | Queue drops were silent | A `drops` counter is in every record |
| 10 | VIN and VPS were read unfiltered | They are now filtered before the 20 ms trip debounce |
| 11 | Small inconsistencies (plant ballast 200 kΩ, BUILD's dummy-load volts, the QEMU scenario count) | The default ballast is 204 kΩ, BUILD gives 167 V each, and DESIGN lists six QEMU scenarios |
| 12 | `reset` did not explain the dump latch | `reset` is refused while a dump fault is latched, and the reply says a power cycle is needed |
| 13 | Pins 35-37 clash with octal PSRAM | DESIGN and the pin header say they are usable only on N8 modules (no PSRAM) |

## Round 2: mechanics (cad/)

The reviewer read the model, the drawings and the build steps. All 16 findings are fixed.

| # | Finding | Fix |
|---|---|---|
| M1, M2 | The valves were under the cover, so it had to come off with the tube under vacuum; nothing let air in | All valves are on a stand outside the cover, joined by a KF16 bellows hose; a vent valve with a filter is added. BUILD and safety.md say the cover stays on until the tube is vented |
| M3 | The stems were not sealed and the gap had two adjusters | Stems are fixed: the anode's with an outside nut and a bonded washer, the cathode's in a blind hole. Only the spacers set the gap |
| M4 | The discs were too thin for their thread | 8 mm discs, M6 drilled 6.5 mm deep |
| M5 | The ballast plate was earthed under resistors with too little case insulation | 50 mm nylon standoffs, 50 mm from every earthed part, with a test |
| M6 | The drawings had no hole positions | Hole tables and 1:1 templates for every drilled face |
| M7 | BUILD gave the old gasket ID and the port sat near its edge | 44 mm everywhere, the port 12 mm off axis, with a test |
| 8-10 | Tests missed the board, the wire ends and the vacuum side | The grounded list, wire ends, port, tie rods, valve reach, clamps and earth paths are tested |
| 9 | The reed in the BOM and the model differed | Littelfuse 59070 with 57070 in both, 3 mm gap from the datasheet |
| 11 | The KF16 fittings had no earth bond | A ring lug under a KF clamp, wired to the stud, in BUILD step 5 |
| 12, 13 | The BOM had no screws, and the catalogue pointed at wrong lines | Screws, glands and lugs are in the BOM; the references are fixed |
| 14 | A pull on the hose reached the glass | A hose clamp on the base inside the slot |
| 15, 16 | No torque for the glass sleeves, no finish for the glass ends | Finger-tight plus 1/8 turn; ends flat and fire-polished |

## Found while building the CAD

The agent that built the CAD also found these problems in the spec, and they are fixed:

- **Gasket ID:** it is now 44 mm, not 40 mm. At 40 mm the plate's gas port sat under the gasket.
- **Gap setting:** the gap is set only by glass spacers on the anode stem and checked with the gauge blocks (DESIGN §2, §7, BUILD).
- **Nylon tie rods:** two 1 m rods, enough for four 350 mm tie rods.
- **Enclosure:** the Hammond box is replaced by the printed control box. The BOM adds PETG, standoffs, glands and feet.
- **Ballast insulation:** the first model earthed the heatsink plate, which needs 3 kV case insulation on each resistor. Round 2 moved the plate to nylon standoffs; the 3 kV part stays as the alternative (DESIGN §3, BOM).
