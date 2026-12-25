"""Where the fusor is drawn, and what its CAD shows as a block or leaves out: the pump, its hose, bolts and cables.

Everything is in metres in the CAD's frame. The chamber's centre is the origin, +Z is up and the cage door faces -Y.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import interpolate_bezier

import fusor_scene as F
import surfaces as S

FLOOR, WALL, SHELF = F.FLOOR, 1.5, -0.85
BENCH = -0.10         # top of the workbench
TAU = 2 * math.pi

F.SKIN.update({
    "brass": ((0.70, 0.47, 0.17), 1, 0.30, dict(rvar=0.06, rscale=60)),
    "ball": ((0.70, 0.70, 0.71), 1, 0.09, dict(rvar=0.03, rscale=30)),
    "silicone": ((0.30, 0.030, 0.020), 0, 0.46, dict(rvar=0.05, rscale=40)),
    "yellow": ((0.72, 0.46, 0.02), 0, 0.40, {}),
    "lens": ((0.30, 0.05, 0.02), 0, 0.12, {}),
    "clamp": ((0.66, 0.665, 0.67), 1, 0.36, dict(rvar=0.05, rscale=40, bevel=0.0008)),
    "cord": ((0.016, 0.016, 0.017), 0, 0.48, {}),
    "grey cord": ((0.20, 0.205, 0.21), 0, 0.50, {}),
    "sight glass": ((0.55, 0.30, 0.05), 0, 0.10, {}),
    "switch": ((0.45, 0.02, 0.015), 0, 0.35, dict(bevel=0.0008)),
    "steel paint": ((0.17, 0.185, 0.20), 0, 0.42, dict(rvar=0.07, rscale=6, bump=0.05, bscale=300, bevel=0.0015)),
    "red paint": ((0.36, 0.022, 0.016), 0, 0.30, dict(rvar=0.05, rscale=9, bevel=0.002)),
    "vise": ((0.05, 0.11, 0.19), 0, 0.42, dict(rvar=0.06, rscale=12, bump=0.12, bscale=260, bevel=0.002)),
    "card": ((0.40, 0.265, 0.15), 0, 0.80, dict(cvar=0.05, cscale=6, bump=0.08, bscale=60, bevel=0.0015)),
    "tape": ((0.50, 0.36, 0.20), 0, 0.28, {}),
    "tote": ((0.23, 0.25, 0.27), 0, 0.48, dict(bevel=0.003)),
    "blue bin": ((0.035, 0.12, 0.30), 0, 0.42, dict(bevel=0.003)),
    "milky": ((0.74, 0.745, 0.73), 0, 0.36, {}),
    "foil": ((0.80, 0.80, 0.805), 1, 0.22, dict(rvar=0.06, rscale=30, bump=0.2, bscale=220)),
    "conduit": ((0.52, 0.525, 0.53), 1, 0.45, dict(rvar=0.08, rscale=12)),
    "outlet": ((0.62, 0.61, 0.57), 0, 0.38, dict(bevel=0.0015)),
    "skirting": ((0.055, 0.057, 0.060), 0, 0.50, dict(rvar=0.06, rscale=7)),
    "window": ((0.05, 0.052, 0.055), 0, 0.5, {}),
})


# ---------------------------------------------------------------- shapes
def put(name, mesh, skin, sharp=35):
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(sharp))
    mesh.materials.append(F.skin(skin) if isinstance(skin, str) else skin)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def close(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def block(name, lo, hi, skin, round=0.0):
    """A box between two corners, its edges rounded."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = [a + (c + 0.5) * (b - a) for a, b, c in zip(lo, hi, v.co)]
    if round:
        bmesh.ops.bevel(bm, geom=bm.edges, offset=round, segments=4, profile=0.5, affect="EDGES", clamp_overlap=True)
    return put(name, close(name, bm), skin)


def turned(name, profile, skin, at=(0, 0, 0), axis=(0, 0, 1), steps=64, sharp=35):
    """A round part: (radius, height) points spun about an axis."""
    turn = Vector(axis).to_track_quat("Z", "Y").to_matrix()
    verts = [Vector(at) + turn @ Vector((r * math.cos(TAU * k / steps), r * math.sin(TAU * k / steps), h))
             for r, h in profile for k in range(steps)]
    faces = [(i * steps + k, i * steps + (k + 1) % steps, (i + 1) * steps + (k + 1) % steps, (i + 1) * steps + k)
             for i in range(len(profile) - 1) for k in range(steps)]
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    return put(name, close(name, bm), skin, sharp)


def rod(name, a, b, r, skin, edge=0.0008, steps=48):
    a, b = Vector(a), Vector(b)
    n = (b - a).length
    edge = min(edge, r / 2, n / 2)
    return turned(name, [(0, 0), (r - edge, 0), (r, edge), (r, n - edge), (r - edge, n), (0, n)], skin, a, b - a, steps)


