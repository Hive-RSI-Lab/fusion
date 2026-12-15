"""Build the whole HTS-coil demo CAD package with one command:  ./build.sh

Writes into out/:
  step/<part>.step, stl/<part>.stl  every custom part, in its own frame (printed parts as they lie on the bed)
  step/assembly_ni.step             the whole demo with the NI coil in the box, placed (bench frame)
  drawings/<part>.pdf               dimensioned drawing per custom part
  renders/*.png                     assembly views
  parts.csv                         every assembly item: group, bought/custom, bounding box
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

from hts_cad import assembly as A, custom as U, drawing as D, render as R  # noqa: E402

OUT = HERE / "out"


def main(argv):
    quick = "--quick" in argv            # skip drawings and renders
    t0 = time.time()
    for d in ("step", "stl", "drawings", "renders"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    items = A.build("ni")
    print(f"assembly: {len(items)} items")

    for s in U.PARTS:
        p = s.build()
        export_step(p, str(OUT / "step" / f"{s.name}.step"))
        export_stl(p, str(OUT / "stl" / f"{s.name}.stl"), tolerance=0.05 if s.printed else 0.2)
        if not quick:
            D.draw(s, p, OUT / "drawings" / f"{s.name}.pdf")
        print(f"  part {s.name}: ok")

    labelled = []
    for i in items:
        p = i.part
        p.label = i.name
        labelled.append(p)
    export_step(Compound(children=labelled), str(OUT / "step" / "assembly_ni.step"))

    with open(OUT / "parts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "group", "bought_or_custom", "bbox_mm"])
        for i in items:
            bb = i.part.bounding_box()
            w.writerow([i.name, i.group, "bought" if i.bought else "custom",
                        f"{bb.size.X:.0f}x{bb.size.Y:.0f}x{bb.size.Z:.0f}"])

    if not quick:
        no_lid = [i for i in items if i.name != "xps_lid"]
        R.render(items, OUT / "renders" / "iso.png", "iso", "HTS coil demo - iso (lid see-through)",
                 alpha_groups=("cryostat",))
        R.render(no_lid, OUT / "renders" / "front.png", "front", "front (from -Y), lid off",
                 alpha_groups=("cryostat",))
        R.render(no_lid, OUT / "renders" / "side.png", "side", "side (from +X), lid off", alpha_groups=("cryostat",))
        R.render(no_lid, OUT / "renders" / "top.png", "top", "plan, lid off", alpha_groups=("cryostat",))
        cryo = [i for i in no_lid if i.group in ("coil", "sensor") or i.name in ("locator", "xps_box")]
        R.render(cryo, OUT / "renders" / "coil_ni.png", "iso", "NI coil on its former over the Hall pocket",
                 tol=0.2, alpha_groups=("cryostat",))
        ins = [i for i in A.build("ins") if i.group in ("coil", "sensor") or i.name in ("locator", "xps_box")]
        R.render(ins, OUT / "renders" / "coil_ins.png", "iso", "INS coil on its former over the Hall pocket",
                 tol=0.2, alpha_groups=("cryostat",))
        power = [i for i in items if i.group in ("power", "control")]
        R.render(power, OUT / "renders" / "power.png", "iso", "power baseboard and control box", tol=0.5)
    print(f"built in {time.time() - t0:.0f} s -> {OUT.relative_to(HERE)}/")


if __name__ == "__main__":
    main(sys.argv[1:])
