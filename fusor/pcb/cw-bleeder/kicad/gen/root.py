"""cw-bleeder root sheet: 10 x 100 MOhm CRHV2512 (3 kV, 1 W) in series
between two M4 ring-lug eyelets (H1 = A, H2 = B). One board bolts straight
across one CW capacitor's two terminals (50 mm pitch); six are built.
1 GOhm total: 20 uA at 20 kV, 2 kV and 40 mW per resistor.

Nets: A (H1, R1.1), N1..N9 (between resistors), B (R10.2, H2).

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

NAME = "cw-bleeder"
P = {"1": "1", "2": "2"}
N = 10


def build() -> schlib.Sheet:
    sh = schlib.Sheet(NAME, title="cw-bleeder: 10 x 100M across one CW cap",
                      pwr_base=100)
    nets = ["A"] + [f"N{i}" for i in range(1, N)] + ["B"]
    for i in range(N):
        ref = f"R{i + 1}"
        x = 38.1 + 25.4 * (i % 5)
        y = 50.8 + 25.4 * (i // 5)
        sh.add_component("aiee:CRHV2512AF100MFKE5", ref, "100M 3kV",
                         at=(x, y), footprint="aiee:R2512", expect=P)
        sh.wire_pins(ref, {"1": nets[i], "2": nets[i + 1]})
    for ref, net, x in (("H1", "A", 38.1), ("H2", "B", 139.7)):
        sh.add_component("Mechanical:MountingHole_Pad", ref, "M4 eyelet",
                         at=(x, 101.6),
                         footprint="MountingHole:MountingHole_4.3mm_M4_Pad")
        sh.wire_pins(ref, {"1": net})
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
