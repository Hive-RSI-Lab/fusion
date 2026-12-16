"""Custom (made) parts and the layout numbers. Each builder returns a Part in its own frame.

Printed parts are built the way they lie on the printer bed (base on z = 0),
so mech.printable can check them as built; assembly.py turns and places them
(PLACE below). Every part is registered in PARTS with its material, quantity
and the key dimensions that go on its drawing (drawing.py). Dimensions in mm.
The numbers here are the design (DESIGN.md s.2 and s.7); change them here.

Frame (DESIGN.md s.7): x along the tube (grounded end at low x, anode end at
high x), y from the front edge of the base to the back, z up, the bench top at
z = 0 and the base plate's front-left corner on the origin.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import Align, Box, GeomType, Location, Part, Pos, Rot

from . import catalog as C
from .bought import along_x, cyl, tube

CB = (Align.CENTER, Align.CENTER, Align.MIN)     # centred in x, y; base at z = 0
CMIN = (Align.MIN, Align.MIN, Align.MIN)
SIN45 = math.sqrt(0.5)

# ---------------------------------------------------------------- design numbers
# Base and cover (DESIGN.md s.7)
BASE = dict(l=600.0, w=350.0, t=3.0, z0=C.FOOT["h"], foot_in=20.0, hole=4.5, m3=3.4, stud=6.5)
BASE_TOP = BASE["z0"] + BASE["t"]                                   # 13
RIM = dict(w=8.0, h=40.0, lip_in=4.0, lip_w=4.0, lip_h=8.0, tab=(16.0, 12.0, 5.0), hole=4.5,
           long_l=200.0, long_tabs=(30.0, 170.0), short_l=167.0, short_tabs=(40.0, 127.0),
           slot_tabs=(25.0, 142.0), gland_x=(60.0, 110.0), gland_z=20.0, slot=(67.0, 117.0), slot_z=8.0)
COVER = dict(l=600.0, w=350.0, h=250.0, t=3.0, z0=BASE_TOP + RIM["h"], screw=3.4)
COVER_IN = dict(x0=COVER["t"], x1=COVER["l"] - COVER["t"], y0=COVER["t"], y1=COVER["w"] - COVER["t"],
                z1=COVER["z0"] + COVER["h"] - COVER["t"])

# Chamber (DESIGN.md s.2): the tube axis 120 above the base
AXIS_Y, AXIS_Z = 240.0, BASE_TOP + 120.0                            # 240, 133
PLATE = dict(s=100.0, t=12.0, rod_sq=80.0, rod_hole=6.5, stem_hole=6.0, port_d=C.NPT_KF["thread_d"],
             port_off=12.0, lug_hole=3.3, lug_depth=10.0, lug_z=27.0,
             stem_clear=6.5, blind_drill=9.5, blind_thread=8.0)     # anode: 6.5 through; grounded: blind M6 from inside
GASKET = dict(od=60.0, id=44.0, t=3.0)
DISC = dict(d=40.0, t=8.0, r_edge=2.0, tap_d=6.0, tap_depth=6.5, thread=5.0)   # drilled 6.5, the stem in 5 deep
X_GP = 190.0                                                        # grounded plate, -x face
X_GLASS = X_GP + PLATE["t"] + GASKET["t"]                           # 205
X_AP = X_GLASS + C.GLASS["l"] + GASKET["t"]                         # 508: anode plate, -x face
X_CATH = X_GLASS + C.GLASS["l"] / 2 - 5.0                           # 350: cathode face; the gap is centred at gap 10
GAPS = (5.0, 10.0, 20.0)
GAP = 10.0                                                          # the gap the assembly shows
NUT_H = C.M6["nut_h"]
# M6 A2 rod, both fixed. Cathode: 8 of thread in the grounded plate's blind hole, a lock nut inside, 5 in the disc.
# Anode: 5 in the disc, through the plate's 6.5 hole, a bonded washer and a nut outside. Turning a stem never sets
# the gap: the sleeve and spacers between the disc and the anode plate do.
STEM = dict(cath=153.0, anode=170.0)
SLEEVE_C = X_CATH - DISC["t"] - (X_GP + PLATE["t"] + NUT_H)        # 135: cathode sleeve, lock nut to disc
SLEEVE_A = X_AP - C.M6["washer_t"] - (X_CATH + 20.0 + DISC["t"])    # 128.4: anode sleeve at gap 20; spacers below
SPACERS = {20.0: (), 10.0: (10.0,), 5.0: (5.0, 10.0)}
TIE = dict(l=350.0, x0=X_GP - 10.0)                                 # nylon rods x 180..530

# Cradles (PETG) and their silicone pads
CRADLE = dict(t=20.0, foot_w=90.0, foot_h=8.0, body_w=70.0, r=C.GLASS["od"] / 2 + 3.0, hole=4.5, hole_y=5.0)
CRADLE_X = (X_GLASS + 40.0, X_GLASS + 240.0)                        # 245, 445: the cradles' -x faces
PAD = dict(t=3.0, l=CRADLE["t"])

# Gas train (DESIGN.md s.2). Under the cover: adapter in the plate's port, KF16 cross, gauge, blank. The bellows
# leaves through the rim's slot to the valve stand, so every valve is worked with the cover on.
X_KF = X_GP + C.NPT_KF["thread_l"] - 40.0                           # 160: plate adapter's KF face
CROSS_C = (X_KF - C.CROSS["arm"], AXIS_Y, AXIS_Z - PLATE["port_off"])   # (120, 240, 121)
BEL_START = (CROSS_C[0], AXIS_Y, CROSS_C[2] - C.CROSS["arm"])       # (120, 240, 81): cross's down arm
BEL_BEND = (BEL_START[0] - C.BELLOWS["bend_r"], BEL_START[2] - 5.0)     # (80, 76): centre of the quarter bend (x, z)
STAND_Z = BEL_BEND[1] - C.BELLOWS["bend_r"]                         # 36: axis of everything on the valve stand
BEL_END = (BEL_BEND[0] - (C.BELLOWS["l"] - 5.0 - math.pi * C.BELLOWS["bend_r"] / 2), AXIS_Y, STAND_Z)   # x -102.2
STAND_C = (BEL_END[0] - C.CROSS["arm"], AXIS_Y, STAND_Z)            # (-142.2, 240, 36): second cross, arms +-x, +-y
VALVE_C = (STAND_C[0] - 2 * C.CROSS["arm"], AXIS_Y, STAND_Z)        # (-222.2, 240, 36): isolation valve
X_SIDE = CROSS_C[0] - C.CROSS["arm"]                                # 80: cross -x face (the blank and the earth lug)
Y_BACK = AXIS_Y + C.CROSS["arm"]                                    # 280: back KF faces, gas arm and valve outlet
Y_FRONT = AXIS_Y - C.CROSS["arm"]                                   # 200: front KF face, the vent arm
Y_THREAD_END = Y_BACK + 40.0                                        # 320: end of the back adapters' threads
Y_SOL = Y_THREAD_END - C.NPT_KF["thread_l"] + C.SOLENOID["body_l"] / 2   # 322.5: solenoid body centre
Y_NEEDLE = Y_SOL + C.SOLENOID["body_l"] / 2                         # 335: needle valve's inlet
Y_FLARE = Y_THREAD_END - C.NPT_KF["thread_l"] + C.FLARE["l"]        # 340: flare adapter's hose end
Y_VENT = Y_FRONT - 40.0 + C.NPT_KF["thread_l"]                      # 170: vent valve's inner end
# x of the same parts, the names from when the train ran along x
X_THREAD_END, X_SOL, X_NEEDLE, X_FLARE = VALVE_C[0], STAND_C[0], STAND_C[0], VALVE_C[0]
VALVE_STAND = dict(l=150.0, w=120.0, t=6.0, xy=(-250.0, 180.0), hole=4.5, hole_in=8.0,
                   saddle_x=(STAND_C[0] + 14.0, STAND_C[0] + 30.0), saddle_w=40.0, saddle_r=C.KF16["tube_od"] / 2 + 0.175,
                   tie_d=5.0, tie_z=12.0, pad=36.0)
HOSE_CLAMP = dict(t=16.0, foot=70.0, foot_t=4.0, block_w=40.0, r=C.BELLOWS["od"] / 2 + 0.5, tie_d=4.0, tie_z=6.2,
                  hole=4.5, hole_in=8.0)
HOSE_CLAMP_AT = (22.0, AXIS_Y - HOSE_CLAMP["foot"] / 2, BASE_TOP)   # on the base, just inside the slot
BRACKET = dict(t=10.0, x=CROSS_C[0] + 20.0, flange=(12.0, 8.0), leg=16.0, beam_h=24.0, saddle_r=C.KF16["tube_od"] / 2 + 0.175,
               hole=4.5, span=112.0, y0=184.0)

# Electronics inside the cover (DESIGN.md s.7)
STANDOFF = dict(d=8.0, h=10.0, hole=3.4)
EL_Z = BASE_TOP + STANDOFF["h"]                                     # 23: underside of the boards and module
BOARD_XY = (15.0, 25.0)                                             # glow-ctl board's -x, -y corner
MODULE_XY = (170.0, 30.0)
PERF = dict(l=100.0, w=80.0, xy=(160.0, 95.0))
BALLAST = dict(l=150.0, w=100.0, t=6.0, xy=(330.0, 70.0), standoff=C.STANDOFF_NYLON["h"], hole=4.5, tap=2.5,
               hole_in=8.0, r=((40.0, 25.0), (110.0, 25.0), (110.0, 75.0), (40.0, 75.0)))
BALLAST_Z = BASE_TOP + BALLAST["standoff"]                          # 63
EARTH_XY = (30.0, 140.0)

# Interlocks: switches on the base at opposite corners, their actuators on the cover
D4NS_XY = (560.0, 40.0)
KEY_BRACKET = dict(w=30.0, t=5.0, h=30.0, arm=37.0, arm_t=8.0, screw=3.4, screw_x=(5.0, 25.0), screw_z=21.0)
KEY_BRACKET_AT = (545.0, COVER["t"], 101.0)
REED_POST = dict(foot=(50.0, 24.0, 5.0), post=(30.0, 24.0, 87.0), bore=C.REED["d"] + 0.2, hole=4.5, lead=5.0)
REED_POST_AT = (40.0, 310.0, BASE_TOP)
MAG_BRACKET = dict(w=30.0, t=5.0, h=30.0, arm=32.0, arm_t=16.0, bore=C.MAGNET["d"] + 0.2, depth=12.4,
                   screw=3.4, screw_x=(5.0, 25.0), screw_z=23.0)
MAG_BRACKET_AT = (50.0, 310.0, 128.7)

# Outside the cover: control box (printed, BUILD.md s.1) and the gauge blocks
CTRL = dict(l=120.0, w=80.0, h=57.0, wall=2.4, boss_d=8.0, boss_in=6.0, pilot=2.5, lid_t=3.0, hole=C.PANEL_HOLE,
            devices=(("key", 20.0), ("estop", 62.0), ("lamp", 100.0)), gland_x=40.0, gland_z=33.0)
CTRL_XY = (20.0, -130.0)
GAUGE = dict(l=30.0, w=24.0, slot_w=9.0, slot_d=15.0)
GAUGE_XY = (170.0, -120.0)


@dataclass
class Spec:
    name: str
    title: str
    material: str
    qty: int
    build: callable
    dims: dict = field(default_factory=dict)
    notes: str = ""
    printed: bool = False
    holes: callable = None          # for drilled flat parts: returns a list of HoleFace


@dataclass
class HoleFace:
    """One drilled face of a part, as you look at it square on: u to the right, v up, from the origin named in
    `origin`. rows: (label, u, v, d as modelled, what it is). outline: ("rect", u0, v0, u1, v1) or
    ("circle", u, v, r). to3d(u, v, w): the point w below the face, in the part's own frame."""
    title: str
    origin: str
    outline: tuple
    rows: list
    to3d: callable


