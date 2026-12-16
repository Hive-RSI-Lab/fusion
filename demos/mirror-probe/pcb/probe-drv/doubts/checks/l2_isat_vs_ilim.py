"""Does the -55 V converter's inductor saturate below the LM5164 peak current limit?

Why it matters: at start-up or overload the switch runs to its current limit; a saturated inductor lets the current spike past it
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the -55 V converter's inductor saturate below the LM5164 peak current limit?"
DOMAIN = 'power'
WHY = 'at start-up or overload the switch runs to its current limit; a saturated inductor lets the current spike past it'


def answer(board):
    r = P.row(board, "U3")
    isat = P.amps(P.attr(board, "L2", r"Saturation"))
    miss = P.need(U3_row=r, L2_saturation_current=isat)
    if miss:
        return doubtlib.unknown(miss)
    lo, hi = r["ipeak_min"], r["ipeak_max"]
    ev = [f"L2 {board.mpn('L2')} Isat {isat:g} A (parts.json)",
          f"U3 peak current limit {lo:g}..{hi:g} A"] + P.cite(board, "U3")
    ev.append("in normal running the peak is about 0.6 A (24 V x 2.5 us / "
              "100 uH), inside Isat: this bites at start-up and overload only")
    if isat >= hi:
        return doubtlib.passed(ev, f"Isat {isat / hi - 1:+.0%} over the limit")
    return doubtlib.failed([{
        "refs": ["L2", "U3"], "nets": ["/NSW"],
        "msg": f"L2 saturates at {isat:g} A, below even the minimum "
               f"{lo:g} A limit (maximum {hi:g} A): start-up into the bulk "
               "caps or a short drives it into saturation before the IC "
               "stops the switch"}], ev, f"Isat is {isat / hi:.0%} of the limit")
