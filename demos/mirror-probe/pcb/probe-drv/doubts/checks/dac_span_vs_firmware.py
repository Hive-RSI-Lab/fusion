"""Does the DAC span the firmware sets map the -50..+20 V setpoints onto the probe through the driver's gain network?

Why it matters: a wrong DAC span sweeps the probe to the wrong voltages: every bias above some point pins at the op-amp rail
"""
import re
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does the DAC span the firmware sets map the -50..+20 V setpoints onto the probe through the driver's gain network?"
DOMAIN = 'fw'
WHY = 'a wrong DAC span sweeps the probe to the wrong voltages: every bias above some point pins at the op-amp rail'


def answer(board):
    line, sw = P.driver_line(board), P.swing(board)
    d = P.row(board, "U6")
    hal = P.fw_text(board, P.HAL)
    g, o = P.fw(board, P.CFG, "PC_DRV_GAIN"), P.fw(board, P.CFG, "PC_DRV_OFFSET_V")
    fs, full = P.fw(board, P.CFG, "PC_DAC_FS_V"), P.fw(board, P.CFG, "PC_DAC_FULL")
    lo, hi = P.fw(board, P.CFG, "PC_SET_V_MIN"), P.fw(board, P.CFG, "PC_SET_V_MAX")
    m = re.search(r"dac_reg\(0x0?4,\s*(0x[0-9a-fA-F]+)\)", hal or "")
    miss = P.need(driver_network=line, driver_swing=sw, DAC_row=d,
                  PC_DRV_GAIN=g, PC_DRV_OFFSET_V=o, PC_DAC_FS_V=fs,
                  PC_DAC_FULL=full, PC_SET_V_MIN=lo, PC_SET_V_MAX=hi,
                  GAIN_write=m)
    if miss:
        return doubtlib.unknown(miss)
    reg = int(m.group(1), 16)
    span = d["vref_int"] * (2 if reg & 1 else 1) / (2 if reg & 0x100 else 1)
    k, b = line
    dmin = (lo - o) / g                     # PC_DAC_MIN_V

    def code(v):                            # pc_core.c pc_dac_code()
        x = max((v - o) / g, dmin)
        return min(max(round(x / fs * full), 0), int(full))

    def real(v):
        return min(max(k * code(v) / full * span + b, sw[0]), sw[1])

    pts = (lo, -25.0, 0.0, hi)
    errs = {v: real(v) - v for v in pts}
    worst = max(abs(e) for e in errs.values())
    ev = [f"board: VDRV = {k:.3f} x VDAC {b:+.3f} V (driver Rf/Rg/Ro, VREF 2.5 V)",
          f"firmware: VDRV = {g:g} x VDAC {o:+g} V "
          f"({P.fw_at(board, P.CFG, 'PC_DRV_GAIN')}), code = VDAC/{fs:g} x {full:g}",
          f"firmware writes GAIN = 0x{reg:04x} "
          f"({P.fw_at(board, P.HAL, 'dac_reg.0x04')}): DAC spans 0..{span:g} V",
          f"lowest code is the {lo:g} V code, VDAC {dmin:.4f} V; "
          f"full scale gives {k * span + b:+.2f} V",
          "setpoint -> probe: " + ", ".join(
              f"{v:g} -> {real(v):.2f} V" for v in pts),
          f"U7 output limits {sw[0]:.1f}..{sw[1]:.1f} V"] + P.cite(board, "U6", "U7")
    if worst <= 0.25 and abs(span - fs) < 1e-6:
        return doubtlib.passed(ev, f"worst setpoint error {worst:.3f} V")
    return doubtlib.failed([{
        "refs": ["U6", "U7"], "nets": ["/DAC_OUT", "/VDRV"],
        "msg": f"firmware gain/offset {g:g}/{o:+g} and DAC span {span:g} V "
               f"against board {k:.3f}/{b:+.3f} and {fs:g} V: worst setpoint "
               f"error {worst:.2f} V"}], ev, f"worst setpoint error {worst:.2f} V")
