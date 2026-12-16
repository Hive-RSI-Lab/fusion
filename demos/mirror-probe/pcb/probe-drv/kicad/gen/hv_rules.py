"""Append the probe-drv HV spacing rules (the probe input) to the board's
.kicad_dru. Adapted from glow-ctl's hv_rules.py.

rules_gen writes the fab and current rules; it does not know that /PROBE
can reach the -2 kV cathode sheath. kicad/hv_nets.json lists the HV net
groups by the magnitude of their worst-case voltage in kV, and one group
"LV" whose nets are "*": every net not in an HV group. For each pair of
groups the need is the largest voltage between them times
clearance_mm_per_kv (and creepage_mm_per_kv); pairs with the same need are
merged into one rule. pair_overrides then set the spacing across the rated
protection parts (R_PROT and the HV121 divider top; the TVS pair to GND).
They are written last so they take priority (KiCad: later rules win).
isolation lists net sets that keep a fixed gap to every other net.
pad_waivers set the gap between the pads of one part (vendor or rated
geometry), written last.
KiCad's creepage check follows the board surface around the slots
kicad/gen/slots.py cuts under the two 2512s.

The block between the probe_hv markers is replaced on each run, so run it
after every rules_gen:
  python3 kicad/gen/hv_rules.py
"""
import json
import sys
from itertools import combinations
from pathlib import Path

KICAD = Path(__file__).resolve().parents[1]
BEGIN, END = "# >>> probe_hv (kicad/gen/hv_rules.py)", "# <<< probe_hv"


def cond(nets, s, hv_all):
    if nets == ["*"]:
        return "(" + " && ".join(f"{s}.NetName != '{n}'" for n in hv_all) + ")"
    return "(" + " || ".join(f"{s}.NetName == '{n}'" for n in nets) + ")"


def scope(fps):
    """Limit a pair override to pads of the named footprints (both sides)."""
    if not fps:
        return ""
    ors = " || ".join(f"{s}.memberOfFootprint('{r}')" for r in fps for s in "AB")
    return f" && ({ors})"


def main():
    spec = json.loads((KICAD / "hv_nets.json").read_text())
    dru = KICAD / "probe-drv.kicad_dru"
    ck, pk = spec["clearance_mm_per_kv"], spec["creepage_mm_per_kv"]
    groups = spec["groups"]
    hv_all = [n for g in groups if g["nets"] != ["*"] for n in g["nets"]]
    merged = {}
    for g1, g2 in combinations(groups, 2):
        dv = max(abs(g1["vmax"] - g2["vmin"]), abs(g2["vmax"] - g1["vmin"]))
        c = max(round(dv * ck, 2), spec["base_clearance_mm"])
        p = max(round(dv * pk, 2), spec["base_creepage_mm"])
        if c <= 0 and p <= 0:
            continue
        a1, b1 = cond(g1["nets"], "A", hv_all), cond(g2["nets"], "B", hv_all)
        a2, b2 = cond(g2["nets"], "A", hv_all), cond(g1["nets"], "B", hv_all)
        merged.setdefault((c, p), []).append(f"({a1} && {b1}) || ({a2} && {b2})")
    out = [BEGIN,
           f"# HV probe input: clearance {ck} mm/kV, creepage {pk} mm/kV of the "
           "worst-case voltage between net groups (kicad/hv_nets.json)"]
    n = 0
    for (c, p), pairs in sorted(merged.items()):
        out += [f'(rule "probe_hv_{c}mm_{p}mm"',
                f"\t(constraint clearance (min {c}mm))",
                f"\t(constraint creepage (min {p}mm))",
                f'\t(condition "A.Net != B.Net && ({" || ".join(pairs)})")', ")"]
        n += 1
    for o in spec.get("isolation", []):
        ia, ib = cond(o["nets"], "A", hv_all), cond(o["nets"], "B", hv_all)
        out += [f'(rule "probe_iso_{o["name"]}"',
                f"\t(constraint clearance (min {o['mm']}mm))",
                f"\t(constraint creepage (min {o['mm']}mm))",
                f'\t(condition "({ia} && !{ib}) || ({ib} && !{ia})")', ")"]
        n += 1
    for o in spec.get("pair_overrides", []):
        a, b, mm = o["a"], o["b"], o["mm"]
        tag = (a + "_" + b).replace("/", "")
        pair = (f"((A.NetName == '{a}' && B.NetName == '{b}') || "
                f"(A.NetName == '{b}' && B.NetName == '{a}'))")
        # Clearance is checked item by item, so it can be held to the pads
        # of the listed parts. KiCad's creepage check runs per net pair and
        # does not match memberOfFootprint, so the creepage override is
        # net-only; on the flat board the scoped clearance still forces the
        # full gap between these nets everywhere else (the surface path is
        # never shorter than the straight one), and the slots only add length.
        out += [f'(rule "probe_hv_pad_{tag}"',
                f"\t(constraint clearance (min {mm}mm))",
                f'\t(condition "{pair}' + scope(o.get("footprints")) + '")', ")",
                f'(rule "probe_hv_creep_{tag}"',
                f"\t(constraint creepage (min {mm}mm))",
                f'\t(condition "{pair}")', ")"]
        n += 2
    for o in spec.get("pad_waivers", []):
        r = o["ref"]
        out += [f"# {r}: {o['why']}",
                f'(rule "probe_padwaive_{r}"',
                f"\t(constraint clearance (min {o['mm']}mm))",
                f"\t(condition \"A.Type == 'Pad' && B.Type == 'Pad' && "
                f"A.memberOfFootprint('{r}') && B.memberOfFootprint('{r}')\")", ")"]
        n += 1
    out.append(END)
    text = dru.read_text()
    if BEGIN in text:
        tail = text.index(END) + len(END) if END in text else len(text)
        text = text[:text.index(BEGIN)] + text[tail:]
    dru.write_text(text.rstrip("\n") + "\n" + "\n".join(out) + "\n")
    print(json.dumps({"dru": "kicad/probe-drv.kicad_dru", "rules": n}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
