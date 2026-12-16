"""Do the leakage and offset terms on the shunt's probe side stay below the 0.1 uA the LOW range must read?

Why it matters: the VPROBE divider, TVS leakage and INA149 offset all flow through the shunt; above 0.1 uA the low end of the I-V curve is noise
"""
import re
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Do the leakage and offset terms on the shunt's probe side stay below the 0.1 uA the LOW range must read?"
DOMAIN = 'analog'
WHY = 'the VPROBE divider, TVS leakage and INA149 offset all flow through the shunt; above 0.1 uA the low end of the I-V curve is noise'


def answer(board):
    pr, vmid, g = P.project(), board.rail("/VMID"), P.high_gain(board)
    t, m = P.r_between(board, "/PROBE", "/VPDIV"), P.r_between(board, "/VPDIV", "/VMID")
    ina, amp, d9 = P.row(board, "U10"), P.row(board, "U9"), P.row(board, "D10")
    st = P.fw(board, P.CFG, "PC_ST_I_MAX_A")
    cfg_c = P.fw_text(board, "components/probe_core/src/pc_core.c")
    miss = P.need(project=pr or None, VMID=vmid, shunt=g, R42=t, R43=m,
                  INA149_row=ina, OPA455_row=amp, D9_row=d9, PC_ST_I_MAX_A=st,
                  pc_core=cfg_c)
    if miss:
        return doubtlib.unknown(miss)
    rs, (lo, hi) = g[1], pr["sweep_v"]
    # The difference stage subtracts V12 from INA_OUT with four resistors;
    # a ratio error between the two halves leaves eps x (V12 - VMID) at HIGH,
    # worst case 4 x tolerance / (1 + G) referred to the input (G = Rb/Ra).
    hs = [P.res_between(board, a, b) for a, b in (("/INA_OUT", "/HP"),
          ("/HP", "/VMID"), ("/V12", "/HN"), ("/HN", "/HIGH"))]
    tols = [float(m.group(1)) / 100 for r in sum(hs, [])
            for m in [re.search(r"([0-9.]+)\s*%", board.value(r))] if m]
    tol = max(tols) if len(tols) == 4 else 0.01
    v12 = board.rail("/V12") or 12.0
    mis = 4 * tol * (v12 - vmid) / (1 + g[2]) * g[2] / g[0]
    want = pr["i_min_a"]
    div = {v: (v - vmid) / (t + m) for v in (lo, 0.0, hi)}
    peak = max(abs(x) for x in div.values())
    terms = [
        (f"VPROBE divider R42 + R43 ({(t + m) / 1e6:.2f} Mohm to VMID), "
         + ", ".join(f"{x * 1e6:+.2f} uA at {v:g} V" for v, x in div.items()), peak),
        ("INA149 offset", ina["offset_v_max"] / rs),
        ("U9 follower offset", amp["vos_max"] / rs),
        (f"INA149 CMRR over the {hi - lo:g} V sweep",
         (hi - lo) * 10 ** (-ina["cmrr_db_min"] / 20) / rs),
        ("D10 leakage at 58 V, datasheet maximum (typical is far lower)",
         d9["ir_a"]),
        (f"HIGH-stage resistor mismatch, 4 x {tol * 100:g}% on R36-R39 against "
         f"the {v12 - vmid:.2f} V between V12 and VMID, through 1 + G = "
         f"{1 + g[2]:.3f}", mis)]
    ev = [f"{n}: up to {x * 1e6:.2f} uA" for n, x in terms]
    cfg_h = P.fw_text(board, P.CFG) or ""
    ms = re.search(r"#define\s+PC_DIV_S\s+\(?\s*1(?:\.0*)?f?\s*/\s*([0-9.]+(?:[eE][-+]?\d+)?)f?", cfg_h)
    rdiv = float(ms.group(1)) if ms else None
    omax = P.fw(board, P.CFG, "PC_ST_OFF_MAX_A")
    ev += [f"the LOW range must read {want * 1e6:g} uA (DESIGN.md)",
           f"the firmware's self-test fits LOW against VPROBE with the probe "
           f"open: residual under {st * 1e9:g} nA "
           f"({P.fw_at(board, P.CFG, 'PC_ST_I_MAX_A')}), slope near PC_DIV_S "
           f"= 1/{rdiv / 1e6 if rdiv else 0:.2f} Mohm, offset under "
           f"{(omax or 0) * 1e6:g} uA ({P.fw_at(board, P.CFG, 'PC_ST_OFF_MAX_A')})",
           f"every LOW sample subtracts the fitted slope x VPROBE and the "
           f"offset ({P.fw_at(board, 'components/probe_core/src/pc_core.c', 'g_lo - leak')})"]
    ev += P.cite(board, "U10", "U9", "D10")
    bad = []
    uses = "PC_DIV_S" in cfg_c and re.search(r"g_lo\s*-\s*leak", cfg_c)
    if peak > st and not (uses and rdiv and abs(rdiv / (t + m) - 1) < 0.01):
        bad.append({"refs": ["R42", "R43"], "nets": ["/PROBE"],
                    "msg": f"the probe's own voltage divider draws {peak * 1e6:.1f} "
                           f"uA through the shunt at {lo:g} V, {peak / want:.0f}x "
                           f"the smallest current to measure, and the firmware "
                           f"does not subtract it (PC_DIV_S "
                           f"{'1/%.4g' % rdiv if rdiv else 'missing'} against "
                           f"1/{t + m:.4g} ohm)"})
    off = terms[1][1] + terms[2][1] + terms[5][1]
    if omax is None or off > omax:
        bad.append({"refs": ["U10", "U9", "R36", "R37", "R38", "R39"], "nets": ["/INA_OUT"],
                    "msg": f"amplifier offsets and HIGH-stage mismatch add up to {off * 1e6:.1f} uA, more "
                           f"than the {(omax or 0) * 1e6:g} uA the self-test accepts"})
    if bad:
        return doubtlib.failed(bad, ev, f"{peak / want:.0f}x the 0.1 uA floor")
    return doubtlib.combine([], [], ev, "divider and offsets subtracted in firmware")