def _hole_y(x: float, z: float, d: float, y0: float, t: float, tear: bool = False) -> Part:
    """A hole along y through a wall y0..y0+t at (x, z); with a 45-degree teardrop point up."""
    r = d / 2
    p = Pos(x, y0, z) * Rot(-90, 0, 0) * cyl(r, t)
    if tear:
        p += Pos(x, y0 + t / 2, z + r * SIN45) * Rot(0, 45, 0) * Box(r, t, r)
    return p


def _hole_x(y: float, z: float, d: float, x0: float, t: float) -> Part:
    return Pos(x0, y, z) * along_x(cyl(d / 2, t))


# ---------------------------------------------------------------- base and cover
def foot_xy() -> list:
    i, l, w = BASE["foot_in"], BASE["l"], BASE["w"]
    return [(i, i), (l - i, i), (i, w - i), (l - i, w - i)]


def rim_bars() -> list:
    """(spec name, placement, tab positions along the bar) for the ten rim bars."""
    L, S, w = RIM["long_l"], RIM["short_l"], RIM["w"]
    out = []
    for i, x0 in enumerate((0.0, 200.0, 400.0)):
        out.append(("rim_long_glands" if i == 0 else "rim_long", Pos(x0, 0, BASE_TOP), RIM["long_tabs"]))
        out.append(("rim_long", Pos(x0 + L, BASE["w"], BASE_TOP) * Rot(0, 0, 180), RIM["long_tabs"]))
    for y0 in (w, w + S):
        name, tabs = ("rim_short_slot", RIM["slot_tabs"]) if y0 > w else ("rim_short", RIM["short_tabs"])
        out.append((name, Pos(0, y0 + S, BASE_TOP) * Rot(0, 0, -90), tabs))
        out.append(("rim_short", Pos(BASE["l"], y0, BASE_TOP) * Rot(0, 0, 90), RIM["short_tabs"]))
    return out


