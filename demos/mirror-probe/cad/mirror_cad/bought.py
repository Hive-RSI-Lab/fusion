"""Bought parts, modelled to catalogue dimensions (catalog.py).

Each builder returns a Part in its own frame. Unless noted, the part stands
on z = 0 and its axis is the z axis; assembly.py turns and places them.
These are envelopes for fit, clearance checks and renders, not
manufacturing models. Threads are drawn 0.1-0.2 mm under their nominal
size so a part in a tapped or drilled hole does not count as an overlap.
"""
from __future__ import annotations

import math

from build123d import Align, Box, Cone, Cylinder, Part, Pos, Rot, Sphere

from . import catalog as C

Z0 = (Align.CENTER, Align.CENTER, Align.MIN)
SIN45 = math.sqrt(0.5)


def cyl(r: float, h: float, z: float = 0.0) -> Part:
    """Solid cylinder on the z axis from z to z+h (h may be negative)."""
    if h < 0:
        z, h = z + h, -h
    return Pos(0, 0, z) * Cylinder(r, h, align=Z0)


def tube(od: float, id_: float, h: float, z: float = 0.0) -> Part:
    return cyl(od / 2, h, z) - cyl(id_ / 2, h, z)


def hexagon(af: float, h: float, z: float = 0.0, bore: float = 0.0) -> Part:
    """Hex prism across flats af, on the z axis from z to z+h, with an optional bore."""
    if h < 0:
        z, h = z + h, -h
    r = af / 2 / math.cos(math.radians(30))
    p = Pos(0, 0, z) * Cylinder(r, h, align=Z0)
    # cut to six flats: a cylinder through the corners, trimmed by three slabs
    for a in (0, 60, 120):
        slab = Box(2 * r + 2, af, h + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
        p = p & (Pos(0, 0, z - 1) * Rot(0, 0, a) * slab)
    if bore:
        p -= cyl(bore / 2, h, z)
    return p


def along_x(p: Part) -> Part:
    """Turn a part built on +z so its axis runs along +x."""
    return Rot(0, 90, 0) * p


def cable(points, od: float) -> Part:
    """A cable or wire as straight runs between points, with a ball at each bend."""
    r = od / 2
    part = None
    for (x0, y0, z0), (x1, y1, z1) in zip(points, points[1:]):
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, dz / L))))
        az = math.degrees(math.atan2(dy, dx))
        seg = Pos(x0, y0, z0) * Rot(0, 0, az) * Rot(0, tilt, 0) * Cylinder(r, L, align=Z0)
        part = seg if part is None else part + seg
    for p in points[1:-1]:
        part += Pos(*p) * Sphere(r)
    return part


# ---------------------------------------------------------------- chamber
def glass() -> Part:
    g = C.GLASS
    return tube(g["od"], g["id"], g["l"])


def sleeve(l: float) -> Part:
    s = C.SLEEVE
    return tube(s["od"], s["id"], l)


def rod(l: float) -> Part:
    """M6 threaded rod (stainless stem or nylon tie rod)."""
    return cyl(C.M6["d"] / 2 - 0.05, l)


def nut() -> Part:
    m = C.M6
    return hexagon(m["nut_af"], m["nut_h"], bore=m["d"])


def washer() -> Part:
    m = C.M6
    return tube(m["washer_od"], m["d"] + 0.4, m["washer_t"])


def lug() -> Part:
    """M4 screw head and ring lug on the face it is screwed to (z = 0)."""
    return cyl(C.LUG["d"] / 2, C.LUG["h"])


# ---------------------------------------------------------------- vacuum (axis on z, the KF face at z = 0 unless noted)
def kf_flange(z: float = 0.0, h: float = None) -> Part:
    k = C.KF16
    return tube(k["flange_d"], k["tube_od"] - 3, h if h is not None else k["flange_t"], z)


def cross() -> Part:
    """KF16 4-way cross, centre on the origin, arms along +-x and +-z."""
    k, a = C.KF16, C.CROSS["arm"]
    r = k["tube_od"] / 2
    p = Pos(0, 0, -a) * Cylinder(r, 2 * a, align=Z0)
    p += Rot(0, 90, 0) * Pos(0, 0, -a) * Cylinder(r, 2 * a, align=Z0)
    for rot in (Rot(0, 0, 0), Rot(0, 180, 0), Rot(0, 90, 0), Rot(0, -90, 0)):
        p += rot * cyl(k["flange_d"] / 2, -k["flange_t"], a)
    bore = C.KF16["tube_od"] - 3
    p -= Pos(0, 0, -a) * Cylinder(bore / 2, 2 * a, align=Z0)
    p -= Rot(0, 90, 0) * Pos(0, 0, -a) * Cylinder(bore / 2, 2 * a, align=Z0)
    return p


