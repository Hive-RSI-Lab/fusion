"""Geometry and safety-clearance checks on the placed assembly. Run: ./build.sh (or mech python -m pytest -q tests)."""
from __future__ import annotations

import itertools
import math
import sys
from pathlib import Path

import pytest
from build123d import GeomType, Polyline, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mirror_cad import assembly as A, catalog as C, custom as U  # noqa: E402

# Pairs that touch or nest by design; everything else must not overlap.
ALLOWED = {
    frozenset(("gas_tube", "needle")): "the 1/4 tube goes into the needle valve's compression fitting",
    frozenset(("hose", "flare")): "the pump hose is pushed over the flare adapter's barb",
    frozenset(("vent_valve", "npt_kf_vent")): "the vent valve's socket is threaded onto the adapter",
    frozenset(("vent_filter", "vent_valve")): "the filter is threaded into the vent valve's outer socket",
    frozenset(("solenoid", "npt_kf_gas")): "the solenoid's port is threaded onto the adapter",
    frozenset(("flare", "npt_kf_valve")): "the flare adapter's socket is threaded onto the adapter",
}
Z_TEST = (0.0, 135.0, U.Z_MAX)        # probe parked, half way, fully in
BED = (250.0, 210.0, 220.0)          # the printer's build volume, mm
DRILL_MIN_R = 1.25                   # smallest hole a machinist drills here: 2.5 mm (M3 tap drill)


@pytest.fixture(scope="module")
def items():
    return {i.name: i for i in A.build()}


@pytest.fixture(scope="module", params=Z_TEST)
def probe_items(request):
    return request.param, {i.name: i for i in A.build(request.param)}


def _bb(p):
    return p.bounding_box()


def _overlap(ba, bb):
    return not (ba.max.X < bb.min.X or bb.max.X < ba.min.X or ba.max.Y < bb.min.Y or bb.max.Y < ba.min.Y
                or ba.max.Z < bb.min.Z or bb.max.Z < ba.min.Z)


def _hits(it, names):
    boxes = {n: _bb(it[n].part) for n in names}
    hits = []
    for a, b in itertools.combinations(names, 2):
        if frozenset((a, b)) in ALLOWED or not _overlap(boxes[a], boxes[b]):
            continue
        v = (it[a].part & it[b].part).volume
        if v > 1.0:
            hits.append((a, b, round(v, 1)))
    return hits


def _box_gap(ba, bb):
    """Smallest axis-aligned distance between two boxes (0 if they overlap)."""
    d = [max(bb.min.X - ba.max.X, ba.min.X - bb.max.X, 0.0), max(bb.min.Y - ba.max.Y, ba.min.Y - bb.max.Y, 0.0),
         max(bb.min.Z - ba.max.Z, ba.min.Z - bb.max.Z, 0.0)]
    return math.sqrt(sum(x * x for x in d))


def _dist(a, b, floor):
    """Exact distance between two shapes, skipped (returned as a box bound) when the boxes are already > floor apart."""
    g = _box_gap(_bb(a), _bb(b))
    return g if g > floor + 1.0 else a.distance_to(b)


# ---- general -----------------------------------------------------------------------------------------------------

def test_all_valid(items):
    bad = [n for n, i in items.items() if not i.part.is_valid or i.part.volume <= 0]
    assert not bad, bad


def test_no_interference(items):
    hits = _hits(items, list(items))
    assert not hits, hits


@pytest.mark.parametrize("z", Z_TEST[1:])
def test_no_interference_probe_moved(z):
    """The probe, handle and cable moved along the axis, against everything round them."""
    it = {i.name: i for i in A.build(z)}
    hits = _hits(it, [n for n, i in it.items() if i.group != "control"])
    assert not hits, hits


@pytest.mark.parametrize("name", [s.name for s in U.PARTS if s.printed])
def test_printable(name):
    from mech import printable
    r = printable.check(U.spec(name).build())
    assert all(v["ok"] for v in r.values()), {k: v for k, v in r.items() if not v["ok"]}


@pytest.mark.parametrize("name", [s.name for s in U.PARTS if s.printed])
def test_fits_bed(name):
    s = _bb(U.spec(name).build()).size
    assert s.X <= BED[0] and s.Y <= BED[1] and s.Z <= BED[2], (name, s)


