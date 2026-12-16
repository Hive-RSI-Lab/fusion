"""Does the +5 V buck's inductor saturate below the LMR16030 current limit?

Why it matters: at start-up into the bulk caps or a short the switch runs to its limit; a saturated inductor spikes past it
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the +5 V buck's inductor saturate below the LMR16030 current limit?"
DOMAIN = 'power'
WHY = 'at start-up into the bulk caps or a short the switch runs to its limit; a saturated inductor spikes past it'


def answer(board):
    r = P.row(board, "U1")
    isat = P.amps(P.attr(board, "L1", r"Saturation"))
    miss = P.need(U1_row=r, L1_saturation_current=isat)
    if miss:
        return doubtlib.unknown(miss)
    lo, hi = r["ilim_min"], r["ilim_max"]
    ev = [f"L1 {board.mpn('L1')} Isat {isat:g} A (parts.json)",
          f"U1 peak current limit {lo:g}..{hi:g} A"] + P.cite(board, "U1")
    ev.append("the +5 V load is about 0.5 A (power_tree.md: 0.4 A peak through "
              "the LDO plus 50 mA), inside Isat: this bites at start-up and on "
              "a short only")
    ev.append("SNVSAH9A p.20 sizes its own example inductor at 6 A saturation")
    if isat >= hi:
        return doubtlib.passed(ev, f"Isat {isat / hi - 1:+.0%} over the limit")
    return doubtlib.failed([{
        "refs": ["L1", "U1"], "nets": ["/SW5"],
        "msg": f"L1 saturates at {isat:g} A, below even the minimum "
               f"{lo:g} A limit (maximum {hi:g} A): start-up into the bulk "
               "caps or a short drives it into saturation before the IC "
               "stops the switch"}], ev, f"Isat is {isat / hi:.0%} of the limit")
