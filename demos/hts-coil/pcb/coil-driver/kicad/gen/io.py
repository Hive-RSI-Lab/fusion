"""coil-driver io sheet: off-board connectors, heater, fan drive, VBAT monitor.

Blocks (architecture/blocks.md: Heater, Fan, VBAT monitor, Gate return and
Kelvin topology; brief/DESIGN.md 3.2 connector pin lists):

- J601 J_TAP, J602 J_SHUNT, J603 J_GATE, J605 J_RTD, J607 J_VBAT, J609 J_HEAT:
  MX15 3.5 mm pluggable headers. J604 J_HALL, J606 J_NTC, J608 J_LOOP: JST XH.
  J610 J_FAN: Molex 47053 4-pin fan header.
- Every cable net leaves as a hierarchical pin with its sheets.md name; the
  tap clamps, gate pull-downs/zeners and Hall divider sit on the sheets that
  use them (analog_front, loop), so the connectors carry no parts here.
- J_GATE pin 6 is the cable shield, tied to GND at the board end only.
- J_VBAT cell- (VBAT_N) is the single point where board GND meets the power
  return: NT601 net tie VBAT_N - GND. VBAT_P -> R601 100k / R602 300k ->
  C601 100 nF -> VBAT_MON (3.65 V reads 2.74 V).
- Heater: VBUS -> F601 PTC 0.75 A hold -> HEAT_P -> J609 H1+ and H2+.
  Q601 AO3400A low side, gate = HEATER_EN1 via R603 100 ohm, R604 100k
  pull-down (the blocks.md MCU pin-note HEATER_EN1 pull-down). JP601 puts the
  drain on H1- or H2-. D601 SS14 freewheel HEAT_P <- drain.
- Fan: J610 1 FAN_RTN (switched fan return, Q602 low side), 2 +12V, 3 FAN_TACH (R605 10k to
  +3V3, D604 BAV99 clamp to +3V3/GND, TP601), 4 FAN_PWM_OUT (Q603 2N7002
  open drain, inverted duty). FAN_PWM -> R606 100 ohm -> D603 BAT54A -> Q602
  gate held by R607 100k / C602 10 nF (1 ms). D602 SS14 freewheel across
  the fan supply. The FAN_PWM 10k pull-up is R203 on the mcu sheet.
- H601-H604 M3 mounting holes, not connected.

Refdes 601-699, #PWR from 601 (pwr_base=601). Values: design/calcs.d/io.yaml.

The module name shadows stdlib `io` (always imported first): load this file
with importlib.util.spec_from_file_location, not `import io`.

Rebuild flat: python kicad/gen/io.py OUT_DIR [PROJECT_DIR]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/modules/pcb-flow/scripts"))

import schlib  # noqa: E402

# lib_id, value, LCSC part
MX4 = "aiee:MX15EDGRC-3.5-04P-GN01-CU-A"    # C5188297
MX6 = "aiee:MX15EDGRC-3.5-06P-GN01-CU-A"    # C5188299
MX2 = "aiee:MX15EDGRC-3.5-02P-GN01-CU-A"    # C5188295
XH3 = "aiee:B3B-XH-A"                       # C144394
XH2 = "aiee:B2B-XH-A"                       # C158012
FAN = "aiee:47053-1000"                     # C240840
HDR3 = "aiee:HC-PZ254-11.5L-1X3PZ"          # C27985188
PTC = "aiee:SMD1206P075TF_13.2_C39831903"   # C39831903
NMOS = "aiee:AO3400A"                       # C20917, 1 G 2 S 3 D
SMALL_NMOS = "aiee:2N7002"                  # C8545, 1 G 2 S 3 D
SCHOTTKY = "aiee:SS14"                      # C2480, 1 K 2 A
BAT54A = "aiee:BAT54A,215"                  # C130910, 1/2 K, 3 common A
BAV99 = "aiee:BAV99,215"                    # C2500, 1 A, 2 K, 3 K1/A2
R100 = ("aiee:0603WAF1000T5E", "100", "C22775")
R10K = ("aiee:0603WAF1002T5E", "10k", "C25804")
R100K = ("aiee:0603WAF1003T5E", "100k", "C25803")
R300K = ("aiee:0603WAF3003T5E", "300k", "C23024")
C100N = ("aiee:CC0603KRX7R9BB104", "100nF", "C14663")
C10N = ("aiee:0603B103K500NT", "10nF", "C57112")

# connector ref, lib_id, value, LCSC, {pad: interface net} (DESIGN.md 3.2)
CABLES = [
    ("J601", MX4, "J_TAP", "C5188297",
     {"1": "COIL_P", "2": "COIL_N", "3": "COIL_CT", "4": "TAP_SHLD"}),
    ("J602", MX4, "J_SHUNT", "C5188297",
     {"1": "S1_P", "2": "S1_N", "3": "S2_P", "4": "S2_N"}),
    ("J603", MX6, "J_GATE", "C5188299",
     {"1": "Q1G", "2": "Q2G", "3": "Q3G", "4": "Q1S", "5": "Q2S"}),
    ("J605", MX4, "J_RTD", "C5188297",
     {"1": "RTD_FP", "2": "RTD_SP", "3": "RTD_SN", "4": "RTD_FN"}),
    ("J604", XH3, "J_HALL", "C144394", {"2": "HALL_RAW"}),
    ("J606", XH2, "J_NTC", "C158012", {"1": "NTC"}),
    ("J608", XH2, "J_LOOP", "C158012", {"1": "LOOP_IN"}),
]
# connector pins on rails / sheet-local nets
CABLE_RAILS = {
    "J603": {"6": "GND"},                    # cable shield, board end only
    "J604": {"1": "+3V3_A", "3": "GND"},
    "J606": {"2": "GND"},
    "J608": {"2": "GND"},
}


def _two_pin(sh, part, ref, at, pins, rotation=0):
    lib_id, value, lcsc = part
    sh.add_component(lib_id, ref, value, at=at, rotation=rotation,
                     fields={"LCSC Part": lcsc})
    sh.wire_pins(ref, pins)


def _part(sh, lib_id, ref, value, lcsc, at, pins, expect=None, rotation=0):
    sh.add_component(lib_id, ref, value, at=at, rotation=rotation,
                     fields={"LCSC Part": lcsc}, expect=expect)
    sh.wire_pins(ref, pins)


def build(project=None) -> schlib.Sheet:
    sh = schlib.Sheet("io", title="coil-driver: io (connectors, heater, fan)",
                      paper="A3", pwr_base=601, project=project)

    # --- cable connectors: interface pins straight off the connector pads
    for i, (ref, lib_id, value, lcsc, nets) in enumerate(CABLES):
        col, row = divmod(i, 4)
        at = (38.1 + col * 63.5, 38.1 + row * 50.8)
        sh.add_component(lib_id, ref, value, at=at,
                         fields={"LCSC Part": lcsc})
        for pad, net in nets.items():
            sh.hier_pin(net, shape="passive", ref=ref, pad=pad)
        if ref in CABLE_RAILS:
            sh.wire_pins(ref, CABLE_RAILS[ref])

    # --- J_VBAT: cell sense pair, star GND tie, VBAT_MON divider + filter
    sh.add_component(MX2, "J607", "J_VBAT", at=(101.6, 190.5),
                     fields={"LCSC Part": "C5188295"})
    sh.wire_pins("J607", {"1": "VBAT_P", "2": "VBAT_N"})
    sh.add_component("Device:NetTie_2", "NT601", "NetTie_2",
                     at=(101.6, 228.6),
                     footprint="NetTie:NetTie-2_SMD_Pad0.5mm")
    sh.wire_pins("NT601", {"1": "VBAT_N", "2": "GND"})
    _two_pin(sh, R100K, "R601", (139.7, 190.5),
             {"1": "VBAT_P", "2": "VBAT_MON"})
    _two_pin(sh, R300K, "R602", (165.1, 190.5),
             {"1": "VBAT_MON", "2": "GND"})
    _two_pin(sh, C100N, "C601", (190.5, 190.5),
             {"1": "VBAT_MON", "2": "GND"})

    # --- heater: VBUS - F601 - HEAT_P - J609 - JP601 - Q601 low side
    _two_pin(sh, (PTC, "0.75 A", "C39831903"), "F601", (165.1, 38.1),
             {"1": "VBUS", "2": "HEAT_P"})
    sh.add_component(MX4, "J609", "J_HEAT", at=(190.5, 38.1),
                     fields={"LCSC Part": "C5188297"})
    # DESIGN.md 3.2: heater 1 +/-, heater 2 +/-
    sh.wire_pins("J609", {"1": "HEAT_P", "2": "HEAT1_RTN",
                          "3": "HEAT_P", "4": "HEAT2_RTN"})
    sh.add_component(HDR3, "JP601", "HEATER_SEL", at=(228.6, 38.1),
                     fields={"LCSC Part": "C27985188"})
    sh.wire_pins("JP601", {"1": "HEAT1_RTN", "2": "HEAT_D", "3": "HEAT2_RTN"})
    _part(sh, SCHOTTKY, "D601", "SS14", "C2480", (165.1, 76.2),
          {"1": "HEAT_P", "2": "HEAT_D"}, expect={"1": "K", "2": "A"})
    _part(sh, NMOS, "Q601", "AO3400A", "C20917", (203.2, 88.9),
          {"1": "HEAT_G", "2": "GND", "3": "HEAT_D"},
          expect={"1": "G", "2": "S", "3": "D"})
    sh.add_component(R100[0], "R603", R100[1], at=(165.1, 114.3),
                     fields={"LCSC Part": R100[2]})
    sh.hier_pin("HEATER_EN1", shape="input", ref="R603", pad="1")
    sh.wire_pin("R603", "2", "HEAT_G")
    _two_pin(sh, R100K, "R604", (190.5, 127.0), {"1": "HEAT_G", "2": "GND"})

    # --- fan: J610 + Q602 low side (held on by a diode peak hold),
    # Q603 open drain on the PWM pin, tach pull-up / clamp / test point
    sh.add_component(FAN, "J610", "J_FAN", at=(266.7, 38.1),
                     fields={"LCSC Part": "C240840"})
    sh.wire_pins("J610", {"1": "FAN_RTN", "2": "+12V",
                          "3": "FAN_TACH", "4": "FAN_PWM_OUT"})
    _part(sh, SCHOTTKY, "D602", "SS14", "C2480", (304.8, 38.1),
          {"1": "+12V", "2": "FAN_RTN"}, expect={"1": "K", "2": "A"})
    _part(sh, NMOS, "Q602", "AO3400A", "C20917", (279.4, 88.9),
          {"1": "FAN_LS_G", "2": "GND", "3": "FAN_RTN"},
          expect={"1": "G", "2": "S", "3": "D"})
    _part(sh, SMALL_NMOS, "Q603", "2N7002", "C8545", (330.2, 88.9),
          {"1": "FAN_PWM", "2": "GND", "3": "FAN_PWM_OUT"},
          expect={"1": "G", "2": "S", "3": "D"})
    _two_pin(sh, R100, "R606", (241.3, 127.0), {"1": "FAN_PWM", "2": "FAN_CHG"})
    # BAT54A (Nexperia, SOT-23): pins 1, 2 cathodes, pin 3 common anode;
    # both diodes in parallel from FAN_CHG to the held gate node
    _part(sh, BAT54A, "D603", "BAT54A", "C130910", (266.7, 127.0),
          {"1": "FAN_LS_G", "2": "FAN_LS_G", "3": "FAN_CHG"},
          expect={"1": "K", "2": "K", "3": "A"})
    _two_pin(sh, R100K, "R607", (292.1, 127.0), {"1": "FAN_LS_G", "2": "GND"})
    _two_pin(sh, C10N, "C602", (317.5, 127.0), {"1": "FAN_LS_G", "2": "GND"})
    _two_pin(sh, R10K, "R605", (266.7, 165.1), {"1": "+3V3", "2": "FAN_TACH"})
    # BAV99 (Nexperia, SOT-23): pin 1 A(D1), pin 2 K(D2), pin 3 K(D1)=A(D2)
    _part(sh, BAV99, "D604", "BAV99", "C2500", (292.1, 165.1),
          {"1": "GND", "2": "+3V3", "3": "FAN_TACH"},
          expect={"1": "A", "2": "K", "3": "K/A"})
    sh.add_component("Connector:TestPoint", "TP601", "FAN_TACH",
                     at=(317.5, 165.1),
                     footprint="TestPoint:TestPoint_Pad_D1.5mm")
    sh.wire_pin("TP601", "1", "FAN_TACH")
    sh.add_component("Connector:TestPoint", "TP602", "HEAT_P",
                     at=(342.9, 165.1),
                     footprint="TestPoint:TestPoint_Pad_D1.5mm")
    sh.wire_pin("TP602", "1", "HEAT_P")

    # --- mounting holes (M3, not connected)
    for i in range(4):
        sh.add_component("Mechanical:MountingHole", f"H60{i + 1}",
                         "MountingHole", at=(254.0 + i * 20.32, 254.0),
                         footprint="MountingHole:MountingHole_3.2mm_M3")

    # --- global rails: one power symbol each on a pin stub (save turns the
    # other local labels of these nets into the same symbols)
    sh.power_symbol_at_pin("R602", "2", "power:GND")
    sh.power_symbol_at_pin("F601", "1", "power:VBUS")
    sh.power_symbol_at_pin("J609", "1", "power:+VDC")       # HEAT_P
    sh.power_symbol_at_pin("J610", "2", "power:+12V")
    sh.power_symbol_at_pin("R605", "1", "power:+3V3")
    sh.power_symbol_at_pin("J604", "1", "power:+3.3VA")     # +3V3_A

    # --- multi-pin interface nets: hier label cluster joined by name
    sh.hier_pin("VBAT_MON", shape="output", at=(355.6, 203.2))
    sh.hier_pin("FAN_PWM", shape="input", at=(355.6, 127.0))
    return sh


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out_dir = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    project = argv[1] if len(argv) > 1 else None
    try:
        sh = build(project)
        path = sh.save(out_dir)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"script": "gen.io", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.io", "status": "pass",
                      "sheet": str(path),
                      "hier_pins": sorted(sh.hier_pins),
                      "decoupling": len(sh.decoupling)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
