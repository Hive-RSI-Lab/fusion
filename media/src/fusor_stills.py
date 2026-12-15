"""Four stills of the assembled fusor.

blender -b -P media/src/fusor_stills.py -- STL_DIR OUT_DIR [shot ...]
"""
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusor_scene as F  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
stl, out = args[0], Path(args[1])
shots = args[2:] or ["machine", "cage", "chamber", "cutaway"]
out.mkdir(parents=True, exist_ok=True)

CAGE = ("cage_frame", "door")
TANK = ("tank_body", "tank_lid", "bushing")
CONTROL = ("encl_base", "encl_lid")
for shot in shots:
    sec = shot == "cutaway"
    F.reset(samples=160)
    F.studio(key=0.55 if sec else 1.0)
    objs = F.load(stl, section=sec)
    hide = lambda pred: [setattr(o, "hide_render", True) for n, (o, i) in objs.items() if pred(n, i)]
    meshes = [o for o, i in objs.values()]
    if shot == "machine":            # chamber on its stand, cage and tank removed
        hide(lambda n, i: i["group"] in ("cage", "tank", "control"))
        F.fit(F.camera((0, 0, -0.33), az=28, el=16, dist=4.1, lens=75), meshes)
    elif shot == "cage":             # the whole installation
        F.fit(F.camera((0.2, 0, -0.2), az=26, el=15, dist=5.6, lens=65), meshes)
    elif shot == "chamber":          # frame the vacuum hardware; the stand runs out of the bottom
        hide(lambda n, i: i["group"] in ("cage", "tank", "control"))
        cam = F.camera((0.02, -0.03, 0.04), az=38, el=24, dist=2.05, lens=75)
        F.fit(cam, [o for o, i in objs.values() if i["group"] in ("chamber", "port", "hv", "detector")], 0.04)
    elif sec:                        # section at y = 0: the near half of chamber and HV stack removed
        hide(lambda n, i: i["group"] in ("cage", "tank", "control", "detector") or n == "blank-Y")
        bpy.data.objects["floor"].hide_render = True
        fill = bpy.data.lights.new("inside", "AREA")
        fill.energy, fill.size = 1.5, 0.25
        lo = bpy.data.objects.new("inside", fill)
        bpy.context.scene.collection.objects.link(lo)
        lo.location = (-0.12, -0.45, 0.06)
        lo.rotation_euler = (1.5708, 0, -0.26)
        F.camera((0, 0, 0.03), az=10, el=8, dist=1.55, lens=75)
    F.render(out / f"fusor_{shot}.png")
