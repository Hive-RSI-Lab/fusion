"""Draw our reactor design, cut open, standing in its hall.

blender -b -P media/src/reactor_still.py -- REACTOR.json OUT.blend [WIDTH HEIGHT SAMPLES]
blender -b OUT.blend -o OUT_#### -f 1 -- --cycles-device OPTIX

REACTOR.json comes from export_reactor.py. Everything between the plasma and the coils follows it. The number of
coils and everything outside them (ring coils, solenoid, legs, pipes, the hall) is drawn by hand.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

src, out, *rest = sys.argv[sys.argv.index("--") + 1:]
W, H, SAMPLES = (int(x) for x in (rest or (1920, 1080, 160)))
g = json.loads(Path(src).read_text())
curves = [[tuple(p) for p in c] for c in g["curves"]]
names = ["sol"] + g["layers"]
N = len(curves[0])
random.seed(4)

N_TF = 18
CUT = math.radians(50)                         # the slice taken out is 50 degrees each side of -Y
PHI0, PHI1 = -math.pi / 2 + CUT, 1.5 * math.pi - CUT
FLOOR = -8.2

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


# ---- materials ----
def mat(name, color, metal=0.0, rough=0.5, rvar=0.0, rscale=3.0, cvar=0.0, cscale=1.0, bump=0.0, bscale=60.0,
        stretch=(1, 1, 1), island=0.0, bevel=0.0):
    """One surface. rvar/cvar: patches of roughness and tone. bump: fine grain. island: tone change from part to part."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    new, link = nt.nodes.new, nt.links.new
    tc, mp, info = new("ShaderNodeTexCoord"), new("ShaderNodeMapping"), new("ShaderNodeObjectInfo")
    mp.inputs["Scale"].default_value = stretch
    link(tc.outputs["Object"], mp.inputs[0])

    def noise(scale, detail=6):
        n = new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        link(mp.outputs[0], n.inputs["Vector"])
        w = new("ShaderNodeMath")
        w.operation = "MULTIPLY"
        w.inputs[1].default_value = 90.0
        link(info.outputs["Random"], w.inputs[0])
        link(w.outputs[0], n.inputs["W"])
        return n.outputs[0]

    def span(v, lo, hi, a=0.32, c=0.68):
        r = new("ShaderNodeMapRange")
        for i, x in enumerate((a, c, lo, hi)):
            r.inputs[i + 1].default_value = x
        link(v, r.inputs[0])
        return r.outputs[0]

    if rvar:
        link(span(noise(rscale), max(0.03, rough - rvar), min(1, rough + rvar)), b.inputs["Roughness"])
    if cvar or island:
        hsv = new("ShaderNodeHueSaturation")
        hsv.inputs["Color"].default_value = (*color, 1)
        v = span(noise(cscale), 1 - cvar, 1 + cvar)
        if island:
            geo, mul = new("ShaderNodeNewGeometry"), new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            link(span(geo.outputs["Random Per Island"], 1 - island, 1 + island, 0, 1), mul.inputs[0])
            link(v, mul.inputs[1])
            v = mul.outputs[0]
        link(v, hsv.inputs["Value"])
        link(hsv.outputs[0], b.inputs["Base Color"])
    last = None
    if bevel:
        bv = new("ShaderNodeBevel")
        bv.samples = 4
        bv.inputs["Radius"].default_value = bevel
        last = bv.outputs[0]
        link(last, b.inputs["Normal"])
    if bump:
        bp = new("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, 0.004
        link(noise(bscale, 8), bp.inputs["Height"])
        if last:
            link(last, bp.inputs["Normal"])
        link(bp.outputs[0], b.inputs["Normal"])
    return m


def panels(m, size, gap, depth, axis="xz", holes=0.0):
    """Joint lines between cast panels, and the holes the formwork ties leave."""
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    b = nt.nodes["Principled BSDF"]
    tc, sp = new("ShaderNodeTexCoord"), new("ShaderNodeSeparateXYZ")
    link(tc.outputs["Object"], sp.inputs[0])

    def op(kind, a, c=0.0):
        n = new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate((a, c)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                link(v, n.inputs[i])
        return n.outputs[0]

    def edge(coord, pitch):                     # metres to the nearest joint
        return op("MULTIPLY", op("SUBTRACT", 0.5, op("ABSOLUTE", op("SUBTRACT", op("FRACT", op("DIVIDE", coord, pitch)), 0.5))), pitch)

    u, v = (sp.outputs["XYZ".index(a.upper())] for a in axis)
    eu, ev = edge(u, size[0]), edge(v, size[1])
    line = op("LESS_THAN", op("MINIMUM", eu, ev), gap)
    if holes:
        hu, hv = op("SUBTRACT", eu, size[0] * 0.22), op("SUBTRACT", ev, size[1] * 0.25)
        d = op("SQRT", op("ADD", op("MULTIPLY", hu, hu), op("MULTIPLY", hv, hv)))
        line = op("MAXIMUM", line, op("LESS_THAN", d, holes))
    old = b.inputs["Base Color"].links
    mix = new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    link(op("MULTIPLY", line, depth), mix.inputs[0])
    if old:
        link(old[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = b.inputs["Base Color"].default_value
    mix.inputs[7].default_value = (0.12, 0.12, 0.12, 1)
    link(mix.outputs[2], b.inputs["Base Color"])
    return m


def glow(name, color, power):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value, e.inputs[1].default_value = (*color, 1), power
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


STEEL = mat("steel", (0.56, 0.57, 0.585), 1, 0.36, rvar=0.09, rscale=2.2, cvar=0.05, cscale=0.8, bump=0.10, bscale=240, stretch=(1, 1, 6), bevel=0.02)
PLATE = mat("plate", (0.62, 0.63, 0.64), 1, 0.31, rvar=0.05, rscale=5, cvar=0.02, bump=0.08, bscale=300, bevel=0.012)
BOLT = mat("bolt", (0.33, 0.335, 0.35), 1, 0.42)
TUNGSTEN = mat("tiles", (0.27, 0.27, 0.275), 0.85, 0.40, rvar=0.10, rscale=8, island=0.22, bump=0.05, bscale=200)
BACK = mat("behind the tiles", (0.02, 0.02, 0.022), 0.4, 0.7)
CUTSTEEL = mat("cut steel, painted", (0.50, 0.035, 0.022), 0, 0.42, rvar=0.06, cvar=0.04, bump=0.04, bscale=120)
SALT = mat("cut salt, painted", (0.060, 0.150, 0.265), 0, 0.46, rvar=0.08, cvar=0.06, cscale=2, bump=0.04, bscale=120)
CUTSHIELD = mat("cut shield, painted", (0.42, 0.41, 0.375), 0, 0.5, rvar=0.06, cvar=0.04, bump=0.04, bscale=120)
COPPER = mat("tape stack", (0.50, 0.215, 0.10), 0.55, 0.42)
INSUL = mat("insulation", (0.035, 0.03, 0.028), 0, 0.55)
WRAP = mat("glass wrap", (0.050, 0.048, 0.044), 0, 0.36, rvar=0.07, rscale=1.2, cvar=0.12, cscale=0.9, bump=0.10, bscale=70)
LEG = mat("grey paint", (0.23, 0.255, 0.275), 0, 0.42, rvar=0.10, rscale=4, cvar=0.05, bump=0.08, bscale=90, bevel=0.015)
YELLOW = mat("yellow paint", (0.72, 0.36, 0.012), 0, 0.40, rvar=0.10, rscale=3, cvar=0.07, bump=0.08, bscale=80, bevel=0.01)
CLAD = mat("pipe cladding", (0.60, 0.61, 0.62), 1, 0.36, rvar=0.08, rscale=3, cvar=0.05, bump=0.10, bscale=9)
CABINET = mat("cabinet", (0.56, 0.57, 0.55), 0, 0.42, rvar=0.05, cvar=0.03, bevel=0.01)
GALV = mat("galvanised", (0.50, 0.51, 0.52), 1, 0.46, rvar=0.10, rscale=9, cvar=0.10, cscale=7)
DARK = mat("dark", (0.02, 0.021, 0.023), 0, 0.6)
WALLX = panels(mat("wall, facing y", (0.30, 0.295, 0.28), 0, 0.80, rvar=0.08, cvar=0.13, cscale=0.35, bump=0.35, bscale=16), (2.7, 1.8), 0.012, 0.8, "xz", 0.035)
WALLY = panels(mat("wall, facing x", (0.30, 0.295, 0.28), 0, 0.80, rvar=0.08, cvar=0.13, cscale=0.35, bump=0.35, bscale=16), (2.7, 1.8), 0.012, 0.8, "yz", 0.035)
CONCRETE = mat("concrete", (0.27, 0.265, 0.25), 0, 0.75, rvar=0.1, cvar=0.12, cscale=0.6, bump=0.35, bscale=18, bevel=0.03)
FLOORM = panels(mat("floor", (0.185, 0.20, 0.205), 0, 0.20, rvar=0.12, rscale=0.7, cvar=0.09, cscale=0.45, bump=0.05, bscale=14), (6.0, 6.0), 0.012, 0.75, "xy")
CEIL = mat("roof", (0.16, 0.165, 0.17), 0, 0.7)
LAMP = glow("lamp", (1.0, 0.93, 0.82), 12.0)


# ---- geometry ----
def build(name, verts, faces, mats, idx=None, smooth=True, bevel=0.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    for m in mats if isinstance(mats, (list, tuple)) else [mats]:
        me.materials.append(m)
    if idx:
        me.polygons.foreach_set("material_index", idx)
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(32))
    if bevel:
        b = o.modifiers.new("edge", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, 2, "ANGLE", math.radians(40)
    return o


def at(r, z, phi, side=0.0):
    c, s = math.cos(phi), math.sin(phi)
    return (r * c - side * s, r * s + side * c, z)


def ring(name, inner, outer, mat_, cut, phi0=PHI0, phi1=PHI1, steps=170):
    """Solid between two closed R-Z curves, turned from phi0 to phi1. The two flat ends get the `cut` paint."""
    n, verts, faces, idx = len(outer), [], [], []
    full = phi1 - phi0 > 2 * math.pi - 1e-6
    for s in range(steps + (0 if full else 1)):
        phi = phi0 + (phi1 - phi0) * s / steps
        verts += [at(r, z, phi) for r, z in outer] + [at(r, z, phi) for r, z in inner]
    m, rows = 2 * n, steps + (0 if full else 1)
    for s in range(steps):
        a, b = s * m, (s + 1) % rows * m
        for i in range(n):
            j = (i + 1) % n
            faces += [(a + i, b + i, b + j, a + j), (a + n + i, a + n + j, b + n + j, b + n + i)]
            idx += [0, 0]
    if not full:
        for s, flip in ((0, False), (steps, True)):
            k = s * m
            for i in range(n):
                j = (i + 1) % n
                f = (k + i, k + j, k + n + j, k + n + i)
                faces.append(f[::-1] if flip else f)
                idx.append(1)
    return build(name, verts, faces, [mat_, cut], idx)


def between(a, b, t):
    return [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a, b)]


def normal(c, i):
    a, b = c[(i - 1) % len(c)], c[(i + 1) % len(c)]
    t = (b[0] - a[0], b[1] - a[1])
    k = math.hypot(*t)
    return t[1] / k, -t[0] / k


def spaced(c, pitch):
    """Points every `pitch` metres round a closed curve, each with its outward normal."""
    pts, seg = c + [c[0]], []
    for p, q in zip(pts, pts[1:]):
        seg.append(math.dist(p, q))
    total, n = sum(seg), round(sum(seg) / pitch)
    res, i, run = [], 0, 0.0
    for k in range(n):
        want = total * k / n
        while run + seg[i] < want:
            run += seg[i]
            i += 1
        t = (want - run) / seg[i]
        p, q = pts[i], pts[i + 1]
        res.append(((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t), normal(c, i)))
    return res


class Mesh:
    """Collects many small parts into one object."""

    def __init__(self):
        self.v, self.f = [], []

    def prism(self, p, axis, r, h, n=6):
        """A short bar with n sides, standing on p along axis."""
        axis = Vector(axis).normalized()
        u = axis.orthogonal().normalized()
        w = axis.cross(u)
        k = len(self.v)
        for e in (0, h):
            for i in range(n):
                t = 2 * math.pi * i / n
                self.v.append(tuple(Vector(p) + axis * e + (u * math.cos(t) + w * math.sin(t)) * r))
        self.f += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)]
        self.f += [tuple(range(k + n, k + 2 * n)), tuple(range(k + n - 1, k - 1, -1))]

    def bar(self, a, b, r, n=10):
        d = Vector(b) - Vector(a)
        self.prism(a, d, r, d.length, n)

    def box(self, lo, hi, spin=0.0, about=(0, 0)):
        k = len(self.v)
        c, s = math.cos(spin), math.sin(spin)
        for z in (lo[2], hi[2]):
            for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])):
                x, y = x - about[0], y - about[1]
                self.v.append((x * c - y * s + about[0], x * s + y * c + about[1], z))
        self.f += [tuple(k + i for i in q) for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]

    def done(self, name, mat_, bevel=0.0, smooth=True):
        return build(name, self.v, self.f, mat_, smooth=smooth, bevel=bevel)


