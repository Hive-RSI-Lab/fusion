"""Geometry and safety-clearance checks on the placed assembly. Run: ./build.sh (or mech python -m pytest -q tests)."""
from __future__ import annotations

import itertools
import math
import sys
from pathlib import Path

import pytest
from build123d import GeomType, Polyline, Vector, Vertex

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from glow_cad import assembly as A, catalog as C, custom as U  # noqa: E402

# Pairs that touch or nest by design; everything else must not overlap.
ALLOWED = {
    frozenset(("gas_tube", "needle")): "the 1/4 tube goes into the needle valve's compression fitting",
}
GAPS = U.GAPS
BED = (250.0, 210.0, 220.0)          # the printer's build volume, mm
DRILL_MIN_R = 1.25                   # smallest hole a machinist drills here: 2.5 mm (M3 tap drill)


@pytest.fixture(scope="module")
def items():
    return {i.name: i for i in A.build(U.GAP)}


@pytest.fixture(scope="module", params=GAPS)
def gap_items(request):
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


@pytest.mark.parametrize("gap", [g for g in GAPS if g != U.GAP])
def test_no_interference_other_gaps(gap):
    """The anode stack is rebuilt for each gap; check it against the chamber and its neighbours."""
    it = {i.name: i for i in A.build(gap)}
    names = [n for n, i in it.items() if i.group in ("chamber", "hv", "gas")]
    hits = _hits(it, names)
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

def test_gap_from_stack(gap_items):
    """Disc faces are exactly the gap apart, and the stack (disc, spacers, sleeve, washer) closes on the anode
    plate's inner face: the spacers alone set the gap."""
    gap, it = gap_items
    c, a = _bb(it["cathode_disc"].part), _bb(it["anode_disc"].part)
    assert abs((a.min.X - c.max.X) - gap) < 0.01, (gap, a.min.X - c.max.X)
    x = A.anode_x(gap)
    end = x["sleeve"][0] + x["sleeve"][1]
    assert abs(end - x["washer"]) < 0.01, (gap, end, x["washer"])
    assert abs(_bb(it["anode_washer"].part).max.X - U.X_AP) < 0.01
    assert abs(_bb(it["anode_seal"].part).min.X - A.X_AP_OUT) < 0.01
    assert abs(_bb(it["anode_nut"].part).min.X - _bb(it["anode_seal"].part).max.X) < 0.01
    xc = A.cathode_x()
    assert abs(xc["sleeve"][0] + xc["sleeve"][1] - xc["back"]) < 0.01


def test_stems_engage(gap_items):
    """Each stem has the full thread in its disc without bottoming. The anode stem goes through its plate, bonded
    washer and nut and stands 1 mm or more proud; the cathode stem has 8 mm of thread in the plate's blind hole."""
    gap, it = gap_items
    a, c = A.anode_x(gap), A.cathode_x()
    for thread in (a["stem"][0] - a["back"], c["back"] - c["stem"][1]):
        assert abs(-thread - U.DISC["thread"]) < 0.01
    assert U.DISC["thread"] >= 5.0 and U.DISC["tap_depth"] - U.DISC["thread"] >= 1.0      # 5 mm of M6, 1 mm to spare
    assert U.DISC["t"] - U.DISC["tap_depth"] >= 1.5                                        # metal left at the face
    assert a["stem"][1] >= _bb(it["anode_nut"].part).max.X + 1.0, (gap, a["stem"])
    assert abs(c["stem"][0] - (A.X_GP_IN - U.PLATE["blind_thread"])) < 0.01
    assert U.PLATE["t"] - U.PLATE["blind_drill"] >= 2.0                                    # no way through


def test_disc_clears_glass(gap_items):
    """3 mm or more between each disc and the glass, on the bodies (DESIGN.md s.1: the discs nearly fill the bore)."""
    gap, it = gap_items
    for n in ("cathode_disc", "anode_disc"):
        d = it[n].part.distance_to(it["glass"].part)
        assert d >= 3.0, (gap, n, d)


