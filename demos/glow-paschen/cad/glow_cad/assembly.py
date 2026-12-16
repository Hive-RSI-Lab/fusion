"""The whole glow-discharge demo, placed in one frame.

Frame (DESIGN.md s.7): millimetres, +z up, the bench top at z = 0. The base
plate's front-left corner is on the origin; x runs along the tube (grounded
plate and gas train at low x, anode plate at high x), y from the front of the
base to the back. The tube axis is at y = 240, z = 133. The glow-ctl board,
HV module, dump/bleeder perfboard and ballast plate sit in the front half of
the base, under the polycarbonate cover. The control box and the gap gauges
sit on the bench in front of the base (y < 0), outside the cover. The valves
(isolation, gas, vent) sit on a printed stand to the left of the base (x < 0),
joined to the tube by a KF16 bellows hose through the rim's slot, so the cover
stays on whenever the tube is under vacuum.

`build(gap)` returns a list of Item: name, Part (placed), group, bought.
gap: the electrode gap, one of custom.GAPS (5, 10, 20); 10 is the default.
group: base / enclosure / cover / chamber / gas / hv / control / interlock / tools.
"""
from __future__ import annotations

from dataclasses import dataclass

from build123d import Part, Pos, Rot

from . import bought as B
from . import catalog as C
from . import custom as U

AX = (U.AXIS_Y, U.AXIS_Z)
PL_T = U.PLATE["t"]
X_GP_IN = U.X_GP + PL_T                              # 202: grounded plate's inner face
X_AP_OUT = U.X_AP + PL_T                             # 520: anode plate's outer face
TIE_Y = (U.AXIS_Y - U.PLATE["rod_sq"] / 2, U.AXIS_Y + U.PLATE["rod_sq"] / 2)
TIE_Z = (U.AXIS_Z - U.PLATE["rod_sq"] / 2, U.AXIS_Z + U.PLATE["rod_sq"] / 2)
LUG_Y = U.AXIS_Y - U.PLATE["s"] / 2                  # 190: the plates' front edge
LUG_Z = U.AXIS_Z + U.PLATE["lug_z"]                  # 160
BOARD_C = (U.BOARD_XY[0] + C.BOARD["l"] / 2, U.BOARD_XY[1] + C.BOARD["w"] / 2)       # (75, 70)
MODULE_C = (U.MODULE_XY[0] + C.MODULE["l"] / 2, U.MODULE_XY[1] + C.MODULE["w"] / 2)  # (211, 57.5)
PERF_C = (U.PERF["xy"][0] + U.PERF["l"] / 2, U.PERF["xy"][1] + U.PERF["w"] / 2)       # (210, 135)
BALLAST_TOP = U.BALLAST_Z + U.BALLAST["t"]           # 69
GLAND_Y = 0.0                                        # outer face of the front rim bar
W = C.HV_WIRE["od"]


@dataclass
class Item:
    name: str
    part: Part
    group: str
    bought: bool = True


def anode_x(gap: float) -> dict:
    """x of the anode stack for one gap: disc face, disc back, spacers, sleeve, the washer inside the plate, the
    bonded washer and nut outside it, stem. The nut outside pulls the disc back on the spacer stack."""
    face = U.X_CATH + gap
    back = face + U.DISC["t"]
    x, spacers = back, []
    for s in U.SPACERS[gap]:
        spacers.append((x, s))
        x += s
    stem0 = back - U.DISC["thread"]
    return dict(face=face, back=back, spacers=spacers, sleeve=(x, U.SLEEVE_A), washer=U.X_AP - C.M6["washer_t"],
                seal=X_AP_OUT, nut=X_AP_OUT + C.DOWTY["t"],
                stem=(stem0, stem0 + U.STEM["anode"]))


def cathode_x() -> dict:
    back = U.X_CATH - U.DISC["t"]
    stem0 = back + U.DISC["thread"] - U.STEM["cath"]
    return dict(face=U.X_CATH, back=back, nut=X_GP_IN, sleeve=(X_GP_IN + U.NUT_H, U.SLEEVE_C),
                stem=(stem0, stem0 + U.STEM["cath"]))


def tab_xy() -> list:
    """(x, y) of the solder tabs at the -x end of each ballast resistor (k = 0..3, front-left first)."""
    x0, y0 = U.BALLAST["xy"]
    return [(x0 + cx - B.ballast_tab_x(), y0 + cy) for cx, cy in U.BALLAST["r"]]


