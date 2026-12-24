"""Shared Blender scene for the fusor visuals: parts from export_fusor.py, materials, lights, camera."""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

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


def mesh_mat(name, pitch=0.05, wire=0.0011):
    """Welded mesh: opaque wires on a procedural square grid, clear in between (object coords, m)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.25, 0.27, 0.29, 1)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.4
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nrm = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(geo.outputs["True Normal"], nrm.inputs[0])

    def math_node(op, a, b=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    acc = None
    for axis in "XYZ":
        f = math_node("FRACT", math_node("DIVIDE", sep.outputs[axis], pitch))
        line = math_node("LESS_THAN", f, wire / pitch)
        # a wire family runs only on faces that contain this axis
        facing = math_node("LESS_THAN", math_node("ABSOLUTE", nrm.outputs[axis]), 0.5)
        line = math_node("MULTIPLY", line, facing)
        acc = line if acc is None else math_node("MAXIMUM", acc, line)
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(acc, mix.inputs[0])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(bsdf.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def material_for(item):
    n, g, p = item["name"], item["group"], item["potential"]
    steel = lambda: mat("steel304", (0.56, 0.57, 0.58), 1.0, 0.28)
    alu = lambda: mat("alu6061", (0.72, 0.73, 0.75), 1.0, 0.42)
    if n.startswith("panel"):
        return mesh_mat("mesh_" + n)
    if n == "door":
        return mesh_mat("mesh_door")
    if n == "cage_frame":
        return mat("cage_anod", (0.04, 0.045, 0.05), 0.8, 0.45)
    if n in ("hv_pin", "coupler", "stalk_rod"):
        return mat("hv_copper", (0.93, 0.43, 0.22), 1.0, 0.25)
    if n == "grid":
        return mat("tantalum", (0.33, 0.30, 0.36), 1.0, 0.3)
    if n in ("hv_feedthrough", "stalk_sleeve"):
        return mat("alumina", (0.85, 0.82, 0.74), 0.0, 0.35)
    if n == "bushing":
        return mat("acetal", (0.80, 0.79, 0.75), 0.0, 0.4)
    if n in ("ft_collar_lead", "turbo_band"):
        return mat("lead", (0.16, 0.18, 0.22), 1.0, 0.55)
    if n == "ft_collar":
        return alu()
    if n == "lead_glass":
        return mat("leadglass", (0.95, 0.80, 0.35), 0.0, 0.05, trans=1.0, ior=1.7)
    if n == "viewport":
        return steel()
    if n == "camera_hood":
        return mat("black_anod", (0.02, 0.02, 0.022), 0.7, 0.45)
    if n == "turbo":
        return mat("turbo", (0.30, 0.31, 0.33), 1.0, 0.35)
    if n == "rough_pump":
        return mat("pump_paint", (0.015, 0.08, 0.16), 0.2, 0.35)
    if n == "moderator":
        return mat("hdpe", (0.62, 0.70, 0.78), 0.0, 0.55)
    if n in ("pirani", "cdg"):
        return mat("gauge", (0.05, 0.06, 0.07), 0.5, 0.4)
    if g == "tank":
        return mat("tank_alu", (0.55, 0.58, 0.60), 1.0, 0.5)
    if g == "control":
        return mat("petg", (0.02, 0.22, 0.20), 0.0, 0.4)
    if g == "stand":
        return alu()
    return steel()


def load(stl_dir, skip=(), section=False, material=material_for):
    """Import every part; returns {name: (object, item)}. section=True loads the y >= 0 halves."""
    stl_dir = Path(stl_dir)
    objs = {}
    for item in json.loads((stl_dir / "items.json").read_text()):
        if item["name"] in skip or (section and item["cut"] is False):
            continue
        suffix = "_cut" if section and item["cut"] else ""
        bpy.ops.wm.stl_import(filepath=str(stl_dir / f"{item['name']}{suffix}.stl"), global_scale=0.001)
        o = bpy.context.selected_objects[0]
        o.name = item["name"]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bm.to_mesh(o.data)
        bm.free()
        # smooth round surfaces, keep edges over 35 degrees sharp
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(35))
        o.data.materials.clear()
        o.data.materials.append(material(item))
        if suffix:                    # paint the faces lying in the cut plane
            o.data.materials.append(mat("section", (0.42, 0.075, 0.008), 0.0, 0.6))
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