def copies(o, angles):
    for k, a in enumerate(angles):
        c = o if k == 0 else o.copy()
        if k:
            sc.collection.objects.link(c)
        c.rotation_euler.z = a


def pipe(name, pts, r, mat_, bend=1.0):
    """A round pipe through the points, with swept corners."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, 8, True
    p, path = [Vector(q) for q in pts], []
    path.append(p[0])
    for a, b, c in zip(p, p[1:], p[2:]):
        u, w = (a - b).normalized(), (c - b).normalized()
        d = min(bend, (a - b).length / 2, (c - b).length / 2)
        for t in (i / 12 for i in range(13)):
            path.append((b + u * d) * (1 - t) ** 2 + b * 2 * t * (1 - t) + (b + w * d) * t * t)
    path.append(p[-1])
    sp = cu.splines.new("POLY")
    sp.points.add(len(path) - 1)
    for q, v in zip(sp.points, path):
        q.co = (*v, 1)
    sp.use_smooth = True
    cu.materials.append(mat_)
    o = bpy.data.objects.new(name, cu)
    sc.collection.objects.link(o)
    return o


# ---- the reactor, from the inside out ----
def layer(name, first, last, mat_, cut):
    i, j = names.index(first), names.index(last)
    return ring(name, curves[i - 1], curves[j], mat_, cut)


layer("vessel", "fw", "vv_outer", BACK, CUTSTEEL)
layer("salt", "tank", "tank", SALT, SALT)
layer("tank", "tank_wall", "tank_wall", STEEL, CUTSTEEL)
layer("shield", "shield", "shield", LEG, CUTSHIELD)

tiles = Mesh()                                  # wall tiles, set 1.2 cm apart
row = spaced(curves[0], 0.36)
cols = round((PHI1 - PHI0) * g["R0"] / 0.36)
for i, (p, n1) in enumerate(row):
    q, n2 = row[(i + 1) % len(row)]
    for k in range(cols):
        a, b = (PHI0 + (PHI1 - PHI0) * (k + e) / cols for e in (0.018, 0.982))
        lift = 0.022 + 0.002 * random.random()
        p1, q1 = ((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for t in (0.018, 0.982))
        k0 = len(tiles.v)
        for d in (0.0, lift):
            for (r, z), nn, phi in ((p1, n1, a), (q1, n2, a), (q1, n2, b), (p1, n1, b)):
                tiles.v.append(at(r - nn[0] * d, z - nn[1] * d, phi))
        tiles.f += [tuple(k0 + x for x in f) for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
tiles.done("tiles", TUNGSTEN)

# the D-shaped coils: a steel case, a raised cover on the outside, bolts, and the tape stack where one is cut
ci, co = curves[names.index("coil_front") - 1], curves[-1]


def half(r):
    return 0.68 - 0.16 * min(1.0, max(0.0, (r - 4.7) / 7.0))


def band(name, inner, outer, a, b, mat_, bevel=0.0):
    """A D-shaped band from side a to side b, each a share of the coil's half width."""
    verts = [(r, half(r) * s, z) for s in (a, b) for c in (inner, outer) for r, z in c]
    faces = []
    for i in range(N):
        j = (i + 1) % N
        li, lo, hi, ho = 0, N, 2 * N, 3 * N
        faces += [(lo + i, lo + j, ho + j, ho + i), (li + i, hi + i, hi + j, li + j),
                  (li + i, li + j, lo + j, lo + i), (hi + i, ho + i, ho + j, hi + j)]
    return build(name, verts, faces, mat_, bevel=bevel)


