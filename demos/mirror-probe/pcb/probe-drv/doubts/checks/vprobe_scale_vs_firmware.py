"""Does the firmware turn the VPROBE and VDRV channels into volts with the board's divider ratio and its VMID offset?

Why it matters: a missed offset reads every probe voltage off by a constant, which shifts Vf and Vp in each I-V fit
"""
import re
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the firmware turn the VPROBE and VDRV channels into volts with the board's divider ratio and its VMID offset?"
DOMAIN = 'fw'
WHY = 'a missed offset reads every probe voltage off by a constant, which shifts Vf and Vp in each I-V fit'


def answer(board):
    hal, vmid = P.fw_text(board, P.HAL), board.rail("/VMID")
    ratio, tol = P.fw(board, P.HAL, "VPROBE_RATIO"), P.fw(board, P.CFG, "PC_ST_V_TOL")
    fvm = P.fw(board, P.CFG, "PC_VMID_V")
    arms = {"VPROBE": ("/PROBE", "/VPDIV", "v_probe"),
            "VDRV": ("/VDRV", "/VDSNS", "v_drv")}
    miss = P.need(firmware=hal, VMID=vmid, VPROBE_RATIO=ratio, PC_ST_V_TOL=tol)
    if miss:
        return doubtlib.unknown(miss)
    ev, bad = [], []
    for name, (top, mid, var) in arms.items():
        a, b = P.r_between(board, top, mid), P.r_between(board, mid, "/VMID")
        if None in (a, b):
            return doubtlib.unknown([f"no {name} divider {top} - {mid} - /VMID"])
        k = (a + b) / b
        ln = next((x.strip() for x in hal.splitlines()
                   if re.search(rf"in->{var}\s*=", x)), "")
        ev.append(f"{name}: (Rtop + Rbot)/Rbot = {k:.3f} against the firmware's "
                  f"{ratio:g}; the bottom and the ADC's N input sit on /VMID, so "
                  f"V = reading x {k:.3f} + {vmid:g}. Firmware: `{ln}`")
        if abs(k / ratio - 1) > 0.002:
            bad.append({"refs": [], "nets": [mid],
                        "msg": f"{name} ratio {k:.3f}, firmware {ratio:g}"})
        if not re.search(r"\+\s*\w*(VMID|OFFSET|1\.25)|(VMID|OFFSET)\w*\s*\+", ln, re.I) \
                or (fvm is not None and abs(fvm - vmid) > 0.01):
            bad.append({"refs": [], "nets": [mid, "/VMID"],
                        "msg": f"{name} reads {vmid:.2f} V low at every bias: "
                               f"the divider returns to VMID and the firmware "
                               f"adds no offset (self-test allows {tol:g} V)"})
    if bad:
        return doubtlib.failed(bad, ev, f"offset {-vmid:+.2f} V")
    return doubtlib.passed(ev, "ratio within 0.2 %, offset applied")