def cable(name, points, r, skin):
    """A cord that runs smoothly through its points and stays between their heights, so it can't dip into the floor."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u, cu.use_fill_caps = "3D", r, 5, 24, True
    s = cu.splines.new("BEZIER")
    s.bezier_points.add(len(points) - 1)
    pts = [Vector(p) for p in points]
    for i, p in enumerate(s.bezier_points):
        near = [(pts[j + 1] - pts[j]) for j in (i - 1, i) if 0 <= j < len(pts) - 1]
        lean = sum((n.normalized() for n in near), Vector()).normalized()
        if min(n.z for n in near) * max(n.z for n in near) <= 0:
            lean.z = 0
        else:
            lean.z = math.copysign(min(abs(lean.z), *(2.6 * abs(n.z) / n.length for n in near)), lean.z)
        p.handle_left_type = p.handle_right_type = "FREE"
        p.co = pts[i]
        p.handle_left, p.handle_right = pts[i] - lean * near[0].length / 2.6, pts[i] + lean * near[-1].length / 2.6
    cu.materials.append(F.skin(skin))
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    return o


def bellows(name, points, r, skin, pitch=0.0042, depth=0.16, steps=32):
    """A ribbed metal hose along a smooth path."""
    pts = [Vector(p) for p in points]
    last = len(pts) - 1
    lean = [(pts[min(i + 1, last)] - pts[max(i - 1, 0)]) * (0.5 if 0 < i < last else 1) for i in range(last + 1)]
    path = [pts[0]]
    for i in range(last):
        path += interpolate_bezier(pts[i], pts[i] + lean[i] / 3, pts[i + 1] - lean[i + 1] / 3, pts[i + 1], 60)[1:]
    run = [0.0]
    for a, b in zip(path, path[1:]):
        run.append(run[-1] + (b - a).length)
    rows, verts, j, up = int(run[-1] / pitch) * 6, [], 0, None
    for i in range(rows + 1):
        s = run[-1] * i / rows
        while j < len(run) - 2 and run[j + 1] < s:
            j += 1
        p = path[j].lerp(path[j + 1], (s - run[j]) / max(1e-9, run[j + 1] - run[j]))
        t = (path[j + 1] - path[j]).normalized()
        up = t.orthogonal() if up is None else up
        up = (up - t * up.dot(t)).normalized()
        q, rr = t.cross(up), r * (1 - depth * (0.5 + 0.5 * math.cos(TAU * s / pitch)))
        verts += [p + (up * math.cos(TAU * k / steps) + q * math.sin(TAU * k / steps)) * rr for k in range(steps)]
    faces = [(i * steps + k, i * steps + (k + 1) % steps, (i + 1) * steps + (k + 1) % steps, (i + 1) * steps + k)
             for i in range(rows) for k in range(steps)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    return put(name, mesh, skin, 80)


# ---------------------------------------------------------------- the machine's own parts
def hexagon(name, flats, height, stub=0.0):
    """A bolt head, or with a stub a nut and the end of its bolt."""
    corner, c = flats / math.sqrt(3), 0.0006
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(TAU * k / 6), r * math.sin(TAU * k / 6), z)) for k in range(6)]
             for r, z in ((corner, 0), (corner, height - c), (corner - 1.4 * c, height))]
    for a, b in zip(rings, rings[1:]):
        for k in range(6):
            bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
    bm.faces.new(rings[-1])
    if stub:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=flats * 0.31, radius2=flats * 0.29, depth=stub,
                              matrix=Matrix.Translation((0, 0, height + stub / 2)))
    mesh = close(name, bm)
    mesh.materials.append(F.skin("bolt"))
    return mesh


def bolts():
    """Hex bolts through the flanges, at the CAD's own hole positions."""
    n = 0

    def ring(mesh, axis, along, radius, count, start, centre=(0, 0, 0), flip=False):
        nonlocal n
        a = Vector(axis)
        u = Vector((0, 1, 0)) if abs(a.x) > 0.5 else Vector((1, 0, 0))
        v = a.cross(u)
        for k in range(count):
            t = math.radians(start + 360 * k / count)
            o = bpy.data.objects.new(mesh.name, mesh)
            bpy.context.scene.collection.objects.link(o)
            q = (-a if flip else a).to_track_quat("Z", "Y") @ Matrix.Rotation(n * 2.399, 3, "Z").to_quaternion()
            o.matrix_world = Matrix.LocRotScale(Vector(centre) + a * along + (u * math.cos(t) + v * math.sin(t)) * radius, q, None)
            n += 1

    head, nut = hexagon("bolt", 0.0127, 0.0053), hexagon("nut", 0.0127, 0.0067, 0.005)
    for axis in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        ring(head, axis, 0.1548 if axis[1] < 0 else 0.1574, 0.0651, 16, 11.25)
        ring(nut, axis, 0.1152, 0.0651, 16, 11.25, flip=True)
    head, nut = hexagon("small bolt", 0.0111, 0.0043), hexagon("small nut", 0.0111, 0.0056, 0.004)
    ring(head, (-1, 0, 0), 0.1701, 0.0294, 6, 0)
    ring(head, (-1, 0, 0), 0.2717, 0.0294, 6, 0)
    ring(nut, (-1, 0, 0), 0.2463, 0.0294, 6, 0, flip=True)
    ring(head, (0, 0, 1), 0.0635, 0.0294, 6, 30, (-0.2082, 0, 0))
    ring(nut, (0, 0, 1), 0.0381, 0.0294, 6, 30, (-0.2082, 0, 0), flip=True)