turns = [2 * math.pi * (k + 0.5) / N_TF - math.pi / 2 for k in range(N_TF)]
whole = [t for t in turns if math.cos(t + math.pi / 2) < math.cos(CUT + 0.1)]
proud = [(r + normal(co, i)[0] * 0.035, z + normal(co, i)[1] * 0.035) for i, (r, z) in enumerate(co)]
bolts = Mesh()
for (r, z), (nr, nz) in spaced(co, 0.42):
    if r < 4.6:
        continue
    for s in (-1, 1):
        bolts.prism((r, s * half(r) * 0.86, z), (nr, 0, nz), 0.036, 0.05)
        bolts.prism((r - nr * 0.10, s * half(r), z - nz * 0.10), (0, s, 0), 0.034, 0.045)
        bolts.prism((r - nr * 0.50, s * half(r), z - nz * 0.50), (0, s, 0), 0.034, 0.045)
copies(band("coil", ci, co, -1, 1, STEEL, bevel=0.03), whole)
copies(band("coil cover", co, proud, -0.72, 0.72, PLATE, bevel=0.008), whole)
copies(bolts.done("coil bolts", BOLT), whole)

stack = [between(ci, co, t) for t in (0.0, 0.13, 0.86, 1.0)]
for phi, sgn in ((PHI0, 1), (PHI1, -1)):        # the two coils the cut goes through
    band(f"half coil {sgn}", ci, co, 0.004 * sgn, sgn, STEEL).rotation_euler.z = phi
    band(f"half cover {sgn}", co, proud, 0.004 * sgn, 0.72 * sgn, PLATE).rotation_euler.z = phi
    for i, (a, b) in enumerate(zip(stack, stack[1:])):
        face = [(r, 0.0, z) for c in (a, b) for r, z in c]
        quads = [(k, (k + 1) % N, N + (k + 1) % N, N + k) for k in range(N)]
        build(f"coil cut {sgn}{i}", face, quads, INSUL if i == 1 else CUTSTEEL, smooth=False).rotation_euler.z = phi
    for k in range(6):                          # tape stacks, side by side
        a, b = (between(stack[1], stack[2], (k + e) / 6) for e in (0.09, 0.91))
        face = [(r, -0.004 * sgn, z) for c in (a, b) for r, z in c]
        build(f"stack {sgn}{k}", face, quads, COPPER, smooth=False).rotation_euler.z = phi

