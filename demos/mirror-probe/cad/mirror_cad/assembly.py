"""The whole mirror-and-probe demo, placed in one frame.

Frame (DESIGN.md s.7): millimetres, +z up, the bench top at z = 0. The base
plate's front-left corner is on the origin; x runs along the tube (probe and
grounded plate at low x, the HV plate at high x), y from the front of the base
to the back. The tube axis is at y = 105, z = 133. The first 405 mm of the
base is an open deck with the probe's rail and the probe board; the chamber,
the magnets and a back row of HV parts are under the cover. The gas train and
the control box stand on the bench in front of the base (y < 0).

`build(z)` returns a list of Item: name, Part (placed), group, bought.
z: the probe position, 0 (parked, the default) to custom.Z_MAX (270).
group: base / enclosure / cover / chamber / magnet / probe / gas / hv / control / interlock.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from build123d import Part, Pos, Rot

from . import bought as B
from . import catalog as C
from . import custom as U

AX = (U.AXIS_Y, U.AXIS_Z)
TIE_Y = (U.AXIS_Y - U.PLATE["rod_sq"] / 2, U.AXIS_Y + U.PLATE["rod_sq"] / 2)
TIE_Z = (U.AXIS_Z - U.PLATE["rod_sq"] / 2, U.AXIS_Z + U.PLATE["rod_sq"] / 2)
LUG_Y_FRONT = U.AXIS_Y - U.PLATE["s"] / 2            # 55: the plates' front edge (earth lug)
LUG_Y_BACK = U.AXIS_Y + U.PLATE["s"] / 2             # 155: their back edge (HV lug)
LUG_Z = U.AXIS_Z + U.PLATE["lug_z"]                  # 160
LUG_X_HV = U.X_HP + U.PLATE["t"] / 2                 # 866
BOARD_C = (U.BOARD_XY[0] + C.BOARD["l"] / 2, U.BOARD_XY[1] + C.BOARD["w"] / 2)            # (488, 466)
PROBE_C = (U.PROBE_XY[0] + C.PROBE_BOARD["l"] / 2, U.PROBE_XY[1] + C.PROBE_BOARD["w"] / 2)  # (174, 360)
MODULE_C = (U.MODULE_XY[0] + U.MODULE_LW[0] / 2, U.MODULE_XY[1] + U.MODULE_LW[1] / 2)      # (583.5, 475), turned 90
PERF_C = (U.PERF["xy"][0] + U.PERF["l"] / 2, U.PERF["xy"][1] + U.PERF["w"] / 2)           # (830, 506)
BALLAST_TOP = U.BALLAST_Z + U.BALLAST["t"]           # 69
GLAND_Y = 0.0                                        # outer face of the front rim bar
W = C.HV_WIRE["od"]


@dataclass
class Item:
    name: str
    part: Part
    group: str
    bought: bool = True


def tab_xy() -> list:
    """(x, y) of the solder tabs at the -x end of each ballast resistor (k = 0..3, front-left first)."""
    x0, y0 = U.BALLAST["xy"]
    return [(x0 + cx - B.ballast_tab_x(), y0 + cy) for cx, cy in U.BALLAST["r"]]


def hv_block_xy() -> dict:
    hx = BOARD_C[0] + C.BOARD["l"] / 2 - C.BOARD["hv_block"][0] / 2 - 2.0
    out, an = B.board_hv_y()
    return dict(out=(hx, BOARD_C[1] + out), anode=(hx, BOARD_C[1] + an))


def wire_paths() -> dict:
    """HV wire runs (silicone, 3.5 OD). Each starts and ends on a terminal; the runs stay high over the back row.
    module -> perfboard (dump/bleeder) -> ballast string -> cathode lug on the HV plate's back edge; the board's two
    sense leads (its OUT and ANODE blocks; in this demo the ANODE block reads the HV plate, which is the cathode)."""
    ez = U.EL_Z
    mod_top = ez + C.MODULE["h"]
    perf_top = ez + C.PERF_ENV["h"]
    blk_top = ez + C.BOARD["t"] + C.BOARD["hv_block"][2]
    hb = hv_block_xy()
    t = tab_xy()
    tab_top = BALLAST_TOP + C.BALLAST_R["h"] / 2 + 1.0
    t_in, t_out = t[0], t[3]                          # string in at the front-left resistor, out at the back-left
    mx, my = MODULE_C[0], MODULE_C[1] + 33.0
    px, py = U.PERF["xy"]
    lug_end = LUG_Y_BACK + C.LUG["h"]
    return {
        "hv_module_out": [(mx, my, mod_top), (mx, my, 120.0), (px + 12.0, py + 66.0, 120.0), (px + 12.0, py + 66.0, perf_top)],
        "hv_sense_out": [(px + 12.0, py + 51.0, perf_top), (px + 12.0, py + 51.0, 135.0), (*hb["out"], 135.0),
                         (*hb["out"], blk_top)],
        "hv_to_ballast": [(px + 22.0, py + 16.0, perf_top), (px + 22.0, py + 16.0, 95.0), (t_in[0], t_in[1], 95.0),
                          (t_in[0], t_in[1], tab_top)],
        "hv_to_cathode": [(t_out[0], t_out[1] + 5.0, tab_top), (t_out[0], t_out[1] + 5.0, 105.0),
                          (LUG_X_HV, lug_end + 40.0, 105.0), (LUG_X_HV, lug_end + 40.0, LUG_Z), (LUG_X_HV, lug_end, LUG_Z)],
        "hv_sense_cathode": [(*hb["anode"], blk_top), (*hb["anode"], 150.0), (t_out[0], t_out[1] - 5.0, 150.0),
                             (t_out[0], t_out[1] - 5.0, tab_top)],
    }


def coax_path(z: float = 0.0) -> list:
    """RG-174 from the pin in the handle's open pocket, straight up, across the deck high, down to the probe board's
    jack. The probe board and the whole run stay on the open deck, outside the cover."""
    x = U.X_HANDLE + z + U.HANDLE["coax_x"]
    jx = U.PROBE_XY[0] - C.PROBE_BOARD["jack_out"]
    jy = U.PROBE_XY[1] + C.PROBE_BOARD["jack_y"]
    jz = U.EL_Z + C.BOARD["t"] + C.PROBE_BOARD["jack_h"]
    up = 190.0
    return [(x, U.AXIS_Y, U.AXIS_Z), (x, U.AXIS_Y, up), (jx - 14.0, jy, up), (jx - 14.0, jy, jz), (jx, jy, jz)]


def path_length(pts) -> float:
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


_LX = U.CTRL_XY[0] + U.CTRL["gland_x"]               # 445: the control box's gland, in line with the rim's
_LZ = U.BASE_TOP + U.RIM["gland_z"]                  # 33
_LV = (U.BOARD_XY[0] + 5.0, U.BOARD_XY[1] + 29.0)    # (423, 450): over the board's LV connector
LOOP_CABLE = [(_LX, U.CTRL_XY[1] + U.CTRL["w"] - 12.0, _LZ), (_LX, 16.0, _LZ), (_LX, 400.0, _LZ), (_LX, 400.0, 60.0),
              (*_LV, 60.0), (*_LV, U.EL_Z + C.BOARD["t"] + 12.0)]
GAS_TUBE = [(U.X_NEEDLE, U.Y_CROSS2, U.GAS_Z), (300.0, U.Y_CROSS2, U.GAS_Z)]
HOSE = [(U.X_FLARE, U.Y_VALVE, U.GAS_Z), (300.0, U.Y_VALVE, U.GAS_Z)]

# What the clearance tests treat as earthed metal and as live at the cathode's potential (name prefixes).
GROUNDED = ("base_plate", "ground_", "ring_ground", "guide", "union", "bellows", "earth_stud", "npt_kf_", "cross",
            "clamp_", "pirani", "valve", "solenoid", "needle", "flare", "vent_", "kf_blank")
HV = ("cathode_", "ring_cathode", "ballast_r_", "ballast_plate", "hv_", "perfboard", "module")
PRINTED_NOT_METAL = ("cross_stand", "valve_stand")


def is_grounded(name: str) -> bool:
    return name.startswith(GROUNDED) and not name.startswith(PRINTED_NOT_METAL)


def is_hv(name: str) -> bool:
    return name.startswith(HV)


def _custom(items: list, name: str, group: str, rename=None, z: float = 0.0) -> None:
    locs = U.place(z)[name]
    part = U.spec(name).build()
    for k, loc in enumerate(locs):
        n = name if len(locs) == 1 else f"{name}_{k + 1}"
        if rename:
            n = rename[k]
        items.append(Item(n, loc * part, group, False))


def _base(items: list) -> None:
    _custom(items, "base_plate", "base")
    for k, (x, y) in enumerate(U.foot_xy()):
        items.append(Item(f"foot_{k + 1}", Pos(x, y, 0) * B.foot(), "base"))
    items.append(Item("earth_stud", Pos(*U.EARTH_XY, U.BASE_TOP) * B.earth_stud(), "base"))
    built = {}
    for k, (name, loc, _) in enumerate(U.rim_bars()):
        if name not in built:
            built[name] = U.spec(name).build()
        items.append(Item(f"rim_{k + 1}_{name}", loc * built[name], "enclosure", False))
    for k, gx in enumerate(U.RIM["gland_x"]):
        items.append(Item(f"gland_pg9_{k + 1}", Pos(U.D + gx, GLAND_Y, U.BASE_TOP + U.RIM["gland_z"]) * Rot(90, 0, 0)
                          * B.gland(C.GLAND_PG9, U.RIM["w"], bore=C.CABLE["od"] + 0.4), "enclosure"))


def _cover(items: list) -> None:
    _custom(items, "cover", "cover")
    _custom(items, "probe_shutter", "cover")
    _custom(items, "bellows_shutter", "cover")
    _custom(items, "key_bracket", "cover")


def _chamber(items: list) -> None:
    _custom(items, "ground_plate", "chamber")
    _custom(items, "cathode_plate", "chamber")
    _custom(items, "gasket", "chamber", rename=("gasket_ground", "gasket_cathode"))
    items.append(Item("glass", Pos(U.X_GLASS, *AX) * B.along_x(B.glass()), "chamber"))
    _custom(items, "cradle", "chamber")
    _custom(items, "pad", "chamber")
    _custom(items, "cup_foot", "chamber", rename=("cup_foot_ground", "cup_foot_cathode"))
    nut, washer = B.nut(), B.washer()
    items.append(Item("cathode_set_screw", Pos(U.X_HP, *AX) * B.along_x(B.set_screw()), "chamber"))
    # earth lug on the grounded plate's front edge, HV lug on the HV plate's back edge (away from the front gas port)
    items.append(Item("ground_lug", Pos(U.PORT_X, LUG_Y_FRONT, LUG_Z) * Rot(90, 0, 0) * B.lug(), "chamber"))
    items.append(Item("cathode_lug", Pos(LUG_X_HV, LUG_Y_BACK, LUG_Z) * Rot(-90, 0, 0) * B.lug(), "chamber"))
    # nylon tie rods, washer and nut at each end
    rod = B.along_x(B.rod(U.TIE["l"]))
    k = 0
    for y in TIE_Y:
        for z in TIE_Z:
            k += 1
            items.append(Item(f"tie_rod_{k}", Pos(U.TIE["x0"], y, z) * rod, "chamber"))
            w_t, n_h = C.M6["washer_t"], C.M6["nut_h"]
            for end, (xw, xn) in (("g", (U.X_GP - w_t, U.X_GP - w_t - n_h)), ("h", (U.X_HO, U.X_HO + w_t))):
                items.append(Item(f"tie_washer_{end}{k}", Pos(xw, y, z) * B.along_x(washer), "chamber"))
                items.append(Item(f"tie_nut_{end}{k}", Pos(xn, y, z) * B.along_x(nut), "chamber"))


def _magnets(items: list) -> None:
    items.append(Item("ring_ground", Pos(U.X_GP - C.RING["l"], *AX) * B.along_x(B.ring()), "magnet"))
    items.append(Item("ring_cathode", Pos(U.X_HO, *AX) * B.along_x(B.ring()), "magnet"))
    _custom(items, "magnet_cup_ground", "magnet")
    _custom(items, "magnet_cup_cathode", "magnet")
    _custom(items, "screw_cap", "magnet", rename=tuple(f"screw_cap_{k + 1}" for k in range(4)))
    screw = B.csk_m4(U.CUP_L - U.CUP_HEAD_Z)
    for end in ("ground", "cathode"):
        at = U.cup_location(end)
        for k, (a, b) in enumerate(U.mag_screw_ab()):
            items.append(Item(f"{end}_screw_{k + 1}", at * Pos(a, b, U.CUP_HEAD_Z) * screw, "magnet"))


def _probe(items: list, z: float) -> None:
    """Everything on the probe's axis. The guide, union and rail are fixed; the rest moves with z."""
    items.append(Item("guide", Pos(U.X_GUIDE, *AX) * B.along_x(B.guide()), "probe"))
    items.append(Item("liner", Pos(U.X_GP - C.RING["l"] + 0.4, *AX) * B.along_x(B.liner()), "probe"))
    items.append(Item("union", Pos(U.X_UNION, *AX) * B.along_x(B.union()), "probe"))
    _custom(items, "probe_rail_out", "probe")
    _custom(items, "probe_rail_in", "probe")
    tip = U.X_TIP + z
    al = tip - C.TIP["l"] - C.ALUMINA["l"]
    items.append(Item("probe_tip", Pos(tip - C.TIP["l"], *AX) * B.along_x(B.cyl(C.TIP["d"] / 2, C.TIP["l"])), "probe"))
    items.append(Item("probe_alumina", Pos(al, *AX) * B.along_x(B.alumina()), "probe"))
    items.append(Item("probe_pin", Pos(al - 2.0 - C.PIN["l"], *AX) * B.along_x(B.probe_pin()), "probe"))
    _custom(items, "probe_handle", "probe", z=z)
    items.append(Item("coax", B.cable(coax_path(z), C.COAX["od"]), "probe"))


