"""Does the firmware's VNEG monitor ratio and offset match R20/R21 off VREF, so its -58/-50 V rail limits mean what they say?

Why it matters: a wrong ratio nuisance-trips on a healthy rail or lets a sagging -55 V rail run
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the firmware's VNEG monitor ratio and offset match R20/R21 off VREF, so its -58/-50 V rail limits mean what they say?"
DOMAIN = 'fw'
WHY = 'a wrong ratio nuisance-trips on a healthy rail or lets a sagging -55 V rail run'


def answer(board):
    top, bot = P.r_between(board, "/VREF", "/VNEG_MON"), P.r_between(board, "/VNEG_MON", "/VNEG")
    vref, vneg = board.rail("/VREF"), board.rail("/VNEG")
    kf, of = P.fw(board, P.HAL, "VNEG_RATIO"), P.fw(board, P.HAL, "VREF_V")
    lo, hi = P.fw(board, P.CFG, "PC_RAIL_LO"), P.fw(board, P.CFG, "PC_RAIL_HI")
    a, b = P.r_between(board, "+24V", "/V24_MON"), P.r_between(board, "/V24_MON", "GND")
    k24 = P.fw(board, P.HAL, "V24_RATIO")
    miss = P.need(R20=top, R21=bot, VREF=vref, VNEG=vneg, VNEG_RATIO=kf,
                  VREF_V=of, PC_RAIL_LO=lo, PC_RAIL_HI=hi,
                  V24_divider=a and b, V24_RATIO=k24)
    if miss:
        return doubtlib.unknown(miss)
    k = (top + bot) / top                   # VNEG = vref + (mon - vref) * k

    def mon(v):
        return vref + (v - vref) / k

    def read(v):                            # hal_esp.c: VREF_V + (pin - VREF_V) * ratio
        return of + (mon(v) - of) * kf

    def actual(shown):
        return vref + (of + (shown - of) / kf - vref) * k

    ev = [f"board: VNEG = {k:g} x Vmon {vref * (1 - k):+.1f} V (R20/R21 off VREF)",
          f"firmware: VNEG = {of:g} + (Vmon - {of:g}) x {kf:g} "
          f"({P.fw_at(board, P.HAL, 'v_neg = ')})",
          f"at {vneg:g} V the pin is {mon(vneg):.3f} V and the firmware reads "
          f"{read(vneg):.1f} V",
          f"its {lo:g}/{hi:g} V window is really {actual(lo):.1f}/{actual(hi):.1f} V",
          f"V24 divider ratio {(a + b) / b:g} against the firmware's {k24:g}"]
    err = read(vneg) - vneg
    bad = []
    if max(abs(actual(lo) - lo), abs(actual(hi) - hi), abs(err)) > 0.6:
        bad.append({"refs": ["R20", "R21"], "nets": ["/VNEG_MON"],
                    "msg": f"a healthy {vneg:g} V rail reads {read(vneg):.1f} V, "
                           f"{abs(read(vneg) - lo):.1f} V from the {lo:g} V trip; "
                           f"a rail sagged to {actual(hi):.1f} V still passes"})
    if abs((a + b) / b / k24 - 1) > 0.01:
        bad.append({"refs": ["R2", "R3"], "nets": ["/V24_MON"],
                    "msg": "the 24 V monitor ratio is wrong too"})
    if bad:
        return doubtlib.failed(bad, ev, f"{err:+.1f} V at the nominal rail")
    return doubtlib.passed(ev, f"{err:+.2f} V at the nominal rail")
