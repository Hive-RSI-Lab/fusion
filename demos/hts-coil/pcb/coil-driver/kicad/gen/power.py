"""coil-driver power sheet: USB-C entry, ESD, VBUS bulk and the four rails.

Blocks (architecture/power_tree.md, sheets.md "power"):
  J101 USB-C sink (CC1/CC2 5.1k to GND), U102 USBLC6 ESD at the connector,
  C101 47 uF tantalum (hot-plug damping, ESR 0.15 ohm) + C103 100 nF on VBUS.
  U101 LDL1117S33R  VBUS -> +3V3 (tab pin 4 = VOUT, tied to +3V3).
  U103 MT3608 boost VBUS -> +12V (EN tied to IN, L101 10 uH, D101 SS14,
       FB R103 75k / R104 4.02k: 11.79 V nominal, 12.26 V max).
       OVP backup D102 BZT52C15 + R107 1k from +12V into BST_FB: if R103
       opens, the rail clamps near 16 V instead of running to the 28 V
       switch limit (ledger pwr-boost-ovp).
  FB101 + C110 10 uF  +12V -> +12V_A.
  R105 || R106 (100 ohm 1206 each, 50 ohm) dropper + FB102 + C111 1 uF -> U104
       TPS70950 (30 V input, EN left floating = enabled: EN max 6.5 V, so it
       must not go to IN; pin 4 NC) -> +5V_A, C113 10 uF out.
  U105 XC6206P332 +5V_A -> +3V3_A.

Interface nets (sheets.md): USB_DP, USB_DN (hierarchical, to mcu).
Rails VBUS, GND, +3V3, +12V, +12V_A, +5V_A, +3V3_A are global power symbols.
Local nets: CC1, CC2, USB_DP_C, USB_DN_C (connector side of the ESD),
BST_SW (switch node, constraints.json /power/BST_SW), BST_FB, BST_OVP, LDO5_DROP,
LDO5_IN.

Refdes range 101-199, #PWR0101 up (pwr_base=101). Values and their checks:
design/calcs.d/power.yaml.

Rebuild flat: python kicad/gen/power.py OUT_DIR [PROJECT_DIR]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/modules/pcb-flow/scripts"))

import schlib  # noqa: E402

BOARD = Path(__file__).resolve().parents[2]

# ICs / connectors: lib_id, LCSC part
USBC = ("aiee:TYPE-C16PIN2MD", "C2765186")
ESD = ("aiee:USBLC6-2SC6", "C7519")
LDO33 = ("aiee:LDL1117S33R", "C435835")
BOOST = ("aiee:MT3608", "C84817")
LDO5 = ("aiee:TPS70950DBVR", "C96028")
LDO33A = ("aiee:XC6206P332MR", "C5446")
IND = ("aiee:CR6045-100M", "10uH", "C520361")
SCHOTTKY = ("aiee:SS14", "SS14", "C2480")
BEAD = ("aiee:GZ1608D601TF", "600R/100MHz", "C1002")
ZEN15 = ("aiee:BZT52C15-7-F", "15V", "C177014")

# passives: lib_id, value, LCSC part
R5K1 = ("aiee:0603WAF5101T5E", "5.1k", "C23186")
R75K = ("aiee:0603WAF7502T5E", "75k", "C23242")
R4K02 = ("aiee:0603WAF4021T5E_C23040", "4.02k", "C23040")
R1K = ("aiee:0603WAF1001T5E", "1k", "C21190")
R100 = ("aiee:1206W4F1000T5E", "100", "C17901")  # 1206 0.25 W: dropper
C47U_TA = ("aiee:TPSD476K016R0150", "47uF", "C284840")
C22U = ("aiee:CL31A226KAHNNNE", "22uF", "C12891")
C10U = ("aiee:CL21A106KAYNNNE", "10uF", "C15850")
C4U7 = ("aiee:CL10A475KO8NNNC", "4.7uF", "C19666")
C2U2 = ("aiee:CL10A225KO8NNNC", "2.2uF", "C23630")
C1U = ("aiee:CL10A105KB8NNNC", "1uF", "C15849")
C100N = ("aiee:CC0603KRX7R9BB104", "100nF", "C14663")
C10N = ("aiee:0603B103K500NT", "10nF", "C57112")

# interface nets (sheets.md) -> hierarchical label shape
HIER = [("USB_DP", "bidirectional"), ("USB_DN", "bidirectional")]

# global rails: net, power symbol, PWR_FLAG here?  A rail gets a flag only
# where no power_out pin drives it (connector, diode, bead, passives).
RAILS = [
    ("VBUS", "power:VBUS", True),       # J101 pins are passive
    ("GND", "power:GND", True),
    ("+12V", "power:+12V", True),       # driven through D101 (passive)
    ("+12V_A", "power:+12V", True),     # through FB101
    ("+3V3", "power:+3V3", False),      # U101 VOUT power_out
    ("+5V_A", "power:+5V", False),      # U104 VOUT power_out
    ("+3V3_A", "power:+3V3", False),    # U105 VOUT power_out
]
# local power-input nets fed only through passives: flag-only cluster
LOCAL_FLAGS = ["LDO5_IN"]
# rails with a bring-up test pad (TP102..)
TP_RAILS = ["VBUS", "GND", "+12V", "+12V_A", "+3V3", "+5V_A", "+3V3_A",
            "LDO5_IN"]


def _register_libs() -> None:
    """The board's aiee library and the stock power library, for a flat
    build with no sym-lib-table beside it."""
    cache = schlib.ksa.get_symbol_cache()
    lib = BOARD / "lib" / "aiee.kicad_sym"
    with schlib._quiet():
        if lib.is_file() and not schlib._known_lib("aiee"):
            cache.add_library_path(str(lib))


def _lcsc(sh, ref, lcsc):
    sh.sch.components.get(ref).set_property("LCSC Part", lcsc)


def _two_pin(sh, part, ref, at, pins, rotation=0):
    lib_id, value, lcsc = part
    sh.add_component(lib_id, ref, value, at=at, rotation=rotation,
                     fields={"LCSC Part": lcsc})
    sh.wire_pins(ref, pins)


def _dec(cap, pin, rail, part, role=None):
    ent = {"cap": cap, "pin": pin, "rail": rail, "value": part[1],
           "lib_id": part[0]}
    if role:
        ent["role"] = role
    return ent


def _ic(sh, ref, part, value, at, pins, expect, decoupling, caps_at,
        caps_dx=20.32):
    lib_id, lcsc = part
    sh.place_ic_with_decoupling(ref, lib_id, value, at=at, pins=pins,
                                expect=expect, decoupling=decoupling,
                                caps_at=caps_at, caps_dx=caps_dx)
    _lcsc(sh, ref, lcsc)
    parts = {C47U_TA[0]: C47U_TA, C22U[0]: C22U, C10U[0]: C10U, C4U7[0]: C4U7,
             C2U2[0]: C2U2, C1U[0]: C1U, C100N[0]: C100N, C10N[0]: C10N}
    for ent in decoupling:
        _lcsc(sh, ent["cap"], parts[ent["lib_id"]][2])


def build(project=None) -> schlib.Sheet:
    _register_libs()
    sh = schlib.Sheet("power", title="coil-driver: power (USB-C, rails)",
                      paper="A3", pwr_base=101, project=project)

    # ------------------------------------------------ USB-C entry (row 1)
    # Sink only: CC1/CC2 each 5.1k to GND. D+/D- of both orientations join
    # before the ESD. SBU unused. Shell (13, 14) to GND.
    sh.add_component(USBC[0], "J101", "USB-C", at=(38.1, 63.5),
                     fields={"LCSC Part": USBC[1]},
                     expect={"A1B12": "GND", "B1A12": "GND",
                             "A4B9": "VBUS", "B4A9": "VBUS",
                             "A5": "CC1", "B5": "CC2"})
    sh.wire_pins("J101", {
        "A1B12": "GND", "B1A12": "GND", "13": "GND", "14": "GND",
        "A4B9": "VBUS", "B4A9": "VBUS",
        "A5": "CC1", "B5": "CC2",
        "A6": "USB_DP_C", "B6": "USB_DP_C",
        "A7": "USB_DN_C", "B7": "USB_DN_C",
        "A8": "NC", "B8": "NC",
    })
    _two_pin(sh, R5K1, "R101", (88.9, 40.64), {"1": "CC1", "2": "GND"})
    _two_pin(sh, R5K1, "R102", (88.9, 63.5), {"1": "CC2", "2": "GND"})
    # VBUS bulk (hot-plug damping, ledger pwr-vbus-hotplug) + HF ceramic
    _two_pin(sh, C47U_TA, "C101", (88.9, 88.9), {"1": "VBUS", "2": "GND"})
    _two_pin(sh, C100N, "C103", (114.3, 88.9), {"1": "VBUS", "2": "GND"})

    # ESD at the connector: I/O1 1<->6, I/O2 3<->4, VBUS 5, GND 2
    _ic(sh, "U102", ESD, "USBLC6-2SC6", at=(152.4, 50.8),
        pins={"1": "USB_DP_C", "6": "USB_DP", "3": "USB_DN_C",
              "4": "USB_DN", "2": "GND", "5": "VBUS"},
        expect={"1": "I/O1", "2": "GND", "3": "I/O2", "4": "I/O2",
                "5": "VBUS", "6": "I/O1"},
        decoupling=[_dec("C102", "5", "VBUS", C100N)],
        caps_at=(139.7, 88.9))

    # ------------------------------------------------ +3V3 LDO (row 1)
    _ic(sh, "U101", LDO33, "LDL1117S33R", at=(228.6, 50.8),
        pins={"1": "GND", "2": "+3V3", "3": "VBUS", "4": "+3V3"},
        expect={"1": "GND", "2": "VOUT", "3": "VIN", "4": "VOUT"},
        decoupling=[_dec("C104", "3", "VBUS", C1U),
                    _dec("C105", "2", "+3V3", C4U7)],
        caps_at=(215.9, 88.9))

    # ------------------------------------------------ +12V boost (row 2)
    _ic(sh, "U103", BOOST, "MT3608", at=(63.5, 139.7),
        pins={"1": "BST_SW", "2": "GND", "3": "BST_FB", "4": "VBUS",
              "5": "VBUS", "6": "NC"},
        expect={"1": "SW", "2": "GND", "3": "FB", "4": "EN", "5": "IN"},
        decoupling=[_dec("C106", "5", "VBUS", C22U, role="reg_input"),
                    _dec("C107", "5", "VBUS", C100N, role="reg_input")],
        caps_at=(38.1, 177.8))
    _two_pin(sh, IND, "L101", (114.3, 127.0), {"1": "VBUS", "2": "BST_SW"})
    sh.add_component(SCHOTTKY[0], "D101", SCHOTTKY[1], at=(139.7, 127.0),
                     fields={"LCSC Part": SCHOTTKY[2]},
                     expect={"1": "K", "2": "A"})
    sh.wire_pins("D101", {"1": "+12V", "2": "BST_SW"})
    _two_pin(sh, C22U, "C108", (165.1, 127.0), {"1": "+12V", "2": "GND"})
    _two_pin(sh, C10U, "C109", (190.5, 127.0), {"1": "+12V", "2": "GND"})
    # FB divider (ledger pwr-boost-fb): R103 top, R104 bottom
    _two_pin(sh, R75K, "R103", (114.3, 152.4), {"1": "+12V", "2": "BST_FB"})
    _two_pin(sh, R4K02, "R104", (139.7, 152.4), {"1": "BST_FB", "2": "GND"})
    # OVP backup (ledger pwr-boost-ovp): D102 K on +12V, R107 into BST_FB
    sh.add_component(ZEN15[0], "D102", ZEN15[1], at=(165.1, 152.4),
                     fields={"LCSC Part": ZEN15[2]},
                     expect={"1": "K", "2": "A"})
    sh.wire_pins("D102", {"1": "+12V", "2": "BST_OVP"})
    _two_pin(sh, R1K, "R107", (190.5, 152.4), {"1": "BST_OVP", "2": "BST_FB"})

    # ------------------------------------------------ +12V_A filter (row 2)
    _two_pin(sh, BEAD, "FB101", (228.6, 127.0), {"1": "+12V", "2": "+12V_A"})
    _two_pin(sh, C10U, "C110", (254.0, 127.0), {"1": "+12V_A", "2": "GND"})

    # ------------------------------------------------ +5V_A LDO (row 3)
    # dropper R105 || R106 (ledger pwr-dropper-r105/r106), FB102, then U104
    _two_pin(sh, R100, "R105", (38.1, 215.9), {"1": "+12V", "2": "LDO5_DROP"})
    _two_pin(sh, R100, "R106", (63.5, 215.9), {"1": "+12V", "2": "LDO5_DROP"})
    _two_pin(sh, BEAD, "FB102", (88.9, 215.9),
             {"1": "LDO5_DROP", "2": "LDO5_IN"})
    # EN (3) floats: the TPS709 enables itself with EN open (SBVS186G p.4)
    # and EN must stay below 6.5 V, so it cannot be tied to LDO5_IN (9-16.7 V).
    _ic(sh, "U104", LDO5, "TPS70950DBVR", at=(139.7, 215.9),
        pins={"1": "LDO5_IN", "2": "GND", "3": "NC", "4": "NC",
              "5": "+5V_A"},
        expect={"1": "IN", "2": "GND", "3": "EN", "4": "NC",
                "5": "OUT"},
        decoupling=[_dec("C111", "1", "LDO5_IN", C1U),
                    _dec("C113", "5", "+5V_A", C10U)],
        caps_at=(114.3, 254.0))

    # ------------------------------------------------ +3V3_A LDO (row 3)
    _ic(sh, "U105", LDO33A, "XC6206P332MR-G", at=(228.6, 215.9),
        pins={"1": "GND", "2": "+3V3_A", "3": "+5V_A"},
        expect={"1": "GND", "2": "Vout", "3": "Vin"},
        decoupling=[_dec("C114", "3", "+5V_A", C1U),
                    _dec("C115", "2", "+3V3_A", C1U)],
        caps_at=(215.9, 254.0))

    # ------------------------------------------------ rails + hier pins
    y = 30.48
    for net, sym, flag in RAILS:
        sh.power_flag(net, at=(320.04, y), sym=sym, flag=flag)
        y += 12.7
    for net in LOCAL_FLAGS:
        sh.power_flag(net, at=(320.04, y), sym=None, flag=True)
        y += 12.7
    for i, (net, shape) in enumerate(HIER):
        sh.hier_pin(net, shape=shape, at=(320.04, y + 7.62 + i * 7.62))
    # bring-up test pads, one per rail (check_observability: no blind rail)
    for i, net in enumerate(TP_RAILS):
        ref = f"TP{102 + i}"
        sh.add_component("Connector:TestPoint", ref, net,
                         at=(358.14, 30.48 + i * 12.7),
                         footprint="TestPoint:TestPoint_Pad_D1.5mm")
        sh.wire_pin(ref, "1", net)
    return sh


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out_dir = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    project = argv[1] if len(argv) > 1 else None
    try:
        sh = build(project)
        path = sh.save(out_dir)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"script": "gen.power", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.power", "status": "pass",
                      "sheet": str(path),
                      "hier_pins": sorted(sh.hier_pins),
                      "decoupling": len(sh.decoupling)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
