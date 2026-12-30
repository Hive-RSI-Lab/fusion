# P4 digest (schematic), coil-driver

- Schematic: six sheets plus the root, 290 components and 185 nets. Generated from `kicad/gen/`.
- Gates: erc PASS (0 failing), sim_due PASS (0 failing). Netlist audit PASS, 802 of 802 expected pins connected, 21 warnings triaged in `reports/review-schematic-2.md`.
- Calcs: 140 ledger entries, 165 required values, 0 missing, 0 errors, 8 warnings (old root entries with no target).
- Sims: 22 benches in `kicad/sims/`. The accepted warnings are in the README decisions (u304_rc, u303_cs, u105_cout, and the two sim_board LED warnings).
- Review: two independent schematic reviews. The first found one error (SP_ZERO sensed the clamped DAC node, so the latch could re-arm with a live setpoint). The second found 0 errors and 2 warnings. All are fixed.
- Biggest changes from the spec draft: 0.1 % thresholds on the safety sheet, 47 nF loop integrators, TPS70950 for the +5V_A supply, a +12V overvoltage clamp.
- Pin map: DESIGN.md section 3.3 is unchanged.
- Firmware rules that the hardware relies on: `architecture/blocks.md`, "Pin notes for the firmware HAL".
