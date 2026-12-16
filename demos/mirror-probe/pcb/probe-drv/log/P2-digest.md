# P2 digest (probe-drv)

- Architecture: architecture/blocks.md, power_tree.md, sheets.md, stackup.md.
- Coverage P2 (log/coverage-P2.json): 13 slots, 2 gaps accepted (block:probe_div, interface:usb).
  Both are covered by patterns proven on the sister board glow-ctl (HV divider + BAV99 clamp; USB-C + USBLC6).
- Research: 16 workspace records, two checklists (inverting-buck-boost, hv-opamp-driver).
  Each task was verified by a second reader (8/8 each, none refuted, wording fixed in 5 + 6 records)
  and closed; the slots read provisional.
- Second-reader design findings carried into P3/P4 (see log/decided.jsonl and README open items):
  LM5164 PGOOD unused (14 V abs max); input TVS SMBJ24A; C_IO 250 V class; OPA455 flag goes HIGH
  in thermal shutdown (pin table says active-low: conflict, firmware confirms from VDRV);
  E/D driven from 3.3 V logic (>= 2.5 V above GND); OPA455 pad copper at VNEG (~-55.6 V);
  follower CM limit V+ - 3 V = 21 V vs VDRV max +20.36 V; probe sag I x 2 kOhm limits the
  top of the sweep at high electron current.