# beams that hold neighbouring coils apart
gaps = [t + math.pi / N_TF for t in turns if math.cos(t + math.pi / N_TF + math.pi / 2) < math.cos(CUT + 0.05)]
beam, flange, fb = Mesh(), Mesh(), Mesh()
for i in (9, 21, 33, N - 9, N - 21, N - 33):
    r, z = between(ci, co, 0.5)[i]
    nr, nz = normal(co, i)
    reach = r * math.tan(math.pi / N_TF) - half(r) / math.cos(math.pi / N_TF)
    u, v = Vector((nr, 0, nz)), Vector((-nz, 0, nr))
    for m, w, y0, y1 in ((beam, 0.19, -reach, reach), (flange, 0.29, -reach, -reach + 0.07), (flange, 0.29, reach - 0.07, reach)):
        k = len(m.v)
        for y in (y0, y1):
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                m.v.append(tuple(Vector((r, y, z)) + u * a * w + v * b * w * 1.25))
        m.f += [tuple(k + q for q in f) for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))]
    for s in (-1, 1):
        for a, b in ((-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)):
            p = Vector((r, s * (reach - 0.07), z)) + u * a * 0.24 + v * b * 0.30
            fb.prism(tuple(p), (0, -s, 0), 0.03, 0.05)
copies(beam.done("beams", STEEL, bevel=0.02), gaps)
copies(flange.done("beam flanges", PLATE, bevel=0.008), gaps)
copies(fb.done("beam bolts", BOLT), gaps)

