"""Shared Blender scene for the fusor visuals: parts from export_fusor.py, materials, the workshop, camera."""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import surfaces as S  # noqa: E402

FLOOR = -1.0          # m, floor height in the CAD frame (chamber centre is the origin)


def reset(samples=128, res=(1920, 1080), gpu=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA") if gpu else ():
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.refresh_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            break
    print("render_device:", sc.cycles.device, flush=True)
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.cycles.denoising_use_gpu = gpu
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    return sc


def mat(name, color, metal=0.0, rough=0.5, alpha=1.0, trans=0.0, ior=1.45, emit=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["IOR"].default_value = ior
    if emit:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def mesh_mat(name, pitch=0.0127, wire=0.00107):
    """Welded mesh: wires on a square grid that moves with its panel, clear in between (m)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.55, 0.56, 0.57, 1)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.42
    tc, pos, nrm = new("ShaderNodeTexCoord"), new("ShaderNodeSeparateXYZ"), new("ShaderNodeSeparateXYZ")
    link(tc.outputs["Object"], pos.inputs[0])
    link(tc.outputs["Normal"], nrm.inputs[0])

    def op(kind, a, b=None):
        n = new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            elif v is not None:
                link(v, n.inputs[i])
        return n.outputs[0]

    acc = None
    for axis in "XYZ":
        line = op("LESS_THAN", op("FRACT", op("DIVIDE", pos.outputs[axis], pitch)), wire / pitch)
        # a wire family runs only on faces that contain this axis
        line = op("MULTIPLY", line, op("LESS_THAN", op("ABSOLUTE", nrm.outputs[axis]), 0.5))
        acc = line if acc is None else op("MAXIMUM", acc, line)
    mix = new("ShaderNodeMixShader")
    link(acc, mix.inputs[0])
    link(new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    link(bsdf.outputs[0], mix.inputs[2])
    link(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


SKIN = {             # name: colour, metal, roughness, then the small variations (surfaces.mat)
    "steel": ((0.61, 0.605, 0.59), 1, 0.27, dict(rvar=0.05, rscale=14, cvar=0.03, cscale=9, bump=0.05, bscale=900, bevel=0.0007)),
    "pipe": ((0.60, 0.595, 0.58), 1, 0.33, dict(rvar=0.06, rscale=11, cvar=0.03, cscale=6, bump=0.06, bscale=1200)),
    "bolt": ((0.50, 0.495, 0.48), 1, 0.30, dict(bevel=0.0004)),
    "extrusion": ((0.72, 0.725, 0.73), 1, 0.40, dict(rvar=0.05, rscale=9, cvar=0.03, stretch=(1, 1, 0.1), bevel=0.0006)),
    "plate": ((0.70, 0.705, 0.71), 1, 0.37, dict(rvar=0.09, rscale=7, cvar=0.04, cscale=5, bump=0.05, bscale=260, stretch=(1, 14, 1), bevel=0.0008)),
    "tank": ((0.60, 0.61, 0.615), 1, 0.43, dict(rvar=0.08, rscale=6, cvar=0.05, cscale=5, bump=0.06, bscale=300, bevel=0.0012)),
    "cage": ((0.022, 0.023, 0.025), 0.4, 0.40, dict(rvar=0.05, rscale=9, bevel=0.0008)),
    "black": ((0.020, 0.020, 0.022), 0.5, 0.42, dict(rvar=0.05, rscale=12, bevel=0.0006)),
    "copper": ((0.80, 0.36, 0.19), 1, 0.28, dict(rvar=0.06, rscale=60)),
    "tantalum": ((0.30, 0.28, 0.31), 1, 0.30, {}),
    "ceramic": ((0.83, 0.80, 0.73), 0, 0.22, dict(cvar=0.015, cscale=12, bevel=0.0008)),
    "acetal": ((0.80, 0.795, 0.77), 0, 0.38, dict(bevel=0.0008)),
    "polyethylene": ((0.66, 0.665, 0.65), 0, 0.46, dict(rvar=0.10, rscale=9, cvar=0.05, cscale=7, bump=0.16, bscale=150, stretch=(1, 1, 7), bevel=0.0016, milky=0.35)),
    "lead": ((0.17, 0.175, 0.19), 0.7, 0.55, dict(rvar=0.08, rscale=30, cvar=0.12, cscale=20, bump=0.2, bscale=120)),
    "turbo": ((0.42, 0.425, 0.435), 1, 0.34, dict(rvar=0.05, rscale=12, bevel=0.0008)),
    "gauge": ((0.075, 0.08, 0.088), 0, 0.38, dict(rvar=0.05, rscale=14, bevel=0.0015)),
    "print": ((0.125, 0.13, 0.138), 0, 0.50, dict(cvar=0.03, cscale=8, bump=0.10, bscale=420, stretch=(0.03, 0.03, 1), bevel=0.0008)),
    "pump blue": ((0.028, 0.085, 0.21), 0, 0.34, dict(rvar=0.05, rscale=12, bump=0.06, bscale=260, bevel=0.0015)),
    "pump grey": ((0.33, 0.34, 0.35), 0.2, 0.42, dict(rvar=0.06, rscale=12, cvar=0.03, bump=0.12, bscale=300, bevel=0.0015)),
    "rubber": ((0.018, 0.018, 0.019), 0, 0.62, dict(bevel=0.001)),
    "cut": ((0.46, 0.026, 0.018), 0, 0.44, dict(rvar=0.05, rscale=14, cvar=0.03, cscale=9, bump=0.03, bscale=500)),
}
PARTS = {"cage_frame": "cage", "hv_pin": "copper", "coupler": "copper", "stalk_rod": "copper", "grid": "tantalum",
         "hv_feedthrough": "ceramic", "stalk_sleeve": "ceramic", "bushing": "acetal", "ft_collar_lead": "lead",
         "turbo_band": "lead", "ft_collar": "plate", "camera_hood": "black", "turbo": "turbo", "moderator": "polyethylene",
         "pirani": "gauge", "cdg": "gauge", "cross": "pipe", "gauge_tee": "pipe", "top_plate": "plate", "shelf": "plate"}
GROUPS = {"tank": "tank", "control": "print", "stand": "extrusion"}


def skin(name):
    color, metal, rough, more = SKIN[name]
    return bpy.data.materials.get(name) or S.mat(name, color, metal, rough, **more)


def material_for(item):
    n = item["name"]
    if n.startswith("panel") or n == "door":
        return mesh_mat("mesh")
    if n == "lead_glass":
        return mat("leadglass", (0.93, 0.86, 0.55), 0.0, 0.03, trans=1.0, ior=1.7)
    return skin(PARTS.get(n) or GROUPS.get(item["group"], "steel"))


def load(stl_dir, skip=(), section=False, whole=(), material=material_for):
    """Import every part; returns {name: (object, item)}. section=True loads the y >= 0 halves, apart from the parts in whole."""
    stl_dir = Path(stl_dir)
    objs = {}
    for item in json.loads((stl_dir / "items.json").read_text()):
        if item["name"] in skip or (section and item["cut"] is False):
            continue
        suffix = "_cut" if section and item["cut"] and item["name"] not in whole else ""
        bpy.ops.wm.stl_import(filepath=str(stl_dir / f"{item['name']}{suffix}.stl"), global_scale=0.001)
        o = bpy.context.selected_objects[0]
        o.name = item["name"]
        o.data.transform(o.matrix_world)               # from here on everything is in metres
        o.matrix_world = Matrix()
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        wires = item["name"] == "door" or item["name"].startswith("panel")
        if wires:                                      # a mesh panel is one sheet of wires, the CAD draws it as a thin plate
            side = 0.25 * max(f.calc_area() for f in bm.faces)
            bmesh.ops.delete(bm, context="FACES", geom=[
                f for f in bm.faces if (sum(f.normal) > 0 if f.calc_area() > side else item["name"] != "door")])
        bm.to_mesh(o.data)
        bm.free()
        # smooth round surfaces, keep edges over 35 degrees sharp
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(35))
        o.data.materials.clear()
        o.data.materials.append(material(item))
        if item["name"] == "door":    # the sheet sits in a steel frame
            o.data.materials.append(skin("cage"))
            for f in o.data.polygons:
                f.material_index = int(f.area <= side)
        if suffix:                    # paint the faces lying in the cut plane
            o.data.materials.append(skin("cut"))
            for f in o.data.polygons:
                if f.normal.y < -0.999 and abs(f.center.y) < 2e-5:
                    f.material_index = 1
        objs[item["name"]] = (o, item)
    return objs


def studio(floor_z=FLOOR, key=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.012, 0.015, 0.022, 1)
    bg.inputs["Strength"].default_value = 1.0

    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, floor_z - 0.0005))
    fl = bpy.context.object
    fl.name = "floor"
    fl.data.materials.append(mat("floor", (0.022, 0.025, 0.03), 0.0, 0.35))

    def area(name, loc, energy, size, color):
        li = bpy.data.lights.new(name, "AREA")
        li.energy = energy * key
        li.size = size
        li.color = color
        o = bpy.data.objects.new(name, li)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, -0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o

    area("key", (-1.6, -2.2, 1.6), 75, 1.4, (1.0, 0.95, 0.88))
    area("fill", (2.6, -1.0, 0.4), 30, 2.0, (0.75, 0.85, 1.0))
    area("rim", (0.8, 2.2, 1.2), 90, 0.8, (0.55, 0.72, 1.0))
    area("top", (0.0, -0.2, 2.2), 30, 1.6, (1.0, 1.0, 1.0))


def camera(target, az, el, dist, lens=70):
    """Camera looking at target; az 0 = from -Y (the door side), positive toward +X; degrees."""
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    a, e = math.radians(az), math.radians(el)
    t = Vector(target)
    cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.01
    return cam


def fit(cam, objs, margin=0.07):
    """Move the camera (keeping its direction) so every visible object is inside the frame."""
    sc = bpy.context.scene
    pts = [o.matrix_world @ v.co for o in objs if not o.hide_render for v in o.data.vertices]
    bpy.context.view_layer.update()
    rot = cam.rotation_euler.to_matrix()
    local = [rot.transposed() @ p for p in pts]          # camera axes: x right, y up, z toward viewer
    tan_x = cam.data.sensor_width / 2 / cam.data.lens * (1 - margin)
    tan_y = tan_x * sc.render.resolution_y / sc.render.resolution_x
    # per axis: the two planes of the view pyramid that touch the outermost points
    spans = []
    for axis, t in ((0, tan_x), (1, tan_y)):
        hi = max(p[axis] + t * p.z for p in local)
        lo = min(p[axis] - t * p.z for p in local)
        spans.append(((hi + lo) / 2, (hi - lo) / 2 / t))
    (cx, zx), (cy, zy) = spans
    cam.location = rot @ Vector((cx, cy, max(zx, zy)))


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("wrote", path, flush=True)
