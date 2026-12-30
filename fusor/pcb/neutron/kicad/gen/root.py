"""neutron root (only) sheet.

Function: 12 V in on J1 (XH-4: +12 V, GND, NEUTRON_PULSE, GM_PULSE).
  * Main bias: UC3843 boost (52 kHz, 1 mH, 800 V FET) to VB1 (<= 390 V,
    OVP through the UC3843 FB pin), a 5-stage Cockcroft-Walton from the
    switch node to HVRAW = 6 x VB1, regulated by an MCP6001 error amp
    on a 1.2 GOhm divider (16 x 75 MOhm 1206) whose bottom leg is 1.5 MOhm
    plus a 2 MOhm 25-turn trimmer: 0.86 - 2.0 kV.  The error amp pulls
    the UC3843 COMP pin down through a diode.  Two RC ripple stages
    (10 MOhm + 1 nF 3 kV each) and 200 MOhm (2 x 100 MOhm 3 kV) to the
    anode: <= 10 uA into a short at 2 kV.  Independent bleeder
    5 x 20 MOhm 3 kV from HVRAW to GND.
  * He-3/BF3 channel: 3.3 nF 3 kV PP film coupling cap off the anode,
    90 V GDT from CPL to ground, 2.2k MELF + BAV199 input clamp,
    TLC2272A charge amp (10 pF || 100 MOhm), CR-RC shaper
    (tau 1 us / 1.03 us, gain 47; peak ~3.75 us after the edge, set by the TLC2272A bandwidth), LM393
    comparator with a 25-turn threshold trimmer between VMID and 100k
    (VMID-0.52 V .. VMID), 74LVC1G123 retriggerable stretcher (22 us
    holdoff), 33 Ohm back-termination.
  * GM channel: second UC3843 boost to VB2 (<= 316 V OVP), a voltage
    doubler to GMRAW, its own MCP6001 on a 375 MOhm divider: 337-523 V,
    1 MOhm + 2.2 nF 2 kV film filter, 4 x 1.2 MOhm anode resistor
    (4.8 MOhm), 10 pF 3 kV pick-off into LM393 unit B (4.7 MOhm
    hysteresis, BAT54S clamp), second 74LVC1G123 (100 us holdoff).

Refs are numbered here in creation order per prefix; kicad/gen/refs.json
maps each role to its ref for layout.py.  Pins are given by the pulled
symbols' pin names (resolved from lib/aiee.kicad_sym by LCSC code).

Rebuild:
  eval "$(~/modules/pcb-flow/bin/pcb-flow env)"
  PYTHONPATH=$HWDE_MODULE/scripts:$HWDE_MODULE/scripts/lib $HWDE_PY kicad/gen/root.py
"""
from __future__ import annotations

import contextlib
import io
import json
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

NAME = "neutron"


def parse_lib(path: Path) -> dict:
    """LCSC code -> {sym, fp, pins: {name: number}, nums: set}."""
    text = path.read_text()
    out = {}
    starts = [m.start() for m in re.finditer(r'^  \(symbol "', text, re.M)]
    starts.append(len(text))
    for a, b in zip(starts, starts[1:]):
        body = text[a:b]
        name = re.match(r'  \(symbol "([^"]+)"', body).group(1)
        lcsc = re.search(r'"LCSC Part"\s*"([^"]*)"', body)
        fp = re.search(r'"Footprint"\s*"([^"]*)"', body)
        pins = re.findall(r'\(name "([^"]*)".*?\(number "([^"]*)"', body,
                          re.S)
        if not lcsc:
            continue
        out[lcsc.group(1)] = {
            "sym": "aiee:" + name, "fp": fp.group(1) if fp else None,
            "pins": {nm: n for nm, n in pins},
            "nums": {n for _, n in pins}}
    return out


PARTS = parse_lib(LIB)

# --- LCSC codes ------------------------------------------------------------
UC3843, FET, US1M = "C16414", "C411398", "C412437"
TL072, LM393, MCP6002, LVC123 = "C6961", "C67470", "C7377", "C123302"
MCP6001 = "C116490"
# rework parts (review C2/C3/S1/S2/S11/minor)
TLC2272A, BAV199, BAT54S, GDT90 = "C146678", "C145516", "C47546", "C9235"
R2K2_MELF, R75M1206, R20M3K = "C2979786", "C784255", "C2779503"
C3N3_3KV_FILM, C2N2_2KV_FILM = "C37635236", "C3019067"
R47K_0603, C22P = "C25819", "C91701"
L78L05, XC6206, BAV99 = "C347258", "C5446", "C2500"
D1N4148, SS14, SMAJ15A, IND1M, XH4 = "C81598", "C2480", "C86819", \
    "C168102", "C144395"
