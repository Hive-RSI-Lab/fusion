"""Bought parts, modelled to catalogue dimensions (catalog.py).

Each builder returns a Part in its own frame: the face that bolts towards the
chamber sits at z = 0 and the part grows along +z (away from the chamber).
`port()` in assembly.py turns that frame onto a chamber arm.
These are envelopes for fit and drawings, not manufacturing models.
"""
from __future__ import annotations

import math

from build123d import (Align, Box, Cylinder, Part, Pos, Rot)

from . import catalog as C

Z0 = (Align.CENTER, Align.CENTER, Align.MIN)


def cyl(r: float, h: float, z: float = 0.0) -> Part:
    """Solid cylinder on the z axis from z to z+h (h may be negative)."""
    if h < 0:
        z, h = z + h, -h
    return Pos(0, 0, z) * Cylinder(r, h, align=Z0)


def tube(od: float, id_: float, h: float, z: float = 0.0) -> Part:
    return cyl(od / 2, h, z) - cyl(id_ / 2, h, z)


def bolt_holes(size: str, t: float, z: float = 0.0) -> Part:
    f = C.cf(size)
    holes = None
    for i in range(f["n"]):
        a = 2 * math.pi * (i + 0.5) / f["n"]
        h = Pos(f["bc"] / 2 * math.cos(a), f["bc"] / 2 * math.sin(a), z) * Cylinder(
            f["hole"] / 2, t, align=Z0)
        holes = h if holes is None else holes + h
    return holes


def cf_flange(size: str, bore: float | None, t: float | None = None, z: float = 0.0) -> Part:
    """A ConFlat flange disc, faces at z and z+t, through bore (None = blank)."""
    f = C.cf(size)
    t = t or f["t"]
    disc = cyl(f["od"] / 2, t, z) - bolt_holes(size, t, z)
    if bore:
        disc -= cyl(bore / 2, t, z)
    return disc


def six_way_cross() -> Part:
    """6 in. CF 6-way cross, centred on the origin, arms along +-X, +-Y, +-Z."""
    f = C.cf(C.CROSS["flange"])
    a, od, idd = C.CROSS["a"], f["tube_od"], f["tube_od"] - 2 * f["wall"]
    L = 2 * (a - f["t"])
    rots = [Rot(0, 0, 0), Rot(0, 90, 0), Rot(90, 0, 0)]
    outer = None
    inner = None
    for r in rots:
        o = r * Cylinder(od / 2, L)
        i = r * Cylinder(idd / 2, 2 * a + 2)
        outer = o if outer is None else outer + o
        inner = i if inner is None else inner + i
    body = outer
    for r in ROT_OUT.values():
        body += r * cf_flange(C.CROSS["flange"], None, z=a - f["t"])
    return body - inner


# Turns a part built along +z onto each arm of the cross (part +z -> outward).
ROT_OUT = {"+Z": Rot(0, 0, 0), "-Z": Rot(180, 0, 0), "+X": Rot(0, 90, 0),
           "-X": Rot(0, -90, 0), "+Y": Rot(-90, 0, 0), "-Y": Rot(90, 0, 0)}


def reducer(key: str) -> Part:
    """Zero-length CF reducer: big flange disc with the small flange's tapped pattern."""
    big, small = key.split("-")
    r = C.REDUCER[key]
    body = cyl(C.cf(big)["od"] / 2, r["t"]) - bolt_holes(big, r["t"]) - cyl(r["bore"] / 2, r["t"])
    # Tapped holes of the small pattern, drawn as tap-drill blind holes from the outer face.
    return body - bolt_holes(small, 12.0, r["t"] - 12.0)


def blank(size: str) -> Part:
    return cf_flange(size, None)


