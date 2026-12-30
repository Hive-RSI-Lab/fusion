# P4 brief shared by every schematic-block agent (coil-driver)

**Your role.** Read `~/modules/pcb-flow/agents/schematic-block.md` and follow it exactly. The reference pattern is `~/modules/pcb-flow/tests/s7_regen/hierdemo/`.

**Workspace.** `~/projects/fusion/demos/hts-coil/pcb/coil-driver` (call it WS). Set it up with:
```
eval "$(~/modules/pcb-flow/bin/pcb-flow env)"
export HWDE_BOARDS_ROOT=~/projects/fusion/demos/hts-coil/pcb
```
Run scripts as `~/modules/pcb-flow/bin/pcb-flow <script> [args]`, or with the venv python on `~/modules/pcb-flow/scripts/<script>.py`.

**Inputs.**
- `architecture/sheets.md` gives your sheet's refdes range and its interface nets with their canonical names.
- `architecture/blocks.md` gives the block details and values. `power_tree.md` and `constraints.json` are there too.
- `design/calcs.yaml` is the architect's budget.
- `parts/parts.json`, plus `parts/<lcsc>.json` per IC (datasheet extraction, pinout ground truth).
- `research/` records, `requirements.md`, and the spec in `brief/DESIGN.md` and `brief/safety.md`.

**What you write.** Only these two files:
- `kicad/gen/<sheet>.py`, exposing `build() -> schlib.Sheet`.
- `design/calcs.d/<sheet>.yaml`, your calc ledger.

You may also build your sheet flat into a scratch directory, `$TMPDIR/aa741-<sheet>/`, to run ERC there. Do not write the root generator: one agent stitches the root after all six sheets are in.

**The library.** `lib/aiee.kicad_sym` and `lib/aiee.pretty` are still being pulled.
- Do not edit anything under `lib/`.
- Start with the calc ledger, the pin planning from `parts/<lcsc>.json`, and the generator code.
- Before you build, wait until the file `WS/lib/.aa741-lib-ready` exists. Wait with the Monitor tool and an until-loop, or with a background shell. A foreground `sleep` is blocked. Wait at most 60 minutes; past that, say so in OPEN.
- Then check every symbol with `schlib.py --pins "aiee:<SYMBOL>" --lib lib/aiee.kicad_sym` against the datasheet JSON.
- If a pin type is wrong in the library, or a symbol and its footprint disagree on pin numbers, list it in OPEN with the exact fix. The orchestrator fixes the library once, for every sheet.

**Interface.** Every interface net in sheets.md that touches your sheet is a hierarchical pin with exactly that canonical name. Power rails are global power symbols. List the hierarchical pins you exposed in SUMMARY.

**Firmware rules (DESIGN.md §3.1 and §3.3).**
- The ESP32-S3 pin map is fixed: do not move a pin.
- CMP_OC, CMP_OT, CMP_COIL and LOOP_OK feed firmware edge interrupts. Each needs a clean logic edge: comparator hysteresis, and no RC slow enough to chatter.

**Rules.**
- The repo is public: put no personal details in any file.
- Do not commit or push.
- Nothing is bought, ordered or carted.
- Save nothing about any person in any memory.
- Scratch files go in `$TMPDIR`, prefixed `aa741-<sheet>`.
- Leave every other board, including the `fusor/` ones, alone.

**Finish.** End with the output contract block from your role prompt: FILES / GATE / SUMMARY / OPEN.