# ring coils, 0.75 m outside the D-shaped ones, on brackets
rings = []
for i, w, h in ((44, 0.36, 0.30), (29, 0.33, 0.36), (12, 0.31, 0.43)):
    for up in (1, -1):
        r, z = co[i]
        nr, nz = normal(co, i)
        r, z = r + nr * 0.72, (z + nz * 0.72) * up
        rings.append((r, z))
        prof = [(r + w, z - h), (r + w, z + h), (r - w, z + h), (r - w, z - h)]
        core = [(r + w * 0.3, z - h * 0.3), (r + w * 0.3, z + h * 0.3), (r - w * 0.3, z + h * 0.3), (r - w * 0.3, z - h * 0.3)]
        o = ring("ring coil", core, prof, WRAP, INSUL, steps=200)
        b = o.modifiers.new("edge", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = 0.05, 3, "ANGLE", math.radians(60)
        clamp, cb = Mesh(), Mesh()              # a clamp on every coil it passes
        t = 0.035
        for lo, hi in (((r - w - t, -0.30, z - h - t), (r + w + t, 0.30, z - h)), ((r - w - t, -0.30, z + h), (r + w + t, 0.30, z + h + t)),
                       ((r - w - t, -0.30, z - h), (r - w, 0.30, z + h)), ((r + w, -0.30, z - h), (r + w + t, 0.30, z + h))):
            clamp.box(lo, hi)
        for s in (-0.2, 0.2):
            for q in (-0.6, 0.0, 0.6):
                cb.prism((r + w + t, s, z + q * h), (1, 0, 0), 0.032, 0.05)
                cb.prism((r + q * w, s, z + (h + t) * up), (0, 0, up), 0.032, 0.05)
        copies(clamp.done("clamp", PLATE, bevel=0.008), whole)
        copies(cb.done("clamp bolts", BOLT), whole)
        post = Mesh()
        post.bar((r - nr * 0.9, -0.17, z - nz * 0.9 * up), (r, -0.17, z), 0.09)
        post.bar((r - nr * 0.9, 0.17, z - nz * 0.9 * up), (r, 0.17, z), 0.09)
        copies(post.done("ring coil post", STEEL), whole)
        for phi, sgn in ((PHI0, 1), (PHI1, -1)):  # conductors on the cut end
            wires, bores = Mesh(), Mesh()
            for a in range(6):
                for b_ in range(7):
                    rr, zz = r + w * (a - 2.5) / 3.25, z + h * (b_ - 3) / 3.75
                    d = Vector(at(0, 0, phi, -1)) * sgn
                    wires.prism(at(rr, zz, phi), d, 0.040, 0.012, 20)
                    bores.prism(at(rr, zz, phi), d, 0.014, 0.016, 12)
            wires.done("conductor", COPPER)
            bores.done("conductor bore", DARK)

# solenoid: six stacked windings held together by steel bars
cs_r, cs_h = min(r for r, _ in co) - 0.17, 4.9
for k in range(6):
    z0, z1 = -cs_h + k * cs_h / 3 + 0.05, -cs_h + (k + 1) * cs_h / 3 - 0.05
    o = ring(f"solenoid {k}", [(3.2, z0 + 0.1), (3.2, z1 - 0.1), (3.15, z1 - 0.1), (3.15, z0 + 0.1)][::-1],
             [(cs_r, z0), (cs_r, z1), (3.1, z1), (3.1, z0)], WRAP, WRAP, 0.0, 2 * math.pi, steps=180)
    b = o.modifiers.new("edge", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = 0.035, 3, "ANGLE", math.radians(60)
ties, plates, tb = Mesh(), Mesh(), Mesh()
for k in range(27):
    a = 2 * math.pi * k / 27
    ties.box((cs_r + 0.005, -0.13, -cs_h - 0.35), (cs_r + 0.075, 0.13, cs_h + 0.35), 0, (0, 0))
    n = 8
    ties.v[-n:] = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z) for x, y, z in ties.v[-n:]]
    for z in [q * cs_h / 3 * s for q in (0, 1, 2, 3) for s in (1, -1)]:
        for y in (-0.07, 0.07):
            p = (cs_r + 0.075, y, z)
            tb.prism((p[0] * math.cos(a) - y * math.sin(a), p[0] * math.sin(a) + y * math.cos(a), z), (math.cos(a), math.sin(a), 0), 0.026, 0.035)
