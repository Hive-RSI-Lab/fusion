"""Root generator for coil-driver: stitches the six sheet generators into one
hierarchical project (kicad/coil-driver.kicad_pro / .kicad_sch plus one
<sheet>.kicad_sch per sheet) with schlib.Project.

Each sheet module is loaded by file path under a unique module name
(io.py would clash with the stdlib io). Every hier pin is exposed on its
sheet box and wired by name to a root local label of the same name, so a
name shared by two or more sheets is one root net (/NAME). Rails are global
power symbols inside the sheets and need no sheet pin.

Before saving, the cross-sheet table (each hier pin name, the sheets that
have it and each one's direction) is printed; a name only one sheet has is
listed under "single".

Rebuild:  python kicad/gen/root.py [OUT_DIR]      (default: kicad/)
Outputs:  coil-driver.kicad_sch + six sheet files + coil-driver.kicad_pro
          + decoupling.json (merged from all sheets).
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
KICAD = HERE.parents[1]
_FLOW = Path(os.environ.get("HWDE_FLOW_ROOT",
                            Path.home() / "modules" / "pcb-flow"))
sys.path.insert(0, str(_FLOW / "scripts"))

import schlib  # noqa: E402

# (module file, unique module name) in build order: power first, it
# registers the aiee project library for the rest.
SHEETS = ["power", "mcu", "analog_front", "loop", "safety", "io"]

# Sheet box top-left and size (mm). Pins stack on the left edge at 2.54 mm
# pitch, so each height clears (pins + 1) * 2.54. Columns leave room on the
# left of each box for the root labels.
BOXES = {
    "mcu":          ((50.8, 30.48), (45.72, 83.82)),
    "analog_front": ((165.1, 30.48), (45.72, 86.36)),
    "safety":       ((279.4, 30.48), (45.72, 50.8)),
    "power":        ((50.8, 139.7), (45.72, 15.24)),
    "loop":         ((165.1, 139.7), (45.72, 43.18)),
    "io":           ((279.4, 139.7), (45.72, 66.04)),
}

# Root PWR_FLAGs: [net]. The other rails are driven by a power_out pin or
# already flagged in their sheet (power: VBUS, GND, +12V, +12V_A, LDO5_IN;
# analog_front: X40_VCC).
# HEAT_P: VBUS -> F601 PTC (passive) -> HEAT_P, so io's power:+VDC symbol
# (value HEAT_P) has no power_out driver. A power symbol + PWR_FLAG alone on
# the root fails KiCad 10 ERC (pin_not_connected: no other HEAT_P item on
# the root page), so the flag hangs on a GLOBAL label of the rail's name,
# which KiCad joins to the power net. kicad-sch-api cannot write a global
# label (schlib note), so power_flag() writes a local label and
# _globalize() turns exactly that label global after the save.
ROOT_FLAGS: list[tuple[str, tuple[float, float]]] = [
    ("HEAT_P", (50.8, 177.8)),
]

def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"cd_{name}",
                                                  HERE.parent / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def build_sheets() -> dict[str, schlib.Sheet]:
    out = {}
    for name in SHEETS:
        sh = _load(name).build(KICAD)
        if sh.name != name:
            raise ValueError(f"{name}.py built sheet {sh.name!r}")
        out[name] = sh
    return out


def interface_table(sheets: dict[str, schlib.Sheet]) -> dict:
    """{net: {sheet: shape}} for every hier pin, and the names only one
    sheet has."""
    table: dict[str, dict[str, str]] = {}
    for name, sh in sheets.items():
        for net, shape in sh.hier_pins.items():
            table.setdefault(net, {})[name] = shape
    single = {n: s for n, s in table.items() if len(s) == 1}
    return {"nets": dict(sorted(table.items())),
            "single": dict(sorted(single.items()))}


def build(sheets: dict[str, schlib.Sheet] | None = None) -> schlib.Project:
    sheets = sheets or build_sheets()
    root = schlib.Sheet("coil-driver", title="coil-driver: root",
                        pwr_base=1, project=KICAD)
    for net, at in ROOT_FLAGS:
        root.power_flag(net, at=at, sym=None, flag=True)
    proj = schlib.Project(root)
    for name in SHEETS:
        at, size = BOXES[name]
        sh = sheets[name]
        proj.add_sheet(sh, at=at, size=size, nets=list(sh.hier_pins))
    return proj


def _globalize(sch: Path, nets: list[str]) -> None:
    """Turn the root's one local label of each flagged rail into a global
    label (shape passive) at the same spot; raise unless exactly one."""
    text = sch.read_text(encoding="utf-8")
    for net in nets:
        head = f'\t(label "{net}"\n'
        if text.count(head) != 1:
            raise ValueError(f"root: {text.count(head)} local labels "
                             f"{net!r}, expected one (the PWR_FLAG's)")
        i = text.index(head)
        end = text.index("\n\t)\n", i)
        body = text[i + len(head):end].replace(
            "(justify right bottom)", "(justify right)")
        text = (text[:i] + f'\t(global_label "{net}"\n'
                f"\t\t(shape passive)\n" + body + text[end:])
    sch.write_text(text, encoding="utf-8")


def _qualify_rails(out_dir: Path, root_sch: Path) -> list[tuple]:
    """Project.save writes each decoupling rail by its in-sheet name; a rail
    that is neither a power symbol nor a hier pin is a sheet-local net, which
    the root netlist calls /<sheet>/<name> (LDO5_IN, LDO5_BYP, X40_VCC).
    Rename those in decoupling.json so netlist_audit finds the rails."""
    import re
    root_text = root_sch.read_text(encoding="utf-8")
    sheet_of: dict[str, str] = {}        # ref -> sheet name
    power: dict[str, set[str]] = {}      # sheet -> power-symbol nets
    hier: dict[str, set[str]] = {}       # sheet -> hier pin names
    for name in SHEETS:
        text = (out_dir / f"{name}.kicad_sch").read_text(encoding="utf-8")
        for ref in re.findall(r'\(property "Reference" "([A-Z]+[0-9]+)"', text):
            sheet_of[ref] = name
        power[name] = set(re.findall(
            r'\(lib_id "power:[^"]+"\).*?\(property "Value" "([^"]+)"',
            text, flags=re.S))
        hier[name] = set(re.findall(r'\(hierarchical_label "([^"]+)"', text))
    assert all(f'"{n}.kicad_sch"' in root_text for n in SHEETS)
    path = out_dir / "decoupling.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    changed = []
    for a in data["associations"]:
        sheet, rail = sheet_of[a["cap"]], a["rail"]
        if rail.startswith("/") or rail in power[sheet]:
            continue
        new = f"/{rail}" if rail in hier[sheet] else f"/{sheet}/{rail}"
        changed.append((a["cap"], rail, new))
        a["rail"] = new
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    return changed


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out_dir = Path(argv[0]) if argv else KICAD
    try:
        sheets = build_sheets()
        table = interface_table(sheets)
        print(json.dumps({"interface": table}, indent=1), file=sys.stderr)
        proj = build(sheets)
        sch = proj.save(out_dir, decoupling=out_dir / "decoupling.json")
        _globalize(sch, [net for net, _at in ROOT_FLAGS])
        rails = _qualify_rails(out_dir, sch)
    except Exception as exc:  # noqa: BLE001  (any error -> exit 2)
        print(json.dumps({"script": "gen.coil-driver", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({
        "script": "gen.coil-driver", "status": "pass",
        "root": str(sch),
        "files": sorted(str(p) for p in out_dir.glob("*.kicad_sch")),
        "single_sheet_pins": table["single"],
        "decoupling_associations": len(proj.decoupling),
        "decoupling_rails_renamed": rails,
        "layout_report": proj.root.layout_report,
    }, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