def rim_tab_xy() -> list:
    out = []
    for _, loc, tabs in rim_bars():
        for tx in tabs:
            v = (loc * Pos(tx, RIM["w"] + RIM["tab"][1] / 2, 0)).position
            out.append((round(v.X, 3), round(v.Y, 3)))
    return out


def standoff_xy() -> list:
    """Centres of the printed M3 standoffs under the board, the perfboard and the module."""
    out = []
    for (x0, y0), (l, w), inset in ((BOARD_XY, (C.BOARD["l"], C.BOARD["w"]), 4.0),
                                    (PERF["xy"], (PERF["l"], PERF["w"]), 3.0),
                                    (MODULE_XY, (C.MODULE["l"], C.MODULE["w"]), 6.0)):
        out += [(x0 + inset, y0 + inset), (x0 + l - inset, y0 + inset),
                (x0 + inset, y0 + w - inset), (x0 + l - inset, y0 + w - inset)]
    return out


def ballast_standoff_xy() -> list:
    b = BALLAST
    x0, y0, i = b["xy"][0], b["xy"][1], b["hole_in"]
    return [(x0 + i, y0 + i), (x0 + b["l"] - i, y0 + i), (x0 + i, y0 + b["w"] - i), (x0 + b["l"] - i, y0 + b["w"] - i)]


def base_hole_groups() -> list:
    """(what the holes are for, [(x, y, d), ...]) for the base plate, in the order of base_holes()."""
    h, m3 = BASE["hole"], BASE["m3"]
    cr = []
    for x in CRADLE_X:
        cr += [(x + CRADLE["t"] / 2, AXIS_Y - CRADLE["foot_w"] / 2 + CRADLE["hole_y"], h),
               (x + CRADLE["t"] / 2, AXIS_Y + CRADLE["foot_w"] / 2 - CRADLE["hole_y"], h)]
    bx = BRACKET["x"] + BRACKET["t"] / 2
    rx, ry, _ = REED_POST_AT
    hx, hy, _ = HOSE_CLAMP_AT
    hc = HOSE_CLAMP
    return [
        ("rim tabs", [(x, y, h) for x, y in rim_tab_xy()]),
        ("tube cradles", cr),
        ("cross bracket", [(bx, BRACKET["y0"] + BRACKET["flange"][0] / 2, h),
                           (bx, BRACKET["y0"] + BRACKET["span"] - BRACKET["flange"][0] / 2, h)]),
        ("board, module and perfboard standoffs", [(x, y, m3) for x, y in standoff_xy()]),
        ("ballast plate standoffs (nylon)", [(x, y, h) for x, y in ballast_standoff_xy()]),
        ("D4NS switch", [(D4NS_XY[0], D4NS_XY[1] - 8.0, h), (D4NS_XY[0], D4NS_XY[1] + 8.0, h)]),
        ("reed post", [(rx + 5.0, ry + REED_POST["foot"][1] / 2, h),
                       (rx + REED_POST["foot"][0] - 5.0, ry + REED_POST["foot"][1] / 2, h)]),
        ("hose clamp", [(hx + hc["t"] / 2, hy + hc["hole_in"], h),
                        (hx + hc["t"] / 2, hy + hc["foot"] - hc["hole_in"], h)]),
        ("earth stud", [(EARTH_XY[0], EARTH_XY[1], BASE["stud"])]),
    ]


def base_holes() -> list:
    """(x, y, d) of every hole in the base plate."""
    return [hole for _, group in base_hole_groups() for hole in group]


def base_plate() -> Part:
    p = Box(BASE["l"], BASE["w"], BASE["t"], align=CMIN)
    for x, y, d in base_holes():
        p -= Pos(x, y, 0) * cyl(d / 2, BASE["t"])
    return p


def cover_screws() -> list:
    """(x, y-wall, z) of the M3 holes for the key and magnet brackets: 'front' or 'back' wall."""
    kx, _, kz = KEY_BRACKET_AT
    mx, _, mz = MAG_BRACKET_AT
    out = [(kx + sx, "front", kz + KEY_BRACKET["screw_z"]) for sx in KEY_BRACKET["screw_x"]]
    out += [(mx + sx, "back", mz + MAG_BRACKET["screw_z"]) for sx in MAG_BRACKET["screw_x"]]
    return out


def cover() -> Part:
    """Polycarbonate open-bottom box, in its own frame (bottom edge on z = 0)."""
    c = COVER
    p = Box(c["l"], c["w"], c["h"], align=CMIN)
    p -= Pos(c["t"], c["t"], 0) * Box(c["l"] - 2 * c["t"], c["w"] - 2 * c["t"], c["h"] - c["t"], align=CMIN)
    for x, wall, z in cover_screws():
        y0 = 0.0 if wall == "front" else c["w"] - c["t"]
        p -= _hole_y(x, z - c["z0"], c["screw"], y0, c["t"])
    return p


