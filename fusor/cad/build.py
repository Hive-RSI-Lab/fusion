"""Build the whole F1 fusor CAD package with one command:  ./build.sh

Writes into out/:
  step/<part>.step, stl/<part>.stl  every custom part, in its own frame
  step/assembly.step                the whole machine, placed (chamber frame)
  drawings/<part>.pdf               dimensioned drawing per custom part
  renders/*.png                     assembly views
  parts.csv                         every assembly item: group, potential, bought/custom, bounding box
Then runs the checks in tests/.
"""
from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

from build123d import Compound, export_step, export_stl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from fusor_cad import assembly as A, custom as U, drawing as D, render as R  # noqa: E402

OUT = HERE / "out"


def main(argv):
    quick = "--quick" in argv            # skip drawings and renders
    t0 = time.time()
    for d in ("step", "stl", "drawings", "renders"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    items = A.build()
    print(f"assembly: {len(items)} items")

    for s in U.PARTS:
        p = s.build()
        export_step(p, str(OUT / "step" / f"{s.name}.step"))
        export_stl(p, str(OUT / "stl" / f"{s.name}.stl"), tolerance=0.05 if s.printed else 0.2)
        if not quick:
            dims = {k: (getattr(U, v) if isinstance(v, str) and v.isupper() and hasattr(U, v) else v)
                    for k, v in s.dims.items()}
            D.draw(type(s)(**{**s.__dict__, "dims": dims}), p, OUT / "drawings" / f"{s.name}.pdf")
        print(f"  part {s.name}: ok")

    labelled = []
    for i in items:
        p = i.part
        p.label = i.name
        labelled.append(p)
    export_step(Compound(children=labelled), str(OUT / "step" / "assembly.step"))

    with open(OUT / "parts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "group", "potential", "bought_or_custom", "bbox_mm"])
        for i in items:
            bb = i.part.bounding_box()
            w.writerow([i.name, i.group, i.potential, "bought" if i.bought else "custom",
                        f"{bb.size.X:.0f}x{bb.size.Y:.0f}x{bb.size.Z:.0f}"])

    if not quick:
        inner = [i for i in items if i.group != "cage"]
        R.render(inner, OUT / "renders" / "iso.png", "iso", "F1 fusor - iso (cage hidden)")
        R.render(items, OUT / "renders" / "iso_cage.png", "iso", "F1 fusor in its interlocked cage",
                 alpha_groups=("cage",))
        R.render(inner, OUT / "renders" / "front.png", "front", "front (from -Y, door side), cage hidden")
        R.render(inner, OUT / "renders" / "side.png", "side", "side (from +X)")
        R.render(items, OUT / "renders" / "top.png", "top", "plan, cage roof see-through", alpha_groups=("cage",))
        chamber = [i for i in items if i.group in ("chamber", "port", "hv", "detector")]
        R.render(chamber, OUT / "renders" / "chamber.png", "iso", "chamber and ports", tol=0.3)
        hv = [i for i in items if i.group == "hv"]
        R.render(hv, OUT / "renders" / "hv_stack.png", "front", "HV stack: feedthrough, collar, stalk, grid", tol=0.1)
    print(f"built in {time.time() - t0:.0f} s -> {OUT.relative_to(HERE)}/")


if __name__ == "__main__":
    main(sys.argv[1:])
