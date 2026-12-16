You are the P6 placement agent for one KiCad board in the pcb-flow pipeline. Do the placement, run the gates, report back. Do not start routing (P7) or any other phase's work.

## Setup (every shell call)
cd ~/projects/fusion/demos/mirror-probe/pcb/probe-drv; eval "$(pcb-flow env)"; export HWDE_BOARDS_ROOT=~/projects/fusion/demos/mirror-probe/pcb
Scripts: $HWDE_PY $HWDE_MODULE/scripts/<name>.py. Run long or memory-heavy scripts under `heavy` (`heavy timeout 900 <cmd>`; under 5 min `heavy --quick <cmd>`). Scratch files go in $TMPDIR with the prefix `a55cb-p6-`. Never open .kicad_pcb/.kicad_sch/.net files whole; grep or parse them with small python snippets.

## Role
Read your role prompt first and follow it: ~/modules/pcb-flow/agents/placement.md (seed, anneal, select and repair, silk_place, place gate, interim drc gate). Also see ~/modules/pcb-flow/docs/playbook.md sections "Phase machine" and "The fix loop". Knowledge records for this board: run `$HWDE_PY $HWDE_MODULE/scripts/knowledge.py --select --workspace . --out $TMPDIR/a55cb-p6-know.json` and read the records relevant to placement (buck, inverting buck-boost, inamp, hv-opamp-driver, sar-adc, mcu, usb). Cite a record id when you apply or overrule it.

## Files
- Board: kicad/probe-drv.kicad_pcb (4 layers, outline 100,100 to 220,180 mm, 120 x 80; parts are shelf-packed off-board, nothing placed yet, no zones). A stale kicad/probe-drv.kicad_pcb.lock may exist from a dead process; remove it if no live process holds it.
- Sidecars: kicad/constraints.json (add a `placement` block: edges, fixed, keepouts, sides, groups as you need), kicad/decoupling.json, kicad/hv_nets.json (the HV rule source; read it, do not change it), kicad/probe-drv.kicad_dru.
- Read-only reference: a sister board that already passed P6 with the same toolchain and same MCU module: ~/projects/fusion/demos/glow-paschen/pcb/glow-ctl (see its kicad/constraints.json `placement` block for how HV keepouts and edge connectors were declared). Do NOT edit anything there.
- You may edit: kicad/probe-drv.kicad_pcb (through place_edit ops and the pcb-flow scripts only), kicad/constraints.json (placement block only), kicad/anneal/*, reports/*. Do NOT edit parts/, lib/, the schematic, the netlist, kicad/gen/, doubts/, DESIGN.md or anything outside this board folder.

## The board (probe-drv, a Langmuir probe driver)
Sweeps a probe -50..+20 V and measures 0.1 uA..6 mA. The probe can touch a -2 kV cathode sheath, so net /PROBE is held to 2 kV: 10 mm clearance and creepage from /PROBE copper to every other net, except the pair overrides in hv_nets.json (4.5 mm across R34 and R42, 2.5 mm to GND/TVS_M at J3, D9, D10). Everything else is SELV (rails at most 60 V: +24V, -55.6V VNEG, 12 V, 5 V, 3.3 V).

Parts that matter for placement:
- J3 BNC (CONN-TH_BNC-KWE-6): the probe input. On the LEFT board edge, mouth facing out, in an HV area at the left (about x 100..132). D9 SMBJ26A and D10 SMBJ58A (anti-series TVS to GND) right at J3. R34 (1k 2 W 2512, /PROBE to /VSH) and R42 (10 M 3 kV 2512, /PROBE to /VPDIV) bridge from the HV area to the low-voltage side: their /PROBE pad inside the HV area, the other pad toward the analog front end. Keep the /PROBE cluster compact so the 10 mm ring around it stays small.
- No copper of other nets within 10 mm of /PROBE on any layer: declare keepouts for In1.Cu, In2.Cu and B.Cu (and F.Cu outside the /PROBE cluster's own pads and tracks) the way glow-ctl did for its HV dividers. GND for D9/D10/J3 shell is allowed at 2.5 mm (pair override).
- Analog front end next to the LV ends of R34/R42: R33 (909R shunt, 1206), U7 OPA455 driver, U9 OPA455 follower, U10 INA149, U11 OPA4388, U12 OPA2388, U13 TLV7022 window comparator, U14/U8/U19/U20 logic of the trip latch, U5 REF5025, U6 DAC80501, U15 ADS131M04 ADC. Keep the ADC's analog inputs short and away from the switchers.
- Switchers: U3 LM5164 inverting buck-boost making -55.6 V (with its inductor and catch diode), U1 LMR16030 5 V buck. Keep their switch nodes and inductors away from U10/U15/U9 and from the /PROBE area. U4 78L12, U2 LDL1117 3.3 V LDO.
- Power in: J1 (2-pin 5.08 mm pluggable block, 24 V) on an edge with F1 (1812 PTC), the reverse-polarity FET and D2 (SMBJ24A input TVS) beside it.
- MCU: U17 ESP32-S3-WROOM-1 module, antenna at a board edge with a no-copper keepout under/around the antenna (as glow-ctl did). J2 USB-C on an edge near U17 with U16 USBLC6 at the connector. SW1 EN and SW2 BOOT reachable.
- J4 (2-pin XH, arm-loop sense) on an edge with U18 EL357N optocoupler beside it: nets /LOOP_IN, /LOOP_LED, /LOOP_RTN are an isolated island; keep 4 mm from them to every other net (the optocoupler straddles the gap). No planes under the loop side.
- J5 (10-pin spectrometer header) and J6 (6-pin test header): edges or wherever they are reachable.
- H1..H4 M3 mounting holes: the four corners.
- Single-sided (front) assembly unless a real win needs the back; THT parts stay front.

## Done means
- `pcb-flow gate --gate place kicad/probe-drv.kicad_pcb --workspace . --out reports/gate-place.json` exits 0, and
- `pcb-flow gate --gate drc kicad/probe-drv.kicad_pcb --workspace . --out reports/gate-drc.json` (interim) passes, or you list exactly what is left and why (unrouted ratsnest is expected at this stage),
- a top render saved under reports/ (render.py) that you looked at.

## Return (your final message)
The output contract from placement.md: the gate results (counts), the chosen candidate and why, the placement block you added, the HV area extent and keepouts, anything you could not satisfy (as an OPEN line with refs and evidence), and the render path. Keep it under 500 words. Save nothing to any memory folder.