def _rim_bar(L: float, tabs) -> Part:
    r = RIM
    p = Box(L, r["w"], r["h"], align=CMIN)
    p += Pos(r["lip_in"], r["w"] - r["lip_w"], r["h"]) * Box(L - 2 * r["lip_in"], r["lip_w"], r["lip_h"], align=CMIN)
    tl, tw, tt = r["tab"]
    for tx in tabs:
        p += Pos(tx - tl / 2, r["w"], 0) * Box(tl, tw, tt, align=CMIN)
        p -= Pos(tx, r["w"] + tw / 2, 0) * cyl(r["hole"] / 2, tt)
    return p


def rim_long() -> Part:
    return _rim_bar(RIM["long_l"], RIM["long_tabs"])


def rim_long_glands() -> Part:
    p = _rim_bar(RIM["long_l"], RIM["long_tabs"])
    for gx in RIM["gland_x"]:
        p -= _hole_y(gx, RIM["gland_z"], C.GLAND_PG9["hole"], 0.0, RIM["w"], tear=True)
    return p


def rim_short() -> Part:
    return _rim_bar(RIM["short_l"], RIM["short_tabs"])


def rim_short_slot() -> Part:
    """Short bar with the open slot for the pump hose and the gas line (a grommet strip lines it)."""
    p = _rim_bar(RIM["short_l"], RIM["slot_tabs"])
    s0, s1 = RIM["slot"]
    p -= Pos(s0, 0, RIM["slot_z"]) * Box(s1 - s0, RIM["w"], RIM["h"] + RIM["lip_h"], align=CMIN)
    return p


# ---------------------------------------------------------------- chamber
def _end_plate(port: bool) -> Part:
    """End plate, thickness along x from 0, centred on the tube axis in y and z. The grounded plate (port) has a
    blind M6 hole from its inner (+x) face, so the cathode stem is no leak path; the anode plate a clearance hole."""
    pl = PLATE
    s, t, a = pl["s"], pl["t"], pl["rod_sq"] / 2
    p = Box(t, s, s, align=(Align.MIN, Align.CENTER, Align.CENTER))
    if port:
        p -= _hole_x(0, 0, pl["stem_hole"], t - pl["blind_drill"], pl["blind_drill"])
    else:
        p -= _hole_x(0, 0, pl["stem_clear"], 0, t)
    for y in (-a, a):
        for z in (-a, a):
            p -= _hole_x(y, z, pl["rod_hole"], 0, t)
    if port:
        p -= _hole_x(0, -pl["port_off"], pl["port_d"], 0, t)
    p -= _hole_y(t / 2, pl["lug_z"], pl["lug_hole"], -s / 2, pl["lug_depth"])
    return p


def ground_plate() -> Part:
    return _end_plate(True)


def anode_plate() -> Part:
    return _end_plate(False)


def gasket() -> Part:
    return tube(GASKET["od"], GASKET["id"], GASKET["t"])


def electrode_disc() -> Part:
    """Disc on the z axis: back face (the blind M6) at z = 0, face to the gap at z = t."""
    d = DISC
    p = cyl(d["d"] / 2, d["t"])
    rim = [e for e in p.edges() if e.geom_type == GeomType.CIRCLE]
    p = p.fillet(d["r_edge"], rim)
    p -= cyl(d["tap_d"] / 2, d["tap_depth"])
    return p


def cradle() -> Part:
    """Tube cradle, printed upright as used: x is the thickness, the tube axis along x at the top."""
    c = CRADLE
    fw, bw = c["foot_w"], c["body_w"]
    p = Box(c["t"], fw, c["foot_h"], align=CMIN)
    p += Pos(0, (fw - bw) / 2, c["foot_h"]) * Box(c["t"], bw, AXIS_Z - BASE_TOP - c["foot_h"], align=CMIN)
    p -= Pos(0, fw / 2, AXIS_Z - BASE_TOP) * along_x(cyl(c["r"], c["t"]))
    for y in (c["hole_y"], fw - c["hole_y"]):
        p -= Pos(c["t"] / 2, y, 0) * cyl(c["hole"] / 2, c["foot_h"])
    return p


def pad() -> Part:
    """Silicone pad: half ring under the glass, axis along x from 0, on the tube axis."""
    r = C.GLASS["od"] / 2
    p = along_x(tube(2 * (r + PAD["t"]), 2 * r, PAD["l"]))
    return p - Pos(-1, 0, 0) * Box(PAD["l"] + 2, 2 * (r + PAD["t"]) + 2, r + PAD["t"] + 1,
                                   align=(Align.MIN, Align.CENTER, Align.MIN))


def cross_bracket() -> Part:
    """KF16 cross bracket, printed flat on its side: X across the tube, Y up in use, Z = thickness."""
    b = BRACKET
    fl, fh = b["flange"]
    span, leg, bh, t = b["span"], b["leg"], b["beam_h"], b["t"]
    h = CROSS_C[2] - BASE_TOP                                       # 106: base to the arm's axis
    p = Box(fl, fh, t, align=CMIN) + Pos(span - fl, 0, 0) * Box(fl, fh, t, align=CMIN)
    p += Pos(fl, 0, 0) * Box(leg, h, t, align=CMIN)
    p += Pos(span - fl - leg, 0, 0) * Box(leg, h, t, align=CMIN)
    p += Pos(fl, h - bh, 0) * Box(span - 2 * fl, bh, t, align=CMIN)
    p -= Pos(span / 2, h, 0) * cyl(b["saddle_r"], t)
    for x in (fl / 2, span - fl / 2):
        p -= Pos(x, 0, t / 2) * Rot(-90, 0, 0) * cyl(b["hole"] / 2, fh)
    return p


def bracket_location() -> Location:
    return Pos(BRACKET["x"], BRACKET["y0"], BASE_TOP) * Rot(0, 0, 90) * Rot(90, 0, 0)


