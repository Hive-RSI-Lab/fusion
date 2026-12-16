"""Custom (made) parts and the layout numbers. Each builder returns a Part in its own frame.

Printed parts are built the way they lie on the printer bed (base on z = 0),
so mech.printable can check them as built; assembly.py turns and places them
(PLACE below). Every part is registered in PARTS with its material, quantity
and the key dimensions that go on its drawing (drawing.py). Dimensions in mm.
The numbers here are the design (DESIGN.md s.2 and s.7); change them here.

Frame (DESIGN.md s.7): x along the tube (grounded end and probe at low x,
HV end, the cathode, at high x), y from the front edge of the base to the back,
z up, the bench top at z = 0 and the base plate's front-left corner on the origin.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import Align, Box, Cone, Location, Part, Pos, Rot

from . import catalog as C
from .bought import along_x, cyl, tube

CB = (Align.CENTER, Align.CENTER, Align.MIN)     # centred in x, y; base at z = 0
CMIN = (Align.MIN, Align.MIN, Align.MIN)
SIN45 = math.sqrt(0.5)

# ---------------------------------------------------------------- design numbers
# Base and cover (DESIGN.md s.7). The cover holds the tube, the magnets and a back row of electronics that stands
# over 300 mm from both rings; the low-x end of the base is an open deck for the probe rail, outside the cover.
# The gas train stands on the bench in front of the base, its Pirani over 300 mm from the grounded ring.
D = 405.0                                                           # outer face of the cover's low-x wall
BASE = dict(l=960.0, w=571.0, t=3.0, z0=C.FOOT["h"], foot_in=20.0, foot_x=(20.0, 330.0, 640.0, 940.0),
            hole=4.5, m3=3.4, stud=6.5)
BASE_TOP = BASE["z0"] + BASE["t"]                                   # 13
RIM = dict(w=8.0, h=40.0, lip_in=4.0, lip_w=4.0, lip_h=8.0, tab=(16.0, 12.0, 5.0), hole=4.5,
           long_n=3, long_l=185.0, long_tabs=(30.0, 155.0), short_n=3, short_l=185.0, short_tabs=(40.0, 143.0),
           gland_x=(40.0, 85.0), gland_z=20.0, pilot=2.5, pilot_depth=8.0)
COVER = dict(x0=D, l=RIM["long_n"] * RIM["long_l"], w=2 * RIM["w"] + RIM["short_n"] * RIM["short_l"], h=250.0, t=3.0,
             z0=BASE_TOP + RIM["h"], screw=3.4)
COVER_IN = dict(x0=D + COVER["t"], x1=D + COVER["l"] - COVER["t"], y0=COVER["t"], y1=COVER["w"] - COVER["t"],
                z1=COVER["z0"] + COVER["h"] - COVER["t"])
KEEP_OUT = 300.0                                                    # safety.md M4, boards and HV from either magnet
KEEP_OUT_SWITCH = 350.0                                             # the D4NS switches, keys and dump-relay perfboard from either magnet

# Chamber (DESIGN.md s.2): the tube axis 120 above the base, 105 from the front edge
AXIS_Y, AXIS_Z = 105.0, BASE_TOP + 120.0                            # 105, 133
PLATE = dict(s=100.0, t=12.0, rod_sq=80.0, rod_hole=6.5, stem_hole=6.0, lug_hole=3.3, lug_depth=10.0, lug_z=27.0,
             mag_tap=3.3, mag_depth=8.0)
MAG_YZ = (12.0, 38.0)                                               # holder taps at y +-12, z +-38 off the axis
GPLATE = dict(t=25.0, guide_hole=4.9, port_d=C.NPT_KF["thread_d"], port_depth=20.0, radial_d=8.0, axial_d=5.0,
              port_off=14.0)
GASKET = dict(od=60.0, id=44.0, t=3.0)
X_GP = 529.0                                                        # grounded plate, outer (-x) face
X_GI = X_GP + GPLATE["t"]                                           # 554: its inner face
X_GLASS = X_GI + GASKET["t"]                                        # 557: the glass end, probe z = 0
X_HP = X_GLASS + C.GLASS["l"] + GASKET["t"]                         # 860: HV plate, inner face = cathode
X_HO = X_HP + PLATE["t"]                                            # 872: its outer face
TIE = dict(l=400.0, x0=X_GP - 28.5)                                 # nylon rods x 500.5..900.5

# Magnets and their printed holders (DESIGN.md s.3): a cup over the ring with two ears for the four screws
CUP = dict(cap=3.0, depth=51.0, id=51.6, od=57.6, ear=(90.5, 38.5), head_d=8.5, hole=4.5, seat=5.0, guide_hole=5.2)
CUP_L = CUP["cap"] + CUP["depth"]                                   # 54
CUP_HEAD_Z = CUP_L - CUP["seat"] - (CUP["head_d"] - CUP["hole"]) / 2 + (CUP["head_d"] - C.CSK_M4["head_d"]) / 2 - 0.05
SCREW_CAP = dict(d=8.4, l=10.0)                                     # printed plug over each cathode-cup screw head
CUP_FOOT = dict(l=40.0, w=60.0, flange=(40.0, 90.0, 6.0), hole=4.5, hole_y=38.0)
CUP_FOOT_TOP = AXIS_Z - CUP["ear"][0] / 2                           # 87.75: underside of the ears
CUP_FOOT_X = (X_GP - 49.0, X_HO + 10.0)                             # 480, 882: the feet's -x faces

# Probe (DESIGN.md s.4). z is the tip's distance from the glass end at the grounded plate (3 mm inside the plate's
# inner face, past the gasket): the same z as DESIGN.md s.1 and sw/host/mirror_host/field.py.
Z_MAX = 270.0
X_GUIDE = X_GI - C.GUIDE["l"]                                       # 444: the guide's outer end
X_UNION = X_GUIDE + C.UNION["over"] - C.UNION["l"]                  # 418
X_TIP = X_GLASS                                                     # tip end at z = 0
HANDLE = dict(l=45.0, w=30.0, h=30.0, pocket_w=8.0, pocket_x=10.0, pocket_l=20.0, coax_x=12.0, bore=3.4, tap=2.5)
X_HANDLE = X_TIP - C.TIP["l"] - C.ALUMINA["l"] + 15.0 - HANDLE["l"]  # 23: its back face at z = 0 (15 of alumina held)
RAIL = dict(x0=13.0, x1=205.5, x2=398.0, foot_w=70.0, foot_h=5.0, body_w=43.0, chan_w=31.0,
            floor=AXIS_Z - HANDLE["h"] / 2 - BASE_TOP, wall=10.0, post=10.0, post_h=20.0, bore=6.0, rib=12.0, win_top=75.0,
            hole=4.5, hole_x=20.0, hole_y=28.0, tick=0.8)
X_STOP = X_HANDLE + HANDLE["l"] + Z_MAX                              # 338: the handle's front face at z = Z_MAX
PROBE_SLOT = dict(w=10.0, top=138.0)                                # in the cover's low-x wall, open at the bottom
BELLOWS_SLOT = dict(w=30.0, top=150.0)                              # in the front wall at PORT_X, open at the bottom
SHUTTER = dict(t=3.0, z0=BASE_TOP + 5.0, screw=3.4, screw_z=BASE_TOP + RIM["gland_z"],
               probe=dict(w=30.0, top=160.0, notch=6.0, notch_z=130.0, dx=10.0),
               bellows=dict(w=50.0, top=155.0, notch=27.0, notch_z=119.5, dx=15.0))

# Cradles (PETG) and their silicone pads
CRADLE = dict(t=20.0, foot_w=90.0, foot_h=8.0, body_w=70.0, r=C.GLASS["od"] / 2 + 3.0, hole=4.5, hole_y=5.0)
CRADLE_X = (X_GLASS + 40.0, X_GLASS + 240.0)                        # 597, 797: the cradles' -x faces
PAD = dict(t=3.0, l=CRADLE["t"])

# Gas train (DESIGN.md s.2): adapter in the plate's front edge, 300 mm bellows out through the cover's front wall
# and down to the bench, then two crosses and the valve in a line along -y, each on a printed stand.
PORT_X = X_GP + GPLATE["t"] / 2                                     # 541.5
Y_KF = AXIS_Y - PLATE["s"] / 2 + C.NPT_KF["thread_l"] - 40.0        # 25: plate adapter's KF face
GAS_Z = 36.0                                                        # the bench-level train's axis
_BR = C.BELLOWS["bend_r"]


def _bellows_pts() -> list:
    """Centre line: out along -y, an r40 bend down, a short drop, an r40 bend back to -y, then straight to 300 long."""
    y1, zt, R = -60.0, AXIS_Z, _BR
    z2 = GAS_Z + R
    pts = [(PORT_X, Y_KF, zt), (PORT_X, y1, zt)]
    for k in range(1, 7):
        a = math.radians(15.0 * k)
        pts.append((PORT_X, y1 - R * math.sin(a), zt - R + R * math.cos(a)))
    pts.append((PORT_X, y1 - R, z2))
    for k in range(1, 7):
        a = math.radians(15.0 * k)
        pts.append((PORT_X, y1 - 2 * R + R * math.cos(a), z2 - R * math.sin(a)))
    run = (Y_KF - y1) + (zt - R - z2) + math.pi * R
    pts.append((PORT_X, y1 - 2 * R - (C.BELLOWS["l"] - run), GAS_Z))
    return pts


BELLOWS_PTS = _bellows_pts()
Y_CROSS1 = BELLOWS_PTS[-1][1] - C.CROSS["arm"]                      # -252.3: Pirani on +x, vent on -x
Y_CROSS2 = Y_CROSS1 - 2 * C.CROSS["arm"]                            # -332.3: blank on +x, gas inlet on -x
Y_VALVE = Y_CROSS2 - 2 * C.CROSS["arm"]                             # -412.3: right-angle valve, outlet -x
X_SIDE = PORT_X - C.CROSS["arm"]                                    # 501.5: -x KF faces of the crosses and valve
X_PLUS = PORT_X + C.CROSS["arm"]                                    # 581.5: +x KF faces
X_THREAD_END = X_SIDE - 40.0                                        # 461.5: end of the side adapters' threads
X_SOL = X_THREAD_END + C.NPT_KF["thread_l"] - C.SOLENOID["body_l"] / 2   # 459: solenoid body centre
X_NEEDLE = X_SOL - C.SOLENOID["body_l"] / 2 - C.NEEDLE["l"]       # 424.5
X_FLARE = X_THREAD_END + C.NPT_KF["thread_l"] - C.FLARE["l"]        # 441.5
STAND = dict(l=100.0, w=70.0, t=6.0, pad=(30.0, 40.0), valve_pad=(36.0, 36.0), hole=4.5, hole_in=8.0)

# Electronics: a back row inside the cover (DESIGN.md s.7)
STANDOFF = dict(d=8.0, h=10.0, hole=3.4)
EL_Z = BASE_TOP + STANDOFF["h"]                                     # 23: underside of the boards and module
BOARD_XY = (428.0, 421.0)                                           # glow-ctl board's -x, -y corner
PROBE_XY = (114.0, 320.0)                                           # probe-drv board, on the open deck
MODULE_XY = (556.0, 434.0)                                          # HV module, turned 90: 55 along x, 82 along y
MODULE_LW = (C.MODULE["w"], C.MODULE["l"])
PERF = dict(l=100.0, w=80.0, xy=(780.0, 466.0))
BALLAST = dict(l=150.0, w=100.0, t=6.0, xy=(623.0, 414.0), standoff=C.STANDOFF_NYLON["h"], hole=4.5, tap=2.5,
               hole_in=8.0, r=((40.0, 25.0), (110.0, 25.0), (110.0, 75.0), (40.0, 75.0)))
BALLAST_Z = BASE_TOP + BALLAST["standoff"]                          # 63: live, on nylon standoffs
EARTH_XY = (260.0, 360.0)

# Interlocks (safety.md rule 4: no reed switch near a magnet): two Omron D4NS safety switches on the base in the
# two back corners, each opened by its key on a bracket inside the cover's back wall
D4NS_XYS = ((442.0, 534.0), (903.0, 534.0))                         # back-left, back-right (clear of the perfboard)
D4NS_XY = D4NS_XYS[0]
KEY_BRACKET = dict(w=30.0, t=5.0, h=30.0, arm=37.0, arm_t=8.0, screw=3.4, screw_x=(5.0, 25.0), screw_z=21.0)
KEY_BRACKET_ATS = tuple((x + KEY_BRACKET["w"] / 2, COVER["w"] - COVER["t"], 101.0) for x, _ in D4NS_XYS)  # turned 180

# Outside the cover: control box (printed, BUILD.md s.1)
CTRL = dict(l=120.0, w=80.0, h=57.0, wall=2.4, boss_d=8.0, boss_in=6.0, pilot=2.5, lid_t=3.0, hole=C.PANEL_HOLE,
            devices=(("key", 20.0), ("estop", 62.0), ("lamp", 100.0)), gland_x=40.0, gland_z=33.0)
CTRL_XY = (D + RIM["gland_x"][0] - CTRL["gland_x"], -130.0)         # 405: its gland faces the rim's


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
    return [(x, y) for x in BASE["foot_x"] for y in (BASE["foot_in"], BASE["w"] - BASE["foot_in"])]


def rim_bars() -> list:
    """(spec name, placement, tab positions along the bar) for the twelve rim bars, all under the cover."""
    L, S, w = RIM["long_l"], RIM["short_l"], RIM["w"]
    out = []
    for k in range(RIM["long_n"]):
        x0 = D + k * L
        out.append(("rim_long_glands" if k == 0 else "rim_long", Pos(x0, 0, BASE_TOP), RIM["long_tabs"]))
        out.append(("rim_long", Pos(x0 + L, BASE["w"], BASE_TOP) * Rot(0, 0, 180), RIM["long_tabs"]))
    for k in range(RIM["short_n"]):
        y0 = w + k * S
        out.append(("rim_short_probe" if k == 0 else "rim_short", Pos(D, y0 + S, BASE_TOP) * Rot(0, 0, -90),
                    RIM["short_tabs"]))
        out.append(("rim_short", Pos(D + COVER["l"], y0, BASE_TOP) * Rot(0, 0, 90), RIM["short_tabs"]))
    return out


def shutter_screw_x(kind: str) -> list:
    """Pilot positions along the rim bar each shutter screws to (local x of rim_short_probe / rim_long_glands)."""
    d = SHUTTER[kind]
    if kind == "probe":
        return [RIM["w"] + RIM["short_l"] - (AXIS_Y + sy * d["dx"]) for sy in (1, -1)]
    return [PORT_X - D + sx * d["dx"] for sx in (-1, 1)]


def rail_hole_xy() -> list:
    out = []
    for x0, x1 in ((RAIL["x0"], RAIL["x1"]), (RAIL["x1"], RAIL["x2"])):
        out += [(x, AXIS_Y + sy * RAIL["hole_y"]) for x in (x0 + RAIL["hole_x"], x1 - RAIL["hole_x"]) for sy in (-1, 1)]
    return out


def rim_tab_xy() -> list:
    out = []
    for _, loc, tabs in rim_bars():
        for tx in tabs:
            v = (loc * Pos(tx, RIM["w"] + RIM["tab"][1] / 2, 0)).position
            out.append((round(v.X, 3), round(v.Y, 3)))
    return out


def standoff_xy() -> list:
    """Centres of the printed M3 standoffs under the two boards, the perfboard and the module."""
    out = []
    for (x0, y0), (l, w), inset in ((BOARD_XY, (C.BOARD["l"], C.BOARD["w"]), 4.0),
                                    (PROBE_XY, (C.PROBE_BOARD["l"], C.PROBE_BOARD["w"]), 4.0),
                                    (PERF["xy"], (PERF["l"], PERF["w"]), 3.0),
                                    (MODULE_XY, MODULE_LW, 6.0)):
        out += [(x0 + inset, y0 + inset), (x0 + l - inset, y0 + inset),
                (x0 + inset, y0 + w - inset), (x0 + l - inset, y0 + w - inset)]
    return out


def ballast_standoff_xy() -> list:
    b = BALLAST
    x0, y0, i = b["xy"][0], b["xy"][1], b["hole_in"]
    return [(x0 + i, y0 + i), (x0 + b["l"] - i, y0 + i), (x0 + i, y0 + b["w"] - i), (x0 + b["l"] - i, y0 + b["w"] - i)]


def base_holes() -> list:
    """(x, y, d) of every hole in the base plate."""
    h, m3 = BASE["hole"], BASE["m3"]
    out = [(x, y, h) for x, y in rim_tab_xy()]
    for x in CRADLE_X:
        out += [(x + CRADLE["t"] / 2, AXIS_Y - CRADLE["foot_w"] / 2 + CRADLE["hole_y"], h),
                (x + CRADLE["t"] / 2, AXIS_Y + CRADLE["foot_w"] / 2 - CRADLE["hole_y"], h)]
    for x in CUP_FOOT_X:
        out += [(x + CUP_FOOT["flange"][0] / 2, AXIS_Y + sy * CUP_FOOT["hole_y"], h) for sy in (-1, 1)]
    out += [(x, y, h) for x, y in rail_hole_xy()]
    out += [(x, y, m3) for x, y in standoff_xy()]
    out += [(x, y, h) for x, y in ballast_standoff_xy()]
    for dx, dy in D4NS_XYS:
        out += [(dx, dy - 8.0, h), (dx, dy + 8.0, h)]
    out.append((EARTH_XY[0], EARTH_XY[1], BASE["stud"]))
    return out


def base_plate() -> Part:
    p = Box(BASE["l"], BASE["w"], BASE["t"], align=CMIN)
    for x, y, d in base_holes():
        p -= Pos(x, y, 0) * cyl(d / 2, BASE["t"])
    return p


def cover_screws() -> list:
    """(x, z) of the M3 holes in the cover's back wall: two for each D4NS key bracket (turned 180)."""
    out = []
    for kx, _, kz in KEY_BRACKET_ATS:
        out += [(kx - sx, kz + KEY_BRACKET["screw_z"]) for sx in KEY_BRACKET["screw_x"]]
    return out


