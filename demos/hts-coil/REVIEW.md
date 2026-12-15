# hts-coil: independent review and fixes

An agent that did not build the package reviewed it on Opus on 2026-12-14. It read safety.md, DESIGN.md, BUILD.md, BOM.csv, cad/ and sw/, and read pcb/coil-driver/ for context. It found no blockers: 9 major, 30 minor and 3 nits. This file lists each finding and what changed.

**Tests at review:** host 46 OK, firmware host tests 61/0, CAD 34 passed.

**Tests after the fixes:**
- Firmware host tests: 5/5 programs pass.
- The simulator builds with `-Werror`.
- Host tests: 47 OK.
- CAD tests: 34 pass, and the CAD rebuild is clean.

## Major

| # | Finding | Fix |
|---|---|---|
| 1 | The linear FETs capped the current near 75 A, under the expected Ic | The ballast is now 12.5 mΩ (4 × HS50 0.05 Ω), down from 25 mΩ. The loop now reaches about 104 A cool and 82 A hot, and the firmware caps the total at 90 A. DESIGN §2 has a *Reach* paragraph. When the coil's Ic is beyond reach, the host reports "Ic is above the last step" (with a test). BUILD §5 adds a top-current row |
| 2 | The setpoint scale was 4.3 % off the board | The scale follows the board's DAC: 0-71.4 mV, 47.6 A per channel (hc_conv.h, tests, DESIGN) |
| 3 | The 10 L indoor dewar rule contradicted the room-volume rule | The dewar stays outdoors and 3-5 L comes in, or the room must be 105 m³ (safety.md, rule 3). A new rule 4 covers low points |
| 4 | H8: cold metal does leave the bath | H8 is rewritten: the leads are cold at the notch, no flame or sparks, old baths are boiled off |
| 5 | No lugs fit the disconnect's 3/8 in studs | BOM: Panduit A4-38R-C ×4 |
| 6 | No screws in the BOM | BOM: an M3 kit, an M2 nylon kit and wood screws, each with the count needed |
| 7 | No TO-247 insulators or thermal compound | BOM: an insulator kit (5 used) and MX-4. BUILD §4 and DESIGN call for the kits |
| 8 | The board cost was understated | BOM: parts for 2 assembled boards (JLCPCB's minimum) and the Extended-part fee for the whole order (42 lines), not a fifth of it. Note: JLCPCB charges that fee once per order, not per board, so the review's per-board figure was high |
| 9 | Firmware build used a private tool | BUILD §3 gives the `idf.py` commands (ESP-IDF v5.5.6); `fw` is optional |

## Minor

| # | Finding | Fix |
|---|---|---|
| 10 | The NI calibration order made `cal` refuse | New order: `step 15`, `report` in a second terminal, `cal tau`, `stop`, `cal` (sw/README, BUILD §7, DESIGN) |
| 11 | NTC beta did not match the part | 3984 K (Vishay NTCALUG01A103GA) |
| 12 | DESIGN said the firmware estimates τ | The host fits τ, and `cal tau` sets it |
| 13 | The README demo was refused mid-ramp | It waits for `HOLD` before `staircase` |
| 14 | A double FET short left only the hand switch | H7 is rewritten: about 175 A through the ballast, the operator stays at the bench, the series-switch note added |
| 15 | Wrong magnetic-field comparison | H9: 0.16 T, a little under the surface of a small neodymium magnet; about 1 mT at 10 cm |
| 16 | Wrong discharge time | 20-30 ms at 90 A |
| 17 | Hall sensor may run below its rating | DESIGN: −22 to −42 °C estimate; a thermocouple on the first run, with a spacer if it goes below −35 °C |
| 18 | Heatsink heat capacity and times off | 540 J/K, figures from the HS50 datasheet, 16 K over room at 60 A, 35 K at 90 A |
| 19 | "43 W each" vs the budget | The FET row and the budget agree: 126 W shared, 63 W each at 60 A |
| 20 | Lead size vs the cable bought | 4 AWG throughout; the cable OD is an envelope to confirm |
| 21 | Lead lengths short | 0.8 m (+) and 0.7 m (−) |
| 22 | Wrong standoff length | BOM: 4 × M3×20 for the diode plate |
| 23 | Lead-cap screw bottoms out | M3×14 |
| 24 | Clamp split stated wrong | 20 mm |
| 25 | Clamp ring at one radius | The ring is printed after the coil is measured (`COILS["ni"]["r_out"]`) |
| 26 | Shunt and fuse-holder models were other parts | The models are marked as envelopes; confirm on the parts bought |
| 27 | Fuse position differed | The fuse sits on the baseboard beside the cell, by the shortest link (BUILD, safety, CAD) |
| 28 | The cell's make was unclear | BOM: a CATL LF105-class 4-pack (1 used, 3 spares). Measure the cell before printing its tray |
| 29 | Charger certification not shown | BOM notes for the charger and the USB PSU: confirm a cUL/CSA/cETL mark |
| 30 | No fuse for the cell+ sense lead | BOM: an inline holder and a 1 A fuse; BUILD §4 |
| 31 | Consumables missing | BOM: hook-up wire (it also covers the signal runs, twisted by hand), 3 PG9 glands for the M16 holes, a strap, flux and a crimper. BUILD §0 lists tools and consumables |
| 32 | Reference tolerance tighter than the part | ±0.2 % |
| 33 | Window and overcurrent tests floated | The tests now tie the coil− and the shunt− ends to GND |
| 34 | 20 Ω stand-in needs 4-wire wiring | Wired 4-wire |
| 35 | A pass mark made no sense | "Zero by the next record" |
| 36 | The board brief copy is stale | Board owner's file: passed on in the board thread |
| 37 | Regulation left out transport | TDG line: UN1977, class 2.2 |
| 38 | Local paths in board logs | Board owner's file: passed on in the board thread |
| 39 | The BOM hinted at a location | The university store row is gone (it was reference only, with qty 0, so the totals don't change) |

## Nits

| Finding | Fix |
|---|---|
| An agent code in `catalog.py` | Removed |
| `custom.py`: a loop cut the same holes twice | The loop is now a single pass |
| Spill tray stated as both 320 × 270 and 350 × 300 | Now 350 × 300 everywhere |

## Still open

These need parts in hand or the finished board:
- The board's own cost is an estimate until its fab zip exists.
- Six BOM rows are estimates because their shop pages refused automated reads: the insulator kit, MX-4, the screw kits, the 1 A fuse and flux.
- The cell, the cable OD, the shunts and the fuse holder are measured on the parts bought before the matching prints are made.