def _gas(items: list) -> None:
    """On the bench in front of the base: bellows down from the plate, then cross 1 (Pirani +x, vent -x),
    cross 2 (blank +x, gas inlet -x) and the right-angle valve (outlet -x to the pump hose), all on y."""
    gz, c1, c2, cv = U.GAS_Z, U.Y_CROSS1, U.Y_CROSS2, U.Y_VALVE
    flats_z = Rot(30, 0, 0)                          # adapter hex flats up and down (clears the coil)
    to_mx = Rot(0, -90, 0)
    arm = C.CROSS["arm"]
    items.append(Item("npt_kf_plate", Pos(U.PORT_X, U.Y_KF, U.AXIS_Z) * Rot(-90, 0, 0) * B.npt_kf(), "gas"))
    items.append(Item("bellows", B.bellows(U.BELLOWS_PTS), "gas"))
    items.append(Item("cross_1", Pos(U.PORT_X, c1, gz) * Rot(90, 0, 0) * B.cross(), "gas"))
    items.append(Item("pirani", Pos(U.X_PLUS, c1, gz) * B.along_x(B.pirani()), "gas"))
    items.append(Item("npt_kf_vent", Pos(U.X_SIDE, c1, gz) * flats_z * to_mx * B.npt_kf(), "gas"))
    vv = U.X_THREAD_END + C.NPT_KF["thread_l"]       # 471.5: vent valve's +x end, over the adapter's thread
    items.append(Item("vent_valve", Pos(vv, c1, gz) * to_mx * B.vent_valve(), "gas"))
    items.append(Item("vent_filter", Pos(vv - C.VENT_VALVE["l"] + C.VENT_VALVE["socket"], c1, gz) * to_mx
                      * B.vent_filter(), "gas"))
    items.append(Item("cross_2", Pos(U.PORT_X, c2, gz) * Rot(90, 0, 0) * B.cross(), "gas"))
    items.append(Item("kf_blank", Pos(U.X_PLUS, c2, gz) * B.along_x(B.kf_blank()), "gas"))
    items.append(Item("npt_kf_gas", Pos(U.X_SIDE, c2, gz) * flats_z * to_mx * B.npt_kf(), "gas"))
    items.append(Item("solenoid", Pos(U.X_SOL, c2, gz) * B.solenoid(), "gas"))
    items.append(Item("needle", Pos(U.X_NEEDLE, c2, gz) * B.needle(), "gas"))
    items.append(Item("gas_tube", B.cable(GAS_TUBE, C.GAS_TUBE["od"]), "gas"))
    items.append(Item("valve", Pos(U.PORT_X, cv, gz) * Rot(-90, 0, 0) * B.valve(), "gas"))
    items.append(Item("npt_kf_valve", Pos(U.X_SIDE, cv, gz) * flats_z * to_mx * B.npt_kf(), "gas"))
    items.append(Item("flare", Pos(U.X_FLARE, cv, gz) * B.along_x(B.flare_adapter()), "gas"))
    items.append(Item("hose", B.cable(HOSE, C.HOSE["od"]), "gas"))
    clamp = B.clamp()
    at = [Pos(U.PORT_X, U.Y_KF, U.AXIS_Z) * Rot(90, 0, 0)]                     # clamp_1 at the plate adapter
    at += [Pos(U.PORT_X, y, gz) * Rot(90, 0, 0) for y in (c1 + arm, c1 - arm, c2 - arm)]
    at += [Pos(x, y, gz) * Rot(0, 90, 0) for y in (c1, c2) for x in (U.X_PLUS, U.X_SIDE)]
    at += [Pos(U.X_SIDE, cv, gz) * Rot(0, 90, 0)]
    for k, loc in enumerate(at):
        items.append(Item(f"clamp_{k + 1}", loc * clamp, "gas"))
    _custom(items, "cross_stand", "gas")
    _custom(items, "valve_stand", "gas")