def cover() -> Part:
    """Polycarbonate open-bottom box, in its own frame (bottom edge on z = 0, low-x wall on x = 0, front wall on y = 0)."""
    c = COVER
    p = Box(c["l"], c["w"], c["h"], align=CMIN)
    p -= Pos(c["t"], c["t"], 0) * Box(c["l"] - 2 * c["t"], c["w"] - 2 * c["t"], c["h"] - c["t"], align=CMIN)
    # both slots are open at the bottom, so the cover lifts straight off the alumina and the bellows
    p -= Pos(0, AXIS_Y, 0) * Box(c["t"], PROBE_SLOT["w"], PROBE_SLOT["top"] - c["z0"], align=(Align.MIN, Align.CENTER, Align.MIN))
    p -= Pos(PORT_X - D, 0, 0) * Box(BELLOWS_SLOT["w"], c["t"], BELLOWS_SLOT["top"] - c["z0"],
                                     align=(Align.CENTER, Align.MIN, Align.MIN))
    for x, z in cover_screws():
        p -= _hole_y(x - D, z - c["z0"], c["screw"], c["w"] - c["t"], c["t"])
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
    """Front-left bar: two PG9 glands and the two pilots for the bellows shutter."""
    p = _rim_bar(RIM["long_l"], RIM["long_tabs"])
    for gx in RIM["gland_x"]:
        p -= _hole_y(gx, RIM["gland_z"], C.GLAND_PG9["hole"], 0.0, RIM["w"], tear=True)
    for x in shutter_screw_x("bellows"):
        p -= _hole_y(x, RIM["gland_z"], RIM["pilot"], 0.0, RIM["pilot_depth"])
    return p


