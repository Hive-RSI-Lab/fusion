"""Build the whole glow-paschen demo CAD package with one command:  ./build.sh

Writes into out/:
  step/<part>.step, stl/<part>.stl  every custom part, in its own frame (printed parts as they lie on the bed)
  step/assembly.step                the whole rig at the 10 mm gap, placed (bench frame)
  drawings/<part>.pdf               dimensioned drawing per custom part, with a hole-centre table per drilled face
  templates/<part>.pdf              each drilled face at 1:1 on A4 sheets, to drill through
  renders/*.png                     assembly views
  parts.csv                         every assembly item: group, bought/custom, bounding box
build.sh then runs the checks in tests/.
Options: --quick (no drawings, templates or renders), --templates (only the 1:1 templates).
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

from glow_cad import assembly as A, custom as U, drawing as D, render as R  # noqa: E402

OUT = HERE / "out"


def main(argv):
    quick = "--quick" in argv            # skip drawings and renders
    t0 = time.time()
    for d in ("step", "stl", "drawings", "templates", "renders"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    if "--templates" in argv:
        n = sum(len(D.templates(s, OUT / "templates")) for s in U.PARTS)
        print(f"{n} templates -> {(OUT / 'templates').relative_to(HERE)}/")
        return
    items = A.build(U.GAP)
    print(f"assembly: {len(items)} items")

    for s in U.PARTS:
        p = s.build()
        export_step(p, str(OUT / "step" / f"{s.name}.step"))
        export_stl(p, str(OUT / "stl" / f"{s.name}.stl"), tolerance=0.05 if s.printed else 0.2)
        if not quick:
            D.draw(s, p, OUT / "drawings" / f"{s.name}.pdf")
            D.templates(s, OUT / "templates")
        print(f"  part {s.name}: ok")

    labelled = []
    for i in items:
        p = i.part
        p.label = i.name
        labelled.append(p)
    export_step(Compound(children=labelled), str(OUT / "step" / "assembly.step"))

    with open(OUT / "parts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "group", "bought_or_custom", "bbox_mm"])
        for i in items:
            bb = i.part.bounding_box()
            w.writerow([i.name, i.group, "bought" if i.bought else "custom",
                        f"{bb.size.X:.0f}x{bb.size.Y:.0f}x{bb.size.Z:.0f}"])

    if not quick:
        no_cover = [i for i in items if i.group != "cover"]
        R.render(items, OUT / "renders" / "iso.png", "iso", "Glow discharge rig - iso (cover see-through)",
                 alpha_groups=("cover",))
        R.render(no_cover, OUT / "renders" / "front.png", "front", "front (from -Y), cover off")
        R.render(no_cover, OUT / "renders" / "side.png", "side", "side (from +X), cover off")
        R.render(no_cover, OUT / "renders" / "top.png", "top", "plan, cover off")
        for gap in U.GAPS:
            ch = [replace(i, group="cover") if i.name in ("glass", "gasket_ground", "gasket_anode") else i
                  for i in A.build(gap) if i.group == "chamber" and not i.name.startswith(("cradle_", "pad_"))]
            R.render(ch, OUT / "renders" / f"chamber_gap{gap:g}.png", "front",
                     f"chamber, {gap:g} mm gap (glass see-through)", tol=0.2, alpha_groups=("cover",))
        hv = [i for i in no_cover if i.group in ("hv", "chamber", "gas", "base")]
        R.render(hv, OUT / "renders" / "hv.png", "iso", "HV chain: module, dump board, ballast, wire to the anode",
                 tol=0.5)
        ctl = [i for i in items if i.group in ("control", "tools")]
        R.render(ctl, OUT / "renders" / "control.png", "iso", "control box and gap gauges", tol=0.3)
    print(f"built in {time.time() - t0:.0f} s -> {OUT.relative_to(HERE)}/")


if __name__ == "__main__":
    main(sys.argv[1:])
