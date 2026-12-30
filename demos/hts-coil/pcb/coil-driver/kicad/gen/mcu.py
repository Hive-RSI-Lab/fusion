"""coil-driver mcu sheet: ESP32-S3-WROOM-1-N8 (U201) and its support parts.

Blocks (architecture/blocks.md, MCU): EN RC 10k/1 uF with a reset button,
BOOT button on GPIO0, UART0 test header, power LED, 22 uF + 100 nF on the
module's 3V3 pin. The GPIO map is fixed by DESIGN.md 3.1 / sheets.md: every
interface net is a hierarchical pin with its canonical name; +3V3 and GND
are global power symbols (no sheet pin).

Refdes range 201-299, pwr_base=201 (#PWR201 up as generated; the save-time
layout redraw renumbers power symbols #PWR9001 up across the project).
Values: design/calcs.d/mcu.yaml.

Pull resistors placed HERE: R203 (FAN_PWM 10k up) and R204 (WDOG_KICK 100k
down), named only in the blocks.md MCU pin notes.
Series resistors placed HERE: R205-R208 10k between the trip-bus sources
CMP_COIL, CMP_OC, CMP_OT, LOOP_OK and their GPIO inputs. A GPIO wrongly set
to output-high then pushes only 0.33 mA into the open-drain/Schmitt source
and cannot hold the trip bus high (firmware can trip, never clear); the
ESP input leakage (50 nA) drops 0.5 mV across 10k. NOT placed here, owned by
the sheet with the driven gate: TRIP_REQ 10k pull-up (safety, at Q501) and
HEATER_EN1 100k pull-down (io, at the heater NMOS).

Rebuild flat: python kicad/gen/mcu.py OUT_DIR [PROJECT_DIR]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/modules/pcb-flow/scripts"))

import schlib  # noqa: E402

# parts: lib_id, or (lib_id, value, LCSC part); footprints are the symbols' own
ESP = "aiee:ESP32-S3-WROOM-1-N8"            # C2913198
SW = "aiee:TS-1187A-B-A-B"                  # C318884, pads 1-4 = A-D
HDR = "aiee:HC-PZ254-11.5L-1X3PZ"           # C27985188, 1x3 2.54 mm
LED_G = "aiee:0805G"                        # C2297 KT-0805G, 1=A 2=K
R10K = ("aiee:0603WAF1002T5E", "10k", "C25804")
R100K = ("aiee:0603WAF1003T5E", "100k", "C25803")
R330 = ("aiee:0603WAF3300T5E", "330", "C23138")
C100N = ("aiee:CC0603KRX7R9BB104", "100nF", "C14663")
C1U = ("aiee:CL10A105KB8NNNC", "1uF", "C15849")
C22U = ("aiee:CL31A226KAHNNNE", "22uF", "C12891")

# U201 module pin -> net (pin map fixed: sheets.md / DESIGN.md 3.1)
U201_PINS = {
    "1": "GND", "40": "GND", "41": "GND",    # 41 = exposed pad
    "2": "+3V3",
    "3": "EN",
    "4": "I2_MON",       # IO4
    "5": "HALL",         # IO5
    "6": "NTC_HS",       # IO6
    "7": "VBAT_MON",     # IO7
    "8": "WDOG_KICK",    # IO15
    "9": "TRIP_REQ",     # IO16
    "10": "I2C_SDA",     # IO17
    "11": "I2C_SCL",     # IO18
    "12": "VREF_MON",    # IO8
    "13": "USB_DN",      # IO19
    "14": "USB_DP",      # IO20
    "15": "NC",          # IO3: strapping (JTAG select), do not use
    "16": "NC",          # IO46: strapping, must not be pulled high
    "17": "DRDY_ADC1",   # IO9
    "18": "CS_ADC1",     # IO10
    "19": "SPI_MOSI",    # IO11
    "20": "SPI_SCLK",    # IO12
    "21": "SPI_MISO",    # IO13
    "22": "CS_RTD",      # IO14
    "23": "DRDY_RTD",    # IO21
    "24": "CMP_COIL_IO",  # IO47 via R205 10k (edge interrupt: no RC)
    "25": "CMP_OC_IO",   # IO48 via R206 10k (edge interrupt: no RC)
    "26": "NC",          # IO45: strapping (VDD_SPI), must not be pulled high
    "27": "BOOT",        # IO0: strapping, BOOT button to GND
    "28": "CS_ADC2",     # IO35
    "29": "DRDY_ADC2",   # IO36
    "30": "SW_SENSE",    # IO37
    "31": "TRIP_SENSE",  # IO38
    "32": "HEATER_EN1",  # IO39
    "33": "FAN_PWM",     # IO40
    "34": "CMP_OT_IO",   # IO41 via R207 10k (edge interrupt: no RC)
    "35": "LOOP_OK_IO",  # IO42 via R208 10k (edge interrupt: no RC)
    "36": "UART_RX",     # RXD0 (IO44)
    "37": "UART_TX",     # TXD0 (IO43)
    "38": "I1_MON",      # IO2
    "39": "COIL_FAST",   # IO1
}

U201_EXPECT = {
    "1": "GND", "2": "3V3", "3": "EN", "4": "IO4", "5": "IO5", "6": "IO6",
    "7": "IO7", "8": "IO15", "9": "IO16", "10": "IO17", "11": "IO18",
    "12": "IO8", "13": "IO19", "14": "IO20", "15": "IO3", "16": "IO46",
    "17": "IO9", "18": "IO10", "19": "IO11", "20": "IO12", "21": "IO13",
    "22": "IO14", "23": "IO21", "24": "IO47", "25": "IO48", "26": "IO45",
    "27": "IO0", "28": "IO35", "29": "IO36", "30": "IO37", "31": "IO38",
    "32": "IO39", "33": "IO40", "34": "IO41", "35": "IO42", "36": "RXD0",
    "37": "TXD0", "38": "IO2", "39": "IO1", "40": "GND", "41": "EP",
}

# interface nets (sheets.md) -> hierarchical label shape
HIER = [
    ("USB_DP", "bidirectional"), ("USB_DN", "bidirectional"),
    ("COIL_FAST", "input"), ("I1_MON", "input"), ("I2_MON", "input"),
    ("HALL", "input"), ("NTC_HS", "input"), ("VBAT_MON", "input"),
    ("VREF_MON", "input"), ("DRDY_ADC1", "input"), ("CS_ADC1", "output"),
    ("SPI_MOSI", "output"), ("SPI_SCLK", "output"), ("SPI_MISO", "input"),
    ("CS_RTD", "output"), ("WDOG_KICK", "output"), ("TRIP_REQ", "output"),
    ("I2C_SDA", "bidirectional"), ("I2C_SCL", "bidirectional"),
    ("DRDY_RTD", "input"), ("CS_ADC2", "output"), ("DRDY_ADC2", "input"),
    ("SW_SENSE", "input"), ("TRIP_SENSE", "input"),
    ("HEATER_EN1", "output"), ("FAN_PWM", "output"), ("CMP_OT", "input"),
    ("LOOP_OK", "input"), ("CMP_COIL", "input"), ("CMP_OC", "input"),
]


def _two_pin(sh, part, ref, at, pins):
    lib_id, value, lcsc = part
    sh.add_component(lib_id, ref, value, at=at,
                     fields={"LCSC Part": lcsc})
    sh.wire_pins(ref, pins)


def build(project=None) -> schlib.Sheet:
    sh = schlib.Sheet("mcu", title="coil-driver: MCU (ESP32-S3)",
                      paper="A3", pwr_base=201, project=project)

    # --- module + 3V3 decoupling (Espressif WROOM-1 Fig. 7: 22 uF + 0.1 uF)
    sh.place_ic_with_decoupling(
        "U201", ESP, "ESP32-S3-WROOM-1-N8", at=(177.8, 127.0),
        pins=U201_PINS, expect=U201_EXPECT,
        decoupling=[
            {"cap": "C201", "pin": "2", "rail": "+3V3", "value": "22uF",
             "lib_id": C22U[0]},
            {"cap": "C202", "pin": "2", "rail": "+3V3", "value": "100nF",
             "lib_id": C100N[0]},
        ],
        caps_at=(38.1, 152.4), caps_dx=25.4)
    for ref, part in (("C201", C22U), ("C202", C100N)):
        sh.sch.components.get(ref).set_property("LCSC Part", part[2])

    # --- EN: 10k pull-up, 1 uF to GND (tau 10 ms), reset button to GND
    _two_pin(sh, R10K, "R201", (38.1, 40.64), {"1": "+3V3", "2": "EN"})
    _two_pin(sh, C1U, "C203", (63.5, 40.64), {"1": "EN", "2": "GND"})
    sh.add_component(SW, "SW201", "RESET", at=(76.2, 76.2))
    # TS-1187A: the extraction does not say which pads are joined inside,
    # so wire the diagonal (A signal, D GND, B/C no-connect): it switches
    # whichever pairs are internally common.
    sh.wire_pins("SW201", {"1": "EN", "2": "NC", "3": "NC", "4": "GND"})

    # --- BOOT: GPIO0 to GND while pressed (internal pull-up keeps it high;
    # no external pull, GPIO45/46 likewise left to their internal pulls)
    sh.add_component(SW, "SW202", "BOOT", at=(114.3, 76.2))
    sh.wire_pins("SW202", {"1": "BOOT", "2": "NC", "3": "NC", "4": "GND"})  # diagonal, as SW201

    # --- power LED: +3V3 - R202 330 - D201 green - GND (~2 mA)
    _two_pin(sh, R330, "R202", (88.9, 40.64), {"1": "+3V3", "2": "PWR_LED_A"})
    sh.add_component(LED_G, "D201", "green", at=(38.1, 76.2),
                     fields={"LCSC Part": "C2297"})
    sh.wire_pins("D201", {"1": "PWR_LED_A", "2": "GND"})

    # --- pin-note pulls (blocks.md MCU): fan on while ESP in reset; kick
    # line cannot float and clock the watchdog
    _two_pin(sh, R10K, "R203", (114.3, 40.64), {"1": "+3V3", "2": "FAN_PWM"})
    _two_pin(sh, R100K, "R204", (139.7, 40.64), {"1": "WDOG_KICK", "2": "GND"})

    # --- series 10k on the trip-source inputs (see module docstring)
    for i, (ref, net) in enumerate((("R205", "CMP_COIL"), ("R206", "CMP_OC"),
                                    ("R207", "CMP_OT"), ("R208", "LOOP_OK"))):
        _two_pin(sh, R10K, ref, (38.1 + i * 25.4, 203.2),
                 {"1": net, "2": f"{net}_IO"})

    # --- UART0 test header: 1 TXD0 (ESP out), 2 RXD0 (ESP in), 3 GND
    sh.add_component(HDR, "J201", "UART0", at=(158.75, 76.2),
                     fields={"LCSC Part": "C27985188"})
    sh.wire_pins("J201", {"1": "UART_TX", "2": "UART_RX", "3": "GND"})

    # --- global rails: one power symbol each, hung on a 2-pin part's stub
    # (save turns the other local +3V3/GND labels into these symbols)
    sh.power_symbol_at_pin("R201", "1", "power:+3V3")
    sh.power_symbol_at_pin("C203", "2", "power:GND")

    # --- hierarchical pins: two columns clear of the module
    for i, (net, shape) in enumerate(HIER):
        col, row = divmod(i, 15)
        sh.hier_pin(net, shape=shape,
                    at=(274.32 + col * 55.88, 30.48 + row * 7.62))
    return sh


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out_dir = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    project = argv[1] if len(argv) > 1 else None
    try:
        sh = build(project)
        path = sh.save(out_dir)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"script": "gen.mcu", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.mcu", "status": "pass",
                      "sheet": str(path),
                      "hier_pins": sorted(sh.hier_pins),
                      "decoupling": len(sh.decoupling)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
