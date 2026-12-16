"""Do the TLV7022 window thresholds sit outside the driver's swing and inside the TVS clamps, so a cathode fault trips and a sweep never does?

Why it matters: a window inside the sweep trips on every sweep; one beyond the clamps never trips
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Do the TLV7022 window thresholds sit outside the driver's swing and inside the TVS clamps, so a cathode fault trips and a sweep never does?"
DOMAIN = 'analog'
WHY = 'a window inside the sweep trips on every sweep; one beyond the clamps never trips'


def answer(board):
    vref, vmid, sw = board.rail("/VREF"), board.rail("/VMID"), P.swing(board)
    a, b, c = (P.r_between(board, x, y) for x, y in
               (("/VREF", "/TH_HI"), ("/TH_HI", "/TH_LO"), ("/TH_LO", "GND")))
    t, m = P.r_between(board, "/PROBE", "/VPDIV"), P.r_between(board, "/VPDIV", "/VMID")
    d8, d9 = P.row(board, "D9"), P.row(board, "D10")
    miss = P.need(VREF=vref, VMID=vmid, driver_swing=sw, R52=a, R53=b, R54=c,
                  R42=t, R43=m, D8_row=d8, D9_row=d9)
    if miss:
        return doubtlib.unknown(miss)
    pins = {k: P.pin_net(board, "U13", k) for k in ("INA+", "INA-", "INB+", "INB-")}
    if pins != {"INA+": "/TH_HI", "INA-": "/VPD_C", "INB+": "/VPD_C",
                "INB-": "/TH_LO"}:
        return doubtlib.failed([{"refs": ["U13"], "nets": ["/VPD_C"],
                                 "msg": f"the window inputs read {pins}"}])
    k, tot = (t + m) / m, a + b + c

    def corner(sign):
        """Trip points with the 1 % string and 1 % R42 stacked one way."""
        e = 0.01 * sign
        th_hi = vref * (1 - a * (1 - e) / (tot + e * (b + c - a)))
        th_lo = vref * c * (1 + e) / (tot + e * (c - a - b))
        kk = 1 + t * (1 + e) / m
        return vmid + (th_hi - vmid) * kk, vmid + (th_lo - vmid) * (1 + t * (1 - e) / m)

    hi = vmid + (vref * (b + c) / tot - vmid) * k
    lo = vmid + (vref * c / tot - vmid) * k
    (hi_a, lo_a), (hi_b, lo_b) = corner(1), corner(-1)
    his, los = sorted((hi_a, hi_b)), sorted((lo_a, lo_b))
    c_hi, c_lo = d8["vbr_min"], -d9["vbr_min"]
    ev = [f"trips at {hi:+.1f} V ({his[0]:.1f}..{his[1]:.1f}) and {lo:.1f} V "
          f"({los[0]:.1f}..{los[1]:.1f}), 1 % resistors stacked",
          f"the driver can only reach {sw[0]:.1f}..{sw[1]:+.1f} V",
          f"the TVS pair starts to clamp beyond {c_lo:.1f} V and {c_hi:+.1f} V",
          "U13's inputs are the right way round for open-drain outputs pulling "
          "/TRIP_SD low outside the window"] + P.cite(board, "D9", "D10", "U7")
    gaps = {"sweep to the high trip": his[0] - sw[1],
            "high trip to the clamp": c_hi - his[1],
            "low trip to the sweep": sw[0] - los[1],
            "clamp to the low trip": los[0] - c_lo}
    bad = [{"refs": ["U13"], "nets": ["/VPD_C"], "msg": f"{n}: {g:.1f} V"}
           for n, g in gaps.items() if g <= 0]
    if bad:
        return doubtlib.failed(bad, ev)
    n, g = min(gaps.items(), key=lambda x: x[1])
    return doubtlib.passed(ev, f"tightest: {n}, {g:.1f} V")
