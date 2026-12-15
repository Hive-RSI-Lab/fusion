"""Cutaway render of the ARC-class concept: blender -b -P media/src/reactor_still.py -- REACTOR.json OUT.png"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusor_scene as F  # noqa: E402

N_TF = 18          # drawn for illustration; the neutronics model smears the coils into a shell
OPEN = 100.0       # degrees of the torus cut away, centred on -Y (toward the camera)

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
g = json.loads(Path(src).read_text())
sc = F.reset(samples=96, res=(1920, 1080))
curves, names = g["curves"], ["sol"] + g["layers"]


def build(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(35))
    return o


def at(r, z, phi):
    return (r * math.cos(phi), r * math.sin(phi), z)


def ring(name, inner, outer, mat, phi0, phi1, steps=160):
    """Solid between two closed R-Z curves (same point count), revolved from phi0 to phi1, ends capped."""
    n = len(outer)
    verts, faces = [], []
    for s in range(steps + 1):
        phi = phi0 + (phi1 - phi0) * s / steps
        verts += [at(r, z, phi) for r, z in outer]
        if inner:
            verts += [at(r, z, phi) for r, z in inner]
    m = n * (2 if inner else 1)
    for s in range(steps):
        a, b = s * m, (s + 1) * m
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, b + i, b + j, a + j))
            if inner:
                faces.append((a + n + i, a + n + j, b + n + j, b + n + i))
    for s, flip in ((0, False), (steps, True)):
        k = s * m
        if inner:
            for i in range(n):
                j = (i + 1) % n
                f = (k + i, k + j, k + n + j, k + n + i)
                faces.append(f[::-1] if flip else f)
        else:
            f = tuple(range(k, k + n))
            faces.append(f[::-1] if flip else f)
    o = build(name, verts, faces, mat)
    for p in o.data.polygons[-(2 * n if inner else 2):]:   # flat section faces
        p.use_smooth = False
    return o


phi0 = math.radians(-90 + OPEN / 2)
phi1 = math.radians(270 - OPEN / 2)

steel = F.mat("steel", (0.55, 0.57, 0.6), metal=1.0, rough=0.32)
flibe = F.mat("flibe", (0.015, 0.42, 0.36), rough=0.22)
shield = F.mat("shield", (0.2, 0.22, 0.26), metal=0.6, rough=0.55)
coil = F.mat("coil", (0.72, 0.31, 0.09), metal=1.0, rough=0.34)
plasma = F.mat("plasma", (0.3, 0.08, 0.5), rough=0.5, emit=None)


def layer(name, first, last, mat):
    i, j = names.index(first), names.index(last)
    ring(name, curves[i - 1], curves[j], mat, phi0, phi1)


layer("vacuum_vessel", "fw", "vv_outer", steel)
layer("flibe", "tank", "tank", flibe)
layer("tank_wall", "tank_wall", "tank_wall", steel)
layer("shield", "shield", "shield", shield)

# plasma: an emitting skin, brighter where seen edge on
nt = plasma.node_tree
bsdf = nt.nodes["Principled BSDF"]
lw = nt.nodes.new("ShaderNodeLayerWeight")
lw.inputs["Blend"].default_value = 0.35
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.22, 0.03, 0.45, 1)
ramp.color_ramp.elements[1].color = (1.0, 0.35, 0.65, 1)
nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs[0], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.5
bsdf.inputs["Base Color"].default_value = (0, 0, 0, 1)
# lower single null: the model has no divertor, so the X-point, legs and slot are drawn for illustration
R0, a, kap = g["R0"], g["a"], g["kappa"]
xr, xz = R0 - 0.45 * a, -kap * a * 0.97


def bez(p0, p1, p2, n=36):
    return [[(1 - t) ** 2 * p0[k] + 2 * (1 - t) * t * p1[k] + t * t * p2[k] for k in (0, 1)]
            for t in (i / n for i in range(n))]


upper = [p for p in g["plasma"] if p[1] >= 0]
upper.sort(key=lambda p: math.atan2(p[1], p[0] - R0))       # outboard midplane -> inboard midplane
shape = (upper + bez((R0 - a, 0), (R0 - a, -0.62 * kap * a), (xr, xz))
         + bez((xr, xz), (R0 + 0.75 * a, -0.78 * kap * a), (R0 + a, 0)))
ring("plasma", None, shape, plasma, phi0, phi1)

# divertor legs and the slot they end in, on the two cut faces
dark = F.mat("slot", (0.01, 0.01, 0.012), rough=0.9)
floor_z = xz - 0.33
for phi, sgn in ((phi0, -1), (phi1, 1)):
    off = sgn * 0.012 / R0
    for name, pts, mat in (
            ("leg_in", [(xr, xz), (xr - 0.28, floor_z)], plasma), ("leg_out", [(xr, xz), (xr + 0.36, floor_z)], plasma),
            ("slot", [(xr - 0.52, floor_z - 0.03), (xr + 0.62, floor_z - 0.03)], dark)):
        (r0, z0), (r1, z1) = pts
        nr, nz = -(z1 - z0), r1 - r0
        w = (0.085 if name == "slot" else 0.022) / math.hypot(nr, nz)
        q = [(r0 - nr * w, z0 - nz * w), (r1 - nr * w, z1 - nz * w), (r1 + nr * w, z1 + nz * w), (r0 + nr * w, z0 + nz * w)]
        build(f"{name}{sgn}", [at(r, z, phi + off) for r, z in q], [(0, 1, 2, 3)], mat, smooth=False)

# central solenoid: stacked modules in the hole (not part of the neutronics model)
cs_r = min(r for r, _ in curves[-1]) - 0.04
cs_h = 0.86 * max(z for _, z in curves[-1])
cs = F.mat("solenoid", (0.55, 0.6, 0.68), metal=1.0, rough=0.28)
for k in range(6):
    z0, z1 = -cs_h + k * cs_h / 3 + 0.04, -cs_h + (k + 1) * cs_h / 3 - 0.04
    prof = [(0.22, z0), (cs_r, z0), (cs_r, z1), (0.22, z1)]
    o = ring(f"cs{k}", None, prof, cs, 0.0, 2 * math.pi, steps=96)
    o.data.set_sharp_from_angle(angle=math.radians(35))

# TF coils: D-shaped, between the last two curves
ci, co = curves[names.index("coil_front") - 1], curves[-1]
n = len(co)
kept = 0
for k in range(N_TF):
    c = 2 * math.pi * (k + 0.5) / N_TF - math.pi / 2
    deg = math.degrees(math.atan2(math.sin(c + math.pi / 2), math.cos(c + math.pi / 2)))
    if abs(deg) < OPEN / 2 + 6:
        continue
    verts = []
    for side in (-1, 1):
        for curve in (ci, co):
            for r, z in curve:
                half = min(0.17, 0.30 * 2 * math.pi * r / N_TF)      # metres of toroidal half width
                x, y = r, side * half
                verts.append((x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c), z))
    faces = []
    for i in range(n):
        j = (i + 1) % n
        li, lo, hi, ho = 0, n, 2 * n, 3 * n
        faces += [(lo + i, lo + j, ho + j, ho + i), (li + i, hi + i, hi + j, li + j),
                  (li + i, li + j, lo + j, lo + i), (hi + i, ho + i, ho + j, hi + j)]
    build(f"tf{k}", verts, faces, coil)
    kept += 1
print("coils drawn", kept)

zmin = min(z for _, z in co)
F.studio(floor_z=zmin - 0.02)
bpy.data.objects["floor"].scale = (20, 20, 1)
# the studio lights are sized for a 1 m machine; this one is about 14 m across
for o in sc.collection.objects:
    if o.type == "LIGHT":
        o.location = o.location * 9.0
        o.data.size *= 9.0
        o.data.energy *= 60.0
for i, phi in enumerate((200, 340)):
    li = bpy.data.lights.new(f"glow{i}", "POINT")
    li.color, li.energy, li.shadow_soft_size = (0.8, 0.25, 0.9), 250.0, 0.5
    o = bpy.data.objects.new(li.name, li)
    sc.collection.objects.link(o)
    o.location = at(g["R0"], 0.0, math.radians(phi))

cam = F.camera((0, 0, 0), az=14, el=27, dist=45, lens=85)
F.fit(cam, [o for o in sc.collection.objects if o.type == "MESH" and o.name != "floor"], margin=0.06)
F.render(out)