def rim_short() -> Part:
    return _rim_bar(RIM["short_l"], RIM["short_tabs"])


def rim_short_probe() -> Part:
    """Front low-x bar: the two pilots for the probe shutter."""
    p = _rim_bar(RIM["short_l"], RIM["short_tabs"])
    for x in shutter_screw_x("probe"):
        p -= _hole_y(x, RIM["gland_z"], RIM["pilot"], 0.0, RIM["pilot_depth"])
    return p


def _shutter(kind: str) -> Part:
    """Printed flat: x across the slot, y up in use (from SHUTTER z0), z the thickness. The notch is open at the top,
    so the shutter drops over the alumina or the bellows; two M3 into the rim bar below the cover."""
    s, d = SHUTTER, SHUTTER[kind]
    w, h = d["w"], d["top"] - s["z0"]
    p = Box(w, h, s["t"], align=CMIN)
    p -= Pos(w / 2, d["notch_z"] - s["z0"], 0) * Box(d["notch"], h, s["t"], align=(Align.CENTER, Align.MIN, Align.MIN))
    for sx in (-1, 1):
        p -= Pos(w / 2 + sx * d["dx"], s["screw_z"] - s["z0"], 0) * cyl(s["screw"] / 2, s["t"])
    return p


def probe_shutter() -> Part:
    return _shutter("probe")


