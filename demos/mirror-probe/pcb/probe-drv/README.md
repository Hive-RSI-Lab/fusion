# probe-drv

The Langmuir probe driver for the mirror-probe demo (`../../DESIGN.md` §4–§5, `../../safety.md` M6).
An ESP32-S3 sets a 16-bit DAC; an OPA455 (150 V) sweeps the probe from −50 V to +20 V with a 9 mA
hardware current clamp. An INA149 (±275 V common mode) reads the current across a 909 Ω shunt, and two
ranges are always sampled by a 4-channel simultaneous ADC: HIGH (±6 mA, 0.1 V/mA) and LOW (±60 µA,
×101 of HIGH). A 10 MΩ 3 kV divider reads the probe's true voltage. A window comparator on that reading
latches the driver off (74LVC1G74 → E/D AND gate) without the firmware. The probe input has a 1 kΩ 2 W
pulse resistor and an anti-series TVS pair, and sits in a marked HV area with 10 mm creepage.

- Generator: `kicad/gen/root.py` → `kicad/probe-drv.kicad_sch`. Run from this folder:
  `eval "$(pcb-flow env)"; PYTHONPATH=$HWDE_MODULE/scripts:$HWDE_MODULE/scripts/lib $HWDE_PY kicad/gen/root.py`.
- Board: `kicad/probe-drv.kicad_pcb`. Fab package: `fab/`.
- Blocks, numbers and power tree: `architecture/blocks.md`, `architecture/power_tree.md`.
- Pin map: unchanged from DESIGN.md §4.
- HV rules for the checker: `kicad/hv_nets.json` (PROBE at 2 kV, 10 mm; pair overrides where the
  probe network itself bridges the gap; the J4 loop island at 4 mm).

## Scale factors (for the firmware)

| Quantity | Value |
|---|---|
| Sweep | VDRV = 29.48 · VDAC − 52.47 V (−50 V at 0.0838 V); DAC gain register 0x0101 |
| HIGH (ADC CH0) | 1.250 V + 0.09999 V/mA |
| LOW (ADC CH1) | 1.250 V + 10.1 V/mA (×101 of HIGH) |
| VPROBE (ADC CH2) | VPDIV = 1.235 V + 0.011858 · VPROBE; the divider draws about 5 µA at the probe |
| VDRV sense (ADC CH3) | 1 MΩ over 12k to VMID |
| Hardware trip | about −57 V and +26 V at the probe; current clamp ±9 mA |

The HIGH and LOW offsets come from the INA149 offset and resistor mismatch (up to about 48 µA
referred to the probe current at worst). Fit them fresh each run; they drift with the resistors'
temperature coefficients.

## Firmware notes

- A disabled OPA455 output still couples the DAC command through about 45 kΩ. The 100k bleed holds
  the probe near 0 V only if the firmware writes the 0 V code before disabling; a hung firmware with
  a high code leaves about a quarter of the command on the probe.
- The TVS pair leaks non-linearly near its standoff. It shows up as self-test residual at the sweep
  ends, not as a fault.

## Decided

Stage sign-offs made under "build everything, don't ask", one per line (from `log/decided.jsonl`).

PLACEHOLDER_DECIDED

## One long ground path in the later layout

The board file here has none. In the later layout of 2026-12-16, which isn't committed yet (2027-01-01), pcb-flow's
`check_decoupling` warns about C15 (1 µF 250 V, +24V input of the buck U3). It has 5.5 mm of copper between its
/VNEG_RAW pad and the next via, and the limit is 5.0 mm. At 0.7 nH per mm that is 3.9 nH. C14 (1 µF) and C16 (100 nF)
are on the same pin with shorter paths, and they carry the fast part of the current. So C15 can stay as it is there too.


## Open items

PLACEHOLDER_OPEN
