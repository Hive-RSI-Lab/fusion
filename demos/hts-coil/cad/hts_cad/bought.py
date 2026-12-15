"""Bought parts, modelled to catalogue dimensions (catalog.py).

Each builder returns a Part in its own frame, base at z = 0 unless noted.
assembly.py places them. These are envelopes for fit and drawings, not
manufacturing models.
"""
from __future__ import annotations

import math

from build123d import Align, Box, Cylinder, Part, Pos, Rot, Sphere

from . import catalog as C

Z0 = (Align.CENTER, Align.CENTER, Align.MIN)


def cyl(r: float, h: float, z: float = 0.0) -> Part:
    """Solid cylinder on the z axis from z to z+h (h may be negative)."""
    if h < 0:
        z, h = z + h, -h
    return Pos(0, 0, z) * Cylinder(r, h, align=Z0)


def tube(od: float, id_: float, h: float, z: float = 0.0) -> Part:
    return cyl(od / 2, h, z) - cyl(id_ / 2, h, z)


def winding(r_in: float, r_out: float, h: float) -> Part:
    """The wound pancake, as a solid ring (tape plus any co-wound insulation)."""
    return tube(2 * r_out, 2 * r_in, h)


def to92() -> Part:
    """TO-92 lying flat, branded (sensing) face up at z = 0, body centred on the origin,
    leads straight out along -y. The Hall element is on the z axis, element_depth below z = 0."""
    t = C.TO92
    body = Pos(0, 0, -t["t"]) * Box(t["w"], t["h"], t["t"], align=Z0)
    leads = None
    for x in (-1.27, 0.0, 1.27):
        l = Pos(x, -t["h"] / 2 - t["lead_len"] / 2, -t["t"] / 2) * Box(t["lead_w"], t["lead_len"], 0.4)
        leads = l if leads is None else leads + l
    return body + leads


def to247() -> Part:
    """TO-247 with its tab face (back) on z = 0, body growing +z, mounting hole on the
    origin, leads along -y."""
    t = C.TO247
    y_c = -(t["l"] / 2 - t["hole_from_top"])           # body centre relative to the hole
    body = Pos(0, y_c, 0) * Box(t["w"], t["l"], t["t"], align=Z0)
    body -= cyl(t["hole_d"] / 2, t["t"])
    for x in (-5.45, 0.0, 5.45):
        body += Pos(x, y_c - t["l"] / 2 - t["lead_len"] / 2, 2.0) * Box(1.2, t["lead_len"], 0.6)
    return body


def cell() -> Part:
    c = C.CELL
    p = Box(c["l"], c["w"], c["h"], align=Z0)
    for sx in (-1, 1):
        p += cyl(c["stud_d"] / 2, c["stud_h"], c["h"]).moved(Pos(sx * c["stud_pitch"] / 2, 0, 0))
    return p


def fuse_holder() -> Part:
    f = C.FUSE
    return Box(f["l"], f["w"], f["h"], align=Z0)


def disconnect() -> Part:
    d = C.DISCONNECT
    return Box(d["w"], d["w"], d["h"], align=Z0) + Pos(0, 0, d["h"]) * Box(d["knob_d"], 14, d["knob_h"], align=Z0)