def bellows_shutter() -> Part:
    return _shutter("bellows")


# ---------------------------------------------------------------- chamber
def _plate(t: float, outer: float, lug_side: int = -1) -> Part:
    """End plate, thickness along x from 0, centred on the tube axis in y and z: rod holes, the four M4 holder taps
    (y +-12, z +-38) in the outer face (outer: 0 or t), and the lug tap in the front (-1) or back (+1) edge."""
    pl = PLATE
    s, a = pl["s"], pl["rod_sq"] / 2
    my, mz = MAG_YZ
    p = Box(t, s, s, align=(Align.MIN, Align.CENTER, Align.CENTER))
    for sy in (-1, 1):
        for sz in (-1, 1):
            p -= _hole_x(sy * a, sz * a, pl["rod_hole"], 0, t)
            p -= _hole_x(sy * my, sz * mz, pl["mag_tap"], 0.0 if outer == 0 else t - pl["mag_depth"], pl["mag_depth"])
    y0 = -s / 2 if lug_side < 0 else s / 2 - pl["lug_depth"]
    return p - _hole_y(t / 2, pl["lug_z"], pl["lug_hole"], y0, pl["lug_depth"])


def ground_plate() -> Part:
    """Outer face at x = 0. The gas port enters the front edge and turns into the tube inside the gasket bore."""
    g = GPLATE
    t, e = g["t"], PLATE["s"] / 2
    p = _plate(t, 0)
    p -= _hole_x(0, 0, g["guide_hole"], 0, t)
    p -= _hole_y(t / 2, 0, g["port_d"], -e, g["port_depth"])
    p -= _hole_y(t / 2, 0, g["radial_d"], -e + g["port_depth"], e - g["port_depth"] - g["port_off"])
    return p - _hole_x(-g["port_off"], 0, g["axial_d"], t / 2, t / 2)


def cathode_plate() -> Part:
    """Inner face (the cathode) at x = 0; the lug in the back edge, toward the HV row."""
    return _plate(PLATE["t"], PLATE["t"], 1) - _hole_x(0, 0, PLATE["stem_hole"], 0, PLATE["t"])


# ---------------------------------------------------------------- magnet holders, their feet, and the probe
def mag_screw_ab() -> list:
    """Holder screw positions in the cup's own frame (a: across, bench z; b: bench y)."""
    return [(sa * MAG_YZ[1], sb * MAG_YZ[0]) for sa in (-1, 1) for sb in (-1, 1)]


def _magnet_cup(hole: float) -> Part:
    """Cup over one ring magnet, printed cap down: open face (z = CUP_L) on the plate. Two ears, top and bottom in
    use, carry the four screws, each in a counterbore with a 45-degree seat."""
    c = CUP
    h, r1, r2 = CUP_L, c["head_d"] / 2, c["hole"] / 2
    p = cyl(c["od"] / 2, h) + Box(c["ear"][0], c["ear"][1], h, align=CB)
    z1 = h - c["seat"]                                               # the cone's top; a 45-degree seat under it
    for a, b in mag_screw_ab():
        at = Pos(a, b, 0)
        p -= at * cyl(r1, z1 - (r1 - r2))
        p -= at * Pos(0, 0, z1 - (r1 - r2)) * Cone(r1, r2, r1 - r2, align=CB)
        p -= at * cyl(r2, h)
    p -= cyl(c["id"] / 2, c["depth"], c["cap"])
    return p - cyl(hole / 2, c["cap"]) if hole else p


