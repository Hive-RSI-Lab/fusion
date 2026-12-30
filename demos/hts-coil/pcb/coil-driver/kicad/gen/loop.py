"""coil-driver loop sheet: setpoint DAC, two current loops, Q3 driver, clamps.

Blocks (architecture/blocks.md, sheets.md "loop"):
  U401 MCP4725 (A0 low, I2C 0x60) on +3V3_A, 100 nF + 10 uF on VDD,
       R401/R402 2.2k I2C pull-ups to +3V3_A.
  R403 1k series DAC_VOUT -> DAC_OUT; Q401 (2N7002) clamps DAC_OUT to GND
       while CLAMP_G is high. DAC_VOUT (before R403 and the clamp) is the
       sheet pin for safety SP_ZERO: the clamp holds DAC_OUT at 16 mV while
       tripped, so sensing DAC_OUT would read "zero" at any DAC code.
  Per channel x = 1, 2: R40x 43.2k / 1.0k 0.1 % divider from DAC_OUT, the
       1.0k returning to Sx_N (shunt Kelvin low end), so SETx sits at
       Sx_N + 0..71.4 mV. OPA2188 (U402, +12V_A) integrates SETx - Sx_P:
       +IN = SETx, -IN = Sx_P through 1k, feedback 1k + 47 nF (integrator
       with a zero at 3.4 kHz; 10 nF gave 36 deg phase margin and 34 %
       overshoot at 45 A in kicad/sims/u402_loop.cir, 47 nF gives 64-66
       deg and <= 5.5 %). The summing node INNx reaches the amp pin
       through R422/R423 1k (INMx), which holds the -IN pin current to
       about 2 mA when the input clamp diodes conduct on a trip or a
       step (5.67 mA without it; 5 mA limit). Output -> 100R gate stopper -> Qx gate
       (off board, J_GATE). 10k gate-source pull-down and 15 V zener on
       Qx G/Qx S; Q402/Q403 clamp Qx gate to GND while CLAMP_G is high.
       C408/C409 100 nF Qx S - GND are DNP footprints (source bypass).
       Anti-windup: R420/R421 1M from CLAMP_G to INN1/INN2. While CLAMP_G
       is high (about 9.5-10 V) each puts about 10 uA into the inverting
       node, which flows out through the 1k to Sx_P and lifts -IN about
       10 mV over Sx_P: far over the clamped setpoint (<= 0.38 mV), so the
       integrator runs its output down to the GND rail instead of winding
       up to +12 V into the gate clamp (OPA2188 ISC 18 mA typ, both amps
       of one package). Armed, CLAMP_G sits at about 4 mV and the 1M adds
       (V_INN - V_CLAMP_G) x 1k / 1M <= 0.2 mV of setpoint error (0.24 %
       of the 71.4 mV full scale with Sx_N up to 0.1 V over GND).
  Q404 (2N7002) CLAMP_G inverter: gate = ARMED (safety latch Q), drain =
       CLAMP_G with R416 100k pull-up to +12V, so the clamps are on by
       default and while +12V rises.
  U403 UCC27517 on +12V, 100 nF + 1 uF on VDD, IN+ = ARMED (R417 10k
       pull-down), IN- = GND (non-inverting). OUT -> R418 10R -> Q3G,
       R419 10k Q3G - GND.
  Coil current never crosses this board: only gate drive and Kelvin sense.

Interface nets (sheets.md) as hierarchical pins: I2C_SDA, I2C_SCL,
S1_P, S1_N, S2_P, S2_N, DAC_VOUT, ARMED, Q1G, Q2G, Q3G, Q1S, Q2S
(CLAMP_G is sheet-local: made by Q404 here, used only here).
Rails GND, +3V3_A, +12V_A, +12V are global power symbols (driven on the
power sheet; no PWR_FLAG here).
Local nets: DAC_OUT, SET1/2, INN1/2, INM1/2, COMP1/2, OUT1/2, Q3_DRV.

Refdes range 401-499, #PWR0401 up (pwr_base=401). Values and their checks:
design/calcs.d/loop.yaml. Library symbols are found by LCSC part number in
lib/aiee.kicad_sym, so a renamed symbol does not break the build.

Rebuild flat: python kicad/gen/loop.py OUT_DIR [PROJECT_DIR]
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/modules/pcb-flow/scripts"))

import schlib  # noqa: E402

BOARD = Path(__file__).resolve().parents[2]
LIB = BOARD / "lib" / "aiee.kicad_sym"

# role -> (value, LCSC part); lib_id is looked up by LCSC at build time
PARTS = {
    "DAC": ("MCP4725A0T-E/CH", "C144198"),
    "OPAMP": ("OPA2188AIDR", "C17271"),
    "GDRV": ("UCC27517DBVR", "C99395"),
    "NMOS": ("2N7002", "C8545"),
    "ZENER": ("BZT52C15", "C2104"),
    "R1K_01": ("1.0k 0.1%", "C20617888"),
    "R43K2_01": ("43.2k 0.1%", "C2989349"),
    "R2K2": ("2.2k", "C4190"),
    "R1K": ("1k", "C21190"),
    "R10K": ("10k", "C25804"),
    "R100K": ("100k", "C25803"),
    "R100": ("100", "C22775"),
    "R10": ("10", "C22859"),
    "R1M": ("1M", "C22935"),
    "C100N": ("100nF", "C14663"),
    "C1U": ("1uF", "C15849"),
    "C10U": ("10uF", "C15850"),
    "C47N": ("47nF", "C1622"),
}

# interface nets (sheets.md) -> hierarchical label shape
HIER = [
    ("I2C_SDA", "bidirectional"), ("I2C_SCL", "input"),
    ("S1_P", "input"), ("S1_N", "input"),
    ("S2_P", "input"), ("S2_N", "input"),
    # CLAMP_G stays sheet-local: Q404 makes it here and only loop parts use it
    ("DAC_VOUT", "output"), ("ARMED", "input"),
    ("Q1G", "output"), ("Q2G", "output"), ("Q3G", "output"),
    ("Q1S", "passive"), ("Q2S", "passive"),
]

DAC_EXPECT = {"1": "VOUT", "2": "VSS", "3": "VDD", "4": "SDA", "5": "SCL",
              "6": "A0"}
OPA_EXPECT = {"1": "OUTA", "2": "INA-", "3": "INA+", "4": "V-",
              "5": "INB+", "6": "INB-", "7": "OUTB", "8": "V+"}
GDRV_EXPECT = {"1": "VDD", "2": "GND", "3": "IN+", "4": "IN-", "5": "OUT"}
FET_EXPECT = {"1": "G", "2": "S", "3": "D"}
DIODE_EXPECT = {"1": "K", "2": "A"}


def _register_libs() -> None:
    """The board's aiee library, for a flat build with no sym-lib-table
    beside it."""
    cache = schlib.ksa.get_symbol_cache()
    with schlib._quiet():
        if LIB.is_file() and not schlib._known_lib("aiee"):
            cache.add_library_path(str(LIB))


def _lib_index() -> dict:
    """LCSC part -> aiee symbol name, from the board library."""
    text = LIB.read_text(encoding="utf-8")
    out = {}
    for block in re.split(r'\n  \(symbol\s+"', text)[1:]:
        name = block.split('"', 1)[0]
        m = re.search(r'\(property\s+"LCSC Part"\s+"([^"]*)"', block)
        if m:
            out.setdefault(m.group(1), name)
    return out


def _parts() -> dict:
    """role -> (lib_id, value, lcsc). Raises if a part is not in the lib."""
    idx = _lib_index()
    missing = [f"{role} {lcsc}" for role, (_, lcsc) in PARTS.items()
               if lcsc not in idx]
    if missing:
        raise LookupError("not in lib/aiee.kicad_sym: " + ", ".join(missing))
    return {role: (f"aiee:{idx[lcsc]}", value, lcsc)
            for role, (value, lcsc) in PARTS.items()}


def _lcsc(sh, ref, lcsc):
    sh.sch.components.get(ref).set_property("LCSC Part", lcsc)


def _two_pin(sh, part, ref, at, pins, rotation=0, expect=None):
    lib_id, value, lcsc = part
    sh.add_component(lib_id, ref, value, at=at, rotation=rotation,
                     fields={"LCSC Part": lcsc}, expect=expect)
    sh.wire_pins(ref, pins)


def _fet(sh, P, ref, at, g, d, s="GND"):
    lib_id, value, lcsc = P["NMOS"]
    sh.add_component(lib_id, ref, value, at=at, fields={"LCSC Part": lcsc},
                     expect=FET_EXPECT)
    sh.wire_pins(ref, {"1": g, "2": s, "3": d})


def _dec(cap, pin, rail, part):
    return {"cap": cap, "pin": pin, "rail": rail, "value": part[1],
            "lib_id": part[0], "_lcsc": part[2]}


def _ic(sh, ref, part, at, pins, expect, decoupling, caps_at):
    lib_id, value, lcsc = part
    sh.place_ic_with_decoupling(
        ref, lib_id, value, at=at, pins=pins, expect=expect,
        decoupling=[{k: v for k, v in e.items() if k != "_lcsc"}
                    for e in decoupling],
        caps_at=caps_at, caps_dx=25.4)
    _lcsc(sh, ref, lcsc)
    for ent in decoupling:
        _lcsc(sh, ent["cap"], ent["_lcsc"])


def _channel(sh, P, n, y, refs):
    """One current loop: integrator, gate stopper, pull-down, zener,
    gate clamp, DNP source bypass, anti-windup 1M.
    refs = (Rin, Rz, C, Rg, Rgs, D, Q, Cs, Raw, Rpin)."""
    rin, rz, cint, rg, rgs, dz, qc, cs, raw, rpin = refs
    inn, comp, out = f"INN{n}", f"COMP{n}", f"OUT{n}"
    sp, gate, src = f"S{n}_P", f"Q{n}G", f"Q{n}S"
    x, dx = 152.4, 30.48
    _two_pin(sh, P["R1K"], rin, (x, y), {"1": sp, "2": inn})
    _two_pin(sh, P["R1K"], rz, (x + dx, y), {"1": inn, "2": comp})
    _two_pin(sh, P["C47N"], cint, (x + 2 * dx, y), {"1": comp, "2": out})
    _two_pin(sh, P["R100"], rg, (x + 3 * dx, y), {"1": out, "2": gate})
    _two_pin(sh, P["R10K"], rgs, (x + 4 * dx, y), {"1": gate, "2": src})
    lib_id, value, lcsc = P["ZENER"]
    sh.add_component(lib_id, dz, value, at=(x + 5 * dx, y),
                     fields={"LCSC Part": lcsc}, expect=DIODE_EXPECT)
    sh.wire_pins(dz, {"1": gate, "2": src})
    _fet(sh, P, qc, (x + 6 * dx, y + 2.54), g="CLAMP_G", d=gate)
    _two_pin(sh, P["C100N"], cs, (x + 7 * dx, y), {"1": src, "2": "GND"})
    sh.mark_dnp(cs)
    # anti-windup (ledger loop-aw-*): CLAMP_G high pushes -IN over SETx
    _two_pin(sh, P["R1M"], raw, (x, y + 17.78), {"1": "CLAMP_G", "2": inn})
    # amp pin series 1k (ledger loop-fixed): limits -IN clamp current
    _two_pin(sh, P["R1K"], rpin, (x + dx, y + 17.78),
             {"1": inn, "2": f"INM{n}"})


def build(project=None) -> schlib.Sheet:
    _register_libs()
    P = _parts()
    sh = schlib.Sheet("loop", title="coil-driver: setpoint DAC and loops",
                      paper="A3", pwr_base=401, project=project)

    # ------------------------------------------------ DAC (row 1)
    _ic(sh, "U401", P["DAC"], at=(63.5, 50.8),
        pins={"1": "DAC_VOUT", "2": "GND", "3": "+3V3_A", "4": "I2C_SDA",
              "5": "I2C_SCL", "6": "GND"},
        expect=DAC_EXPECT,
        decoupling=[_dec("C401", "3", "+3V3_A", P["C100N"]),
                    _dec("C402", "3", "+3V3_A", P["C10U"])],
        caps_at=(38.1, 88.9))
    # I2C pull-ups (ledger loop-i2c-pullup, loop-i2c-pullup-scl)
    _two_pin(sh, P["R2K2"], "R401", (114.3, 40.64),
             {"1": "+3V3_A", "2": "I2C_SDA"})
    _two_pin(sh, P["R2K2"], "R402", (147.32, 40.64),
             {"1": "+3V3_A", "2": "I2C_SCL"})
    # series R + DAC clamp (ledger loop-dac-load, loop-dac-clamp)
    _two_pin(sh, P["R1K"], "R403", (180.34, 40.64),
             {"1": "DAC_VOUT", "2": "DAC_OUT"})
    _fet(sh, P, "Q401", (213.36, 43.18), g="CLAMP_G", d="DAC_OUT")
    # setpoint dividers (ledger loop-setpoint-div-1/2)
    _two_pin(sh, P["R43K2_01"], "R404", (114.3, 76.2),
             {"1": "DAC_OUT", "2": "SET1"})
    _two_pin(sh, P["R1K_01"], "R405", (147.32, 76.2),
             {"1": "SET1", "2": "S1_N"})
    _two_pin(sh, P["R43K2_01"], "R406", (180.34, 76.2),
             {"1": "DAC_OUT", "2": "SET2"})
    _two_pin(sh, P["R1K_01"], "R407", (213.36, 76.2),
             {"1": "SET2", "2": "S2_N"})

    # ------------------------------------------------ loop amps (rows 2-3)
    # OPA2188 on +12V_A; both inputs sit near GND (Sx_N + <= 72 mV), far
    # under the 10.5 V common-mode limit.
    _ic(sh, "U402", P["OPAMP"], at=(63.5, 139.7),
        pins={"1": "OUT1", "2": "INM1", "3": "SET1", "4": "GND",
              "5": "SET2", "6": "INM2", "7": "OUT2", "8": "+12V_A"},
        expect=OPA_EXPECT,
        decoupling=[_dec("C403", "8", "+12V_A", P["C100N"])],
        caps_at=(38.1, 177.8))
    _channel(sh, P, 1, 139.7,
             ("R408", "R409", "C406", "R412", "R414", "D401", "Q402", "C408",
              "R420", "R422"))
    _channel(sh, P, 2, 177.8,
             ("R410", "R411", "C407", "R413", "R415", "D402", "Q403", "C409",
              "R421", "R423"))

    # ------------------------------------------------ CLAMP_G inverter
    # ARMED high -> Q404 on -> CLAMP_G low -> clamps off (blocks.md latch).
    _fet(sh, P, "Q404", (76.2, 231.14), g="ARMED", d="CLAMP_G")
    _two_pin(sh, P["R100K"], "R416", (38.1, 228.6),
             {"1": "+12V", "2": "CLAMP_G"})

    # ------------------------------------------------ Q3 driver (row 4)
    _ic(sh, "U403", P["GDRV"], at=(152.4, 228.6),
        pins={"1": "+12V", "2": "GND", "3": "ARMED", "4": "GND",
              "5": "Q3_DRV"},
        expect=GDRV_EXPECT,
        decoupling=[_dec("C404", "1", "+12V", P["C100N"]),
                    _dec("C405", "1", "+12V", P["C1U"])],
        caps_at=(127.0, 266.7))
    _two_pin(sh, P["R10K"], "R417", (203.2, 228.6),
             {"1": "ARMED", "2": "GND"})
    _two_pin(sh, P["R10"], "R418", (233.68, 228.6),
             {"1": "Q3_DRV", "2": "Q3G"})
    _two_pin(sh, P["R10K"], "R419", (264.16, 228.6),
             {"1": "Q3G", "2": "GND"})

    # ------------------------------------------------ rails + hier pins
    # one power symbol per rail on a 2-pin stub; save() turns the other
    # rail labels into the same power symbol
    sh.power_symbol_at_pin("R401", "1", "power:+3V3")      # +3V3_A
    sh.power_symbol_at_pin("R416", "1", "power:+12V")      # +12V
    sh.power_symbol_at_pin("C403", "1", "power:+12V")      # +12V_A
    sh.power_symbol_at_pin("R417", "2", "power:GND")
    for i, (net, shape) in enumerate(HIER):
        sh.hier_pin(net, shape=shape, at=(383.54, 30.48 + i * 7.62))
    return sh


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out_dir = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    project = argv[1] if len(argv) > 1 else None
    try:
        sh = build(project)
        path = sh.save(out_dir)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"script": "gen.loop", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.loop", "status": "pass",
                      "sheet": str(path),
                      "hier_pins": sorted(sh.hier_pins),
                      "decoupling": len(sh.decoupling)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
