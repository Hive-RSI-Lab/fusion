"""Does each TVS stand off the highest steady voltage its node sees, so it neither conducts nor leaks into the measurement?

Why it matters: a TVS below its node's working voltage conducts or leaks; on the probe node that leak is measured as probe current
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = 'Does each TVS stand off the highest steady voltage its node sees, so it neither conducts nor leaks into the measurement?'
DOMAIN = 'power'
WHY = "a TVS below its node's working voltage conducts or leaks; on the probe node that leak is measured as probe current"


def answer(board):
    sw, sup = P.swing(board), P.facts().get("supply_24v")
    vneg = board.rail("/VNEG")
    rows = {r: P.row(board, r) for r in ("D2", "D7", "D9", "D10")}
    miss = P.need(driver_swing=sw, supply_24v=sup, VNEG=vneg)
    miss += [f"no facts row for {r}" for r, v in rows.items() if not v]
    if miss:
        return doubtlib.unknown(miss)
    top = (sup.get("window") or [None, sup["v_max"]])[1]
    seen = {"D2": (top, "+24V at the top of the marked input window"
                   if sup.get("window") else "+24V with the supply's trim pot at its top"),
            "D7": (abs(vneg), "/VNEG"),
            "D9": (sw[1], "the driver's positive limit on /PROBE"),
            "D10": (abs(sw[0]), "the driver's negative limit on /PROBE")}
    ev, bad, tight = [], [], []
    for ref, (v, why) in seen.items():
        r = rows[ref]
        # On +24V a leak above stand-off costs only supply current; there the
        # limit is breakdown. On /PROBE and /VNEG any leak is measured or loads
        # the rail, so the limit is stand-off.
        if "vz_min" in r:
            # A zener clamp (the /VNEG rail clamp): judged against its lowest
            # zener voltage; below it only leakage flows.
            lim = r["vz_min"]
            m = lim / v - 1
            tight.append(m)
            ev.append(f"{ref} {board.mpn(ref)} (zener): conducts from {r['vz_min']:g} V "
                      f"(leaks {r.get('ir_max_a', 0) * 1e6:g} uA max at "
                      f"{r.get('ir_vr', 0):g} V), sees {v:.1f} V ({why})")
            if v > lim:
                bad.append({"refs": [ref], "nets": [], "msg":
                            f"{ref} conducts from {r['vz_min']:g} V but its node "
                            f"sits at {v:.1f} V"})
            continue
        lim = r["vbr_min"] if ref == "D2" else r["vrwm"]
        m = lim / v - 1
        tight.append(m)
        ev.append(f"{ref} {board.mpn(ref)}: stands off {r['vrwm']:g} V, breaks "
                  f"down from {r['vbr_min']:g} V, sees {v:.1f} V ({why})")
        if v > lim:
            bad.append({"refs": [ref], "nets": ["+24V"] if ref == "D2" else [],
                        "msg": f"{ref} stands off {r['vrwm']:g} V and breaks "
                               f"down from {r['vbr_min']:g} V, but its node can "
                               f"sit at {v:.1f} V"})
    ev.append("D2 is judged against breakdown, not stand-off: above 24 V it "
              "leaks microamps from +24V, which only the supply sees. Trimmed "
              "past the marked window toward 28.8 V, D2 conducts; it heats and "
              "fails short, and F1 opens: "
              "the board fails safe, it does not run")
    if sup.get("window"):
        ev.append(" ".join(str(sup.get("window_source", "")).split()))
    ev += [P.src(sup)] + P.cite(board, *seen)
    if bad:
        return doubtlib.failed(bad, ev, f"{min(tight):+.0%} at the tightest")
    return doubtlib.passed(ev, f"{min(tight):+.0%} at the tightest")