def magnet_cup_ground() -> Part:
    return _magnet_cup(CUP["guide_hole"])


def magnet_cup_cathode() -> Part:
    return _magnet_cup(0.0)


def screw_cap() -> Part:
    """Plug pressed into the counterbore over each cathode-cup screw head."""
    return cyl(SCREW_CAP["d"] / 2, SCREW_CAP["l"])


def cup_foot() -> Part:
    """Foot under a holder's ears, as used: a flange on the base with two M4, the body up to the ears."""
    f = CUP_FOOT
    fl, fw, ft = f["flange"]
    p = Box(fl, fw, ft, align=(Align.MIN, Align.CENTER, Align.MIN))
    p += Box(f["l"], f["w"], CUP_FOOT_TOP - BASE_TOP, align=(Align.MIN, Align.CENTER, Align.MIN))
    for sy in (-1, 1):
        p -= Pos(fl / 2, sy * f["hole_y"], 0) * cyl(f["hole"] / 2, ft)
    return p


def _rail(L: float, x0: float) -> Part:
    """Half of the probe rail on the base, centred in y; x0 is its bench x (for the scale)."""
    r = RAIL
    h = r["floor"] + r["wall"]
    p = Box(L, r["foot_w"], r["foot_h"], align=(Align.MIN, Align.CENTER, Align.MIN))
    p += Box(L, r["body_w"], h, align=(Align.MIN, Align.CENTER, Align.MIN))
    p -= Pos(0, 0, r["floor"]) * Box(L, r["chan_w"], r["wall"], align=(Align.MIN, Align.CENTER, Align.MIN))
    n = 3
    w = (L - (n + 1) * r["rib"]) / n
    for k in range(n):                                               # windows with 45-degree roofs
        xc = r["rib"] + w / 2 + k * (w + r["rib"])
        p -= Pos(xc, 0, r["foot_h"]) * Box(w, r["body_w"], r["win_top"] - r["foot_h"], align=CB)
        p -= Pos(xc, 0, r["win_top"]) * Rot(0, 45, 0) * Box(w * SIN45, r["body_w"], w * SIN45)
    for x in (r["hole_x"], L - r["hole_x"]):
        for sy in (-1, 1):
            p -= Pos(x, sy * r["hole_y"], 0) * cyl(r["hole"] / 2, r["foot_h"])
    yw = (r["body_w"] + r["chan_w"]) / 4                             # scale: a groove every 10 of z, full width at 50
    ww = (r["body_w"] - r["chan_w"]) / 2
    for z in range(0, int(Z_MAX) + 1, 10):
        x = X_HANDLE + z - x0
        if r["tick"] < x < L - r["tick"]:
            f = 1.0 if z % 50 == 0 else 0.5
            p -= Pos(x, -yw - ww / 2 * (1 - f), h) * Box(r["tick"], ww * f, 1.0)
    return p


def probe_rail_out() -> Part:
    """Outer half: the block at its low-x end stops the handle at the parked position."""
    r = RAIL
    p = _rail(r["x1"] - r["x0"], r["x0"])
    return p + Pos(0, 0, r["floor"]) * Box(r["post"], r["chan_w"], r["wall"], align=(Align.MIN, Align.CENTER, Align.MIN))


def probe_rail_in() -> Part:
    """Inner half: a fixed block in the channel stops the handle's front face at z = Z_MAX; the post at the high-x
    end only steadies the alumina (6 mm bore, clear of it, so the handle and the guide tube set the line)."""
    r = RAIL
    L = r["x2"] - r["x1"]
    p = _rail(L, r["x1"])
    xs = X_STOP - r["x1"]
    p += Pos(xs, 0, r["floor"]) * Box(L - r["post"] - xs, r["chan_w"], r["wall"], align=(Align.MIN, Align.CENTER, Align.MIN))
    p += Pos(L - r["post"], 0, r["floor"]) * Box(r["post"], r["body_w"], r["post_h"], align=(Align.MIN, Align.CENTER, Align.MIN))
    return p - _hole_x(0, AXIS_Z - BASE_TOP, r["bore"], L - r["post"], r["post"])


def probe_handle() -> Part:
    """Axis along x at z = h/2, back face at x = 0: the pin pocket, open at the top, takes the coax from above and
    sits 10 mm in from the back face; then the alumina bore."""
    h = HANDLE
    l, zc, x1 = h["l"], h["h"] / 2, h["pocket_x"] + h["pocket_l"]
    p = Box(l, h["w"], h["h"], align=(Align.MIN, Align.CENTER, Align.MIN))
    p -= Pos(h["pocket_x"], 0, zc - h["pocket_w"] / 2) * Box(h["pocket_l"], h["pocket_w"], h["h"],
                                                             align=(Align.MIN, Align.CENTER, Align.MIN))
    p -= _hole_x(0, zc, h["bore"], x1, l - x1)
    return p - Pos((x1 + l) / 2, 0, zc) * cyl(h["tap"] / 2, zc)


def gasket() -> Part:
    return tube(GASKET["od"], GASKET["id"], GASKET["t"])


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


# ---------------------------------------------------------------- gas train stands (on the bench)
def _stand(pad, top: float) -> Part:
    """Plate on the bench with four holes (screws or a strap), and a pad up to the part's underside."""
    s = STAND
    p = Box(s["l"], s["w"], s["t"], align=CB) + Box(pad[0], pad[1], top, align=CB)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * (s["l"] / 2 - s["hole_in"]), sy * (s["w"] / 2 - s["hole_in"]), 0) * cyl(s["hole"] / 2, s["t"])
    return p


def cross_stand() -> Part:
    return _stand(STAND["pad"], GAS_Z - C.KF16["tube_od"] / 2)