def clamp(at, axis):
    """The hinged ring that holds two KF16 flanges together."""
    at, a = Vector(at), Vector(axis).normalized()
    side = Vector((0, -1, 0))
    turned("clamp", [(0.0155, -0.008), (0.0205, -0.0065), (0.0225, 0), (0.0205, 0.0065), (0.0155, 0.008)], "clamp", at, a)
    for s in (-1, 1):
        rod("clamp ear", at + side * 0.026 + a.cross(side) * 0.004 * s, at + side * 0.026 + a.cross(side) * 0.0105 * s, 0.0062, "clamp")
    rod("clamp screw", at + side * 0.027 - a.cross(side) * 0.014, at + side * 0.027 + a.cross(side) * 0.024, 0.0021, "bolt")
    rod("clamp nut", at + side * 0.027 + a.cross(side) * 0.0115, at + side * 0.027 + a.cross(side) * 0.0185, 0.0056, "brass")


def pump():
    """A two-stage rotary vane pump on the shelf, as big as the block that stands for it in the CAD."""
    z, mid = SHELF, SHELF + 0.112
    for x in (-0.145, 0.135):
        for y in (-0.055, 0.055):
            rod("foot", (x, y, z), (x, y, z + 0.016), 0.014, "rubber")
    block("pump base", (-0.172, -0.072, z + 0.015), (0.165, 0.072, z + 0.030), "black", 0.004)

    # the motor: a finned barrel with a fan cowl on its end
    turned("motor", [(0, -0.02), (0.060, -0.02), (0.060, 0.125), (0, 0.125)], "pump grey", (0, 0, mid), (1, 0, 0))
    for k in range(40):
        fin = block("fin", (-0.014, -0.0013, 0.056), (0.122, 0.0013, 0.071), "pump grey", 0.0008)
        fin.matrix_world = Matrix.Translation((0, 0, mid)) @ Matrix.Rotation(TAU * k / 40, 4, "X")
    turned("cowl", [(0.066, 0.120), (0.0745, 0.121), (0.0755, 0.124), (0.0755, 0.178), (0.071, 0.188), (0.062, 0.1915), (0.060, 0.186)],
           "black", (0, 0, mid), (1, 0, 0), 96)
    turned("cowl back", [(0.062, 0.184), (0, 0.184)], "rubber", (0, 0, mid), (1, 0, 0))
    for r in (0.012, 0.022, 0.032, 0.042, 0.052):
        turned("grille", [(r - 0.0022, 0.188), (r - 0.0022, 0.191), (r + 0.0022, 0.191), (r + 0.0022, 0.188)], "black", (0, 0, mid), (1, 0, 0))
    for k in range(4):
        spoke = block("spoke", (0.1875, -0.062, -0.0022), (0.1905, 0.062, 0.0022), "black")
        spoke.matrix_world = Matrix.Translation((0, 0, mid)) @ Matrix.Rotation(TAU * k / 8, 4, "X")

    # the pump: a cast oil case bolted to the motor
    block("mount", (-0.046, -0.080, z + 0.028), (-0.018, 0.080, z + 0.202), "pump blue", 0.007)
    block("oil case", (-0.186, -0.074, z + 0.028), (-0.044, 0.074, z + 0.198), "pump blue", 0.013)
    block("cover", (-0.1935, -0.066, z + 0.036), (-0.182, 0.066, z + 0.190), "pump blue", 0.004)
    socket = [(0, 0.0045), (0.0022, 0.0045), (0.0024, 0.0065), (0.0045, 0.0065), (0.005, 0.006), (0.005, 0)]
    for y in (-0.057, 0, 0.057):
        for h in (0.045, 0.113, 0.181):
            if y or h != 0.113:
                turned("cover screw", socket, "bolt", (-0.1935, y, z + h), (-1, 0, 0), 24)
    for h in (0.045, 0.185):
        for x in (-0.032,):
            turned("mount screw", socket, "bolt", (x, -0.080, z + h), (0, -1, 0), 24)
    turned("sight ring", [(0.0125, 0), (0.0125, 0.005), (0.0175, 0.005), (0.0185, 0.004), (0.0185, -0.001)], "black", (-0.118, -0.074, z + 0.080), (0, -1, 0))
    turned("sight glass", [(0.013, 0), (0.0125, 0.0025), (0, 0.003)], "sight glass", (-0.118, -0.074, z + 0.080), (0, -1, 0))
    block("plate", (-0.158, -0.0748, z + 0.118), (-0.070, -0.0735, z + 0.168), "foil", 0.0004)
    turned("drain", [(0, 0.020), (0.0055, 0.020), (0.0055, 0.008), (0.0085, 0.008), (0.0085, 0)], "brass", (-0.080, -0.073, z + 0.048), (0, -1, 0), 6)
    knob = [(0, 0.022), (0.011, 0.022), (0.0150, 0.019), (0.0155, 0.004), (0.0135, 0.002), (0.0135, 0)]
    turned("oil cap", knob, "black", (-0.078, 0.030, z + 0.197))
    turned("inlet nut", [(0.0135, 0), (0.0135, 0.012), (0.012, 0.0135), (0.009, 0.0135)], "brass", (-0.132, 0, z + 0.197), steps=6)
    rod("inlet", (-0.132, 0, z + 0.195), (-0.132, 0, z + 0.341), 0.0095, "pipe")
    turned("inlet flange", [(0.009, 0.332), (0.0145, 0.3405), (0.015, 0.341), (0.015, 0.345), (0.008, 0.345)], "pipe", (-0.132, 0, z))
    cable("handle", [(-0.052, 0, z + 0.190), (-0.050, 0, z + 0.232), (-0.028, 0, z + 0.254), (0.030, 0, z + 0.258),
                     (0.082, 0, z + 0.250), (0.100, 0, z + 0.226), (0.102, 0, z + 0.176)], 0.0105, "rubber")
    block("switch box", (0.010, -0.088, z + 0.140), (0.080, -0.044, z + 0.196), "black", 0.005)
    block("switch", (0.034, -0.0915, z + 0.158), (0.056, -0.087, z + 0.182), "switch", 0.0015)


