"""The whole HTS-coil demo, placed in one frame.

Frame: millimetres, +Z up, the bench top at z = 0. The cryostat box is centred on
x = y = 0 with the coil axis on the z axis; the current leads leave over the +x
wall to the power baseboard, which lies on the bench at x 200..700. The reed
interlock is on the back (+y) wall.

`build(coil)` returns a list of Item: name, Part (placed), group, bought.
coil: "ni" (no-insulation) or "ins" (insulated); one coil sits in the box at a time.
group: cryostat / coil / sensor / lead / power / control.
"""
from __future__ import annotations

from dataclasses import dataclass

from build123d import Part, Pos, Rot

from . import bought as B
from . import catalog as C
from . import custom as U

BOX_Z = U.BOX["feet_h"]                         # box underside
FLOOR = BOX_Z + U.BOX["wall"]                   # top of the box floor (inside)
RIM = BOX_Z + U.BOX["h"]
LID_Z = RIM + U.LID["spacer"]                   # lid underside
POCKET_TOP = BOX_Z + U.POCKET["depth"]          # Hall pocket ceiling; the sensor face sits here
FLANGE_TOP = FLOOR + U.LOCATOR["t"]             # former sits on the floor inside the locator; same thickness
PB = U.BASE                                     # plywood baseboard
PB_TOP = PB["t"]
PB_X = PB["x0"] + PB["l"] / 2                   # baseboard centre x
HS = dict(x=300.0, y=52.0, base_top=120.0)      # heatsink: centre, top of its base plate (fins hang below)
ROD_XY = [(HS["x"] + sx * 44.55, y) for sx in (-1, 1) for y in (-6.0, 110.0)]   # between fins / resistors
BALLAST_Y = [HS["y"] + k * 58.0 for k in (-1.5, -0.5, 0.5, 1.5)]
COOL = dict(x=300.0, y=-110.0, plate_z=37.0)
DIODE = dict(x=300.0, y=52.0, plate_z=32.0)
ENC = dict(x=600.0, y=-120.0)
LEAD_Y = (-U.LEAD_SADDLE["groove_y"], U.LEAD_SADDLE["groove_y"])


@dataclass
class Item:
    name: str
    part: Part
    group: str
    bought: bool = True


def coil_z(coil: str) -> dict:
    """Heights of the coil stack for one coil: winding bottom, mid-plane, top; cap underside and top."""
    c = U.COILS[coil]
    w0 = FLANGE_TOP + (c["gap"] - c["h"]) / 2
    cap0 = FLANGE_TOP + c["gap"]
    return dict(w0=w0, mid=w0 + c["h"] / 2, w1=w0 + c["h"], cap0=cap0, cap1=cap0 + U.FORMER["t"])


def hall_element_z() -> float:
    return POCKET_TOP - C.TO92["element_depth"]


def lead_path(y: float, coil: str) -> list:
    """Current lead from the coil terminal over the +x wall to the baseboard."""
    lz = RIM + U.LID["spacer"] + C.LEAD["od"] / 2          # on the saddle bridge, in its groove
    return [(35.0, y, coil_z(coil)["cap1"] + 1.6), (60.0, y, 220.0), (80.0, y, lz), (165.0, y, lz),
            (190.0, y, 150.0), (215.0, y, 30.0)]