def valve_stand() -> Part:
    return _stand(STAND["valve_pad"], GAS_Z - C.VALVE["body"] / 2)


# ---------------------------------------------------------------- HV and electronics
def ballast_plate() -> Part:
    b = BALLAST
    p = Box(b["l"], b["w"], b["t"], align=CMIN)
    i = b["hole_in"]
    for x in (i, b["l"] - i):
        for y in (i, b["w"] - i):
            p -= Pos(x, y, 0) * cyl(b["hole"] / 2, b["t"])
    r = C.BALLAST_R
    for cx, cy in b["r"]:
        for sx in (-1, 1):
            for sy in (-1, 1):
                p -= Pos(cx + sx * (r["flange_l"] / 2 - 3), cy + sy * (r["flange_w"] / 2 - 4), 0) * cyl(b["tap"] / 2, b["t"])
    return p


def standoff_m3() -> Part:
    s = STANDOFF
    return tube(s["d"], s["hole"], s["h"])


# ---------------------------------------------------------------- interlock brackets (printed as used, arm on the bed)
def key_bracket() -> Part:
    """Holds the D4NS key under the arm: plate on the inside of the cover's back wall (turned 180), arm into the box."""
    k = KEY_BRACKET
    p = Box(k["w"], k["t"], k["h"], align=CMIN)
    p += Pos(0, k["t"], 0) * Box(k["w"], k["arm"], k["arm_t"], align=CMIN)
    for x in k["screw_x"]:
        p -= _hole_y(x, k["screw_z"], k["screw"], 0, k["t"])
    return p


# ---------------------------------------------------------------- control box (outside the cover)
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


# ---------------------------------------------------------------- where each custom part goes (one Location per copy)
def cup_location(end: str) -> Location:
    if end == "ground":
        return Pos(X_GP - CUP_L, AXIS_Y, AXIS_Z) * Rot(0, 90, 0)
    return Pos(X_HO + CUP_L, AXIS_Y, AXIS_Z) * Rot(0, -90, 0)


def place(z: float = 0.0) -> dict:
    """z: the probe position, 0 (parked) to Z_MAX."""
    out = {"base_plate": [Pos(0, 0, BASE["z0"])], "cover": [Pos(D, 0, COVER["z0"])]}
    for name, loc, _ in rim_bars():
        out.setdefault(name, []).append(loc)
    sp, sb = SHUTTER["probe"], SHUTTER["bellows"]
    out["probe_shutter"] = [Pos(D, AXIS_Y + sp["w"] / 2, SHUTTER["z0"]) * Rot(0, 0, -90) * Rot(90, 0, 0)]
    out["bellows_shutter"] = [Pos(PORT_X - sb["w"] / 2, 0, SHUTTER["z0"]) * Rot(90, 0, 0)]
    out["ground_plate"] = [Pos(X_GP, AXIS_Y, AXIS_Z)]
    out["cathode_plate"] = [Pos(X_HP, AXIS_Y, AXIS_Z)]
    out["gasket"] = [Pos(X_GI, AXIS_Y, AXIS_Z) * Rot(0, 90, 0),
                     Pos(X_HP - GASKET["t"], AXIS_Y, AXIS_Z) * Rot(0, 90, 0)]
    out["magnet_cup_ground"] = [cup_location("ground")]
    out["magnet_cup_cathode"] = [cup_location("cathode")]
    out["screw_cap"] = [cup_location("cathode") * Pos(a, b, 0) for a, b in mag_screw_ab()]
    out["cup_foot"] = [Pos(x, AXIS_Y, BASE_TOP) for x in CUP_FOOT_X]
    out["probe_rail_out"] = [Pos(RAIL["x0"], AXIS_Y, BASE_TOP)]
    out["probe_rail_in"] = [Pos(RAIL["x1"], AXIS_Y, BASE_TOP)]
    out["probe_handle"] = [Pos(X_HANDLE + z, AXIS_Y, BASE_TOP + RAIL["floor"])]
    out["cradle"] = [Pos(x, AXIS_Y - CRADLE["foot_w"] / 2, BASE_TOP) for x in CRADLE_X]
    out["pad"] = [Pos(x, AXIS_Y, AXIS_Z) for x in CRADLE_X]
    out["cross_stand"] = [Pos(PORT_X, y, 0) for y in (Y_CROSS1, Y_CROSS2)]
    out["valve_stand"] = [Pos(PORT_X, Y_VALVE, 0)]
    out["ballast_plate"] = [Pos(BALLAST["xy"][0], BALLAST["xy"][1], BALLAST_Z)]
    out["standoff_m3"] = [Pos(x, y, BASE_TOP) for x, y in standoff_xy()]
    out["key_bracket"] = [Pos(*at) * Rot(0, 0, 180) for at in KEY_BRACKET_ATS]
    out["ctrl_box"] = [Pos(CTRL_XY[0], CTRL_XY[1], 0)]
    out["ctrl_lid"] = [Pos(CTRL_XY[0], CTRL_XY[1], CTRL["h"])]
    return out


_RIM_DIMS = {"w": RIM["w"], "h": RIM["h"], "lip": f"{RIM['lip_w']:g} x {RIM['lip_h']:g}"}
_PLATE_DIMS = {"s": PLATE["s"], "rods": f"4 x {PLATE['rod_hole']:g} on {PLATE['rod_sq']:g} sq",
               "magnet holder": f"4 x M4 x {PLATE['mag_depth']:g} at y +-{MAG_YZ[0]:g}, z +-{MAG_YZ[1]:g}"}
_CUP_DIMS = {"id": CUP["id"], "od": CUP["od"], "depth": CUP["depth"], "cap": CUP["cap"],
             "ears": f"{CUP['ear'][0]:g} x {CUP['ear'][1]:g}", "screws": f"4 x M4 at {MAG_YZ[1]:g}, {MAG_YZ[0]:g}"}