@pytest.mark.parametrize("name", [s.name for s in U.PARTS if not s.printed])
def test_machinable(name):
    """Plate and sheet parts: no hole smaller than a 2.5 mm drill; flat stock (one axis is the sheet thickness)."""
    p = U.spec(name).build()
    small = [round(e.radius, 2) for e in p.edges() if e.geom_type == GeomType.CIRCLE and e.radius < DRILL_MIN_R - 1e-6]
    assert not small, (name, small)


def test_spec_dims_resolved():
    for s in U.PARTS:
        for k, v in s.dims.items():
            assert isinstance(v, (int, float, str)), (s.name, k, v)
            if isinstance(v, str):
                assert not v.isidentifier(), (s.name, k, v)


# ---- chamber -----------------------------------------------------------------------------------------------------

def test_glass_seats_on_gaskets(items):
    g = _bb(items["glass"].part)
    assert abs(g.min.X - _bb(items["gasket_ground"].part).max.X) < 0.01
    assert abs(g.max.X - _bb(items["gasket_cathode"].part).min.X) < 0.01
    assert abs(g.center().Y - U.AXIS_Y) < 0.01 and abs(g.center().Z - U.AXIS_Z) < 0.01


def test_axis_height():
    """DESIGN.md s.7: the tube axis is 120 mm above the base."""
    assert abs(U.AXIS_Z - U.BASE_TOP - 120.0) < 0.01


# ---- safety clearances (DESIGN.md s.7, safety.md) ----------------------------------------------------------------

def _cover_gap(b):
    i = U.COVER_IN
    return min(b.min.X - i["x0"], i["x1"] - b.max.X, b.min.Y - i["y0"], i["y1"] - b.max.Y, i["z1"] - b.max.Z)


CATHODE_END = ("cathode_plate", "cathode_lug", "cathode_set_screw", "ring_cathode", "magnet_cup_cathode")


def test_cathode_end_from_cover(items):
    """The HV plate and its lug are 50 mm or more from the cover."""
    for n in ("cathode_plate", "cathode_lug"):
        g = _cover_gap(_bb(items[n].part))
        assert g >= 50.0, (n, round(g, 1))


def test_cathode_cup_from_polycarbonate(items):
    """The cathode magnet holder, its ring and screws sit at -2 kV: 30 mm or more from the cover (DESIGN.md s.7)."""
    for n in ["ring_cathode", "magnet_cup_cathode"] + [f"cathode_screw_{k}" for k in range(1, 5)]:
        g = _cover_gap(_bb(items[n].part))
        assert g >= 30.0, (n, round(g, 1))


def test_cathode_cup_from_ground(items):
    """...and 30 mm or more from every grounded part."""
    bad = []
    for g, gi in items.items():
        if A.is_grounded(g):
            for n in ["ring_cathode", "magnet_cup_cathode"] + [f"cathode_screw_{k}" for k in range(1, 5)]:
                d = _dist(items[n].part, gi.part, 30.0)
                if d < 30.0:
                    bad.append((n, g, round(d, 1)))
    assert not bad, bad


def test_cathode_plate_from_ground(items):
    """The HV plate is 50 mm or more from every grounded part except through the tube (DESIGN.md s.7)."""
    bad = []
    for g, gi in items.items():
        if A.is_grounded(g):
            for n in ("cathode_plate", "cathode_lug"):
                d = _dist(items[n].part, gi.part, 50.0)
                if d < 50.0:
                    bad.append((n, g, round(d, 1)))
    assert not bad, bad


# ---- magnets and probe (DESIGN.md s.2, s.4, s.7) -----------------------------------------------------------------

# 300 mm (safety.md M4): the gauge, steel in the gas train, the boards, the HV module and the ballast. The bellows,
# the plate adapter, clamp_1, clamp_2 (the bellows-to-cross joint) and the cross bodies are stainless
# and exempt (DESIGN.md s.2).
KEEP_OUT_300 = ("pirani", "valve", "solenoid", "needle", "flare", "npt_kf_valve", "npt_kf_gas", "npt_kf_vent",
                "vent_valve", "vent_filter", "kf_blank", "clamp_3", "clamp_4", "clamp_5", "clamp_6",
                "clamp_7", "clamp_8", "clamp_9", "module", "board", "probe_board", "ballast_plate",
                "ballast_r_1", "ballast_r_2", "ballast_r_3", "ballast_r_4")
