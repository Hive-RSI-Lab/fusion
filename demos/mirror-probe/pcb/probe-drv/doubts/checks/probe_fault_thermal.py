"""With the cathode's 10 mA pushed into the probe, do D10, R33 and R34 stay inside their ratings with no time limit?

Why it matters: the cathode supply can hold 10 mA into the probe until someone turns it off; a part that cooks opens the protection
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "With the cathode's 10 mA pushed into the probe, do D10, R33 and R34 stay inside their ratings with no time limit?"
DOMAIN = 'thermal'
WHY = 'the cathode supply can hold 10 mA into the probe until someone turns it off; a part that cooks opens the protection'


def answer(board):
    i, d9 = P.project().get("cathode_fault_a"), P.row(board, "D10")
    rows = {r: (P.ohms(board, r), P.watts(P.attr(board, r, r"^Power")))
            for r in ("R33", "R34")}
    miss = P.need(cathode_fault_current=i, D9_row=d9)
    miss += [f"could not read {r}'s value or power rating"
             for r, v in rows.items() if None in v]
    if miss:
        return doubtlib.unknown(miss)
    ta = 50.0
    p9 = i * d9["vbr_max"]
    tj = ta + p9 * d9["rth_ja"]
    ev = [f"fault {i * 1e3:g} mA held for ever; ambient {ta:g} C assumed",
          f"D10 takes all of it: {p9:.2f} W x {d9['rth_ja']:g} C/W -> Tj {tj:.0f} C "
          f"of {d9['tj_max']:g} C (RthJA is for the datasheet's pads: give D10 "
          "copper at layout)"]
    bad, use = [], []
    if tj > d9["tj_max"]:
        bad.append({"refs": ["D10"], "nets": ["/TVS_M"], "msg": f"Tj {tj:.0f} C"})
    for r, (ohm, w) in rows.items():
        p = i * i * ohm
        use.append(p / w)
        ev.append(f"{r}: if all {i * 1e3:g} mA went this way, {p:.2f} W of "
                  f"{w:g} W ({p / w:.0%})")
        if p > w:
            bad.append({"refs": [r], "nets": [], "msg": f"{p:.2f} W over {w:g} W"})
    ev += [P.src(P.project())] + P.cite(board, "D10")
    if bad:
        return doubtlib.failed(bad, ev)
    return doubtlib.passed(ev, f"D10 {d9['tj_max'] - tj:.0f} C under its limit; "
                               f"resistors at {max(use):.0%} or less")
