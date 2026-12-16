"""Does the LM5164 switch-node RC snubber resistor dissipate within its power rating at the set switching frequency?

Why it matters: an RC snubber burns C V^2 f every cycle; an undersized resistor overheats and opens, and the -55 V rail rings
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = 'Does the LM5164 switch-node RC snubber resistor dissipate within its power rating at the set switching frequency?'
DOMAIN = 'thermal'
WHY = 'an RC snubber burns C V^2 f every cycle; an undersized resistor overheats and opens, and the -55 V rail rings'


def answer(board):
    import engcalc
    r = P.row(board, "U3")
    ron = P.r_between(board, "/NRON", "/VNEG_RAW")
    vneg, vin = board.rail("/VNEG_RAW"), board.rail("+24V")
    c = engcalc.part_value(board.value("C23"), "C")
    rating = P.watts(P.attr(board, "R12", r"^Power"))
    rs = P.ohms(board, "R12")
    lh = engcalc.part_value(board.value("L2"), "L")
    amps = [P.row(board, u) for u in ("U7", "U9")]
    miss = P.need(LM5164_row=r, RON=ron, VNEG=vneg, V24=vin, C23=c,
                  R12_power_rating=rating, R12=rs, L2=lh,
                  OPA455_rows=all(amps) or None)
    if miss:
        return doubtlib.unknown(miss)
    f = abs(vneg) * r["fsw_khz_per_v_kohm"] / (ron / 1e3) * 1e3
    swing = vin - vneg
    p_ccm = c * swing ** 2 * f
    # Light load: diode emulation at constant on-time, one 0.5 L Ipk^2 packet
    # a cycle, so the frequency follows the load.
    d = abs(vneg) / swing
    ipk = vin * d / (lh * f)
    iload = sum(a["iq_typ"] for a in amps)
    f_idle = min(f, abs(vneg) * iload / (0.5 * lh * ipk ** 2))
    p_idle = c * swing ** 2 * f_idle
    i_edge = ipk / 2 * (1 - d)
    i_at = rating / (c * swing ** 2) * 0.5 * lh * ipk ** 2 / abs(vneg)
    ev = [f"R12 {rs:g} ohm + C23 {c * 1e12:.0f} pF from /NSW to /VNEG_RAW, "
          f"swing {swing:.1f} V, P = C V^2 f",
          f"fsw = {f / 1e3:.0f} kHz in continuous conduction (R8 {ron / 1e3:g}k): "
          f"{p_ccm:.2f} W; reached from {i_edge * 1e3:.0f} mA of load up",
          f"idle, two OPA455 at {iload * 1e3:.1f} mA typ: pulse skipping at "
          f"{f_idle / 1e3:.0f} kHz, {p_idle * 1e3:.0f} mW",
          f"the rating is reached at {i_at * 1e3:.0f} mA of /VNEG load; "
          "power_tree.md estimates about 30 mA",
          f"R12 {board.mpn('R12')}: {rating * 1e3:.0f} mW at 70 C (parts.json)",
          ] + P.cite(board, "U3") + ["LM5164 SNVSAU4D p.13, p.15: diode "
          "emulation and pulse skipping at light load"]
    if p_ccm <= 0.5 * rating:
        return doubtlib.passed(ev, f"{p_ccm / rating:.0%} of rating at full fsw")
    return doubtlib.failed([{
        "refs": ["R12", "C23"], "nets": ["/NSW", "/VNEG_RAW"],
        "msg": f"R12 burns {p_ccm:.2f} W against {rating:.2f} W whenever the "
               f"converter runs continuous (start-up, overload), and passes its "
               f"rating from {i_at * 1e3:.0f} mA of load; at idle it is "
               f"{p_idle * 1e3:.0f} mW"}], ev,
        f"{p_ccm / rating:.1f}x the rating")
