"""Can the driver hold the probe at +20 V while it sources the 0.2 mA the spec asks for there, through the 2 kOhm shunt and ballast, at the bottom of the input window?

Why it matters: short of compliance the top of the sweep sags exactly where electron saturation is measured
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = 'Can the driver hold the probe at +20 V while it sources the 0.2 mA the spec asks for there, through the 2 kOhm shunt and ballast, at the bottom of the input window?'
DOMAIN = 'analog'
WHY = 'short of compliance the top of the sweep sags exactly where electron saturation is measured'


def answer(board):
    r, vp, pr = P.row(board, "U7"), board.rail("+24V"), P.project()
    rs, rp = P.r_between(board, "/VDRV", "/VSH"), P.r_between(board, "/VSH", "/PROBE")
    line = P.driver_line(board)
    miss = P.need(OPA455_row=r, V24=vp, R33=rs, R34=rp, driver_network=line,
                  project=pr or None)
    if miss:
        return doubtlib.unknown(miss)
    top, imax = pr["sweep_v"][1], pr["i_max_a"]
    itop = pr.get("i_at_top_a", imax)
    sup = P.facts().get("supply_24v") or {}
    vlow = (sup.get("window") or [vp])[0]
    dac_top = line[0] * 2.5 + line[1]
    rf = P.r_between(board, "/VDRV", "/DRV_FB") or 1e12
    rmon = P.r_between(board, "/VDRV", "/VDSNS") or 1e12
    # U7's load at the top: the probe current, its feedback string and the
    # VDRV monitor. Above 10 k equivalent, the 10 k swing row applies.
    rload = top / (itop + top / rf + top / rmon)
    hd = r["swing_v_plus_10k"] if rload >= 10e3 else r["swing_v_plus_5k"]
    sat = vlow - hd
    vmax = min(sat, dac_top)
    reach = vmax - itop * (rs + rp)
    i_top = max(0.0, vmax - top) / (rs + rp)
    full = min(vp - r["swing_v_plus_5k"], dac_top) - imax * (rs + rp)
    ev = [f"at the bottom of the input window ({vlow:g} V) U7 reaches "
          f"{sat:.1f} V: its load at {top:+g} V and {itop * 1e3:g} mA is "
          f"{rload / 1e3:.0f} k, so (V+) - {hd:g} V; the DAC's 2.5 V full "
          f"scale asks for {dac_top:.2f} V",
          f"R33 + R34 = {rs + rp:g} ohm drop {itop * (rs + rp):.2f} V at "
          f"{itop * 1e3:g} mA",
          f"the probe reaches {reach:+.1f} V at {itop * 1e3:g} mA; at {top:+g} V "
          f"it can source {i_top * 1e3:.2f} mA",
          f"at the full {imax * 1e3:g} mA (nominal {vp:g} V, 5 k swing) it stops "
          f"at {full:+.1f} V, which the spec no longer asks for",
          " ".join(str(pr.get("i_at_top_source", "")).split()),
          "the recorded probe voltage is sensed at /PROBE, so the curve stays "
          "true: the top of it is missing, not wrong"] + P.cite(board, "U7")
    if reach >= top:
        return doubtlib.passed(ev, f"{reach - top:.1f} V to spare")
    return doubtlib.failed([{
        "refs": ["U7", "R33", "R34"], "nets": ["/PROBE", "/VDRV"],
        "msg": f"+{top:g} V at {itop * 1e3:g} mA is out of reach by "
               f"{top - reach:.1f} V at {vlow:g} V input: the probe stops at "
               f"{reach:+.1f} V, and at {top:+g} V only {i_top * 1e3:.2f} mA is left"}],
        ev, f"{reach - top:.1f} V")