ties.done("solenoid bars", PLATE, bevel=0.008)
tb.done("solenoid bolts", BOLT)
for s in (1, -1):
    z0, z1 = sorted((s * (cs_h + 0.02), s * (cs_h + 0.36)))
    ring(f"solenoid end {s}", [(3.0, z0 + 0.05), (3.0, z1 - 0.05), (2.95, z1 - 0.05), (2.95, z0 + 0.05)][::-1],
         [(cs_r + 0.1, z0), (cs_r + 0.1, z1), (2.9, z1), (2.9, z0)], STEEL, STEEL, 0.0, 2 * math.pi, steps=180)

# legs, on a cast base
R_LEG = 10.2
z_leg = min(z for r, z in co if abs(r - R_LEG) < 0.4) + 0.25
leg, lp, lb = Mesh(), Mesh(), Mesh()
leg.box((R_LEG - 0.30, -0.22, FLOOR + 0.75), (R_LEG - 0.22, 0.22, z_leg))
leg.box((R_LEG + 0.22, -0.22, FLOOR + 0.75), (R_LEG + 0.30, 0.22, z_leg))
leg.box((R_LEG - 0.22, -0.035, FLOOR + 0.75), (R_LEG + 0.22, 0.035, z_leg))
for z in (FLOOR + 0.62, FLOOR + 2.6):
    lp.box((R_LEG - 0.46, -0.42, z), (R_LEG + 0.46, 0.42, z + 0.10))
for a in (-0.38, 0.38):
    for b_ in (-0.32, 0.0, 0.32):
        lb.prism((R_LEG + a, b_, FLOOR + 0.72), (0, 0, 1), 0.035, 0.09)
copies(leg.done("leg", LEG, bevel=0.008), whole)
copies(lp.done("leg plate", LEG, bevel=0.008), whole)
copies(lb.done("leg bolts", BOLT), whole)
ring("base", [(9.4, FLOOR + 0.2), (9.4, FLOOR + 0.4), (9.3, FLOOR + 0.4), (9.3, FLOOR + 0.2)][::-1],
     [(11.1, FLOOR - 0.05), (11.1, FLOOR + 0.62), (9.2, FLOOR + 0.62), (9.2, FLOOR - 0.05)], CONCRETE, CONCRETE, 0, 2 * math.pi, 180)
column = Mesh()                                 # and one under the solenoid
column.prism((0, 0, FLOOR), (0, 0, 1), 2.6, -cs_h - 0.36 - FLOOR, 96)
column.done("solenoid stand", LEG, bevel=0.03)

# salt pipes, up between the coils and off to the back wall
top = max(z for r, z in curves[names.index("tank_wall")])
for k, a in enumerate((60, 80, 100, 120)):
    phi = math.radians(a)
    x, y = 7.55 * math.cos(phi), 7.55 * math.sin(phi)
    z = 8.1 + 0.0 * k
    pipe(f"salt pipe {k}", [(x, y, top - 0.3), (x, y, z), (x * 1.0, 26.0, z)], 0.36, CLAD, 1.1)
    bandm = Mesh()
    for q in range(1, 16):
        yy = y + 1.2 + q * 0.95
        if yy < 24:
            bandm.prism((x, yy, z), (0, 1, 0), 0.375, 0.035, 36)
    for zz in (top + 0.6, top + 1.5, top + 2.4):
        bandm.prism((x, y, zz), (0, 0, 1), 0.375, 0.035, 36)
    bandm.done("pipe band", PLATE)

# ---- the hall ----
X, YB, YF, TOP = 27.0, 24.0, -40.0, 17.0


def slab(name, verts, mat_):
    return build(name, verts, [(0, 1, 2, 3)], mat_, smooth=False)


slab("floor", [(-X, YF, FLOOR), (X, YF, FLOOR), (X, YB, FLOOR), (-X, YB, FLOOR)], FLOORM)
slab("back wall", [(-X, YB, FLOOR), (X, YB, FLOOR), (X, YB, TOP), (-X, YB, TOP)], WALLX)
slab("front wall", [(X, YF, FLOOR), (-X, YF, FLOOR), (-X, YF, TOP), (X, YF, TOP)], WALLX)
slab("right wall", [(X, YB, FLOOR), (X, YF, FLOOR), (X, YF, TOP), (X, YB, TOP)], WALLY)
slab("left wall, back", [(-X, -4, FLOOR), (-X, YB, FLOOR), (-X, YB, TOP), (-X, -4, TOP)], WALLY)
slab("left wall, front", [(-X, YF, FLOOR), (-X, -22, FLOOR), (-X, -22, TOP), (-X, YF, TOP)], WALLY)
slab("left wall, over the door", [(-X, -22, 7), (-X, -4, 7), (-X, -4, TOP), (-X, -22, TOP)], WALLY)
slab("roof", [(-X, YB, TOP), (X, YB, TOP), (X, YF, TOP), (-X, YF, TOP)], CEIL)
cast = Mesh()
RAIL = 10.4
for y in range(-36, 25, 8):                     # columns and the ledge the crane runs on
    for s in (-1, 1):
        if s < 0 and -22 < y < -4:
            continue
        x0, x1 = sorted((s * X, s * (X - 1.1)))
        cast.box((x0, y - 0.6, FLOOR), (x1, y + 0.6, RAIL - 0.9))
