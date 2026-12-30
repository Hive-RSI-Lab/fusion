"""controller root (only) sheet.

Fusor controller: ESP32-S3-WROOM-1 on a 24 V DC input, isolated field side
(GND_F) for the HV supply link J_HV, 24 V interlock loop (K1) with E-STOP 2
pair, HV_ENABLE switched on both sides of the inverter's opto LED, gauge
inputs, pulse inputs, valve drive, 24 V pump-relay coil drive, HV_WARN buzzer
and hardware HV-ON beacon with a 30 s hold. No net on this board is above 30 V. Nets and pin numbers follow controller/README.md and
fusor/INTERFACES.md (GPIO map). Parts come from controller/lib/aiee.

Layout: a flow grid. Every part gets a cell sized from its pin extents plus
room for the stub+label on each side; parts connect by local labels only.
Pads a part's pin map does not name are wired as no-connects.

Rebuild:
  eval "$(~/modules/pcb-flow/bin/pcb-flow env)"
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

NAME = "controller"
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
        self.sh = schlib.Sheet(NAME, title="fusor controller", pwr_base=100)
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


POWER = {"GND": "power:GND", "+3V3": "power:+3V3", "+12V": "power:+12V",
         "+24V": "power:+24V"}


def _netname(n):
    return n if n in POWER else "/" + n


RES = {
    "10k": "0603WAF1002T5E", "1k": "0603WAF1001T5E",
    "100k": "0603WAF1003T5E", "20k": "0603WAF2002T5E",
    "15k": "0603WAF1502T5E", "150k": "0603WAF1503T5E",
    "49.9k": "0603WAF4992T5E", "33.2k": "0603WAF3322T5E",
    "100R": "0603WAF1000T5E", "5.1k": "0603WAF5101T5E",
    "3.09k": "0603WAF3091T5E", "1M": "0603WAF1004T5E",
    "4.7k 1206": "1206W4F4701T5E", "1k 1206": "1206W4F1001T5E",
    "56k 0.1%": "RT0603BRE0756KL", "24k 0.1%": "RT0603BRD0724KL",
    "82k": "0603WAF8202T5E",
    "1.5M": "0603WAF1504T5E", "1.5k": "0603WAF1501T5E",
    "68k": "0603WAF6802T5E", "18.7k 0.1%": "ARG03BTC1872",
}
CAP = {
    "100nF": "CC0603KRX7R9BB104", "1uF": "CL10A105KB8NNNC",
    "1uF 50V": "CL21B105KBFNNNE", "10uF 10V": "CL10A106KP8NNNC",
    "22uF 25V": "CL21A226MAQNNNE", "10uF 50V": "CL32B106KBJNNNE",
    "4.7uF 50V": "1206B475K500NT", "47uF 50V": "RVT47UF50V67RV0029",
    "10nF": "CL10B103KB8NNNC", "1nF": "CL10B102KB8NNNC",
    "22uF 35V": "GMK325BJ226MM-P", "47uF 10V": "CL31A476MPHNNNE",
}


def build() -> schlib.Sheet:
    c = Ctl()
    sh = c.sh

    # ================= power input =================
    c.part("KF2EDGR-5.08-2P", "J1", "J_24V 24VDC IN", {"1": "VIN_RAW", "2": "GND"})
    c.part("MountingHole_Pad", "H1", "PE", {"1": "GND"}, lib="Mechanical",
           fp="MountingHole:MountingHole_3.2mm_M3_Pad")
    c.two("2920L300_33GR", "3A PTC", "VIN_RAW", "VIN_F", "F")
    c.part("SS54_C16103", c.ref("D"), "SS54", {"1": "VIN_F", "2": "+24V"})
    c.part("SMBJ30A_C113998", c.ref("D"), "SMBJ30A", {"1": "+24V", "2": "GND"})
    c.C("47uF 50V", "+24V", "GND")
    c.C("10uF 50V", "+24V", "GND")
    c.f.newrow()

    # ================= 12 V buck =================
    c.ic("LMR16030SDDAR", "U2", "LMR16030SDDAR",
         {"1": "BOOT12", "2": "+24V", "3": "+24V", "4": "RT12", "5": "FB12",
          "6": "SS12", "7": "GND", "8": "SW12", "9": "GND"},
         [("2", "10uF 50V", "GND", "reg_input"),
          ("2", "10uF 50V", "GND", "reg_input"),
          ("2", "100nF", "GND", "reg_input")])
    c.C("100nF", "BOOT12", "SW12")
    c.R("49.9k", "RT12", "GND")
    c.C("10nF", "SS12", "GND")
    c.R("150k", "+12V", "FB12")
    c.R("10k", "FB12", "GND")
    c.two("SWPA8040S220MT", "22uH", "SW12", "+12V", "L")
    c.part("SS36_C35490", c.ref("D"), "SS36", {"1": "SW12", "2": "GND"})
    c.C("22uF 35V", "+12V", "GND")   # rev 2.1: 1210 35 V (0805 25 V kept ~21 %)
    c.C("22uF 35V", "+12V", "GND")
    c.C("10uF 50V", "+12V", "GND")
    c.f.newrow()

    # ================= 3.3 V buck =================
    c.ic("LMR16006XDDCR", "U3", "LMR16006XDDCR",
         {"1": "CB3", "2": "GND", "3": "FB3", "4": "+24V", "5": "+24V",
          "6": "SW3"},
         [("5", "4.7uF 50V", "GND", "reg_input"),
          ("5", "100nF", "GND", "reg_input")])
    c.C("100nF", "CB3", "SW3")
    c.R("33.2k", "+3V3", "FB3")
    c.R("10k", "FB3", "GND")
    c.two("SWPA4030S220MT", "22uH", "SW3", "+3V3", "L")
    c.part("SS16", c.ref("D"), "SS16", {"1": "SW3", "2": "GND"})
    c.C("22uF 25V", "+3V3", "GND")
    c.C("22uF 25V", "+3V3", "GND")
    c.f.newrow()

    # ================= field LDO =================
    c.part("UMW78L05", "U4", "78L05", {"1": "+5V_F", "2": "GND_F", "3": "+12V_F"})
    c.C("1uF 50V", "+12V_F", "GND_F")
    c.C("1uF", "+5V_F", "GND_F")
    c.C("100nF", "+5V_F", "GND_F")
    c.f.newrow()

    # ================= USB =================
    c.part("TYPE-C-31-M-12", "J2", "USB-C",
           {"A1B12": "GND", "B1A12": "GND", "A4B9": "VBUS", "B4A9": "VBUS",
            "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP",
            "A7": "USB_DN", "B7": "USB_DN", "1": "GND", "2": "GND",
            "3": "GND", "4": "GND"})
    c.R("5.1k", "CC1", "GND")
    c.R("5.1k", "CC2", "GND")
    c.part("USBLC6-2SC6_C2827654", "U5", "USBLC6-2SC6",
           {"1": "USB_DN", "2": "GND", "3": "USB_DP", "4": "USB_DP",
            "5": "VBUS", "6": "USB_DN"})
    c.f.newrow()

    # ================= ESP32-S3 =================
    c.ic("ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N8R2",
         {"1": "GND", "40": "GND", "41": "GND", "2": "+3V3", "3": "ESP_EN",
          "4": "VAC_P1", "5": "VAC_P2", "6": "LOOP_SENSE", "7": "HV_EN_REQ",
          "8": "HV_SET_L", "9": "I_LIM_L", "10": "VALVE_PWM", "11": "PUMP_ON",
          "12": "NEU_PULSE", "13": "USB_DN", "14": "USB_DP", "17": "GM_PULSE",
          "21": "EN_READBACK", "22": "K1_PERMIT", "23": "K1_RB",
          "18": "FAULT_L", "19": "WDOG_KICK", "20": "HV_WARN", "27": "BOOT",
          "38": "I_MON_ADC", "39": "HV_MON_ADC"},
         [("2", "10uF 10V"), ("2", "100nF")])
    c.R("10k", "+3V3", "ESP_EN")
    c.C("1uF", "ESP_EN", "GND")
    c.part("TS-1187A-B-A-B", c.ref("SW"), "EN", {"1": "ESP_EN", "4": "GND"})
    c.R("10k", "+3V3", "BOOT")
    c.part("TS-1187A-B-A-B", c.ref("SW"), "BOOT", {"1": "BOOT", "4": "GND"})
    for n in ("HV_EN_REQ", "HV_WARN", "HV_SET_L", "I_LIM_L", "VALVE_PWM",
              "PUMP_ON"):
        c.R("10k", n, "GND")
    c.R("100k", "WDOG_KICK", "GND")
    c.R("10k", "+3V3", "FAULT_L")
    c.R("1k", "+3V3", "FLT_LED")
    c.part("17-21SUYC_TR8", c.ref("D"), "FAULT yel", {"1": "FLT_LED", "2": "FAULT_L"})
    c.R("1k", "+3V3", "PWR_LED")
    c.part("0805G", c.ref("D"), "3V3 grn", {"1": "PWR_LED", "2": "GND"})
    c.f.newrow()

    # ================= HV_MON / I_MON chains =================
    for x, ref, jpin in (("HV", "U6", "3"), ("I", "U7", "5")):
        c.R("10k", f"{x}_MON_F", f"{x}_DIV")
        c.R("20k", f"{x}_DIV", "GND_F")
        c.C("10nF", f"{x}_DIV", "GND_F")
        c.ic("AMC1311BDWVR", ref, "AMC1311BDWVR",
             {"1": "+5V_F", "2": f"{x}_DIV", "3": "GND_F", "4": "GND_F",
              "5": "GND", "6": f"{x}_VN", "7": f"{x}_VP", "8": "+3V3"},
             [("1", "100nF", "GND_F"), ("1", "1uF", "GND_F"),
              ("8", "100nF"), ("8", "1uF")])
        c.R("10k", f"{x}_VN", f"{x}_INM")
        c.R("15k", f"{x}_INM", f"{x}_MON_L")
        c.R("10k", f"{x}_VP", f"{x}_INP")
        c.R("15k", f"{x}_INP", "GND")
        c.R("1k", f"{x}_MON_L", f"{x}_MON_ADC")
        c.C("10nF", f"{x}_MON_ADC", "GND")
        c.f.newrow()
    c.ic("TLV9062IDR", "U8", "TLV9062IDR",
         {"1": "HV_MON_L", "2": "HV_INM", "3": "HV_INP", "4": "GND",
          "5": "I_INP", "6": "I_INM", "7": "I_MON_L", "8": "+3V3"},
         [("8", "100nF")])
    c.f.newrow()

    # ================= isolator + J_HV =================
    c.ic("ISO7742FDWR", "U9", "ISO7742FDWR",
         {"1": "+3V3", "2": "GND", "3": "HV_SET_L", "4": "I_LIM_L",
          "5": "FAULT_L", "6": "EN_READBACK", "7": "+3V3", "8": "GND", "9": "GND_F",
          "10": "+5V_F", "11": "EN_RB_F", "12": "FAULT_N_F0", "13": "I_LIM_F0",
          "14": "HV_SET_F0", "15": "GND_F", "16": "+5V_F"},
         [("1", "100nF"), ("16", "100nF", "GND_F")])
    c.R("10k", "+5V_F", "FAULT_N_F")
    c.R("100R", "HV_SET_F0", "HV_SET_F")
    c.R("100R", "I_LIM_F0", "I_LIM_F")
    jhv = {"1": "GND_F", "2": "+12V_F", "3": "HV_MON_F", "4": "GND_F",
           "5": "I_MON_F", "6": "GND_F", "7": "HV_SET_F", "8": "I_LIM_F",
           "9": "FAULT_N_F", "10": "GND_F", "11": "EN_LED_A",
           "12": "EN_LED_K"}
    for p in range(13, 21):
        jhv[str(p)] = "GND_F"
    c.part("DC3-2.54-20PAS", "J3", "J_HV", jhv)
    c.f.newrow()

    # ================= interlock loop, K1, HV_ENABLE =================
    c.two("SMD1812P110TF_33", "1.1A PTC", "+24V", "LOOP_OUT", "F")
    # rev 2.1: pin 2 is a GND spacer between LOOP_OUT and the return pins
    c.part("KF2EDGR-5.08-5P", "J4", "J_LOOP",
           {"1": "LOOP_OUT", "2": "GND", "3": "LOOP_MID", "4": "LOOP_MID",
            "5": "LOOP_IN"})
    c.part("SMBJ33CA-C78420", c.ref("D"), "SMBJ33CA", {"1": "LOOP_IN", "2": "GND"})
    c.part("KF2EDGR-5.08-2P", "J5", "J_DUMP", {"1": "LOOP_IN", "2": "GND"})
    c.part("HFD2024M", "K1", "HFD2/024-M",
           {"1": "LOOP_IN", "16": "K1_RET", "4": "LOOP_IN", "8": "K1_EN",
            "13": "LOOP_IN", "9": "CONT_OUT"})
    f_pump = c.ref("F")   # F3: rev 1 contactor feed, now the pump coil PTC
    c.part("KF2EDGR-5.08-2P", "J6", "J_CONT", {"1": "CONT_OUT", "2": "GND"})
    c.part("SMBJ33CA-C78420", c.ref("D"), "SMBJ33CA", {"1": "CONT_OUT", "2": "GND"})
    # loop sense
    c.part("1N4148W_C81598", c.ref("D"), "1N4148W", {"1": "LS_D", "2": "LOOP_IN"})
    c.R("4.7k 1206", "LS_D", "LS_R")
    c.part("0805G", c.ref("D"), "LOOP OK grn", {"1": "LS_R", "2": "LS_OA"})
    c.part("EL817S1C", "U11", "EL817S", {"1": "LS_OA", "2": "GND",
                                          "3": "LOOP_SENSE", "4": "+3V3"})
    c.R("10k", "LOOP_SENSE", "GND")
    c.f.newrow()
    # HV_ENABLE: K1 contact (loop) AND logic gate -> opto -> field FET
    c.part("1N4148W_C81598", c.ref("D"), "1N4148W", {"1": "EN_D", "2": "K1_EN"})
    c.R("4.7k 1206", "EN_D", "EN_R")
    c.part("FC-2012HRK-620D", c.ref("D"), "HV EN red", {"2": "EN_R", "1": "OPTO_A"})
    c.part("TLP385", "U10", "TLP385", {"1": "OPTO_A", "2": "OPTO_K",
                                       "3": "EN_GATE_F", "4": "+12V_F"})
    c.part("2N7002", c.ref("Q"), "2N7002", {"1": "HV_GATE_G", "2": "GND",
                                            "3": "OPTO_K"})
    c.R("100R", "HV_GATE", "HV_GATE_G")
    c.R("100k", "HV_GATE_G", "GND")
    c.R("1k 1206", "EN_HS", "EN_LED_A")
    c.part("2N7002", c.ref("Q"), "2N7002", {"1": "EN_GATE_F", "2": "GND_F",
                                            "3": "EN_LED_K"})
    c.R("10k", "EN_GATE_F", "GND_F")
    c.f.newrow()

    # ================= watchdog + AND =================
    c.ic("74LVC1G123DP,125", "U12", "74LVC1G123",
         {"1": "GND", "2": "WDOG_KICK", "3": "+3V3", "4": "GND",
          "5": "WDOG_Q", "6": "WD_CX", "7": "WD_RCX", "8": "+3V3"},
         [("8", "100nF")])
    c.R("100k", "+3V3", "WD_RCX")
    c.two(CAP["1uF 50V"], "1uF", "WD_CX", "WD_RCX", "C")
    c.ic("74LVC1G08GW,125", "U13", "74LVC1G08",
         {"1": "WDOG_Q", "2": "HV_EN_REQ", "3": "GND", "4": "HV_GATE",
          "5": "+3V3"}, [("5", "100nF")])
    c.f.newrow()

    # ================= beacon =================
    c.R("100k", "K1_EN", "K1_EN_DIV")
    c.R("15k", "K1_EN_DIV", "GND")
    c.ic("74LVC1G08GW,125", "U14", "74LVC1G08",
         {"1": "K1_EN_DIV", "2": "HV_GATE", "3": "GND", "4": "HV_ACTIVE",
          "5": "+3V3"}, [("5", "100nF")])
    c.ic("74LVC1G32GW,125", "U15", "74LVC1G32",
         {"1": "HV_ON_CMP", "2": "HV_ACTIVE", "3": "GND", "4": "BEACON_DRV",
          "5": "+3V3"}, [("5", "100nF")])
    c.ic("TLV7031DBVR", "U16", "TLV7031",
         {"1": "HV_ON_CMP", "2": "GND", "3": "CMP_INP", "4": "CMP_REF",
          "5": "+3V3"}, [("5", "100nF")])
    c.R("10k", "HV_MON_L", "CMP_INP")
    c.R("1M", "HV_ON_CMP", "CMP_INP")
    c.R("100k", "+3V3", "CMP_REF")
    c.R("3.09k", "CMP_REF", "GND")
    c.C("100nF", "CMP_REF", "GND")
    c.R("100R", "BEACON_OR", "BEACON_G")
    c.R("10k", "BEACON_G", "GND")
    c.part("AO3422", c.ref("Q"), "AO3422", {"1": "BEACON_G", "2": "GND",
                                              "3": "BEACON_LS"})
    c.two("SMD1812P050TF_30", "0.5A PTC", "+24V", "+24V_AUX", "F")
    c.part("KF2EDGR-5.08-2P", "J12", "J_BEACON", {"1": "+24V_AUX", "2": "BEACON_LS"})
    c.part("SS34_C8678", c.ref("D"), "SS34", {"1": "+24V_AUX", "2": "BEACON_LS"})
    c.f.newrow()

    # ================= HV_WARN buzzer =================
    c.R("100R", "HV_WARN", "WARN_G")
    c.R("100k", "WARN_G", "GND")
    c.part("AO3422", c.ref("Q"), "AO3422", {"1": "WARN_G", "2": "GND",
                                              "3": "WARN_LS"})
    c.part("KF2EDGR-5.08-2P", "J13", "J_WARN", {"1": "+24V_AUX", "2": "WARN_LS"})
    c.part("1N4148W_C81598", c.ref("D"), "1N4148W", {"1": "+24V_AUX", "2": "WARN_LS"})
    c.f.newrow()

    # ================= gauges =================
    for k, jref in ((1, "J7"), (2, "J8")):
        c.two("SMD1210P020TF_C492014", "0.2A PTC", "+24V", f"P{k}_PWR", "F")
        c.part("KF2EDGR-5.08-3P", jref, f"J_P{k}",
               {"1": f"P{k}_PWR", "2": "GND", "3": f"P{k}_SIG"})
        c.R("49.9k", f"P{k}_PWR", f"P{k}_SIG")   # rev 2.1: open wire >= 3.05 V at 21.6 V
        c.R("56k 0.1%", f"P{k}_SIG", f"P{k}_MID")
        c.R("18.7k 0.1%", f"P{k}_MID", "GND")   # rev 2.1: 10 V -> 2.50 V
        c.R("10k", f"P{k}_MID", f"VAC_P{k}")
        c.part("BAT54S,215", c.ref("D"), "BAT54S",
               {"1": "GND", "2": "+3V3", "3": f"VAC_P{k}"})
        c.C("100nF", f"VAC_P{k}", "GND")
        c.f.newrow()

    # ================= pulse inputs =================
    c.two("SMD1210P020TF_C492014", "0.2A PTC", "+12V", "NEU_PWR", "F")
    c.part("KF2EDGR-5.08-4P", "J9", "J_NEU",
           {"1": "NEU_PWR", "2": "GND", "3": "NEU_IN", "4": "GM_IN"})
    for s, out, ref in (("NEU", "NEU_PULSE", "U17"), ("GM", "GM_PULSE", "U18")):
        c.R("1k", f"{s}_IN", f"{s}_CL")
        c.part("BAT54S,215", c.ref("D"), "BAT54S",
               {"1": "GND", "2": "+3V3", "3": f"{s}_CL"})
        c.R("100k", f"{s}_CL", "GND")
        c.ic("74LVC1G17GW", ref, "74LVC1G17",
             {"2": f"{s}_CL", "3": "GND", "4": out, "5": "+3V3"},
             [("5", "100nF")])
        c.R("100k", out, "GND")
    c.f.newrow()

    # ================= valve =================
    c.part("KF2EDGR-5.08-2P", "J10", "J_VALVE", {"1": "VALVE_PWR", "2": "VALVE_LS"})
    c.part("AO3422", c.ref("Q"), "AO3422", {"1": "VALVE_G", "2": "GND",
                                              "3": "VALVE_LS"})
    c.R("100R", "VALVE_PWM", "VALVE_G")
    c.R("100k", "VALVE_G", "GND")
    c.part("SS34_C8678", c.ref("D"), "SS34", {"1": "VALVE_PWR", "2": "VALVE_LS"})
    c.f.newrow()

    # ================= pump relay coil (the relay is off-board) =================
    c.part("AO3422", c.ref("Q"), "AO3422", {"1": "PUMP_G", "2": "GND",
                                              "3": "PUMP_LS"})
    c.R("100R", "PUMP_ON", "PUMP_G")
    c.R("10k", "PUMP_G", "GND")
    c.two("SMD1812P050TF_30", "0.5A PTC", "+24V", "PUMP_PWR", ref=f_pump)
    c.part("SS34_C8678", c.ref("D"), "SS34", {"1": "PUMP_PWR", "2": "PUMP_LS"})
    c.part("KF2EDGR-5.08-2P", "J11", "J_PUMP", {"1": "PUMP_PWR", "2": "PUMP_LS"})
    c.f.newrow()

    # New in rev 2, at the end so the rev 1 reference numbers do not move.
    # ================= HV_ENABLE high side =================
    # K1 contact -> own diode and resistor -> U19 LED -> GND. No logic in it.
    c.part("1N4148W_C81598", c.ref("D"), "1N4148W", {"1": "HS_D", "2": "K1_EN"})
    c.R("4.7k 1206", "HS_D", "HS_A")
    c.part("TLP385", "U19", "TLP385", {"1": "HS_A", "2": "GND",
                                       "3": "GND_F", "4": "HS_G"})
    c.R("10k", "+12V_F", "HS_G")
    c.part("BSS84LT1G", c.ref("Q"), "BSS84", {"1": "HS_G", "2": "+12V_F",
                                              "3": "EN_HS"})
    # readback of EN_LED_K: 1 = high side on and low side off
    c.R("100k", "EN_LED_K", "EN_RB_F")
    c.R("150k", "EN_RB_F", "GND_F")
    c.part("BAT54S,215", c.ref("D"), "BAT54S",
           {"1": "GND_F", "2": "+5V_F", "3": "EN_RB_F"})
    c.R("10k", "EN_READBACK", "GND")
    c.f.newrow()

    # ================= beacon hold (>= 30 s) =================
    c.R("100R", "BEACON_DRV", "BH_A")
    c.part("BAV199_C2934850", c.ref("D"), "BAV199", {"1": "BH_A", "2": "BH_C", "3": "BH_C"})
    c.C("47uF 10V", "BH_C", "GND")
    c.C("47uF 10V", "BH_C", "GND")
    c.R("1.5M", "BH_C", "GND")
    c.R("10k", "BH_C", "BH_INP")
    c.R("100k", "+3V3", "BH_REF")
    c.R("1k", "BH_REF", "GND")   # rev 2.1: Vth 33 mV, longer worst-case hold
    c.ic("TLV7031DBVR", "U20", "TLV7031",
         {"1": "BEACON_HOLD", "2": "GND", "3": "BH_INP", "4": "BH_REF",
          "5": "+3V3"}, [("5", "100nF")])
    c.part("BAT54C,215", c.ref("D"), "BAT54C",
           {"1": "BEACON_DRV", "2": "BEACON_HOLD", "3": "BEACON_OR"})
    c.f.newrow()

    # ================= valve PTC, ESD on the signal terminals =================
    c.two("SMD1812P110TF_33", "1.1A PTC", "+12V", "VALVE_PWR", "F")
    for n in ("P1_SIG", "P2_SIG", "NEU_IN", "GM_IN"):
        c.two("BSD3C301V", "BSD3C301V", n, "GND", "D")   # rev 2.1: 30 V
    c.f.newrow()

    # New in rev 2.1, at the end so the rev 2 reference numbers do not move.
    # ================= K1 permit (GPIO14) =================
    # K1 coil return through Q8: MCU off, in reset or K1_PERMIT low = K1 off.
    c.part("AO3422", c.ref("Q"), "AO3422", {"1": "K1_PG", "2": "GND",
                                            "3": "K1_RET"})
    c.R("100R", "K1_PERMIT", "K1_PG")
    c.R("100k", "K1_PG", "GND")
    c.part("1N4148W_C81598", c.ref("D"), "1N4148W", {"1": "LOOP_IN", "2": "K1_RET"})
    c.R("10k", "K1_EN_DIV", "K1_RB")          # K1 contact readback, GPIO21
    c.C("1nF", "HV_GATE_G", "GND")            # Q1 gate, loop-surge coupling
    c.f.newrow()

    # ================= loop surge: TVS at the connector pins =================
    c.part("SMAJ33CA_C115251", c.ref("D"), "SMAJ33CA", {"1": "LOOP_OUT", "2": "GND"})
    c.part("SMAJ33CA_C115251", c.ref("D"), "SMAJ33CA", {"1": "LOOP_IN", "2": "GND"})
    c.f.newrow()

    # ================= J_HV field-side protection =================
    c.part("SMAJ15A", c.ref("D"), "SMAJ15A", {"1": "+12V_F", "2": "GND_F"})
    c.part("ESDA6V1-5SC6_C2827672", "U21", "ESDA6V1-5SC6",
           {"1": "FAULT_N_F", "2": "GND_F", "3": "HV_MON_F", "4": "I_MON_F",
            "5": "HV_SET_F", "6": "I_LIM_F"})
    c.R("1k", "FAULT_N_F", "FAULT_N_F0")
    for n in ("EN_LED_A", "EN_LED_K"):
        c.two("PESD15VL1BA_C2831526", "PESD15VL1BA", n, "GND_F", "D")
    c.f.newrow()

    # ================= USB CC ESD, VBUS test point =================
    c.part("USBLC6-2SC6_C2827654", "U22", "USBLC6-2SC6",
           {"1": "CC1", "2": "GND", "3": "CC2", "4": "CC2", "5": "VBUS",
            "6": "CC1"})
    c.part("TestPoint", "TP1", "VBUS", {"1": "VBUS"}, lib="Connector",
           fp="aiee:TestPoint_Pad_D1.0mm")
    c.f.newrow()

    # ================= rail flags =================
    y = c.f.y + 12.7
    x = 25.4
    for net in ("GND", "+3V3", "+12V", "+24V"):
        sh.power_flag(net, at=(x, y), sym=POWER[net], flag=True)
        x += 25.4
    for net in ("GND_F", "+5V_F", "+12V_F", "VBUS", "VIN_RAW"):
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