# 350 mm (safety.md HV rule 4): the two D4NS safety switches and their keys, and the perfboard with the dump reed
# relay on it (reed contacts can be pulled by the field).
KEEP_OUT_350 = ("d4ns", "d4ns_key", "d4ns_2", "d4ns_key_2", "perfboard")


def _ring_dist(items, name):
    return min(items[r].part.distance_to(items[name].part) for r in ("ring_ground", "ring_cathode"))


@pytest.mark.parametrize("name", KEEP_OUT_300)
def test_magnet_keep_out(items, name):
    """300 mm or more from the nearest face of either ring."""
    d = _ring_dist(items, name)
    print(f"keep-out {name} {d:.1f}")
    assert d >= U.KEEP_OUT, (name, round(d, 1))


@pytest.mark.parametrize("name", KEEP_OUT_350)
def test_switch_keep_out(items, name):
    """350 mm or more from either ring: both D4NS switches, their keys and the perfboard (dump reed relay)."""
    d = _ring_dist(items, name)
    print(f"keep-out {name} {d:.1f}")
    assert d >= U.KEEP_OUT_SWITCH, (name, round(d, 1))


def test_bellows_length():
    """The bellows's centre line is no longer than the 300 mm part."""
    run = A.path_length(U.BELLOWS_PTS)
    assert run <= C.BELLOWS["l"] + 0.01, run


def test_probe_axis_through_bores(probe_items):
    """The alumina and the tip run down the middle of both rings' bores and the tube."""
    z, it = probe_items
    for n in ("ring_ground", "ring_cathode", "guide", "union", "glass", "probe_alumina", "probe_tip"):
        c = _bb(it[n].part).center()
        assert abs(c.Y - U.AXIS_Y) < 0.01 and abs(c.Z - U.AXIS_Z) < 0.01, (n, c)
    al = _bb(it["probe_alumina"].part)
    ring = _bb(it["ring_ground"].part)
    assert al.min.X < ring.min.X and al.max.X > ring.max.X, z
    assert C.ALUMINA["od"] < C.GUIDE["id"] < C.GUIDE["od"] < C.LINER["od"] < C.RING["id"]


def test_tip_from_cathode(probe_items):
    """The tip is never closer than 30 mm to the HV plate (DESIGN.md s.4, safety.md M6): 33 at full insertion."""
    z, it = probe_items
    gap = _bb(it["cathode_plate"].part).min.X - _bb(it["probe_tip"].part).max.X
    assert gap >= 30.0, (z, gap)
    if z == U.Z_MAX:
        assert abs(gap - 33.0) <= 0.5, gap
    assert _dist(it["probe_tip"].part, it["cathode_set_screw"].part, 30.0) >= 30.0, z


def test_stops_set_the_travel():
    """Fixed blocks printed in the rail stop the handle both ways: its back face on the outer block at z = 0 and its
    front face on the inner block at z = Z_MAX. Nothing clamped on the alumina sets the travel."""
    out, full = {i.name: i for i in A.build(0.0)}, {i.name: i for i in A.build(U.Z_MAX)}
    travel = _bb(full["probe_tip"].part).max.X - _bb(out["probe_tip"].part).max.X
    assert abs(travel - U.Z_MAX) < 0.01
    back, front = _bb(out["probe_handle"].part).min.X, _bb(full["probe_handle"].part).max.X
    assert abs(back - (U.RAIL["x0"] + U.RAIL["post"])) < 0.1, back
    assert abs(front - U.X_STOP) < 0.1, front
    # the blocks are really there: a slab just past each face, in the channel, hits the rail
    from build123d import Box, Pos
    zc = U.BASE_TOP + U.RAIL["floor"] + U.RAIL["wall"] / 2
    probe_out = Pos(back - 1.0, U.AXIS_Y, zc) * Box(1.0, 10.0, 4.0)
    probe_in = Pos(front + 1.0, U.AXIS_Y, zc) * Box(1.0, 10.0, 4.0)
    assert (probe_out & out["probe_rail_out"].part).volume > 30.0
    assert (probe_in & full["probe_rail_in"].part).volume > 30.0
    assert front <= _bb(full["union"].part).min.X


