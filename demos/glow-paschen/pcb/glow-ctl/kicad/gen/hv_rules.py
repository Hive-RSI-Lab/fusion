"""Append the glow-ctl HV divider spacing rules to the board's .kicad_dru.

rules_gen writes the fab and current rules; it does not know the divider
voltages. kicad/hv_nets.json lists the HV net groups by the magnitude of
their worst-case voltage in kV (the board is bipolar, one polarity per
build) and one group "LV" whose nets are "*": every net not in an HV group.
For each pair of groups the need is the largest voltage between them times
clearance_mm_per_kv (and creepage_mm_per_kv); pairs with the same need are
merged into one rule. pair_overrides then set the spacing between the two
pads of one rated HV resistor; they are written last so they take priority
(KiCad: later rules win). KiCad's creepage check follows the board surface
around the slots kicad/gen/slots.py cuts under the resistors.

The block between the glow_hv markers is replaced on each run, so run it
after every rules_gen:
  python3 kicad/gen/hv_rules.py
"""
import json
import sys
from itertools import combinations
from pathlib import Path

KICAD = Path(__file__).resolve().parents[1]
BEGIN, END = "# >>> glow_hv (kicad/gen/hv_rules.py)", "# <<< glow_hv"


def cond(nets, s, hv_all):
    if nets == ["*"]:
        return "(" + " && ".join(f"{s}.NetName != '{n}'" for n in hv_all) + ")"
    return "(" + " || ".join(f"{s}.NetName == '{n}'" for n in nets) + ")"


def main():
    spec = json.loads((KICAD / "hv_nets.json").read_text())
    dru = KICAD / "glow-ctl.kicad_dru"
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
           f"# HV dividers: clearance {ck} mm/kV, creepage {pk} mm/kV of the "
           "worst-case voltage between net groups (kicad/hv_nets.json)"]
    n = 0
    for (c, p), pairs in sorted(merged.items()):
        out += [f'(rule "glow_hv_{c}mm_{p}mm"',
                f"\t(constraint clearance (min {c}mm))",
                f"\t(constraint creepage (min {p}mm))",
                f'\t(condition "A.Net != B.Net && ({" || ".join(pairs)})")', ")"]
        n += 1
    for o in spec.get("pair_overrides", []):
        a, b, mm = o["a"], o["b"], o["mm"]
        tag = (a + "_" + b).replace("/", "")
        out += [f'(rule "glow_hv_pad_{tag}"',
                f"\t(constraint clearance (min {mm}mm))",
                f"\t(constraint creepage (min {mm}mm))",
                f"\t(condition \"(A.NetName == '{a}' && B.NetName == '{b}') || "
                f"(A.NetName == '{b}' && B.NetName == '{a}')\")", ")"]
        n += 1
    # J2 (USB-C 16P) pads sit 0.100 mm apart inside the footprint; JLC's
    # 4-layer floor is 0.09 mm, so pad-to-pad inside J2 only is held to that.
    out += ['(rule "glow_usbc_j2_pads"', "\t(constraint clearance (min 0.09mm))",
            "\t(condition \"A.Type == 'Pad' && B.Type == 'Pad' && "
            "A.memberOfFootprint('J2') && B.memberOfFootprint('J2')\")", ")"]
    n += 1
    out.append(END)
    text = dru.read_text()
    if BEGIN in text:
        tail = text.index(END) + len(END) if END in text else len(text)
        text = text[:text.index(BEGIN)] + text[tail:]
    dru.write_text(text.rstrip("\n") + "\n" + "\n".join(out) + "\n")
    print(json.dumps({"dru": "kicad/glow-ctl.kicad_dru", "rules": n}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
