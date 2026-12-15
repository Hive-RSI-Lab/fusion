"""Export every fusor assembly item (read from fusor/cad) to STL plus items.json.

PYTHONDONTWRITEBYTECODE=1 ~/modules/mech/bin/mech python media/src/export_fusor.py OUT_DIR
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "fusor" / "cad"))
from build123d import Box, Pos, export_stl  # noqa: E402

from fusor_cad.assembly import build  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
# the half removed for the cutaway: everything in front of the y = 0 plane (frame of the chamber)
FRONT = Pos(0, -1000, 400) * Box(2000, 2000, 1500)
SECTIONED = ("chamber", "port", "hv", "pump", "stand")
WHOLE = ("grid", "rough_pump")
meta = []
for it in build():
    export_stl(it.part, out / f"{it.name}.stl", tolerance=0.08, angular_tolerance=0.15)
    cut = None                       # None: drawn whole; False: nothing left; True: <name>_cut.stl
    if it.group in SECTIONED and it.name not in WHOLE:
        rest = it.part - FRONT
        cut = bool(rest) and rest.volume > 1e-3
        if cut:
            export_stl(rest, out / f"{it.name}_cut.stl", tolerance=0.08, angular_tolerance=0.15)
    meta.append(dict(name=it.name, group=it.group, potential=it.potential, cut=cut))
(out / "items.json").write_text(json.dumps(meta, indent=1))
print(len(meta), "items ->", out)
