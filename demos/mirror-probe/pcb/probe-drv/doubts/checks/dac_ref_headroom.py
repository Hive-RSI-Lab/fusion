"""Does the DAC's 2.5 V reference fit the headroom its +5V supply allows with the REF-DIV setting the firmware writes?

Why it matters: out of the rec-ops headroom the DAC raises a reference alarm and drives 0 V, which here is the -52 V end of the sweep
"""
import re
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the DAC's 2.5 V reference fit the headroom its +5V supply allows with the REF-DIV setting the firmware writes?"
DOMAIN = 'analog'
WHY = 'out of the rec-ops headroom the DAC raises a reference alarm and drives 0 V, which here is the -52 V end of the sweep'


def answer(board):
    d, vdd = P.row(board, "U6"), board.supply("U6") or board.rail("+5V")
    hal = P.fw_text(board, P.HAL)
    m = re.search(r"dac_reg\(0x0?4,\s*(0x[0-9a-fA-F]+)\)", hal or "")
    miss = P.need(DAC_row=d, DAC_VDD=vdd, GAIN_write=m)
    if miss:
        return doubtlib.unknown(miss)
    if isinstance(vdd, tuple):
        vdd = vdd[-1]
    reg = int(m.group(1), 16)
    others = sorted({r for r, _ in board.nets["/DAC_REF"] if r != "U6"})
    driven = [r for r in others if not r.startswith(("C", "TP"))]
    limit = vdd * (1.0 if reg & 0x100 else d["refdiv0_vref_max_of_vdd"])
    ev = [f"firmware writes GAIN = 0x{reg:04x} "
          f"({P.fw_at(board, P.HAL, 'dac_reg.0x04')}): REF-DIV = "
          f"{1 if reg & 0x100 else 0}",
          f"VDD = {vdd:.3f} V, so VREFIO may be at most {limit:.3f} V",
          f"VREFIO (/DAC_REF) carries only {', '.join(others)}: the internal "
          f"{d['vref_int']} V reference runs it"] + P.cite(board, "U6")
    if driven:
        return doubtlib.unknown([f"/DAC_REF is also driven by {driven}"], ev)
    gap = limit - d["vref_int"]
    if gap >= 0:
        return doubtlib.passed(ev, f"{gap:.3f} V of reference headroom")
    return doubtlib.failed([{
        "refs": ["U6"], "nets": ["+5V", "/DAC_REF"],
        "msg": f"the 2.5 V reference is {-gap * 1e3:.0f} mV over 0.5 x VDD at "
               "the nominal rail; the regulator's tolerance decides whether "
               "the DAC alarms, and an alarm drives 0 V = the -52.5 V end"}],
        ev, f"{gap * 1e3:.0f} mV")