def tie(x, y, cords, h):
    """A cable tie pulled round a leg of the stand and the cords beside it. Cords are (x, y, radius)."""
    spots = [(Vector((x + a, y + b)), 0.0005) for a in (-0.0145, 0.0145) for b in (-0.0145, 0.0145)] + [(Vector(c[:2]), c[2]) for c in cords]
    ways = [Vector((math.cos(TAU * k / 96), math.sin(TAU * k / 96))) for k in range(96)]
    pulled = [(*max(spots, key=lambda s: s[0].dot(d) + s[1]), d) for d in ways]
    bm = bmesh.new()
    loops = [[bm.verts.new((*(c + d * (r + out)), h + up)) for c, r, d in pulled]
             for out, up in ((0.0001, -0.0019), (0.0014, -0.0019), (0.0014, 0.0019), (0.0001, 0.0019))]
    for a, b in zip(loops, loops[1:] + loops[:1]):
        for k in range(96):
            bm.faces.new((a[k], a[(k + 1) % 96], b[(k + 1) % 96], b[k]))
    put("tie", close("tie", bm), "rubber")
    block("tie", (x - 0.004, y - 0.0205, h - 0.0028), (x + 0.004, y - 0.0145, h + 0.0028), "rubber", 0.0008)


def cables():
    """The metal hose between the pumps, and the cords that run down the back legs to the wall."""
    clamp((0.082, 0, -0.283), (1, 0, 0))
    clamp((-0.132, 0, -0.503), (0, 0, 1))
    rod("hose end", (0.083, 0, -0.283), (0.108, 0, -0.283), 0.0125, "pipe")
    rod("hose end", (-0.132, 0, -0.503), (-0.132, 0, -0.476), 0.0125, "pipe")
    bellows("hose", [(0.106, 0, -0.283), (0.150, 0, -0.300), (0.168, 0.004, -0.352), (0.118, 0.010, -0.398),
                     (0.000, 0.012, -0.402), (-0.098, 0.006, -0.410), (-0.131, 0, -0.448), (-0.132, 0, -0.478)], 0.0125, "pipe")
    left, right = Vector((-0.254, 0.230, 0)), Vector((0.254, 0.230, 0))
    down = lambda leg, k: [leg + Vector((0, 0.0064 * k, h)) for h in (-0.24, -0.45, -0.70, -0.90)]
    foot = lambda k: WALL - 0.022 - 0.010 * k              # they turn at the wall and lie along the foot of it, out past the bench
    away = lambda x, k: [(x, 0.36 + 0.02 * k, FLOOR + 0.005), (x - 0.10 + 0.05 * k, 0.80, FLOOR + 0.004), (x - 0.30 + 0.05 * k, 1.36, FLOOR + 0.004),
                         (x - 0.62 + 0.05 * k, foot(k), FLOOR + 0.004), (-4, foot(k), FLOOR + 0.004)]
    boot = [(0, 0), (0.0095, 0), (0.0095, 0.012), (0.0055, 0.016), (0.0042, 0.034), (0, 0.034)]
    turned("boot", boot, "rubber", (-0.389, 0, 0), (-1, 0, 0))
    cable("pirani cord", [(-0.418, 0, 0), (-0.448, 0.008, -0.010), (-0.462, 0.050, -0.070), (-0.400, 0.150, -0.165),
                          (-0.290, 0.225, -0.205), *down(left, 0), *away(-0.27, 0)], 0.0030, "cord")
    turned("boot", boot, "rubber", (-0.208, 0, 0.195), (0, 0, 1))
    cable("manometer cord", [(-0.208, 0, 0.224), (-0.206, 0.012, 0.262), (-0.212, 0.070, 0.272), (-0.236, 0.150, 0.170),
                             (-0.252, 0.222, -0.020), *down(left, 1.1), *away(-0.27, 1)], 0.0030, "grey cord")
    cable("turbo cord", [(0.010, 0.046, -0.292), (0.004, 0.082, -0.306), (-0.060, 0.170, -0.330), (-0.190, 0.230, -0.360),
                         *down(left, 2.2)[1:], *away(-0.27, 2)], 0.0036, "cord")
    cable("counter cord", [(0.128, -0.2245, -0.030), (0.170, -0.224, -0.031), (0.226, -0.185, -0.060), (0.258, -0.060, -0.084),
                           (0.266, 0.130, -0.110), *down(right, 0), *away(0.27, 3)], 0.0025, "cord")
    for h in (-0.34, -0.60, -0.84):
        tie(-0.235, 0.235, [(left.x, left.y + 0.0064 * k, r) for k, r in ((0, 0.0030), (1.1, 0.0030), (2.2, 0.0036))], h)
        tie(0.235, 0.235, [(right.x, right.y, 0.0025)], h)
    cable("mains cord", [(0.060, 0.062, SHELF + 0.115), (0.075, 0.110, SHELF + 0.085), (0.095, 0.215, SHELF + 0.020), (0.110, 0.300, FLOOR + 0.045),
                         (0.160, 0.420, FLOOR + 0.005), (0.330, 0.900, FLOOR + 0.004), (0.500, 1.330, FLOOR + 0.030), (0.545, WALL - 0.050, -0.700)], 0.0040, "cord")
    turned("exhaust", [(0.011, 0), (0.011, 0.014), (0.0075, 0.016), (0.0075, 0.030), (0, 0.030)], "brass", (-0.150, 0.045, SHELF + 0.196), steps=32)
    cable("exhaust hose", [(-0.150, 0.045, SHELF + 0.212), (-0.150, 0.052, SHELF + 0.262), (-0.150, 0.110, SHELF + 0.290), (-0.140, 0.215, SHELF + 0.210),
                           (-0.110, 0.300, SHELF + 0.010), (-0.040, 0.420, FLOOR + 0.012), (0.300, 0.980, FLOOR + 0.009), (0.900, 1.360, FLOOR + 0.009),
                           (2.200, 1.420, FLOOR + 0.009)], 0.0085, "rubber")


