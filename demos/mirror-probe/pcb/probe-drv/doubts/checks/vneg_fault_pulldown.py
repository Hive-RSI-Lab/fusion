"""When the cathode pushes the probe below -55 V, does the current through R34/R33 and the clamp to /VNEG drag /VNEG past what the LM5164 and OPA455 survive?

Why it matters: fault current into a rail that cannot sink pumps it more negative until something breaks down
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "When the cathode pushes the probe below -55 V, does the current through R34/R33 and the clamp to /VNEG drag /VNEG past what the LM5164 and OPA455 survive?"
DOMAIN = 'safety'
WHY = 'fault current into a rail that cannot sink pumps it more negative until something breaks down'


def _one(board, pat, nets):
    """The single part matching an MPN pattern that sits on these two nets."""
    hits = [r for r in P.by_mpn(board, pat)
            if set(P.two_nets(board, r) or ()) == set(nets)]
    return hits[0] if len(hits) == 1 else None


def answer(board):
    # The parts by role, found from the netlist (not by refdes).
    d_tvs_m = _one(board, r"SMBJ58", ("/TVS_M", "GND"))     # probe -> breakdown
    d_tvs_p = _one(board, r"SMBJ26", ("/PROBE", "/TVS_M"))  # forward when negative
    d_sch = _one(board, r"BAT46", ("/VDRV", "/VNEG"))       # VNEG -> VDRV
    d_z = _one(board, r"BZG03", ("GND", "/VNEG"))           # rail clamp
    u3 = P.by_mpn(board, r"LM5164")
    u7 = P.pin_net(board, "U7", "V-") and P.row(board, "U7")
    rows = {k: (P.row(board, v) if v else None) for k, v in
            (("tvs_m", d_tvs_m), ("tvs_p", d_tvs_p), ("sch", d_sch), ("z", d_z))}
    u3r = P.row(board, u3[0]) if u3 else None
    sup, i_src = P.facts().get("supply_24v"), P.project().get("cathode_fault_a")
    r_sh, r_pu = P.r_between(board, "/VDRV", "/VSH"), P.r_between(board, "/VSH", "/PROBE")
    vneg, vin = board.rail("/VNEG"), board.rail("+24V")
    miss = P.need(SMBJ58A_on_TVS_M=rows["tvs_m"], SMBJ26A_on_PROBE=rows["tvs_p"],
                  BAT46W_VDRV_VNEG=rows["sch"], BZG03_zener_on_VNEG=rows["z"],
                  LM5164_row=u3r, OPA455_row=u7, supply_24v=sup,
                  cathode_fault_current=i_src, shunt=r_sh, pulse_r=r_pu,
                  VNEG=vneg, V24=vin)
    if miss:
        return doubtlib.unknown(miss)
    tm, tp, sch, z = rows["tvs_m"], rows["tvs_p"], rows["sch"], rows["z"]
    rser = r_sh + r_pu
    vf_si = 0.7
    vcl = tm["vbr_max"] + vf_si           # probe at the 58 V TVS's top breakdown
    # No credit for any load pulling /VNEG back up: the LM5164 cannot sink,
    # so the rail goes as far as the zener lets it (or the probe clamp, if lower).
    v_rail = max(abs(vneg), min(vcl - sch["vf_10ma"], z["vz_max"]))
    i_on = min(i_src, max(0.0, vcl - abs(vneg) - sch["vf_10ma"]) / rser)
    i_off_edge = max(0.0, vcl - sch["vf_10ma"]) / rser   # /VNEG off (0 V)
    i_off = min(i_src, i_off_edge)
    ev = [f"probe held at -{vcl:.1f} V by {d_tvs_m} {board.mpn(d_tvs_m)} at its "
          f"top breakdown {tm['vbr_max']:g} V + {d_tvs_p} forward",
          f"the fault path is /PROBE - {r_pu:g} ohm - /VSH - {r_sh:g} ohm - /VDRV - "
          f"{d_sch} {board.mpn(d_sch)} (forward, {sch['vf_10ma']:g} V max at 10 mA) "
          "- /VNEG; the current leaves /VNEG and pushes it more negative",
          f"no load is credited with pulling /VNEG back up (the LM5164 cannot "
          f"sink): {d_z} {board.mpn(d_z)} stops it at -{z['vz_max']:g} V (its "
          "highest zener voltage)",
          f"rail on: {i_on * 1e3:.1f} mA through {d_sch} at first; rail off "
          f"(before NEG_EN): {i_off * 1e3:.1f} mA steady (the cathode supply's "
          f"{i_src * 1e3:g} mA limit), up to {i_off_edge * 1e3:.0f} mA on a "
          "cable-discharge edge",
          f"{d_sch}'s 0.45 V at 10 mA is under a silicon clamp's ~0.6 V, so it "
          f"takes the current that would otherwise run in U7's output clamp "
          f"(rated {u7['clamp_a_max'] * 1e3:g} mA)"]
    bad, margins = [], []
    i_max = max(i_on, i_off)
    margins.append(1 - i_max / sch["if_max_a"])
    margins.append(1 - i_off_edge / sch["ifrm_a"])
    if i_max > sch["if_max_a"] or i_off_edge > sch["ifrm_a"]:
        bad.append({"refs": [d_sch], "nets": ["/VDRV", "/VNEG"],
                    "msg": f"{i_max * 1e3:.1f} mA steady / {i_off_edge * 1e3:.0f} mA "
                           f"edge over {d_sch}'s {sch['if_max_a'] * 1e3:g} / "
                           f"{sch['ifrm_a'] * 1e3:g} mA"})
    pz = i_max * z["vz_max"]
    margins.append(1 - pz / z["pd_w"])
    ev.append(f"{d_z} at -{z['vz_max']:g} V with the whole {i_max * 1e3:.1f} mA: "
              f"{pz * 1e3:.0f} mW of {z['pd_w']:g} W")
    for v24 in (vin, sup["v_max"]):
        limit = u3r["vin_gnd_abs_max"]
        v_u3 = v24 + v_rail
        ev.append(f"+24V at {v24:g} V, /VNEG at -{v_rail:.1f} V: LM5164 VIN - GND "
                  f"{v_u3:.1f} V of {limit:g} V, OPA455 supply {v_u3:.1f} V of "
                  f"{u7['vs_abs_max']:g} V")
        margins.append(1 - v_u3 / limit)
        if v_u3 > limit:
            bad.append({"refs": [u3[0], d_z], "nets": ["/VNEG"],
                        "msg": f"VIN - GND {v_u3:.1f} V over {limit:g} V"})
        if v_u3 > u7["vs_abs_max"]:
            bad.append({"refs": ["U7", d_z], "nets": ["/VNEG"],
                        "msg": f"OPA455 supply {v_u3:.1f} V over {u7['vs_abs_max']:g} V"})
        # The Schottky's reverse voltage in the same state: /VDRV at U7's top swing.
        vr = v24 - u7["swing_v_plus_10k"] + v_rail
        margins.append(1 - vr / sch["vrrm"])
        ev.append(f"  {d_sch} reverse with /VDRV at U7's top swing: {vr:.1f} V of "
                  f"{sch['vrrm']:g} V")
        if vr > sch["vrrm"]:
            bad.append({"refs": [d_sch], "nets": ["/VDRV", "/VNEG"],
                        "msg": f"{vr:.1f} V reverse over {sch['vrrm']:g} V"})
    d2 = P.row(board, "D2")
    if d2:
        ev.append(f"double fault, not judged: a +24V surge held at D2's {d2['vc']:g} V "
                  f"clamp at the same time as the probe fault would put "
                  f"{d2['vc'] + v_rail:.1f} V across the LM5164")
    ev += P.cite(board, u3[0], "U7", d_tvs_m, d_tvs_p, d_sch, d_z) + [P.src(sup)]
    if bad:
        return doubtlib.failed(bad, ev)
    return doubtlib.passed(ev, f"{min(margins):.0%} at the tightest")
