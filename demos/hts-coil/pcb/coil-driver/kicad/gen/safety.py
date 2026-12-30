"""coil-driver safety sheet: threshold reference, comparators, trip latch.

Blocks (architecture/blocks.md, safety): U505 OPA2333 makes REF_THR_3V5
(1.388 x REF_2V5) and a REF_2V5 buffer; every threshold has its own divider.
Four TLV7022 open-drain duals on +5V_A, 10k pull-ups to +3V3, each channel
with hysteresis (series R into +, 1M from the output to +):
  U501 COIL_HI / COIL_LO on INA1_OUT   -> CMP_COIL (wire-AND, low = fault)
  U502 OC1 / OC2 on OC1_AMP / OC2_AMP  -> CMP_OC   (wire-AND, low = fault)
  U503 OT / NTC_OPEN on the NTC node   -> CMP_OT   (wire-AND, low = fault)
  U504 SW_SENSE (Q3G / 4) and SP_ZERO (DAC_VOUT under 44.2 mV, high = zero)
No RC after any comparator output (the GPIO edge interrupts need one edge).

Latch U506 74LVC1G74 on +3V3: Q = ARMED, /Q = TRIPPED, /SD tied high,
/RD = TRIP_BUS (10k pull-up), D = SP_ZERO, CP = RESET button through
10k/1 uF and a 74LVC2G14 Schmitt (U507; its other gate makes LOOP_OK from
the arm loop). TRIP_BUS and SP_ZERO rise through 10k pull-ups (about
800 and 100 ns/V, over the latch's 10 ns/V input limit), so each reaches
the latch through a 74LVC2G14 used as a non-inverting Schmitt buffer
(two gates in series): U510 TRIP_BUS -> TRIP_RD_N -> /RD, U511 SP_ZERO ->
SP_ZERO_D -> D. CP comes from U507, already a Schmitt output. TRIP_BUS is a BAT54A diode-AND (common anode on the bus):
CMP_COIL, CMP_OC, CMP_OT, LOOP_OK, WDOG_OK_N and POR_OK_N each pull it low;
Q501 (gate TRIP_REQ, 10k pull-up: high = trip, so an ESP in reset or
unpowered trips) and the TRIP button pull it directly. So the latch powers
up tripped (POR_OK_N holds /RD low 65 ms; loop R417 holds ARMED low before +3V3),
only RESET clears it and only while SP_ZERO is high, and firmware can trip
it but has no path to CP or D except the setpoint itself.
U508 74LVC1G123 watchdog: B = WDOG_KICK, /A = GND, /CLR = POR_OK_N,
49.9k / 1 uF (about 50 ms), Q = WDOG_OK_N (low until the first kick).
U509 TPS3106K33: VDD on +3V3, SENSE from +5V_A by 100k/15k (releases by
4.64 V, trips by 3.77 V; see calcs, the 75k/10k of blocks.md never
releases at the LP2985 low limit of 4.825 V), both open-drain
outputs on POR_OK_N with a 10k pull-up to +3V3 only; /MR left open
(internal pull-up).

Pulls placed elsewhere: WDOG_KICK 100k pull-down (mcu R204). CLAMP_G and its
inverter are on loop (Q404); ARMED is exposed to loop.

Refdes range 501-599, pwr_base=501. Values: design/calcs.d/safety.yaml.

Rebuild flat: python kicad/gen/safety.py OUT_DIR [PROJECT_DIR]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/modules/pcb-flow/scripts"))

import schlib  # noqa: E402

# parts: lib_id, or (lib_id, value, LCSC part); footprints are the symbols' own
CMP = ("aiee:TLV7022DDFR", "TLV7022", "C2862588")
OPA = ("aiee:OPA2333AIDR", "OPA2333", "C38732")
FF = ("aiee:74LVC1G74DP,125", "74LVC1G74", "C458768")
SCH = ("aiee:74LVC2G14GW", "74LVC2G14", "C6085")
MONO = ("aiee:74LVC1G123DP,125", "74LVC1G123", "C513291")
SUP = ("aiee:TPS3106K33DBVR", "TPS3106K33", "C129324")
DIO = ("aiee:BAT54A,215", "BAT54A", "C130910")   # 1, 2 cathodes; 3 anode
ESD1 = ("aiee:ESD5Z5.0T1G", "ESD5Z5.0", "C82044")  # 1 cathode, 2 anode
NMOS = ("aiee:2N7002", "2N7002", "C8545")
SW = "aiee:TS-1187A-B-A-B"                        # C318884, pads A-B / C-D
LED_G = ("aiee:0805G", "green", "C2297")          # KT-0805G, 1=A 2=K
LED_R = ("aiee:KT-0603R", "red", "C2286")         # 1=A 2=K
R330 = ("aiee:0603WAF3300T5E", "330", "C23138")
R680 = ("aiee:0603WAF6800T5E", "680", "C23228")
R1K = ("aiee:0603WAF1001T5E", "1k", "C21190")
R1K8 = ("aiee:0603WAF1801T5E", "1.8k", "C4177")
R10K = ("aiee:0603WAF1002T5E", "10k", "C25804")
# 0.1 % thin film for the threshold dividers (log/P4: worst-case trips)
P_R2K05 = ("aiee:RT0603BRD072K05L", "2.05k", "C705757")
P_R3K3 = ("aiee:RT0603BRD073K3L", "3.3k", "C309653")
P_R3K92 = ("aiee:RT0603BRD073K92L", "3.92k", "C728591")
P_R10K = ("aiee:ARG03BTC1002", "10k", "C309083")
P_R10K1 = ("aiee:TNPW060310K1BEEA", "10.1k", "C4353204")
P_R12K4 = ("aiee:RT0603BRD0712K4L", "12.4k", "C861102")
P_R23K7 = ("aiee:RT0603BRD0723K7L", "23.7k", "C861245")
R30K = ("aiee:0603WAF3002T5E", "30k", "C22984")
R49K9 = ("aiee:0603WAF4992T5E", "49.9k", "C23184")
R15K = ("aiee:0603WAF1502T5E", "15k", "C22809")
R100K = ("aiee:0603WAF1003T5E", "100k", "C25803")
R1M = ("aiee:0603WAF1004T5E", "1M", "C22935")
C100N = ("aiee:CC0603KRX7R9BB104", "100nF", "C14663")
C1U = ("aiee:CL10A105KB8NNNC", "1uF", "C15849")

SCH_EXPECT = {"1": "1A", "2": "GND", "3": "2A", "4": "2Y", "5": "VCC", "6": "1Y"}
CMP_EXPECT = {"1": "OUTA", "2": "INA-", "3": "INA+", "4": "VEE",
              "5": "INB+", "6": "INB-", "7": "OUTB", "8": "VCC"}

# comparator pins: (ref, OUTA, INA-, INA+, INB+, INB-, OUTB)
CMPS = [
    ("U501", "CMP_COIL", "INA1_OUT", "COILHI_P", "COILLO_P", "REF_WIN_LO",
     "CMP_COIL"),
    ("U502", "CMP_OC", "OC1_AMP", "OC1_P", "OC2_P", "OC2_AMP", "CMP_OC"),
    ("U503", "CMP_OT", "REF_OT", "OT_P", "NOPEN_P", "NTC", "CMP_OT"),
    ("U504", "SW_SENSE", "REF_1V25", "SWS_P", "SPZ_P", "DAC_VOUT", "SP_ZERO"),
]

# two-pin parts: ref, part, pin 1 net, pin 2 net
TWO_PIN = [
    # threshold reference: U505A gain 1 + 3.92k/10.1k = 1.388 (3.470 V)
    ("R501", P_R3K92, "REF_THR_3V5", "REF_FB"),
    ("R502", P_R10K1, "REF_FB", "GND"),
    # U501 COIL_HI: + = REF_THR_3V5 via 10k, 1M hysteresis
    ("R503", R10K, "REF_THR_3V5", "COILHI_P"),
    ("R504", R1M, "COILHI_P", "CMP_COIL"),
    # U501 COIL_LO: + = INA1_OUT via 10k, - = REF_WIN_LO
    ("R505", R10K, "INA1_OUT", "COILLO_P"),
    ("R506", R1M, "COILLO_P", "CMP_COIL"),
    ("R507", P_R12K4, "REF_THR_3V5", "REF_WIN_LO"),
    ("R508", P_R10K, "REF_WIN_LO", "GND"),
    ("R509", R10K, "+3V3", "CMP_COIL"),
    # U502 OC1 / OC2: + = own threshold via 10k, - = x40 amp output
    ("R510", R10K, "REF_OC1", "OC1_P"),
    ("R511", R1M, "OC1_P", "CMP_OC"),
    ("R512", P_R2K05, "REF_THR_3V5", "REF_OC1"),
    ("R513", P_R10K, "REF_OC1", "GND"),
    ("R514", R10K, "REF_OC2", "OC2_P"),
    ("R515", R1M, "OC2_P", "CMP_OC"),
    ("R516", P_R2K05, "REF_THR_3V5", "REF_OC2"),
    ("R517", P_R10K, "REF_OC2", "GND"),
    ("R518", R10K, "+3V3", "CMP_OC"),
    # U503 OT: + = NTC via 10k, - = REF_OT (0.7418 V, trips 78.3-79.9 C)
    ("R519", R10K, "NTC", "OT_P"),
    ("R520", R1M, "OT_P", "CMP_OT"),
    ("R521", P_R23K7, "REF_BUF_2V5", "REF_OT"),
    ("R522", P_R10K, "REF_OT", "GND"),
    # U503 NTC_OPEN: + = REF_NOPEN (2.344 V, about -9 C) via 10k, - = NTC
    ("R523", R10K, "REF_NOPEN", "NOPEN_P"),
    ("R524", R1M, "NOPEN_P", "CMP_OT"),
    ("R525", R1K, "REF_BUF_2V5", "REF_NOPEN"),
    ("R526", R15K, "REF_NOPEN", "GND"),
    ("R527", R10K, "+3V3", "CMP_OT"),
    # heatsink NTC bias (NTC low side on J_NTC, io) and the ADC feed
    ("R528", P_R3K3, "REF_BUF_2V5", "NTC"),
    ("R529", R1K, "NTC", "NTC_HS"),
    ("C510", C100N, "NTC_HS", "GND"),
    # NTC cable ESD (P8, check_esd): ESD5Z5.0 at J_NTC, cathode on /NTC.
    # Not a 1 uF shunt: that lags the OT trip and slows the open-NTC trip.
    # IR 50 nA max at 5 V: under 0.2 mV on the 3.3k/NTC node.
    ("D504", ESD1, "NTC", "GND"),
    # U504 SW_SENSE: Q3G / 4 via 10k on +, - = 1.25 V
    ("R530", R30K, "Q3G", "SWS_DIV"),
    ("R531", R10K, "SWS_DIV", "GND"),
    ("R532", R10K, "SWS_DIV", "SWS_P"),
    ("R533", R1M, "SWS_P", "SW_SENSE"),
    ("R534", R10K, "REF_BUF_2V5", "REF_1V25"),
    ("R535", R10K, "REF_1V25", "GND"),
    ("R536", R10K, "+3V3", "SW_SENSE"),
    # U504 SP_ZERO: + = 44.2 mV via 1k (over the MCP4725 worst zero-code
    # output 24.75 mV plus the 8 mV TLV7022 offset; see calcs), - = DAC_VOUT
    # (the DAC pin itself, before R403 and the Q401 clamp)
    ("R537", R1K, "REF_SPZ", "SPZ_P"),
    ("R538", R1M, "SPZ_P", "SP_ZERO"),
    ("R539", R100K, "REF_BUF_2V5", "REF_SPZ"),
    ("R540", R1K8, "REF_SPZ", "GND"),
    ("R541", R10K, "+3V3", "SP_ZERO"),
    # trip bus pull-up, TRIP_REQ pull-up (high = trip). ARMED's pull-down
    # is loop's R417 10k at the UCC27517 IN+ (R544 100k removed: duplicate)
    ("R542", R10K, "+3V3", "TRIP_BUS"),
    ("R543", R10K, "+3V3", "TRIP_REQ"),
    # latch outputs: green ARMED LED, TRIP_SENSE, red TRIPPED LED
    ("R545", R330, "ARMED", "ARM_LED"),
    ("D510", LED_G, "ARM_LED", "GND"),
    ("R546", R1K, "TRIPPED", "TRIP_SENSE"),
    ("R547", R680, "TRIPPED", "TRIP_LED"),
    ("D511", LED_R, "TRIP_LED", "GND"),
    # RESET button debounce into U507 gate 1
    ("R548", R10K, "+3V3", "RST_BTN"),
    ("C511", C1U, "RST_BTN", "GND"),
    # arm loop: 10k pull-up on the loop node, 1k / 100 nF into U507 gate 2
    ("R549", R10K, "+3V3", "LOOP_IN"),
    ("R550", R1K, "LOOP_IN", "LOOP_RC"),
    ("C512", C100N, "LOOP_RC", "GND"),
    # arm loop cable ESD (P8, check_esd): the key switch in the lid is
    # touched by the operator. ESD5Z5.0 at J_LOOP, cathode on /LOOP_IN;
    # 3.3 V working is under its 5 V stand-off, IR 50 nA on the 10k pull-up.
    ("D505", ESD1, "LOOP_IN", "GND"),
    # watchdog timing: Rext to VCC at REXT/CEXT, Cext across CEXT pins
    ("R551", R49K9, "+3V3", "WD_RX"),
    ("C513", C1U, "WD_RX", "WD_CX"),
    # supervisor: open-drain pull-up to +3V3, SENSE divider from +5V_A
    ("R552", R10K, "+3V3", "POR_OK_N"),
    ("R553", R100K, "+5V_A", "POR_SENSE"),
    ("R554", R15K, "POR_SENSE", "GND"),
]

# interface nets (sheets.md) -> hierarchical label shape
HIER = [
    ("INA1_OUT", "input"), ("OC1_AMP", "input"), ("OC2_AMP", "input"),
    ("NTC", "input"), ("DAC_VOUT", "input"), ("Q3G", "input"),
    ("LOOP_IN", "input"), ("WDOG_KICK", "input"), ("TRIP_REQ", "input"),
    ("NTC_HS", "output"), ("SW_SENSE", "output"), ("TRIP_SENSE", "output"),
    ("CMP_OT", "output"), ("LOOP_OK", "output"), ("CMP_COIL", "output"),
    ("CMP_OC", "output"), ("ARMED", "output"),
]

GRID = 55.88     # two-pin grid pitch (x), room for both net labels
ROW = 17.78      # two-pin grid pitch (y)
PER_COL = 7      # two-pin parts per grid column


def _two_pin(sh, part, ref, at, pins):
    lib_id, value, lcsc = part
    sh.add_component(lib_id, ref, value, at=at,
                     fields={"LCSC Part": lcsc})
    sh.wire_pins(ref, pins)


def _ic(sh, ref, part, at, pins, expect, vcc_pin, rail, cap, caps_at):
    lib_id, value, lcsc = part
    sh.place_ic_with_decoupling(
        ref, lib_id, value, at=at, pins=pins, expect=expect,
        decoupling=[{"cap": cap, "pin": vcc_pin, "rail": rail,
                     "value": "100nF", "lib_id": C100N[0]}],
        caps_at=caps_at, caps_dx=25.4)
    sh.sch.components.get(ref).set_property("LCSC Part", lcsc)
    sh.sch.components.get(cap).set_property("LCSC Part", C100N[2])


def build(project=None) -> schlib.Sheet:
    sh = schlib.Sheet("safety", title="coil-driver: safety latch",
                      paper="A2", pwr_base=501, project=project)

    # --- comparators U501-U504 (+5V_A, outputs pulled to +3V3)
    for i, (ref, oa, ina_m, ina_p, inb_p, inb_m, ob) in enumerate(CMPS):
        x = 30.48 + i * 127.0
        _ic(sh, ref, CMP, (x, 38.1),
            {"1": oa, "2": ina_m, "3": ina_p, "4": "GND",
             "5": inb_p, "6": inb_m, "7": ob, "8": "+5V_A"},
            CMP_EXPECT, "8", "+5V_A", f"C{501 + i}", (x, 66.04))

    # --- threshold reference U505: A = x1.388, B = unity buffer
    _ic(sh, "U505", OPA, (30.48, 99.06),
        {"1": "REF_THR_3V5", "2": "REF_FB", "3": "REF_2V5", "4": "GND",
         "5": "REF_2V5", "6": "REF_BUF_2V5", "7": "REF_BUF_2V5",
         "8": "+5V_A"},
        {"1": "OUTA", "2": "INA-", "3": "INA+", "4": "V-", "5": "INB+",
         "6": "INB-", "7": "OUTB", "8": "V+"},
        "8", "+5V_A", "C505", (30.48, 127.0))

    # --- latch U506: Q = ARMED, /Q = TRIPPED, /SD high, /RD = trip bus
    _ic(sh, "U506", FF, (177.8, 99.06),
        {"1": "RST_CLK", "2": "SP_ZERO_D", "3": "TRIPPED", "4": "GND",
         "5": "ARMED", "6": "TRIP_RD_N", "7": "+3V3", "8": "+3V3"},
        {"1": "CP", "2": "D", "3": "Q", "4": "GND", "5": "Q", "6": "R",
         "7": "S", "8": "VCC"},
        "8", "+3V3", "C506", (177.8, 127.0))

    # --- Schmitt buffers U510 / U511: two inverters in series each, so
    # the slow pulled-up edges reach /RD and D clean and with no inversion
    for ref, cap, x, src, mid, dst in (
            ("U510", "C514", 381.0, "TRIP_BUS", "TRIP_BUS_I", "TRIP_RD_N"),
            ("U511", "C515", 457.2, "SP_ZERO", "SP_ZERO_I", "SP_ZERO_D")):
        _ic(sh, ref, SCH, (x, 154.94),
            {"1": src, "6": mid, "3": mid, "4": dst, "2": "GND", "5": "+3V3"},
            SCH_EXPECT, "5", "+3V3", cap, (x + 33.02, 154.94))

    # --- Schmitt U507: gate 1 RESET -> RST_CLK, gate 2 arm loop -> LOOP_OK
    _ic(sh, "U507", SCH, (266.7, 99.06),
        {"1": "RST_BTN", "6": "RST_CLK", "3": "LOOP_RC", "4": "LOOP_OK",
         "2": "GND", "5": "+3V3"},
        SCH_EXPECT, "5", "+3V3", "C507", (266.7, 127.0))

    # --- watchdog U508: B = kick, /A = GND, /CLR = POR_OK_N
    _ic(sh, "U508", MONO, (355.6, 99.06),
        {"1": "GND", "2": "WDOG_KICK", "3": "POR_OK_N", "4": "GND",
         "5": "WDOG_OK_N", "6": "WD_CX", "7": "WD_RX", "8": "+3V3"},
        {"1": "A", "2": "B", "3": "CLR", "4": "GND", "5": "Q",
         "6": "CEXT", "7": "REXT", "8": "VCC"},
        "8", "+3V3", "C508", (355.6, 127.0))

    # --- supervisor U509: both open-drain outputs on POR_OK_N, /MR open
    _ic(sh, "U509", SUP, (469.9, 99.06),
        {"1": "POR_OK_N", "2": "GND", "3": "NC", "4": "POR_SENSE",
         "5": "POR_OK_N", "6": "+3V3"},
        {"1": "RSTVDD", "2": "GND", "3": "MR", "4": "SENSE",
         "5": "RSTSENSE", "6": "VDD"},
        "6", "+3V3", "C509", (469.9, 127.0))

    # --- trip bus: BAT54A common anode (pin 3) on the bus, cathodes 1, 2
    for i, (ref, k1, k2) in enumerate((
            ("D501", "CMP_COIL", "CMP_OC"),
            ("D502", "CMP_OT", "LOOP_OK"),
            ("D503", "WDOG_OK_N", "POR_OK_N"))):
        sh.add_component(DIO[0], ref, DIO[1], at=(30.48 + i * 50.8, 154.94),
                         fields={"LCSC Part": DIO[2]})
        sh.wire_pins(ref, {"1": k1, "2": k2, "3": "TRIP_BUS"})

    # Q501: TRIP_REQ high pulls the bus low (firmware trip, never clear)
    sh.add_component(NMOS[0], "Q501", NMOS[1], at=(190.5, 154.94),
                     fields={"LCSC Part": NMOS[2]},
                     expect={"1": "G", "2": "S", "3": "D"})
    sh.wire_pins("Q501", {"1": "TRIP_REQ", "2": "GND", "3": "TRIP_BUS"})

    # buttons: TS-1187A A-B one contact side, C-D the other
    sh.add_component(SW, "SW501", "RESET", at=(254.0, 154.94),
                     fields={"LCSC Part": "C318884"})
    sh.wire_pins("SW501", {"1": "RST_BTN", "2": "RST_BTN", "3": "GND",
                           "4": "GND"})
    sh.add_component(SW, "SW502", "TRIP", at=(317.5, 154.94),
                     fields={"LCSC Part": "C318884"})
    sh.wire_pins("SW502", {"1": "TRIP_BUS", "2": "TRIP_BUS", "3": "GND",
                           "4": "GND"})

    # --- two-pin parts on a grid
    for i, (ref, part, n1, n2) in enumerate(TWO_PIN):
        col, row = divmod(i, PER_COL)
        _two_pin(sh, part, ref, (25.4 + col * GRID, 182.88 + row * ROW),
                 {"1": n1, "2": n2})

    # --- global rails: one power symbol each on a stub end
    # (save turns the other local rail labels into these symbols)
    sh.power_symbol_at_pin("R509", "1", "power:+3V3")
    sh.power_symbol_at_pin("R502", "2", "power:GND")
    sh.power_symbol_at_pin("R553", "1", "power:+5V")      # value +5V_A
    sh.power_symbol_at_pin("U505", "3", "power:+2V5")     # value REF_2V5

    # --- bring-up test pads on the comparator references
    for i, net in enumerate(("REF_1V25", "REF_BUF_2V5", "REF_THR_3V5")):
        ref = f"TP{501 + i}"
        sh.add_component("Connector:TestPoint", ref, net,
                         at=(381.0 + i * 15.24, 154.94),
                         footprint="TestPoint:TestPoint_Pad_D1.5mm")
        sh.wire_pin(ref, "1", net)

    # --- hierarchical pins: a block under the grid (inputs, then outputs)
    for i, (net, shape) in enumerate(HIER):
        col, row = divmod(i, 3)
        sh.hier_pin(net, shape=shape,
                    at=(25.4 + col * 50.8, 307.34 + row * 7.62))
    return sh


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out_dir = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    project = argv[1] if len(argv) > 1 else None
    try:
        sh = build(project)
        path = sh.save(out_dir)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"script": "gen.safety", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.safety", "status": "pass",
                      "sheet": str(path),
                      "hier_pins": sorted(sh.hier_pins),
                      "decoupling": len(sh.decoupling)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