for s in (-1, 1):
    x0, x1 = sorted((s * X, s * (X - 1.5)))
    cast.box((x0, YF, RAIL - 0.9), (x1, YB, RAIL - 0.1))
for x in range(-20, 21, 10):
    cast.box((x - 0.6, YB - 0.7, FLOOR), (x + 0.6, YB, TOP))
cast.done("columns", CONCRETE, bevel=0.03)
truss = Mesh()
for y in range(-36, 25, 6):                     # roof trusses
    truss.box((-X, y - 0.15, TOP - 0.35), (X, y + 0.15, TOP - 0.05))
    truss.box((-X, y - 0.15, TOP - 2.2), (X, y + 0.15, TOP - 1.95))
    n = 18
    for k in range(n):
        x0, x1 = -X + 2 * X * k / n, -X + 2 * X * (k + 1) / n
        za, zb = (TOP - 2.05, TOP - 0.2) if k % 2 else (TOP - 0.2, TOP - 2.05)
        truss.bar((x0, y, za), (x1, y, zb), 0.07, 8)
truss.done("trusses", CABINET)

crane, trolley, rope = Mesh(), Mesh(), Mesh()
CY = 13.0
for y in (CY - 1.6, CY + 1.6):
    crane.box((-X + 1.3, y - 0.45, RAIL + 0.55), (X - 1.3, y + 0.45, RAIL + 2.3))
for s in (-1, 1):
    x0, x1 = sorted((s * (X - 1.3), s * (X - 0.5)))
    crane.box((x0, CY - 3.2, RAIL + 0.15), (x1, CY + 3.2, RAIL + 1.0))
crane.done("crane", YELLOW, bevel=0.03)
trolley.box((-10.2, CY - 2.0, RAIL + 2.3), (-7.2, CY + 2.0, RAIL + 3.0))
trolley.box((-9.8, CY - 1.2, RAIL + 3.0), (-8.3, CY + 1.2, RAIL + 3.9))
trolley.box((-9.05, CY - 0.35, 6.4), (-8.35, CY + 0.35, 7.5))
trolley.done("trolley", LEG, bevel=0.03)
for dx in (-0.2, 0.2):
    for dy in (-0.25, 0.25):
        rope.bar((-8.7 + dx, CY + dy, 7.4), (-8.7 + dx, CY + dy, RAIL + 2.4), 0.022, 8)
rope.done("ropes", BOLT)
pipe("hook", [(-8.7, CY, 6.45), (-8.7, CY, 5.9), (-8.35, CY, 5.45), (-8.75, CY, 5.1), (-9.1, CY, 5.45)], 0.10, BOLT, 0.35)


def rail(mesh, a, b, step=1.5, high=1.1):
    """Hand rail, knee rail and posts from a to b."""
    a, b = Vector(a), Vector(b)
    for h in (high, high * 0.52):
        mesh.bar(a + Vector((0, 0, h)), b + Vector((0, 0, h)), 0.028)
    n = max(1, round((b - a).length / step))
    for k in range(n + 1):
        p = a.lerp(b, k / n)
        mesh.bar(p, p + Vector((0, 0, high)), 0.028)


# a gallery along the back wall, with a stair
deck, posts = Mesh(), Mesh()
G = -1.6
deck.box((-X + 1.2, YB - 3.2, G - 0.28), (X - 1.2, YB - 0.7, G))
deck.done("gallery", GALV, bevel=0.01)
rail(posts, (-X + 1.2, YB - 3.15, G), (X - 1.2, YB - 3.15, G))
sup = Mesh()
for x in range(-24, 25, 6):
    sup.box((x - 0.12, YB - 3.1, FLOOR), (x + 0.12, YB - 2.86, G - 0.28))
sup.done("gallery posts", LEG, bevel=0.01)
stair = Mesh()
sx, n = 14.2, 34
for k in range(n):
    x, z = sx + 0.27 * k, G - (G - FLOOR) * (k + 1) / n
    stair.box((x, YB - 4.5, z), (x + 0.29, YB - 3.4, z + 0.04))
for y in (YB - 4.52, YB - 3.38):
    k = len(stair.v)
    e = sx + 0.27 * n
    for x, z in ((sx - 0.1, G - 0.05), (e, FLOOR), (e, FLOOR + 0.35), (sx - 0.1, G + 0.3)):
        stair.v += [(x, y - 0.03, z - 0.1), (x, y + 0.03, z - 0.1)]
    stair.f += [tuple(k + i for i in f) for f in ((0, 2, 4, 6), (7, 5, 3, 1), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 1, 0))]
    rail(posts, (sx, y, G), (e, y, FLOOR + 0.1))
stair.done("stair", LEG)

# a rail round the machine, and the floor equipment
R_RAIL, seg = 14.6, 40
for k in range(seg):
    a, b = (2 * math.pi * (k + e) / seg for e in (0, 1))
    if math.cos((a + b) / 2 + math.pi / 2) < math.cos(math.radians(38)):
        rail(posts, at(R_RAIL, FLOOR, a), at(R_RAIL, FLOOR, b), 1.2)