def hv_block_xy() -> dict:
    hx = BOARD_C[0] + C.BOARD["l"] / 2 - C.BOARD["hv_block"][0] / 2 - 2.0
    out, an = B.board_hv_y()
    return dict(out=(hx, BOARD_C[1] + out), anode=(hx, BOARD_C[1] + an))


def wire_paths() -> dict:
    """HV wire runs (silicone, 3.5 OD). Each starts and ends on a terminal; the runs stay high over the base.
    module -> perfboard (dump/bleeder) -> ballast string -> anode lug; the board's OUT and ANODE sense leads."""
    ez = U.EL_Z
    mod_top = ez + C.MODULE["h"]
    perf_top = ez + C.PERF_ENV["h"]
    blk_top = ez + C.BOARD["t"] + C.BOARD["hv_block"][2]
    hb = hv_block_xy()
    t = tab_xy()
    tab_top = BALLAST_TOP + C.BALLAST_R["h"] / 2 + 1.0
    t_in, t_out = t[0], t[3]                          # string in at the front-left resistor, out at the back-left
    lug_x = U.X_AP + PL_T / 2
    return {
        "hv_module_out": [(245.0, 80.0, mod_top), (245.0, 80.0, 90.0), (250.0, 130.0, 90.0), (250.0, 130.0, perf_top)],
        "hv_sense_out": [(175.0, 160.0, perf_top), (175.0, 160.0, 85.0), (*hb["out"], 85.0), (*hb["out"], blk_top)],
        "hv_to_ballast": [(250.0, 160.0, perf_top), (250.0, 160.0, 90.0), (t_in[0], t_in[1], 90.0),
                          (t_in[0], t_in[1], tab_top)],
        "hv_to_anode": [(t_out[0], t_out[1] + 2.0, tab_top), (t_out[0], t_out[1] + 2.0, 100.0),
                        (lug_x, LUG_Y - 18.0, 100.0), (lug_x, LUG_Y - 18.0, LUG_Z), (lug_x, LUG_Y - C.LUG["h"], LUG_Z)],
        "hv_sense_anode": [(*hb["anode"], blk_top), (*hb["anode"], 110.0), (t_out[0], t_out[1] - 2.0, 110.0),
                           (t_out[0], t_out[1] - 2.0, tab_top)],
    }


LOOP_CABLE = [(60.0, U.CTRL_XY[1] + U.CTRL["w"] - 12.0, 33.0), (60.0, 16.0, 33.0), (20.0, 16.0, 45.0),
              (20.0, 45.0, 45.0)]
GAS_TUBE = [(U.STAND_C[0], U.Y_NEEDLE + C.NEEDLE["l"], U.STAND_Z), (U.STAND_C[0], 400.0, U.STAND_Z)]
HOSE = [(U.VALVE_C[0], U.Y_FLARE, U.STAND_Z), (U.VALVE_C[0], 400.0, U.STAND_Z)]

# Earth wires (bought lead and ring lugs): KF earth lug and grounded plate, each to the earth stud
_EX, _EY = U.EARTH_XY
_STUD_TOP = U.BASE_TOP + C.EARTH_STUD["l"]                                # 38
_NUT2 = (_EX, _EY - C.EARTH_STUD["nut_af"] / 2, U.BASE_TOP + 14.5)        # the stud's upper nut, front flat
KF_LUG = (U.X_SIDE, U.AXIS_Y - C.CLAMP["od"] / 2, U.CROSS_C[2])           # ring lug under the blank's clamp
EARTH_PATHS = {
    "earth_kf": [(KF_LUG[0], KF_LUG[1] - C.LUG["h"], KF_LUG[2]), (KF_LUG[0], KF_LUG[1] - 24.0, KF_LUG[2]),
                 (_EX, _EY + 10.0, 70.0), (_EX, _EY, 60.0), (_EX, _EY, _STUD_TOP)],
    "earth_gp": [(U.X_GP + PL_T / 2, LUG_Y - C.LUG["h"], LUG_Z), (U.X_GP + PL_T / 2, LUG_Y - 18.0, LUG_Z),
                 (60.0, LUG_Y - 18.0, LUG_Z), (_EX, _EY - 18.0, _NUT2[2]), _NUT2],
}

