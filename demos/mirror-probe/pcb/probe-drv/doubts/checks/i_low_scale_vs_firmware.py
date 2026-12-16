"""Does the firmware's LOW-range full scale match the board's x159 stage on HIGH?

Why it matters: a wrong scale reads every small current off by the ratio, and the range-switch point moves
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the firmware's LOW-range full scale match the board's x159 stage on HIGH?"
DOMAIN = 'fw'
WHY = 'a wrong scale reads every small current off by the ratio, and the range-switch point moves'


def answer(board):
    g, lg = P.high_gain(board), P.low_gain(board)
    fs, ilo = P.fw(board, P.HAL, "ADC_FS_V"), P.fw(board, P.CFG, "PC_I_LOW_FS_A")
    miss = P.need(HIGH_gain=g, LOW_gain=lg, ADC_FS_V=fs, PC_I_LOW_FS_A=ilo)
    if miss:
        return doubtlib.unknown(miss)
    true_fs = fs / (g[0] * lg)
    ratio = ilo / true_fs
    ev = [f"LOW = HIGH x (1 + R41/R40) = x{lg:g}: {g[0] * lg / 1e6:.4f} V/uA",
          f"ADC full scale {fs:g} V is {true_fs * 1e6:.2f} uA; firmware says "
          f"{ilo * 1e6:g} uA ({P.fw_at(board, P.CFG, 'PC_I_LOW_FS_A')})",
          "ilo_gain defaults to 1.0; a bench calibration within 0.5..2 could "
          "absorb the error"]
    if abs(ratio - 1) <= 0.01:
        return doubtlib.passed(ev, f"scale within {abs(ratio - 1):.2%}")
    return doubtlib.failed([{
        "refs": ["R40", "R41"], "nets": ["/LOW"],
        "msg": f"LOW reads {ratio:.3f} x the real current ({ratio - 1:+.1%})"}],
        ev, f"scale {ratio - 1:+.1%}")