C1N1KV, C10N630, C1N3KV, C10P3KV, C2N2KV = "C1941", "C76989", "C249176", \
    "C694205", "C249167"
C10P, C47P, C1N0G, C3N3, C470P, C10N, C100N, C1U, C10U, C47U = (
    "C91367", "C94904", "C1636", "C107088", "C1620", "C100042", "C14663",
    "C5673", "C9807", "C4747958")
R100M3K, R10M3K, R1M3K, R100M1206, R100M0805 = (
    "C2073729", "C2095568", "C2765412", "C59781", "C169373")
R4M7_1206, R1M2_1206, R10_1206 = "C2933710", "C22107", "C17903"
R0603 = {"10": "C22859", "22": "C23345", "33": "C23140", "1k": "C21190",
         "4.7k": "C23162", "10k": "C25804", "15k": "C22809", "20k": "C4184",
         "22k": "C31850", "27k": "C22967", "33k": "C4216", "75k": "C23242",
         "91k": "C23265", "100k": "C25803", "1.5M": "C4172",
         "1.8M": "C137772", "4.7M": "C2930153"}
TRIM2M, TRIM10K, TRIM1M = "C49190461", "C118954", "C118944"

PREFIX_ORDER = ["J", "H", "U", "Q", "D", "L", "RV", "R", "C"]


class Board:
    def __init__(self):
        self.sh = schlib.Sheet(NAME, title="neutron: He-3/BF3 + GM front end",
                               pwr_base=100)
        self.count: dict[str, int] = {}
        self.refs: dict[str, str] = {}
        self.parts: list[dict] = []
        self.cell = 0

    def _at(self, wide: bool):
        cols = 10
        if wide and self.cell % cols == cols - 1:
            self.cell += 1
        col, row = self.cell % cols, self.cell // cols
        self.cell += 2 if wide else 1
        return (25.4 + col * 50.8 + (25.4 if wide else 0), 25.4 + row * 30.48)

    def _ref(self, prefix: str) -> str:
        self.count[prefix] = self.count.get(prefix, 0) + 1
        return f"{prefix}{self.count[prefix]}"

    def add(self, role: str, prefix: str, lcsc: str | None, value: str,
            nets: dict, lib_id: str | None = None, fp: str | None = None,
            wide: bool = False):
        if role in self.refs:
            raise ValueError(f"duplicate role {role}")
        ref = self._ref(prefix)
        self.refs[role] = ref
        if lcsc is not None:
            if lcsc not in PARTS:
                raise KeyError(f"{role}: {lcsc} not in {LIB.name}")
            info = PARTS[lcsc]
            lib_id = info["sym"]
            fp = info["fp"]
            pinmap = {}
            expect = {}
            for k, net in nets.items():
                if k in info["pins"]:
                    num = info["pins"][k]
                    expect[num] = k
                elif k in info["nums"]:
                    num = k
                else:
                    raise KeyError(f"{role} {lcsc}: no pin {k!r} "
                                   f"(have {sorted(info['pins'])})")
                pinmap[num] = net
        else:
            pinmap, expect = dict(nets), None
        self.sh.add_component(lib_id, ref, value, at=self._at(wide),
                              footprint=fp, expect=expect or None)
        self.sh.wire_pins(ref, pinmap)
        self.parts.append({"role": role, "ref": ref, "lcsc": lcsc,
                           "value": value, "nets": pinmap})
        return ref

    # two-pin helpers
    def r(self, role, lcsc, value, a, b):
        return self.add(role, "R", lcsc, value, {"1": a, "2": b})

    def c(self, role, lcsc, value, a, b):
        return self.add(role, "C", lcsc, value, {"1": a, "2": b})

    def d(self, role, lcsc, value, anode, cathode):
        info = PARTS[lcsc]["pins"]
        kname = "K" if "K" in info else "C"
        return self.add(role, "D", lcsc, value, {"A": anode, kname: cathode})