def valve_stand() -> Part:
    """Stand for the valves outside the cover, as it lies on the bench: saddle under the cross's +x arm, pad under
    the isolation valve, a cable-tie hole through the saddle. Four holes to screw it to the bench."""
    v = VALVE_STAND
    x0, y0 = v["xy"]
    p = Box(v["l"], v["w"], v["t"], align=CMIN)
    cy = AXIS_Y - y0
    sx0, sx1 = v["saddle_x"]
    top = STAND_Z - v["t"]
    p += Pos((sx0 + sx1) / 2 - x0, cy, v["t"]) * Box(sx1 - sx0, v["saddle_w"], top, align=CB)
    p -= Pos(sx0 - x0, cy, STAND_Z) * along_x(cyl(v["saddle_r"], sx1 - sx0))
    p -= _hole_y((sx0 + sx1) / 2 - x0, v["tie_z"], v["tie_d"], cy - v["saddle_w"] / 2, v["saddle_w"], tear=True)
    p += Pos(VALVE_C[0] - x0, cy, v["t"]) * Box(v["pad"], v["pad"], STAND_Z - C.VALVE["body"] / 2 - v["t"], align=CB)
    i = v["hole_in"]
    for x in (i, v["l"] - i):
        for y in (i, v["w"] - i):
            p -= Pos(x, y, 0) * cyl(v["hole"] / 2, v["t"])
    return p


def hose_clamp() -> Part:
    """Saddle for the bellows, screwed to the base just inside the slot; a cable tie through it holds the hose down."""
    c = HOSE_CLAMP
    t, cy, h = c["t"], c["foot"] / 2, STAND_Z - BASE_TOP
    p = Box(t, c["foot"], c["foot_t"], align=CMIN)
    p += Pos(t / 2, cy, 0) * Box(t, c["block_w"], h, align=CB)
    p -= Pos(0, cy, h) * along_x(cyl(c["r"], t))
    p -= _hole_y(t / 2, c["tie_z"], c["tie_d"], cy - c["block_w"] / 2, c["block_w"], tear=True)
    for y in (c["hole_in"], c["foot"] - c["hole_in"]):
        p -= Pos(t / 2, y, 0) * cyl(c["hole"] / 2, c["foot_t"])
    return p


# ---------------------------------------------------------------- HV and electronics
def ballast_taps() -> list:
    """(x, y) of the 16 M3 taps for the four resistors, from the plate's corner."""
    r = C.BALLAST_R
    return [(cx + sx * (r["flange_l"] / 2 - 3), cy + sy * (r["flange_w"] / 2 - 4))
            for cx, cy in BALLAST["r"] for sx in (-1, 1) for sy in (-1, 1)]


def ballast_plate() -> Part:
    b = BALLAST
    p = Box(b["l"], b["w"], b["t"], align=CMIN)
    i = b["hole_in"]
    for x in (i, b["l"] - i):
        for y in (i, b["w"] - i):
            p -= Pos(x, y, 0) * cyl(b["hole"] / 2, b["t"])
    for x, y in ballast_taps():
        p -= Pos(x, y, 0) * cyl(b["tap"] / 2, b["t"])
    return p


def standoff_m3() -> Part:
    s = STANDOFF
    return tube(s["d"], s["hole"], s["h"])


# ---------------------------------------------------------------- interlock brackets (printed as used, arm on the bed)
def key_bracket() -> Part:
    """Holds the D4NS key under the front wall of the cover: plate on the wall, arm into the box."""
    k = KEY_BRACKET
    p = Box(k["w"], k["t"], k["h"], align=CMIN)
    p += Pos(0, k["t"], 0) * Box(k["w"], k["arm"], k["arm_t"], align=CMIN)
    for x in k["screw_x"]:
        p -= _hole_y(x, k["screw_z"], k["screw"], 0, k["t"])
    return p


def magnet_bracket() -> Part:
    """Holds the reed magnet over the reed post, screwed to the back wall of the cover."""
    m = MAG_BRACKET
    p = Box(m["w"], m["arm"], m["arm_t"], align=CMIN)
    p += Pos(0, m["arm"], 0) * Box(m["w"], m["t"], m["h"], align=CMIN)
    p -= Pos(m["w"] / 2, 12.0, 0) * cyl(m["bore"] / 2, m["depth"])
    for x in m["screw_x"]:
        p -= _hole_y(x, m["screw_z"], m["screw"], m["arm"], m["t"])
    return p


def reed_post() -> Part:
    """Reed switch post on the base: foot with two M4 holes, the reed in a blind bore from the top."""
    r = REED_POST
    fl, fw, ft = r["foot"]
    pl, pw, ph = r["post"]
    p = Box(fl, fw, ft, align=CMIN)
    x0 = (fl - pl) / 2
    p += Pos(x0, 0, 0) * Box(pl, pw, ph, align=CMIN)
    bz = ph - C.REED["l"] - 0.2
    p -= Pos(fl / 2, fw / 2, bz) * cyl(r["bore"] / 2, ph - bz)
    p -= Pos(fl / 2, fw / 2, bz + r["lead"] / 2 + 0.1) * along_x(cyl(r["lead"] / 2, pl / 2))   # lead out the +x side
    for x in (5.0, fl - 5.0):
        p -= Pos(x, fw / 2, 0) * cyl(r["hole"] / 2, ft)
    return p


# ---------------------------------------------------------------- control box (outside the cover) and gauge blocks
def ctrl_box() -> Part:
    c = CTRL
    l, w, h, t = c["l"], c["w"], c["h"], c["wall"]
    p = Box(l, w, h, align=CMIN) - Pos(t, t, t) * Box(l - 2 * t, w - 2 * t, h, align=CMIN)
    i = c["boss_in"]
    for x in (i, l - i):
        for y in (i, w - i):
            p += Pos(x, y, t) * cyl(c["boss_d"] / 2, h - t)
            p -= Pos(x, y, h - 10.0) * cyl(c["pilot"] / 2, 10.0)
    p -= _hole_y(c["gland_x"], c["gland_z"], C.GLAND_PG7["hole"], w - t, t, tear=True)
    return p


