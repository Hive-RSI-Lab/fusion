"""Export one experiment's assembly (read from demos/SLUG/cad) to STL plus items.json.

PYTHONDONTWRITEBYTECODE=1 ~/modules/mech/bin/mech python media/src/export_demo.py SLUG OUT_DIR
"""
import importlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
slug, out = sys.argv[1], Path(sys.argv[2])
cad = Path(__file__).resolve().parents[2] / "demos" / slug / "cad"
sys.path.insert(0, str(cad))
from build123d import export_stl  # noqa: E402

package = next(cad.glob("*_cad")).name
out.mkdir(parents=True, exist_ok=True)
meta = []
for it in importlib.import_module(package + ".assembly").build():
    export_stl(it.part, out / f"{it.name}.stl", tolerance=0.05, angular_tolerance=0.15)
    bb = it.part.bounding_box()
    meta.append(dict(name=it.name, group=it.group, bought=bool(it.bought),
                     lo=[round(x, 1) for x in (bb.min.X, bb.min.Y, bb.min.Z)],
                     hi=[round(x, 1) for x in (bb.max.X, bb.max.Y, bb.max.Z)]))
(out / "items.json").write_text(json.dumps(meta, indent=1))
print(len(meta), "items ->", out)