def ball():
    """The polished ball on top of the feedthrough that the high-voltage cable plugs into."""
    r = 0.019
    turned("ball", [(r * math.cos(t), r * math.sin(t)) for t in (math.pi * (k / 24 - 0.5) for k in range(25))], "ball", (0, 0, 0.340))


def hv_cable():
    """The high-voltage cable, from the bushing on the oil tank up to the ball. It swings out to the right, so that from
    the front it doesn't seem to run through the control box."""
    cable("hv cable", [(0.590, 0.265, -0.640), (0.590, 0.265, -0.560), (0.616, 0.262, -0.280), (0.632, 0.250, 0.040),
                       (0.585, 0.222, 0.260), (0.385, 0.145, 0.395), (0.140, 0.052, 0.385), (0.014, 0.006, 0.340)], 0.0042, "silicone")


def switches():
    """The stop button, key switch and lamp on the lid of the control box."""
    y, z, out = -0.5472, 0.15, (0, -1, 0)
    turned("stop collar", [(0.0150, 0), (0.0150, 0.009), (0.0140, 0.010), (0, 0.010)], "yellow", (0.525, y, z), out)
    turned("stop button", [(0.0095, 0.008), (0.0095, 0.017), (0.0185, 0.018), (0.0200, 0.0205), (0.0200, 0.0255), (0.0180, 0.0290), (0.0110, 0.0312), (0, 0.0318)],
           "switch", (0.525, y, z), out)
    turned("key bezel", [(0.0148, 0), (0.0148, 0.0065), (0.0130, 0.0085), (0.0075, 0.0085), (0.0075, 0.0070), (0, 0.0070)], "clamp", (0.575, y, z), out)
    block("key", (0.5738, y - 0.028, z - 0.0040), (0.5762, y - 0.006, z + 0.0040), "clamp", 0.0004)
    block("key bow", (0.5738, y - 0.046, z - 0.0105), (0.5762, y - 0.027, z + 0.0105), "clamp", 0.0010)
    turned("lamp", [(0.0060, 0), (0.0060, 0.003), (0.0045, 0.0045), (0.0038, 0.0065), (0, 0.0078)], "lens", (0.610, y, z - 0.025), out)