def clamp() -> Part:
    c = C.CLAMP
    return tube(c["od"], c["id"], c["w"], -c["w"] / 2)


def npt_kf() -> Part:
    """1/4 NPT male to KF16 adapter: KF face at z = 0, flange and neck up, hex, then the thread.
    The thread's end is at z = flange_t + neck_l + hex_l + thread_l."""
    n, k = C.NPT_KF, C.KF16
    p = kf_flange()
    z = k["flange_t"]
    p += tube(k["tube_od"], k["tube_od"] - 3, n["neck_l"], z)
    z += n["neck_l"]
    p += hexagon(n["hex_af"], n["hex_l"], z, bore=8.0)
    z += n["hex_l"]
    p += tube(n["thread_d"] - 0.2, 8.0, n["thread_l"], z)
    return p


def npt_kf_len() -> float:
    n = C.NPT_KF
    return C.KF16["flange_t"] + n["neck_l"] + n["hex_l"] + n["thread_l"]


def pirani() -> Part:
    """Pirani gauge, KF face at z = 0, body up."""
    g = C.PIRANI
    p = kf_flange()
    p += cyl(g["neck_d"] / 2, g["neck_l"] - C.KF16["flange_t"], C.KF16["flange_t"])
    p += cyl(g["body_d"] / 2, g["body_l"], g["neck_l"])
    p += cyl(g["plug_d"] / 2, g["plug_l"], g["neck_l"] + g["body_l"])
    return p


def valve() -> Part:
    """Right-angle KF16 valve. Body centre on the origin; inlet face up at z = +face,
    outlet face at x = -face, bonnet and handwheel along +x."""
    v, k = C.VALVE, C.KF16
    b, f = v["body"], v["face"]
    p = Box(b, b, b)
    p += cyl(k["tube_od"] / 2, f - b / 2 - k["flange_t"], b / 2) + kf_flange(f - k["flange_t"])
    side = cyl(k["tube_od"] / 2, f - b / 2 - k["flange_t"], b / 2) + kf_flange(f - k["flange_t"])
    p += Rot(0, -90, 0) * side
    bonnet = cyl(v["bonnet_d"] / 2, v["bonnet_l"], b / 2) + cyl(v["wheel_d"] / 2, v["wheel_t"], b / 2 + v["bonnet_l"])
    p += Rot(0, 90, 0) * bonnet
    return p


def solenoid() -> Part:
    """Solenoid valve, flow along x, body centre on the origin, coil up.
    A 1/4 NPT port 10 deep in the +x face takes the adapter via a 1/4 to 1/8 bushing (envelope)."""
    s = C.SOLENOID
    p = Box(s["body_l"], s["body"], s["body"])
    p += Pos(0, 0, s["body"] / 2) * Box(s["coil"], s["coil"], s["coil_h"], align=Z0)
    p -= Pos(s["body_l"] / 2, 0, 0) * along_x(cyl(C.NPT_KF["thread_d"] / 2, -C.NPT_KF["thread_l"]))
    return p


def needle() -> Part:
    """Needle valve, flow along x from x = 0 to x = l, stem and knob along -y."""
    n = C.NEEDLE
    p = along_x(cyl(n["d"] / 2, n["l"]))
    stem = cyl(n["stem_d"] / 2, n["stem_l"], n["d"] / 2) + cyl(n["knob_d"] / 2, n["knob_t"], n["d"] / 2 + n["stem_l"])
    p += Pos(n["l"] / 2, 0, 0) * Rot(90, 0, 0) * stem
    return p


def flare_adapter() -> Part:
    """1/4 SAE flare to 1/4 NPT F: hex on the z axis from 0 to l, the NPT socket at the top (10 deep)."""
    f = C.FLARE
    p = hexagon(f["hex_af"], f["l"] - 10, 10) + cyl(7.9 / 2 + 0.6, 10)      # flare nose 1/4 SAE (7/16-20)
    p -= cyl(C.NPT_KF["thread_d"] / 2, -C.NPT_KF["thread_l"], f["l"])
    return p


# ---------------------------------------------------------------- HV and control
def module() -> Part:
    m = C.MODULE
    return Box(m["l"], m["w"], m["h"], align=Z0)


def ballast_r() -> Part:
    """Aluminium-housed resistor, length along x, mounting face on z = 0, solder tabs out along x."""
    b = C.BALLAST_R
    p = Box(b["flange_l"], b["flange_w"], b["flange_t"], align=Z0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * (b["flange_l"] / 2 - 3), sy * (b["flange_w"] / 2 - 4), 0) * cyl(1.6, b["flange_t"])
    p += Box(b["body_l"], b["body_w"], b["h"], align=Z0)
    p += Pos(0, 0, b["h"] / 2) * Box(b["over_l"], 6.0, 1.0, align=Z0)
    return p


