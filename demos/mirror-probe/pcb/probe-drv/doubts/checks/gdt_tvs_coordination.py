"""Does the probe's GDT spark over below what the TVS chain beside it clamps to, so a cathode arc goes to the GDT and not the TVS?

Why it matters: if the TVS chain clamps below the GDT's minimum sparkover the GDT never fires and every arc lands on a 600 W TVS
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the probe's GDT spark over below what the TVS chain beside it clamps to, so a cathode arc goes to the GDT and not the TVS?"
DOMAIN = 'safety'
WHY = "if the TVS chain clamps below the GDT's minimum sparkover the GDT never fires and every arc lands on a 600 W TVS"


def answer(board):
    if "E1" not in board.comps:
        return doubtlib.passed(["no E1 on the board: no GDT to coordinate; the "
                                "D8/D9 pair is the only surge part on /PROBE"])
    g, d8, d9 = (P.row(board, r) for r in ("E1", "D8", "D9"))
    miss = P.need(E1_row=g, D8_row=d8, D9_row=d9)
    if miss:
        return doubtlib.unknown(miss)
    if set(P.two_nets(board, "E1") or ()) != {"/PROBE", "GND"}:
        return doubtlib.unknown(["E1 is not across /PROBE and GND"])
    chain = (P.pin_net(board, "D8", "C"), P.pin_net(board, "D8", "A"),
             P.pin_net(board, "D9", "A"), P.pin_net(board, "D9", "K"))
    if chain != ("/PROBE", "/TVS_M", "/TVS_M", "GND"):
        return doubtlib.unknown([f"the TVS chain reads {chain}"])
    # Back to back: one avalanches, the other conducts forward (about 1 V;
    # 3.5 V allowed at surge current).
    vf = 3.5
    pos, neg = d8["vc"] + vf, d9["vc"] + vf
    ev = [f"E1 on /PROBE - GND sparks at {g['sparkover_min']:g} V at the least, "
          f"{g['sparkover_typ']:g} V nominal, up to {g['impulse_max']:g} V on a "
          "fast edge",
          f"positive probe: D8 clamps by {pos:.0f} V; negative: D9 by "
          f"{neg:.0f} V at full rated pulse current",
          "E1, D8 and J3's centre pin are one net, so nothing drops the "
          "difference between them"] + P.cite(board, "E1", "D8", "D9")
    worst = max(pos, neg)
    if worst >= g["impulse_max"]:
        return doubtlib.passed(ev, "the GDT fires first")
    return doubtlib.failed([{
        "refs": ["E1", "D8", "D9", "J3"], "nets": ["/PROBE"],
        "msg": f"the TVS pair holds the probe under {worst:.0f} V and E1 needs "
               f"{g['sparkover_min']:g} V or more, so E1 never fires while the "
               "TVS pair is intact: the TVS takes the whole arc"}], ev,
        f"clamp is {worst / g['sparkover_min']:.0%} of the lowest sparkover")
