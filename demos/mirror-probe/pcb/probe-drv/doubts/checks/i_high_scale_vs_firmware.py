"""Does the firmware's HIGH-range full scale match the board's shunt, INA149 and U11B gain, so its 8 mA overcurrent trip can fire?

Why it matters: a wrong scale misreads every current; an overcurrent trip above the 10 mA hardware clamp never fires
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the firmware's HIGH-range full scale match the board's shunt, INA149 and U11B gain, so its 8 mA overcurrent trip can fire?"
DOMAIN = 'fw'
WHY = 'a wrong scale misreads every current; an overcurrent trip above the 10 mA hardware clamp never fires'


def answer(board):
    g, clamp = P.high_gain(board), P.hw_clamp_a(board)
    fs = P.fw(board, P.HAL, "ADC_FS_V")
    ihi, trip = P.fw(board, P.CFG, "PC_I_HIGH_FS_A"), P.fw(board, P.CFG, "PC_I_TRIP_A")
    miss = P.need(HIGH_gain=g, U12_clamp_thresholds=clamp, ADC_FS_V=fs,
                  PC_I_HIGH_FS_A=ihi, PC_I_TRIP_A=trip)
    if miss:
        return doubtlib.unknown(miss)
    true_fs = fs / g[0]
    ratio = ihi / true_fs
    real_trip = trip / ratio
    ev = [f"shunt {g[1]:g} ohm x INA149 gain 1 x R37/R36 {g[2]:.4f} = "
          f"{g[0] / 1e3:.4f} V/mA",
          f"ADC full scale {fs:g} V is {true_fs * 1e3:.2f} mA; firmware says "
          f"{ihi * 1e3:g} mA ({P.fw_at(board, P.CFG, 'PC_I_HIGH_FS_A')})",
          f"U12 clamps the current at +/-{clamp * 1e3:.2f} mA (R48/R49/R50)",
          f"the {trip * 1e3:g} mA firmware trip "
          f"({P.fw_at(board, P.CFG, 'PC_I_TRIP_A')}) is {real_trip * 1e3:.1f} mA "
          "of real current at ihi_gain 1.0"] + P.cite(board, "U10")
    if abs(ratio - 1) <= 0.01 and real_trip < clamp:
        return doubtlib.passed(ev, f"scale within {abs(ratio - 1):.2%}")
    return doubtlib.failed([{
        "refs": ["R33", "R36", "R37", "R38", "R39", "U11"], "nets": ["/HIGH"],
        "msg": f"HIGH reads {ratio:.3f} x the real current, and the "
               f"{trip * 1e3:g} mA trip needs {real_trip * 1e3:.1f} mA, "
               + ("past" if real_trip > clamp else "below")
               + f" the {clamp * 1e3:.1f} mA hardware clamp"
               + (", so it can never fire" if real_trip > clamp else "")}],
        ev, f"scale {ratio - 1:+.1%}")