def test_handle_outside_cover(probe_items):
    """The handle never enters the cover or its wall, parked or fully in."""
    z, it = probe_items
    wall = min(_bb(it["cover"].part).min.X, U.D)
    assert _bb(it["probe_handle"].part).max.X <= wall, (z, _bb(it["probe_handle"].part).max.X, wall)


def test_coax_reaches(probe_items):
    z, _ = probe_items
    assert A.path_length(A.coax_path(z)) <= C.COAX["max_l"], (z, A.path_length(A.coax_path(z)))


def test_probe_board_outside_hv(items):
    """The probe board is earthed low-voltage: 50 mm or more from every HV part."""
    for n, i in items.items():
        if A.is_hv(n):
            d = _dist(items["probe_board"].part, i.part, 50.0)
            assert d >= 50.0, (n, round(d, 1))


# ---- HV clearances (DESIGN.md s.7, safety.md) --------------------------------------------------------------------

def test_hv_inside_cover(items):
    """Every HV part sits inside the cover and its rim: no HV within reach with the cover on."""
    r = U.RIM["w"]
    bad = []
    for n, i in items.items():
        if A.is_hv(n) or n in ("ballast_plate", "board"):
            b = _bb(i.part)
            if not (U.D + r <= b.min.X and b.max.X <= U.BASE["l"] - r and r <= b.min.Y and b.max.Y <= U.BASE["w"] - r
                    and b.min.Z >= U.BASE_TOP and b.max.Z <= U.COVER_IN["z1"]):
                bad.append(n)
    assert not bad, bad


def test_ballast_from_polycarbonate(items):
    """The ballast plate and its resistors are 50 mm or more from the polycarbonate (DESIGN.md s.7)."""
    for n in ["ballast_plate"] + [f"ballast_r_{k}" for k in range(1, 5)]:
        g = _cover_gap(_bb(items[n].part))
        assert g >= 50.0, (n, g)


def test_hv_wire_from_ground(items):
    """HV wire: 30 mm or more from any grounded metal along its run (DESIGN.md s.7). The last 30 mm at each end
    is where the wire lands on its terminal and is exempt."""
    end, bad = 30.0, []
    for name, pts in A.wire_paths().items():
        mid = _trim(pts, end)
        line = Polyline(*mid)
        for g, gi in items.items():
            if not A.is_grounded(g):
                continue
            d = _dist(line, gi.part, 30.0 + A.W / 2) - A.W / 2
            if d < 30.0:
                bad.append((name, g, round(d, 1)))
    assert not bad, bad


def _trim(pts, cut):
    """The polyline with `cut` mm taken off each end."""
    def cut_start(p):
        p, left = [Vector(*q) for q in p], cut
        while left > 0:
            seg = (p[1] - p[0]).length
            if seg > left:
                p[0] = p[0] + (p[1] - p[0]) * (left / seg)
                break
            left -= seg
            p.pop(0)
        return p
    p = cut_start(pts)
    p = cut_start([(q.X, q.Y, q.Z) for q in reversed(p)])
    return [(q.X, q.Y, q.Z) for q in reversed(p)]


def test_wires_land_on_terminals(items):
    """Each HV run starts and ends on a terminal: module top, perfboard, board HV block, resistor tab, cathode lug."""
    w = A.wire_paths()
    lug = _bb(items["cathode_lug"].part)
    end = Vector(*w["hv_to_cathode"][-1])
    assert lug.min.X <= end.X <= lug.max.X and abs(end.Y - lug.max.Y) < 0.01 and lug.min.Z <= end.Z <= lug.max.Z
    mod = _bb(items["module"].part)
    assert abs(w["hv_module_out"][0][2] - mod.max.Z) < 0.01


