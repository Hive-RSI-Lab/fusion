"""hv-inverter root (only) sheet.

48 V in -> LM5116 synchronous buck (0-35.2 V bus, ceiling set by R_CEIL)
-> 4-FET full bridge (SG3525A + 2x IR2110, 30 kHz) -> film DC-block cap
-> J_PRI (transformer primary in the oil tank, then the CW multiplier).
Outer loop: HV_MON TIA and I_MON buffer -> kV and mA integrators -> diode
min-select -> Vc injected into the LM5116 FB divider. Trips (LM393): OVP
(HV_MON > 2.159 V, R_OVP), load-compensated bus OVP (BUS > 31.46 V +
2.78 x V(I_MON), i.e. +0.278 V/mA; R_BUSOVP divider on its own comparator,
threshold from REF and I_MON, shares no part with the HV_MON divider/TIA), bridge OCP, hard OC
(I_MON > 2.8 V), aux UVLO. All trips -> open-collector TRIP_N -> 74LVC1G74
fault latch, held clear while HV_EN is low (CLR = HV_EN). SHUT = NOT(HV_EN
AND no-fault) drives SG3525 SHDN, LM5116 EN/SS pull-downs and the
integrator reset FETs. A second opto (LED in series) releases the IR2110 SD
pins, independent of HV_EN and SHUT. FAULT_N is a 2N7002 open drain on J_CTRL pin 9.

Rev 2 (review fixes): 2 x 50 uF C3D DC-block bank; U22's emitter returns
through Q12, on only while the latch is clear, so the latch drops the IR2110
SD channel through a part separate from U21; anti-windup integrators (caps
and reset FETs from N to KV_INV/MA_INV); IR2110 COM on BR_RTN; Kelvin net
ties for both shunts (BK_CSG, OCP_K); buck gate resistors and 15 V
gate-source zeners on all six FETs; RC snubbers on both bridge nodes;
12 x 100 uF polymer bulk; local 100 nF 100 V at U11/U1 VIN; redundant SD
and HV_EN_N pull-ups; 2 x 4.7k 1 W bus bleeder.

Spec: fusor/pcb/README.md ("hv-inverter", J_CTRL/J_MON/J_48V/J_PRI) and
fusor/HV-DESIGN.md section 3. Sims: ../../sim/{tia,trips,loop}.
Pin maps were checked against lib/aiee.kicad_sym (expect= below). LM393's
library pin names lost their +/- marks ("IN/A/2", "IN/A"); the standard
SOIC-8 LM393 pinout is used: 2 = IN1-, 3 = IN1+, 5 = IN2+, 6 = IN2-.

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

NAME = "hv-inverter"
G = 2.54
POWER = {"GND": "power:GND", "+5V": "power:+5V", "+12V": "power:+12V",
         "+48V": "power:+48V"}


def lcsc_to_symbol() -> dict[str, str]:
    """LCSC code -> symbol name, read from the pulled library."""
    text = LIB.read_text(encoding="utf-8")
    out: dict[str, str] = {}
    for m in re.finditer(r'^\s{2}\(symbol\s+"([^"]+)"(.*?)(?=^\s{2}\(symbol\s|\Z)',
                         text, re.S | re.M):
        lc = re.search(r'\(property\s+"LCSC Part"\s+"(C\d+)"', m.group(2))
        if lc:
            out.setdefault(lc.group(1), m.group(1))
    return out


SYM = lcsc_to_symbol()

# 0603 1 % / 5 % resistors and the capacitors, value -> LCSC
RES = {"10": "C22859", "100": "C22775", "330": "C23138", "470": "C23179",
       "1k": "C21190", "3.0k": "C4211", "4.7k": "C23162", "6.98k": "C2930122",
       "7.32k": "C2933256", "10k": "C25804", "11k": "C22369812",
       "14k": "C137795", "16k": "C4210", "22k": "C31850", "24k": "C23352",
       "32.4k": "C2998122", "75k": "C23242", "80.6k": "C2933260",
       "88.7k": "C2999456", "100k": "C25803", "121k": "C25809",
       "150k": "C22807", "180k": "C2906999", "249k": "C2933177",
       "499k": "C131054", "887k": "C5126163",
       "3m": "C459680", "2m": "C695817", "2.2": "C22939", "4.7": "C137258",
       "4.7k 1W": "C33178",
       "158k": "C22883", "22.1k": "C25961", "3.48k": "C2998120"}
CAP = {"100n": "C14663", "100p": "C14665", "10n": "C100042", "10u": "C5448891",
       "1n": "C106246", "1n5": "C107039", "1u": "C380328", "22u": "C6119968",
       "2n2": "C107082", "2n2C0G": "C28260", "330n": "C274377", "3n3": "C107088",
       "1u100V": "C13832", "2u2100V": "C153036", "470u63V": "C106569",
       "MKP10u450V": "C3799662", "100n100V": "C113803",
       "2n2_100V": "C513663", "100u63Vp": "C46550453"}
CAP_LABEL = {"1u100V": "1uF 100V", "2u2100V": "2.2uF 100V",
             "470u63V": "470uF 63V", "MKP10u450V": "10uF 450V MKP",
             "10u": "10uF 25V", "22u": "22uF 25V", "1u": "1uF 25V",
             "330n": "330nF", "2n2C0G": "2.2nF C0G",
             "100n100V": "100nF 100V", "2n2_100V": "2.2nF 100V C0G",
             "100u63Vp": "100uF 63V polymer"}


def lib(lcsc: str) -> str:
    if lcsc not in SYM:
        raise KeyError(f"LCSC {lcsc} not in lib/aiee.kicad_sym (lib_pull it)")
    return "aiee:" + SYM[lcsc]


class Placer:
    """Row packer: every part gets a free box sized from its pins plus room
    for stubs, labels and fields; positions are electrically free (all
    connections are by label)."""

    def __init__(self, x0=25.4, y0=25.4, width=660.4):
        self.x0, self.y0, self.w = x0, y0, width
        self.x, self.y, self.rowh = x0, y0, 0.0

    def newrow(self, gap=G * 4):
        if self.x > self.x0:
            self.y += self.rowh + gap
        self.x, self.rowh = self.x0, 0.0

    def place(self, lib_id: str) -> tuple[float, float]:
        units = schlib.lib_units(lib_id)
        named = sorted(u for u in units if u > 0)
        groups = [units[u] for u in named] or [units.get(0, [])]
        if 0 in units and named:
            groups[0] = groups[0] + units[0]
        xs_all, ys_all = [], []
        off = 0.0
        prev_half = None
        for pins in groups:
            xs = [p[1] for p in pins] or [0.0]
            ys = [p[2] for p in pins] or [0.0]
            half = (max(xs) - min(xs)) / 2
            if prev_half is not None:
                off += max(25.4, prev_half + half + 2 * (schlib.STUB + 12.7))
                off = math.ceil(off / G) * G + G
            xs_all += [x + off for x in xs]
            ys_all += ys
            prev_half = half
        two = len(groups) == 1 and len(groups[0]) <= 3
        hm = 17.78
        vm = 7.62 if two else 17.78
        w = (max(xs_all) - min(xs_all)) + 2 * hm
        h = max(abs(min(ys_all)), abs(max(ys_all))) * 2 + 2 * vm
        w = math.ceil(w / G) * G
        h = math.ceil(h / G) * G
        if self.x + w > self.x0 + self.w and self.x > self.x0:
            self.newrow(gap=0)
        ax = self.x + hm - min(xs_all)
        ay = self.y + h / 2
        ax = math.ceil(ax / G) * G
        ay = math.ceil(ay / G) * G
        self.x += w
        self.rowh = max(self.rowh, h)
        return (round(ax, 4), round(ay, 4))


class B:
    """Board builder: refs, parts and decoupling associations."""

    def __init__(self):
        self.sh = schlib.Sheet(NAME, title="hv-inverter: 48 V -> 0-35.2 V "
                               "buck -> 30 kHz full bridge, kV/mA loop, trips",
                               pwr_base=500)
        self.p = Placer()
        self.n: dict[str, int] = {}
        self.named: dict[str, str] = {}

    def ref(self, prefix: str) -> str:
        self.n[prefix] = self.n.get(prefix, 0) + 1
        return f"{prefix}{self.n[prefix]}"

    def part(self, lcsc_or_lib: str, prefix: str, value: str, pins: dict,
             expect: dict | None = None, footprint: str | None = None,
             ref: str | None = None) -> str:
        lib_id = (lcsc_or_lib if ":" in lcsc_or_lib else lib(lcsc_or_lib))
        ref = ref or self.ref(prefix)
        at = self.p.place(lib_id)
        self.sh.add_component(lib_id, ref, value, at=at, footprint=footprint,
                              expect=expect)
        self.sh.wire_pins(ref, pins)
        return ref

    def r(self, val: str, a: str, b: str, label: str | None = None) -> str:
        value = f"{label} {val}" if label else val
        ref = self.part(RES[val], "R", value, {"1": a, "2": b},
                        expect={"1": "1", "2": "2"})
        if label:
            self.named[label] = ref
        return ref

    def c(self, val: str, a: str, b: str = "GND") -> str:  # noqa: D401
        return self.part(CAP[val], "C", CAP_LABEL.get(val, val), {"1": a, "2": b},
                         expect={"1": "1", "2": "2"})

    def decap(self, ic: str, pin: str, rail: str, val: str = "100n",
              role: str | None = None, gnd: str = "GND") -> str:
        cap = self.c(val, rail, gnd)
        assoc = {"cap": cap, "ic": ic, "pin": pin,
                 "rail": rail if rail in POWER else f"/{rail}",
                 "value": CAP_LABEL.get(val, val)}
        if role:
            assoc["role"] = role
        if gnd != "GND":
            assoc["gnd"] = gnd if gnd in POWER else f"/{gnd}"
        self.sh.decoupling.append(assoc)
        return cap

    def nfet(self, g: str, d: str, s: str = "GND") -> str:
        return self.part("C8545", "Q", "2N7002", {"1": g, "2": s, "3": d},
                         expect={"1": "G", "2": "S", "3": "D"})


def build() -> schlib.Sheet:
    b = B()
    sh = b.sh

    # ---------------------------------------------------------- J_48V, J_PRI
    lug_fp = "MountingHole:MountingHole_5.3mm_M5_Pad_Via"
    for net, val in (("+48V", "J_48V +48V M5"), ("GND", "J_48V GND M5"),
                     ("PRI_AC", "J_PRI A M5"), ("PRI_B", "J_PRI B M5")):
        b.part("Connector_Generic:Conn_01x01", "J", val, {"1": net},
               footprint=lug_fp)
    b.part("C357975", "D", "SMCJ58A", {"1": "+48V", "2": "GND"},
           expect={"1": "K", "2": "A"})
    for _ in range(4):
        b.c("470u63V", "+48V")
    for _ in range(2):
        b.c("2u2100V", "+48V")

    # ---------------------------------------------------------- aux 12 V
    b.p.newrow()
    u1 = b.part("C34355", "U", "LM5017", {
        "1": "GND", "2": "+48V", "3": "AUX_UV", "4": "AUX_RON", "5": "AUX_FB",
        "6": "AUX_VCC", "7": "AUX_BST", "8": "AUX_SW", "9": "GND"},
        expect={"1": "RTN", "2": "VIN", "3": "UVLO", "4": "RON", "5": "FB",
                "6": "VCC", "7": "BST", "8": "SW", "9": "PAD"})
    b.decap(u1, "2", "+48V", "1u100V", role="reg_input")
    b.decap(u1, "2", "+48V", "2u2100V", role="reg_input")
    b.r("249k", "+48V", "AUX_UV")
    b.r("10k", "AUX_UV", "GND")
    b.r("499k", "+48V", "AUX_RON")
    b.r("88.7k", "+12V", "AUX_FB")
    b.r("10k", "AUX_FB", "GND")
    b.c("1u", "AUX_VCC")
    b.c("10n", "AUX_BST", "AUX_SW")
    b.part("C341069", "L", "68uH", {"1": "AUX_SW", "2": "+12V"},
           expect={"1": "1", "2": "2"})
    b.r("100k", "AUX_SW", "AUX_RIP")
    b.c("3n3", "AUX_RIP", "+12V")
    b.c("100n", "AUX_RIP", "AUX_FB")
    b.c("10u", "+12V")
    b.c("10u", "+12V")
    b.c("100n", "+12V")
    b.part("C69680", "F", "nSMD020 0.2A PTC", {"1": "+12V", "2": "+12V_F"},
           expect={"1": "1", "2": "2"})

    # ---------------------------------------------------------- 5 V, 2.5 V REF
    u2 = b.part("C6187", "U", "AMS1117-5.0",
                {"1": "GND", "2": "+5V", "3": "+12V", "4": "+5V"},
                expect={"1": "GND", "2": "VOUT", "3": "VIN", "4": "VOUT"})
    b.decap(u2, "3", "+12V", "22u")
    b.c("22u", "+5V")
    b.part("C23892", "U", "TL431", {"1": "REF", "2": "REF", "3": "GND"},
           expect={"1": "CATHODE", "2": "REF", "3": "ANODE"})
    b.r("470", "+5V", "REF")
    b.c("10u", "REF")

    # ---------------------------------------------------------- HV_ENABLE opto
    b.p.newrow()
    b.part("C42379244", "U", "EL357N",
           {"1": "EN_LED_A", "2": "EN_LED_M", "3": "GND", "4": "HV_EN_N"})
    b.part("C81598", "D", "1N4148W", {"1": "EN_LED_A", "2": "EN_LED_K"},
           expect={"1": "K", "2": "A"})
    b.r("10k", "+5V", "HV_EN_N")
    b.c("10n", "HV_EN_N")
    u5 = b.part("C19829592", "U", "74LVC1G14",
                {"1": "NC", "2": "HV_EN_N", "3": "GND", "4": "HV_EN", "5": "+5V"},
                expect={"2": "A", "3": "GND", "4": "Y", "5": "VCC"})
    b.decap(u5, "5", "+5V")

    # ---------------------------------------------------------- setpoints
    # 74LVC1G17 (non-inverting) on the 2.5 V REF: 0 % duty = 0 V.
    for pwm, inp, y, f, out in (("SP_PWM", "SP_IN", "SP_Y", "SP_F", "V_SP"),
                                ("IL_PWM", "IL_IN", "IL_Y", "IL_F", "I_SP")):
        u = b.part("C7394021", "U", "74LVC1G17",
                   {"1": "NC", "2": inp, "3": "GND", "4": y, "5": "REF"},
                   expect={"2": "IN", "3": "GND", "4": "OUT", "5": "VCC"})
        b.decap(u, "5", "REF")
        b.r("1k", pwm, inp)
        b.r("100k", inp, "GND")
        b.r("10k", y, f)
        b.c("1u", f)
        b.r("10k", f, out)
        b.c("1u", out)
    b.r("80.6k", "I_SP", "GND")

    # ---------------------------------------------------------- TIA, I_MON
    b.p.newrow()
    opa = {"1": "OUTA", "2": "INA-", "3": "INA+", "4": "GND", "8": "VCC",
           "5": "INB+", "6": "INB-", "7": "OUTB"}
    u8 = b.part("C398355", "U", "TLV9062", {
        "1": "TIA_O", "2": "TIA_X", "3": "GND", "4": "GND", "8": "+5V",
        "5": "IMON_F", "6": "I_MON", "7": "I_MON"}, expect=opa)
    b.decap(u8, "8", "+5V")
    b.r("1k", "MON_HV", "TIA_X")
    b.part("C47546", "D", "BAT54S", {"1": "GND", "2": "GND", "3": "TIA_X"},
           expect={"1": "A", "2": "K"})
    b.r("150k", "TIA_X", "TIA_O")
    b.c("1n", "TIA_X", "TIA_O")
    b.r("100", "TIA_O", "HV_MON")
    b.r("10k", "MON_I", "IMON_F")
    b.r("100k", "MON_I", "GND")  # holds I_MON at 0 with J_MON unplugged
    b.c("10n", "IMON_F")
    b.r("100", "I_MON", "I_MON_OUT")

    # ---------------------------------------------------------- integrators
    b.p.newrow()
    u9 = b.part("C398355", "U", "TLV9062", {
        "1": "KV_OUT", "2": "KV_INV", "3": "V_SP", "4": "GND", "8": "+5V",
        "5": "I_SP", "6": "MA_INV", "7": "MA_OUT"}, expect=opa)
    b.decap(u9, "8", "+5V")
    b.r("100k", "HV_MON", "KV_INV")
    b.c("330n", "N", "KV_INV")          # anti-windup: integrate from N
    b.nfet("SHUT", "N", "KV_INV")
    b.r("75k", "I_MON", "MA_INV")
    b.c("330n", "N", "MA_INV")
    b.nfet("SHUT", "N", "MA_INV")
    b.part("C12743", "D", "BAT54A", {"1": "KV_OUT", "2": "MA_OUT", "3": "N"},
           expect={"1": "K", "2": "K", "3": "A"})
    b.r("4.7k", "+5V", "N")
    u10 = b.part("C398355", "U", "TLV9062", {
        "1": "VC", "2": "VC_INV", "3": "REF", "4": "GND", "8": "+5V",
        "5": "GND", "6": "OA_SPARE", "7": "OA_SPARE"}, expect=opa)
    b.decap(u10, "8", "+5V")
    b.r("100k", "N", "VC_INV")
    b.r("121k", "VC_INV", "VC")
    b.r("887k", "VC_INV", "GND")

    # ---------------------------------------------------------- LM5116 buck
    b.p.newrow()
    u11 = b.part("C13755", "U", "LM5116", {
        "1": "+48V", "2": "BK_UV", "3": "BK_RT", "4": "BK_EN", "5": "BK_RAMP",
        "6": "GND", "7": "BK_SS", "8": "BK_FB", "9": "BK_COMP", "10": "BUS",
        "11": "GND", "12": "BK_CS", "13": "BK_CSG", "14": "GND", "15": "BK_LO",
        "16": "BK_VCC", "17": "+12V", "18": "BK_HB", "19": "BK_HO",
        "20": "BK_SW", "21": "GND"},
        expect={"1": "VIN", "2": "UVLO", "3": "RT", "4": "EN", "5": "RAMP",
                "6": "AGND", "7": "SS", "8": "FB", "9": "COMP", "10": "VOUT",
                "11": "DEMB", "12": "CS", "13": "CSG", "14": "PGND",
                "15": "LO", "16": "VCC", "17": "VCCX", "18": "HB",
                "19": "HO", "20": "SW", "21": "EP"})
    b.decap(u11, "1", "+48V", "1u100V", role="reg_input")
    b.decap(u11, "17", "+12V", "1u")
    b.c("1u", "BK_VCC")
    b.r("249k", "+48V", "BK_UV")
    b.r("10k", "BK_UV", "GND")
    b.r("16k", "BK_RT", "GND")
    # Slope comp for D up to 0.72 at a 35 V bus with RS = 2 mOhm (TI
    # SNVS499 best-performance method): CRAMP = gm*L/(A*RS) = 2.5 nF -> 2.2 nF
    # C0G, plus RRAMP 121k to VCC (= VCCX = +12 V): (12 V - ~1 V)/121k = 91 uA
    # + the internal 25 uA = ~116 uA, between gm*VOUT/2 (88 uA, minimum for
    # D > 0.5 at 35 V) and gm*VOUT (176 uA, deadbeat).
    b.c("2n2C0G", "BK_RAMP")   # RRAMP 121k BK_RAMP -> BK_VCC: see the end
    b.r("100k", "+5V", "BK_EN")
    b.nfet("SHUT", "BK_EN")
    b.c("100n", "BK_SS")
    b.nfet("SHUT", "BK_SS")
    b.part("C445494", "D", "ES1D", {"1": "BK_HB", "2": "BK_VCC"},
           expect={"1": "1", "2": "2"})
    b.c("1u100V", "BK_HB", "BK_SW")
    fet = {"1": "G", "2": "D", "3": "S"}
    b.part("C18209203", "Q", "IPP045N10N3G",
           {"1": "BK_HG", "2": "+48V", "3": "BK_SW"}, expect=fet)
    b.part("C18209203", "Q", "IPP045N10N3G",
           {"1": "BK_LG", "2": "BK_SW", "3": "BK_CS"}, expect=fet)
    # RS 2 mOhm: cycle limit 1.1 V/(10*RS) minus ramp -> inductor peak at the
    # limit >= 36 A (min VCS) .. <= 63 A (max, tON->0), under L2 Isat 65 A.
    b.r("2m", "BK_CS", "GND")
    b.part("C51940308", "L", "10uH 65A",
           {"1": "BK_SW", "2": "BUS", "3": "NC"})
    b.r("100k", "BUS", "BK_FB")
    b.r("6.98k", "BK_FB", "GND", label="R_CEIL")
    b.r("7.32k", "BK_FB", "VC")
    b.r("180k", "BK_COMP", "BK_RC")
    b.c("2n2", "BK_RC", "BK_FB")
    b.c("100p", "BK_COMP", "BK_FB")
    for _ in range(3):
        b.c("470u63V", "BUS")
    for _ in range(4):
        b.c("2u2100V", "BUS")

    # ---------------------------------------------------------- SG3525A
    b.p.newrow()
    u12 = b.part("C68323", "U", "SG3525A", {
        "1": "GND", "2": "SG_VREF", "3": "GND", "4": "NC", "5": "SG_CT",
        "6": "SG_RT", "7": "SG_DIS", "8": "SG_SS", "9": "NC", "10": "SHUT",
        "11": "SG_A", "12": "GND", "13": "+12V", "14": "SG_B", "15": "+12V",
        "16": "SG_VREF"},
        expect={"1": "INV", "2": "N.I", "5": "CT", "6": "RT", "7": "DISCH",
                "8": "SOFT", "10": "SHUT", "11": "OUTPUTA", "12": "GROUND",
                "13": "VC", "14": "OUTPUTB", "15": "+Vi", "16": "VREF"})
    b.decap(u12, "15", "+12V")
    b.c("100n", "SG_VREF")
    b.c("1n", "SG_CT")
    b.r("22k", "SG_RT", "GND")
    b.r("330", "SG_DIS", "SG_CT")
    b.c("100n", "SG_SS")

    # ---------------------------------------------------------- bridge
    for leg, hin, lin in (("A", "SG_A", "SG_B"), ("B", "SG_B", "SG_A")):
        b.p.newrow()
        node = f"PRI_{leg}"
        u = b.part("C2968", "U", "IR2110", {
            "1": f"{leg}_LO", "2": "BR_RTN", "3": "+12V", "4": "NC", "5": "NC",
            "6": node, "7": f"{leg}_VB", "8": f"{leg}_HO", "9": "NC",
            "10": "NC", "11": "+12V", "12": hin, "13": "SD", "14": lin,
            "15": "GND", "16": "NC"},
            expect={"1": "LO", "2": "COM", "3": "VCC", "6": "VS", "7": "VB",
                    "8": "HO", "11": "VDD", "12": "HIN", "13": "SD",
                    "14": "LIN", "15": "VSS"})
        b.decap(u, "3", "+12V", "1u", gnd="BR_RTN")
        b.decap(u, "11", "+12V")
        b.part("C445494", "D", "ES1D", {"1": f"{leg}_VB", "2": "+12V"},
               expect={"1": "1", "2": "2"})
        b.c("1u100V", f"{leg}_VB", node)
        b.r("10", f"{leg}_HO", f"{leg}_HG")
        b.r("10", f"{leg}_LO", f"{leg}_LG")
        b.r("10k", f"{leg}_HG", node)
        b.r("10k", f"{leg}_LG", "BR_RTN")
        b.part("C2650", "Q", "IRFB4110",
               {"1": f"{leg}_HG", "2": "BUS", "3": node}, expect=fet)
        b.part("C2650", "Q", "IRFB4110",
               {"1": f"{leg}_LG", "2": node, "3": "BR_RTN"}, expect=fet)
    # DC-block bank: 2 x 50 uF 600 V PP film (Faratronic C3D, 4-lead), the
    # second one is in the later additions so refs stay stable. The C3D
    # 4-pin outline doubles each end lead across T (b = 20.3 mm), so pads at
    # the same P end are one electrode: footprint pads 1+2 sit at x = -18.75
    # and 3+4 at x = +18.75 (datasheet p.3 outline), so 1+2 = PRI_A and
    # 3+4 = PRI_AC.
    b.part("C783662", "C", "50uF 600V PP DC-block",
           {"1": "PRI_A", "2": "PRI_A", "3": "PRI_AC", "4": "PRI_AC"},
           expect={"1": "1", "2": "2", "3": "3", "4": "4"})
    b.r("2m", "BR_RTN", "GND")

    # ---------------------------------------------------------- trips
    b.p.newrow()
    b.r("10k", "+5V", "TRIP_N")
    b.c("100p", "TRIP_N")
    cmp_exp = {"1": "OUT", "2": "IN", "3": "IN", "4": "GND", "8": "VCC"}
    # U15A OVP: trips when HV_MON > OVP_TH. R_OVP 3.48k -> 2.1586 V, which is
    # 44.0 kV true: HV_MON reads 2 % low (hv-metering's 100k on DIV_LO,
    # 2.941 V at 60 kV). 48 kV after the lead shield: 1.37k (2.353 V).
    # U15B bus OVP, load-compensated: trips when BUSDIV > BOVP_TH, i.e.
    # BUS > 15.36 x (0.819 x REF + 0.181 x V(I_MON)) = 31.46 V + 0.278 V/mA.
    # Bounds HV to ~43.4 kV if HV_MON fails low (no part shared with it).
    u15 = b.part("C7955", "U", "LM393", {
        "1": "TRIP_N", "2": "HV_MON", "3": "OVP_TH", "4": "GND",
        "5": "BOVP_TH", "6": "BUSDIV", "7": "TRIP_N", "8": "+12V"},
        expect=cmp_exp)
    b.decap(u15, "8", "+12V")
    b.r("3.48k", "REF", "OVP_TH", label="R_OVP")
    b.r("22k", "OVP_TH", "GND")
    b.c("100n", "OVP_TH")
    b.r("158k", "BUS", "BUSDIV", label="R_BUSOVP")
    b.r("11k", "BUSDIV", "GND")
    b.c("10n", "BUSDIV")   # BOVP_TH network (22.1k, 100k, 10n): see the end
    # U16A bridge OCP (0.1 V on 2 mOhm = 50 A) | U16B hard OC (I_MON > 2.8 V)
    u16 = b.part("C7955", "U", "LM393", {
        "1": "TRIP_N", "2": "OCP_F", "3": "OCP_TH", "4": "GND",
        "5": "HOC_TH", "6": "IMON_H", "7": "TRIP_N", "8": "+12V"},
        expect=cmp_exp)
    b.decap(u16, "8", "+12V")
    b.r("1k", "OCP_K", "OCP_F")   # Kelvin: OCP_K ties to BR_RTN at R49
    b.c("1n", "OCP_F")
    b.r("24k", "REF", "OCP_TH")
    b.r("1k", "OCP_TH", "GND")
    b.r("10k", "I_MON", "IMON_H")
    b.r("10k", "IMON_H", "GND")
    b.r("11k", "REF", "HOC_TH")
    b.r("14k", "HOC_TH", "GND")
    # U17A aux UVLO (+12V < 10.6 V) | U17B spare, output off
    u17 = b.part("C7955", "U", "LM393", {
        "1": "TRIP_N", "2": "REF", "3": "UV_S", "4": "GND",
        "5": "REF", "6": "GND", "7": "NC", "8": "+12V"}, expect=cmp_exp)
    b.decap(u17, "8", "+12V")
    b.r("32.4k", "+12V", "UV_S")
    b.r("10k", "UV_S", "GND")

    # ---------------------------------------------------------- fault latch
    b.p.newrow()
    u18 = b.part("C19829592", "U", "74LVC1G14",
                 {"1": "NC", "2": "TRIP_N", "3": "GND", "4": "TRIP", "5": "+5V"},
                 expect={"2": "A", "3": "GND", "4": "Y", "5": "VCC"})
    b.decap(u18, "5", "+5V")
    nand = {"1": "A", "2": "B", "3": "GND", "4": "Y", "5": "VCC"}
    u19 = b.part("C8185", "U", "74LVC1G00",
                 {"1": "HV_EN", "2": "TRIP", "3": "GND", "4": "SET_N",
                  "5": "+5V"}, expect=nand)
    b.decap(u19, "5", "+5V")
    u20 = b.part("C458768", "U", "74LVC1G74", {
        "1": "GND", "2": "GND", "3": "Q_N", "4": "GND", "5": "FLT_Q",
        "6": "HV_EN", "7": "SET_N", "8": "+5V"},
        expect={"1": "CP", "2": "D", "4": "GND", "5": "Q", "6": "R",
                "7": "S", "8": "VCC"})
    b.decap(u20, "8", "+5V")
    u21 = b.part("C8185", "U", "74LVC1G00",
                 {"1": "HV_EN", "2": "Q_N", "3": "GND", "4": "SHUT",
                  "5": "+5V"}, expect=nand)
    b.decap(u21, "5", "+5V")
    b.nfet("FLT_Q", "FAULT_N")

    # ---------------------------------------------------------- J_CTRL, J_MON
    b.p.newrow()
    ctrl = {str(i): "GND" for i in (1, 4, 6, 10, *range(13, 21))}
    ctrl.update({"2": "+12V_F", "3": "HV_MON", "5": "I_MON_OUT",
                 "7": "SP_PWM", "8": "IL_PWM", "9": "FAULT_N",
                 "11": "EN_LED_A", "12": "EN_LED_K"})
    b.part("C492444", "J", "J_CTRL 2x10 IDC", ctrl)
    b.part("C475136", "J", "J_MON 4P 5.08", {
        "1": "MON_HV", "2": "MON_I", "3": "GND", "4": "NC"})

    # ------------------------------------- later additions (kept last so
    # every earlier ref stays where the placed board has it)
    b.p.newrow()
    b.r("121k", "BK_RAMP", "BK_VCC")       # LM5116 RRAMP (slope offset)
    b.r("22.1k", "REF", "BOVP_TH")         # bus OVP threshold from REF
    b.r("100k", "I_MON", "BOVP_TH")        # + 0.181 x V(I_MON)
    b.c("10n", "BOVP_TH")
    # Second enable channel: its LED is in series with U4's, and it holds the
    # IR2110 SD pins low. No single short on HV_EN_N, HV_EN or SHUT can keep
    # the bridge running with the LED loop open (SD is pulled up to +12V).
    b.part("C42379244", "U", "EL357N",
           {"1": "EN_LED_M", "2": "EN_LED_K", "3": "SD_E", "4": "SD"})
    b.r("10k", "+12V", "SD")
    b.c("1n", "SD")

    # ---------------------------------------------- rev2 (review fixes)
    b.p.newrow()
    # C1 second DC-block film cap
    b.part("C783662", "C", "50uF 600V PP DC-block",
           {"1": "PRI_A", "2": "PRI_A", "3": "PRI_AC", "4": "PRI_AC"},
           expect={"1": "1", "2": "2", "3": "3", "4": "4"})
    # C5: the latch also drops the IR2110 SD channel, through a part
    # separate from U21: U22's emitter returns through this FET, on only
    # while the latch is clear (Q_N high). 100k holds it off if U20 floats.
    b.nfet("Q_N", "SD_E")
    b.r("100k", "Q_N", "GND")
    # SF3: redundant pull-ups (an open one leaves the line pulled)
    b.r("10k", "+12V", "SD")
    b.r("10k", "+5V", "HV_EN_N")
    # SF10: local 100 nF 100 V at the LM5116 and LM5017 VIN pins
    b.decap(u11, "1", "+48V", "100n100V", role="reg_input")
    b.decap(u1, "2", "+48V", "100n100V", role="reg_input")
    # SF1: polymer bulk for ripple (6 on +48V, 6 on BUS; 3.1 A each)
    for _ in range(6):
        b.c("100u63Vp", "+48V")
    for _ in range(6):
        b.c("100u63Vp", "BUS")
    # SF4: buck gate resistors, 15 V gate-source zeners on all six FETs
    b.r("2.2", "BK_HO", "BK_HG")
    b.r("2.2", "BK_LO", "BK_LG")
    zen = {"1": "K", "2": "A"}
    for g, s_ in (("BK_HG", "BK_SW"), ("BK_LG", "BK_CS"),
                  ("A_HG", "PRI_A"), ("A_LG", "BR_RTN"),
                  ("B_HG", "PRI_B"), ("B_LG", "BR_RTN")):
        b.part("C129730", "D", "MMSZ5245B 15V", {"1": g, "2": s_}, expect=zen)
    # SF4: RC snubbers on both bridge nodes
    for node in ("PRI_A", "PRI_B"):
        b.r("4.7", node, f"{node}_SN")
        b.c("2n2_100V", f"{node}_SN", "BR_RTN")
    # bus bleeder: 2 x 4.7k 1 W -> 2.35k, 15 mA / 0.53 W at 35.2 V
    b.r("4.7k 1W", "BUS", "BUS_BL")
    b.r("4.7k 1W", "BUS_BL", "GND")
    # C3/SF2: Kelvin net ties at the two shunts
    b.part("Device:NetTie_2", "NT", "NetTie BK_CSG", {"1": "BK_CSG", "2": "GND"},
           footprint="NetTie:NetTie-2_SMD_Pad0.5mm")
    b.part("Device:NetTie_2", "NT", "NetTie OCP_K", {"1": "OCP_K", "2": "BR_RTN"},
           footprint="NetTie:NetTie-2_SMD_Pad0.5mm")

    # ---------------------------------------------------------- rails
    b.p.newrow()
    x, y = b.p.x0, b.p.y + 10.16
    for net in ("GND", "+48V", "+12V", "+5V"):
        sh.power_flag(net, at=(x, y), sym=POWER[net], flag=True)
        x += 25.4
    for net in ("BUS", "BK_SW", "BK_VCC", "REF", "AUX_VCC"):
        sh.power_flag(net, at=(x, y), sym=None, flag=True)
        x += 25.4
    sh.named_resistors = b.named
    return sh


def main(argv=None) -> int:
    out_dir = Path(argv[0]) if argv else HERE.parents[1]
    try:
        sh = build()
        sch = sh.save(out_dir)
        sh.emit_decoupling(out_dir / "decoupling.json")
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"script": "gen.root", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.root", "status": "pass",
                      "root": str(sch),
                      "named": sh.named_resistors,
                      "decoupling_associations": len(sh.decoupling)},
                     indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