def ctrl_lid() -> Part:
    c = CTRL
    p = Box(c["l"], c["w"], c["lid_t"], align=CMIN)
    for _, x in c["devices"]:
        p -= Pos(x, c["w"] / 2, 0) * cyl(c["hole"] / 2, c["lid_t"])
    i = c["boss_in"]
    for x in (i, c["l"] - i):
        for y in (i, c["w"] - i):
            p -= Pos(x, y, 0) * cyl(3.4 / 2, c["lid_t"])
    return p


def _gauge(h: float) -> Part:
    g = GAUGE
    p = Box(g["l"], g["w"], h, align=CMIN)
    return p - Pos(0, (g["w"] - g["slot_w"]) / 2, 0) * Box(g["slot_d"], g["slot_w"], h, align=CMIN)


def gauge_5() -> Part:
    return _gauge(5.0)


def gauge_10() -> Part:
    return _gauge(10.0)


def gauge_20() -> Part:
    return _gauge(20.0)


# ---------------------------------------------------------------- where each custom part goes (one Location per copy)
def place() -> dict:
    out = {"base_plate": [Pos(0, 0, BASE["z0"])], "cover": [Pos(0, 0, COVER["z0"])]}
    for name, loc, _ in rim_bars():
        out.setdefault(name, []).append(loc)
    out["ground_plate"] = [Pos(X_GP, AXIS_Y, AXIS_Z)]
    out["anode_plate"] = [Pos(X_AP, AXIS_Y, AXIS_Z)]
    out["gasket"] = [Pos(X_GP + PLATE["t"], AXIS_Y, AXIS_Z) * Rot(0, 90, 0),
                     Pos(X_AP - GASKET["t"], AXIS_Y, AXIS_Z) * Rot(0, 90, 0)]
    out["electrode_disc"] = [Pos(X_CATH - DISC["t"], AXIS_Y, AXIS_Z) * Rot(0, 90, 0),
                             Pos(X_CATH + GAP + DISC["t"], AXIS_Y, AXIS_Z) * Rot(0, -90, 0)]
    out["cradle"] = [Pos(x, AXIS_Y - CRADLE["foot_w"] / 2, BASE_TOP) for x in CRADLE_X]
    out["pad"] = [Pos(x, AXIS_Y, AXIS_Z) for x in CRADLE_X]
    out["cross_bracket"] = [bracket_location()]
    out["valve_stand"] = [Pos(*VALVE_STAND["xy"], 0)]
    out["hose_clamp"] = [Pos(*HOSE_CLAMP_AT)]
    out["ballast_plate"] = [Pos(BALLAST["xy"][0], BALLAST["xy"][1], BALLAST_Z)]
    out["standoff_m3"] = [Pos(x, y, BASE_TOP) for x, y in standoff_xy()]
    out["key_bracket"] = [Pos(*KEY_BRACKET_AT)]
    out["reed_post"] = [Pos(*REED_POST_AT)]
    out["magnet_bracket"] = [Pos(*MAG_BRACKET_AT)]
    out["ctrl_box"] = [Pos(CTRL_XY[0], CTRL_XY[1], 0)]
    out["ctrl_lid"] = [Pos(CTRL_XY[0], CTRL_XY[1], CTRL["h"])]
    for i, n in enumerate(("gauge_5", "gauge_10", "gauge_20")):
        out[n] = [Pos(GAUGE_XY[0] + 40.0 * i, GAUGE_XY[1], 0)]
    return out


# ---------------------------------------------------------------- hole tables for the drilled flat parts
def _labelled(prefix: str, pts: list, d: float, what: str) -> list:
    return [(f"{prefix}{k + 1}", x, y, d, what) for k, (x, y) in enumerate(pts)]


def base_plate_holes() -> list:
    rows = []
    what = {BASE["hole"]: "M4 clear", BASE["m3"]: "M3 clear", BASE["stud"]: "M6 clear"}
    for letter, (name, group) in zip("ABCDEFGHJ", base_hole_groups()):
        rows += [(f"{letter}{k + 1}", x, y, d, f"{what[d]}: {name}") for k, (x, y, d) in enumerate(group)]
    return [HoleFace("Top face", "front-left corner", ("rect", 0, 0, BASE["l"], BASE["w"]), rows,
                     lambda u, v, w: (u, v, BASE["t"] - w))]


def _end_plate_holes(port: bool) -> list:
    pl = PLATE
    s, t, a = pl["s"], pl["t"], pl["rod_sq"] / 2
    rows = _labelled("R", [(y, z) for z in (a, -a) for y in (-a, a)], pl["rod_hole"], "M6 clear, through: tie rod")
    if port:
        rows.append(("S", 0.0, 0.0, pl["stem_hole"],
                     f"M6 blind: drill 5.0 x {pl['blind_drill']:g} deep, {pl['blind_thread']:g} of thread: cathode stem"))
        rows.append(("P", 0.0, -pl["port_off"], pl["port_d"], "1/4 NPT through (drill 11.1, tap from the far face)"))
        title = "Inner face (gasket side), blind hole on this side"
    else:
        rows.append(("S", 0.0, 0.0, pl["stem_clear"], "6.5 through: anode stem, bonded washer outside"))
        title = "Outer face (nut side)"
    inner = HoleFace(title, "plate centre; right is the back of the bench, up is up", ("rect", -s / 2, -s / 2, s / 2, s / 2),
                     rows, lambda u, v, w: (t - w, u, v))
    edge = HoleFace("Front edge", "left edge = the -x face; centre height", ("rect", 0, -s / 2, t, s / 2),
                    [("L", t / 2, pl["lug_z"], pl["lug_hole"], f"M4: drill 3.3 x {pl['lug_depth']:g} deep: lug")],
                    lambda u, v, w: (u, -s / 2 + w, v))
    return [inner, edge]


def ground_plate_holes() -> list:
    return _end_plate_holes(True)


def anode_plate_holes() -> list:
    return _end_plate_holes(False)


def ballast_plate_holes() -> list:
    b = BALLAST
    i, l, w_ = b["hole_in"], b["l"], b["w"]
    rows = _labelled("A", [(x, y) for y in (i, w_ - i) for x in (i, l - i)], b["hole"], "M4 clear: nylon standoff")
    rows += _labelled("B", ballast_taps(), b["tap"], "M3 tapped (drill 2.5): resistor")
    return [HoleFace("Top face", "front-left corner", ("rect", 0, 0, l, w_), rows, lambda u, v, w: (u, v, b["t"] - w))]