posts.done("rails", YELLOW)

cab, seams = Mesh(), Mesh()
for x0, n in ((-23.5, 8), (3.5, 9)):
    for k in range(n):
        x = x0 + k * 0.92
        cab.box((x, YB - 6.0, FLOOR + 0.1), (x + 0.89, YB - 5.1, FLOOR + 2.3))
        seams.box((x + 0.80, YB - 6.03, FLOOR + 1.1), (x + 0.83, YB - 6.0, FLOOR + 1.35))
        for q in range(7):
            seams.box((x + 0.18, YB - 6.006, FLOOR + 0.35 + q * 0.05), (x + 0.70, YB - 6.0, FLOOR + 0.37 + q * 0.05))
cab.done("cabinets", CABINET, bevel=0.01)
seams.done("cabinet vents", DARK)
tray, cables = Mesh(), []
for z in (G + 3.2, G + 3.75):
    tray.box((-X, YB - 1.5, z), (X, YB - 0.9, z + 0.03))
    tray.box((-X, YB - 1.52, z), (X, YB - 1.49, z + 0.12))
    for q in range(5):
        pipe("cable", [(-X, YB - 1.4 + q * 0.1, z + 0.08), (0, YB - 1.4 + q * 0.1, z + 0.075), (X, YB - 1.4 + q * 0.1, z + 0.08)], 0.04, DARK, 0.5)
tray.done("cable tray", GALV)
for z, r, m in ((G + 5.0, 0.16, CLAD), (G + 5.5, 0.16, CLAD), (G + 6.2, 0.24, LEG)):
    pipe("wall pipe", [(-X, YB - 1.1, z), (X, YB - 1.1, z)], r, m)
door = Mesh()
door.box((-17.2, YB - 0.9, FLOOR), (-11.6, YB - 0.05, FLOOR + 5.6))
door.done("shield door", LEG, bevel=0.03)
ribs = Mesh()
for x in (-16.9, -15.5, -14.45, -13.4, -12.1):
    ribs.box((x, YB - 1.05, FLOOR + 0.2), (x + 0.16, YB - 0.9, FLOOR + 5.4))
for z in (0.3, 1.9, 3.6, 5.2):
    ribs.box((-17.0, YB - 1.03, FLOOR + z), (-11.8, YB - 0.9, FLOOR + z + 0.14))
ribs.done("door ribs", LEG, bevel=0.01)


# ---- light, camera ----
def area(name, loc, aim, size, power, color):
    li = bpy.data.lights.new(name, "AREA")
    li.shape, li.size, li.size_y, li.energy, li.color = "RECTANGLE", size[0], size[1], power, color
    o = bpy.data.objects.new(name, li)
    sc.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


lamps, shades = Mesh(), Mesh()
for x in (-20, -10, 0, 10, 20):
    for y in (-30, -21, -9, 0, 9, 21):
        lamps.box((x - 0.8, y - 0.28, TOP - 2.62), (x + 0.8, y + 0.28, TOP - 2.60))
        shades.box((x - 0.9, y - 0.36, TOP - 2.60), (x + 0.9, y + 0.36, TOP - 2.35))
        area("high bay", (x, y, TOP - 2.7), (x, y, FLOOR), (1.6, 0.56), 620, (1.0, 0.93, 0.84))
lamps.done("lamps", LAMP)
shades.done("lamp housings", GALV)
area("open door", (-X - 0.5, -13, -0.6), (0, -9, -1.0), (17.5, 15.0), 26000, (0.82, 0.91, 1.0))
outside = slab("outside", [(-X - 9, -45, FLOOR - 3), (-X - 9, 20, FLOOR - 3), (-X - 9, 20, TOP), (-X - 9, -45, TOP)], glow("daylight", (0.80, 0.89, 1.0), 1.6))
outside.visible_diffuse = outside.visible_glossy = outside.visible_shadow = False
for a in (150, 200, 20):                        # work lights left on inside the vessel
    phi = math.radians(a)
    area("vessel light", at(7.5, 2.2, phi), at(7.5, -2.0, phi), (1.2, 0.5), 260, (1.0, 0.90, 0.76))

world = bpy.data.worlds.new("world")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.85, 1.0, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.03

cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
sc.collection.objects.link(cam)
az, dist = math.radians(29), 30.0
cam.location = (dist * math.sin(az), -dist * math.cos(az), -1.5)
cam.data.lens = 27.5
aim = Vector((0.5 * math.cos(az), 0.5 * math.sin(az), 0.6))
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

sc.render.engine = "CYCLES"
c = sc.cycles
c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "GPU", SAMPLES, True, 0.015
c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 8, 4, 5
c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 8, False, False
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform, sc.view_settings.look = "AgX", "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.2
print("objects", len(sc.objects), "faces", sum(len(o.data.polygons) for o in sc.objects if o.type == "MESH"), "rings", [tuple(round(x, 2) for x in r) for r in rings])
bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()), compress=True)
