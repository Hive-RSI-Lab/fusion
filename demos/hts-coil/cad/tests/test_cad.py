"""Geometry checks on the placed assembly. Run: ./build.sh (or mech python -m pytest -q tests)."""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hts_cad import assembly as A, catalog as C, custom as U  # noqa: E402

# Pairs that touch or nest by design; everything else must not overlap.
ALLOWED = {frozenset((f"hs_rod_{k}", "heatsink")): "rod through a 4.5 mm hole drilled in the heatsink base"
           for k in range(4)}
# Field model (DESIGN.md s.1): Hall element to coil mid-plane, mm
HALL_DIST = {"ni": 30.2, "ins": 31.4}


def _items(coil):
    return {i.name: i for i in A.build(coil)}


@pytest.fixture(scope="module", params=["ni", "ins"])
def items(request):
    return request.param, _items(request.param)


def _bb(p):
    return p.bounding_box()


def test_all_valid(items):
    _, it = items
    bad = [n for n, i in it.items() if not i.part.is_valid or i.part.volume <= 0]
    assert not bad, bad


def test_no_interference(items):
    _, it = items
    names = list(it)
    boxes = {n: _bb(it[n].part) for n in names}
    hits = []
    for a, b in itertools.combinations(names, 2):
        if frozenset((a, b)) in ALLOWED:
            continue
        ba, bb = boxes[a], boxes[b]
        if (ba.max.X < bb.min.X or bb.max.X < ba.min.X or ba.max.Y < bb.min.Y or bb.max.Y < ba.min.Y
                or ba.max.Z < bb.min.Z or bb.max.Z < ba.min.Z):
            continue
        v = (it[a].part & it[b].part).volume
        if v > 1.0:
            hits.append((a, b, round(v, 1)))
    assert not hits, hits


def test_hall_distance(items):
    """The field model's Hall-to-mid-plane distance is what the parts give, to 1 mm."""
    coil, _ = items
    d = A.coil_z(coil)["mid"] - A.hall_element_z()
    assert abs(d - HALL_DIST[coil]) <= 1.0, (coil, round(d, 2))


def test_coil_on_axis_and_on_floor(items):
    coil, it = items
    b = _bb(it["winding"].part)
    assert abs(b.center().X) < 0.1 and abs(b.center().Y) < 0.1
    f = _bb(it[f"former_base_{coil}"].part)
    assert abs(f.min.Z - A.FLOOR) < 0.01


def test_foam_over_pocket():
    """At least 25 mm of XPS between the LN2 and the Hall sensor (it must stay near room temperature)."""
    assert A.FLOOR - A.POCKET_TOP >= 25.0


def test_lid_vents():
    """The lid sits on spacers: a gap all round so boil-off gas escapes and nothing seals."""
    assert A.LID_Z - A.RIM >= 3.0


def test_reed_closes_with_lid(items):
    """Magnet within the reed's operate distance when the lid is on (catalog operate range, worst case)."""
    _, it = items
    gap = _bb(it["magnet"].part).min.Z - _bb(it["reed"].part).max.Z
    assert 0 < gap <= C.REED["operate"][0], gap
    assert abs(_bb(it["magnet"].part).center().X - _bb(it["reed"].part).center().X) < 0.1


def test_leads_leave_through_notch(items):
    """Both leads cross the rim inside the lid notch, so the lid sits down on its spacers."""
    _, it = items
    n = U.LID_NOTCH
    for k in range(2):
        b = _bb(it[f"lead_{k}"].part)
        assert b.max.Z <= A.LID_Z + n["depth"], b.max.Z
        assert abs(b.center().Y) + C.LEAD["od"] / 2 <= n["w"] / 2


def test_hot_parts_off_the_foam(items):
    """Power parts stay on the baseboard, clear of the XPS box by 40 mm (heat, and the foam is flammable)."""
    _, it = items
    box = _bb(it["xps_box"].part)
    for n, i in it.items():
        if i.group == "power":
            assert _bb(i.part).min.X >= box.max.X + 40, n


def test_on_baseboard(items):
    _, it = items
    pb = _bb(it["power_base"].part)
    for n, i in it.items():
        if i.group in ("power", "control"):
            b = _bb(i.part)
            assert pb.min.X <= b.min.X and b.max.X <= pb.max.X and pb.min.Y <= b.min.Y and b.max.Y <= pb.max.Y, n


def test_rods_between_fins():
    """Each heatsink rod passes between two fins with clearance."""
    h = C.HEATSINK
    pitch = (h["w"] - h["fin_t"]) / (h["fins"] - 1)
    for x, _ in A.ROD_XY:
        u = x - A.HS["x"]
        nearest = min(abs(u - (-h["w"] / 2 + h["fin_t"] / 2 + k * pitch)) for k in range(h["fins"]))
        assert nearest - h["fin_t"] / 2 - C.ROD["d"] / 2 >= 1.0, (x, nearest)


@pytest.mark.parametrize("name", [s.name for s in U.PARTS if s.printed])
def test_printable(name):
    from mech import printable
    r = printable.check(U.spec(name).build())
    assert all(v["ok"] for v in r.values()), {k: v for k, v in r.items() if not v["ok"]}


def test_spec_dims_resolved():
    for s in U.PARTS:
        for k, v in s.dims.items():
            assert isinstance(v, (int, float, str)), (s.name, k, v)
            if isinstance(v, str):
                assert not v.isidentifier(), (s.name, k, v)