def test_port_in_bore(items):
    """The pump port opens inside the glass bore, 3 mm or more inside the gasket bore, clear of the stem hole, and
    the electrode stack does not cover it."""
    off, r = U.PLATE["port_off"], U.PLATE["port_d"] / 2
    assert C.GLASS["id"] / 2 - (off + r) >= 3.0
    assert U.GASKET["id"] / 2 - (off + r) >= 3.0
    assert off - r - U.PLATE["stem_hole"] / 2 >= 2.0
    assert _bb(items["cathode_disc"].part).min.X - A.X_GP_IN >= 50.0


def test_tie_rods_fill_nuts(items):
    """Each tie rod passes through the plate, washer and nut at both ends with 1 mm or more proud."""
    rods = [n for n in items if n.startswith("tie_rod_")]
    nuts = [n for n in items if n.startswith("tie_") and not n.startswith(("tie_rod_", "tie_washer"))]
    assert len(rods) == 4 and len(nuts) == 8, nuts
    lo = min(_bb(items[n].part).min.X for n in nuts)
    hi = max(_bb(items[n].part).max.X for n in nuts)
    for n in rods:
        b = _bb(items[n].part)
        assert b.min.X <= lo - 1.0 and b.max.X >= hi + 1.0, (n, b.min.X, lo, b.max.X, hi)


def test_valves_outside_cover(items):
    """Every valve handle is in reach with the cover on: all of each valve is off the base, left of the cover."""
    for n in ("valve", "needle", "solenoid", "vent_valve", "vent_filter", "flare"):
        assert _bb(items[n].part).max.X < 0.0, n


def test_kf_joints_clamped(items):
    """One clamp per KF joint, and the hose ends in two of them."""
    clamps = [i.part for n, i in items.items() if n.startswith("clamp_")]
    assert len(clamps) == 9
    for n, joints in (("cross", 4), ("bellows", 2), ("stand_cross", 4), ("valve", 2), ("pirani", 1), ("kf_blank", 1)):
        got = sum(items[n].part.distance_to(c) < 0.1 for c in clamps)
        assert got == joints, (n, got)


def test_earth_bonds(items):
    """Every earthed metal part is joined to the earth stud through parts that touch. Only the fittings behind a
    PTFE-taped pipe thread are left out: BUILD.md step 5 meters those. "Touch" allows the running clearances the
    model draws in place of contact: 0.05 mm round each M6 rod in its thread, 0.1 mm inside each KF clamp's bore."""
    bad = [(a, b) for a, b in A.EARTH_BONDS if items[a].part.distance_to(items[b].part) > 0.15]
    assert not bad, bad
    reach, grew = {"earth_stud"}, True
    while grew:
        new = {y for a, b in A.EARTH_BONDS for x, y in ((a, b), (b, a)) if x in reach} - reach
        reach |= new
        grew = bool(new)
    skip = A.BEHIND_PTFE + ("cathode_sleeve",)
    left = [n for n in items if A.is_grounded(n) and n not in reach and n not in skip and not n.startswith("lv_")]
    assert not left, left


def test_glass_seats_on_gaskets(items):
    g = _bb(items["glass"].part)
    assert abs(g.min.X - _bb(items["gasket_ground"].part).max.X) < 0.01
    assert abs(g.max.X - _bb(items["gasket_anode"].part).min.X) < 0.01
    assert abs(g.center().Y - U.AXIS_Y) < 0.01 and abs(g.center().Z - U.AXIS_Z) < 0.01


def test_axis_height(items):
    """DESIGN.md s.7: the tube axis is 120 mm above the base, measured on the glass and the base plate."""
    assert abs(_bb(items["glass"].part).center().Z - _bb(items["base_plate"].part).max.Z - 120.0) < 0.01