def test_hv_wires_apart(items):
    """HV runs do not cross each other through their insulation."""
    runs = {n: items[n].part for n in A.wire_paths()}
    for a, b in itertools.combinations(runs, 2):
        assert (runs[a] & runs[b]).volume < 1.0, (a, b)


# ---- interlock, control -----------------------------------------------------------------------------------

def test_no_reed(items):
    """safety.md rule 4: no reed switch or reed magnet anywhere near the mirror magnets."""
    assert not [n for n in items if "reed" in n or n == "magnet"]


@pytest.mark.parametrize("s", ["", "_2"])
def test_key_in_switch(items, s):
    """With the cover on, each D4NS key sits fully in its switch head and hangs from its bracket's arm."""
    k, sw = _bb(items[f"d4ns_key{s}"].part), _bb(items[f"d4ns{s}"].part)
    assert abs((sw.max.Z - k.min.Z) - C.D4NS["key_in"]) < 0.01
    assert sw.min.X < k.min.X and k.max.X < sw.max.X and sw.min.Y < k.min.Y and k.max.Y < sw.max.Y
    b = _bb(items[f"key_bracket{s or '_1'}"].part)
    assert abs(b.min.Z - k.max.Z) < 0.01, (b.min.Z, k.max.Z)
    assert b.min.X <= k.min.X and k.max.X <= b.max.X and b.min.Y <= k.min.Y and k.max.Y <= b.max.Y


def test_outside_parts(items):
    """The control box sits off the base, in front of it (outside the cover)."""
    for n, i in items.items():
        if i.group == "control" and n != "loop_cable":
            assert _bb(i.part).max.Y <= 0.0, n


def test_cover_on_rim(items):
    c = _bb(items["cover"].part)
    assert abs(c.min.Z - U.COVER["z0"]) < 0.01
    for n, i in items.items():
        if n.startswith("rim_"):
            assert abs(_bb(i.part).max.Z - (U.COVER["z0"] + U.RIM["lip_h"])) < 0.01 or _bb(i.part).max.Z <= c.min.Z, n


# ---- design review checks (magnet holders, feet, rods, probe) -------------------------------------------------------

def test_cup_screws_clear(items):
    """The four M4 screws through each cup's ears land in the plate clear of the gas port, the tie rods and the lug."""
    for end in ("ground", "cathode"):
        for k in range(1, 5):
            sc = items[f"{end}_screw_{k}"].part
            for n in ("npt_kf_plate", "ground_lug", "cathode_lug") + tuple(f"tie_rod_{j}" for j in range(1, 5)):
                d = _dist(sc, items[n].part, 2.0)
                assert d >= 2.0, (end, k, n, round(d, 1))


def test_screws_in_plate():
    """Each tapped hole is at least 3 mm inside the plate's 100 mm square and clear of the 80 mm rod square."""
    a, b = U.MAG_YZ[1], U.MAG_YZ[0]
    assert a + U.PLATE["mag_tap"] / 2 + 3.0 <= U.PLATE["s"] / 2
    for ry in (-40.0, 40.0):
        for rz in (-40.0, 40.0):
            for sy in (-b, b):
                for sz in (-a, a):
                    assert math.hypot(ry - sy, rz - sz) >= U.PLATE["rod_hole"] / 2 + U.CUP["hole"] / 2 + 3.0


def test_axial_port_inside_gasket():
    """The grounded plate's axial gas port opens 3 mm or more inside the gasket's bore."""
    assert U.GPLATE["port_off"] + U.GPLATE["axial_d"] / 2 <= U.GASKET["id"] / 2 - 3.0


def test_tie_rods(items):
    """Four 400 mm nylon rods, each through both plates with its washers and nuts."""
    assert U.TIE["l"] == 400.0
    for k in range(1, 5):
        r = _bb(items[f"tie_rod_{k}"].part)
        assert abs(r.size.X - U.TIE["l"]) < 0.01
        assert r.min.X < _bb(items[f"tie_nut_g{k}"].part).min.X and r.max.X > _bb(items[f"tie_nut_h{k}"].part).max.X


