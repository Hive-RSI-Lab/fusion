"""Custom (made) parts. Each builder returns a Part in its own frame.

Printed parts are built the way they lie on the printer bed (base on z = 0),
so mech.printable can check them as built; assembly.py turns and places them.
Every part is registered in PARTS with its material, quantity and the key
dimensions that go on its drawing (drawing.py). Dimensions in mm. The numbers
here are the design (DESIGN.md s.6); change them here.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import Align, Box, Part, Pos, Rot

from . import catalog as C
from .bought import cyl, tube

CB = (Align.CENTER, Align.CENTER, Align.MIN)     # centred in x, y; base at z = 0
CMIN = (Align.MIN, Align.MIN, Align.MIN)

# ---------------------------------------------------------------- design numbers
# Coils (DESIGN.md s.1; the pitch includes the co-wound insulation on INS).
COILS = {
    "ni": dict(pitch=0.135, r_out=21.75, h=C.TAPE["w"], gap=4.4),
    "ins": dict(pitch=0.199, r_out=24.95, h=6.35, gap=6.8),
}
FORMER = dict(r_flange=28.0, t=2.0, r_bore=10.0, r_hub=C.COIL["r_in"], screw_r=12.5, pilot_d=1.8,
              clear_d=2.4, start_slot=(5.0, 1.0), finish_w=5.0, finish_r=20.0, tap_w=2.0, tap_r=18.0,
              heater_chord=17.0, heater_r=20.5)
CLAMP = dict(r_in=COILS["ni"]["r_out"], wall=4.0, h=4.0, split=10.0, tab_x=(-34.0, -20.0), tab_y=(10.0, 16.0),
             screw_x=-31.0, hole_d=2.2)
HEATER_OFF = dict(dr=C.HEATER["d"] / 2, dz=0.55)   # heater axis: r_out + d/2 out, 0.55 above the mid-plane

BOX = dict(l=300.0, w=250.0, h=250.0, wall=50.0, feet_h=20.0)   # XPS box outside, open top
POCKET = dict(d=30.0, depth=25.0)                               # Hall pocket, cut up into the floor from below
LID = dict(l=340.0, w=290.0, t=50.0, spacer=3.0)
LOCATOR = dict(l=196.0, w=146.0, t=2.0, hole=2 * FORMER["r_flange"] + 0.4, win=(50.0, 34.0))
HALL_PLUG = dict(d=POCKET["d"] - 0.4, h=POCKET["depth"], recess=(4.1, 3.3), groove=(3.4, 1.2))
FOOT = dict(l=40.0, w=40.0, h=BOX["feet_h"])
SPACER = dict(l=20.0, w=20.0, h=LID["spacer"])
REED_SADDLE = dict(w=30.0, t=2.0, leg=20.0, shelf=16.0, shelf_t=3.0, x=-80.0)
LEAD_SADDLE = dict(w=60.0, t=2.0, leg=20.0, block_h=11.0, groove_w=C.LEAD["od"] + 0.2, groove_y=12.0,
                   screw_y=24.0, pilot_d=2.5, cap_t=4.0)
LID_NOTCH = dict(x0=60.0, x1=LID["l"] / 2, w=70.0, depth=20.0)
MAGNET_POCKET = dict(l=C.MAGNET["l"] + 1.0, w=C.MAGNET["w"] + 1.0, depth=C.MAGNET["h"] + 0.5)

ENCL = dict(l=150.0, w=120.0, h=50.0, wall=2.4, board=(C.BOARD["l"], C.BOARD["w"]), board_x=12.0,
            hole_in=C.BOARD["hole_in"], key_x=-55.0, boss_h=6.0)
COOLER_PLATE = dict(l=100.0, w=100.0, t=6.0, cooler_pitch=C.COOLER["hole_pitch"], standoff=45.0, q_pitch=22.0,
                    q_y=-15.0, tap="M3")
DIODE_PLATE = dict(l=80.0, w=60.0, t=6.0, d_x=20.0, d_y=10.0, standoff=(32.0, 22.0))
BASE = dict(l=500.0, w=400.0, t=12.0, x0=200.0)
TRAY = dict(floor=3.0, wall=2.0, h=30.0, clear=0.5, strap=(25.0, 3.0))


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


def _ring_slot(r0: float, r1: float, w: float, ang: float, h: float) -> Part:
    """A radial slot from r0 to r1, w wide, at angle ang (deg), z 0..h."""
    return Rot(0, 0, ang) * Pos((r0 + r1) / 2, 0, 0) * Box(r1 - r0, w, h, align=CB)


# ---------------------------------------------------------------- coil former (two pieces, both print flat)
def _former_base(gap: float) -> Part:
    f = FORMER
    p = tube(2 * f["r_flange"], 2 * f["r_bore"], f["t"])                       # lower flange
    p += tube(2 * f["r_hub"], 2 * f["r_bore"], gap, f["t"])                    # hub
    sl, sw = f["start_slot"]
    p -= Pos(0, f["r_hub"] + sw / 2, 0) * Box(sl, sw, f["t"], align=CB)        # tape start, through the flange
    for k in range(3):
        a = math.radians(30 + 120 * k)
        p -= Pos(f["screw_r"] * math.cos(a), f["screw_r"] * math.sin(a), f["t"]) * cyl(f["pilot_d"] / 2, gap)
    return p


def former_base_ni() -> Part:
    return _former_base(COILS["ni"]["gap"])


def former_base_ins() -> Part:
    return _former_base(COILS["ins"]["gap"])


def former_cap() -> Part:
    f = FORMER
    p = tube(2 * f["r_flange"], 2 * f["r_bore"], f["t"])
    for k in range(3):
        a = math.radians(30 + 120 * k)
        p -= Pos(f["screw_r"] * math.cos(a), f["screw_r"] * math.sin(a), 0) * cyl(f["clear_d"] / 2, f["t"])
    p -= _ring_slot(f["finish_r"], f["r_flange"] + 1, f["finish_w"], 0, f["t"])        # tape finish
    p -= _ring_slot(f["tap_r"], f["r_flange"] + 1, f["tap_w"], 90, f["t"])             # centre tap
    c = f["heater_chord"]                                                              # heater, at 180 deg
    p -= Pos(-(f["heater_r"] + 10), 0, 0) * Box(20, c, f["t"], align=CB)
    return p


def clamp_ring() -> Part:
    c = CLAMP
    p = tube(2 * (c["r_in"] + c["wall"]), 2 * c["r_in"], c["h"])
    p -= Pos(-20, 0, 0) * Box(40, 2 * c["split"], c["h"], align=CB)               # the split, heater side
    x0, x1 = c["tab_x"]
    y0, y1 = c["tab_y"]
    for s in (-1, 1):
        tab = Pos((x0 + x1) / 2, s * (y0 + y1) / 2, 0) * Box(x1 - x0, y1 - y0, c["h"], align=CB)
        p += tab - cyl(c["r_in"], c["h"])
    # M2 nylon screw along y through both tabs (horizontal round hole as printed)
    p -= Pos(c["screw_x"], 0, c["h"] / 2) * Rot(90, 0, 0) * cyl(c["hole_d"] / 2, 2 * y1, -y1)
    return p


# ---------------------------------------------------------------- cryostat (cut XPS) and its printed parts
def xps_box() -> Part:
    b = BOX
    p = Box(b["l"], b["w"], b["h"], align=CB)
    p -= Pos(0, 0, b["wall"]) * Box(b["l"] - 2 * b["wall"], b["w"] - 2 * b["wall"], b["h"], align=CB)
    p -= cyl(POCKET["d"] / 2, POCKET["depth"])                                   # Hall pocket from below
    return p


def xps_lid() -> Part:
    """Lid, underside on z = 0. Notch over the lead saddle (+x); magnet pocket at the back (+y)."""
    l, n, m = LID, LID_NOTCH, MAGNET_POCKET
    p = Box(l["l"], l["w"], l["t"], align=CB)
    p -= Pos(n["x0"], -n["w"] / 2, 0) * Box(n["x1"] - n["x0"], n["w"], n["depth"], align=CMIN)
    p -= Pos(REED_SADDLE["x"], reed_y(), 0) * Box(m["l"], m["w"], m["depth"], align=CB)
    return p


def reed_y() -> float:
    """y of the reed and magnet centres: on the saddle shelf outside the back wall."""
    return BOX["w"] / 2 + REED_SADDLE["t"] + REED_SADDLE["shelf"] / 2 - 1.0


def locator() -> Part:
    c = LOCATOR
    p = Box(c["l"], c["w"], c["t"], align=CB) - cyl(c["hole"] / 2, c["t"])
    wx, wy = c["win"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * 65, sy * 40, 0) * Box(wx, wy, c["t"], align=CB)
    return p


def hall_plug() -> Part:
    """Upright as printed and as fitted: the TO-92 sits face-up in the top recess, flush."""
    h = HALL_PLUG
    t = C.TO92
    p = cyl(h["d"] / 2, h["h"])
    rx, ry = h["recess"]
    p -= Pos(0, 0, h["h"] - t["t"]) * Box(rx, ry, t["t"], align=CB)
    gw, gd = h["groove"]
    p -= Pos(0, -(h["d"] / 2 + 2) / 2, h["h"] - gd) * Box(gw, h["d"] / 2 + 2, gd, align=CB)   # leads across the top
    p -= Pos(0, -h["d"] / 2 + gd / 2, 0) * Box(gw, gd + 0.2, h["h"], align=CB)          # and down the side
    return p


def foot() -> Part:
    return Box(FOOT["l"], FOOT["w"], FOOT["h"], align=CB)


def lid_spacer() -> Part:
    return Box(SPACER["l"], SPACER["w"], SPACER["h"], align=CB)


def reed_saddle() -> Part:
    """U over the back wall plus a shelf outside it for the reed sensor.
    Built as printed: the profile lies in x-y (x = across the wall, y = up the wall), extruded 30 mm in z.
    Assembly maps print (x, y, z) to box (y, z, x)."""
    s, wall = REED_SADDLE, BOX["wall"]
    t, leg, w = s["t"], s["leg"], s["w"]
    span = wall + 2 * t
    p = Box(t, leg + t, w, align=CMIN)                                           # inner leg
    p += Pos(span - t, 0, 0) * Box(t, leg + t, w, align=CMIN)                    # outer leg
    p += Pos(0, leg, 0) * Box(span, t, w, align=CMIN)                            # bridge on the rim
    shelf_y = leg - C.REED["h"] - 1.0 - s["shelf_t"]                             # reed face 1 mm under the box rim
    p += Pos(span, shelf_y, 0) * Box(s["shelf"], s["shelf_t"], w, align=CMIN)
    hole_x = span + s["shelf"] / 2 - 1.0
    p -= Pos(hole_x, shelf_y, w / 2 + C.REED["slot_x"]) * Rot(-90, 0, 0) * cyl(1.7, s["shelf_t"])
    return p


def lead_saddle() -> Part:
    """U over the +x wall with a block on the rim carrying two cable grooves.
    Built upside down as printed (block top on the bed): the groove ceilings are 11.2 mm bridges."""
    s, wall = LEAD_SADDLE, BOX["wall"]
    t, leg, w, bh = s["t"], s["leg"], s["w"], s["block_h"]
    span = wall + 2 * t
    p = Pos(0, 0, 0) * Box(span, w, bh, align=(Align.CENTER, Align.CENTER, Align.MIN))     # block (on the bed)
    for sy in (-1, 1):
        p -= Pos(0, sy * s["groove_y"], 0) * Box(span, s["groove_w"], bh, align=CB)
        p -= Pos(0, sy * s["screw_y"], 0) * cyl(s["pilot_d"] / 2, bh)
    p += Pos(0, 0, bh) * Box(span, w, LID["spacer"], align=CB)                              # bridge on the rim
    for sx in (-1, 1):
        p += Pos(sx * (span - t) / 2, 0, bh + LID["spacer"]) * Box(t, w, leg, align=CB)     # legs
    return p


def lead_cap() -> Part:
    s = LEAD_SADDLE
    p = Box(BOX["wall"] + 2 * s["t"], s["w"], s["cap_t"], align=CB)
    for sy in (-1, 1):
        p -= Pos(0, sy * s["screw_y"], 0) * cyl(1.7, s["cap_t"])
    return p


# ---------------------------------------------------------------- board enclosure (printed)
def encl_base() -> Part:
    e = ENCL
    L, W, H, t = e["l"], e["w"], e["h"], e["wall"]
    box = Box(L, W, H, align=CB) - Pos(0, 0, t) * Box(L - 2 * t, W - 2 * t, H, align=CB)
    bx, by = e["board"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = e["board_x"] + sx * (bx / 2 - e["hole_in"]), sy * (by / 2 - e["hole_in"])
            box += Pos(x, y, t) * (cyl(3.5, e["boss_h"]) - cyl(1.25, e["boss_h"]))    # M3 self-tap, board
            cx, cy = sx * (L / 2 - 6), sy * (W / 2 - 6)
            box += Pos(cx, cy, t) * (cyl(4.0, H - t - 2.0) - cyl(1.25, H - t - 2.0))   # M3 self-tap, lid
    for k in range(3):                                         # M16 glands in the -x wall: cell, coil, sensors
        box -= Pos(-L / 2, -35 + 35 * k, 25) * Rot(0, 90, 0) * cyl(8.2, t)
        # teardrop top (45 deg flanks tangent to the hole) so the wall prints with no support
        box -= Pos(-L / 2 + t / 2, -35 + 35 * k, 25 + 8.2 * 0.7071) * Rot(45, 0, 0) * Box(t, 8.2, 8.2)
    box -= Pos(L / 2 - t, 0, 14) * Box(t, 10, 5, align=(Align.MIN, Align.CENTER, Align.CENTER))   # USB-C
    for sx in (-1, 1):                                         # ears to screw to the baseboard
        box += Pos(sx * (L / 2 + 10), 0, 0) * (Box(20, 40, 4, align=CB) - cyl(2.2, 4))
    return box


def encl_lid() -> Part:
    e = ENCL
    lid = Box(e["l"], e["w"], 3.0, align=CB)          # outer face on the bed; lip up (assembly flips it)
    lid += Pos(0, 0, 3.0) * (Box(e["l"] - 2 * e["wall"] - 0.4, e["w"] - 2 * e["wall"] - 0.4, 2.0, align=CB)
                               - Box(e["l"] - 4 * e["wall"], e["w"] - 4 * e["wall"], 2.0, align=CB))
    lid -= Pos(e["key_x"], 0, 0) * cyl(C.KEYSWITCH["hole_d"] / 2, 3.0)       # arm key, off the board
    for sx in (-1, 1):
        for sy in (-1, 1):
            lid -= Pos(sx * (e["l"] / 2 - 6), sy * (e["w"] / 2 - 6), 0) * cyl(1.7, 3.0)
    # the lip ring must clear the lid-screw bosses: cut it back at the corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            lid -= Pos(sx * (e["l"] / 2 - 6), sy * (e["w"] / 2 - 6), 3.0) * cyl(5.0, 2.0)
    return lid


# ---------------------------------------------------------------- power stack (machined aluminium, plywood)
def cooler_plate() -> Part:
    c = COOLER_PLATE
    p = Box(c["l"], c["w"], c["t"], align=CB)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * c["cooler_pitch"] / 2, sy * c["cooler_pitch"] / 2, 0) * cyl(1.7, c["t"])
            p -= Pos(sx * c["standoff"], sy * c["standoff"], 0) * cyl(1.7, c["t"])
    for k in (-1, 0, 1):                                     # Q1-Q3 from below, M3 tapped 5 deep
        p -= Pos(k * c["q_pitch"], c["q_y"], 0) * cyl(1.25, 5.0)
    return p


def diode_plate() -> Part:
    d = DIODE_PLATE
    p = Box(d["l"], d["w"], d["t"], align=CB)
    for sx in (-1, 1):
        p -= Pos(sx * d["d_x"], d["d_y"], d["t"] - 5.0) * cyl(1.25, 5.0)        # diodes on top, M3 tapped
        for sy in (-1, 1):
            p -= Pos(sx * d["standoff"][0], sy * d["standoff"][1], 0) * cyl(1.7, d["t"])
    return p


def power_base() -> Part:
    b = BASE
    return Box(b["l"], b["w"], b["t"], align=CB)


def cell_tray() -> Part:
    t, c = TRAY, C.CELL
    il, iw = c["l"] + 2 * t["clear"], c["w"] + 2 * t["clear"]
    p = Box(il + 2 * t["wall"], iw + 2 * t["wall"], t["h"], align=CB)
    p -= Pos(0, 0, t["floor"]) * Box(il, iw, t["h"], align=CB)
    sw, sh = t["strap"]                                      # strap slots through the long walls (Velcro strap)
    for sx in (-1, 1):
        p -= Pos(sx * 35, 0, t["floor"] + 6) * Box(sh, iw + 2 * t["wall"], sw / 2, align=CB)
    for sx in (-1, 1):
        p -= Pos(sx * (il / 2 - 10), 0, 0) * cyl(2.2, t["floor"])                  # screws to the baseboard
    return p


# ---------------------------------------------------------------- registry
PARTS: list[Spec] = [
    Spec("former_base_ni", "Coil former base, NI coil", "PETG", 1, former_base_ni,
         {"flange r": FORMER["r_flange"], "gap (hub height)": COILS["ni"]["gap"]}, "Lower flange and hub; the tape starts "
         "through the slot by the hub. The cap screws on with 3 x M2 nylon screws (pilot 1.8).", printed=True),
    Spec("former_base_ins", "Coil former base, INS coil", "PETG", 1, former_base_ins,
         {"flange r": FORMER["r_flange"], "gap (hub height)": COILS["ins"]["gap"]}, "As the NI base, gap for the "
         "6.35 mm polyimide co-wind.", printed=True),
    Spec("former_cap", "Coil former cap (upper flange)", "PETG", 2, former_cap,
         {"flange r": FORMER["r_flange"], "t": FORMER["t"], "heater notch chord": FORMER["heater_chord"]},
         "Finish slot at 0 deg, centre-tap slot at 90 deg, heater notch at 180 deg. One per coil.", printed=True),
    Spec("clamp_ring", "NI coil clamp ring", "PETG", 1, clamp_ring,
         {"r in": CLAMP["r_in"], "wall": CLAMP["wall"], "h": CLAMP["h"], "M2 hole": CLAMP["hole_d"]},
         "Split ring round the NI coil's outer turn, closed by one M2 nylon screw through the tabs. The "
         "heater sits in the split.", printed=True),
    Spec("hall_plug", "Hall sensor plug", "PETG", 1, hall_plug,
         {"d": HALL_PLUG["d"], "h": HALL_PLUG["h"]}, "Pushes the DRV5055 flat against the top of the 30 mm "
         "pocket. Leads in the groove; held with tape.", printed=True),
    Spec("locator", "Coil locator plate", "PETG", 1, locator,
         {"l": LOCATOR["l"], "w": LOCATOR["w"], "t": LOCATOR["t"], "hole d": LOCATOR["hole"]},
         "Drops onto the box floor and centres the former over the Hall pocket.", printed=True),
    Spec("foot", "Box foot", "PETG", 4, foot, {"l": FOOT["l"], "w": FOOT["w"], "h": FOOT["h"]},
         "Four under the box so room air reaches the Hall pocket. 20% infill is fine.", printed=True),
    Spec("lid_spacer", "Lid spacer", "PETG", 4, lid_spacer, {"l": SPACER["l"], "h": SPACER["h"]},
         "On the rim; leaves a 3 mm vent gap under the lid. Nothing fastens the lid.", printed=True),
    Spec("reed_saddle", "Reed sensor saddle", "PETG", 1, reed_saddle,
         {"wall": BOX["wall"], "width": REED_SADDLE["w"], "shelf": REED_SADDLE["shelf"]},
         "Over the back wall; the reed sensor screws to the shelf (M3) with its face 1 mm under the rim. "
         "Prints on its side.", printed=True),
    Spec("lead_saddle", "Current-lead saddle", "PETG", 1, lead_saddle,
         {"wall": BOX["wall"], "groove w": LEAD_SADDLE["groove_w"], "groove pitch": 2 * LEAD_SADDLE["groove_y"]},
         "Over the +x wall, two grooves for the 4 AWG leads. Prints upside down.", printed=True),
    Spec("lead_cap", "Current-lead saddle cap", "PETG", 1, lead_cap, {"t": LEAD_SADDLE["cap_t"]},
         "Clamps the leads in the saddle with 2 x M3 x 14.", printed=True),
    Spec("encl_base", "Board enclosure base", "PETG", 1, encl_base,
         {"l": ENCL["l"], "w": ENCL["w"], "h": ENCL["h"], "wall": ENCL["wall"]},
         "Three M16 glands in the -x wall; USB-C slot in the +x wall.", printed=True),
    Spec("encl_lid", "Board enclosure lid", "PETG", 1, encl_lid, {"key hole": C.KEYSWITCH["hole_d"]},
         "Arm key switch in the lid. 4 x M3 x 10 into the base bosses.", printed=True),
    Spec("cell_tray", "Cell tray", "PETG", 1, cell_tray, {"inside": "CELL + 0.5", "h": TRAY["h"]},
         "Holds the cell upright; a strap through the slots; two screws to the baseboard.", printed=True),
    Spec("xps_box", "Cryostat box", "XPS foam board, 50 mm", 1, xps_box,
         {"outside": "300 x 250 x 250", "wall": BOX["wall"], "pocket d": POCKET["d"], "pocket depth": POCKET["depth"]},
         "Cut from 50 mm XPS and glued with PU foam-safe adhesive (no solvent glue). The pocket is cut up "
         "into the floor from below on the axis."),
    Spec("xps_lid", "Cryostat lid", "XPS foam board, 50 mm", 1, xps_lid,
         {"l": LID["l"], "w": LID["w"], "notch": "110 x 70 x 20", "magnet pocket": "24 x 15 x 6.5"},
         "Loose lid; the magnet is glued flush in its pocket."),
    Spec("cooler_plate", "Cooler plate", "Aluminium 6061, 6 mm", 1, cooler_plate,
         {"l": COOLER_PLATE["l"], "t": COOLER_PLATE["t"], "Q pitch": COOLER_PLATE["q_pitch"]},
         "Cooler on top through its 75 mm bracket; Q1-Q3 underneath on thermal pads; NTC beside Q2."),
    Spec("diode_plate", "Freewheel diode plate", "Aluminium 6061, 6 mm", 1, diode_plate,
         {"l": DIODE_PLATE["l"], "w": DIODE_PLATE["w"], "t": DIODE_PLATE["t"]},
         "Two DSS60-0045B on thermal pads (the tab is the cathode: insulate it)."),
    Spec("power_base", "Power baseboard", "Plywood, 12 mm", 1, power_base, {"l": BASE["l"], "w": BASE["w"]},
         "Everything of the power circuit screws to it; keeps the hot parts off the bench and away from the foam."),
]


def spec(name: str) -> Spec:
    return next(p for p in PARTS if p.name == name)
