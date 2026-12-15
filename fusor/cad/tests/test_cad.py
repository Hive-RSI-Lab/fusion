"""Geometry checks on the placed assembly. Run: ./build.sh (or mech python -m pytest -q tests)."""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fusor_cad import assembly as A, catalog as C, custom as U  # noqa: E402

# Pairs that touch or nest by design (weld, press or bolted fit); everything else must not overlap.
ALLOWED = {
    frozenset(("stalk_rod", "grid")): "rod end spot-welded into the grid's top node",
}
CLEAR_HV_TO_WALL = 20.0      # mm, cathode parts to the grounded chamber (glow and arc margin)
AIR_GAP_TERMINAL = 100.0     # mm, air-side HV terminal to any grounded part (about 1 mm/kV x 2.5 margin)


@pytest.fixture(scope="module")
def items():
    return {i.name: i for i in A.build()}


def _bb(p):
    return p.bounding_box()


def test_all_valid(items):
    bad = [n for n, i in items.items() if not i.part.is_valid or i.part.volume <= 0]
    assert not bad, bad


def test_grid_centred(items):
    """Sphere centred on the chamber centre (the weld tab only adds height above the top pole)."""
    b = _bb(items["grid"].part)
    R = (U.GRID["d"] + U.GRID["wire"]) / 2
    assert abs(b.center().X) < 1 and abs(b.center().Y) < 1, b.center()
    assert abs(b.min.Z + R) < 1, b.min.Z


def test_cathode_clear_of_chamber(items):
    chamber = [i.part for i in items.values() if i.group == "chamber"]
    for n in ("grid", "stalk_rod", "coupler"):
        d = min(items[n].part.distance_to(w) for w in chamber)
        assert d >= CLEAR_HV_TO_WALL, (n, round(d, 1))


def test_no_interference(items):
    names = list(items)
    boxes = {n: _bb(items[n].part) for n in names}
    hits = []
    for a, b in itertools.combinations(names, 2):
        if frozenset((a, b)) in ALLOWED:
            continue
        ba, bb = boxes[a], boxes[b]
        if (ba.max.X < bb.min.X or bb.max.X < ba.min.X or ba.max.Y < bb.min.Y or bb.max.Y < ba.min.Y
                or ba.max.Z < bb.min.Z or bb.max.Z < ba.min.Z):
            continue
        v = (items[a].part & items[b].part).volume
        if v > 1.0:
            hits.append((a, b, round(v, 1)))
    assert not hits, hits


def test_hv_terminal_air_gap(items):
    """Air-side terminal and pin (top of the feedthrough) to every grounded part."""
    hv = items["hv_pin"].part
    top = A.hv_terminal_top()
    # only the part of the pin above the collar base is in air
    from build123d import Box, Pos
    air = hv & (Pos(0, 0, A.S["terminal"]) * Box(200, 200, 400, align=(U.CB)))
    assert air.volume > 0
    grounded = [i.part for i in items.values()
                if i.potential == "ground" and i.name not in ("hv_feedthrough",)]
    d = min(air.distance_to(g) for g in grounded)
    assert d >= AIR_GAP_TERMINAL, round(d, 1)
    assert top > A.S["terminal"]


def test_inside_cage(items):
    c = U.CAGE
    for n, i in items.items():
        if i.group in ("hv", "tank", "chamber", "port", "pump", "detector"):
            b = _bb(i.part)
            assert c["x0"] <= b.min.X and b.max.X <= c["x1"], (n, b.min.X, b.max.X)
            assert -c["y"] / 2 <= b.min.Y and b.max.Y <= c["y"] / 2, (n, b.min.Y, b.max.Y)
            assert b.max.Z <= A.FLOOR + c["h"], (n, b.max.Z)


def test_controller_outside_cage(items):
    b = _bb(items["encl_base"].part)
    assert b.max.Y < -U.CAGE["y"] / 2


def test_bushing_creepage():
    # 280 mm: 7 mm/kV at 40 kV, still 5.8 mm/kV at the 48 kV most the trip is ever set to
    assert U.tank_creepage() >= 250.0


def test_tank_fits_boards():
    """boards.md: tank inside at least 650 x 290 x 240, oil 215 deep (40.5 L gross, ~38.7 L to fill, three 20 L
    drums), >= 25 mm head space, bushing above the cathode node with its inner end submerged."""
    t = U.TANK
    assert t["l"] >= 650 and t["w"] >= 290 and t["h"] >= 240, t
    assert t["h"] - t["oil"] >= 25, "head space"
    litres = t["l"] * t["w"] * t["oil"] / 1e6
    assert 25 <= litres <= 45, litres                      # three 20 L drums hold 60 L
    assert t["oil"] >= 215, "boards.md: HV items 60 up on standoffs need 215 of oil"
    assert U.bushing_immersion() >= 20, U.bushing_immersion()
    # bushing centre over the node (570, 95) region, within 30 mm of boards.md's (590, 115)
    bx, by = t["l"] / 2 + t["bush_x"], t["w"] / 2 + t["bush_y"]
    assert abs(bx - 590) <= 30 and abs(by - 115) <= 30, (bx, by)
    # bushing base sits wholly on the lid, inside the tank walls
    r = U.BUSHING["base"] / 2
    assert abs(t["bush_x"]) + r <= t["l"] / 2 and abs(t["bush_y"]) + r <= t["w"] / 2


def test_shielding_present(items):
    """The X-ray controls safety.md s.3.5 says are modelled in the CAD."""
    for n in ("lead_glass", "ft_collar_lead", "turbo_band"):
        assert n in items and items[n].part.volume > 0, n
    # lead glass covers the viewport's clear aperture
    assert _bb(items["lead_glass"].part).size.Y >= C.cf("2.75")["od"] - 1


def test_metal_earthed(items):
    """Every metal part that can be touched is at ground: chamber, stand, cage, tank, shields."""
    for i in items.values():
        if i.group in ("chamber", "cage", "stand", "tank") and i.potential != "insulator":
            assert i.potential == "ground", (i.name, i.potential)
    for n in ("ft_collar", "ft_collar_lead", "turbo_band", "camera_hood", "tank_body", "tank_lid"):
        assert items[n].potential == "ground", n


def test_hv_inside_earthed_barrier(items):
    """Nothing at HV potential reaches beyond the cage or the earthed chamber."""
    c = U.CAGE
    for i in items.values():
        if i.potential == "hv":
            b = _bb(i.part)
            assert c["x0"] < b.min.X and b.max.X < c["x1"] and abs(b.min.Y) < c["y"] / 2 and abs(b.max.Y) < c["y"] / 2, i.name


@pytest.mark.parametrize("name", ["encl_base", "encl_lid"])
def test_printable(name):
    from mech import printable
    r = printable.check(U.spec(name).build())
    assert all(v["ok"] for v in r.values()), r


def test_spec_dims_resolved():
    for s in U.PARTS:
        for k, v in s.dims.items():
            if isinstance(v, str) and v.isidentifier() and v.isupper():
                assert getattr(U, v, 0) > 0, (s.name, k, v)
