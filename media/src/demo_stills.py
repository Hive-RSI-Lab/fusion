"""A still of one experiment on the workbench, saved as a .blend for the graphics card to draw.

blender -b --factory-startup -P media/src/demo_stills.py -- SLUG STL_DIR OUT.blend [WIDTH] [SAMPLES]

Use an official Blender build. A distribution's own build often has no denoiser and can't see the graphics card,
so its pictures come out grainy.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusor_scene as F  # noqa: E402
import surfaces as S  # noqa: E402
import workshop as W  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
slug, stl, out = args[:3]
nums = [int(a) for a in args[3:] if a.isdigit()] + [1500, 160][len([a for a in args[3:] if a.isdigit()]):]

# parts left out so the inside shows, the camera's angle round the bench and above it, and how far along x (mm) the picture reaches
VIEWS = {
    "hts-coil": (("xps_lid", "lead_cap", "former_cap", "lid_spacer_0", "lid_spacer_1", "lid_spacer_2", "lid_spacer_3", "foot_0", "foot_1"), -24, 38, 365),
    "glow-paschen": ((), 34, 27, None),
    "mirror-probe": (("coax",), 34, 27, None),      # a 1 mm cable in mid-air looks like a scratch on the picture
}
SKIP, AZ, EL, REACH = VIEWS[slug]
CLEAR = ("cover", "glass")
GLASS_TUBES = ("sleeve", "spacer_1", "alumina")

F.SKIN.update({
    "alu6061": ((0.72, 0.725, 0.73), 1, 0.38, dict(rvar=0.07, rscale=18, cvar=0.03, cscale=12, bump=0.05, bscale=500, bevel=0.0005)),
    "nickel": ((0.62, 0.60, 0.56), 1, 0.20, dict(rvar=0.05, rscale=40)),
    "winding": ((0.80, 0.36, 0.19), 1, 0.28, dict(rvar=0.06, rscale=60)),
    "gold": ((0.80, 0.55, 0.16), 1, 0.36, dict(rvar=0.06, rscale=50, bevel=0.0004)),
    "board": ((0.010, 0.095, 0.045), 0, 0.33, dict(cvar=0.04, cscale=30)),
    "red": ((0.45, 0.02, 0.015), 0, 0.36, dict(bevel=0.0004)),
    "amber": ((0.80, 0.33, 0.03), 0, 0.28, dict(bevel=0.0004)),
    "foam": ((0.30, 0.47, 0.62), 0, 0.85, dict(cvar=0.02, cscale=14, bump=0.25, bscale=420, bevel=0.0010)),
    "glass fibre": ((0.70, 0.68, 0.58), 0, 0.5, dict(cvar=0.03, cscale=30, bevel=0.0004)),
    "cell": ((0.022, 0.085, 0.30), 0, 0.35, dict(bevel=0.0010)),
    "module": ((0.022, 0.022, 0.024), 0, 0.42, dict(bevel=0.0005)),
})
use = lambda name: lambda: F.skin(name)
plywood = lambda: bpy.data.materials.get("plywood") or S.wood("plywood", (0.40, 0.255, 0.13), (0.62, 0.46, 0.28), close=True)

# first match wins: words in the part's name -> material
NAMES = [
    (("hv_module_out", "hv_sense", "hv_to_", "lead_0", "estop"), use("red")),
    (("winding",), use("winding")),
    (("ring_ground", "ring_cathode"), use("nickel")),
    (("lamp",), use("amber")),
    (("power_base",), plywood),
    (("xps",), use("foam")),
    (("former",), use("glass fibre")),
    (("locator",), use("print")),
    (("cell_tray", "cradle", "stand", "bracket", "standoff", "rim_", "ctrl_", "encl_", "foot", "cup", "screw_cap",
      "gauge_", "probe_rail", "probe_handle", "shutter", "post", "plug", "saddle", "lid_spacer"), use("print")),
    (("cell",), use("cell")),
    (("ballast_r", "ballast_1", "ballast_2", "ballast_3", "ballast_4"), use("gold")),
    (("perfboard", "board"), use("board")),
    (("shunt", "needle", "flare", "vent_valve", "vent_filter", "solenoid", "earth_"), use("brass")),
    (("module", "keyswitch", "d4ns", "reed", "disconnect", "fuse", "thermostat", "pirani", "gland", "q1", "q2", "q3", "d1", "d2",
      "lead_1"), use("module")),
    (("hose", "gas_tube", "coax", "loop_cable", "gasket", "pad_", "seal"), use("rubber")),
    (("plate", "disc", "cooler", "heatsink", "clamp_"), use("alu6061")),
]


def clear(shiny=True):
    """Clear tube, or with shiny=False a flat sheet: its reflections only come out as grain."""
    m = bpy.data.materials.get("clear" if shiny else "sheet")
    if m:
        return m
    m = bpy.data.materials.new("clear" if shiny else "sheet")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    see, shine = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy")
    see.inputs[0].default_value = (0.95, 0.975, 0.98, 1)
    shine.inputs["Roughness"].default_value = 0.03
    if not shiny:
        end = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(see.outputs[0], end.inputs["Surface"])
        return m
    edge, mix, end = nt.nodes.new("ShaderNodeFresnel"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeOutputMaterial")
    edge.inputs["IOR"].default_value = 1.5
    # seen from inside, the Fresnel node mirrors everything past 42 degrees, so the back faces don't shine
    geo, front = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMath")
    front.operation = "SUBTRACT"
    front.inputs[0].default_value = 1.0
    nt.links.new(geo.outputs["Backfacing"], front.inputs[1])
    shines = nt.nodes.new("ShaderNodeMath")
    shines.operation = "MULTIPLY"
    nt.links.new(edge.outputs[0], shines.inputs[0])
    nt.links.new(front.outputs[0], shines.inputs[1])
    nt.links.new(shines.outputs[0], mix.inputs[0])
    nt.links.new(see.outputs[0], mix.inputs[1])
    nt.links.new(shine.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], end.inputs["Surface"])
    return m


def material(item):
    n = item["name"]
    if n in CLEAR or any(w in n for w in GLASS_TUBES) or n.startswith("anode_spacer"):
        return clear(shiny=n != "cover")
    return next((m() for words, m in NAMES if any(w in n for w in words)), None) or F.skin("steel")


def edges(o):
    """Bonded edges of the clear cover, drawn as thin pale bars."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    flat = [e for e in bm.edges if e.calc_face_angle(0) < math.radians(30)]
    bmesh.ops.delete(bm, geom=flat, context="EDGES_FACES")
    bmesh.ops.delete(bm, geom=list(bm.faces), context="FACES_ONLY")
    c = o.copy()
    c.data = bpy.data.meshes.new("edges")
    bm.to_mesh(c.data)
    bm.free()
    bpy.context.scene.collection.objects.link(c)
    bpy.ops.object.select_all(action="DESELECT")
    c.select_set(True)
    bpy.context.view_layer.objects.active = c
    bpy.ops.object.convert(target="CURVE")
    c = bpy.context.object
    c.data.bevel_depth = 0.001
    c.data.materials.clear()
    c.data.materials.append(F.mat("bond", (0.72, 0.80, 0.82), 0.0, 0.25))