def _cryostat(items: list) -> None:
    b = U.BOX
    items.append(Item("xps_box", Pos(0, 0, BOX_Z) * U.xps_box(), "cryostat", False))
    items.append(Item("xps_lid", Pos(0, 0, LID_Z) * U.xps_lid(), "cryostat", False))
    for k, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        items.append(Item(f"foot_{k}", Pos(sx * (b["l"] / 2 - U.FOOT["l"] / 2), sy * (b["w"] / 2 - 20), 0)
                          * U.foot(), "cryostat", False))
        items.append(Item(f"lid_spacer_{k}", Pos(sx * 125, sy * 90, RIM) * U.lid_spacer(), "cryostat", False))
    items.append(Item("locator", Pos(0, 0, FLOOR) * U.locator(), "cryostat", False))
    # reed saddle: print (X, Y, Z) -> box (Z, X, Y); its inner leg against the back wall's inside face
    s = U.REED_SADDLE
    y_in = b["w"] / 2 - b["wall"] - s["t"]
    items.append(Item("reed_saddle", Pos(s["x"] - s["w"] / 2, y_in, RIM - s["leg"])
                      * Rot(0, 0, 90) * (Rot(90, 0, 0) * U.reed_saddle()), "cryostat", False))
    ls = U.LEAD_SADDLE
    top = RIM + U.LID["spacer"] + ls["block_h"]
    x_mid = b["l"] / 2 - b["wall"] / 2
    items.append(Item("lead_saddle", Pos(x_mid, 0, top) * Rot(180, 0, 0) * U.lead_saddle(), "cryostat", False))
    items.append(Item("lead_cap", Pos(x_mid, 0, top) * U.lead_cap(), "cryostat", False))


def _coil(items: list, coil: str) -> None:
    c, z = U.COILS[coil], coil_z(coil)
    base = U.former_base_ni() if coil == "ni" else U.former_base_ins()
    items.append(Item(f"former_base_{coil}", Pos(0, 0, FLOOR) * base, "coil", False))
    items.append(Item("winding", Pos(0, 0, z["w0"]) * B.winding(C.COIL["r_in"], c["r_out"], c["h"]), "coil"))
    items.append(Item("former_cap", Pos(0, 0, z["cap0"]) * U.former_cap(), "coil", False))
    if coil == "ni":
        items.append(Item("clamp_ring", Pos(0, 0, z["w0"]) * U.clamp_ring(), "coil", False))
    hx = -(c["r_out"] + U.HEATER_OFF["dr"])
    items.append(Item("heater", Pos(hx, 0, z["mid"] + U.HEATER_OFF["dz"]) * Rot(0, 0, 90) * B.heater(), "coil"))


def _sensors(items: list, coil: str) -> None:
    hall = (Pos(0, 0, POCKET_TOP) * B.to92()) & B.cyl(U.HALL_PLUG["d"] / 2 - 0.1, POCKET_TOP + 10)
    items.append(Item("hall", hall, "sensor"))         # leads trimmed at the plug: they bend down its side
    items.append(Item("hall_plug", Pos(0, 0, BOX_Z) * U.hall_plug(), "sensor", False))
    items.append(Item("pt100", Pos(0, -12, coil_z(coil)["cap1"] + C.PT100["d"] / 2) * Rot(0, 0, -90) * B.pt100(),
                      "sensor"))
    s = U.REED_SADDLE
    shelf_top = RIM - 1.0 - C.REED["h"]
    items.append(Item("reed", Pos(s["x"], U.reed_y(), shelf_top) * B.reed(), "sensor"))
    items.append(Item("magnet", Pos(s["x"], U.reed_y(), LID_Z) * B.magnet(), "sensor"))


def _leads(items: list, coil: str) -> None:
    for k, y in enumerate(LEAD_Y):
        items.append(Item(f"lead_{k}", B.cable(lead_path(y, coil)), "lead"))


