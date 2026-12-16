"""Does the LM5164's EN pin, which floats with /VNEG, get a valid on and off level at start-up and at -55.6 V?

Why it matters: the enable is referenced to the moving negative rail, so a level that works at start-up can be wrong or over-rated once the rail is up
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the LM5164's EN pin, which floats with /VNEG, get a valid on and off level at start-up and at -55.6 V?"
DOMAIN = 'power'
WHY = 'the enable is referenced to the moving negative rail, so a level that works at start-up can be wrong or over-rated once the rail is up'


def answer(board):
    u3, sup = P.row(board, "U3"), P.facts().get("supply_24v")
    en, ref = (P.pin_net(board, "U3", k) for k in ("EN/UVLO", "GND"))
    src = P.pin_net(board, "Q3", "C")
    rt = P.r_between(board, src, en) if src and en else None
    rb = P.r_between(board, en, ref) if en and ref else None
    vneg = board.rail("/VNEG")
    miss = P.need(LM5164_row=u3, supply_24v=sup, upper_resistor=rt,
                  lower_resistor=rb, VNEG=vneg)
    if miss:
        return doubtlib.unknown(miss)
    if P.pin_net(board, "Q3", "E") != "+24V":
        return doubtlib.unknown(["Q3's emitter is not on +24V"])
    k = rb / (rt + rb)
    low = (sup["v_min"] - 0.5) * k          # rail at 0 V, 0.5 V Q3 drop
    high = (sup["v_max"] + abs(vneg)) * k
    ev = [f"start-up (rail 0 V, {sup['v_min']:g} V in): EN {low:.2f} V above the "
          f"LM5164's GND, needs {u3['en_rising_max']:g} V",
          f"running ({sup['v_max']:g} V in, rail {vneg:g} V): EN {high:.1f} V of "
          f"{u3['en_rec_max']:g} V",
          f"Q3 off: {rb / 1e3:g} k ties EN to the LM5164's own GND (0 V), "
          f"under {u3['en_falling_min']:g} V, so it stops"] + P.cite(board, "U3")
    bad = []
    if low < u3["en_rising_max"]:
        bad.append(f"EN only {low:.2f} V at start-up")
    if high > u3["en_rec_max"]:
        bad.append(f"EN reaches {high:.0f} V")
    if bad:
        return doubtlib.failed(bad, ev)
    return doubtlib.passed(ev, f"{low / u3['en_rising_max']:.1f}x the threshold "
                           f"at start-up, {1 - high / u3['en_rec_max']:.0%} at the top")
