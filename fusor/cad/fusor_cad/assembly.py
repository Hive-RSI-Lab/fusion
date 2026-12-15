"""The whole fusor, placed in one frame.

Frame: chamber centre at the origin (x, y, z = 0), floor at z = -H_CENTRE.
Arms of the cross: +Z HV feedthrough, -Z turbo, +X viewport + camera,
-X gauge tee, +Y D2 leak valve, -Y blank + He-3 moderator outside.
The cage door is on the -Y face.

`build()` returns a list of Item: name, Part (placed), group, potential.
group: chamber / port / hv / stand / cage / tank / control / detector.
potential: "hv" (cathode side), "ground", "insulator" or "none".
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Part, Pos, Rot

from . import bought as B
from . import catalog as C
from . import custom as U

A = C.CROSS["a"]
T_RED = C.REDUCER["6.00-2.75"]["t"]
T275 = C.cf("2.75")["t"]
FLOOR = -U.H_CENTRE


@dataclass
class Item:
    name: str
    part: Part
    group: str
    potential: str = "ground"
    bought: bool = True


def on_arm(arm: str, part: Part, dist: float) -> Part:
    """Place a part built along +z onto an arm, its z = 0 face at `dist` from the centre."""
    return B.ROT_OUT[arm] * Pos(0, 0, dist) * part


def stack() -> dict:
    """Key heights along the +Z (HV) stack, chamber frame."""
    ft_face = A + T_RED                                  # feedthrough flange, chamber side
    pin_tip = ft_face + (-C.HVFT["vac_len"] - C.HVFT["pin_vac"])
    cpl_top = pin_tip + U.COUPLER["len"] / 2             # pin goes half the coupler deep
    cpl_bot = cpl_top - U.COUPLER["len"]
    rod_top = cpl_bot + U.COUPLER["len"] / 2
    rod_bot = U.GRID["d"] / 2 - 1.0                      # bottom of the grid's top tab
    sleeve_bot = U.GRID["d"] / 2 + 8.0                   # glow stays on the grid: bare rod only 8 mm
    terminal = ft_face + T275 + C.HVFT["air_len"]         # base of the air-side terminal
    return dict(ft_face=ft_face, pin_tip=pin_tip, cpl_top=cpl_top, cpl_bot=cpl_bot,
                rod_top=rod_top, rod_bot=rod_bot, rod_len=rod_top - rod_bot,
                sleeve_bot=sleeve_bot, sleeve_top=cpl_bot, sleeve_len=cpl_bot - sleeve_bot,
                terminal=terminal, collar_base=ft_face + T275)


S = stack()
U.STALK_LEN = round(S["rod_len"], 1)
U.SLEEVE_LEN = round(S["sleeve_len"], 1)

TANK_AT = (560.0, 0.0)          # tank centre on the floor (x, y)
TANK_ROT = 90.0                 # tank length along world Y (T1 end toward the door, -Y): 650 + flanges fits the 900 cage
                                # depth, not the 600 mm between the stand and the +X panel
ENCL_AT = (560.0, -U.CAGE["y"] / 2 - 2 * U.CAGE["mesh_t"] - 1.0, 1150.0 + FLOOR)   # outside the -Y face, by the door


def build() -> list[Item]:
    it: list[Item] = []
    add = lambda *a, **k: it.append(Item(*a, **k))

    # ---- chamber and ports
    add("cross", B.six_way_cross(), "chamber")
    for arm in ("+Z", "+X", "-X", "+Y"):
        add(f"reducer{arm}", on_arm(arm, B.reducer("6.00-2.75"), A), "chamber")
    add("reducer-Z", on_arm("-Z", B.reducer("6.00-4.50"), A), "chamber")
    add("blank-Y", on_arm("-Y", B.blank("6.00"), A), "chamber")

    ft, pin, _ = B.hv_feedthrough()
    add("hv_feedthrough", on_arm("+Z", ft, S["ft_face"]), "hv", "insulator")
    add("hv_pin", on_arm("+Z", pin, S["ft_face"]), "hv", "hv")
    add("ft_collar", Pos(0, 0, S["collar_base"]) * U.ft_collar(), "hv", "ground", False)
    add("ft_collar_lead", Pos(0, 0, S["collar_base"]) * U.ft_collar_lead(), "hv", "ground", False)
    add("coupler", Pos(0, 0, S["cpl_bot"]) * U.coupler(), "hv", "hv", False)
    add("stalk_rod", Pos(0, 0, S["rod_bot"]) * U.stalk_rod(S["rod_len"]), "hv", "hv", False)
    add("stalk_sleeve", Pos(0, 0, S["sleeve_bot"]) * U.stalk_sleeve(S["sleeve_len"]), "hv", "insulator", False)
    add("grid", U.grid(), "hv", "hv", False)

    d = A + T_RED
    add("viewport", on_arm("+X", B.viewport(), d), "port")
    d += C.VIEWPORT["height"]
    add("lead_glass", on_arm("+X", B.cf_flange("2.75", None, t=C.LGS["t"]), d), "port")
    d += C.LGS["t"]
    add("camera_hood", on_arm("+X", U.camera_hood(), d), "port", "ground", False)

    d = A + T_RED
    tee_at = B.ROT_OUT["-X"] * Pos(0, 0, d)
    add("gauge_tee", tee_at * B.tee275(), "port")
    end = 2 * C.TEE275["a"]
    add("kf16_pirani", tee_at * Pos(0, 0, end) * B.kf16_adapter(), "port")
    add("pirani", tee_at * Pos(0, 0, end + C.KF16["len_cf"]) * B.gauge("pirani"), "port")
    br = tee_at * Pos(C.TEE275["a"], 0, C.TEE275["a"]) * Rot(0, 90, 0)   # branch face, pointing up
    add("kf16_cdg", br * B.kf16_adapter(), "port")
    add("cdg", br * Pos(0, 0, C.KF16["len_cf"]) * B.gauge("cdg"), "port")

    add("leak_valve", on_arm("+Y", B.leak_valve(), A + T_RED), "port")

    tz = A + C.REDUCER["6.00-4.50"]["t"]
    add("turbo", on_arm("-Z", B.turbo(), tz), "pump")
    add("turbo_band", on_arm("-Z", U.turbo_band(), tz + C.cf(C.TURBO["flange"])["t"] + 2.0), "pump", "ground", False)

    # ---- neutron detector: HDPE block beside the -Y blank, long axis along x, on the top plate
    m = U.MOD
    my = -(A + C.cf("6.00")["t"] + 10.0 + m["h"] / 2)
    mod = Pos(-m["l"] / 2, my, U.PLATE["top"] + m["w"] / 2) * Rot(0, 90, 0) * U.moderator()
    add("moderator", mod, "detector", "none", False)
    add("he3_tube", Pos(-m["l"] / 2 + (m["l"] - m["depth"]) + 2, my, U.PLATE["top"] + m["w"] / 2)
        * Rot(0, 90, 0) * B.he3_tube(), "detector")

    # ---- stand
    p = U.PLATE
    add("top_plate", Pos(0, 0, p["top"] - p["t"]) * U.top_plate(), "stand", "ground", False)
    for k, ang in enumerate((0, 90, 180, 270)):
        add(f"saddle{k + 1}", Rot(0, 0, ang) * Pos(U.SADDLE["r_at"], 0, p["top"]) * U.saddle(),
            "stand", "ground", False)
    off = p["w"] / 2 - U.LEG["w"] / 2
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        add(f"leg{i + 1}", Pos(sx * off, sy * off, FLOOR) * U.tslot(U.LEG_LEN), "stand", "ground", False)
    add("shelf", Pos(0, 0, FLOOR + U.SHELF["z"] - U.SHELF["t"]) * U.shelf(), "stand", "ground", False)
    add("rough_pump", Pos(0, 0, FLOOR + U.SHELF["z"]) * B.rough_pump(), "pump")

    # ---- cage: frame, mesh panels outside the frame, door
    c = U.CAGE
    w = U.LEG["w"]
    add("cage_frame", Pos(0, 0, FLOOR) * U.cage_frame(), "cage", "ground", False)
    L, Y, H, t = c["x1"] - c["x0"], c["y"], c["h"], c["mesh_t"]
    panels = {
        "panel+Y": Pos(c["x0"], Y / 2, FLOOR) * Rot(90, 0, 0) * Pos(0, 0, -t) * U.mesh_panel(L, H),
        "panel+X": Pos(c["x1"] + t, -Y / 2, FLOOR) * Rot(0, 0, 90) * Rot(90, 0, 0) * Pos(0, 0, -t) * U.mesh_panel(Y, H),
        "panel-X": Pos(c["x0"], -Y / 2, FLOOR) * Rot(0, 0, 90) * Rot(90, 0, 0) * Pos(0, 0, -t) * U.mesh_panel(Y, H),
        "panel_top": Pos(c["x0"], -Y / 2, FLOOR + H) * U.mesh_panel(L, Y),
    }
    dl = -c["door_w"] / 2 - w                 # left door post outer edge
    dr = c["door_w"] / 2 + w
    panels["panel-Y_left"] = Pos(c["x0"], -Y / 2 - t, FLOOR) * Rot(90, 0, 0) * Pos(0, 0, -t) * U.mesh_panel(dl - c["x0"], H)
    panels["panel-Y_right"] = Pos(dr, -Y / 2 - t, FLOOR) * Rot(90, 0, 0) * Pos(0, 0, -t) * U.mesh_panel(c["x1"] - dr, H)
    panels["panel-Y_over"] = Pos(dl, -Y / 2 - t, FLOOR + w + c["door_h"] + 5) * Rot(90, 0, 0) * Pos(0, 0, -t) \
        * U.mesh_panel(dr - dl, H - w - c["door_h"] - 5)
    for n, pp in panels.items():
        add(n, pp, "cage", "ground", False)
    add("door", Pos(-c["door_w"] / 2 + 3, -Y / 2 - t - 2 - 25, FLOOR + w) * U.door(), "cage", "ground", False)

    # ---- HV oil tank
    tx, ty = TANK_AT
    add("tank_body", Pos(tx, ty, FLOOR) * Rot(0, 0, TANK_ROT) * U.tank_body(), "tank", "ground", False)
    top = FLOOR + U.TANK["h"] + U.TANK["wall"]
    add("tank_lid", Pos(tx, ty, top) * Rot(0, 0, TANK_ROT) * U.tank_lid(), "tank", "ground", False)
    a = math.radians(TANK_ROT)
    bx = U.TANK["bush_x"] * math.cos(a) - U.TANK["bush_y"] * math.sin(a)
    by = U.TANK["bush_x"] * math.sin(a) + U.TANK["bush_y"] * math.cos(a)
    add("bushing", Pos(tx + bx, ty + by, top + U.TANK["lid_t"]) * Rot(0, 0, TANK_ROT) * U.bushing(), "tank", "insulator", False)

    # ---- controller enclosure, outside the cage on the door side
    ex, ey, ez = ENCL_AT
    base = Pos(ex, ey, ez) * Rot(90, 0, 0) * U.encl_base()
    add("encl_base", base, "control", "none", False)
    lid = Pos(ex, ey - U.ENCL["h"] - 3.0, ez) * Rot(-90, 0, 0) * U.encl_lid()
    add("encl_lid", lid, "control", "none", False)
    return it


def hv_terminal_top() -> float:
    return S["terminal"] + C.HVFT["pin_air"]
