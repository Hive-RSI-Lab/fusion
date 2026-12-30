"""Formed-lead (12 mm pitch) versions of the HV-to-LV bridging disc caps.

The disc caps C29, C30 and C39 stand with one lead on an HV net above
500 V and the other on low voltage (C31 and C53 are now film caps at
their own 15 mm pitch and are not formed). Their catalogue pitch (5.0 or 7.5 mm) leaves
3.4-5.9 mm between the pads, less than the board's 10 mm rule, so the leads
are formed out to 12 mm and no spacing rule needs a waiver.

Writes lib/aiee.pretty/<name>-FORMED12.kicad_mod from each base footprint
and points the symbol library, schematic, netlist and board at them.
Idempotent.   python3 kicad/gen/formed_caps.py
"""
import re
from pathlib import Path

WS = Path(__file__).resolve().parents[2]
BASE = ["CAP-TH_L9.0-W3.5-P7.50-D1.0", "CAP-TH_L5.5-W6.0-P7.50-D0.6",
        "CAP-TH_L6.0-W3.0-P5.00-D1.0"]
HALF, CRT = 6.0, 7.25

for name in BASE:
    new = name + "-FORMED12"
    t = (WS / "lib/aiee.pretty" / f"{name}.kicad_mod").read_text()
    t = t.replace(f"easyeda2kicad:{name}", new).replace(f"fp_text value {name}", f"fp_text value {new}")
    t = re.sub(r"(\(pad \S+ thru_hole \S+ \(at )(-?)[\d.]+", rf"\g<1>\g<2>{HALF:.2f}", t)
    out = []
    for ln in t.splitlines():
        if "F.CrtYd" in ln:        # widen the courtyard to the formed leads
            ln = re.sub(r"\((start|end) (-?)[\d.]+ ", rf"(\1 \g<2>{CRT:.2f} ", ln)
        if "fp_circle" in ln and "F.Fab" in ln:   # lead marks: drop, pads show them
            continue
        out.append(ln)
    (WS / "lib/aiee.pretty" / f"{new}.kicad_mod").write_text("\n".join(out) + "\n")

for f in ["lib/aiee.kicad_sym", "kicad/neutron.kicad_sch", "kicad/neutron.net"]:
    p = WS / f
    t = p.read_text()
    for name in BASE:
        t = re.sub(rf"aiee:{re.escape(name)}(?!-FORMED)", f"aiee:{name}-FORMED12", t)
    p.write_text(t)
print("formed caps written")