# The parts each wire's first and last point sits on (tests measure both ends to these bodies).
WIRE_ENDS = {
    "hv_module_out": ("module", "perfboard"), "hv_sense_out": ("perfboard", "board"),
    "hv_to_ballast": ("perfboard", "ballast_r_1"), "hv_to_anode": ("ballast_r_4", "anode_lug"),
    "hv_sense_anode": ("board", "ballast_r_4"),
    "earth_kf": ("earth_kf_lug", "earth_stud"), "earth_gp": ("ground_lug", "earth_stud"),
}

# Earth bonds: pairs of metal parts that touch, from the earth stud outwards. Every earthed metal part must be
# reached this way except the ones behind a PTFE-taped NPT joint (BEHIND_PTFE), which the BUILD step 5 check meters.
EARTH_BONDS = [
    ("earth_stud", "base_plate"), ("earth_stud", "earth_kf"), ("earth_stud", "earth_gp"),
    ("earth_gp", "ground_lug"), ("ground_lug", "ground_plate"), ("ground_plate", "cathode_stem"),
    ("cathode_stem", "cathode_nut"), ("cathode_stem", "cathode_disc"),
    ("earth_kf", "earth_kf_lug"), ("earth_kf_lug", "clamp_2"), ("clamp_2", "cross"), ("clamp_2", "kf_blank"),
    ("cross", "clamp_1"), ("clamp_1", "npt_kf_plate"), ("cross", "clamp_3"), ("clamp_3", "pirani"),
    ("cross", "clamp_4"), ("clamp_4", "bellows"), ("bellows", "clamp_5"), ("clamp_5", "stand_cross"),
    ("stand_cross", "clamp_6"), ("clamp_6", "valve"), ("valve", "clamp_7"), ("clamp_7", "npt_kf_valve"),
    ("stand_cross", "clamp_8"), ("clamp_8", "npt_kf_gas"), ("stand_cross", "clamp_9"), ("clamp_9", "npt_kf_vent"),
]
BEHIND_PTFE = ("solenoid", "needle", "flare", "vent_valve", "vent_filter")

# What the clearance tests treat as earthed metal and as live at the anode's potential (name prefixes).
# lv_: the glow-ctl board's LV side and the HV module's earth and control pins.
GROUNDED = ("base_plate", "ground_plate", "ground_lug", "cathode_", "earth_", "npt_kf_", "cross", "clamp_", "kf_",
            "bellows", "stand_cross", "pirani", "valve", "vent_", "solenoid", "needle", "flare", "lv_")
NOT_METAL = ("cross_bracket", "valve_stand")
HV = ("anode_", "ballast_r_", "ballast_plate", "hv_", "perfboard", "module")


def is_grounded(name: str) -> bool:
    return name.startswith(GROUNDED) and name not in NOT_METAL


def is_hv(name: str) -> bool:
    return name.startswith(HV)


def _custom(items: list, name: str, group: str, rename=None) -> None:
    locs = U.place()[name]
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
        items.append(Item(f"gland_pg9_{k + 1}", Pos(gx, GLAND_Y, U.BASE_TOP + U.RIM["gland_z"]) * Rot(90, 0, 0)
                          * B.gland(C.GLAND_PG9, U.RIM["w"], bore=C.CABLE["od"] + 0.4), "enclosure"))


def _cover(items: list) -> None:
    _custom(items, "cover", "cover")
    _custom(items, "key_bracket", "cover")
    _custom(items, "magnet_bracket", "cover")