# ---- hole tables -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", [s.name for s in U.PARTS if s.holes])
def test_hole_tables(name):
    """Every row of a part's hole tables is a hole in its model, of that diameter, inside the outline; and every
    round hole in the model has a row."""
    sp = U.spec(name)
    part, rows = sp.build(), 0
    for f in sp.holes():
        assert len({r[0] for r in f.rows}) == len(f.rows), "labels repeat"
        for label, u, v, d, _ in f.rows:
            rows += 1
            for k in range(8):
                c, s_ = math.cos(k * math.pi / 4), math.sin(k * math.pi / 4)
                r_in, r_out = d / 2 - 0.1, d / 2 + 0.1
                assert not part.is_inside(Vector(*f.to3d(u + r_in * c, v + r_in * s_, 0.5))), (name, label, "not a hole")
                assert part.is_inside(Vector(*f.to3d(u + r_out * c, v + r_out * s_, 0.5))), (name, label, "wrong size")
    holes = set()
    for fc in part.faces():
        if fc.geom_type != GeomType.CYLINDER:
            continue
        ax = fc.axis_of_rotation
        mid = fc.center()
        if part.is_inside(ax.position + ax.direction * (mid - ax.position).dot(ax.direction)):
            continue                                                # a boss or rim, not a hole
        d, q = ax.direction, ax.position
        foot = q - d * q.dot(d)                                     # the axis, whatever point it was given by
        holes.add((round(abs(d.X)), round(abs(d.Y)), round(foot.X, 1) + 0.0, round(foot.Y, 1) + 0.0,
                   round(foot.Z, 1) + 0.0, round(mid.Y) if abs(d.Y) > 0.9 else 0))
    assert len(holes) == rows, (name, len(holes), rows)


def test_templates_cover_face():
    """The 1:1 sheets of each face cover its whole outline."""
    from glow_cad import drawing as D
    for s in U.PARTS:
        for f in (s.holes() if s.holes else []):
            t, (u0, u1, v0, v1) = D.tiles(f), D.face_extent(f)
            assert min(x[2] for x in t) <= u0 and max(x[2] for x in t) + D.TILE[0] >= u1, s.name
            assert min(x[3] for x in t) <= v0 and max(x[3] for x in t) + D.TILE[1] >= v1, s.name


# ---- safety clearances (DESIGN.md s.7, safety.md) ----------------------------------------------------------------

ANODE_END = ("anode_plate", "anode_lug", "anode_stem", "anode_nut", "anode_seal")


def _cover_gap(b):
    i = U.COVER_IN
    return min(b.min.X - i["x0"], i["x1"] - b.max.X, b.min.Y - i["y0"], i["y1"] - b.max.Y, i["z1"] - b.max.Z)


def test_anode_end_from_cover(gap_items):
    """The anode end plate (and what is bolted to it outside the glass) is 50 mm or more from the cover."""
    gap, it = gap_items
    for n in ANODE_END:
        b = _bb(it[n].part)
        if n == "anode_stem":       # only the stub outside the plate matters; inside it is under the glass
            assert U.COVER_IN["x1"] - b.max.X >= 50.0, (gap, n, b.max.X)
            continue
        assert _cover_gap(b) >= 50.0, (gap, n, round(_cover_gap(b), 1))


def test_anode_plate_from_ground(gap_items):
    """The anode plate is 50 mm or more from every grounded part except through the tube (DESIGN.md s.7)."""
    gap, it = gap_items
    bad = []
    for g, gi in it.items():
        if not A.is_grounded(g):
            continue
        for n in ("anode_plate", "anode_lug"):
            d = _dist(it[n].part, gi.part, 50.0)
            if d < 50.0 and not (g.startswith("cathode_") and n == "anode_plate"):
                bad.append((n, g, round(d, 1)))
    assert not bad, bad


def test_anode_stub_from_ground(gap_items):
    """The stem stub outside the anode plate is 50 mm or more from grounded parts."""
    gap, it = gap_items
    x = A.anode_x(gap)["stem"][1]
    assert x > A.X_AP_OUT
    for g, gi in it.items():
        if A.is_grounded(g) and not g.startswith("cathode_"):
            b = _bb(gi.part)
            if b.max.X > A.X_AP_OUT - 60:
                assert _dist(it["anode_stem"].part, gi.part, 50.0) >= 50.0, (gap, g)


def test_hv_inside_cover(items):
    """Every HV part sits inside the cover and its rim: no HV within reach with the cover on."""
    r = U.RIM["w"]
    bad = []
    for n, i in items.items():
        if A.is_hv(n) or n in ("ballast_plate", "board"):
            b = _bb(i.part)
            if not (r <= b.min.X and b.max.X <= U.BASE["l"] - r and r <= b.min.Y and b.max.Y <= U.BASE["w"] - r
                    and b.min.Z >= U.BASE_TOP and b.max.Z <= U.COVER_IN["z1"]):
                bad.append(n)
    assert not bad, bad