def _hv(items: list) -> None:
    _custom(items, "standoff_m3", "hv")
    items.append(Item("board", Pos(*BOARD_C, U.EL_Z) * B.board(), "hv"))
    items.append(Item("probe_board", Pos(*PROBE_C, U.EL_Z) * B.probe_board(), "probe"))
    items.append(Item("module", Pos(*MODULE_C, U.EL_Z) * Rot(0, 0, 90) * B.module(), "hv"))
    items.append(Item("perfboard", Pos(*PERF_C, U.EL_Z) * B.perfboard(U.PERF["l"], U.PERF["w"]), "hv"))
    for k, (x, y) in enumerate(U.ballast_standoff_xy()):
        items.append(Item(f"ballast_standoff_{k + 1}", Pos(x, y, U.BASE_TOP)
                          * B.standoff_hex(C.STANDOFF_NYLON["af"], U.BALLAST["standoff"]), "hv"))
    _custom(items, "ballast_plate", "hv")
    x0, y0 = U.BALLAST["xy"]
    for k, (cx, cy) in enumerate(U.BALLAST["r"]):
        items.append(Item(f"ballast_r_{k + 1}", Pos(x0 + cx, y0 + cy, BALLAST_TOP) * B.ballast_r(), "hv"))
    for n, pts in wire_paths().items():
        items.append(Item(n, B.cable(pts, W), "hv"))