def ballast_tab_x() -> float:
    """x of a resistor's tab end from its centre."""
    return C.BALLAST_R["over_l"] / 2


def pcb(l: float, w: float, comp_h: float, holes_in: float = 4.0) -> Part:
    p = Box(l, w, C.BOARD["t"], align=Z0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * (l / 2 - holes_in), sy * (w / 2 - holes_in), 0) * cyl(1.6, C.BOARD["t"])
    p += Pos(0, 0, C.BOARD["t"]) * Box(l - 2 * holes_in - 8, w - 2 * holes_in - 8, comp_h, align=Z0)
    return p


def board() -> Part:
    """glow-ctl board, centred, HV edge at +x: two HV terminal blocks on it, LV connectors on the -x edge."""
    b = C.BOARD
    l, w, t = b["l"], b["w"], b["t"]
    p = Box(l, w, t, align=Z0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p -= Pos(sx * (l / 2 - 4), sy * (w / 2 - 4), 0) * cyl(1.6, t)
    p += Pos(-l / 2 + 10 + (l - 40) / 2, 0, t) * Box(l - 40, w - 20, b["comp_h"], align=Z0)   # LV area
    hx, hy, hh = b["hv_block"]
    for y in board_hv_y():
        p += Pos(l / 2 - hx / 2 - 2, y, t) * Box(hx, hy, hh, align=Z0)
    p += Pos(-l / 2 + b["lv_conn_w"] / 2, 0, t) * Box(b["lv_conn_w"], w - 30, b["lv_conn_h"], align=Z0)
    return p


def board_hv_y() -> tuple:
    """y of the OUT and ANODE HV terminal blocks from the board centre."""
    return (30.0, -10.0)


def perfboard(l: float, w: float) -> Part:
    return pcb(l, w, C.PERF_ENV["h"] - C.BOARD["t"], 3.0)


def standoff_hex(af: float, h: float) -> Part:
    return hexagon(af, h)


def earth_stud() -> Part:
    e = C.EARTH_STUD
    return cyl(e["d"] / 2, e["l"]) + hexagon(e["nut_af"], e["nut_h"]) + hexagon(e["nut_af"], e["nut_h"], 12)


def gland(g: dict, wall: float, bore: float = 0.0) -> Part:
    """Cable gland through a wall: wall from z = -wall to 0, body outside (+z), nut inside (below -wall).
    bore: the cable's seat through the gland, so a cable can pass without counting as an overlap."""
    p = cyl(g["hole"] / 2 - 0.3, -wall)
    p += cyl(g["body_d"] / 2, g["out_l"])
    p += hexagon(g["nut_af"], -g["nut_t"], -wall)
    if bore:
        p -= cyl(bore / 2, g["out_l"] + wall + g["nut_t"] + 2, -wall - g["nut_t"] - 1)
    return p


# ---------------------------------------------------------------- interlocks
def d4ns() -> Part:
    """Safety door switch, base on z = 0, key slot in the top (the key enters straight down)."""
    d = C.D4NS
    p = Box(d["w"], d["d"], d["h"], align=Z0)
    p -= Pos(0, 0, d["h"] - d["key_in"]) * Box(d["key_w"] + 1, d["key_t"] + 1, d["key_in"], align=Z0)
    return p


def d4ns_key() -> Part:
    """Actuator key, tip at z = 0, standing up."""
    d = C.D4NS
    return Box(d["key_w"], d["key_t"], d["key_l"], align=Z0)


def reed() -> Part:
    r = C.REED
    return cyl(r["d"] / 2, r["l"])


def magnet() -> Part:
    m = C.MAGNET
    return cyl(m["d"] / 2, m["l"])


# ---------------------------------------------------------------- panel devices: panel top face at z = 0, body below
def _panel(bezel_d: float, bezel_h: float, body_d: float, body_l: float, panel_t: float) -> Part:
    return (cyl(bezel_d / 2, bezel_h) + cyl(C.PANEL_HOLE / 2 - 0.3, -panel_t)
            + cyl(body_d / 2, -body_l, -panel_t))


def keyswitch(panel_t: float) -> Part:
    k = C.KEYSWITCH
    return _panel(k["bezel"], k["bezel_h"], k["body_d"], k["body_l"], panel_t)


def estop(panel_t: float) -> Part:
    e = C.ESTOP
    return _panel(e["head_d"], e["head_h"], e["body_d"], e["body_l"], panel_t)


def lamp(panel_t: float) -> Part:
    m = C.LAMP
    return _panel(m["bezel"], m["bezel_h"], m["body_d"], m["body_l"], panel_t)


def foot() -> Part:
    f = C.FOOT
    return cyl(f["d"] / 2, f["h"])


# ---------------------------------------------------------------- magnets and probe (mirror-probe)
def ring() -> Part:
    r = C.RING
    return tube(r["od"], r["id"], r["l"])


def set_screw() -> Part:
    return cyl(C.SET_SCREW["d"] / 2 - 0.05, C.SET_SCREW["l"])


def csk_m4(out: float) -> Part:
    """M4 countersunk screw: head top at z = 0, shank up. The last part, beyond `out`, is in the tapped plate."""
    s = C.CSK_M4
    p = Cone(s["head_d"] / 2, s["d"] / 2, s["head_h"], align=Z0)
    p += cyl(s["d"] / 2 - 0.1, out - s["head_h"], s["head_h"])
    return p + cyl(s["core"] / 2, s["l"] - out, out)


def guide() -> Part:
    return tube(C.GUIDE["od"], C.GUIDE["id"], C.GUIDE["l"])


def liner() -> Part:
    return tube(C.LINER["od"], C.LINER["id"], C.LINER["l"])


def union() -> Part:
    """3/16 x 1/8 in compression union, the 1/8 in side at z = 0; the 3/16 in guide enters from the top."""
    u = C.UNION
    nut = u["l"] / 3
    p = hexagon(u["hex_af"], nut) + cyl(u["hex_af"] / 2 - 1, nut, nut) + hexagon(u["hex_af"], nut, 2 * nut)
    p -= cyl(u["bore"] / 2, u["l"])
    return p - cyl((C.GUIDE["od"] + 0.04) / 2, u["over"], u["l"] - u["over"])


def alumina() -> Part:
    return tube(C.ALUMINA["od"], C.ALUMINA["id"], C.ALUMINA["l"])


def probe_pin() -> Part:
    return cyl(C.PIN["d"] / 2, C.PIN["l"])


def bellows(points) -> Part:
    """Bellows run between two KF faces, drawn as a smooth hose with a KF flange at each end."""
    b = C.BELLOWS
    p = cable(points, b["od"])
    for (x0, y0, z0), (x1, y1, z1) in ((points[0], points[1]), (points[-1], points[-2])):
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        p += (Pos(x0, y0, z0) * Rot(0, 0, math.degrees(math.atan2(dy, dx)))
              * Rot(0, math.degrees(math.acos(dz / L)), 0) * cyl(C.KF16["flange_d"] / 2, C.KF16["flange_t"]))
    return p


def probe_board() -> Part:
    """probe-drv board, centred; the BNC probe jack on the -x edge."""
    b = C.PROBE_BOARD
    p = pcb(b["l"], b["w"], b["comp_h"])
    return p + (Pos(-b["l"] / 2 - b["jack_out"], b["jack_y"] - b["w"] / 2, C.BOARD["t"] + b["jack_h"])
                * along_x(cyl(b["jack_d"] / 2, b["jack_out"] + 10.0)))


def kf_blank() -> Part:
    """KF16 blank flange, sealing face at z = 0."""
    return cyl(C.KF16["flange_d"] / 2, C.KF_BLANK["t"])


def vent_valve() -> Part:
    """1/4 NPT female needle valve, flow along z from z = 0 to z = l, a socket in each end, stem and knob along +x."""
    v = C.VENT_VALVE
    p = cyl(v["d"] / 2, v["l"])
    for z in (0.0, v["l"] - v["socket"]):
        p -= cyl(C.NPT_KF["thread_d"] / 2, v["socket"], z)
    stem = cyl(v["stem_d"] / 2, v["stem_l"] + 1.0, v["d"] / 2 - 1.0)
    stem += cyl(v["knob_d"] / 2, v["knob_t"], v["d"] / 2 + v["stem_l"])
    return p + Pos(0, 0, v["l"] / 2) * along_x(stem)


def vent_filter() -> Part:
    """The vent's inlet filter: the thread from z = 0 up to the socket depth, then the sintered body."""
    f = C.VENT_FILTER
    t = C.VENT_VALVE["socket"]
    return cyl(C.NPT_KF["thread_d"] / 2 - 0.1, t) + cyl(f["d"] / 2, f["l"], t)


def standoff_nylon() -> Part:
    """M4 x 50 nylon hex standoff, base at z = 0."""
    s = C.STANDOFF_NYLON
    return standoff_hex(s["af"], s["h"])