PARTS: list[Spec] = [
    Spec("base_plate", "Base plate", "Aluminium 5052 or 6061, 3 mm", 1, base_plate,
         {"l": BASE["l"], "w": BASE["w"], "t": BASE["t"], "holes": len(base_holes()), "M4 clear": BASE["hole"],
          "M3 clear": BASE["m3"], "stud": BASE["stud"]},
         "Earthed: the earth stud beside the probe board. Eight rubber feet (10 high) underneath. The low-x "
         f"{D:g} mm is an open deck for the probe rail and the probe board. "
         "Hole positions from custom.base_holes(); drill to the 1:1 print of the top view."),
    Spec("cover", "Cover", "Polycarbonate, 3 mm", 1, cover,
         {"l": COVER["l"], "w": COVER["w"], "h": COVER["h"], "t": COVER["t"], "M3 clear": COVER["screw"]},
         "Open-bottom box, five panels solvent-bonded or angle-joined. Lifts straight up off the rim. "
         f"Low-x wall: a {PROBE_SLOT['w']:g} mm slot for the alumina; front wall: a {BELLOWS_SLOT['w']:g} mm slot for "
         "the bellows; both open at the bottom and closed below the part by a printed shutter. Four M3 holes in the "
         "back wall: the two D4NS key brackets."),
    Spec("rim_long", "Cover rim, long bar", "PETG", 2 * RIM["long_n"] - 1, rim_long,
         {"l": RIM["long_l"], **_RIM_DIMS, "tab pitch": RIM["long_tabs"][1] - RIM["long_tabs"][0]},
         "Front and back edges of the cover. The lip on top locates the cover's walls (1 mm clear). "
         "Two M4 x 10 through the tabs into the base.", printed=True),
    Spec("rim_long_glands", "Cover rim, long bar with glands", "PETG", 1, rim_long_glands,
         {"l": RIM["long_l"], "gland hole": C.GLAND_PG9["hole"], "gland x": "40, 85", "gland z": RIM["gland_z"],
          "pilots": "2 x 2.5 at 121.5, 151.5"},
         "Front-left bar: two PG9 glands (the loop cable and the 24 V lead) and two M3 pilots for the bellows "
         "shutter. Teardrop holes print without support.", printed=True),
    Spec("rim_short", "Cover rim, short bar", "PETG", 2 * RIM["short_n"] - 1, rim_short,
         {"l": RIM["short_l"], **_RIM_DIMS, "tabs": "40, 143"},
         "Low-x and high-x edges between the long bars.", printed=True),
    Spec("rim_short_probe", "Cover rim, short bar with shutter pilots", "PETG", 1, rim_short_probe,
         {"l": RIM["short_l"], **_RIM_DIMS, "pilots": "2 x 2.5 at 78, 98"},
         "Front low-x bar, under the probe slot: two M3 pilots for the probe shutter.", printed=True),
    Spec("probe_shutter", "Probe slot shutter", "PETG", 1, probe_shutter,
         {"w": SHUTTER["probe"]["w"], "h": SHUTTER["probe"]["top"] - SHUTTER["z0"], "t": SHUTTER["t"],
          "notch": SHUTTER["probe"]["notch"]},
         "Outside the low-x wall over the probe slot; drops over the alumina (notch open at the top) and takes "
         "two M3 x 12 into the rim bar.", printed=True),
    Spec("bellows_shutter", "Bellows slot shutter", "PETG", 1, bellows_shutter,
         {"w": SHUTTER["bellows"]["w"], "h": SHUTTER["bellows"]["top"] - SHUTTER["z0"], "t": SHUTTER["t"],
          "notch": SHUTTER["bellows"]["notch"]},
         "Outside the front wall over the bellows slot; drops over the bellows and takes two M3 x 12 into the "
         "rim bar.", printed=True),
    Spec("ground_plate", "Grounded end plate", "Aluminium 6061, 25 mm", 1, ground_plate,
         {**_PLATE_DIMS, "t": GPLATE["t"],
          "port": f"1/4 NPT x {GPLATE['port_depth']:g} in the front edge, then {GPLATE['radial_d']:g}",
          "axial port": f"{GPLATE['axial_d']:g}, {GPLATE['port_off']:g} off axis",
          "centre": f"{GPLATE['guide_hole']:g} for the 3/16 guide", "lug": f"M4 x {PLATE['lug_depth']:g} in the front edge"},
         "The anode, earthed. The gas port enters the front edge at mid-thickness and turns into the tube 14 mm off "
         "the axis, inside the gasket bore (44 ID). The probe guide tube is epoxied in the centre hole, flush with the "
         "inner face. Holder taps blind, 8 deep, at y +-12, z +-38 in the outer face."),
    Spec("cathode_plate", "HV end plate (cathode)", "Aluminium 6061, 12 mm", 1, cathode_plate,
         {**_PLATE_DIMS, "t": PLATE["t"], "centre": "M6 tapped", "lug": f"M4 x {PLATE['lug_depth']:g} in the back edge"},
         "glow-paschen's HV plate reworked: four M4 taps, blind 8 deep, at y +-12, z +-38 in the outer face, and the "
         "lug tap moved to the back edge. At -2 kV in use. The centre hole is closed by an M6 A2 grub screw, flush "
         "inside, sealed with vacuum epoxy."),
    Spec("magnet_cup_ground", "Magnet holder, grounded end", "PETG", 1, magnet_cup_ground,
         {**_CUP_DIMS, "guide hole": CUP["guide_hole"]},
         "Holds the ring against the grounded plate, over the guide tube. Four brass M4 x 12 countersunk screws in "
         "the ears, driven with a non-magnetic driver. Prints cap down, no support.", printed=True),
    Spec("magnet_cup_cathode", "Magnet holder, cathode end", "PETG", 1, magnet_cup_cathode,
         _CUP_DIMS,
         "100 % infill, at least 3 walls. As the grounded one with a closed cap: the ring behind it is at -2 kV, "
         "with 3 mm of plastic over it; the screw heads sit 47 mm down their bores under printed caps.", printed=True),
    Spec("screw_cap", "Cathode holder screw cap", "PETG", 4, screw_cap,
         {"d": SCREW_CAP["d"], "l": SCREW_CAP["l"]},
         "100 % infill. Pressed (or glued) into the counterbore over each cathode-holder screw head.", printed=True),
    Spec("cup_foot", "Magnet holder foot", "PETG", 2, cup_foot,
         {"body": f"{CUP_FOOT['l']:g} x {CUP_FOOT['w']:g} x {CUP_FOOT_TOP - BASE_TOP:g}",
          "flange": "40 x 90 x 6", "holes": f"2 x {CUP_FOOT['hole']:g} at y +-{CUP_FOOT['hole_y']:g}"},
         "Under each holder's lower ear, M4 x 12 up through the base, nut on the flange. The cathode foot is the "
         "insulator between the -2 kV holder screws and the base: 100 % infill, over 30 mm of plastic.", printed=True),
    Spec("probe_rail_out", "Probe rail, outer half", "PETG", 1, probe_rail_out,
         {"l": RAIL["x1"] - RAIL["x0"], "floor h": RAIL["floor"], "channel": RAIL["chan_w"], "foot": RAIL["foot_w"]},
         "On the open deck. The block at the low-x end stops the handle at z = 0 (parked). A groove every 10 mm of z, "
         "longer every 50, read at the handle's back face. Prints foot down.", printed=True),
    Spec("probe_rail_in", "Probe rail, inner half", "PETG", 1, probe_rail_in,
         {"l": RAIL["x2"] - RAIL["x1"], "floor h": RAIL["floor"], "channel": RAIL["chan_w"], "post bore": RAIL["bore"]},
         "Also on the deck, outside the cover. A solid block in the channel, printed with the rail, stops the handle's "
         "front face at z = 270 (tip 33 mm from the cathode plate). The post at the high-x end has a 6 mm clearance "
         "bore and only keeps the alumina from bowing.", printed=True),
    Spec("probe_handle", "Probe handle", "PETG", 1, probe_handle,
         {"l": HANDLE["l"], "w": HANDLE["w"], "h": HANDLE["h"], "alumina bore": HANDLE["bore"],
          "pocket": f"{HANDLE['pocket_l']:g} x {HANDLE['pocket_w']:g}, {HANDLE['pocket_x']:g} in"},
         "Slides in the rail, always outside the cover. The alumina is epoxied 15 mm in (the 2.5 mm side hole is the "
         "epoxy fill hole), so it cannot slip; the coax drops into the pocket from the top and its crimped ferrule-pin "
         "joint is potted there, 10 mm in from every face.",
         printed=True),
    Spec("gasket", "Tube gasket", "Silicone sheet, 3 mm", 2, gasket,
         {"od": GASKET["od"], "id": GASKET["id"], "t": GASKET["t"]},
         "ID 44 so the gas port at 14 off axis opens into the tube."),
    Spec("cradle", "Tube cradle", "PETG", 2, cradle,
         {"t": CRADLE["t"], "foot": f"{CRADLE['foot_w']:g} x {CRADLE['foot_h']:g}", "seat r": CRADLE["r"],
          "axis h": AXIS_Z - BASE_TOP},
         "Prints upright as used. A 3 mm silicone pad lines the seat; glass touches nothing else.", printed=True),
    Spec("pad", "Cradle pad", "Silicone sheet, 3 mm", 2, pad, {"l": PAD["l"], "r in": C.GLASS["od"] / 2, "t": PAD["t"]},
         "A 20 x 85 strip of the gasket sheet bent into the seat."),
    Spec("cross_stand", "KF16 cross stand", "PETG", 2, cross_stand,
         {"plate": f"{STAND['l']:g} x {STAND['w']:g} x {STAND['t']:g}", "pad": "30 x 40",
          "pad top": GAS_Z - C.KF16["tube_od"] / 2},
         "On the bench in front of the base, under each cross; the cross's tube sits on the pad. Strap or screw "
         "through the four holes.", printed=True),
    Spec("valve_stand", "KF16 valve stand", "PETG", 1, valve_stand,
         {"plate": f"{STAND['l']:g} x {STAND['w']:g} x {STAND['t']:g}", "pad": "36 x 36",
          "pad top": GAS_Z - C.VALVE["body"] / 2},
         "On the bench under the right-angle valve.", printed=True),
    Spec("ballast_plate", "Ballast heatsink plate", "Aluminium 6061, 6 mm", 1, ballast_plate,
         {"l": BALLAST["l"], "w": BALLAST["w"], "t": BALLAST["t"], "standoffs": f"M4 x {BALLAST['standoff']:g} nylon",
          "resistor taps": "16 x M3"},
         "Four 51 k 10 W resistors in series. Counts as live (as in glow-paschen): on 50 mm nylon standoffs, "
         "over 50 mm from earthed metal and from the cover."),
    Spec("standoff_m3", "Board standoff", "PETG", 16, standoff_m3,
         {"d": STANDOFF["d"], "h": STANDOFF["h"], "hole": STANDOFF["hole"]},
         "Under the glow-ctl and probe boards, the dump/bleeder perfboard and the HV module. M3 x 16 through.", printed=True),
    Spec("key_bracket", "D4NS key bracket", "PETG", len(D4NS_XYS), key_bracket,
         {"w": KEY_BRACKET["w"], "arm": KEY_BRACKET["arm"], "h": KEY_BRACKET["h"]},
         "On the inside of the cover's back wall (2 x M3), turned so the arm points to the front. The key, screwed "
         "under the arm, drops into the switch on the base as the cover goes on. One over each switch. Prints arm down.",
         printed=True),
    Spec("ctrl_box", "Control box", "PETG", 1, ctrl_box,
         {"l": CTRL["l"], "w": CTRL["w"], "h": CTRL["h"], "wall": CTRL["wall"], "gland": C.GLAND_PG7["hole"]},
         "Outside the cover, on the bench. One PG7 gland for the loop cable.", printed=True),
    Spec("ctrl_lid", "Control box lid", "PETG", 1, ctrl_lid,
         {"t": CTRL["lid_t"], "panel holes": f"3 x {CTRL['hole']:g}", "pitch": "42, 38"},
         "Key switch, E-stop and ARMED lamp, 22 mm panel devices. 4 x M3 x 10 into the bosses.", printed=True),
]


def spec(name: str) -> Spec:
    return next(p for p in PARTS if p.name == name)