def _interlock(items: list) -> None:
    """Two D4NS safety switches in series in the interlock loop (safety.md rule 4: no reed switch near a magnet)."""
    for k, (dx, dy) in enumerate(U.D4NS_XYS):
        s = "" if k == 0 else f"_{k + 1}"
        items.append(Item(f"d4ns{s}", Pos(dx, dy, U.BASE_TOP) * B.d4ns(), "interlock"))
        items.append(Item(f"d4ns_key{s}", Pos(dx, dy, U.BASE_TOP + C.D4NS["h"] - C.D4NS["key_in"]) * B.d4ns_key(),
                          "interlock"))


def _control(items: list) -> None:
    _custom(items, "ctrl_box", "control")
    _custom(items, "ctrl_lid", "control")
    x0, y0 = U.CTRL_XY
    top = U.CTRL["h"] + U.CTRL["lid_t"]
    yc = y0 + U.CTRL["w"] / 2
    make = dict(key=B.keyswitch, estop=B.estop, lamp=B.lamp)
    for n, x in U.CTRL["devices"]:
        items.append(Item(n if n != "key" else "keyswitch", Pos(x0 + x, yc, top) * make[n](U.CTRL["lid_t"]), "control"))
    items.append(Item("gland_pg7", Pos(x0 + U.CTRL["gland_x"], y0 + U.CTRL["w"], U.CTRL["gland_z"]) * Rot(-90, 0, 0)
                      * B.gland(C.GLAND_PG7, U.CTRL["wall"], bore=C.CABLE["od"] + 0.4), "control"))
    items.append(Item("loop_cable", B.cable(LOOP_CABLE, C.CABLE["od"]), "control"))


def build(z: float = 0.0) -> list:
    z = float(z)
    if not 0.0 <= z <= U.Z_MAX:
        raise ValueError(f"z must be 0 to {U.Z_MAX:g}")
    items: list = []
    _base(items)
    _cover(items)
    _chamber(items)
    _magnets(items)
    _probe(items, z)
    _gas(items)
    _hv(items)
    _interlock(items)
    _control(items)
    return items
