"""A still of one experiment, from the parts written by export_demo.py.

blender -b -P media/src/demo_stills.py -- SLUG STL_DIR OUT.png [WIDTH] [SAMPLES] [cpu]

Use an official Blender build. A distribution's own build often has no denoiser and can't see the graphics card,
so its pictures come out grainy.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusor_scene as F  # noqa: E402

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

steel = lambda: F.mat("steel304", (0.56, 0.57, 0.58), 1.0, 0.28)
alu = lambda: F.mat("alu6061", (0.72, 0.73, 0.75), 1.0, 0.42)
brass = lambda: F.mat("brass", (0.76, 0.52, 0.20), 1.0, 0.3)
printed = lambda: F.mat("printed", (0.045, 0.05, 0.055), 0.0, 0.5)
black = lambda: F.mat("black", (0.012, 0.012, 0.014), 0.0, 0.4)
rubber = lambda: F.mat("rubber", (0.02, 0.02, 0.022), 0.0, 0.7)
pcb = lambda: F.mat("pcb", (0.006, 0.11, 0.045), 0.0, 0.35)
red = lambda: F.mat("red", (0.55, 0.012, 0.01), 0.0, 0.4)

# first match wins: words in the part's name -> material
NAMES = [
    (("hv_module_out", "hv_sense", "hv_to_", "lead_0", "estop"), red),
    (("winding",), lambda: F.mat("copper", (0.90, 0.42, 0.21), 1.0, 0.25)),
    (("ring_ground", "ring_cathode"), lambda: F.mat("nickel", (0.62, 0.60, 0.56), 1.0, 0.18)),
    (("lamp",), lambda: F.mat("lamp", (0.9, 0.35, 0.02), 0.0, 0.3)),
    (("power_base",), lambda: F.mat("plywood", (0.52, 0.33, 0.16), 0.0, 0.6)),
    (("xps",), lambda: F.mat("xps", (0.32, 0.52, 0.68), 0.0, 0.8)),
    (("former",), lambda: F.mat("former", (0.75, 0.73, 0.66), 0.0, 0.5)),
    (("locator",), lambda: F.mat("locator", (0.10, 0.11, 0.12), 0.0, 0.5)),
    (("cell_tray", "cradle", "stand", "bracket", "standoff", "rim_", "ctrl_", "encl_", "foot", "cup", "screw_cap",
      "gauge_", "probe_rail", "probe_handle", "shutter", "post", "plug", "saddle", "lid_spacer"), printed),
    (("cell",), lambda: F.mat("cell", (0.015, 0.09, 0.34), 0.0, 0.35)),
    (("ballast_r", "ballast_1", "ballast_2", "ballast_3", "ballast_4"), lambda: F.mat("gold", (0.80, 0.55, 0.16), 1.0, 0.4)),
    (("perfboard", "board"), pcb),
    (("shunt", "needle", "flare", "vent_valve", "vent_filter", "solenoid", "earth_"), brass),
    (("module", "keyswitch", "d4ns", "reed", "disconnect", "fuse", "thermostat", "pirani", "gland", "q1", "q2", "q3", "d1", "d2",
      "lead_1"), black),
    (("hose", "gas_tube", "coax", "loop_cable", "gasket", "pad_", "seal"), rubber),
    (("plate", "disc", "cooler", "heatsink", "clamp_"), alu),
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
    return next((m() for words, m in NAMES if any(w in n for w in words)), steel())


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
    c.data.bevel_depth = 1.0      # mm, like the mesh
    c.data.materials.clear()
    c.data.materials.append(F.mat("bond", (0.55, 0.68, 0.72), 0.0, 0.3))


def cut_front(o, y):
    """Take away everything in front of the plane at y (mm) and close the cut."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    cut = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, y, 0), plane_no=(0, -1, 0), clear_outer=True)
    bmesh.ops.triangle_fill(bm, edges=[e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)], use_beauty=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()


sc = F.reset(samples=nums[1], res=(nums[0], nums[0] * 2 // 3), gpu="cpu" not in args)
# light bounced off polished metal only comes out as grain at these sample counts
sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
sc.cycles.blur_glossy = 1.0
sc.cycles.sample_clamp_indirect = 2.0
objs = F.load(stl, skip=SKIP, material=material)
parts = [o for o, _ in objs.values()]
bpy.context.view_layer.update()
pts = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]      # the meshes are in mm, the objects scale them
mid = [(min(p[k] for p in pts) + max(p[k] for p in pts)) / 2 for k in (0, 1)]
for o in parts:
    o.location = (-mid[0], -mid[1], 0)
bpy.context.view_layer.update()
F.studio(floor_z=0, key=1.0)
turn = Matrix.Rotation(math.radians(AZ - 34), 4, "Z")      # the lights keep their place beside the camera
for o in sc.collection.objects:
    if o.type == "LIGHT":
        o.matrix_world = turn @ Matrix.LocRotScale(o.location, o.rotation_euler, None)
if "cover" in objs:
    edges(objs["cover"][0])
if slug == "hts-coil":
    cut_front(objs["xps_box"][0], -74.9)      # the inside of its front wall
shown = [o for o, item in objs.values() if REACH is None or item["hi"][0] < REACH]
F.fit(F.camera((0, 0, 0.1), az=AZ, el=EL, dist=3, lens=70), shown, 0.04)
F.render(out)