def cover_holes() -> list:
    c = COVER
    front = [(x, z - c["z0"]) for x, wall, z in cover_screws() if wall == "front"]
    back = [(c["l"] - x, z - c["z0"]) for x, wall, z in cover_screws() if wall == "back"]
    o = ("rect", 0, 0, c["l"], c["h"])
    return [HoleFace("Front wall, from outside", "bottom left corner", o,
                     _labelled("K", front, c["screw"], "M3 clear: D4NS key bracket"), lambda u, v, w: (u, w, v)),
            HoleFace("Back wall, from outside", "bottom left corner", o,
                     _labelled("M", back, c["screw"], "M3 clear: magnet bracket"),
                     lambda u, v, w: (c["l"] - u, c["w"] - w, v))]


def disc_holes() -> list:
    d = DISC
    return [HoleFace("Back face", "disc centre", ("circle", 0, 0, d["d"] / 2),
                     [("S", 0.0, 0.0, d["tap_d"], f"M6 blind: drill 5.0 x {d['tap_depth']:g} deep, bottoming tap")],
                     lambda u, v, w: (u, v, w))]


def gasket_holes() -> list:
    g = GASKET
    return [HoleFace("Cut line", "centre", ("circle", 0, 0, g["od"] / 2), [("B", 0.0, 0.0, g["id"], "bore, cut")],
                     lambda u, v, w: (u, v, w))]


