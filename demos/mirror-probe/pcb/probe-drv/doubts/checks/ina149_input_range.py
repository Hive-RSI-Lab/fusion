"""Does the INA149 stay inside its input common-mode range over the driver's whole swing on its single 24 V supply?

Why it matters: outside the range the amplifier saturates and the current reading is wrong with no sign of it
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the INA149 stay inside its input common-mode range over the driver's whole swing on its single 24 V supply?"
DOMAIN = 'analog'
WHY = 'outside the range the amplifier saturates and the current reading is wrong with no sign of it'


def answer(board):
    u10, sw = P.row(board, "U10"), P.swing(board)
    ref = {P.pin_net(board, "U10", k) for k in ("REFA", "REFB")}
    vref = board.rail(next(iter(ref))) if len(ref) == 1 and None not in ref else None
    sup = P.facts().get("supply_24v")
    vp_net = P.pin_net(board, "U10", "V+") or ""
    drop, feed = 0.0, None
    if vp_net == "+24V":
        vp = board.rail(vp_net)
    else:
        # Fed from +24V through a series resistor (with a zener that is off in
        # the supply window, v24_clamp_vs_ratings checks that): the supply
        # pin sits one quiescent-current drop below +24V.
        rser = P.r_between(board, "+24V", vp_net) if vp_net else None
        vp = None
        if rser is not None and u10 and u10.get("iq_max_a"):
            drop = rser * u10["iq_max_a"]
            vp = board.rail("+24V") - drop
            feed = f"V+ is {vp_net}, fed from +24V through {rser:g} ohm: " \
                   f"{drop:.2f} V drop at {u10['iq_max_a'] * 1e3:g} mA max quiescent"
    vm = 0.0 if P.pin_net(board, "U10", "V-") == "GND" else None
    miss = P.need(INA149_row=u10, driver_swing=sw, REFA_and_REFB_rail=vref,
                  V_plus=vp, V_minus=vm, supply_24v=sup)
    if miss:
        return doubtlib.unknown(miss)
    # OUT = DIFF + 20 REFA - 19 REFB: the + node is (IN+ + 20 REFA) / 21,
    # and feedback holds the - node at the same voltage.
    g, head = u10["ref_gain_a"], u10["in_headroom_v"]
    ev, bad, margins = [], [], []
    if feed:
        ev.append(feed)
    for v24 in (sup["v_min"] - drop, vp):
        lo, hi = vm + head, v24 - head
        for vin in sw:
            node = (vin + g * vref) / (g + 1)
            m = min(node - lo, hi - node)
            margins.append(m)
            ev.append(f"VDRV {vin:+.1f} V, supply {v24:g} V: internal inputs at "
                      f"{node:.2f} V, allowed {lo:g} to {hi:g} V")
            if m < 0:
                bad.append({"refs": ["U10"], "nets": ["/VDRV"],
                            "msg": f"{node:.2f} V is outside {lo:g} to {hi:g} V"})
    ev += P.cite(board, "U10")
    if bad:
        return doubtlib.failed(bad, ev)
    return doubtlib.passed(ev, f"{min(margins):.1f} V at the tightest")