def _power(items: list) -> None:
    items.append(Item("power_base", Pos(PB_X, 0, 0) * U.power_base(), "power", False))
    # cooler block: plate on four standoffs, Q1-Q3 under it, CPU cooler on top
    cp = U.COOLER_PLATE
    for k, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        items.append(Item(f"cooler_standoff_{k}", Pos(COOL["x"] + sx * cp["standoff"], COOL["y"] + sy * cp["standoff"],
                                                      PB_TOP) * B.standoff(COOL["plate_z"] - PB_TOP), "power"))
    items.append(Item("cooler_plate", Pos(COOL["x"], COOL["y"], COOL["plate_z"]) * U.cooler_plate(), "power", False))
    for k in (-1, 0, 1):
        items.append(Item(f"q{k + 2}", Pos(COOL["x"] + k * cp["q_pitch"], COOL["y"] + cp["q_y"], COOL["plate_z"])
                          * Rot(180, 0, 0) * B.to247(), "power"))
    items.append(Item("cooler", Pos(COOL["x"], COOL["y"], COOL["plate_z"] + cp["t"]) * B.cooler(), "power"))
    # freewheel diodes on their plate, under the heatsink
    dp = U.DIODE_PLATE
    for k, (sx, sy) in enumerate([(-1, -1), (1, -1), (-1, 1), (1, 1)]):
        items.append(Item(f"diode_standoff_{k}", Pos(DIODE["x"] + sx * dp["standoff"][0],
                                                     DIODE["y"] + sy * dp["standoff"][1], PB_TOP)
                          * B.standoff(DIODE["plate_z"] - PB_TOP), "power"))
    items.append(Item("diode_plate", Pos(DIODE["x"], DIODE["y"], DIODE["plate_z"]) * U.diode_plate(), "power", False))
    for k, sx in enumerate((-1, 1)):
        items.append(Item(f"d{k + 1}", Pos(DIODE["x"] + sx * dp["d_x"], DIODE["y"] + dp["d_y"],
                                           DIODE["plate_z"] + dp["t"]) * B.to247(), "power"))
    # ballast heatsink: flat, fins down, in the cooler's exhaust; held on four M4 rods between the fins
    h = C.HEATSINK
    items.append(Item("heatsink", Pos(HS["x"], HS["y"], HS["base_top"]) * Rot(0, 0, 90) * Rot(180, 0, 0)
                      * B.heatsink(), "power"))
    fin_tips = HS["base_top"] - h["base_t"] - h["fin_h"]
    for k, (x, y) in enumerate(ROD_XY):
        for n, p in B.rod_stack(PB_TOP, fin_tips, HS["base_top"]):
            items.append(Item(f"hs_{n}_{k}", Pos(x, y, 0) * p, "power"))
    for k, y in enumerate(BALLAST_Y):
        items.append(Item(f"ballast_{k + 1}", Pos(HS["x"], y, HS["base_top"]) * B.ballast_r(), "power"))
    items.append(Item("thermostat", Pos(HS["x"], HS["y"] + 119.0, HS["base_top"]) * B.thermostat(), "power"))
    # battery side
    items.append(Item("cell_tray", Pos(470, 150, PB_TOP) * U.cell_tray(), "power", False))
    items.append(Item("cell", Pos(470, 150, PB_TOP + U.TRAY["floor"]) * B.cell(), "power"))
    items.append(Item("fuse", Pos(470, 80, PB_TOP) * B.fuse_holder(), "power"))
    items.append(Item("disconnect", Pos(470, 0, PB_TOP) * B.disconnect(), "power"))
    for k, y in enumerate((-70.0, -100.0)):
        items.append(Item(f"shunt_{k + 1}", Pos(440, y, PB_TOP) * B.shunt(), "power"))


def _control(items: list) -> None:
    e = U.ENCL
    items.append(Item("encl_base", Pos(ENC["x"], ENC["y"], PB_TOP) * U.encl_base(), "control", False))
    top = PB_TOP + e["h"] + 3.0
    items.append(Item("encl_lid", Pos(ENC["x"], ENC["y"], top) * Rot(180, 0, 0) * U.encl_lid(), "control", False))
    items.append(Item("board", Pos(ENC["x"] + e["board_x"], ENC["y"], PB_TOP + e["wall"] + e["boss_h"]) * B.board(),
                      "control"))
    items.append(Item("keyswitch", Pos(ENC["x"] + e["key_x"], ENC["y"], top) * B.keyswitch(), "control"))


def build(coil: str = "ni") -> list:
    if coil not in U.COILS:
        raise ValueError(f"coil must be one of {sorted(U.COILS)}")
    items: list = []
    _cryostat(items)
    _coil(items, coil)
    _sensors(items, coil)
    _leads(items, coil)
    _power(items)
    _control(items)
    return items
