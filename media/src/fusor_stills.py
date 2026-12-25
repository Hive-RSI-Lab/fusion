"""Stills of the fusor: each shot is set up here and saved as a .blend for the graphics card to draw.

blender -b --factory-startup -P media/src/fusor_stills.py -- STL_DIR OUT_DIR [WIDTH] [SAMPLES] [shot ...]
"""
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusor_scene as F  # noqa: E402
import workshop as W  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
stl, out = args[0], Path(args[1])
nums = [int(a) for a in args[2:] if a.isdigit()]
width, samples = nums + [1920, 256][len(nums):]
shots = [a for a in args[2:] if not a.isdigit()] or ["machine", "chamber", "cage", "cutaway"]
out.mkdir(parents=True, exist_ok=True)

BIG = ("cage", "tank", "control")
WHOLE = ("turbo", "turbo_band", "pirani", "cdg", "leak_valve", "hv_feedthrough", "hv_pin", "coupler", "stalk_rod", "stalk_sleeve")
for shot in shots:
    sec = shot == "cutaway"
    # the machine is also the cover of the build film, so it has the film's shape
    sc = F.reset(samples=samples, res=(width, width * 9 // 16 if shot == "machine" else width * 2 // 3))
    objs = F.load(stl, section=sec, whole=WHOLE)
    keep = lambda pred: [objs.pop(n)[0].select_set(True) for n, (o, i) in list(objs.items()) if not pred(n, i)]
    bpy.ops.object.select_all(action="DESELECT")
    if shot != "cage":
        keep(lambda n, i: i["group"] not in BIG and not (sec and (i["group"] == "detector" or n == "blank-Y")))
    bpy.ops.object.delete()
    parts = lambda *groups: [o for o, i in objs.values() if not groups or i["group"] in groups]

    W.dress(objs)
    W.room()
    if shot == "machine":            # the chamber on its stand
        cam = F.camera((0, 0, -0.33), az=30, el=10, dist=4, lens=60)
        F.fit(cam, parts(), 0.10)
        W.focus(cam, (0, -0.15, 0), 2.8)
    elif shot == "chamber":          # the vacuum hardware from close by, the stand running out of the picture
        W.hv_cable()
        cam = F.camera((0, 0, 0), az=36, el=17, dist=2, lens=70)
        F.fit(cam, [*parts("chamber", "port", "hv", "detector"), bpy.data.objects["ball"]], 0.04)
        W.focus(cam, (0.05, -0.16, 0.03), 4.0)
    elif shot == "cage":             # everything, with the cage door open
        W.hv_cable()
        W.switches()
        W.open_door(objs)
        cam = F.camera((0.2, 0, -0.2), az=15, el=10, dist=5, lens=50)
        F.fit(cam, parts(), 0.06)
        W.focus(cam, (0, -0.4, 0), 4.0)
    elif shot == "cutaway":          # the front half of the chamber taken away, the grid in the middle
        W.cut_away(objs)
        W.light("inside", (-0.25, -0.75, 0.42), (0, 0, 0.02), 9, (0.35, 0.35), (1.0, 0.97, 0.93))
        cam = F.camera((0, 0, 0), az=16, el=9, dist=2, lens=85)
        F.fit(cam, [objs[n][0] for n in ("cross", "reducer-X", "reducer+X", "reducer+Z", "reducer-Z")], 0.0)
        W.focus(cam, (0, 0, 0), 5.6)
    path = out / f"fusor_{shot}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    print("saved", path, len(sc.objects), "objects", flush=True)