def boost(b: Board, n: int, ovp_lo: str, ovp_lo_val: str, ovp_hi: int):
    """UC3843 boost number n (1 main, 2 GM) to VB<n>."""
    s = str(n)
    COMP, FB, IS, RTCT = f"COMP{s}", f"FB{s}", f"ISENSE{s}", f"RTCT{s}"
    OUT, VREF, GATE, SW, CS, VB = (f"OUT{s}", f"VREF{s}", f"GATE{s}",
                                   f"SW{s}", f"CS{s}", f"VB{s}")
    b.add(f"b{s}.u", "U", UC3843, "UC3843B",
          {"COMP": COMP, "VFB": FB, "CS": IS, "RT/CT": RTCT, "GND": "GND",
           "OUTPUT": OUT, "VCC": "+12", "VREF": VREF}, wide=True)
    b.c(f"b{s}.cvcc", C100N, "100n", "+12", "GND")
    b.c(f"b{s}.cvcc2", C10U, "10u 25V", "+12", "GND")
    b.c(f"b{s}.cvref", C100N, "100n", VREF, "GND")
    b.r(f"b{s}.rt", R0603["10k"], "10k", VREF, RTCT)
    b.c(f"b{s}.ct", C3N3, "3.3n", RTCT, "GND")
    b.c(f"b{s}.ccomp", C10N, "10n", COMP, FB)
    b.d(f"b{s}.dor", D1N4148, "1N4148W", COMP, f"EA{s}_OUT")
    # Vb over-voltage divider into FB (internal EA, 2.5 V)
    taps = [VB] + [f"OV{s}{chr(65 + i)}" for i in range(ovp_hi - 1)] + [FB]
    for i in range(ovp_hi):
        b.r(f"b{s}.rov{i + 1}", R4M7_1206, "4.7M 1206", taps[i], taps[i + 1])
    b.r(f"b{s}.rovlo", R0603[ovp_lo], ovp_lo_val, FB, "GND")
    # current sense and gate
    b.r(f"b{s}.ris", R0603["1k"], "1k", CS, IS)
    b.c(f"b{s}.cis", C470P, "470p", IS, "GND")
    b.r(f"b{s}.rsense", R10_1206, "10 1206", CS, "GND")
    b.r(f"b{s}.rg", R0603["22"], "22", OUT, GATE)
    b.r(f"b{s}.rgs", R0603["10k"], "10k", GATE, "GND")
    b.add(f"b{s}.q", "Q", FET, "STD3NK80ZT4",
          {"G": GATE, "D": SW, "S": CS})
    b.add(f"b{s}.l", "L", IND1M, "1mH", {"1": "+12", "2": SW})
    b.d(f"b{s}.d", US1M, "US1M", SW, VB)
    b.c(f"b{s}.cvb", C10N630, "10n 630V", VB, "GND")


