"""glow-ctl root (only) sheet.

Fusion lab demo glow-paschen: controller for the 2 kV Paschen-curve rig
(DESIGN.md sections 3 and 4). ESP32-S3-WROOM-1 on 24 V; sets the off-board
AHV24V2KV10MAW module through a 16-bit DAC (CTRL), holds its SDN low through
SDN_HOLD and the watchdog, switches its 24 V (VPS) with the interlock relay K1
behind the arm loop and the lid switch, drives the dump relay and two gas
solenoids, and reads the module output and the anode through two on-board
200 MOhm dividers returned to VMID (1.000 V), plus a Pirani gauge, a second
gauge and a photodiode TIA, on a 6-channel simultaneous ADC.

Nets and the GPIO map follow DESIGN.md section 4.3. Parts come from
glow-ctl/lib/aiee plus KiCad stock test points and M4 pad eyelets.

Layout: a flow grid. Every part gets a cell sized from its pin extents plus
room for the stub+label on each side; parts connect by local labels only.
Pads a part's pin map does not name are wired as no-connects.

Rebuild (from the board folder):
  eval "$(pcb-flow env)"
  PYTHONPATH=$HWDE_MODULE/scripts:$HWDE_MODULE/scripts/lib $HWDE_PY kicad/gen/root.py
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
BOARD = HERE.parents[2]
LIB = BOARD / "lib" / "aiee.kicad_sym"

import schlib  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()), \
        contextlib.redirect_stderr(io.StringIO()):
    schlib.ksa.get_symbol_cache().add_library_path(str(LIB))

NAME = "glow-ctl"
G = 2.54

# ---------------------------------------------------------------- lib pins
_PINS: dict[str, list[tuple[str, float, float]]] = {}
_txt = LIB.read_text(encoding="utf-8")
for _blk in _txt.split('\n  (symbol "')[1:]:
    _n = _blk.split('"')[0]
    _PINS[_n] = [(m.group(3), float(m.group(1)), float(m.group(2)))
                 for m in re.finditer(
                     r'\(pin\s+\w+\s+\w+\s*\(at\s+([-\d.]+)\s+([-\d.]+)[^)]*\)'
                     r'.*?\(number\s+"([^"]*)"', _blk, re.S)]
_PINS["MountingHole_Pad"] = [("1", 0.0, -2.54)]
_PINS["TestPoint"] = [("1", 0.0, 0.0)]


def _snap(v):
    return round(math.ceil(v / G - 1e-6) * G, 4)


class Flow:
    """Row-wise cell allocator on the 2.54 grid."""

    def __init__(self, x0=25.4, y0=25.4, width=520.0):
        self.x0, self.y0, self.w = x0, y0, width
        self.x, self.y, self.rowh = x0, y0, 0.0

    def alloc(self, w, h):
        w, h = _snap(w), _snap(h)
        if self.x + w > self.x0 + self.w and self.x > self.x0:
            self.newrow()
        at = (self.x, self.y)
        self.x = round(self.x + w, 4)
        self.rowh = max(self.rowh, h)
        return at

    def newrow(self):
        self.x = self.x0
        self.y = round(self.y + self.rowh, 4)
        self.rowh = 0.0


class Ctl:
    def __init__(self):
        self.sh = schlib.Sheet(NAME, title="glow-paschen controller (glow-ctl)", pwr_base=100)
        self.f = Flow()
        self.n = {}

    def ref(self, p):
        self.n[p] = self.n.get(p, 0) + 1
        return f"{p}{self.n[p]}"

    def part(self, sym, ref, val, pins, lib="aiee", fp=None, nc_rest=True):
        pl = _PINS[sym]
        xs = [p[1] for p in pl]
        ys = [-p[2] for p in pl]
        xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
        vert = any(abs(p[1]) < abs(p[2]) and abs(p[2]) >= max(abs(xmin), abs(xmax))
                   for p in pl)
        mx = 25.4
        my = 20.32 if vert else 10.16
        cx, cy = self.f.alloc(xmax - xmin + 2 * mx, ymax - ymin + 2 * my)
        at = (_snap(cx + mx - xmin), _snap(cy + my - ymin))
        if ref is None:
            ref = self.ref("U")
        self.sh.add_component(f"{lib}:{sym}", ref, val, at=at, footprint=fp)
        full = dict(pins)
        if nc_rest:
            for pad, _, _ in pl:
                full.setdefault(pad, "NC")
        self.sh.wire_pins(ref, full)
        return ref

    def two(self, sym, val, n1, n2, prefix="R", ref=None):
        ref = ref or self.ref(prefix)
        return self.part(sym, ref, val, {"1": n1, "2": n2})

    def R(self, val, n1, n2):
        return self.two(RES[val], val, n1, n2, "R")

    def C(self, val, n1, n2):
        return self.two(CAP[val], val, n1, n2, "C")

    def ic(self, sym, ref, val, pins, dec):
        """IC plus decoupling caps (recorded for check_decoupling)."""
        pl = _PINS[sym]
        xs = [p[1] for p in pl]
        ys = [-p[2] for p in pl]
        mx, my = 27.94, 12.7
        cx, cy = self.f.alloc(max(xs) - min(xs) + 2 * mx,
                              max(ys) - min(ys) + 2 * my)
        at = (_snap(cx + mx - min(xs)), _snap(cy + my - min(ys)))
        full = dict(pins)
        for pad, _, _ in pl:
            full.setdefault(pad, "NC")
        decl = []
        for d in dec:
            pin, cval = d[0], d[1]
            rail = full[pin]
            gnd = d[2] if len(d) > 2 else "GND"
            role = d[3] if len(d) > 3 else None
            e = {"cap": self.ref("C"), "pin": pin, "rail": rail, "value": cval,
                 "gnd": gnd, "lib_id": "aiee:" + CAP[cval],
                 "rail_net": _netname(rail), "gnd_net": _netname(gnd)}
            if role:
                e["role"] = role
            decl.append(e)
        caps_at = None
        if decl:
            caps_at = self.f.alloc(25.4 * len(decl) + 12.7, 35.56)
            caps_at = (_snap(caps_at[0] + 12.7), _snap(caps_at[1] + 17.78))
        self.sh.place_ic_with_decoupling(
            ref, f"aiee:{sym}", val, at=at, pins=full, decoupling=decl,
            caps_at=caps_at, caps_dx=25.4)
        return ref


POWER = {"GND": "power:GND", "+3V3": "power:+3V3", "+5V": "power:+5V",
         "+24V": "power:+24V"}


def _netname(n):
    return n if n in POWER else "/" + n



RES = {
    "10k": "0603WAF1002T5E", "1k": "0603WAF1001T5E",
    "100k": "0603WAF1003T5E", "15k": "0603WAF1502T5E",
    "49.9k": "0603WAF4992T5E", "60.4k": "0603WAF6042T5E",
    "100R": "0603WAF1000T5E", "5.1k": "0603WAF5101T5E",
    "1M": "0603WAF1004T5E", "1.5k": "0603WAF1501T5E",
    "100k 0.1%": "RT0603BRD07100KL", "10k 0.1%": "RT0603BRD0710KL",
    "90k 0.1%": "RT1206BRE0790KL", "100M 3kV": "CRHV2512AF100MFKE5",
}
CAP = {
    "100nF": "CC0603KRX7R9BB104", "1uF": "CL10A105KB8NNNC",
    "1uF 50V": "CL21B105KBFNNNE", "10uF 10V": "CL10A106KP8NNNC",
    "22uF 25V": "CL21A226MAQNNNE", "10uF 50V": "CL32B106KBJNNNE",
    "47uF 50V": "RVT47UF50V67RV0029", "10nF": "CL10B103KB8NNNC",
    "220nF": "CL10B224KA8NNNC", "100pF": "CL10C101JB8NNNC",
}
TP_FP = "TestPoint:TestPoint_Pad_D1.5mm"
EYELET_FP = "MountingHole:MountingHole_4.3mm_M4_Pad"


def build() -> schlib.Sheet:
    c = Ctl()
    sh = c.sh

    def tp(net, label):
        c.part("TestPoint", c.ref("TP"), label, {"1": net}, lib="Connector",
               fp=TP_FP)

    def nfet(gate_src, drain, sym="AO3400A"):
        g = drain + "_G"
        c.R("100R", gate_src, g)
        c.R("100k", g, "GND")
        c.part(sym, c.ref("Q"), sym, {"1": g, "2": "GND", "3": drain})

    def and2(a, b, y):
        c.ic("74LVC1G08GW,125", c.ref("U"), "74LVC1G08",
             {"1": a, "2": b, "3": "GND", "4": y, "5": "+3V3"},
             [("5", "100nF")])

    # ================= 24 V input, reverse and surge protection ==========
    c.part("KF2EDGR-5.08-2P", "J1", "J_PWR 24VDC", {"1": "VIN_RAW", "2": "GND"})
    c.part("MountingHole_Pad", "J14", "J_EARTH", {"1": "GND"},
           lib="Mechanical", fp=EYELET_FP)
    c.two("2920L300_33GR", "3A PTC", "VIN_RAW", "VIN_F", "F")
    c.part("AO3401A", c.ref("Q"), "AO3401A rev-prot",
           {"1": "RP_G", "2": "+24V", "3": "VIN_F"})
    c.R("100k", "RP_G", "GND")
    c.part("BZT52C10_C173431", c.ref("D"), "BZT52C10", {"1": "+24V", "2": "RP_G"})
    c.part("SMBJ30A_C113998", c.ref("D"), "SMBJ30A", {"1": "+24V", "2": "GND"})
    c.C("47uF 50V", "+24V", "GND")
    c.C("10uF 50V", "+24V", "GND")
    c.R("100k", "+24V", "VIN_MON")
    c.R("10k", "VIN_MON", "GND")
    c.C("100nF", "VIN_MON", "GND")
    c.f.newrow()

    # ================= 5 V buck (DAC VDD, reference) =====================
    c.ic("LMR16030SDDAR", c.ref("U"), "LMR16030SDDAR",
         {"1": "BOOT5", "2": "+24V", "3": "+24V", "4": "RT5", "5": "FB5",
          "6": "SS5", "7": "GND", "8": "SW5", "9": "GND"},
         [("2", "10uF 50V", "GND", "reg_input"),
          ("2", "10uF 50V", "GND", "reg_input"),
          ("2", "100nF", "GND", "reg_input")])
    c.C("100nF", "BOOT5", "SW5")
    c.R("49.9k", "RT5", "GND")
    c.C("10nF", "SS5", "GND")
    c.R("60.4k", "+5V", "FB5")
    c.R("10k", "FB5", "GND")
    c.two("SWPA8040S220MT", "22uH", "SW5", "+5V", "L")
    c.part("SS36_C35490", c.ref("D"), "SS36", {"1": "SW5", "2": "GND"})
    c.C("22uF 25V", "+5V", "GND")
    c.C("22uF 25V", "+5V", "GND")
    c.C("10uF 50V", "+5V", "GND")
    c.f.newrow()

    # ================= 3.3 V LDO =================
    c.ic("LDL1117S33R", c.ref("U"), "LDL1117S33R",
         {"1": "GND", "2": "+3V3", "3": "+5V", "4": "+3V3"},
         [("3", "1uF"), ("2", "10uF 10V")])
    c.R("1k", "+3V3", "PWR_LED")
    c.part("17-21SUYC_TR8", c.ref("D"), "PWR", {"1": "PWR_LED", "2": "GND"})
    c.f.newrow()

    # ================= USB =================
    c.part("TYPE-C-31-M-12", "J2", "J_USB",
           {"A1B12": "GND", "B1A12": "GND", "A4B9": "VBUS", "B4A9": "VBUS",
            "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP",
            "A7": "USB_DN", "B7": "USB_DN", "1": "GND", "2": "GND",
            "3": "GND", "4": "GND"})
    c.R("5.1k", "CC1", "GND")
    c.R("5.1k", "CC2", "GND")
    c.part("USBLC6-2SC6_C2827654", c.ref("U"), "USBLC6-2SC6",
           {"1": "USB_DN", "2": "GND", "3": "USB_DP", "4": "USB_DP",
            "5": "VBUS", "6": "USB_DN"})
    c.f.newrow()

    # ================= ESP32-S3 (pin map: DESIGN.md 4.3) =================
    spare = {"28": "IO35", "29": "IO36", "30": "IO37", "33": "IO40",
             "34": "IO41", "35": "IO42", "24": "IO47", "25": "IO48"}
    esp = {"1": "GND", "40": "GND", "41": "GND", "2": "+3V3", "3": "ESP_EN",
           "39": "VIN_MON", "38": "VPS_MON", "4": "LOOP_OK", "5": "DUMP_EN",
           "6": "ARM_EN", "7": "SDN_HOLD", "12": "WDOG_KICK", "17": "WDOG_OK",
           "18": "ADC_CS", "19": "MOSI", "20": "SCLK", "21": "MISO",
           "22": "ADC_DRDY", "8": "ADC_SYNC_RST", "9": "DAC_CS",
           "10": "SOL1_EN", "11": "SOL2_EN", "23": "BUZZER",
           "31": "LED_ARMED", "32": "LED_FAULT", "13": "USB_DN",
           "14": "USB_DP", "27": "BOOT"}
    esp.update(spare)
    c.ic("ESP32-S3-WROOM-1", c.ref("U"), "ESP32-S3-WROOM-1-N8", esp,
         [("2", "10uF 10V"), ("2", "100nF")])
    c.R("10k", "+3V3", "ESP_EN")
    c.C("1uF", "ESP_EN", "GND")
    c.part("TS-1187A-B-A-B", c.ref("SW"), "EN", {"1": "ESP_EN", "4": "GND"})
    c.R("10k", "+3V3", "BOOT")
    c.part("TS-1187A-B-A-B", c.ref("SW"), "BOOT", {"1": "BOOT", "4": "GND"})
    # safe power-up levels while the ESP pins float
    c.R("10k", "+3V3", "SDN_HOLD")
    for n in ("ARM_EN", "DUMP_EN", "SOL1_EN", "SOL2_EN", "WDOG_KICK"):
        c.R("100k", n, "GND")
    c.R("10k", "+3V3", "ADC_CS")
    c.R("10k", "+3V3", "DAC_CS")
    c.R("10k", "+3V3", "ADC_SYNC_RST")
    c.R("1k", "LED_ARMED", "LED_ARMED_A")
    c.part("0805G", c.ref("D"), "ARMED grn", {"1": "LED_ARMED_A", "2": "GND"})
    c.R("1k", "LED_FAULT", "LED_FAULT_A")
    c.part("FC-2012HRK-620D", c.ref("D"), "FAULT red",
           {"2": "LED_FAULT_A", "1": "GND"})
    for net in spare.values():
        tp(net, net)
    tp("GND", "GND")
    c.f.newrow()

    # ================= watchdog (100 ms retriggerable) =================
    c.ic("74LVC1G123DP,125", c.ref("U"), "74LVC1G123",
         {"1": "GND", "2": "WDOG_KICK", "3": "+3V3", "4": "GND",
          "5": "WDOG_OK", "6": "WDOG_CX", "7": "WDOG_RC", "8": "+3V3"},
         [("8", "100nF")])
    c.R("100k", "+3V3", "WDOG_RC")
    c.C("1uF 50V", "WDOG_CX", "WDOG_RC")
    c.R("100k", "WDOG_OK", "GND")
    # inverter: WDOG_N high while the watchdog is timed out
    c.R("10k", "+3V3", "WDOG_N")
    c.part("2N7002", c.ref("Q"), "2N7002", {"1": "WDOG_OK", "2": "GND", "3": "WDOG_N"})
    for en, y in (("ARM_EN", "ARM_G0"), ("DUMP_EN", "DUMP_G0"),
                  ("SOL1_EN", "SOL1_G0"), ("SOL2_EN", "SOL2_G0")):
        and2(en, "WDOG_OK", y)
    c.f.newrow()

    # ================= module link J_HVM: SDN hold-off, CTRL DAC =========
    c.part("KF2EDGR-5.08-5P", "J3", "J_HVM",
           {"1": "VPS", "2": "GND", "3": "SDN", "4": "CTRL", "5": "HVM_5VR"})
    tp("HVM_5VR", "5VR")
    c.part("2N7002", c.ref("Q"), "2N7002 SDN_HOLD",
           {"1": "SDN_HOLD", "2": "GND", "3": "SDN"})
    c.part("2N7002", c.ref("Q"), "2N7002 WDOG",
           {"1": "WDOG_N", "2": "GND", "3": "SDN"})
    c.ic("DAC80501ZDGSR", c.ref("U"), "DAC80501ZDGSR",
         {"1": "+5V", "2": "DAC_OUT", "4": "GND", "5": "GND", "6": "SCLK",
          "7": "DAC_CS", "8": "MOSI", "10": "DAC_REF"},
         [("1", "10uF 10V"), ("1", "100nF")])
    c.C("220nF", "DAC_REF", "GND")
    c.R("1k", "DAC_OUT", "CTRL")
    c.R("100k", "CTRL", "GND")
    c.part("BAT54S,215", c.ref("D"), "BAT54S", {"1": "GND", "2": "+5V", "3": "CTRL"})
    # 1M / 100k (11:1, firmware VMON_RATIO): with +3V3 off and VPS up, the
    # ESP pin's clamp takes about 24 uA, under check_backfeed's 50 uA line.
    c.R("1M", "VPS", "VPS_MON")
    c.R("100k", "VPS_MON", "GND")
    c.C("100nF", "VPS_MON", "GND")
    c.part("B2B-XH-A", "J7", "J_LAMP", {"1": "VPS", "2": "GND"})
    c.f.newrow()

    # ================= interlock: arm loop, K1, lid switch ==============
    c.two("SMD1210P020TF_C492014", "0.2A PTC", "+24V", "LOOP_OUT", "F")
    c.part("B2B-XH-A", "J4", "J_LOOP", {"1": "LOOP_OUT", "2": "LOOP_RET"})
    c.part("HF32F_024-HS3", "K1", "HF32F/024-HS3",
           {"1": "LOOP_RET", "2": "K1_LS", "3": "+24V", "4": "LIDB_OUT"})
    c.part("1N4148W_C81598", c.ref("D"), "1N4148W", {"1": "LOOP_RET", "2": "K1_LS"})
    nfet("ARM_G0", "K1_LS")
    c.part("KF2EDGR-5.08-2P", "J5", "J_LIDB", {"1": "LIDB_OUT", "2": "VPS"})
    c.R("100k", "LOOP_RET", "LOOP_DIV")
    c.R("15k", "LOOP_DIV", "GND")
    c.C("100nF", "LOOP_DIV", "GND")
    c.ic("74LVC1G17GW", c.ref("U"), "74LVC1G17",
         {"2": "LOOP_DIV", "3": "GND", "4": "LOOP_OK", "5": "+3V3"},
         [("5", "100nF")])
    c.f.newrow()

    # ================= dump relay, solenoids, buzzer =================
    c.part("B2B-XH-A", "J6", "J_DUMP", {"1": "VPS", "2": "DUMP_LS"})
    c.part("1N4148W_C81598", c.ref("D"), "1N4148W", {"1": "VPS", "2": "DUMP_LS"})
    nfet("DUMP_G0", "DUMP_LS")
    for k in ("1", "2"):
        c.two("1812L110_33GR", "1.1A PTC", "+24V", f"SOL{k}_P", "F")
        c.part("SS16", c.ref("D"), "SS16", {"1": f"SOL{k}_P", "2": f"SOL{k}_LS"})
        nfet(f"SOL{k}_G0", f"SOL{k}_LS")
    c.part("KF2EDGR-5.08-4P", "J8", "J_SOL",
           {"1": "SOL1_P", "2": "SOL1_LS", "3": "SOL2_P", "4": "SOL2_LS"})
    c.part("MLT-8530", c.ref("BZ"), "MLT-8530", {"1": "+3V3", "2": "BUZ_LS"})
    c.part("1N4148W_C81598", c.ref("D"), "1N4148W", {"1": "+3V3", "2": "BUZ_LS"})
    nfet("BUZZER", "BUZ_LS")
    c.f.newrow()

    # ================= HV dividers (HV area) and VMID =================
    c.ic("REF3020AIDBZR", c.ref("U"), "REF3020 2.048V",
         {"1": "+5V", "2": "VREF2", "3": "GND"}, [("1", "100nF")])
    c.C("100nF", "VREF2", "GND")
    c.R("10k 0.1%", "VREF2", "VMID_DIV")
    c.R("10k 0.1%", "VMID_DIV", "GND")
    for tag, jref, jval, ch in (("HVO", "J12", "J_HV_OUT", "0"),
                                ("HVA", "J13", "J_HV_AN", "1")):
        top = "HV_OUT" if tag == "HVO" else "HV_AN"
        c.part("MountingHole_Pad", jref, jval, {"1": top},
               lib="Mechanical", fp=EYELET_FP)
        c.R("100M 3kV", top, f"{tag}_M")
        c.R("100M 3kV", f"{tag}_M", f"{tag}_B")
        c.R("100k 0.1%", f"{tag}_B", "VMID")
        c.R("1k", f"{tag}_B", f"{tag}_C")
        c.part("BAV99,215", c.ref("D"), "BAV99", {"1": "GND", "2": "+3V3",
                                                  "3": f"{tag}_C"})
        # Kelvin: this 1.5k's VMID end lands at the bottom resistor's pad
        c.R("1.5k", "VMID", f"CH{ch}N")
        c.C("100nF", f"CH{ch}N", "GND")
        c.R("1.5k", f"{tag}_BUF", f"CH{ch}P")
        c.C("100nF", f"CH{ch}P", "GND")
        c.f.newrow()
    c.ic("OPA2333AIDR", c.ref("U"), "OPA2333 HV buffers",
         {"1": "HVO_BUF", "2": "HVO_BUF", "3": "HVO_C", "4": "GND",
          "5": "HVA_C", "6": "HVA_BUF", "7": "HVA_BUF", "8": "+3V3"},
         [("8", "100nF")])
    c.f.newrow()

    # ================= gauges, photodiode =================
    c.two("SMD1210P020TF_C492014", "0.2A PTC", "+24V", "G1_PWR", "F")
    c.two("SMD1812P050TF_30", "0.5A PTC", "+24V", "G2_PWR", "F")
    for g, j, jv, ch in (("1", "J9", "J_GAUGE", "2"), ("2", "J10", "J_GAUGE2", "4")):
        c.part("KF2EDGR-5.08-5P", j, jv,
               {"1": f"G{g}_PWR", "2": "GND", "3": f"G{g}_SIG", "4": "GND",
                "5": "GND"})
        c.R("90k 0.1%", f"G{g}_SIG", f"G{g}_DIV")
        c.R("10k 0.1%", f"G{g}_DIV", "GND")
        c.R("1.5k", f"G{g}_BUF", f"CH{ch}P")
        c.C("100nF", f"CH{ch}P", "GND")
    c.ic("OPA2333AIDR", c.ref("U"), "OPA2333 VMID + G1",
         {"1": "VMID", "2": "VMID", "3": "VMID_DIV", "4": "GND",
          "5": "G1_DIV", "6": "G1_BUF", "7": "G1_BUF", "8": "+3V3"},
         [("8", "100nF")])
    c.f.newrow()
    c.part("B3B-XH-A", "J11", "J_PD", {"1": "GND", "2": "PD_K", "3": "GND"})
    c.R("1M", "PD_K", "PD_OUT")
    c.C("100pF", "PD_K", "PD_OUT")
    c.R("1.5k", "PD_OUT", "CH3P")
    c.C("100nF", "CH3P", "GND")
    c.ic("OPA2333AIDR", c.ref("U"), "OPA2333 G2 + TIA",
         {"1": "G2_BUF", "2": "G2_BUF", "3": "G2_DIV", "4": "GND",
          "5": "GND", "6": "PD_K", "7": "PD_OUT", "8": "+3V3"},
         [("8", "100nF")])
    c.f.newrow()

    # ================= precision ADC =================
    c.ic("OT2JI-111-8.192M", c.ref("Y"), "8.192MHz",
         {"1": "+3V3", "2": "GND", "3": "ADC_CLK", "4": "+3V3"},
         [("4", "100nF")])
    c.ic("ADS131M06IPBSR", c.ref("U"), "ADS131M06",
         {"1": "CH2P", "2": "GND", "3": "GND", "4": "CH3P", "5": "CH4P",
          "6": "GND", "7": "GND", "8": "CH5P", "13": "GND", "14": "ADC_REFIN",
          "15": "+3V3", "16": "ADC_SYNC_RST", "17": "ADC_CS", "18": "ADC_DRDY",
          "19": "SCLK", "20": "MISO", "21": "MOSI", "23": "ADC_CLK",
          "24": "ADC_CAP", "25": "GND", "26": "+3V3", "27": "GND", "28": "GND",
          "29": "CH0P", "30": "CH0N", "31": "CH1N", "32": "CH1P"},
         [("15", "1uF"), ("15", "100nF"), ("26", "1uF"), ("26", "100nF")])
    c.C("100nF", "ADC_REFIN", "GND")
    c.C("220nF", "ADC_CAP", "GND")
    tp("CH5P", "CH5")
    tp("VMID", "VMID")
    c.f.newrow()

    # ================= late additions (appended so no ref shifts) =========
    # ESD clamp on the interlock loop return: J_LOOP's cable runs out of the
    # enclosure to the control box with the key switch and E-stop.
    c.part("SMBJ30A_C113998", c.ref("D"), "SMBJ30A", {"1": "LOOP_RET", "2": "GND"})
    c.f.newrow()

    # ================= rail flags =================
    y = c.f.y + 12.7
    x = 25.4
    for net in ("GND", "+3V3", "+5V", "+24V"):
        sh.power_flag(net, at=(x, y), sym=POWER[net], flag=True)
        x += 25.4
    for net in ("VBUS", "VIN_RAW", "VPS"):
        sh.power_flag(net, at=(x, y), sym=None, flag=True)
        x += 25.4
    return sh


def main(argv=None) -> int:
    out_dir = Path(argv[0]) if argv else HERE.parents[1]
    try:
        sh = build()
        sch = sh.save(out_dir)
        sh.emit_decoupling(out_dir / "decoupling.json")
    except Exception as exc:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print(json.dumps({"script": "gen.root", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.root", "status": "pass",
                      "root": str(sch),
                      "decoupling_associations": len(sh.decoupling)},
                     indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
