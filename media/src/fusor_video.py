"""Assembly animation frames: parts fly in by build order, orbit, then a section with the grid glow.

blender -b -P media/src/fusor_video.py -- STL_DIR FRAMES_DIR [frame ...]
Without frame numbers every missing frame is rendered (safe to re-run). fusor_video.sh runs this and makes the mp4.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusor_scene as F  # noqa: E402

FPS = 24
END = 32.0
CUT = 24.5                 # seconds: the section view starts
FLY = 0.9                  # seconds one part takes to arrive
# (start, last arrival, groups) in build order
PHASES = [(0.3, 3.0, ("stand",)), (3.0, 5.5, ("chamber",)), (5.5, 10.0, ("port", "pump", "detector")),
          (10.0, 13.5, ("hv", "tank")), (13.5, 17.5, ("cage",)), (17.5, 19.3, ("control",))]

args = sys.argv[sys.argv.index("--") + 1:]
stl, out = args[0], Path(args[1])
only = [int(a) for a in args[2:]]
out.mkdir(parents=True, exist_ok=True)

sc = F.reset(samples=32)
sc.render.use_persistent_data = True
F.studio()
whole = F.load(stl)
half = F.load(stl, section=True)
for n, (o, i) in list(half.items()):
    if not i["cut"]:
        bpy.data.objects.remove(o)
        del half[n]
bpy.context.view_layer.update()


def centre(o):
    return sum((Vector(c) for c in o.bound_box), Vector()) / 8


def start_offset(name, group, c):
    if group == "stand":
        return Vector((0, 0, 1.3))
    if group in ("chamber", "hv"):
        return Vector((0, 0, 1.0))
    if group == "tank":
        return Vector((1.1, 0, 0.2))
    if group == "control":
        return Vector((0.9, -0.4, 0))
    if name == "cage_frame":
        return Vector((0, 0, 2.2))
    if name == "door":
        return Vector((0, -1.3, 0))
    if group == "cage":
        if name == "panel_top":
            return Vector((0, 0, 1.3))
        return Vector((c.x, c.y, 0)).normalized() * 1.1
    d = c.normalized()
    return Vector((0, -1.0, 0)) if d.z < -0.5 else d * 0.8


parts = []                 # (object, arrival start, offset)
for t0, t1, groups in PHASES:
    group_parts = [(n, o, i) for n, (o, i) in whole.items() if i["group"] in groups]
    group_parts.sort(key=lambda p: (groups.index(p[2]["group"]), centre(p[1]).z if p[2]["group"] == "stand" else 0))
    step = (t1 - t0 - FLY) / max(1, len(group_parts) - 1)
    for k, (n, o, i) in enumerate(group_parts):
        parts.append((o, t0 + k * step, start_offset(n, i["group"], centre(o))))


def view(az, el, groups):
    """Camera pose (az, el, target, dist) that frames the finished parts of these groups."""
    shown = [o for o, i in whole.values() if i["group"] in groups]
    for o, _ in whole.values():
        o.hide_render = o not in shown
    cam = F.camera((0, 0, -0.3), az, el, 5.0, lens=65)
    F.fit(cam, shown, margin=0.12)
    bpy.context.view_layer.update()
    forward = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    return az, el, cam.location + forward * 5.0, 5.0


STAND, VAC = ("stand",), ("stand", "chamber", "port", "pump", "detector")
ALL = VAC + ("hv", "tank", "cage", "control")
KEYS = [(0.0, view(-28, 18, STAND)), (3.0, view(-18, 20, STAND + ("chamber",))),
        (5.5, view(-6, 22, VAC)), (10.0, view(8, 22, VAC)), (13.5, view(20, 19, VAC + ("hv", "tank"))),
        (17.5, view(28, 17, ALL)), (19.5, view(31, 17, ALL)), (CUT, view(66, 16, ALL))]

# the glow: a ball of emission that fades out from the grid centre
grid_c = whole["grid"][0].matrix_world @ centre(whole["grid"][0])    # STL units are mm
radius = max(whole["grid"][0].dimensions) / 2
bpy.ops.mesh.primitive_uv_sphere_add(radius=radius * 1.15, location=grid_c, segments=48, ring_count=24)
glow = bpy.context.object
gm = bpy.data.materials.new("glow")
gm.use_nodes = True
nt = gm.node_tree
nt.nodes.remove(nt.nodes["Principled BSDF"])
tc = nt.nodes.new("ShaderNodeTexCoord")
length = nt.nodes.new("ShaderNodeVectorMath")
length.operation = "LENGTH"
nt.links.new(tc.outputs["Object"], length.inputs[0])
fall = nt.nodes.new("ShaderNodeMapRange")
fall.inputs["From Min"].default_value, fall.inputs["From Max"].default_value = radius * 1.1, 0.0
nt.links.new(length.outputs["Value"], fall.inputs["Value"])
curve = nt.nodes.new("ShaderNodeMath")
curve.operation = "POWER"
curve.inputs[1].default_value = 3.0
nt.links.new(fall.outputs[0], curve.inputs[0])
power = nt.nodes.new("ShaderNodeMath")
power.operation = "MULTIPLY"
nt.links.new(curve.outputs[0], power.inputs[0])
emit = nt.nodes.new("ShaderNodeEmission")
emit.inputs["Color"].default_value = (0.45, 0.12, 1.0, 1)
nt.links.new(power.outputs[0], emit.inputs["Strength"])
nt.links.new(emit.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
glow.data.materials.append(gm)


def point(name, loc, color):
    li = bpy.data.lights.new(name, "POINT")
    li.color, li.shadow_soft_size = color, 0.008
    o = bpy.data.objects.new(name, li)
    sc.collection.objects.link(o)
    o.location = loc
    return o


spill = point("spill", grid_c, (0.62, 0.35, 1.0))
studio_lights = [(o, o.data.energy) for o in sc.collection.objects if o.type == "LIGHT" and o != spill]
floor = bpy.data.objects["floor"]


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def pose(t):
    if t >= CUT:
        u = smooth((t - CUT) / (END - 1.0 - CUT))
        az, el = -4 + 18 * u, 9 - 3 * u
        target = Vector((0, 0, 0.03)).lerp(grid_c, u)
        return az, el, target, 1.62 - 0.92 * u
    for (ta, a), (tb, b) in zip(KEYS, KEYS[1:]):
        if ta <= t <= tb:
            u = (t - ta) / (tb - ta)
            u = u if ta >= 19.5 else smooth(u)
            return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2].lerp(b[2], u), a[3] + (b[3] - a[3]) * u


def set_frame(t):
    section = t >= CUT
    for o, t0, off in parts:
        u = min(1.0, max(0.0, (t - t0) / FLY))
        o.location = off * (1 - u) ** 3
        o.hide_render = t < t0
    for n, (o, i) in whole.items():
        if section:
            o.hide_render = i["group"] in ("cage", "tank", "control", "detector") or n in ("blank-Y", "saddle4") or n in half
    for o, _ in half.values():
        o.hide_render = not section
    floor.hide_render = section
    for o, energy in studio_lights:
        o.data.energy = energy * (0.5 if section else 1.0)
    ramp = smooth((t - (CUT + 1.5)) / 3.0) * (1 + 0.06 * math.sin(t * 9.0))
    glow.hide_render = spill.hide_render = not (section and ramp > 0)
    power.inputs[1].default_value = 2500.0 * ramp
    spill.data.energy = 0.08 * ramp
    az, el, target, dist = pose(t)
    F.camera(target, az, el, dist, lens=65)


frames = only or range(int(END * FPS))
for f in frames:
    path = out / f"f{f:04d}.png"
    if path.exists() and not only:
        continue
    set_frame(f / FPS)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
print("frames done", flush=True)