def hv_feedthrough() -> tuple[Part, Part, float]:
    """60 kV-class ceramic feedthrough on 2.75 CF.

    Returns (body, pin, pin_tip_z): pin_tip_z is the vacuum-side end of the
    pin (negative z, inside the chamber), where the stalk coupler grips.
    """
    h = C.HVFT
    f = C.cf(h["flange"])
    body = cf_flange(h["flange"], None)
    body += cyl(h["air_od"] / 2, h["air_len"], f["t"])                     # air-side insulator
    body += cyl(h["vac_od"] / 2, -h["vac_len"])                           # vacuum-side insulator
    pin = cyl(h["pin_d"] / 2, -h["pin_vac"], -h["vac_len"])
    pin += cyl(h["pin_d"] / 2, h["pin_air"], f["t"] + h["air_len"])        # air-side terminal
    pin += cyl(h["pin_d"], 6.0, f["t"] + h["air_len"] + h["pin_air"] - 6)  # terminal nut
    return body, pin, -h["vac_len"] - h["pin_vac"]


def viewport() -> Part:
    v = C.VIEWPORT
    f = C.cf(v["flange"])
    body = cf_flange(v["flange"], v["view_d"], t=v["height"])
    glass = cyl(v["view_d"] / 2 + 1, v["glass_t"], v["height"] - v["glass_t"])
    return body + glass


def tee275() -> Part:
    """2.75 CF tee: run along z (0 -> 2a), branch along +x at z = a."""
    f = C.cf("2.75")
    a = C.TEE275["a"]
    od, idd = f["tube_od"], f["tube_od"] - 2 * f["wall"]
    run = tube(od, idd, 2 * a - 2 * f["t"], f["t"])
    run += cf_flange("2.75", idd) + cf_flange("2.75", idd, z=2 * a - f["t"])
    br = Pos(0, 0, a) * Rot(0, 90, 0) * (cyl(od / 2, a - f["t"]) + cf_flange("2.75", idd, z=a - f["t"]))
    br -= Pos(0, 0, a) * Rot(0, 90, 0) * cyl(idd / 2, a)
    return run + br - cyl(idd / 2, 2 * a)


def kf16_adapter() -> Part:
    k = C.KF16
    f = C.cf("2.75")
    body = cf_flange("2.75", k["tube_od"] - 3)
    body += tube(k["tube_od"], k["tube_od"] - 3, k["len_cf"] - f["t"] - 4, f["t"])
    body += tube(k["flange_od"], k["tube_od"] - 3, 4, k["len_cf"] - 4)
    return body


def gauge(kind: str) -> Part:
    g = C.PIRANI if kind == "pirani" else C.CDG
    return tube(C.KF16["flange_od"], 14, 4) + cyl(g["d"] / 2, g["len"] - 4, 4)


def turbo() -> Part:
    """Turbo pump, inlet flange at z = 0, body hanging along +z (away from chamber)."""
    t = C.TURBO
    body = cf_flange(t["flange"], None) + cyl(t["body_d"] / 2, t["height"] - C.cf(t["flange"])["t"],
                                              C.cf(t["flange"])["t"])
    # KF16 foreline stub on the side near the bottom
    body += Pos(t["body_d"] / 2, 0, t["height"] - 30) * Rot(0, 90, 0) * (
        cyl(10, 30) + cyl(C.KF16["flange_od"] / 2, 4, 30))
    return body


def rough_pump() -> Part:
    r = C.ROUGH
    body = Box(r["l"], r["w"], r["h"] - 40, align=(Align.CENTER, Align.CENTER, Align.MIN))
    body = Pos(0, 0, 40) * body
    body += Box(r["l"] * 0.8, r["w"] * 1.2, 40, align=(Align.CENTER, Align.CENTER, Align.MIN))  # feet/base
    body += Pos(-r["l"] / 2 + 60, 0, r["h"]) * cyl(C.KF16["flange_od"] / 2, 30)              # inlet
    return body


def leak_valve() -> Part:
    k = C.LEAK
    body = cf_flange("2.75", 6.0)
    body += Pos(0, 0, C.cf("2.75")["t"]) * Box(k["body"], k["body"], k["len"] - 30,
                                                 align=(Align.CENTER, Align.CENTER, Align.MIN))
    body += Pos(k["body"] / 2, 0, C.cf("2.75")["t"] + 30) * Rot(0, 90, 0) * cyl(16, 50)  # knob
    return body


def he3_tube() -> Part:
    h = C.HE3
    return cyl(h["d"] / 2, h["len"]) + cyl(6, 25, h["len"])  # body + SHV/HN connector
