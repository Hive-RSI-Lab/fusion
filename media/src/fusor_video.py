"""The fusor going together in build order, as stop motion in the workshop.

blender -b --factory-startup -P media/src/fusor_video.py -- STL_DIR OUT.blend [WIDTH] [SAMPLES]

Saves the scene with one frame per pose. Next to it goes a .txt that says how many beats each pose is held:
fusor_video.sh draws the poses and turns the two into the film.
"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fusor_scene as F  # noqa: E402
import workshop as W  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
stl, out = args[0], Path(args[1]).resolve()
nums = [int(a) for a in args[2:]]
width, samples = nums + [1600, 64][len(nums):]

sc = F.reset(samples=samples, res=(width, width * 9 // 16))
sc.render.use_persistent_data = True
sc.render.use_overwrite = False                          # a second run draws only what is missing
objs = F.load(stl)


def made(build):
    """Every object one call puts in the scene, in the order it made them."""
    n = len(sc.collection.objects)
    build()
    return list(sc.collection.objects)[n:]


bpy.data.objects.remove(objs.pop("rough_pump")[0])
bolts, pump, lines = made(W.bolts), made(W.pump), made(W.cables)
ball, hv_cable, switches = made(W.ball), made(W.hv_cable), made(W.switches)
cords = [o for o in lines if o.type == "CURVE"]
hose = [o for o in lines if o not in cords]
W.open_door(objs)
W.room()
bpy.context.view_layer.update()

part = lambda *names: [objs[n][0] for n in names]
group = lambda *groups: [o for o, i in objs.values() if i["group"] in groups]
hold = {}                                                # pose -> beats, where it is more than one
used, now = set(), 1


def show(things, first):
    for o in things:
        assert o.name not in used, o.name
        used.add(o.name)
        if first > 1:
            o.hide_render = True
            o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=first)


def move(things, offset, poses=3, step=None):
    """Bring parts in from an offset, slower as they arrive. The next part starts `step` poses later."""
    global now
    show(things, now)
    home = [o.location.copy() for o in things]
    for k in range(poses):
        left = (1 - k / (poses - 1)) ** 1.7
        for o, at in zip(things, home):
            o.location = at + Vector(offset) * left
            o.keyframe_insert("location", frame=now + k)
    now += poses if step is None else step


def place(things, poses=1):
    """Put small parts straight where they go, a share of them per pose."""
    global now
    for k in range(poses):
        show(things[k::poses], now + k)
    now += poses


def grow(curves, poses):
    global now
    show(curves, now)
    for k in range(poses):
        for o in curves:
            o.data.bevel_factor_end = (k + 1) / poses
            o.data.keyframe_insert("bevel_factor_end", frame=now + k)
    now += poses


def cut(name, shown, az, el, lens, margin, focus, stop):
    """A new fixed camera from this pose on."""
    if sc.camera:
        hold[now - 1] = 7
    sc.camera = None
    cam = F.camera((0, 0, -0.2), az=az, el=el, dist=4, lens=lens)
    F.fit(cam, shown, margin)
    W.focus(cam, focus, stop)
    sc.timeline_markers.new(name, frame=now).camera = cam


# the stand, the pumps and the chamber
cut("stand", group("stand", "chamber", "pump"), 30, 10, 60, 0.12, (0, -0.15, -0.2), 4.0)
now += 1                                                 # the empty floor
for n in ("leg3", "leg4", "leg1", "leg2"):
    move(part(n), (0, 0, 0.45), 3, 2)
now += 1
move(part("shelf"), (0, -0.7, 0), 4)
move(part("top_plate"), (0, 0, 0.5), 4)
move(pump, (0, -0.8, 0), 5)
place(part("saddle1", "saddle2", "saddle3", "saddle4"), 2)
move(part("cross"), (0, 0, 0.55), 5)

# the ports, close by
cut("chamber", group("chamber", "port", "hv", "detector"), 36, 17, 70, 0.03, (0.05, -0.16, 0.03), 5.6)
now += 1
for n, off in (("reducer-X", (-0.4, 0, 0)), ("reducer+Y", (0, 0.4, 0)), ("reducer-Z", (0, 0, -0.35)), ("reducer+X", (0.4, 0, 0)),
               ("blank-Y", (0, -0.45, 0)), ("reducer+Z", (0, 0, 0.4))):
    move(part(n), off, 3, 2)
now += 1
for k in (1, 2, 5, 0, 3, 4):                             # 16 bolts and 16 nuts a flange
    place(bolts[32 * k:32 * k + 32], 2)
move(part("turbo"), (0, 0, -0.35), 3, 2)
move(part("turbo_band"), (0, -0.4, 0), 3, 2)
move(part("hv_feedthrough", "hv_pin", "coupler", "stalk_rod", "stalk_sleeve", "grid"), (0, 0, 0.62), 8)
move(part("ft_collar"), (0, 0, 0.35), 3)
move(part("ft_collar_lead"), (0, 0, 0.35), 3)
move(ball, (0, 0, 0.3), 3)
move(part("gauge_tee"), (-0.35, 0, 0), 3, 2)
move(part("kf16_pirani", "pirani"), (-0.35, 0, 0), 3, 2)
move(part("kf16_cdg", "cdg"), (0, 0, 0.35), 3)
place(bolts[192:], 2)
rest = [n for n, (o, i) in objs.items() if i["group"] == "port" and o.name not in used]
for n in rest:
    o = objs[n][0]
    mid = sum((Vector(c) for c in o.bound_box), Vector()) / 8
    axis = max(range(3), key=lambda k: abs(mid[k]))
    move([o], [0.35 * (1 if mid[k] > 0 else -1) if k == axis else 0 for k in range(3)], 3, 2)
now += 1
move(part("moderator", "he3_tube"), (0.25, -0.35, 0), 4)

# the cage goes over it
cut("cage", group("stand", "chamber", "pump", "cage", "tank", "control"), 15, 10, 50, 0.06, (0, -0.4, 0), 5.6)
now += 1
move(hose, (0, -0.5, 0), 4)
grow(cords, 6)
move(part("tank_body"), (0.9, 0, 0), 4)
move(part("tank_lid", "bushing"), (0, 0, 0.5), 3)
grow(hv_cable, 5)
move(part("cage_frame"), (0, 0, 1.9), 7)
for n, off in (("panel+Y", (0, 0.5, 0)), ("panel-X", (-0.5, 0, 0)), ("panel+X", (0.5, 0, 0)), ("panel_top", (0, 0, 0.5)),
               ("panel-Y_left", (0, -0.5, 0)), ("panel-Y_right", (0, -0.5, 0)), ("panel-Y_over", (0, -0.5, 0)), ("door", (0, -0.6, 0))):
    move(part(n), off, 3, 2)
now += 1
move(part("encl_base"), (0.2, -0.6, 0), 4)
move(part("encl_lid") + switches, (0.1, -0.4, 0.1), 3)
last = now - 1
hold[last] = 25

missed = [n for n, (o, i) in objs.items() if o.name not in used]
assert not missed, missed
sc.frame_start, sc.frame_end = 1, last
sc.frame_set(1)
out.with_suffix(".txt").write_text("".join(f"{hold.get(p, 1)}\n" for p in range(1, last + 1)))
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
print("saved", out, last, "poses,", sum(hold.get(p, 1) for p in range(1, last + 1)), "beats", flush=True)