def _chamber(items: list, gap: float) -> None:
    _custom(items, "ground_plate", "chamber")
    _custom(items, "anode_plate", "chamber")
    _custom(items, "gasket", "chamber", rename=("gasket_ground", "gasket_anode"))
    items.append(Item("glass", Pos(U.X_GLASS, *AX) * B.along_x(B.glass()), "chamber"))
    _custom(items, "cradle", "chamber")
    _custom(items, "pad", "chamber")
    disc = U.electrode_disc()
    nut, washer = B.nut(), B.washer()
    # cathode: stem screwed into the plate's blind hole, lock nut inside, sleeve, disc
    c = cathode_x()
    items.append(Item("cathode_stem", Pos(c["stem"][0], *AX) * B.along_x(B.rod(U.STEM["cath"])), "chamber"))
    items.append(Item("cathode_nut", Pos(c["nut"], *AX) * B.along_x(nut), "chamber"))
    items.append(Item("cathode_sleeve", Pos(c["sleeve"][0], *AX) * B.along_x(B.sleeve(c["sleeve"][1])), "chamber"))
    items.append(Item("cathode_disc", Pos(c["back"], *AX) * B.along_x(disc), "chamber", False))
    # anode: stem through the plate, bonded washer and nut outside, the gap set by the spacers (cut from the
    # sleeve tube) between the disc and the washer inside the plate
    a = anode_x(gap)
    items.append(Item("anode_stem", Pos(a["stem"][0], *AX) * B.along_x(B.rod(U.STEM["anode"])), "chamber"))
    items.append(Item("anode_washer", Pos(a["washer"], *AX) * B.along_x(washer), "chamber"))
    items.append(Item("anode_seal", Pos(a["seal"], *AX) * B.along_x(B.dowty()), "chamber"))
    items.append(Item("anode_nut", Pos(a["nut"], *AX) * B.along_x(nut), "chamber"))
    items.append(Item("anode_sleeve", Pos(a["sleeve"][0], *AX) * B.along_x(B.sleeve(a["sleeve"][1])), "chamber"))
    for k, (x, s) in enumerate(a["spacers"]):
        items.append(Item(f"anode_spacer_{k + 1}", Pos(x, *AX) * B.along_x(B.sleeve(s)), "chamber"))
    items.append(Item("anode_disc", Pos(a["back"], *AX) * Rot(0, -90, 0) * disc, "chamber", False))
    # earth and HV lugs on the plates' front edges
    for n, x in (("ground_lug", U.X_GP), ("anode_lug", U.X_AP)):
        items.append(Item(n, Pos(x + PL_T / 2, LUG_Y, LUG_Z) * Rot(90, 0, 0) * B.lug(), "chamber"))
    # nylon tie rods, washer and nut at each end
    rod = B.along_x(B.rod(U.TIE["l"]))
    k = 0
    for y in TIE_Y:
        for z in TIE_Z:
            k += 1
            items.append(Item(f"tie_rod_{k}", Pos(U.TIE["x0"], y, z) * rod, "chamber"))
            w_t, n_h = C.M6["washer_t"], C.M6["nut_h"]
            for end, (xw, xn) in (("g", (U.X_GP - w_t, U.X_GP - w_t - n_h)), ("a", (X_AP_OUT, X_AP_OUT + w_t))):
                items.append(Item(f"tie_washer_{end}{k}", Pos(xw, y, z) * B.along_x(washer), "chamber"))
                items.append(Item(f"tie_nut_{end}{k}", Pos(xn, y, z) * B.along_x(nut), "chamber"))