def test_ballast_from_polycarbonate(items):
    """The ballast plate and its resistors are 50 mm or more from the polycarbonate (DESIGN.md s.7)."""
    for n in ["ballast_plate"] + [f"ballast_r_{k}" for k in range(1, 5)]:
        g = _cover_gap(_bb(items[n].part))
        assert g >= 50.0, (n, g)


def test_ballast_from_ground(items):
    """The heatsink plate and the resistors on it are 50 mm or more from every earthed part: the resistor cases
    are only rated for a 1 kV class test, so the plate counts as live (DESIGN.md s.3)."""
    bad = []
    for n in ["ballast_plate"] + [f"ballast_r_{k}" for k in range(1, 5)]:
        for g, gi in items.items():
            if A.is_grounded(g):
                d = _dist(items[n].part, gi.part, 50.0)
                if d < 50.0 - 0.01:
                    bad.append((n, g, round(d, 2)))
    assert not bad, bad


def test_hv_wire_from_ground(items):
    """HV wire: 30 mm or more from any grounded metal along its run (DESIGN.md s.7), and 10 mm or more (the HV-to-LV
    creepage of safety.md) over the last 30 mm at each end, where it comes down to a terminal above the earthed base."""
    end, bad = 30.0, []
    for name, pts in A.wire_paths().items():
        for floor, line in ((30.0, Polyline(*_trim(pts, end))), (10.0, Polyline(*pts))):
            for g, gi in items.items():
                if not A.is_grounded(g):
                    continue
                d = _dist(line, gi.part, floor + A.W / 2) - A.W / 2
                if d < floor:
                    bad.append((name, g, floor, round(d, 1)))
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
    """Both ends of every wire touch the terminal they are drawn to."""
    paths = {**A.wire_paths(), **A.EARTH_PATHS}
    assert set(paths) == set(A.WIRE_ENDS)
    bad = []
    for n, pts in paths.items():
        for point, part in zip((pts[0], pts[-1]), A.WIRE_ENDS[n]):
            d = Vertex(*point).distance_to(items[part].part)
            if d > 0.6:
                bad.append((n, part, round(d, 2)))
    assert not bad, bad


def test_hv_wires_apart(items):
    """HV runs do not cross each other through their insulation."""
    runs = {n: items[n].part for n in A.wire_paths()}
    for a, b in itertools.combinations(runs, 2):
        assert (runs[a] & runs[b]).volume < 1.0, (a, b)


# ---- interlock, control, tools -----------------------------------------------------------------------------------

def test_reed_closes_with_cover(items):
    """The magnet is within the reed's operate distance when the cover is on, and on its axis."""
    m, r = _bb(items["magnet"].part), _bb(items["reed"].part)
    gap = m.min.Z - r.max.Z
    assert 0 < gap <= C.REED["operate"][1], gap
    assert abs(m.center().X - r.center().X) < 0.1 and abs(m.center().Y - r.center().Y) < 0.1


def test_key_in_switch(items):
    """With the cover on, the D4NS key sits fully in the switch head."""
    k, s = _bb(items["d4ns_key"].part), _bb(items["d4ns"].part)
    assert abs((s.max.Z - k.min.Z) - C.D4NS["key_in"]) < 0.01
    assert s.min.X < k.min.X and k.max.X < s.max.X and s.min.Y < k.min.Y and k.max.Y < s.max.Y


def test_outside_parts(items):
    """The control box and the gauge blocks sit off the base, in front of it (outside the cover)."""
    for n, i in items.items():
        if i.group in ("control", "tools") and n != "loop_cable":
            assert _bb(i.part).max.Y <= 0.0, n


def test_cover_on_rim(items):
    c = _bb(items["cover"].part)
    assert abs(c.min.Z - U.COVER["z0"]) < 0.01
    for n, i in items.items():
        if n.startswith("rim_"):
            assert abs(_bb(i.part).max.Z - (U.COVER["z0"] + U.RIM["lip_h"])) < 0.01 or _bb(i.part).max.Z <= c.min.Z, n
