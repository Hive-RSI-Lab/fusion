"""Build the mirror-and-probe demo CAD package with one command:  ./build.sh

Writes into out/:
  step/<part>.step, stl/<part>.stl  every custom part, in its own frame (printed parts as they lie on the bed)
  step/assembly.step                the whole rig, probe parked, placed (bench frame)
  drawings/<part>.pdf               dimensioned drawing per custom part
  renders/*.png                     assembly views
  parts.csv                         every assembly item: group, bought/custom, bounding box, material, notes
Then runs the checks in tests/.
"""
from __future__ import annotations

import csv
import sys
import time
from dataclasses import replace
from pathlib import Path

from build123d import Compound, export_step, export_stl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from mirror_cad import assembly as A, custom as U, drawing as D, render as R  # noqa: E402

OUT = HERE / "out"


def spec_of(name: str):
    """The custom part an assembly item is an instance of (cup_foot_ground -> cup_foot, rim_3_rim_long -> rim_long)."""
    best = None
    for s in U.PARTS:
        n = s.name
        if name == n or name.startswith(n + "_") or name.endswith("_" + n):
            if best is None or len(n) > len(best.name):
                best = s
    return best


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
            D.draw(s, p, OUT / "drawings" / f"{s.name}.pdf")
        print(f"  part {s.name}: ok")

    labelled = []
    for i in items:
        p = i.part
        p.label = i.name
        labelled.append(p)
    export_step(Compound(children=labelled), str(OUT / "step" / "assembly.step"))

    with open(OUT / "parts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "group", "bought_or_custom", "bbox_mm", "material", "notes"])
        for i in items:
            bb = i.part.bounding_box()
            s = None if i.bought else spec_of(i.name)
            w.writerow([i.name, i.group, "bought" if i.bought else "custom",
                        f"{bb.size.X:.0f}x{bb.size.Y:.0f}x{bb.size.Z:.0f}", s.material if s else "", s.notes if s else ""])

    if not quick:
        no_cover = [i for i in items if i.group != "cover"]
        R.render(items, OUT / "renders" / "iso.png", "iso", "Magnetic mirror and probe rig - iso (cover see-through)",
                 alpha_groups=("cover",))
        R.render(no_cover, OUT / "renders" / "front.png", "front", "front (from -Y), cover off")
        R.render(no_cover, OUT / "renders" / "side.png", "side", "side (from +X), cover off")
        R.render(no_cover, OUT / "renders" / "top.png", "top", "plan, cover off")
        see = ("glass", "gasket_ground", "gasket_cathode", "magnet_cup_ground", "magnet_cup_cathode")
        for tag, z in (("parked", 0.0), ("inserted", U.Z_MAX)):
            ch = [replace(i, group="cover") if i.name in see else i for i in A.build(z)
                  if i.group in ("chamber", "magnet", "probe") and i.name != "probe_board"
                  and not i.name.startswith(("cradle_", "pad_"))]
            R.render(ch, OUT / "renders" / f"chamber_probe_{tag}.png", "front",
                     f"chamber, rings and probe, z = {z:g} mm ({tag}); glass and holders see-through", tol=0.2,
                     alpha_groups=("cover",))
        gas = [i for i in no_cover if i.group in ("gas", "base", "probe") or i.name.startswith(("ground_", "ring_ground", "magnet_cup_g"))]
        R.render(gas, OUT / "renders" / "gas_and_probe.png", "iso", "open deck and bench: probe rail, bellows and gas train", tol=0.5)
        hv = [i for i in no_cover if i.group in ("hv", "chamber", "magnet", "base")]
        R.render(hv, OUT / "renders" / "hv.png", "iso", "HV chain: module, dump board, ballast, wire to the cathode",
                 tol=0.5)
        ctl = [i for i in items if i.group == "control"]
        R.render(ctl, OUT / "renders" / "control.png", "iso", "control box", tol=0.3)
    print(f"built in {time.time() - t0:.0f} s -> {OUT.relative_to(HERE)}/")


if __name__ == "__main__":
    main(sys.argv[1:])
