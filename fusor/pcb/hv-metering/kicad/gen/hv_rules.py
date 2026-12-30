"""Append the in-oil HV spacing rules to the board's .kicad_dru.

rules_gen knows IPC-2221 in air only (60 kV there would want ~180 mm), so
the oil rules are hand-set from HV-DESIGN.md section 8: <= 2 kV/mm across
an oil gap and <= 1 kV/mm along a surface under oil, taken here with 2x
margin on the gap: clearance >= CLEAR mm/kV and creepage >= CREEP mm/kV of
the worst voltage between two net groups. kicad/hv_nets.json lists the
groups (nets with their lowest and highest voltage in kV in the worst
case). Group pairs whose need is above the base rule are merged into
one rule per distinct need (clearance, creepage). KiCad's creepage
check follows the board surface around routed slots and notches.

The block between the oil_hv markers is replaced on each run, so run it
after every rules_gen.
  python3 kicad/gen/hv_rules.py
"""
import json
import sys
from itertools import combinations
from pathlib import Path

KICAD = Path(__file__).resolve().parents[1]
BEGIN, END = "# >>> oil_hv (kicad/gen/hv_rules.py)", "# <<< oil_hv"


def cond(g):
    return "(" + " || ".join(f"{s}.NetName == '{n}'" for n in g["nets"]
                             for s in ("X",)) + ")"


def side(g, s):
    return cond(g).replace("X.", f"{s}.")


def main():
    spec = json.loads((KICAD / "hv_nets.json").read_text())
    dru = next(KICAD.glob("*.kicad_dru"))
    clear_k, creep_k = spec["clearance_mm_per_kv"], spec["creepage_mm_per_kv"]
    base_c, base_p = spec["base_clearance_mm"], spec["base_creepage_mm"]
    # optional floor on creepage between any two distinct groups (rows)
    pair_p = spec.get("pair_min_creepage_mm", 0.0)
    out = [BEGIN,
           f"# oil: clearance {clear_k} mm/kV, creepage {creep_k} mm/kV of "
           f"the worst-case voltage; base {base_c} / {base_p} mm",
           '(rule "oil_hv_base_clearance"',
           f"\t(constraint clearance (min {base_c}mm))",
           "\t(condition \"A.Net != B.Net && A.Type != 'Zone' && B.Type != 'Zone'\")",
           ")",
           '(rule "oil_hv_base_creepage"',
           f"\t(constraint creepage (min {base_p}mm))",
           ")"]
    n = 0
    merged = {}
    groups = spec["groups"]
    for g1, g2 in combinations(groups, 2):
        dv = max(abs(g1["vmax"] - g2["vmin"]), abs(g2["vmax"] - g1["vmin"]))
        c, p = round(dv * clear_k, 2), max(round(dv * creep_k, 2), pair_p)
        if c <= base_c and p <= base_p:
            continue
        pair = (f"({side(g1, 'A')} && {side(g2, 'B')}) || "
                f"({side(g2, 'A')} && {side(g1, 'B')})")
        merged.setdefault((max(c, base_c), max(p, base_p)), []).append(pair)
    # one rule per spacing need (a long chain has ~30 distinct needs but
    # ~470 group pairs); the condition is the OR of every pair needing it
    for (c, p), pairs in sorted(merged.items()):
        out += [f'(rule "oil_hv_{c}mm_{p}mm"',
                f"\t(constraint clearance (min {c}mm))",
                f"\t(constraint creepage (min {p}mm))",
                f'\t(condition "{" || ".join(pairs)}")', ")"]
        n += 1
    out.append(END)
    text = dru.read_text()
    if BEGIN in text:
        # rules_gen keeps custom rules but may drop the END comment: the
        # oil block is always last, so cut from BEGIN to END or to the end.
        tail = text.index(END) + len(END) if END in text else len(text)
        text = text[:text.index(BEGIN)] + text[tail:]
    dru.write_text(text.rstrip("\n") + "\n" + "\n".join(out) + "\n")
    print(json.dumps({"dru": str(dru), "pair_rules": n}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
