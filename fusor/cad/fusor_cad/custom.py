"""Custom (made) parts. Each builder returns a Part in its own frame.

Every part is registered in PARTS with its material, quantity and the key
dimensions that go on its drawing (drawing.py) and into the README.
Dimensions in mm. The numbers here are the design; change them here.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from build123d import (Align, Box, Cylinder, Part, Pos, Rot, Torus)

from . import catalog as C
from .bought import cyl, tube, bolt_holes, cf_flange

CB = (Align.CENTER, Align.CENTER, Align.MIN)     # centred in x, y; base at z = 0
CMIN = (Align.MIN, Align.MIN, Align.MIN)

# ---------------------------------------------------------------- design numbers
GRID = dict(d=38.0, wire=1.0, meridians=3)          # cathode grid
STALK = dict(rod_d=3.2, sleeve_od=6.35, sleeve_id=3.4)
COUPLER = dict(od=10.0, len=22.0, rod_bore=3.3, pin_bore=1.7, screw="M3 set screw x2 (vented)")
H_CENTRE = 1000.0                                   # chamber centre above floor
PLATE = dict(w=500.0, t=10.0, hole=175.0, top=-90.0)  # top plate, z of top relative to centre
SADDLE = dict(w=40.0, l=100.0, pad=2.0, r_at=85.0)  # along arm, across arm, silicone pad, radius from centre
SHELF = dict(w=500.0, t=6.0, z=150.0)               # lower shelf top-of-plate height above floor
LEG = dict(w=C.TSLOT["w"])
CAGE = dict(x0=-450.0, x1=850.0, y=900.0, h=1700.0, mesh_t=1.6, door_w=600.0, door_h=1500.0)
COLLAR = dict(id=1.245 * C.IN + 12, wall=4.0, pb=3.0, h=40.0)
HOOD = dict(od=60.0, len=90.0, plate_t=6.0, cam=32.0)
TANK = dict(l=650.0, w=290.0, h=250.0, wall=3.0, lid_t=8.0, flange=25.0, oil=215.0,
            bush_x=265.0, bush_y=-30.0)   # inside sizes; boards.md: node at (568, 95, 70) from the T1-end corner, bushing
                                          # above it at (590, 115), i.e. (+265, -30) from the tank centre; oil 215 mm deep.
                                          # The T1 end is local -X: LV and sense feedthroughs and the star stud go there.
BUSHING = dict(od=60.0, h=110.0, skirt_od=90.0, skirts=5, bore=9.0, base=100.0, spigot=80.0)  # spigot end ~37 mm under the oil
ENCL = dict(l=150.0, w=120.0, h=90.0, wall=2.4, board=(100.0, 80.0), board_x=12.0, hole_in=4.0, estop=22.5)   # h: room for a 22 mm E-stop contact block (~55 mm) above the board
TBAND = dict(id=C.TURBO["body_d"] + 1.0, pb=1.6, al=1.0, h=60.0)   # lead band on the turbo housing, below the KF16 stub
MOD = dict(w=120.0, h=120.0, l=240.0, bore=26.5, depth=215.0)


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


# ---------------------------------------------------------------- cathode
def grid() -> Part:
    """Spherical wire grid: an equator ring plus meridian rings, centred on the origin."""
    R, r = GRID["d"] / 2, GRID["wire"] / 2
    g = Torus(R, r)
    for i in range(GRID["meridians"]):
        g += Rot(0, 0, 180 * i / GRID["meridians"]) * Rot(90, 0, 0) * Torus(R, r)
    # spot-welded tab where the stalk enters at the top pole
    g += cyl(STALK["rod_d"] / 2 + 1.0, 4.0, R - 1.0)
    return g


def stalk_rod(length: float) -> Part:
    return cyl(STALK["rod_d"] / 2, length)


def stalk_sleeve(length: float) -> Part:
    return tube(STALK["sleeve_od"], STALK["sleeve_id"], length)


def coupler() -> Part:
    c = COUPLER
    body = cyl(c["od"] / 2, c["len"])
    body -= cyl(c["rod_bore"] / 2, c["len"] / 2)                 # stalk rod, from the bottom
    body -= cyl(c["pin_bore"] / 2, c["len"] / 2, c["len"] / 2)   # feedthrough pin, from the top
    for z in (c["len"] * 0.25, c["len"] * 0.75):                  # M3 set screws, cross-drilled
        body -= Pos(0, 0, z) * Rot(0, 90, 0) * cyl(1.25, c["od"])
    # round every edge: no sharp corners on the HV side (approximated by a chamfer-free body)
    return body


# ---------------------------------------------------------------- stand
def top_plate() -> Part:
    p = PLATE
    plate = Box(p["w"], p["w"], p["t"], align=CB) - cyl(p["hole"] / 2, p["t"])
    off = p["w"] / 2 - LEG["w"] / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            plate -= Pos(sx * off, sy * off, 0) * cyl(4.5, p["t"])           # M8 into leg ends
    for ang in (0, 90, 180, 270):                                           # saddle bolts, 2 x M6 each
        for d in (-30.0, 30.0):
            x, y = SADDLE["r_at"], d
            a = math.radians(ang)
            plate -= Pos(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), 0) * cyl(3.4, p["t"])
    return plate


def saddle() -> Part:
    """Cradle under one horizontal arm. Frame: x along the arm, base at z = 0."""
    s = SADDLE
    tube_r = C.cf(C.CROSS["flange"])["tube_od"] / 2
    base_z = PLATE["top"]                       # plate top, relative to chamber centre
    h = (-tube_r + 15.0) - base_z               # block rises 15 mm above the tube bottom
    blk = Box(s["w"], s["l"], h, align=CB)
    cut = Pos(0, 0, -base_z) * Rot(0, 90, 0) * Cylinder(tube_r + s["pad"], s["w"] + 2)
    blk -= cut
    for d in (-30.0, 30.0):
        blk -= Pos(0, d, 0) * cyl(2.5, 15.0)    # M6 tapped, 15 deep (tap drill 5.0)
    return blk


def shelf() -> Part:
    s = SHELF
    p = Box(s["w"], s["w"], s["t"], align=CB)
    off = s["w"] / 2 - LEG["w"] / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * off, sy * off, 0) * Box(LEG["w"] + 1, LEG["w"] + 1, s["t"], align=CB)  # leg notches
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * 140, sy * 70, 0) * cyl(4.5, s["t"])  # pump foot bolts (drill to suit pump)
    return p


def tslot(length: float) -> Part:
    w = LEG["w"]
    bar = Box(w, w, length, align=CB)
    for a in (0, 90, 180, 270):                 # 8 mm slots, 6 deep, so it reads as extrusion
        bar -= Rot(0, 0, a) * Pos(w / 2 - 3, 0, 0) * Box(6, 8, length, align=CB)
    bar -= cyl(3.4, length)                     # centre bore, tapped M8 at the ends
    return bar


LEG_LEN = H_CENTRE + PLATE["top"] - PLATE["t"]          # floor to underside of top plate
RAIL_LEN = PLATE["w"] - 2 * LEG["w"]                    # rails between legs


# ---------------------------------------------------------------- cage
def cage_frame() -> Part:
    """T-slot cage frame (assembly frame: floor at z = 0, chamber axis at x = y = 0)."""
    c = CAGE
    w = LEG["w"]
    x0, x1, y0, y1, h = c["x0"], c["x1"], -c["y"] / 2, c["y"] / 2, c["h"]
    parts = []
    for x in (x0 + w / 2, x1 - w / 2):
        for y in (y0 + w / 2, y1 - w / 2):
            parts.append(Pos(x, y, 0) * tslot(h))
    for z in (w / 2, h - w / 2):                # bottom and top rings
        for y in (y0 + w / 2, y1 - w / 2):
            parts.append(Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Pos(0, 0, -(x1 - x0 - 2 * w) / 2) * tslot(x1 - x0 - 2 * w))
        for x in (x0 + w / 2, x1 - w / 2):
            parts.append(Pos(x, 0, z) * Rot(90, 0, 0) * Pos(0, 0, -(c["y"] - 2 * w) / 2) * tslot(c["y"] - 2 * w))
    # door posts on the -Y face
    dx0 = -c["door_w"] / 2
    for x in (dx0 - w / 2, dx0 + c["door_w"] + w / 2):
        parts.append(Pos(x, y0 + w / 2, w) * tslot(h - 2 * w))
    out = parts[0]
    for p in parts[1:]:
        out += p
    return out


def mesh_panel(a: float, b: float) -> Part:
    """Welded steel mesh panel envelope (12.7 mm pitch, 1.6 mm wire), drawn as a thin plate."""
    return Box(a, b, CAGE["mesh_t"], align=CMIN)


def door() -> Part:
    """Door: welded steel frame 25 x 25 x 2 tube with mesh, hinged on the left post."""
    c = CAGE
    fr = Box(c["door_w"] - 6, 25, c["door_h"], align=CMIN)
    fr -= Pos(25, 0, 25) * Box(c["door_w"] - 56, 25, c["door_h"] - 50, align=CMIN)
    fr += Pos(25, 10, 25) * Box(c["door_w"] - 56, c["mesh_t"], c["door_h"] - 50, align=CMIN)
    # tongue (actuator key) bracket for the safety switch at the top latch side
    fr += Pos(c["door_w"] - 6 - 40, -20, c["door_h"] - 120) * Box(40, 20, 60, align=CMIN)
    return fr


# ---------------------------------------------------------------- shields on the chamber
def ft_collar() -> Part:
    """Grounded X-ray collar around the feedthrough's air-side insulator.

    Al 6061 cup bolted under the feedthrough's flange bolts (long bolts), lined
    with 3 mm lead sleeve; base at z = 0 sits on the feedthrough flange.
    """
    c = COLLAR
    f = C.cf("2.75")
    body = cf_flange("2.75", c["id"], t=6.0)
    body += tube(c["id"] + 2 * (c["pb"] + c["wall"]), c["id"] + 2 * c["pb"], c["h"], 6.0)
    # rounded bead on the rim (radius = half the wall) so the grounded edge has no sharp corner
    body += Pos(0, 0, 6.0 + c["h"]) * Torus(c["id"] / 2 + c["pb"] + c["wall"] / 2, c["wall"] / 2)
    return body


def ft_collar_lead() -> Part:
    c = COLLAR
    return tube(c["id"] + 2 * c["pb"], c["id"], c["h"], 6.0)


def turbo_band() -> Part:
    """Lead band on the upper turbo housing (1.6 mm Pb sheet inside a 1 mm Al split sleeve).

    Electrons that run straight down the -Z port strike the turbo inlet; the
    aluminium housing stops little of that X-ray. Base at z = 0 = underside of
    the turbo inlet flange.
    """
    t = TBAND
    return tube(t["id"] + 2 * (t["pb"] + t["al"]), t["id"], t["h"])


def camera_hood() -> Part:
    """Camera hood on the lead-glass viewport shield: base plate on the long viewport bolts."""
    h = HOOD
    plate = cf_flange("2.75", C.VIEWPORT["view_d"], t=h["plate_t"])
    plate += tube(h["od"], h["od"] - 6, h["len"], h["plate_t"])
    cap = cyl(h["od"] / 2, 4, h["plate_t"] + h["len"]) - cyl(h["cam"] / 2 - 4, 4, h["plate_t"] + h["len"])
    for sx in (-1, 1):                          # M2 camera board holes on a 25 mm square class
        for sy in (-1, 1):
            cap -= Pos(sx * 12.5, sy * 12.5, h["plate_t"] + h["len"]) * cyl(1.1, 4)
    return plate + cap


# ---------------------------------------------------------------- HV oil tank
def tank_body() -> Part:
    t = TANK
    L, W, H, s = t["l"] + 2 * t["wall"], t["w"] + 2 * t["wall"], t["h"] + t["wall"], t["wall"]
    box = Box(L, W, H, align=CB) - Pos(0, 0, s) * Box(t["l"], t["w"], t["h"], align=CB)
    # bolting flange round the top, 25 wide x 6 thick, welded
    fl = Pos(0, 0, H - 6) * (Box(L + 2 * t["flange"], W + 2 * t["flange"], 6, align=CB) - Box(t["l"], t["w"], 6, align=CB))
    body = box + fl
    for x, y in _lid_bolts():
        body -= Pos(x, y, H - 6) * cyl(2.5, 6)        # M6 tapped (5.0 drill)
    # T1 end (-X): drain boss, LV primary feedthrough, 4-pin sense feedthrough, star-point stud (boards.md s.5)
    body += Pos(-L / 2, 0, 20) * Rot(0, -90, 0) * cyl(12, 15)
    body -= Pos(-L / 2 + s, 0, 20) * Rot(0, -90, 0) * cyl(6.5, 15 + s)   # 1/4 BSPP drain plug
    for y, r_hole, what in ((-70.0, 12.5, "LV primary feedthrough, 2 studs >= 30 A"),
                            (70.0, 8.0, "sense feedthrough, 4 pins MON_HV MON_I EARTH SHIELD")):
        body += Pos(-L / 2, y, 150) * Rot(0, -90, 0) * cyl(r_hole + 12, 8)       # weld-on pad, 4 x M5 for the bulkhead
        body -= Pos(-L / 2 + s, y, 150) * Rot(0, -90, 0) * cyl(r_hole, 8 + s)
    body += Pos(-L / 2, 0, 230) * Rot(0, -90, 0) * cyl(8, 25)                    # star-point stud boss, M8, above the oil
    # KSD301 oil-temperature switch: a solid clamp pad on the outside of the +X wall below the oil line.
    # No hole: the switch reads the oil through the wall and its leads never enter the tank.
    body += Pos(L / 2, 0, 120) * Rot(0, 90, 0) * cyl(12, 6)
    body -= Pos(L / 2 + 2, -9, 120) * Rot(0, 90, 0) * cyl(1.25, 4)               # 2 x M3 blind, 4 deep in the 6 mm pad
    body -= Pos(L / 2 + 2, 9, 120) * Rot(0, 90, 0) * cyl(1.25, 4)
    return body


def _lid_bolts():
    t = TANK
    L, W = t["l"] + 2 * t["wall"], t["w"] + 2 * t["wall"]
    ox, oy = L / 2 + t["flange"] / 2, W / 2 + t["flange"] / 2
    pts = []
    for i in range(6):
        x = -ox + 2 * ox * i / 5
        pts += [(x, -oy), (x, oy)]
    for j in (1, 2):
        y = -oy + 2 * oy * j / 3
        pts += [(-ox, y), (ox, y)]
    return pts


def tank_lid() -> Part:
    t = TANK
    L, W = t["l"] + 2 * t["wall"] + 2 * t["flange"], t["w"] + 2 * t["wall"] + 2 * t["flange"]
    lid = Box(L, W, t["lid_t"], align=CB)
    for x, y in _lid_bolts():
        lid -= Pos(x, y, 0) * cyl(3.3, t["lid_t"])
    b = BUSHING
    lid -= Pos(t["bush_x"], t["bush_y"], 0) * cyl(b["od"] / 2 - 15 + 0.5, t["lid_t"])  # HV bushing spigot hole
    for k in range(4):                                                               # M6 tapped for the bushing base
        a = math.radians(45 + 90 * k)
        lid -= Pos(t["bush_x"] + b["base"] / 2 * 0.8 * math.cos(a),
                   t["bush_y"] + b["base"] / 2 * 0.8 * math.sin(a), 0) * cyl(2.5, t["lid_t"])
    lid -= Pos(-t["l"] / 3, t["w"] / 4, 0) * cyl(10, t["lid_t"])            # fill / breather, M27 plug
    return lid


def bushing() -> Part:
    """HV exit bushing: acetal, base flange on the lid, skirts for creepage, cable through the bore."""
    b = BUSHING
    body = cyl(b["base"] / 2, 10)
    body += cyl(b["od"] / 2, b["h"], 10)
    for i in range(b["skirts"]):
        z = 10 + 20 + i * (b["h"] - 30) / max(1, b["skirts"] - 1)
        body += cyl(b["skirt_od"] / 2, 4, z - 2)
    body += cyl(b["od"] / 2 - 15, b["spigot"], -b["spigot"])   # spigot through the lid, its end under the oil
    body -= cyl(b["bore"] / 2, b["h"] + 10 + b["spigot"], -b["spigot"])
    for k in range(4):
        a = math.radians(45 + 90 * k)
        body -= Pos(b["base"] / 2 * 0.8 * math.cos(a), b["base"] / 2 * 0.8 * math.sin(a), 0) * cyl(3.3, 10)
    return body


def bushing_immersion() -> float:
    """How far the spigot end sits below the oil surface (mm); boards.md wants the inner end submerged."""
    t = TANK
    return BUSHING["spigot"] - t["lid_t"] - (t["h"] - t["oil"])


def tank_creepage() -> float:
    """Surface path along the bushing from the cable exit to the grounded lid (mm)."""
    b = BUSHING
    skirt = (b["skirt_od"] - b["od"]) / 2
    return b["h"] + 2 * skirt * b["skirts"] + (b["base"] - b["od"]) / 2


# ---------------------------------------------------------------- controller enclosure
def encl_base() -> Part:
    e = ENCL
    L, W, H, t = e["l"], e["w"], e["h"], e["wall"]
    box = Box(L, W, H, align=CB) - Pos(0, 0, t) * Box(L - 2 * t, W - 2 * t, H, align=CB)
    bx, by = e["board"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = e["board_x"] + sx * (bx / 2 - e["hole_in"]), sy * (by / 2 - e["hole_in"])
            box += Pos(x, y, t) * (cyl(3.5, 6) - cyl(1.25, 6))   # M3 self-tap boss for the board
    for k in range(3):                                            # M16 cable glands in the floor (cables from below)
        box -= Pos(-L / 2 + 20, -35 + 35 * k, 0) * cyl(8.2, t)
    box -= Pos(L / 2 - t, 0, 14) * Box(t, 10, 5, align=(Align.MIN, Align.CENTER, Align.CENTER))  # USB-C slot
    for sx in (-1, 1):                                            # ears to bolt to the T-slot
        box += Pos(sx * (L / 2 + 10), 0, 0) * (Box(20, 40, 4, align=CB) - cyl(3.2, 4))
    return box


def encl_lid() -> Part:
    e = ENCL
    lid = Box(e["l"], e["w"], 3.0, align=CB)          # outer face on the bed; lip up (assembly flips it)
    lid += Pos(0, 0, 3.0) * (Box(e["l"] - 2 * e["wall"] - 0.4, e["w"] - 2 * e["wall"] - 0.4, 2.0, align=CB)
                               - Box(e["l"] - 4 * e["wall"], e["w"] - 4 * e["wall"], 2.0, align=CB))
    lid -= Pos(-35, 0, 0) * cyl(e["estop"] / 2, 3.0)            # E-stop, 22 mm
    lid -= Pos(15, 0, 0) * cyl(e["estop"] / 2, 3.0)             # key switch, 22 mm
    lid -= Pos(50, 25, 0) * cyl(4.0, 3.0)                       # HV-on lamp, 8 mm
    for sx in (-1, 1):
        for sy in (-1, 1):
            lid -= Pos(sx * (e["l"] / 2 - 6), sy * (e["w"] / 2 - 6), 0) * cyl(1.7, 3.0)
    return lid


# ---------------------------------------------------------------- neutron detector moderator
def moderator() -> Part:
    m = MOD
    blk = Box(m["w"], m["h"], m["l"], align=CB)
    blk -= Pos(0, 0, m["l"] - m["depth"]) * cyl(m["bore"] / 2, m["depth"])
    return blk


# ---------------------------------------------------------------- registry
PARTS: list[Spec] = [
    Spec("grid", "Cathode grid", "Tantalum wire 1.0 mm (practice grid: 304 SS wire 1.0 mm)", 1, grid,
         {"sphere dia": GRID["d"], "wire dia": GRID["wire"], "rings": 1 + GRID["meridians"]},
         "Equator ring plus 3 meridian rings, spot-welded at the crossings and to a top tab. "
         "Form each ring on a 37 mm mandrel; check roundness within 1 mm."),
    Spec("stalk_rod", "Stalk rod", "316 SS rod 3.2 mm, ends deburred and rounded", 1, lambda: stalk_rod(STALK_LEN),
         {"dia": STALK["rod_d"], "length": "STALK_LEN"}, "Cut to length from drawing; spot-weld to grid tab."),
    Spec("stalk_sleeve", "Stalk insulating sleeve", "Alumina (99.5 %) tube 6.35 OD x 3.4 ID", 1,
         lambda: stalk_sleeve(SLEEVE_LEN), {"OD": STALK["sleeve_od"], "ID": STALK["sleeve_id"], "length": "SLEEVE_LEN"},
         "Bought as 300 mm tube, cut with a diamond blade. Shields the stalk so the glow forms at the grid, not along the stalk."),
    Spec("coupler", "Stalk-to-pin coupler", "303 SS, all edges radiused 1 mm", 1, coupler,
         {"OD": COUPLER["od"], "length": COUPLER["len"], "rod bore": COUPLER["rod_bore"], "pin bore": COUPLER["pin_bore"]},
         "Two M3 vented set screws (one per bore). Polish; no burrs (field points)."),
    Spec("top_plate", "Stand top plate", "6061-T6 plate 10 mm", 1, top_plate,
         {"size": f'{PLATE["w"]:g} x {PLATE["w"]:g}', "thick": PLATE["t"], "centre hole": PLATE["hole"]},
         "4 x 9 mm holes into leg ends (M8), 8 x 6.8 holes for saddle bolts (M6)."),
    Spec("saddle", "Arm saddle", "6061-T6 block, 2 mm silicone pad in the cradle", 4, saddle,
         {"width": SADDLE["w"], "length": SADDLE["l"], "cradle R": C.cf("6.00")["tube_od"] / 2 + SADDLE["pad"]},
         "One under each horizontal arm, centred 85 mm from the chamber centre."),
    Spec("shelf", "Pump shelf", "6061-T6 plate 6 mm", 1, shelf,
         {"size": f'{SHELF["w"]:g} x {SHELF["w"]:g}', "thick": SHELF["t"], "height": SHELF["z"]},
         "Notched round the legs; rough pump bolts through rubber feet."),
    Spec("leg", "Stand leg", "30 x 30 T-slot aluminium extrusion, ends tapped M8", 4, lambda: tslot(LEG_LEN),
         {"length": LEG_LEN}, "Plus 8 rails of 440 mm (4 under the top plate, 4 under the shelf) with corner brackets."),
    Spec("cage_frame", "Interlocked cage frame", "30 x 30 T-slot extrusion, corner brackets; frame earthed", 1, cage_frame,
         {"size": f'{CAGE["x1"] - CAGE["x0"]:g} x {CAGE["y"]:g} x {CAGE["h"]:g}', "door opening": CAGE["door_w"]},
         "Panels: welded steel mesh 12.7 mm pitch, 1.6 mm wire, galvanised, screwed to the slots; each panel bonded to "
         "the frame with a 6 mm^2 green/yellow jumper. Frame bonded to the single earth point."),
    Spec("door", "Cage door", "Welded steel 25 x 25 x 2 tube frame, mesh infill", 1, door,
         {"size": f'{CAGE["door_w"]:g} x {CAGE["door_h"]:g}'},
         "Hinged on the left post, earth strap across the hinge. Safety switch: tongue-type interlock (Omron D4NS class) "
         "in INTERLOCK_LOOP; tongue bracket on the latch side."),
    Spec("ft_collar", "Feedthrough X-ray collar", "6061-T6 cup + 3 mm lead sleeve inside", 1, ft_collar,
         {"ID": COLLAR["id"], "height": COLLAR["h"], "lead": COLLAR["pb"]},
         "Bolts under the feedthrough flange with long bolts; grounded; rolled lip keeps the edge field low. "
         "Top of collar stays more than 100 mm below the HV terminal."),
    Spec("turbo_band", "Turbo X-ray band", "1.6 mm (1/16 in.) lead sheet in a 1.0 mm 6061 split sleeve, two hose clamps", 1,
         turbo_band, {"ID": TBAND["id"], "height": TBAND["h"], "lead": TBAND["pb"]},
         "Covers the rotor end of the housing only; keep the lower housing, fan and vents clear. Watch the pump's own "
         "temperature reading on the first runs. Earthed with the stand. Size confirmed by the X-ray survey (safety.md)."),
    Spec("camera_hood", "Camera hood", "6061-T6, black anodised", 1, camera_hood,
         {"OD": HOOD["od"], "length": HOOD["len"]},
         "Bolts on the long bolts of the viewport stack, outside the lead-glass shield. Holds a USB camera; "
         "nobody looks through the viewport while HV is on."),
    Spec("tank_body", "HV oil tank", "5052-H32 aluminium 3 mm, TIG welded, kerosene/chalk leak test of every seam", 1, tank_body,
         {"inside": f'{TANK["l"]:g} x {TANK["w"]:g} x {TANK["h"]:g}', "wall": TANK["wall"],
          f'oil {TANK["oil"]:g} deep': f'{TANK["l"] * TANK["w"] * TANK["oil"] / 1e6:.1f} L'},
         "Top flange 25 x 6 with 16 x M6 tapped. T1 end: drain boss, LV primary feedthrough and 4-pin sense feedthrough "
         "pads at z 150, M8 star-point stud above the oil. +X end: solid KSD301 clamp pad below the oil line (no hole). "
         "Size from boards.md (oil 215 deep, 35 mm head space). The star stud takes metering EARTH, the dump contact, "
         "the cable shield and mains PE; not COM, not the T1 core. Stands in a spill tray."),
    Spec("tank_lid", "HV oil tank lid", "5052 aluminium 8 mm, nitrile gasket 3 mm", 1, tank_lid,
         {"size": f'{TANK["l"] + 2 * TANK["wall"] + 2 * TANK["flange"]:g} x {TANK["w"] + 2 * TANK["wall"] + 2 * TANK["flange"]:g}',
          "thick": TANK["lid_t"]},
         "Openings: HV bushing spigot hole with 4 x M6 tapped (bushing over the cathode node, boards.md), fill/breather plug. The LV and sense leads pass the T1-end wall, not the lid."),
    Spec("bushing", "HV exit bushing", "Acetal (POM) rod, machined", 1, bushing,
         {"OD": BUSHING["od"], "skirt OD": BUSHING["skirt_od"], "height": BUSHING["h"], "bore": BUSHING["bore"]},
         "HV cable (60 kV DC silicone) passes through the bore; the bore is potted with Sylgard 184 (degassed) so no "
         "air void sits at HV. Spigot end under the oil; creepage path in air is computed in tests (>= 250 mm)."),
    Spec("encl_base", "Controller enclosure base", "PETG, 0.4 nozzle, 4 walls", 1, encl_base,
         {"outside": f'{ENCL["l"]:g} x {ENCL["w"]:g} x {ENCL["h"]:g}', "wall": ENCL["wall"]},
         "Printed (plastic, no earthed shell needed at LV). USB cable to the operator station; HV is raised only over that "
         "wired link. Board bosses for a 100 x 80 board (placeholder until boards.md).", printed=True),
    Spec("encl_lid", "Controller enclosure lid", "PETG", 1, encl_lid,
         {"size": f'{ENCL["l"]:g} x {ENCL["w"]:g}', "E-stop / key hole": ENCL["estop"]},
         "E-stop (red mushroom, latching, 2 NC) and key switch (key out = HV off) in INTERLOCK_LOOP.", printed=True),
    Spec("moderator", "He-3 moderator block", "HDPE", 1, moderator,
         {"size": f'{MOD["w"]:g} x {MOD["h"]:g} x {MOD["l"]:g}', "bore": MOD["bore"], "depth": MOD["depth"]},
         "Stack from 3/4 in sheet if no block: 6 layers glued, bore drilled after."),
]

# Lengths that depend on the stack-up; filled in by assembly.stack()
STALK_LEN = 0.0
SLEEVE_LEN = 0.0


def spec(name: str) -> Spec:
    return next(p for p in PARTS if p.name == name)