def cut_front(o, y):
    """Take away everything in front of the plane at y and close the cut."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    cut = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, y, 0), plane_no=(0, -1, 0), clear_outer=True)
    bmesh.ops.triangle_fill(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)], use_beauty=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


sc = F.reset(samples=nums[1], res=(nums[0], nums[0] * 2 // 3))
sc.cycles.sample_clamp_indirect = 4.0
objs = F.load(stl, skip=SKIP, material=material)
parts = [o for o, _ in objs.values()]
spots = [v.co for o in parts for v in o.data.vertices]          # bound_box still has the size in mm here
low, high = (Vector([pick(p[k] for p in spots) for k in range(3)]) for pick in (min, max))
for o in parts:                                          # set down in the middle of the bench
    o.location = (-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z)
bpy.context.view_layer.update()
if "cover" in objs:
    edges(objs["cover"][0])
if slug == "hts-coil":
    cut_front(objs["xps_box"][0], -0.0749)               # the inside of its front wall
W.table(AZ, (high - low) / 2)
shown = [o for o, item in objs.values() if REACH is None or item["hi"][0] < REACH]
cam = F.camera((0, 0, 0.1), az=AZ, el=EL, dist=3, lens=60)
F.fit(cam, shown, 0.05)
W.focus(cam, (0, 0, (high.z - low.z) * 0.4), 9.0)
bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
print("saved", out, flush=True)
