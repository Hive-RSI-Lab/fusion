"""probe-drv root (only) sheet.

Fusion lab demo mirror-probe: Langmuir probe driver (DESIGN.md section 4).
ESP32-S3-WROOM-1 on 24 V. A 16-bit DAC sets DRV_IN; an OPA455 (on +24 V and
an LM5164 -55.6 V rail) drives VDRV over -52.5..+20.4 V. The probe current
flows through a 909R 0.1% shunt and a 1k 2 W pulse resistor to the BNC; the
probe input has a back-to-back SMBJ26A/SMBJ58A pair (safety.md M6; a GDT
beside it could never fire, so there is none).
An INA149 reads the shunt (common mode up to 275 V); an OPA4388 stage makes
two ranges, HIGH (0.100 V/mA) and LOW (x101), both on the ADS131M04 at all
times. Two OPA2388 integrators clamp DRV_IN when |I| passes 9 mA. A 10 MOhm
divider reads the probe's true voltage (VPROBE); a TLV7022 window
(about -57..+26 V) sets a 74LVC1G74 latch (HWTRIP) that gates the driver's
enable with DRV_EN, no firmware needed. NEG_EN and DRV_EN are pulled low
at reset; the latch powers up tripped. J4 (arm loop sense) is isolated by
an optocoupler: LOOP_IN, LOOP_LED and LOOP_RTN touch nothing else.

Nets and the GPIO map follow DESIGN.md section 4. Parts come from
probe-drv/lib/aiee plus KiCad stock test points and M3 mounting holes.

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

NAME = "probe-drv"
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


def _units_extra(sym, lib="aiee"):
    """Extra cell width for units 2..N: Sheet.add_component places them to
    the right of unit 1 (schlib._place_units), outside a cell sized from the
    pin extents alone (the TLV7022's unit B landed on a decoupling cap)."""
    units = schlib.lib_units(f"{lib}:{sym}")
    if len([u for u in units if u > 0]) < 2:
        return 0.0
    common = units.get(0, [])

    def half(u):
        pts = units.get(u, []) + common
        return max([max(abs(x), abs(y)) for _, x, y in pts] or [schlib.STUB])

    extra, prev = 0.0, 1
    for u in sorted(k for k in units if k > 1):
        gap = half(prev) + half(u) + 2 * (schlib.STUB + 12.7)
        extra += max(25.4, math.ceil(gap / 2.54 - 1e-9) * 2.54)
        prev = u
    return extra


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
        self.sh = schlib.Sheet(NAME, title="mirror-probe Langmuir probe driver (probe-drv)", pwr_base=100)
        self.f = Flow()
        self.n = {}

    def ref(self, p):
        self.n[p] = self.n.get(p, 0) + 1
        return f"{p}{self.n[p]}"

    def part(self, sym, ref, val, pins, lib="aiee", fp=None, nc_rest=True,
             **kw):
        pl = _PINS[sym]
        xs = [p[1] for p in pl]
        ys = [-p[2] for p in pl]
        xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
        vert = any(abs(p[1]) < abs(p[2]) and abs(p[2]) >= max(abs(xmin), abs(xmax))
                   for p in pl)
        mx = 25.4
        my = 20.32 if vert else 10.16
        cx, cy = self.f.alloc(xmax - xmin + 2 * mx + _units_extra(sym, lib),
                              ymax - ymin + 2 * my)
        at = (_snap(cx + mx - xmin), _snap(cy + my - ymin))
        if ref is None:
            ref = self.ref("U")
        self.sh.add_component(f"{lib}:{sym}", ref, val, at=at, footprint=fp,
                              **kw)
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

    def ic(self, sym, ref, val, pins, dec, fields=None):
        """IC plus decoupling caps (recorded for check_decoupling)."""
        pl = _PINS[sym]
        xs = [p[1] for p in pl]
        ys = [-p[2] for p in pl]
        mx, my = 27.94, 12.7
        cx, cy = self.f.alloc(max(xs) - min(xs) + 2 * mx + _units_extra(sym),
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
        for k, v in (fields or {}).items():
            self.sh.sch.components.get(ref).set_property(k, v)
        return ref


POWER = {"GND": "power:GND", "+3V3": "power:+3V3", "+5V": "power:+5V",
         "+24V": "power:+24V"}


def _netname(n):
    return n if n in POWER else "/" + n



RES = {
    "10k": "0603WAF1002T5E", "1k": "0603WAF1001T5E",
    "100k": "0603WAF1003T5E", "15k": "0603WAF1502T5E",
    "20k": "0603WAF2002T5E", "47k": "0603WAF4702T5E",
    "49.9k": "0603WAF4992T5E", "56.2k": "0603WAF5622T5E",
    "100R": "0603WAF1000T5E", "5.1k": "0603WAF5101T5E",
    "1.5k": "0603WAF1501T5E", "10R": "0603WAF100JT5E",
    "37.4k": "0603WAF3742T5E", "38.3k": "0603WAF3832T5E",
    "470R": "0603WAF4700T5E", "6.8k 1206": "1206W4F6801T5E",
    "22.1k": "0603WAF2212T5E", "22R": "0603WAF220JT5E",
    "10k 0.1%": "RT0603BRD0710KL", "5.1k 0.1%": "RT0603BRD075K1L",
    "1k 0.1%": "RT0805BRD071KL", "909R 0.1%": "RT1206BRD07909RL",
    "11k 0.1%": "RT0603BRD0711KL",
    "200k 0.1%": "RT0805BRD07200KL",
    "9.53k 0.1%": "RT0805BRD079K53L", "28k 0.1%": "RT0805BRD0728KL", "26.7k 0.1%": "RT0603BRD0726K7L",
    "12k 0.1%": "RT0805BRD0712KL", "120k 0.1%": "RT0805BRD07120KL",
    "100k 0.1%": "RT0805BRD07100KL",
    "499k 1206": "1206W4F4993T5E", "453k 1206": "1206W4F4533T5E",
    "270k 1206": "1206W4F2703T5E", "100k 1206": "1206W4F1003T5E",
    "1M 1206": "1206W4F1004T5E", "10R 1206": "1206W4F100JT5E",
    "1k 2W": "FRP2512F1001TS", "10M HV": "HV121WF1005T4E",
}
CAP = {
    "100nF": "CC0603KRX7R9BB104", "1uF": "CL10A105KB8NNNC",
    "1uF 50V": "CL21B105KBFNNNE", "10uF 10V": "CL10A106KP8NNNC",
    "22uF 25V": "CL21A226MAQNNNE", "10uF 50V": "CL32B106KBJNNNE",
    "47uF 50V": "RVT47UF50V67RV0029", "10nF": "CL10B103KB8NNNC",
    "220nF": "CL10B224KA8NNNC", "1nF": "CC0603KRX7R9BB102",
    "2.2nF": "CC0603KRX7R9BB222", "100nF 100V": "0603B104K101NT", "1nF 100V C0G": "CC0603JRNPO0BN102", "10nF 100V": "CC0603KRX7R0BB103",
    "1uF 100V": "CL31B105KCHNNNE", "2.2uF 100V": "CL32B225KCJSNNE",
    "47uF 100V": "RV100V47M8X10", "1uF 250V": "NC1812B105K251CEMN",
    "100nF 250V": "1210B104K251CT", "100pF 250V": "CC0805JRNPOYBN101",
}
TP_FP = "TestPoint:TestPoint_Pad_D1.5mm"
HOLE_FP = "MountingHole:MountingHole_3.2mm_M3_Pad"


def build() -> schlib.Sheet:
    c = Ctl()
    sh = c.sh

    def tp(net, label):
        c.part("TestPoint", c.ref("TP"), label, {"1": net}, lib="Connector",
               fp=TP_FP)

    # ================= 24 V input, reverse and surge protection ==========
    c.part("KF2EDGR-5.08-2P", "J1", "J_PWR 24VDC", {"1": "VIN_RAW", "2": "GND"})
    c.two("1812L110_33GR", "1.1A PTC", "VIN_RAW", "VIN_F", "F")
    c.part("AO3401A", c.ref("Q"), "AO3401A rev-prot",
           {"1": "RP_G", "2": "+24V", "3": "VIN_F"})
    c.R("100k", "RP_G", "GND")
    c.part("BZT52C10_C173431", c.ref("D"), "BZT52C10", {"1": "+24V", "2": "RP_G"})
    c.part("SMBJ24A_C123819", c.ref("D"), "SMBJ24A", {"1": "+24V", "2": "GND"})
    c.C("47uF 50V", "+24V", "GND")
    c.C("10uF 50V", "+24V", "GND")
    c.R("100k", "+24V", "V24_MON")
    c.R("10k", "V24_MON", "GND")
    c.C("100nF", "V24_MON", "GND")
    c.f.newrow()

    # ================= 5 V buck (DAC, REF5025) =====================
    c.ic("LMR16030SDDAR", c.ref("U"), "LMR16030SDDAR",
         {"1": "BOOT5", "2": "+24V", "3": "+24V", "4": "RT5", "5": "FB5",
          "6": "SS5", "7": "GND", "8": "SW5", "9": "GND"},
         [("2", "10uF 50V", "GND", "reg_input"),
          ("2", "10uF 50V", "GND", "reg_input"),
          ("2", "100nF", "GND", "reg_input")])
    c.C("100nF", "BOOT5", "SW5")
    c.R("49.9k", "RT5", "GND")
    c.C("10nF", "SS5", "GND")
    c.R("56.2k", "+5V", "FB5")
    c.R("10k", "FB5", "GND")
    c.two("SMDRI127-220MT", "22uH", "SW5", "+5V", "L")
    c.part("SS36_C35490", c.ref("D"), "SS36", {"1": "SW5", "2": "GND"})
    c.C("22uF 25V", "+5V", "GND")
    c.C("22uF 25V", "+5V", "GND")
    c.f.newrow()

    # ================= 3.3 V LDO =================
    c.ic("LDL1117S33R", c.ref("U"), "LDL1117S33R",
         {"1": "GND", "2": "+3V3", "3": "+5V", "4": "+3V3"},
         [("3", "1uF"), ("2", "10uF 10V")])
    c.R("1k", "+3V3", "PWR_LED")
    c.part("0805G", c.ref("D"), "PWR grn", {"1": "PWR_LED", "2": "GND"})
    c.f.newrow()

    # ================= -55.6 V inverting buck-boost (LM5164) ==========
    # IC ground is VNEG_RAW; L1 returns to system GND.
    # |VNEG| = 1.2 V * (1 + 453k/10k) = 55.6 V; fsw ~ 278 kHz (RON 499k).
    c.C("2.2uF 100V", "+24V", "GND")
    c.ic("LM5164DDAR", c.ref("U"), "LM5164 -55.6V",
         {"1": "VNEG_RAW", "2": "+24V", "3": "NEG_ENX", "4": "NRON",
          "5": "NFB", "7": "NBST", "8": "NSW", "9": "VNEG_RAW"},
         [("2", "1uF 250V", "VNEG_RAW", "reg_input"),
          ("2", "1uF 250V", "VNEG_RAW", "reg_input"),
          ("2", "100nF 250V", "VNEG_RAW", "reg_input")])
    c.R("499k 1206", "NRON", "VNEG_RAW")
    c.R("453k 1206", "GND", "NFB")
    c.R("10k", "NFB", "VNEG_RAW")
    c.C("2.2nF", "NBST", "NSW")
    # type-3 ripple injection: RA/CA across the inductor, CB into FB
    c.R("270k 1206", "NSW", "NRA")
    c.C("10nF 100V", "NRA", "GND")
    # CB: 1 nF C0G, not 100 nF: 100 nF made a ~30 ms pole with R11 and
    # VNEG reached only -27 V 12 ms after enable (kicad/sims/rails_u3_tran)
    c.C("1nF 100V C0G", "NRA", "NFB")
    c.two("SMDRI127-101MT", "100uH", "NSW", "GND", "L")
    c.C("2.2uF 100V", "GND", "VNEG_RAW")
    c.C("2.2uF 100V", "GND", "VNEG_RAW")
    c.C("47uF 100V", "GND", "VNEG_RAW")
    # DNP SW-node snubber, fitted only if the first spin rings
    snr = c.R("10R 1206", "NSW", "NSNB")
    snc = c.C("100pF 250V", "NSNB", "VNEG_RAW")
    sh.mark_dnp(snr)
    sh.mark_dnp(snc)
    c.R("10R", "VNEG_RAW", "VNEG")
    c.C("2.2uF 100V", "VNEG", "GND")
    c.part("SS110", c.ref("D"), "SS110", {"1": "GND", "2": "VNEG_RAW"})
    c.part("SS110", c.ref("D"), "SS110", {"1": "GND", "2": "VNEG"})
    # 62 V 3 W zener, not an SMBJ58A: the LM5164 cannot sink, so a sheath
    # touch (about 8 mA through R34+R33 and U7's clamp diode) must be taken
    # here; VNEG stays above -66 V, U3 VIN-GND <= 92 V of 100 V (review W1).
    c.part("BZG03C62", c.ref("D"), "BZG03C62", {"1": "GND", "2": "VNEG"})
    # NEG_EN level shift: NPN pulls the PNP on, PNP lifts EN above VNEG_RAW
    c.R("100k", "NEG_EN", "GND")
    c.R("10k", "NEG_EN", "NEG_B")
    c.part("MMBT3904-C20526", c.ref("Q"), "MMBT3904",
           {"1": "NEG_B", "2": "GND", "3": "NEG_C1"})
    c.R("47k", "NEG_C1", "NEG_PB")
    c.R("47k", "NEG_PB", "+24V")
    c.part("MMBTA922D", c.ref("Q"), "MMBTA92",
           {"1": "NEG_PB", "2": "+24V", "3": "NEG_PC"})
    c.R("100k 1206", "NEG_PC", "NEG_ENX")
    c.R("20k", "NEG_ENX", "VNEG_RAW")
    c.R("10k", "VREF", "VNEG_MON")
    c.R("270k 1206", "VNEG_MON", "VNEG")
    c.C("100nF", "VNEG_MON", "GND")
    c.f.newrow()

    # ================= 12 V (INA149 reference), VREF, VMID =================
    # 470R + 27 V zener: the 78L12 is rated 35 V, D2 clamps surges at 38.9 V
    c.R("470R", "+24V", "V12_IN")
    c.part("BZT52C27_C173421", c.ref("D"), "BZT52C27",
           {"1": "V12_IN", "2": "GND"})
    c.ic("CJ78L12_C8615", c.ref("U"), "78L12",
         {"1": "V12", "2": "GND", "3": "V12_IN"},
         [("3", "1uF 50V"), ("1", "1uF 50V")])
    c.ic("REF5025AIDGKR", c.ref("U"), "REF5025 2.5V",
         {"2": "+5V", "4": "GND", "5": "REF_NR", "6": "VREF"},
         [("2", "1uF"), ("6", "10uF 10V")])
    c.C("1uF", "REF_NR", "GND")
    c.R("10k 0.1%", "VREF", "VMID_DIV")
    c.R("10k 0.1%", "VMID_DIV", "GND")
    c.C("100nF", "VMID_DIV", "GND")
    c.f.newrow()

    # ================= DAC =================
    c.ic("DAC80501ZDGSR", c.ref("U"), "DAC80501ZDGSR",
         {"1": "+5V", "2": "DAC_OUT", "4": "GND", "5": "GND", "6": "SCLK",
          "7": "DAC_CS", "8": "MOSI", "10": "DAC_REF"},
         [("1", "10uF 10V"), ("1", "100nF")])
    c.C("220nF", "DAC_REF", "GND")
    c.R("10k", "DAC_OUT", "DRV_IN")
    c.f.newrow()

    # ================= sweep driver (OPA455) =================
    # VDRV = 29.48 * DRV_IN - 52.47 (Rf 200k, Rg 26.7k, Ro 9.53k to VREF)
    opa_dec = [("7", "100nF 100V"), ("7", "1uF 100V"),
               ("4", "100nF 100V"), ("4", "1uF 100V")]
    c.ic("OPA455IDDAR", c.ref("U"), "OPA455 driver",
         {"1": "GND", "2": "DRV_FB", "3": "DRV_IN", "4": "VNEG",
          "5": "DRV_FLAG", "6": "VDRV", "7": "+24V", "8": "DRV_ED",
          "9": "VNEG"}, opa_dec)
    c.R("200k 0.1%", "VDRV", "DRV_FB")
    # Rg 26.7k, not 28k: DAC full scale gives VDRV +21.2 V, so +20 V holds at
    # 0.2 mA through R33 + R34 (doubts drv_compliance); the 0 V end is unchanged.
    c.R("26.7k 0.1%", "DRV_FB", "GND")
    c.R("9.53k 0.1%", "DRV_FB", "VREF")
    c.R("100k 1206", "VDRV", "GND")
    c.R("10k", "DRV_FLAG", "+3V3")
    # enable: DRV_EN AND HWTRIP (HWTRIP low = tripped)
    c.ic("74LVC1G08GW,125", c.ref("U"), "74LVC1G08",
         {"1": "DRV_EN", "2": "HWTRIP", "3": "GND", "4": "DRV_ED",
          "5": "+3V3"}, [("5", "100nF")])
    c.R("10k", "DRV_ED", "GND")
    c.R("100k", "DRV_EN", "GND")
    c.f.newrow()

    # ================= shunt, pulse resistor, probe input (HV area) =========
    # 909R, not 1k: INA_OUT = V12 + 0.909 V/mA keeps U10 out of its
    # V+ - 1.53 V swing limit at the 9 mA clamp with +24V at 23.3 V and the
    # 78L12 at +4% (sim isense_dc ina_hd_p9). HIGH gain 0.11 (11k/100k)
    # keeps 0.0999 V/mA.
    c.R("909R 0.1%", "VDRV", "VSH")
    c.R("1k 2W", "VSH", "PROBE")
    c.part("BNC-KWE-6", "J3", "J_PROBE BNC",
           {"1": "PROBE", "2": "GND", "3": "GND", "4": "GND", "5": "GND"})
    c.part("SMBJ26A_C123820", c.ref("D"), "SMBJ26A", {"1": "PROBE", "2": "TVS_M"})
    c.part("SMBJ58A_C2891331", c.ref("D"), "SMBJ58A", {"1": "TVS_M", "2": "GND"})
    c.f.newrow()

    # ================= shunt follower + INA149 =================
    c.R("10k", "VSH", "VSH_IN")
    c.ic("OPA455IDDAR", c.ref("U"), "OPA455 follower",
         {"1": "GND", "2": "VSHB", "3": "VSH_IN", "4": "VNEG",
          "6": "VSHB", "7": "+24V", "8": "+3V3", "9": "VNEG"}, opa_dec)
    # INA_OUT = 12 V + 0.909 V/mA
    c.ic("INA149AIDR", c.ref("U"), "INA149",
         {"1": "V12", "2": "VSHB", "3": "VDRV", "4": "GND", "5": "V12",
          "6": "INA_OUT", "7": "V24_INA"}, [("7", "100nF")])
    c.f.newrow()

    # ================= OPA4388: VMID buffer, HIGH, LOW, VPROBE buffer =======
    # HIGH = VMID + 0.11*(INA_OUT - V12) = VMID + 0.09999 V/mA; LOW = VMID + 101*(HIGH - VMID)
    c.ic("OPA4388IDR", c.ref("U"), "OPA4388",
         {"1": "VMID", "2": "VMID", "3": "VMID_DIV", "4": "+3V3",
          "5": "HP", "6": "HN", "7": "HIGH",
          "8": "LOW", "9": "LN", "10": "HIGH", "11": "GND",
          "12": "VPD_C", "13": "VPD_BUF", "14": "VPD_BUF"},
         [("4", "100nF")])
    c.R("100k 0.1%", "INA_OUT", "HP")
    c.R("11k 0.1%", "HP", "VMID")
    c.R("100k 0.1%", "V12", "HN")
    c.R("11k 0.1%", "HN", "HIGH")
    c.R("1k 0.1%", "LN", "VMID")
    c.R("100k 0.1%", "LN", "LOW")
    # VPROBE: 10 MOhm over 120k returned to VMID
    c.R("10M HV", "PROBE", "VPDIV")
    c.R("120k 0.1%", "VPDIV", "VMID")
    c.R("1k", "VPDIV", "VPD_C")
    c.part("BAV99,215", c.ref("D"), "BAV99", {"1": "GND", "2": "+3V3",
                                              "3": "VPD_C"})
    c.C("1nF", "VPD_C", "GND")
    # VDSNS: driver output over 1M/12k to VMID
    c.R("1M 1206", "VDRV", "VDSNS")
    c.R("12k 0.1%", "VDSNS", "VMID")
    c.f.newrow()

    # ================= 9 mA clamp integrators (OPA2388) =================
    c.ic("OPA2388IDR", c.ref("U"), "OPA2388 clamps",
         {"1": "CLP_A", "2": "CLA_S", "3": "TH_P", "4": "GND",
          "5": "TH_N", "6": "CLB_S", "7": "CLP_B", "8": "+3V3"},
         [("8", "100nF")])
    c.R("10k", "HIGH", "CLA_S")
    c.C("1nF", "CLA_S", "CLP_A")
    c.R("10k", "HIGH", "CLB_S")
    c.C("1nF", "CLB_S", "CLP_B")
    c.part("BAS416_C7502719", c.ref("D"), "BAS416", {"1": "CLP_A", "2": "DRV_IN"})
    c.part("BAS416_C7502719", c.ref("D"), "BAS416", {"1": "DRV_IN", "2": "CLP_B"})
    c.R("1k 0.1%", "VREF", "TH_P")
    c.R("5.1k 0.1%", "TH_P", "TH_N")
    c.R("1k 0.1%", "TH_N", "GND")
    c.C("100nF", "TH_P", "GND")
    c.C("100nF", "TH_N", "GND")
    c.f.newrow()

    # ================= VPROBE window -> hardware trip latch =================
    c.R("37.4k", "VREF", "TH_HI")
    c.R("38.3k", "TH_HI", "TH_LO")
    c.R("22.1k", "TH_LO", "GND")
    c.ic("TLV7022DDFR", c.ref("U"), "TLV7022 window",
         {"1": "TRIP_SD", "2": "VPD_C", "3": "TH_HI", "4": "GND",
          "5": "VPD_C", "6": "TH_LO", "7": "TRIP_SD", "8": "+3V3"},
         [("8", "100nF")])
    c.R("100k", "TRIP_SD", "+3V3")
    c.C("100nF", "TRIP_SD", "GND")
    c.ic("74LVC1G74DP,125", c.ref("U"), "74LVC1G74 trip latch",
         {"1": "FAULT_CLR", "2": "GND", "3": "HWTRIP", "4": "GND",
          "6": "+3V3", "7": "TRIP_SDB", "8": "+3V3"}, [("8", "100nF")])
    c.R("100k", "FAULT_CLR", "GND")
    c.f.newrow()

    # ================= precision ADC =================
    c.ic("ADS131M04IPWR", c.ref("U"), "ADS131M04",
         {"1": "+3V3", "2": "GND", "3": "CH0P", "4": "CH0N", "5": "CH1N",
          "6": "CH1P", "7": "CH2P", "8": "CH2N", "9": "CH3N", "10": "CH3P",
          "11": "ADC_SYNC_RST", "12": "ADC_CS", "13": "ADC_DRDY",
          "14": "SCLK", "15": "MISO", "16": "MOSI", "17": "ADC_CLK",
          "18": "ADC_CAP", "19": "GND", "20": "+3V3"},
         [("1", "1uF"), ("1", "100nF"), ("20", "1uF"), ("20", "100nF")])
    c.C("220nF", "ADC_CAP", "GND")
    c.R("100R", "ADC_CLKIN", "ADC_CLK")
    for ch, src in (("0", "HIGH"), ("1", "LOW"), ("2", "VPD_BUF"),
                    ("3", "VDSNS")):
        c.R("1.5k", src, f"CH{ch}P")
        c.C("100nF", f"CH{ch}P", "GND")
        c.R("1.5k", "VMID", f"CH{ch}N")
        c.C("100nF", f"CH{ch}N", "GND")
    c.f.newrow()

    # ================= USB =================
    c.part("TYPE-C-31-M-12", "J2", "J_USB",
           {"A1B12": "GND", "B1A12": "GND", "A4B9": "VBUS", "B4A9": "VBUS",
            "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP",
            "A7": "USB_DM", "B7": "USB_DM", "1": "GND", "2": "GND",
            "3": "GND", "4": "GND"})
    c.R("5.1k", "CC1", "GND")
    c.R("5.1k", "CC2", "GND")
    c.part("USBLC6-2SC6_C2827654", c.ref("U"), "USBLC6-2SC6",
           {"1": "USB_DM", "2": "GND", "3": "USB_DP", "4": "USB_DP",
            "5": "VBUS", "6": "USB_DM"})
    # 22R series between the ESD array and the module pins: limits the
    # strike current into the ESP32's own diodes (sim_blocks esd_iic_tlp)
    c.R("22R", "USB_DP", "MCU_DP")
    c.R("22R", "USB_DM", "MCU_DM")
    c.f.newrow()

    # ================= ESP32-S3 (pin map: DESIGN.md section 4) =============
    esp = {"1": "GND", "40": "GND", "41": "GND", "2": "+3V3", "3": "ESP_EN",
           "39": "V24_MON", "38": "VNEG_MON", "4": "LOOP_OK", "5": "NEG_EN",
           "6": "DRV_EN", "7": "DRV_FLAG", "12": "HWTRIP", "17": "FAULT_CLR",
           "18": "ADC_CS", "19": "MOSI", "20": "SCLK", "21": "MISO",
           "22": "ADC_DRDY", "8": "ADC_SYNC_RST", "9": "DAC_CS",
           "10": "ADC_CLKIN", "31": "LED_STATUS", "32": "LED_FAULT",
           "33": "SP_CLK", "34": "SP_ST", "35": "SP_EOS", "24": "SP_TRG",
           "25": "SP_SPARE", "11": "IO18", "23": "IO21", "28": "IO35",
           "29": "IO36", "30": "IO37", "13": "MCU_DM", "14": "MCU_DP",
           "27": "BOOT"}
    c.ic("ESP32-S3-WROOM-1", c.ref("U"), "ESP32-S3-WROOM-1-N16R2", esp,
         [("2", "10uF 10V"), ("2", "100nF")],
         fields={"MPN": "ESP32-S3-WROOM-1-N16R2", "LCSC Part": "C2913205"})
    c.R("10k", "+3V3", "ESP_EN")
    c.C("1uF", "ESP_EN", "GND")
    c.part("TS-1187A-B-A-B", c.ref("SW"), "EN", {"1": "ESP_EN", "4": "GND"})
    c.R("10k", "+3V3", "BOOT")
    c.part("TS-1187A-B-A-B", c.ref("SW"), "BOOT", {"1": "BOOT", "4": "GND"})
    c.R("10k", "+3V3", "ADC_CS")
    c.R("10k", "+3V3", "DAC_CS")
    c.R("10k", "+3V3", "ADC_SYNC_RST")
    c.R("1k", "LED_STATUS", "LED_STATUS_A")
    c.part("0805G", c.ref("D"), "STATUS grn", {"1": "LED_STATUS_A", "2": "GND"})
    c.R("1k", "LED_FAULT", "LED_FAULT_A")
    c.part("FC-2012HRK-620D", c.ref("D"), "FAULT red",
           {"2": "LED_FAULT_A", "1": "GND"})
    c.f.newrow()

    # ================= headers: spectrometer, test, arm loop =============
    c.part("PZ254V-12-10P", "J5", "J_SPEC",
           {"1": "+5V", "2": "+3V3", "3": "GND", "4": "SP_CLK", "5": "SP_ST",
            "6": "SP_EOS", "7": "SP_TRG", "8": "SP_SPARE", "9": "IO18",
            "10": "GND"})
    c.part("PZ254V-11-06P", "J6", "J_TEST",
           {"1": "IO18", "2": "IO21", "3": "IO35", "4": "IO36", "5": "IO37",
            "6": "GND"})
    # arm loop sense: glow-ctl's LOOP_RET (24 V when armed and lid shut).
    # Isolated: no shared ground with the glow controller. 3.4 mA lights the
    # LED; LOOP_OK is high only while the loop is live, so an open or
    # reversed wire reads "lid open".
    c.part("B2B-XH-A", "J4", "J_LOOP", {"1": "LOOP_IN", "2": "LOOP_RTN"})
    c.R("6.8k 1206", "LOOP_IN", "LOOP_LED")
    c.part("BAS416_C7502719", c.ref("D"), "BAS416",
           {"1": "LOOP_LED", "2": "LOOP_RTN"})
    c.part("EL357N", c.ref("U"), "EL357N(C)",
           {"1": "LOOP_LED", "2": "LOOP_RTN", "3": "LOOP_SNS", "4": "+3V3"})
    c.R("10k", "LOOP_SNS", "GND")
    c.C("100nF", "LOOP_SNS", "GND")
    c.ic("74LVC1G17GW", c.ref("U"), "74LVC1G17",
         {"2": "LOOP_SNS", "3": "GND", "4": "LOOP_OK", "5": "+3V3"},
         [("5", "100nF")])
    c.f.newrow()

    # ================= test points, mounting holes =================
    for net in ("VNEG", "VNEG_RAW", "V12", "V12_IN", "VREF", "VMID", "VDRV", "HIGH",
                "LOW", "VPD_BUF", "VDSNS", "DAC_OUT", "DRV_ED", "TRIP_SD",
                "+5V", "+3V3", "+24V", "VIN_RAW", "VBUS"):
        tp(net, net)
    tp("GND", "GND")
    tp("GND", "GND")
    for _ in range(4):
        c.part("MountingHole_Pad", c.ref("H"), "M3", {"1": "GND"},
               lib="Mechanical", fp=HOLE_FP)
    c.f.newrow()

    # ================= added after the schematic review =================
    # (kept last so earlier reference designators do not move)
    # INA149 V+ through 470R + 33 V zener: D2 lets +24V reach 38.9 V in a
    # surge, over the INA149's 36 V operating limit (review W6). 0.9 mA Iq
    # drops 0.4 V; the output (12 V +/- 6 V) needs about 19.5 V.
    c.R("470R", "+24V", "V24_INA")
    c.part("BZT52C33", c.ref("D"), "BZT52C33", {"1": "V24_INA", "2": "GND"})
    # Schmitt buffer between the slow TRIP_SD RC and the latch's S#D, which
    # is an LVC input with an edge-rate limit (review W7). Powers up low, so
    # the latch still powers up tripped.
    c.ic("74LVC1G17GW", c.ref("U"), "74LVC1G17 trip buffer",
         {"2": "TRIP_SD", "3": "GND", "4": "TRIP_SDB", "5": "+3V3"},
         [("5", "100nF")])
    # 100 V Schottky VNEG -> VDRV: a sheath touch pulls the probe to the
    # TVS clamp (-65..-75 V) and the fault current reaches VDRV through
    # R34 + R33. This diode (0.45 V at 10 mA) carries it instead of U7's
    # internal output clamp (10 mA limit), also for the cable-discharge
    # edge with /VNEG still at 0 V (review W1).
    c.part("BAT46W-7-F", c.ref("D"), "BAT46W-7-F", {"1": "VDRV", "2": "VNEG"})
    c.f.newrow()

    # ================= rail flags =================
    y = c.f.y + 12.7
    x = 25.4
    for net in ("GND", "+3V3", "+5V", "+24V"):
        sh.power_flag(net, at=(x, y), sym=POWER[net], flag=True)
        x += 25.4
    for net in ("VBUS", "VIN_RAW", "VNEG_RAW", "VNEG", "V24_INA"):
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