def build() -> Board:
    b = Board()

    # --- connectors and pads
    b.add("j.ctl", "J", XH4, "J_CTL XH-4",
          {"1": "+12_IN", "2": "GND", "3": "NEUTRON_PULSE", "4": "GM_PULSE"})
    tp_fp = "TestPoint:TestPoint_THTPad_D4.0mm_Drill2.0mm"
    b.add("j.anode", "J", None, "SHV centre (ANODE)", {"1": "ANODE"},
          lib_id="Connector:TestPoint", fp=tp_fp)
    b.add("j.shield", "J", None, "SHV shield (GND)", {"1": "GND"},
          lib_id="Connector:TestPoint", fp=tp_fp)
    b.add("j.gma", "J", None, "GM anode", {"1": "GM_ANODE"},
          lib_id="Connector:TestPoint", fp=tp_fp)
    b.add("j.gmk", "J", None, "GM cathode (GND)", {"1": "GND"},
          lib_id="Connector:TestPoint", fp=tp_fp)
    for i in range(4):
        b.add(f"h{i + 1}", "H", None, "M3", {},
              lib_id="Mechanical:MountingHole",
              fp="MountingHole:MountingHole_3.2mm_M3")

    # --- input protection and rails
    b.d("p.drev", SS14, "SS14", "+12_IN", "+12")
    b.d("p.tvs", SMAJ15A, "SMAJ15A", "GND", "+12")
    b.c("p.cbulk", C47U, "47u 25V", "+12", "GND")
    b.c("p.cin", C10U, "10u 25V", "+12", "GND")
    b.add("p.u5v", "U", L78L05, "78L05", {"IN": "+12", "OUT": "+5V",
                                          "GND": "GND"})
    b.c("p.c5in", C1U, "1u", "+12", "GND")
    b.c("p.c5out", C1U, "1u", "+5V", "GND")
    b.add("p.u3v3", "U", XC6206, "XC6206 3.3V",
          {"Vin": "+5V", "Vout": "+3V3", "GND": "GND"})
    b.c("p.c33in", C1U, "1u", "+5V", "GND")
    b.c("p.c33out", C1U, "1u", "+3V3", "GND")
    b.r("p.ra", R0603["10"], "10", "+12", "+12A")
    b.c("p.ca", C10U, "10u 25V", "+12A", "GND")

    # --- main boost and CW
    boost(b, 1, "91k", "91k", 3)
    a_nodes = ["SW1"] + [f"CWA{k}" for k in range(1, 6)]
    b_nodes = ["VB1"] + [f"CWB{k}" for k in range(1, 5)] + ["HVRAW"]
    for k in range(1, 6):
        b.c(f"cw.ca{k}", C1N1KV, "1n 1kV", a_nodes[k - 1], a_nodes[k])
        b.c(f"cw.cb{k}", C1N1KV, "1n 1kV", b_nodes[k - 1], b_nodes[k])
        b.d(f"cw.dx{k}", US1M, "US1M", b_nodes[k - 1], a_nodes[k])
        b.d(f"cw.dy{k}", US1M, "US1M", a_nodes[k], b_nodes[k])

    # --- main regulation: 16 x 75M to TAP1, 1.5M + 2M trimmer to GND.
    # 75M keeps each 200 V 1206 at <= 146 V at the 2.34 kV OVP (review S2);
    # rd1-rd12 keep their refs, rd13-rd16 are appended at the end.
    dv = ["HVRAW"] + [f"DV{k}" for k in range(1, 16)] + ["TAP1"]
    for k in range(12):
        b.r(f"rg.rd{k + 1}", R75M1206, "75M 1206", dv[k], dv[k + 1])
    b.r("rg.rb", R0603["1.5M"], "1.5M", "TAP1", "RB1")
    b.add("rg.rv", "RV", TRIM2M, "2M 25T (HV SET)",
          {"1": "RB1", "2": "GND", "3": "GND"})
    # one single op-amp per divider so each tap node is a few mm long
    # (review S8): U4 sits at the main divider foot, the GM unit (appended
    # below) at the GM divider foot with its own REF2 from VREF2.
    b.add("rg.u", "U", MCP6001, "MCP6001",
          {"VIN-": "TAP1", "VIN+": "REF", "VOUT": "EA1_OUT",
           "VDD": "+5V", "VSS": "GND"})
    b.c("rg.cu", C100N, "100n", "+5V", "GND")
    # PI: Kp = 4.7M / R_tap (~1.5-3 M) and a zero at 21 rad/s, below the
    # ~20 Hz crossover set by the CW ladder's ~0.1 s output pole
    # (sim/bias_*.cir).  A 100k/100n PI here sat as a double integrator.
    b.r("rg.rpi1", R0603["4.7M"], "4.7M", "EA1_OUT", "PI1")
    b.c("rg.cpi1", C10N, "10n", "PI1", "TAP1")
    b.r("rg.rpi2", R0603["4.7M"], "4.7M", "EA2_OUT", "PI2")
    b.c("rg.cpi2", C10N, "10n", "PI2", "TAP2")
    b.r("rg.rref1", R0603["10k"], "10k", "VREF1", "REF")
    b.r("rg.rref2", R0603["10k"], "10k", "REF", "GND")
    b.c("rg.cref", C100N, "100n", "REF", "GND")

    # --- ripple filter and anode feed
    b.r("hf.r1", R10M3K, "10M 3kV 2512", "HVRAW", "HVF1")
    b.c("hf.c1", C1N3KV, "1n 3kV", "HVF1", "GND")
    b.r("hf.r2", R10M3K, "10M 3kV 2512", "HVF1", "HVF2")
    b.c("hf.c2", C1N3KV, "1n 3kV", "HVF2", "GND")
    b.r("hf.rl1", R100M3K, "100M 3kV 2512", "HVF2", "HVL")
    b.r("hf.rl2", R100M3K, "100M 3kV 2512", "HVL", "ANODE")

    # --- He-3/BF3 signal chain
    # C31: PP film 3 kV (review C3: no Y5P on the signal path).
    # R32: 2.2k MELF 0207 pulse-rated (C2); the arc GDT is appended below.
    # D15: BAV199 low-leakage clamp, U5: TLC2272A (Vos <= 0.95 mV, S11).
    b.c("sg.ccpl", C3N3_3KV_FILM, "3.3n 3kV PP film", "ANODE", "CPL")
    b.r("sg.rin", R2K2_MELF, "2.2k MELF 0207", "CPL", "CSA_IN")
    b.add("sg.dclamp", "D", BAV199, "BAV199", {"1": "GND", "2": "+12A",
                                              "3": "CSA_IN"})
    b.add("sg.u", "U", TLC2272A, "TLC2272A",
          {"IN1-": "CSA_IN", "IN1+": "VMID", "OUT1": "CSA_OUT",
           "IN2-": "SH_IN", "IN2+": "VMID", "OUT2": "SHAPED",
           "VDD+": "+12A", "VDD-GND": "GND"}, wide=True)
    b.c("sg.cu", C100N, "100n", "+12A", "GND")
    b.c("sg.cf", C10P, "10p C0G", "CSA_OUT", "CSA_IN")
    b.r("sg.rf", R100M0805, "100M 0805", "CSA_OUT", "CSA_IN")
    b.c("sg.cd", C1N0G, "1n C0G", "CSA_OUT", "SH_D")
    b.r("sg.rd", R0603["1k"], "1k", "SH_D", "SH_IN")
    # shaper gain 47 (was 22) for offset margin at 34 fC (S11); tau 1.03 us
    b.r("sg.rsf", R47K_0603, "47k", "SHAPED", "SH_IN")
    b.c("sg.csf", C22P, "22p C0G", "SHAPED", "SH_IN")
    b.r("sg.rm1", R0603["10k"], "10k", "+12A", "VMID")
    b.r("sg.rm2", R0603["10k"], "10k", "VMID", "GND")
    b.c("sg.cm", C10U, "10u 25V", "VMID", "GND")

    # --- comparators
    b.add("cmp.u", "U", LM393, "LM393",
          {"1IN-": "SHAPED", "1IN+": "THR", "1OUT": "CMP1",
           "2IN+": "GMP", "2IN-": "GTHR", "2OUT": "CMP2",
           "VCC": "+12A", "GND": "GND"}, wide=True)
    b.c("cmp.cu", C100N, "100n", "+12A", "GND")
    # threshold hangs off VMID so it tracks the shaper baseline:
    # VMID - 10k trimmer - 100k - GND gives VMID-0.52 V .. VMID (21 mV/turn)
    b.add("cmp.rv", "RV", TRIM10K, "10k 25T (THRESHOLD)",
          {"1": "VMID", "2": "THR", "3": "THR_L"})
    b.r("cmp.rtl", R0603["100k"], "100k", "THR_L", "GND")
    b.r("cmp.rhys", R0603["4.7M"], "4.7M", "CMP1", "THR")
    b.r("cmp.rpu1", R0603["10k"], "10k", "+3V3", "CMP1")
    # GM pick-off: 10 pF 3 kV against 470 pF forms a 1:48 divider so a
    # 20-120 V anode step lands at GMP (2.5 V rest) without going below
    # ground; the BAV99 only catches larger steps.  Threshold 2.13 V.
    b.r("cmp.rgt1", R0603["27k"], "27k", "+5V", "GTHR")
    b.r("cmp.rgt2", R0603["20k"], "20k", "GTHR", "GND")
    b.c("cmp.cgm", C470P, "470p", "GMP", "GND")
    b.r("cmp.rgp1", R0603["100k"], "100k", "+5V", "GMP")
    b.r("cmp.rgp2", R0603["100k"], "100k", "GMP", "GND")
    # Schottky pair keeps GMP above -0.3 V (LM393 input limit)
    b.add("cmp.dgm", "D", BAT54S, "BAT54S", {"1": "GND", "2": "+5V",
                                            "3": "GMP"})
    b.c("cmp.cpk", C10P3KV, "10p 3kV", "GM_ANODE", "GMP")
    b.r("cmp.rpu2", R0603["10k"], "10k", "+3V3", "CMP2")

    # --- stretchers
    for n, (a_in, b_in, out) in enumerate(
            [("GND", "CMP1", "NEUTRON_PULSE"), ("CMP2", "+3V3", "GM_PULSE")],
            start=1):
        s = str(n)
        b.add(f"st{s}.u", "U", LVC123, "74LVC1G123",
              {"#A": a_in, "B": b_in, "#CLR": "+3V3", "GND": "GND",
               "Q": f"Q{s}", "CEXT": f"CX{s}", "REXT/CEXT": f"RCX{s}",
               "VCC": "+3V3"}, wide=True)
        b.c(f"st{s}.cu", C100N, "100n", "+3V3", "GND")
        # retriggerable holdoff (S3/S4): 22 us neutron, 100 us GM
        rt = "22k" if s == "1" else "100k"
        b.r(f"st{s}.rt", R0603[rt], rt, "+3V3", f"RCX{s}")
        b.c(f"st{s}.ct", C1N0G, "1n C0G", f"CX{s}", f"RCX{s}")
        b.r(f"st{s}.rbt", R0603["33"], "33", f"Q{s}", out)

    # --- GM bias: boost 2, doubler, regulation, filter, anode resistor
    boost(b, 2, "75k", "75k", 2)
    b.c("gm.cp", C1N1KV, "1n 1kV", "SW2", "GA1")
    b.d("gm.d1", US1M, "US1M", "VB2", "GA1")
    b.d("gm.d2", US1M, "US1M", "GA1", "GMRAW")
    b.c("gm.cs", C1N1KV, "1n 1kV", "GMRAW", "VB2")
    # 5 x 75M (gm.rd5 appended below): <= 105 V per 1206 at 523 V (S2)
    gd = ["GMRAW", "GD1", "GD2", "GD3", "GD4", "TAP2"]
    for k in range(4):
        b.r(f"gm.rd{k + 1}", R75M1206, "75M 1206", gd[k], gd[k + 1])
    b.r("gm.rb", R0603["1.8M"], "1.8M", "TAP2", "RB2")
    b.add("gm.rv", "RV", TRIM1M, "1M 25T (GM SET)",
          {"1": "RB2", "2": "GND", "3": "GND"})
    b.r("gm.rf", R1M3K, "1M 3kV 2512", "GMRAW", "GMF")
    b.c("gm.cf", C2N2_2KV_FILM, "2.2n 2kV PP film", "GMF", "GND")
    ga = ["GMF", "GR1", "GR2", "GR3", "GM_ANODE"]
    for k in range(4):
        b.r(f"gm.ra{k + 1}", R1M2_1206, "1.2M 1206", ga[k], ga[k + 1])

    # --- rework parts, appended so earlier refs keep their numbers
    for k in range(12, 16):
        b.r(f"rg.rd{k + 1}", R75M1206, "75M 1206", dv[k], dv[k + 1])
    b.r("gm.rd5", R75M1206, "75M 1206", gd[4], gd[5])
    # independent bleeder HVRAW -> GND, 5 x 20M 3 kV (S1): on HVRAW, not
    # HVF2, so it is not a divider against the 20M filter outside the loop
    bl = ["HVRAW", "BL1", "BL2", "BL3", "BL4", "GND"]
    for k in range(5):
        b.r(f"bl.r{k + 1}", R20M3K, "20M 3kV 2512", bl[k], bl[k + 1])
    # arc clamp CPL -> CSA ground ahead of R32 (C2)
    b.add("sg.gdt", "D", GDT90, "GDT 90V", {"1": "CPL", "2": "GND"})
    # GM comparator hysteresis, ~35 mV (S3)
    b.r("cmp.rhys2", R0603["4.7M"], "4.7M", "CMP2", "GMP")
    # GM error amp at the GM divider foot, next to U9 (review S8)
    b.add("gm.u", "U", MCP6001, "MCP6001",
          {"VIN-": "TAP2", "VIN+": "REF2", "VOUT": "EA2_OUT",
           "VDD": "+5V", "VSS": "GND"})
    b.c("gm.cu", C100N, "100n", "+5V", "GND")
    b.r("gm.rref1", R0603["10k"], "10k", "VREF2", "REF2")
    b.r("gm.rref2", R0603["10k"], "10k", "REF2", "GND")
    b.c("gm.cref", C100N, "100n", "REF2", "GND")

    # rails that enter on passive pins
    y = 25.4 + (b.cell // 10 + 2) * 30.48
    for i, net in enumerate(["+12_IN", "+12", "+12A", "+5V", "+3V3",
                             "GND"]):
        b.sh.power_flag(net, at=(25.4 + i * 25.4, y), sym=None, flag=True)
    return b


def main(argv=None) -> int:
    out_dir = Path(argv[0]) if argv else HERE.parents[1]
    try:
        b = build()
        sch = b.sh.save(out_dir)
        b.sh.emit_decoupling(out_dir / "decoupling.json")
    except Exception as exc:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print(json.dumps({"script": "gen.root", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    (HERE.parent / "refs.json").write_text(json.dumps(b.refs, indent=1))
    (HERE.parent / "parts_used.json").write_text(
        json.dumps(b.parts, indent=1))
    print(json.dumps({"script": "gen.root", "status": "pass",
                      "root": str(sch), "parts": len(b.parts)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
