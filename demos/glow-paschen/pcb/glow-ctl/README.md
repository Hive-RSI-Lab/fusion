# glow-ctl

The controller board for the glow-paschen demo (`../../DESIGN.md` §3–§4, `../../safety.md`). An
ESP32-S3 sets the off-board AHV24V2KV10MAW 0–2 kV module through a 16-bit DAC, reads the module output
and the anode through two on-board 200 MΩ dividers into a 6-channel simultaneous ADC, and drives the
interlock relay, the dump relay and two gas solenoids. It also reads a Pirani gauge (and a spare
gauge input) and a photodiode. The safety chain does not depend on the MCU: the arm relay K1 is powered
through the external loop, its gate is ANDed with a 100 ms hardware watchdog, and the watchdog's
timeout pulls the module's SDN line.

- Generator: `kicad/gen/root.py` → `kicad/glow-ctl.kicad_sch`. Run from this folder:
  `eval "$(pcb-flow env)"; PYTHONPATH=$HWDE_MODULE/scripts:$HWDE_MODULE/scripts/lib $HWDE_PY kicad/gen/root.py`.
- Board: `kicad/glow-ctl.kicad_pcb`. Fab package: `fab/`.
- Pin map: unchanged from DESIGN.md §4.3.

## Blocks

| Block | Parts | Notes |
|---|---|---|
| 24 V in | J_PWR, 3 A PTC, AO3401A reverse FET + 10 V zener, SMBJ30A, 47 µF + 10 µF | VIN_MON = 24 V/11 to IO1 |
| 5 V | LMR16030 buck, 22 µH, SS36 | FB 60.4k/10k → 5.28 V (DAC VDD, REF3020 input) |
| 3.3 V | LDL1117S33R from 5 V | logic, ADC, op-amps |
| USB | TYPE-C-31-M-12, 5.1k CC, USBLC6-2 | data/flash only; VBUS not fed to the rails |
| MCU | ESP32-S3-WROOM-1 | EN/BOOT buttons, spare IO on test pads |
| Watchdog | 74LVC1G123, 100k/1 µF | WDOG_OK high while kicked within ~100 ms |
| Gating | 4 × 74LVC1G08 (ARM, DUMP, SOL1, SOL2) AND WDOG_OK | every load dies with the watchdog |
| SDN hold-off | 2 × 2N7002 on SDN: SDN_HOLD (pulled up, held low by firmware to run) and WDOG_N | module held off at power-up and on a watchdog timeout |
| Interlock | 0.2 A PTC → J_LOOP → K1 coil → AO3400A | K1 cannot hold with the loop open; K1 contact feeds J_LIDB → VPS |
| Dump | J_DUMP (VPS, low side) AO3400A | dump relay off (contact closed) when the module is unpowered: an external normally-closed relay |
| Solenoids | 2 × 1.1 A PTC, SS16, AO3400A on J_SOL | |
| HV divider ×2 | J_HV_OUT/J_HV_AN M4 eyelets, 2 × CRHV2512 100 MΩ (3 kV, 100 ppm/K), 100k 0.1 % to VMID, 1k + BAV99 clamp, OPA2333 follower | 2000 V → 0.9995 V above VMID |
| VMID | REF3020 2.048 V, 10k/10k 0.1 %, OPA2333 follower | 1.024 V; CH0N/CH1N Kelvin to the bottom resistors |
| Gauges | J_GAUGE/J_GAUGE2, 90k/10k 0.1 %, OPA2333 followers | 0–10 V → 0–1.0 V |
| Photodiode | J_PD, OPA2333 TIA, 1 MΩ ∥ 100 pF | photocurrent → CH3 |
| ADC | ADS131M06, 8.192 MHz oscillator | CH0 HV out, CH1 anode, CH2 gauge, CH3 PD, CH4 gauge 2, CH5 spare (test pad) |
| DAC | DAC80501Z (zero at power-up), 1k + 100k + BAT54S | CTRL 0–5.0 V = 0–2000 V |

## Decided

Stage sign-offs made under "build everything, don't ask", one per line.

PLACEHOLDER_DECIDED

## One long ground path, left as it is

pcb-flow's `check_decoupling` warns that C20 (100 nF, +3V3 at U7 pin 5) has 5.1 mm of copper between its ground pad
and the next ground via. The limit is 5.0 mm. At 0.7 nH per mm that is 3.6 nH, more than the capacitor's own impedance
only above 8 MHz. It stays for this revision (2027-01-01). At the next change, put a GND via at (227.991, 175.404).


## Open items

PLACEHOLDER_OPEN
