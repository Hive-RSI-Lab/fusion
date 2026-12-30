# P3 digest (parts and library), coil-driver

- Parts: 73 lines in parts/parts.json, BOM about $58.47 per board (quote basis only, nothing ordered).
- Datasheet extraction: parts/<lcsc>.json per IC; `datasheet_extract --screen .` passes (exit 0, no conflicts). C240840 (J_FAN Molex 47053) extraction waived (standard 4-wire fan pinout); C520361 extraction missing, tolerated by the screen.
- P2 join: coverage 28 covered, 5 provisional, 1 gap (C318884 tactile switch layout notes, decision logged); select join exit 0, no re-check needed.
- Decisions: REF3025 -> REF3325; TPS3106 supervisor 65 ms with 75k/10k sense divider and 330 ohm; LP2985 series dropper; LDL1117 COUT >= 3.3 uF; 47 uF VBUS bulk kept; TLV7022 offset accepted for SP_ZERO; J_FAN extraction waived.
- Library: lib_pull of all 73 parts into lib/aiee.* running at P4 start; errored parts are re-pulled singly, then lib_pin_types and fp_verify, then lib/.aa741-lib-ready.
- Spec refresh: brief/DESIGN.md and brief/safety.md recopied from the demo (L 124 uH, USB 3 A, 43.2k/1.0k setpoint dividers, TRIP_REQ pull-up); architecture already matched.
