"""Do U12 and D12/D13 pull the driver input the right way: down on too much sourced current, up on too much sunk current?

Why it matters: a swapped clamp input or diode turns the 10 mA limit into positive feedback that rails the driver
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = 'Do U12 and D12/D13 pull the driver input the right way: down on too much sourced current, up on too much sunk current?'
DOMAIN = 'safety'
WHY = 'a swapped clamp input or diode turns the 10 mA limit into positive feedback that rails the driver'


def answer(board):
    def pn(ref, name):
        return P.pin_net(board, ref, name)

    def to(a, b):
        return bool(P.res_between(board, a, b))

    line, gain, i = P.driver_line(board), P.high_gain(board), P.hw_clamp_a(board)
    miss = P.need(driver_gain=line, HIGH_gain=gain, clamp_current=i)
    if miss:
        return doubtlib.unknown(miss)
    tests = [
        ("U10 IN+ is /VDRV, IN- the shunt's far side through U9: sourced "
         "current raises /INA_OUT", pn("U10", "IN+") == "/VDRV"
         and pn("U10", "IN-") == pn("U9", "OUT") == pn("U9", "-IN")
         and pn("U9", "+IN") is not None),
        ("/INA_OUT feeds U11B's + input, so /HIGH rises with it",
         to("/INA_OUT", "/HP") and pn("U11", "INB+") == "/HP"
         and pn("U11", "OUTB") == "/HIGH"),
        ("U12 - inputs sense /HIGH through R46 and R47",
         to("/HIGH", pn("U12", "-INA")) and to("/HIGH", pn("U12", "-INB"))),
        ("U12A compares with /TH_P, U12B with /TH_N, and /TH_P is the upper tap",
         pn("U12", "+INA") == "/TH_P" and pn("U12", "+INB") == "/TH_N"
         and to("/VREF", "/TH_P") and to("/TH_N", "GND")),
        ("D12 conducts from /DRV_IN into U12A: over-source pulls /DRV_IN down",
         pn("D12", "A") == "/DRV_IN" and pn("D12", "K") == pn("U12", "OUA")),
        ("D13 conducts from U12B into /DRV_IN: over-sink pulls /DRV_IN up",
         pn("D13", "K") == "/DRV_IN" and pn("D13", "A") == pn("U12", "OUTB")),
        ("/DRV_IN is U7's + input: /VDRV follows it",
         pn("U7", "+IN") == "/DRV_IN" and line[0] > 0),
    ]
    bad = [f"not so: {t}" for t, ok in tests if not ok]
    ev = [t for t, ok in tests if ok]
    floor = line[0] * 0.7 + line[1]
    ev += [f"the clamps act at {i * 1e3:.1f} mA",
           f"D12's drop (0.7 V assumed) stops the source clamp at VDRV "
           f"{floor:.0f} V; with the probe held far below that, the trip "
           "comparator is the protection, not this clamp"]
    if bad:
        return doubtlib.failed(bad, ev)
    return doubtlib.passed(ev, f"all {len(tests)} links read right")
