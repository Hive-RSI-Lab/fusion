"""Does the hardware trip latch drive the driver enable from the right Q pin, set on a window fault and clear on FAULT_CLR?

Why it matters: the wrong Q pin holds the driver off forever or never disables it on a fault
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = 'Does the hardware trip latch drive the driver enable from the right Q pin, set on a window fault and clear on FAULT_CLR?'
DOMAIN = 'safety'
WHY = 'the wrong Q pin holds the driver off forever or never disables it on a fault'


def answer(board):
    r = P.row(board, "U14")
    if not r:
        return doubtlib.unknown(["no pinout row for U14"])

    def n(ref, pin):
        return (board.pins[ref].get(str(pin)) or {}).get("net")

    def to(net, other):
        return bool(P.res_between(board, net, other))

    u8 = {k: P.pin_net(board, "U8", k) for k in ("A", "B", "Y")}
    buf = [b for b in P.by_mpn(board, r"74LVC1G17")
           if (board.pins[b].get("2") or {}).get("net") == "/TRIP_SD"]
    tests = [
        ("U14 Q-bar (pin 3) drives /HWTRIP", n("U14", r["pin_qn"]) == "/HWTRIP"),
        ("U14 Q (pin 5) is left open",
         str(n("U14", r["pin_q"])).startswith("unconnected-")),
        ("U14 D is GND, so a FAULT_CLR edge sets Q-bar high (armed)",
         n("U14", r["pin_d"]) == "GND"),
        ("U14 CP is /FAULT_CLR, pulled down",
         n("U14", r["pin_cp"]) == "/FAULT_CLR" and to("/FAULT_CLR", "GND")),
        ("U14 SD-bar is /TRIP_SDB: low forces Q-bar low (tripped)",
         n("U14", r["pin_sdn"]) == "/TRIP_SDB"),
        ("a non-inverting Schmitt buffer (74LVC1G17) on +3V3 drives /TRIP_SDB "
         "from /TRIP_SD, so the slow RC edge reaches SD-bar clean, same polarity",
         len(buf) == 1 and n(buf[0], 2) == "/TRIP_SD" and n(buf[0], 4) == "/TRIP_SDB"
         and n(buf[0], 5) == "+3V3" and n(buf[0], 3) == "GND"),
        ("U14 RD-bar is tied high", n("U14", r["pin_rdn"]) == "+3V3"),
        ("/TRIP_SD is pulled up and C53 holds it low at power-up (starts tripped)",
         to("/TRIP_SD", "+3V3") and {"/TRIP_SD", "GND"} == set(P.two_nets(board, "C53"))),
        ("both U13 outputs share /TRIP_SD and are open-drain",
         P.pin_net(board, "U13", "OUTA") == P.pin_net(board, "U13", "OUTB")
         == "/TRIP_SD" and bool((P.row(board, "U13") or {}).get("open_drain"))),
        ("U8 ANDs /DRV_EN and /HWTRIP into /DRV_ED",
         {u8["A"], u8["B"]} == {"/DRV_EN", "/HWTRIP"} and u8["Y"] == "/DRV_ED"),
        ("/DRV_ED is U7's E/D (active high), pulled down",
         P.pin_net(board, "U7", "E/D") == "/DRV_ED" and to("/DRV_ED", "GND")),
        ("U7 E/D COM is GND", P.pin_net(board, "U7", "E/DCOM") == "GND"),
    ]
    bad = [f"not so: {t}" for t, ok in tests if not ok]
    ev = [t for t, ok in tests if ok] + P.cite(board, "U14", "U13")
    if bad:
        return doubtlib.failed(bad, ev)
    return doubtlib.passed(ev, f"all {len(tests)} links of the trip path read right")