def _gas(items: list) -> None:
    """Under the cover: adapter, cross, gauge, blank with the KF earth lug. On the valve stand outside it: the
    second cross with the isolation valve (-x), the gas arm (+y) and the vent (-y), joined by the bellows."""
    cx, cy, cz = U.CROSS_C
    arm = C.CROSS["arm"]
    flats_z = Rot(30, 0, 0)                          # adapter hex flats up and down
    clamp = B.clamp()
    clamp_x, clamp_y = B.along_x(clamp), Rot(90, 0, 0) * clamp
    items.append(Item("npt_kf_plate", Pos(U.X_KF, cy, cz) * flats_z * B.along_x(B.npt_kf()), "gas"))
    items.append(Item("cross", Pos(cx, cy, cz) * B.cross(), "gas"))
    items.append(Item("pirani", Pos(cx, cy, cz + arm) * B.pirani(), "gas"))
    items.append(Item("kf_blank", Pos(U.X_SIDE, cy, cz) * Rot(0, -90, 0) * B.kf_blank(), "gas"))
    items.append(Item("earth_kf_lug", Pos(*KF_LUG) * Rot(90, 0, 0) * B.lug(), "gas"))
    hose, end = B.bellows(U.BEL_START, U.BEL_BEND)
    items.append(Item("bellows", hose, "gas"))
    # the valve stand
    sx, sy, sz = U.STAND_C
    items.append(Item("stand_cross", Pos(sx, sy, sz) * Rot(90, 0, 0) * B.cross(), "gas"))
    vx = U.VALVE_C[0]
    to_py, to_my = Rot(-90, 0, 0), Rot(90, 0, 0)     # a part's +z to +y, to -y
    items.append(Item("valve", Pos(*U.VALVE_C) * Rot(0, 90, 0) * Rot(0, 0, -90) * B.valve(), "gas"))
    items.append(Item("npt_kf_valve", Pos(vx, U.Y_BACK, sz) * to_py * B.npt_kf(), "gas"))
    items.append(Item("flare", Pos(vx, U.Y_FLARE, sz) * to_my * B.flare_adapter(), "gas"))
    items.append(Item("hose", B.cable(HOSE, C.HOSE["od"]), "gas"))
    items.append(Item("npt_kf_gas", Pos(sx, U.Y_BACK, sz) * to_py * B.npt_kf(), "gas"))
    items.append(Item("solenoid", Pos(sx, U.Y_SOL, sz) * Rot(0, 0, -90) * B.solenoid(), "gas"))
    items.append(Item("needle", Pos(sx, U.Y_NEEDLE, sz) * Rot(0, 0, 90) * B.needle(), "gas"))
    items.append(Item("gas_tube", B.cable(GAS_TUBE, C.GAS_TUBE["od"]), "gas"))
    items.append(Item("npt_kf_vent", Pos(sx, U.Y_FRONT, sz) * to_my * B.npt_kf(), "gas"))
    items.append(Item("vent_valve", Pos(sx, U.Y_VENT, sz) * to_my * Rot(0, 0, 90) * B.vent_valve(), "gas"))
    items.append(Item("vent_filter", Pos(sx, U.Y_VENT - C.VENT_VALVE["l"] + C.VENT_VALVE["socket"], sz) * to_my
                      * B.vent_filter(), "gas"))
    # one clamp per KF joint
    for k, (part, at) in enumerate((
            (clamp_x, (U.X_KF, cy, cz)), (clamp_x, (U.X_SIDE, cy, cz)), (clamp, (cx, cy, cz + arm)),
            (clamp, (cx, cy, cz - arm)), (clamp_x, end), (clamp_x, (sx - arm, sy, sz)), (clamp_y, (vx, U.Y_BACK, sz)),
            (clamp_y, (sx, U.Y_BACK, sz)), (clamp_y, (sx, U.Y_FRONT, sz)))):
        items.append(Item(f"clamp_{k + 1}", Pos(*at) * part, "gas"))
    _custom(items, "cross_bracket", "gas")
    _custom(items, "valve_stand", "gas")
    _custom(items, "hose_clamp", "gas")
    for n, pts in EARTH_PATHS.items():
        items.append(Item(n, B.cable(pts, C.EARTH_WIRE["od"]), "gas"))


def _hv(items: list) -> None:
    _custom(items, "standoff_m3", "hv")
    # each drawn as two bodies: the HV side, and the earthed (LV) side the clearance tests count as grounded
    items.append(Item("board", Pos(*BOARD_C, U.EL_Z) * B.board_hv(), "hv"))
    items.append(Item("lv_board", Pos(*BOARD_C, U.EL_Z) * B.board_lv(), "hv"))
    items.append(Item("module", Pos(*MODULE_C, U.EL_Z) * (B.module() - B.module_lv()), "hv"))
    items.append(Item("lv_module", Pos(*MODULE_C, U.EL_Z) * B.module_lv(), "hv"))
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
    dx, dy = U.D4NS_XY
    items.append(Item("d4ns", Pos(dx, dy, U.BASE_TOP) * B.d4ns(), "interlock"))
    items.append(Item("d4ns_key", Pos(dx, dy, U.BASE_TOP + C.D4NS["h"] - C.D4NS["key_in"]) * B.d4ns_key(), "interlock"))
    _custom(items, "reed_post", "interlock")
    rx, ry, rz = U.REED_POST_AT
    p = U.REED_POST
    top = rz + p["post"][2]
    items.append(Item("reed", Pos(rx + p["foot"][0] / 2, ry + p["foot"][1] / 2, top - C.REED["l"]) * B.reed(),
                      "interlock"))
    mx, my, mz = U.MAG_BRACKET_AT
    items.append(Item("magnet", Pos(mx + U.MAG_BRACKET["w"] / 2, my + 12.0, mz + U.MAG_BRACKET["depth"] - C.MAGNET["l"])
                      * B.magnet(), "interlock"))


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


def _tools(items: list) -> None:
    for n in ("gauge_5", "gauge_10", "gauge_20"):
        _custom(items, n, "tools")


def build(gap: float = U.GAP) -> list:
    gap = float(gap)
    if gap not in U.SPACERS:
        raise ValueError(f"gap must be one of {sorted(U.SPACERS)}")
    items: list = []
    _base(items)
    _cover(items)
    _chamber(items, gap)
    _gas(items)
    _hv(items)
    _interlock(items)
    _control(items)
    _tools(items)
    return items
