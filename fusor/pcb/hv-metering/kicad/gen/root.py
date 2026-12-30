"""hv-metering root sheet (in oil).

Divider: HV_IN eyelet (H1) -> 30 x 100 MOhm CRHV2512 (R1..R30, 3 GOhm) in a
straight chain -> DIV_LO. DIV_LO -> R31 100k to EARTH (idle load when the
cable is unplugged), GDT1 90 V to EARTH, R34 1k -> MON_HV; D1 SMBJ5.0CA
MON_HV-EARTH; MON_HV -> J1 pin 1 (into the TIA virtual ground).

Return shunt: COM eyelet (H2) -> R32 || R33 (200 Ohm 1 W each, 100 Ohm)
-> EARTH eyelet (H3); GDT2 90 V across them; R35 1k COM -> MON_I;
D2 SMBJ5.0CA MON_I-EARTH; MON_I -> J1 pin 2. J1 pins 3 and 4 (EARTH,
SHIELD) are both EARTH here: the shield is grounded at this (tank) end.
H4, H5: plain M4 mounting holes at the low end.

Rebuild:
  eval "$(~/modules/pcb-flow/bin/pcb-flow env)"
  PYTHONPATH=$HWDE_MODULE/scripts:$HWDE_MODULE/scripts/lib $HWDE_PY kicad/gen/root.py
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
BOARD = HERE.parents[2]

import schlib  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()), \
        contextlib.redirect_stderr(io.StringIO()):
    schlib.ksa.get_symbol_cache().add_library_path(
        str(BOARD / "lib" / "aiee.kicad_sym"))

NAME = "hv-metering"
P = {"1": "1", "2": "2"}
N = 30


def two(sh, lib, ref, value, fp, at, n1, n2):
    sh.add_component(lib, ref, value, at=at, footprint=fp, expect=P)
    sh.wire_pins(ref, {"1": n1, "2": n2})


def build() -> schlib.Sheet:
    sh = schlib.Sheet(NAME, title="hv-metering: 3G divider, 100R shunt, GDT+TVS",
                      pwr_base=100)
    nets = ["HV_IN"] + [f"N{i}" for i in range(1, N)] + ["DIV_LO"]
    for i in range(N):
        two(sh, "aiee:CRHV2512AF100MFKE5", f"R{i + 1}", "100M 3kV",
            "aiee:R2512", (38.1 + 25.4 * (i % 10), 50.8 + 25.4 * (i // 10)),
            nets[i], nets[i + 1])
    y = 152.4
    two(sh, "aiee:KTR18EZPF1003", "R31", "100k", "aiee:R1206",
        (38.1, y), "DIV_LO", "EARTH")
    two(sh, "aiee:2R090SD-8", "GDT1", "90V GDT", "aiee:DIO-DT-SMD_BD8.0-L6.0",
        (63.5, y), "DIV_LO", "EARTH")
    two(sh, "aiee:25121WF1001T4E", "R34", "1k", "aiee:R2512",
        (88.9, y), "DIV_LO", "MON_HV")
    two(sh, "aiee:SMBJ5.0CA-C113975", "D1", "SMBJ5.0CA",
        "aiee:SMB_L4.6-W3.6-LS5.3-BI", (114.3, y), "MON_HV", "EARTH")
    y = 177.8
    two(sh, "aiee:25121WF2000T4E", "R32", "200R 1W", "aiee:R2512",
        (38.1, y), "COM", "EARTH")
    two(sh, "aiee:25121WF2000T4E", "R33", "200R 1W", "aiee:R2512",
        (63.5, y), "COM", "EARTH")
    two(sh, "aiee:2R090SD-8", "GDT2", "90V GDT", "aiee:DIO-DT-SMD_BD8.0-L6.0",
        (88.9, y), "COM", "EARTH")
    two(sh, "aiee:25121WF1001T4E", "R35", "1k", "aiee:R2512",
        (114.3, y), "COM", "MON_I")
    two(sh, "aiee:SMBJ5.0CA-C113975", "D2", "SMBJ5.0CA",
        "aiee:SMB_L4.6-W3.6-LS5.3-BI", (139.7, y), "MON_I", "EARTH")
    sh.add_component("aiee:DB128V-5.08-4P-GN-S", "J1", "J_OUT", at=(165.1, y),
                     footprint="aiee:CONN-TH_4P-P5.08_DIBO_DB128V-5.08",
                     expect={"1": "1", "2": "2", "3": "3", "4": "4"})
    sh.wire_pins("J1", {"1": "MON_HV", "2": "MON_I", "3": "EARTH",
                        "4": "EARTH"})
    y = 203.2
    for ref, net, x in (("H1", "HV_IN", 38.1), ("H2", "COM", 63.5),
                        ("H3", "EARTH", 88.9)):
        sh.add_component("Mechanical:MountingHole_Pad", ref, "M4 eyelet",
                         at=(x, y),
                         footprint="MountingHole:MountingHole_4.3mm_M4_Pad")
        sh.wire_pins(ref, {"1": net})
    for ref, x in (("H4", 114.3), ("H5", 139.7)):
        sh.add_component("Mechanical:MountingHole", ref, "M4 mount",
                         at=(x, y), footprint="MountingHole:MountingHole_4.3mm_M4")
    return sh


def main(argv=None) -> int:
    out_dir = Path(argv[0]) if argv else HERE.parents[1]
    try:
        sh = build()
        sch = sh.save(out_dir)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"script": "gen.root", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.root", "status": "pass",
                      "root": str(sch)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