PARTS: list[Spec] = [
    Spec("base_plate", "Base plate", "Aluminium 5052 or 6061, 3 mm", 1, base_plate,
         {"l": BASE["l"], "w": BASE["w"], "t": BASE["t"], "holes": len(base_holes()), "M4 clear": BASE["hole"],
          "M3 clear": BASE["m3"], "stud": BASE["stud"]},
         "Earthed: the earth stud at the board end. Four rubber feet (10 high) underneath. "
         "Hole positions on the next sheets; or drill to the 1:1 print (out/templates/).", holes=base_plate_holes),
    Spec("cover", "Cover", "Polycarbonate, 3 mm", 1, cover,
         {"l": COVER["l"], "w": COVER["w"], "h": COVER["h"], "t": COVER["t"], "M3 clear": COVER["screw"]},
         "Open-bottom box, five panels solvent-bonded or angle-joined. Lifts straight up off the rim. "
         "Two M3 holes in the front wall for the D4NS key bracket, two in the back wall for the magnet bracket.",
         holes=cover_holes),
    Spec("rim_long", "Cover rim, long bar", "PETG", 5, rim_long,
         {"l": RIM["long_l"], "w": RIM["w"], "h": RIM["h"], "lip": f"{RIM['lip_w']:g} x {RIM['lip_h']:g}",
          "tab pitch": RIM["long_tabs"][1] - RIM["long_tabs"][0]},
         "Front and back edges of the base. The lip on top locates the cover's walls (1 mm clear). "
         "Two M4 x 10 through the tabs into the base.", printed=True),
    Spec("rim_long_glands", "Cover rim, long bar with glands", "PETG", 1, rim_long_glands,
         {"l": RIM["long_l"], "gland hole": C.GLAND_PG9["hole"], "gland x": "60, 110", "gland z": RIM["gland_z"]},
         "Front-left bar: two PG9 glands, the loop cable and the 24 V lead. Teardrop holes print without support.",
         printed=True),
    Spec("rim_short", "Cover rim, short bar", "PETG", 3, rim_short,
         {"l": RIM["short_l"], "w": RIM["w"], "h": RIM["h"], "tabs": "40, 127"},
         "Left and right edges between the long bars.", printed=True),
    Spec("rim_short_slot", "Cover rim, short bar with slot", "PETG", 1, rim_short_slot,
         {"l": RIM["short_l"], "slot": f"{RIM['slot'][1] - RIM['slot'][0]:g} wide from {RIM['slot_z']:g} up",
          "tabs": "25, 142"},
         "Upper left bar: the bellows to the valve stand leaves through the slot; a slotted rubber "
         "grommet strip closes it round the hose.", printed=True),
    Spec("ground_plate", "Grounded end plate", "Aluminium 6061, 12 mm", 1, ground_plate,
         {"s": PLATE["s"], "t": PLATE["t"], "rods": f"4 x {PLATE['rod_hole']:g} on {PLATE['rod_sq']:g} sq",
          "port": f"1/4 NPT, {PLATE['port_off']:g} below centre", "centre": f"M6 blind from inside, {PLATE['blind_drill']:g} deep",
          "lug": f"M4 x {PLATE['lug_depth']:g} in the front edge, {PLATE['lug_z']:g} above centre"},
         "Gas port 12 mm below the axis: its edge is 3 mm inside the gasket bore (44 ID). The cathode stem's M6 "
         "hole is blind, from the gasket side, so it is no leak path. Earth lug on the front edge.",
         holes=ground_plate_holes),
    Spec("anode_plate", "Anode end plate", "Aluminium 6061, 12 mm", 1, anode_plate,
         {"s": PLATE["s"], "t": PLATE["t"], "rods": f"4 x {PLATE['rod_hole']:g} on {PLATE['rod_sq']:g} sq",
          "centre": f"{PLATE['stem_clear']:g} clear",
          "lug": f"M4 x {PLATE['lug_depth']:g} in the front edge, {PLATE['lug_z']:g} above centre"},
         "At up to 2 kV in use. At least 50 mm from the cover and from earthed metal (tests). The anode stem "
         "goes through the centre hole; a bonded washer and a nut outside seal it. Face the outside smooth round "
         "the hole for the washer.", holes=anode_plate_holes),
    Spec("electrode_disc", "Electrode disc", "Aluminium 6061, 40 round bar", 2, electrode_disc,
         {"d": DISC["d"], "t": DISC["t"], "edge r": DISC["r_edge"], "blind M6": f"drill {DISC['tap_depth']:g} deep"},
         "Both faces' edges rounded r2, face polished. Blind M6 in the back, bottoming tap: the stem screws in "
         "5 mm and leaves 1.5 mm of aluminium under the face.", holes=disc_holes),
    Spec("gasket", "Tube gasket", "Silicone sheet, 3 mm", 2, gasket,
         {"od": GASKET["od"], "id": GASKET["id"], "t": GASKET["t"]},
         "ID 44 so the plate's gas port at 12 off axis opens into the tube.", holes=gasket_holes),
    Spec("cradle", "Tube cradle", "PETG", 2, cradle,
         {"t": CRADLE["t"], "foot": f"{CRADLE['foot_w']:g} x {CRADLE['foot_h']:g}", "seat r": CRADLE["r"],
          "axis h": AXIS_Z - BASE_TOP},
         "Prints upright as used. A 3 mm silicone pad lines the seat; glass touches nothing else.", printed=True),
    Spec("pad", "Cradle pad", "Silicone sheet, 3 mm", 2, pad, {"l": PAD["l"], "r in": C.GLASS["od"] / 2, "t": PAD["t"]},
         "A 20 x 85 strip of the gasket sheet bent into the seat."),
    Spec("cross_bracket", "KF16 cross bracket", "PETG", 1, cross_bracket,
         {"span": BRACKET["span"], "h": CROSS_C[2] - BASE_TOP, "t": BRACKET["t"], "saddle r": BRACKET["saddle_r"]},
         "Holds the cross's +x arm in its saddle so the plate adapter carries no bending. The bellows "
         "drops in front of it. Prints flat on its side.", printed=True),
    Spec("valve_stand", "Valve stand", "PETG", 1, valve_stand,
         {"l": VALVE_STAND["l"], "w": VALVE_STAND["w"], "t": VALVE_STAND["t"], "axis h": STAND_Z,
          "saddle r": VALVE_STAND["saddle_r"], "holes": f"4 x {VALVE_STAND['hole']:g}"},
         "On the bench to the left of the base, outside the cover: carries the second KF16 cross, the isolation "
         "valve, the gas valves and the vent. Screw or clamp it to the bench; a cable tie holds the cross down.",
         printed=True),
    Spec("hose_clamp", "Bellows clamp", "PETG", 1, hose_clamp,
         {"foot": f"{HOSE_CLAMP['t']:g} x {HOSE_CLAMP['foot']:g}", "seat r": HOSE_CLAMP["r"],
          "axis h": STAND_Z - BASE_TOP, "holes": f"2 x {HOSE_CLAMP['hole']:g}"},
         "Screwed to the base just inside the slot (2 x M4). A cable tie through it and round the bellows takes "
         "the pull of the pump hose off the cross and the glass.", printed=True),
    Spec("ballast_plate", "Ballast heatsink plate", "Aluminium 6061, 6 mm", 1, ballast_plate,
         {"l": BALLAST["l"], "w": BALLAST["w"], "t": BALLAST["t"], "standoffs": f"M4 x {BALLAST['standoff']:g}",
          "resistor taps": "16 x M3"},
         "Four 51 k 10 W resistors in series. On nylon standoffs, 50 mm from every earthed part: treat the plate "
         "as live.", holes=ballast_plate_holes),
    Spec("standoff_m3", "Board standoff", "PETG", 12, standoff_m3,
         {"d": STANDOFF["d"], "h": STANDOFF["h"], "hole": STANDOFF["hole"]},
         "Under the glow-ctl board, the dump/bleeder perfboard and the HV module. M3 x 16 through.", printed=True),
    Spec("key_bracket", "D4NS key bracket", "PETG", 1, key_bracket,
         {"w": KEY_BRACKET["w"], "arm": KEY_BRACKET["arm"], "h": KEY_BRACKET["h"]},
         "On the inside of the cover's front wall (2 x M3). The key, screwed under the arm, drops into the "
         "switch on the base as the cover goes on. Prints arm down.", printed=True),
    Spec("magnet_bracket", "Reed magnet bracket", "PETG", 1, magnet_bracket,
         {"w": MAG_BRACKET["w"], "arm": MAG_BRACKET["arm"], "bore": MAG_BRACKET["bore"], "depth": MAG_BRACKET["depth"]},
         "On the inside of the cover's back wall (2 x M3). The magnet is glued in the bore; with the cover "
         "on it stands 3 mm over the reed.", printed=True),
    Spec("reed_post", "Reed post", "PETG", 1, reed_post,
         {"foot": "50 x 24 x 5", "post": "30 x 24 x 87", "bore": REED_POST["bore"]},
         "Back-left corner of the base, opposite the D4NS. The reed sits in the bore, its leads out the side.",
         printed=True),
    Spec("ctrl_box", "Control box", "PETG", 1, ctrl_box,
         {"l": CTRL["l"], "w": CTRL["w"], "h": CTRL["h"], "wall": CTRL["wall"], "gland": C.GLAND_PG7["hole"]},
         "Outside the cover, on the bench. One PG7 gland for the loop cable.", printed=True),
    Spec("ctrl_lid", "Control box lid", "PETG", 1, ctrl_lid,
         {"t": CTRL["lid_t"], "panel holes": f"3 x {CTRL['hole']:g}", "pitch": "42, 38"},
         "Key switch, E-stop and ARMED lamp, 22 mm panel devices. 4 x M3 x 10 into the bosses.", printed=True),
    Spec("gauge_5", "Gap gauge 5 mm", "PETG", 1, gauge_5, {"l": GAUGE["l"], "w": GAUGE["w"], "h": 5.0,
                                                          "slot": f"{GAUGE['slot_w']:g} x {GAUGE['slot_d']:g}"},
         "Checks the gap between the discs; the slot clears the 8 mm stem sleeve.", printed=True),
    Spec("gauge_10", "Gap gauge 10 mm", "PETG", 1, gauge_10, {"l": GAUGE["l"], "w": GAUGE["w"], "h": 10.0}, printed=True),
    Spec("gauge_20", "Gap gauge 20 mm", "PETG", 1, gauge_20, {"l": GAUGE["l"], "w": GAUGE["w"], "h": 20.0}, printed=True),
]


def spec(name: str) -> Spec:
    return next(p for p in PARTS if p.name == name)