def ballast_r() -> Part:
    """Aluminium-housed resistor, length along x, mounting face on z = 0."""
    b = C.BALLAST_R
    flange = Box(b["body_l"], b["base_w"], b["flange_t"], align=Z0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            flange -= Pos(sx * b["fix_l"] / 2, sy * b["fix_w"] / 2, 0) * Cylinder(b["hole_d"] / 2, b["flange_t"], align=Z0)
    tabs = Box(b["over_l"], 6.0, 1.0, align=Z0)
    return flange + Box(b["body_l"], b["body_w"], b["h"], align=Z0) + Pos(0, 0, b["h"] / 2) * tabs


def heatsink() -> Part:
    """Finned extrusion: base plate in z 0..base_t, fins up to base_t + fin_h, fins along x."""
    h = C.HEATSINK
    p = Box(h["l"], h["w"], h["base_t"], align=Z0)
    pitch = (h["w"] - h["fin_t"]) / (h["fins"] - 1)
    for k in range(h["fins"]):
        y = -h["w"] / 2 + h["fin_t"] / 2 + k * pitch
        p += Pos(0, y, h["base_t"]) * Box(h["l"], h["fin_t"], h["fin_h"], align=Z0)
    return p


def cooler() -> Part:
    """CPU tower cooler, contact base at z = 0, tower and fan above."""
    c = C.COOLER
    base = Box(c["base"], c["base"], c["base_h"], align=Z0)
    tower = Pos(0, 0, c["base_h"] + 10) * Box(c["w"], c["d"] - c["fan_t"], c["h"] - c["base_h"] - 10, align=Z0)
    fan = Pos(0, -(c["d"] - c["fan_t"]) / 2 - c["fan_t"] / 2, c["base_h"] + 10) * Box(
        c["w"], c["fan_t"], c["w"], align=Z0)
    heatpipes = None
    for x in (-12, -4, 4, 12):
        hp = Pos(x, 0, c["base_h"]) * Cylinder(3, 12, align=Z0)
        heatpipes = hp if heatpipes is None else heatpipes + hp
    return base + heatpipes + tower + fan


def shunt() -> Part:
    s = C.SHUNT
    p = Box(s["l"], s["w"], s["h"], align=Z0)
    for sx in (-1, 1):
        p -= Pos(sx * s["hole_pitch"] / 2, 0, 0) * Cylinder(s["hole_d"] / 2, s["h"], align=Z0)
    for sx in (-1, 1):
        p += cyl(s["stud_d"] / 2, 12, s["h"]).moved(Pos(sx * s["term_pitch"] / 2, 0, 0))
    return p


def _slotted_block(r: dict) -> Part:
    p = Box(r["l"], r["w"], r["h"], align=Z0)
    return p - Pos(r["slot_x"], 0, 0) * Box(r["slot_l"], r["slot_w"], r["h"], align=Z0)


def reed() -> Part:
    """Littelfuse 59140 reed sensor: mounting face on z = 0, sensing face up, length along x."""
    return _slotted_block(C.REED)


def magnet() -> Part:
    """57140 actuator magnet, same frame as reed()."""
    return _slotted_block(C.MAGNET)


def keyswitch() -> Part:
    """Key switch: bezel on top of the panel at z = 0, body hanging below."""
    k = C.KEYSWITCH
    return cyl(k["bezel_d"] / 2, 3.0) + cyl(k["hole_d"] / 2 - 0.2, -k["body_l"])


def board() -> Part:
    b = C.BOARD
    p = Box(b["l"], b["w"], b["t"], align=Z0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * (b["l"] / 2 - b["hole_in"]), sy * (b["w"] / 2 - b["hole_in"]), 0) * Cylinder(
                1.6, b["t"], align=Z0)
    p += Pos(0, 0, b["t"]) * Box(b["l"] - 20, b["w"] - 20, b["comp_h"], align=Z0)   # parts envelope
    return p


def heater() -> Part:
    """3 W metal-oxide resistor body, along x, centred on the origin."""
    h = C.HEATER
    return Rot(0, 90, 0) * Cylinder(h["d"] / 2, h["l"])


def pt100() -> Part:
    """Sheathed probe lying along +x from the origin, axis at z = 0."""
    t = C.PT100
    return Rot(0, 90, 0) * Cylinder(t["d"] / 2, t["l"], align=Z0)


def cable(points, od: float = C.LEAD["od"]) -> Part:
    """A cable as straight runs between points, with a ball at each bend."""
    r = od / 2
    part = None
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:]):
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        # rotate +z onto the run direction
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, dz / L))))
        az = math.degrees(math.atan2(dy, dx))
        seg = Pos(x0, y0, z0) * Rot(0, 0, az) * Rot(0, tilt, 0) * Cylinder(r, L, align=Z0)
        part = seg if part is None else part + seg
    for p in points[1:-1]:
        part += Pos(*p) * Sphere(r)
    return part


def thermostat() -> Part:
    """Flange-mount bimetal thermostat, mounting face on z = 0, flange along x."""
    t = C.THERMOSTAT
    return Box(t["l"], t["w"], 1.0, align=Z0) + cyl(7.5, t["h"])


def standoff(h: float) -> Part:
    return cyl(C.STANDOFF["af"] / 2 / math.cos(math.radians(30)), h)


def rod_stack(z0: float, z_spacer_top: float, z_base_top: float, length_above: float = 8.0) -> list:
    """M4 rod from z0 up through a spacer tube and penny washer (which press on the heatsink's fin tips)
    and the heatsink base, with a washer and nut on top. Returns (name, Part) pairs, on the z axis."""
    r = C.ROD
    wt = r["washer_t"]
    nut_r = r["nut_af"] / 2 / math.cos(math.radians(30))
    return [
        ("rod", cyl(r["d"] / 2, z_base_top + wt + r["nut_h"] + length_above - z0, z0)),
        ("spacer", tube(r["spacer_od"], r["spacer_id"], z_spacer_top - wt - z0, z0)),
        ("washer_lo", tube(r["washer_od"], r["d"] + 0.3, wt, z_spacer_top - wt)),
        ("washer_hi", tube(r["m4_washer_od"], r["d"] + 0.3, wt, z_base_top)),
        ("nut", tube(2 * nut_r, r["d"], r["nut_h"], z_base_top + wt)),
    ]
