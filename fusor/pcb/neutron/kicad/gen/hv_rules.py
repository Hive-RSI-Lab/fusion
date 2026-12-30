"""Append the neutron board's HV spacing rules to its .kicad_dru and give
every HV net a net class of its own in the .kicad_pro.

rules_gen's `voltages` path puts each HV net in one wide class, which
would push the router's per-net floor of a ladder node to its worst pair
(a CW node next to its own diode would be held 7 mm off). Here instead:

* kicad/hv_nets.json gives each HV net as V = dc + g1*s1 + g2*s2 (kV):
  s1/s2 are the two boost switch-node swings, so two ladder nodes that
  swing together are held to their real difference, not the range sum.
* HV to low-voltage (any net not in an HV class), by NetName so
  route_auto carries it into the DSN as the net's floor:
  - nets above s_kv (set S): clearance and creepage lv_*_mm (10 mm);
  - the rest: IPC-2221 row `row` at the net's peak. Row A6 is "external
    component lead/termination, uncoated"; its values are at or above
    the coated rows (A5 assembly coating, B4 permanent polymer) at every
    voltage here, so they hold for coated copper. Bare uncoated traces
    fall under row B2 (2.5 mm at 301-500 V, +0.005 mm/V above 500 V),
    which this board does NOT meet everywhere: the conformal coating
    is a hard gate of the build (README, fab notes), not an option.
* HV to HV: IPC row `row` at the worst-case difference, one rule per
  clearance bin, by NetClass so the router's floors are not inflated.
* No waivers: the bridging caps' leads are formed to 12 mm pitch
  (formed_caps.py), so `waive` in hv_nets.json stays empty.

The block between the markers is replaced on each run: run it after
every rules_gen.   python3 kicad/gen/hv_rules.py
"""
import json
import sys
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path

KICAD = Path(__file__).resolve().parents[1]
BEGIN, END = "# >>> neutron_hv (kicad/gen/hv_rules.py)", "# <<< neutron_hv"

BAND_UPPER_V = [15, 30, 50, 100, 150, 170, 250, 300, 500]
ROWS = {"A6": ([0.13, 0.25, 0.40, 0.50, 0.80, 0.80, 0.80, 0.80, 1.50], 0.00305),
        "B4": ([0.05, 0.05, 0.13, 0.13, 0.40, 0.40, 0.40, 0.40, 0.80], 0.00305)}


def row_mm(dv_v, row):
    table, slope = ROWS[row]
    for ub, val in zip(BAND_UPPER_V, table):
        if dv_v <= ub:
            return val
    return table[-1] + slope * (dv_v - 500)


def ceil01(x):
    return round(-(-x * 10 // 1) / 10, 1)


def klass(spec, n):
    return ("HVS_" if peak(spec, n) > spec["s_kv"] else "HVM_") + n


def volts(spec, n, s1, s2):
    dc, g1, g2 = spec["nets"][n]
    return dc + g1 * s1 + g2 * s2


def peak(spec, n):
    return volts(spec, n, spec["swing1_kv"], spec["swing2_kv"])


def dv_kv(spec, a, b):
    return max(abs(volts(spec, a, s1, s2) - volts(spec, b, s1, s2))
               for s1, s2 in product((0, spec["swing1_kv"]),
                                     (0, spec["swing2_kv"])))


def write_classes(spec):
    pro = next(KICAD.glob("*.kicad_pro"))
    d = json.loads(pro.read_text())
    ns = d.get("net_settings") or {}
    d["net_settings"] = ns
    classes = [c for c in ns.get("classes", []) if not
               c.get("name", "").startswith(("HVS_", "HVM_"))]
    tmpl = next((c for c in classes if c.get("name") == "Default"), {})
    pats = [p for p in ns.get("netclass_patterns") or []
            if not p.get("netclass", "").startswith(("HVS_", "HVM_"))]
    for n in spec["nets"]:
        c = dict(tmpl)
        c.update({"name": klass(spec, n), "track_width": spec["hv_track_mm"],
                  "clearance": 0.2, "priority": 0})
        classes.append(c)
        pats.append({"netclass": klass(spec, n), "pattern": f"/{n}"})
    ns["classes"], ns["netclass_patterns"] = classes, pats
    pro.write_text(json.dumps(d, indent=2) + "\n")


def main():
    spec = json.loads((KICAD / "hv_nets.json").read_text())
    write_classes(spec)
    dru = next(KICAD.glob("*.kicad_dru"))
    row = spec["row"]
    out = [BEGIN, f"# HV spacing: IPC-2221 row {row} (external component "
           f"leads, uncoated; >= rows A5/B4 coated), set S "
           f"(> {spec['s_kv']} kV) {spec['lv_clearance_s_mm']} mm "
           f"clearance and {spec['lv_creepage_mm']} mm creepage to LV",
           "# Bare traces would need row B2 (uncoated board): conformal "
           "coating of the HV area is a hard gate (README)."]
    for n in spec["nets"]:
        pk = peak(spec, n)
        s = pk > spec["s_kv"]
        c = spec["lv_clearance_s_mm"] if s else ceil01(row_mm(pk * 1000, row))
        cond = (f"(A.NetName == '/{n}' && B.NetClass != 'HV*') || "
                f"(B.NetName == '/{n}' && A.NetClass != 'HV*')")
        out += [f'(rule "nhv_lv_{n}"', f"\t(constraint clearance (min {c}mm))"]
        if s:
            out.append(f"\t(constraint creepage (min {spec['lv_creepage_mm']}mm))")
        out += [f'\t(condition "{cond}")', ")"]
    bins = defaultdict(list)
    for a, b in combinations(spec["nets"], 2):
        c = ceil01(row_mm(dv_kv(spec, a, b) * 1000, row))
        if c > 0.2:
            bins[c].append((a, b))
    for c in sorted(bins):
        terms = []
        for a, b in bins[c]:
            ka, kb = klass(spec, a), klass(spec, b)
            terms.append(f"(A.NetClass == '{ka}' && B.NetClass == '{kb}')")
            terms.append(f"(A.NetClass == '{kb}' && B.NetClass == '{ka}')")
        out += [f'(rule "nhv_hv_{c}mm"', f"\t(constraint clearance (min {c}mm))",
                f'\t(condition "{" || ".join(terms)}")', ")"]
    for ref, mm in spec["waive"].items():
        out += [f'(rule "nhv_stub_{ref}"', f"\t(constraint clearance (min {mm}mm))",
                f"\t(condition \"A.intersectsCourtyard('{ref}') && "
                f"B.intersectsCourtyard('{ref}')\")", ")",
                f'(rule "nhv_own_{ref}"', f"\t(constraint clearance (min {mm}mm))",
                f"\t(condition \"A.memberOfFootprint('{ref}') && "
                f"B.memberOfFootprint('{ref}')\")", ")"]
    out.append(END)
    text = dru.read_text()
    if BEGIN in text:
        tail = text.index(END) + len(END) if END in text else len(text)
        text = text[:text.index(BEGIN)] + text[tail:]
    dru.write_text(text.rstrip("\n") + "\n" + "\n".join(out) + "\n")
    print(json.dumps({"dru": str(dru), "nets": len(spec["nets"]),
                      "bins": {str(k): len(v) for k, v in sorted(bins.items())}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
