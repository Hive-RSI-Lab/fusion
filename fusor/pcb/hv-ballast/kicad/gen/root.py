"""hv-ballast root sheet: half of the 98.7 kOhm ballast. 105 x 470 Ohm 3 W
MOF (MOF3WS-470R, LCSC C121824) in series = 49.35 kOhm between two M4
ring-lug eyelets, H1 = IN and H2 = OUT. Two identical boards in series
(stacked on insulating standoffs) make the 210-part, 98.7 kOhm string of
HV-DESIGN.md section 5. H3..H6 are plain M4 holes (no copper) for the
standoffs.

Nets: IN (H1, R1.1), N1..N104 (between resistors), OUT (R105.2, H2).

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

NAME = "hv-ballast"
P = {"1": "1", "2": "2"}
N = 105
COLS = 15


def build() -> schlib.Sheet:
    sh = schlib.Sheet(NAME, title="hv-ballast: 105 x 470R 3W MOF (one of two)",
                      pwr_base=100)
    nets = ["IN"] + [f"N{i}" for i in range(1, N)] + ["OUT"]
    for i in range(N):
        ref = f"R{i + 1}"
        x = 38.1 + 25.4 * (i % COLS)
        y = 50.8 + 25.4 * (i // COLS)
        sh.add_component("aiee:MOF3WS-470Ω±5%T", ref, "470R 3W",
                         at=(x, y),
                         footprint="aiee:RES-TH_BD5.0-L15.5-P19.50-D0.7",
                         expect=P)
        sh.wire_pins(ref, {"1": nets[i], "2": nets[i + 1]})
    y = 50.8 + 25.4 * (N // COLS + 1)
    for ref, net, x in (("H1", "IN", 38.1), ("H2", "OUT", 63.5)):
        sh.add_component("Mechanical:MountingHole_Pad", ref, "M4 eyelet",
                         at=(x, y),
                         footprint="MountingHole:MountingHole_4.3mm_M4_Pad")
        sh.wire_pins(ref, {"1": net})
    for i in range(4):
        sh.add_component("Mechanical:MountingHole", f"H{i + 3}", "M4 standoff",
                         at=(101.6 + 25.4 * i, y),
                         footprint="MountingHole:MountingHole_4.3mm_M4")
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
