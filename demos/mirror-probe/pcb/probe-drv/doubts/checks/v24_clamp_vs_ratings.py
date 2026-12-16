"""Does every part on +24V survive the input TVS D2's clamp voltage?

Why it matters: a surge clamped at 38.9 V still kills a part rated 35 V
"""
import sys
from pathlib import Path

import doubtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _probe as P  # noqa: E402

QUESTION = "Does every part on +24V survive the input TVS D2's clamp voltage?"
DOMAIN = 'power'
WHY = 'a surge clamped at 38.9 V still kills a part rated 35 V'


# part: (the pin or rating, facts key, what the rating is measured to)
LOADS = {"U1": ("vin_abs_max", 0), "U4": ("vin_abs_max", 0),
         "U10": ("vs_abs_max", 0), "U3": ("vin_gnd_abs_max", 1),
         "U7": ("vs_abs_max", 1), "U9": ("vs_abs_max", 1)}
# parts fed from +24V through a series resistor and a zener to GND:
# (part, supply pin names, facts key of the rating)
CLAMPED = (("U4", ("VIN", "IN"), "vin_abs_max"),
           ("U10", ("V+", "VS+", "VS"), "vs_abs_max"))


def answer(board):
    d2, vneg = P.row(board, "D2"), board.rail("/VNEG")
    miss = P.need(D2_row=d2, VNEG=vneg)
    if miss:
        return doubtlib.unknown(miss)
    ics = {r for r, _ in board.nets["+24V"] if r.startswith("U")}
    unknown = [f"no rating on file for {r} on +24V" for r in sorted(ics - set(LOADS))]
    ev = [f"D2 clamps +24V at {d2['vc']:g} V at {d2['ipp']:g} A",
          "F1 is not judged here: it sits before Q1 and D2 (/VIN_RAW - /VIN_F) "
          "and sees the surge only if it trips",
          "the capacitors' voltage ratings are check_ratings.py's job"]
    bad, worst = [], None
    sup = P.facts().get("supply_24v") or {}
    for ref, pins, key in CLAMPED:
        if ref not in board.comps or ref in ics:
            continue
        pin = next((n for n in (P.pin_net(board, ref, x) for x in pins) if n), None)
        rser = P.r_between(board, "+24V", pin) if pin else None
        zs = [r for r in board.refs("D") if pin and set(P.two_nets(board, r) or ())
              == {pin, "GND"} and (P.row(board, r) or {}).get("vz_max")]
        zr, ur = (P.row(board, zs[0]) if zs else None), P.row(board, ref)
        if None in (rser, zr, ur) or key not in (ur or {}):
            unknown.append(f"{ref} is no longer straight on +24V and its supply "
                           "clamp (series resistor and zener) could not be read")
            continue
        z = zs[0]
        rref = P.res_between(board, "+24V", pin)[0]
        prat = P.watts(P.attr(board, rref, r"^Power"))
        iz = max(0.0, d2["vc"] - zr["vz_max"]) / (rser + zr["zzt_ohm"])
        v = zr["vz_max"] + iz * zr["zzt_ohm"]
        m = 1 - v / ur[key]
        worst = m if worst is None else min(worst, m)
        ev.append(f"{ref} {board.mpn(ref)} sits behind {rref} {rser:g} ohm and {z} "
                  f"{board.mpn(z)}: at D2's {d2['vc']:g} V clamp the zener "
                  f"takes {iz * 1e3:.1f} mA and holds {ref} at {v:.1f} V of "
                  f"{ur[key]:g} V ({m:+.0%})")
        if ur.get("vs_op_max"):
            ev.append(f"{ref}'s operating supply limit is {ur['vs_op_max']:g} V: "
                      f"the surge peak {v:.1f} V is "
                      + ("inside it" if v <= ur["vs_op_max"] else "above it (a "
                         "transient only, under the absolute maximum)"))
        # Steady worst cases: +24V held at D2's top breakdown (above it D2
        # takes amps and F1 opens), and at the supply's own top.
        for label, vs in (("D2's top breakdown", d2["vbr_max"]),
                          ("the supply's top", sup.get("v_max"))):
            if vs is None:
                continue
            isd = max(0.0, vs - zr["vz_min"]) / rser
            pz, pr = isd * zr["vz_max"], isd ** 2 * rser
            if isd == 0:
                ev.append(f"held at {label} {vs:g} V, {z} stays off (its "
                          f"{zr['vz_min']:g} V minimum is above it)")
            else:
                ev.append(f"held at {label} {vs:g} V, {z} takes {isd * 1e3:.1f} mA "
                          f"({pz * 1e3:.0f} mW of {zr['pd_w'] * 1e3:.0f} mW) and "
                          f"{rref} burns {pr * 1e3:.0f} mW"
                          + (f" of {prat * 1e3:.0f} mW" if prat else ""))
            if pz > zr["pd_w"] or (prat and pr > prat):
                bad.append({"refs": [z, rref], "nets": [pin], "msg":
                            f"{z} or {rref} runs over its power rating with "
                            f"+24V held at {vs:g} V"})
        if v > ur[key]:
            bad.append({"refs": [ref, z], "nets": [pin], "msg":
                        f"{ref} sees {v:.1f} V at D2's clamp, over its "
                        f"{ur[key]:g} V absolute maximum"})
        ev += P.cite(board, ref, z)
    for ref in sorted(ics & set(LOADS)):
        key, to_neg = LOADS[ref]
        r = P.row(board, ref)
        if not r:
            unknown.append(f"no facts row for {ref}")
            continue
        v = d2["vc"] + (abs(vneg) if to_neg else 0)
        m = 1 - v / r[key]
        worst = m if worst is None else min(worst, m)
        ev.append(f"{ref} {board.mpn(ref)}: {v:.1f} V of {r[key]:g} V ({m:+.0%})")
        if v > r[key]:
            bad.append({"refs": [ref, "D2"], "nets": ["+24V"],
                        "msg": f"{ref} {board.mpn(ref)} sees {v:.1f} V at D2's "
                               f"clamp, over its {r[key]:g} V absolute maximum"})
    ev += P.cite(board, "D2", *sorted(ics & set(LOADS)))
    return doubtlib.combine(bad, unknown, ev, f"{worst:+.0%} at the tightest")