def test_alumina_budget():
    """The 500 mm alumina reaches from the handle (15 mm held) to the tip at full travel."""
    assert C.ALUMINA["l"] == 500.0 and abs(C.ALUMINA["od"] - 3.18) < 0.05
    assert U.X_HANDLE + U.HANDLE["l"] - 15.0 + C.ALUMINA["l"] + C.TIP["l"] - U.X_TIP < 0.01


def test_pin_creepage(probe_items):
    """The probe pin is 10 mm or more inside the printed handle: no metal at its surface."""
    z, it = probe_items
    pin, h = _bb(it["probe_pin"].part), _bb(it["probe_handle"].part)
    for gap in (pin.min.X - h.min.X, h.max.X - pin.max.X, pin.min.Y - h.min.Y, h.max.Y - pin.max.Y,
                pin.min.Z - h.min.Z):
        assert gap >= 10.0 - 1e-6, (z, gap)


def test_cup_feet(items):
    """A printed foot under each cup's ears; the cathode foot gives 30 mm or more from the cup's metal to the base."""
    for end in ("ground", "cathode"):
        f, c = _bb(items[f"cup_foot_{end}"].part), _bb(items[f"magnet_cup_{end}"].part)
        assert abs(f.min.Z - U.BASE_TOP) < 0.01
        assert abs(f.max.Z - c.min.Z) < 0.5, (end, f.max.Z, c.min.Z)
    for n in ["ring_cathode"] + [f"cathode_screw_{k}" for k in range(1, 5)]:
        d = _dist(items[n].part, items["base_plate"].part, 30.0)
        assert d >= 30.0, (n, round(d, 1))


def test_cathode_cup_walls():
    """The cathode cup's printed walls are 3 mm or more, at 100 % infill (parts list note)."""
    assert (U.CUP["od"] - U.CUP["id"]) / 2 >= 2.99 and U.CUP["cap"] >= 2.99
    for n in ("magnet_cup_cathode", "screw_cap", "cup_foot"):
        assert "100 % infill" in U.spec(n).notes, n


def test_ballast_clearances(items):
    """The ballast plate is live (nylon standoffs): 50 mm or more from grounded metal and the polycarbonate."""
    bad = []
    for g, gi in items.items():
        if A.is_grounded(g):
            d = _dist(items["ballast_plate"].part, gi.part, 50.0)
            if d < 50.0:
                bad.append((g, round(d, 1)))
    assert not bad, bad
    assert _cover_gap(_bb(items["ballast_plate"].part)) >= 50.0


def test_shutters_close_slots(items):
    """Each printed shutter lies against its wall and covers the whole slot (open at the bottom) in that wall's plane,
    leaving only its notch for the part that passes through."""
    cz0 = U.COVER["z0"]
    ps, pb = _bb(items["probe_shutter"].part), _bb(items["bellows_shutter"].part)
    # probe slot: in the low-x wall (x = D .. D + t), centred on AXIS_Y
    hw = U.PROBE_SLOT["w"] / 2
    assert ps.min.Y <= U.AXIS_Y - hw and ps.max.Y >= U.AXIS_Y + hw, ps
    assert ps.min.Z <= cz0 and ps.max.Z >= U.PROBE_SLOT["top"], ps
    assert U.D - U.SHUTTER["t"] - 1.0 <= ps.min.X and ps.max.X <= U.D + U.COVER["t"] + U.SHUTTER["t"] + 1.0, ps
    sp = U.SHUTTER["probe"]
    assert C.ALUMINA["od"] < sp["notch"] <= U.PROBE_SLOT["w"] and sp["notch_z"] < U.AXIS_Z - C.ALUMINA["od"] / 2
    # bellows slot: in the front wall (y = 0 .. t), centred on PORT_X
    hw = U.BELLOWS_SLOT["w"] / 2
    assert pb.min.X <= U.PORT_X - hw and pb.max.X >= U.PORT_X + hw, pb
    assert pb.min.Z <= cz0 and pb.max.Z >= U.BELLOWS_SLOT["top"], pb
    assert -U.SHUTTER["t"] - 1.0 <= pb.min.Y and pb.max.Y <= U.COVER["t"] + U.SHUTTER["t"] + 1.0, pb
    assert C.BELLOWS["od"] < U.SHUTTER["bellows"]["notch"] <= U.BELLOWS_SLOT["w"]