def open_door(objs, angle=112):
    """Swing the cage door open on its left post, so the chamber isn't behind the mesh."""
    hinge = Vector((-0.297, -0.479, 0))
    objs["door"][0].matrix_world = Matrix.Translation(hinge) @ Matrix.Rotation(-math.radians(angle), 4, "Z") @ Matrix.Translation(-hinge)


def dress(objs):
    """Bolt the machine together and swap the CAD's pump block for a pump."""
    bpy.data.objects.remove(objs.pop("rough_pump")[0])
    bolts()
    pump()
    cables()
    ball()


def cut_away(objs):
    """Take the front half of the chamber off: the bolts, legs and cords in front of the cut go with it."""
    for n in ("leg1", "leg2"):
        bpy.data.objects.remove(objs.pop(n)[0])
    bpy.context.view_layer.update()
    for o in list(bpy.context.scene.collection.objects):
        if o.name.startswith("counter cord") or (o.name.startswith(("bolt", "nut", "small")) and o.matrix_world.translation.y < 0):
            bpy.data.objects.remove(o)


def world(low, level, high, strength=1.0):
    """Soft light from all round: darker from below, brighter from the ceiling."""
    w = bpy.data.worlds.new("room")
    bpy.context.scene.world = w
    w.use_nodes = True
    new, link = w.node_tree.nodes.new, w.node_tree.links.new
    tc, xyz, ramp = new("ShaderNodeTexCoord"), new("ShaderNodeSeparateXYZ"), new("ShaderNodeValToRGB")
    link(tc.outputs["Generated"], xyz.inputs[0])
    link(xyz.outputs["Z"], ramp.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (*level, 1)
    e[1].position, e[1].color = 0.75, (*high, 1)
    below = new("ShaderNodeMix")
    below.data_type = "RGBA"
    under = new("ShaderNodeMath")
    under.operation = "LESS_THAN"
    under.inputs[1].default_value = -0.02
    link(xyz.outputs["Z"], under.inputs[0])
    link(under.outputs[0], below.inputs["Factor"])
    link(ramp.outputs[0], below.inputs["A"])
    below.inputs["B"].default_value = (*low, 1)
    bg = w.node_tree.nodes["Background"]
    link(below.outputs["Result"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def light(name, at, aim, power, size, color=(1, 1, 1)):
    li = bpy.data.lights.new(name, "AREA")
    li.shape, li.size, li.size_y, li.energy, li.color = "RECTANGLE", *size, power, color
    o = bpy.data.objects.new(name, li)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o


def flat(name, corners, material):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], [(0, 1, 2, 3)])
    return put(name, mesh, material)


def window(x=-3.7, y=(-2.0, 0.6), z=(-0.1, 1.5), power=300):
    """Daylight from a steel-framed window in the left wall."""
    mid = ((y[0] + y[1]) / 2, (z[0] + z[1]) / 2)
    light("window", (x, *mid), (x + 1, mid[0] + 0.10, mid[1] - 0.22), power, (y[1] - y[0], z[1] - z[0]), (0.90, 0.955, 1.0))
    for k in range(4):
        at = y[0] + (y[1] - y[0]) * k / 3
        block("bar", (x + 0.10, at - 0.022, z[0]), (x + 0.14, at + 0.022, z[1]), "window")
    for at in (z[0], z[0] + (z[1] - z[0]) * 0.62, z[1]):
        block("bar", (x + 0.10, y[0], at - 0.022), (x + 0.14, y[1], at + 0.022), "window")


def bench(x0=-3.45, x1=-1.42):
    """A wooden workbench against the wall, with the things that collect on one."""
    y0, y1, t = 0.84, WALL - 0.03, BENCH
    block("bench top", (x0, y0, t - 0.045), (x1, y1, t), S.wood("bench top", (0.20, 0.105, 0.045), (0.46, 0.29, 0.145)), 0.003)
    for x in (x0 + 0.05, x1 - 0.05):
        for y in (y0 + 0.05, y1 - 0.05):
            block("bench leg", (x - 0.022, y - 0.022, FLOOR), (x + 0.022, y + 0.022, t - 0.045), "steel paint", 0.003)
    for y in (y0 + 0.05, y1 - 0.05):
        block("rail", (x0 + 0.05, y - 0.015, t - 0.105), (x1 - 0.05, y + 0.015, t - 0.045), "steel paint", 0.002)
        block("rail", (x0 + 0.05, y - 0.015, FLOOR + 0.16), (x1 - 0.05, y + 0.015, FLOOR + 0.20), "steel paint", 0.002)
    s = FLOOR + 0.215
    block("bench shelf", (x0 + 0.03, y0 + 0.03, FLOOR + 0.20), (x1 - 0.03, y1 - 0.03, s), S.wood("shelf", (0.26, 0.16, 0.08), (0.50, 0.35, 0.20)), 0.001)
    for x, w, h, skin in ((-2.02, 0.50, 0.27, "tote"), (-2.60, 0.48, 0.24, "blue bin"), (-3.16, 0.50, 0.27, "tote")):
        block("tote", (x, y0 + 0.08, s), (x + w, y0 + 0.44, s + h), skin, 0.018)
        block("tote lid", (x - 0.012, y0 + 0.068, s + h - 0.012), (x + w + 0.012, y0 + 0.452, s + h + 0.018), "steel paint", 0.008)

    block("toolbox", (-2.22, 1.02, t), (-1.78, 1.24, t + 0.150), "red paint", 0.008)
    block("toolbox lid", (-2.225, 1.015, t + 0.153), (-1.775, 1.245, t + 0.212), "red paint", 0.016)
    cable("toolbox grip", [(-2.12, 1.13, t + 0.208), (-2.11, 1.13, t + 0.246), (-2.0, 1.13, t + 0.256), (-1.89, 1.13, t + 0.246), (-1.88, 1.13, t + 0.208)], 0.007, "black")
    for x in (-2.12, -1.88):
        block("latch", (x - 0.016, 1.008, t + 0.120), (x + 0.016, 1.018, t + 0.176), "clamp", 0.002)
    block("carton", (-2.86, 1.06, t), (-2.42, 1.40, t + 0.290), "card", 0.002)
    block("carton tape", (-2.865, 1.205, t + 0.18), (-2.415, 1.255, t + 0.2915), "tape", 0.0005)
    block("small carton", (-2.80, 1.10, t + 0.290), (-2.53, 1.32, t + 0.410), "card", 0.002)
    turned("bottle", [(0, 0), (0.036, 0), (0.040, 0.004), (0.040, 0.135), (0.030, 0.160), (0.014, 0.170), (0.014, 0.178), (0, 0.178)], "milky", (-2.33, 0.99, t))
    turned("bottle cap", [(0.017, 0.170), (0.017, 0.196), (0.006, 0.202), (0.004, 0.232), (0, 0.232)], "switch", (-2.33, 0.99, t))
    turned("foil roll", [(0.014, -0.16), (0.029, -0.16), (0.029, 0.16), (0.014, 0.16), (0.014, -0.16)], "foil", (-2.36, 0.905, t + 0.029), (1, 0.22, 0))
    turned("can", [(0, 0), (0.033, 0), (0.033, 0.172), (0.028, 0.184), (0.013, 0.188), (0.013, 0.204), (0, 0.204)], "clamp", (-1.70, 1.30, t))

    # the vise on the bench's near corner
    x, y = -1.60, 0.93
    block("vise base", (x - 0.055, y - 0.050, t), (x + 0.055, y + 0.070, t + 0.030), "vise", 0.008)
    block("vise body", (x - 0.032, y - 0.020, t + 0.028), (x + 0.032, y + 0.095, t + 0.092), "vise", 0.010)
    block("vise slide", (x - 0.020, y - 0.110, t + 0.045), (x + 0.020, y + 0.030, t + 0.076), "vise", 0.004)
    block("vise jaw", (x - 0.056, y - 0.012, t + 0.082), (x + 0.056, y + 0.022, t + 0.128), "vise", 0.006)
    block("vise front jaw", (x - 0.056, y - 0.112, t + 0.036), (x + 0.056, y - 0.080, t + 0.128), "vise", 0.008)
    block("jaw face", (x - 0.054, y - 0.0805, t + 0.106), (x + 0.054, y - 0.072, t + 0.130), "clamp", 0.001)
    block("jaw face", (x - 0.054, y - 0.020, t + 0.106), (x + 0.054, y - 0.0115, t + 0.130), "clamp", 0.001)
    rod("vise screw", (x, y - 0.150, t + 0.060), (x, y - 0.100, t + 0.060), 0.011, "clamp")
    rod("vise bar", (x - 0.068, y - 0.138, t + 0.100), (x + 0.058, y - 0.138, t + 0.022), 0.0048, "clamp")


def outlets():
    """Conduit and sockets along the back wall."""
    y, z = WALL - 0.016, 0.115
    rod("conduit", (-5, y, z), (5, y, z), 0.0107, "conduit")
    for x in (-2.95, -1.22, 0.545):
        low = -0.665 if x > 0 else z
        if x > 0:
            rod("drop", (x, y, z), (x, y, low), 0.0107, "conduit")
        block("socket box", (x - 0.037, WALL - 0.052, low - 0.060), (x + 0.037, WALL, low + 0.060), "conduit", 0.004)
        block("socket plate", (x - 0.040, WALL - 0.056, low - 0.063), (x + 0.040, WALL - 0.051, low + 0.063), "outlet", 0.002)
        for h in (-0.022, 0.022):
            block("socket", (x - 0.0165, WALL - 0.0575, low + h - 0.014), (x + 0.0165, WALL - 0.055, low + h + 0.014), "milky", 0.001)
    block("plug", (0.531, WALL - 0.086, -0.702), (0.559, WALL - 0.056, -0.674), "rubber", 0.004)


def room(power=300):
    """The workshop: block walls, a concrete floor, a bench and a window on the left."""
    white = (0.66, 0.655, 0.62)
    flat("floor", [(-4, -7, FLOOR), (7, -7, FLOOR), (7, WALL, FLOOR), (-4, WALL, FLOOR)],
         S.concrete("concrete", (0.13, 0.127, 0.12), (0.27, 0.262, 0.247)))
    flat("back wall", [(-4, WALL, FLOOR), (7, WALL, FLOOR), (7, WALL, 2.4), (-4, WALL, 2.4)], S.blockwall("back wall", white, 0))
    block("skirting", (-4, WALL - 0.012, FLOOR), (7, WALL, FLOOR + 0.10), "skirting", 0.002)
    outlets()
    bench()
    window(power=power)
    light("lamp", (0.9, -1.0, 2.2), (0.3, 0.2, 0), power * 0.22, (1.3, 0.3), (1.0, 0.90, 0.78))
    light("fill", (3.2, -4.6, 1.7), (0, 0, -0.3), power * 0.20, (2.6, 2.0), (1.0, 0.97, 0.93))
    world((0.10, 0.10, 0.10), (0.30, 0.30, 0.30), (0.55, 0.55, 0.54), 0.75)


def table(az, half, power=100):
    """A wooden bench top under an experiment, the wall behind it out of focus. az: where the camera stands, in degrees."""
    x, y = half.x + 0.75, half.y + 0.45
    top = S.wood("bench top", (0.24, 0.135, 0.062), (0.50, 0.335, 0.18), close=True)
    for k in range(6):                                   # planks, each cut from another board
        a, b = -y + 2 * y * k / 6, -y + 2 * y * (k + 1) / 6
        block("plank", (-x, a + 0.0006, -0.045), (x, b - 0.0006, 0), top, 0.0012)
    white = (0.66, 0.655, 0.62)
    flat("floor", [(-7, -6, -0.9), (7, -6, -0.9), (7, y + 0.6, -0.9), (-7, y + 0.6, -0.9)],
         S.concrete("concrete", (0.13, 0.127, 0.12), (0.27, 0.262, 0.247)))
    flat("back wall", [(-7, y + 0.6, -0.9), (7, y + 0.6, -0.9), (7, y + 0.6, 2.4), (-7, y + 0.6, 2.4)], S.blockwall("back wall", white, 0))
    turn = Matrix.Rotation(math.radians(az), 3, "Z")
    light("window", turn @ Vector((-2.1, -0.9, 1.6)), (0, 0, 0.1), power, (1.5, 1.2), (0.90, 0.955, 1.0))
    light("lamp", turn @ Vector((1.6, -1.8, 2.0)), (0, 0, 0), power * 0.25, (1.2, 0.5), (1.0, 0.91, 0.80))
    world((0.10, 0.10, 0.10), (0.30, 0.30, 0.30), (0.55, 0.55, 0.54), 1.0)


def plain(tone=0.80, power=60):
    """A light sheet with nothing else in the picture."""
    m = S.mat("sheet", (tone, tone * 0.995, tone * 0.98), 0, 0.9)
    b = bpy.data.meshes.new("sheet")
    y0, y1, z0, bend, wide = -4.0, 1.4, -0.62, 0.9, 8
    row = [(y0, z0), *((y1 + bend * math.sin(a), z0 + bend - bend * math.cos(a)) for a in (TAU / 4 * k / 24 for k in range(25))), (y1 + bend, 4.5)]
    b.from_pydata([(x, y, z) for y, z in row for x in (-wide, wide)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(row) - 1)])
    put("sheet", b, m, 60)
    light("window", (-2.6, -1.9, 1.5), (0, 0, 0), power, (1.6, 1.6), (0.93, 0.965, 1.0))
    light("fill", (2.4, -2.4, 0.9), (0, 0, 0), power * 0.25, (1.8, 1.8), (1.0, 0.96, 0.9))
    world((0.3, 0.3, 0.3), (0.55, 0.55, 0.55), (0.8, 0.8, 0.8), 0.6)


def focus(cam, point, stop):
    """Keep one point sharp and let everything nearer and farther go soft."""
    d = cam.data.dof
    d.use_dof, d.aperture_fstop, d.aperture_blades = True, stop, 7
    d.focus_distance = -(cam.matrix_basis.inverted() @ Vector(point)).z
