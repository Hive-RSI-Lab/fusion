# LEARNINGS -  (workspace learnings)

Workspace-local. Every entry gets a date, tags (stage tag first: P0-P10), and a
one-line claim as its title. `learnings.py compile --workspace .` turns new
entries into `learnings/queue.yaml`; the `promote` verb rules on them.
Research tasks (research.py close) append their entries here automatically.

## 2026-12-14 [P2][research][knowledge][block:inv_neg] research task block-inverting-buck-boost-1: 8 verified record(s) for block:inv_neg
Gap: research block 'inverting-buck-boost': produce its coverage checklist, then populate it
Operating point: {"fsw_khz": 300, "iout_a": 0.05, "switching_kind": "hard", "vin_v": 24, "vout_v": -55.6}
Missing classes: coverage-checklist

Verified records (second reader signed). Promotion = the research verb's promote step (copies record + sources into the library), then the queue ruling with kind knowledge_record targeting reference/knowledge/records/<id>.yaml, then the owner's approval block:
- inverting-buck-boost-cio-cout-capacitors [decoupling] research/records/inverting-buck-boost-cio-cout-capacitors.yaml
- inverting-buck-boost-cot-ripple-injection [feedback] research/records/inverting-buck-boost-cot-ripple-injection.yaml
- inverting-buck-boost-current-derating [selection, thermal] research/records/inverting-buck-boost-current-derating.yaml
- inverting-buck-boost-feedback-rhp-zero [feedback] research/records/inverting-buck-boost-feedback-rhp-zero.yaml
- inverting-buck-boost-hot-loop-on-negative-rail [power-loop, emi, return-path, thermal-via] research/records/inverting-buck-boost-hot-loop-on-negative-rail.yaml
- inverting-buck-boost-ic-ground-is-negative-rail [selection, return-path] research/records/inverting-buck-boost-ic-ground-is-negative-rail.yaml
- inverting-buck-boost-level-shift-startup-clamp [sequencing] research/records/inverting-buck-boost-level-shift-startup-clamp.yaml
- inverting-buck-boost-vin-plus-vout-budget [selection] research/records/inverting-buck-boost-vin-plus-vout-budget.yaml
Coverage checklist(s) for an independent verifier (checklist_verify.py packet / rule):
- inverting-buck-boost research/checklists/inverting-buck-boost.yaml (11 classes)
Sources (quarantined, sha-pinned in the task ledger):
- research/sources/lm5164.pdf tier vendor-layout sha256 cce03619fbe1 <https://www.ti.com/lit/ds/symlink/lm5164.pdf>
- research/sources/snva856b.pdf tier vendor-appnote sha256 806345f00ea5 <https://www.ti.com/lit/an/snva856/snva856.pdf>
- research/sources/snvaa61.pdf tier vendor-appnote sha256 d22dcc768a64 <https://www.ti.com/lit/an/snvaa61/snvaa61.pdf>
- research/sources/smbj.pdf tier cross-vendor sha256 1b65b57a4311 <https://www.vishay.com/docs/88392/smbj.pdf>
Task file: research/tasks/block-inverting-buck-boost-1.json

## 2026-12-14 [P2][research][knowledge][block:sweep_drv] research task block-hv-opamp-driver-1: 8 verified record(s) for block:sweep_drv
Gap: research block 'hv-opamp-driver': produce its coverage checklist, then populate it
Operating point: {"iout_a": 0.01, "vout_v": -52.5, "vsupply_v": 79.6}
Missing classes: coverage-checklist

Verified records (second reader signed). Promotion = the research verb's promote step (copies record + sources into the library), then the queue ruling with kind knowledge_record targeting reference/knowledge/records/<id>.yaml, then the owner's approval block:
- hv-opamp-driver-capacitive-load-isolation [feedback] research/records/hv-opamp-driver-capacitive-load-isolation.yaml
- hv-opamp-driver-enable-flag-logic-reference [sequencing] research/records/hv-opamp-driver-enable-flag-logic-reference.yaml
- hv-opamp-driver-hv-pin-spacing-guard [creepage] research/records/hv-opamp-driver-hv-pin-spacing-guard.yaml
- hv-opamp-driver-output-stage-dissipation [thermal] research/records/hv-opamp-driver-output-stage-dissipation.yaml
- hv-opamp-driver-output-swing-and-cm-headroom [selection] research/records/hv-opamp-driver-output-swing-and-cm-headroom.yaml
- hv-opamp-driver-pin-clamp-current-limit [esd] research/records/hv-opamp-driver-pin-clamp-current-limit.yaml
- hv-opamp-driver-powerpad-v-minus-copper [thermal-via, thermal] research/records/hv-opamp-driver-powerpad-v-minus-copper.yaml
- hv-opamp-driver-supply-bypass-rating [decoupling] research/records/hv-opamp-driver-supply-bypass-rating.yaml
Coverage checklist(s) for an independent verifier (checklist_verify.py packet / rule):
- hv-opamp-driver research/checklists/hv-opamp-driver.yaml (8 classes)
Sources (quarantined, sha-pinned in the task ledger):
- research/sources/opa455.pdf tier vendor-layout sha256 5c0ae11b8950 <https://www.ti.com/lit/ds/symlink/opa455.pdf>
- research/sources/sboa022.pdf tier vendor-appnote sha256 d592e7099336 <https://www.ti.com/lit/an/sboa022/sboa022.pdf>
Task file: research/tasks/block-hv-opamp-driver-1.json

## 2026-12-14 [P4][schematic][generator] Multi-unit symbols overflow a frame cell sized from all pins
A flow-frame generator that allocates one cell per part from the symbol's pin extents (all units together) under-sizes multi-unit symbols: `Sheet.add_component` puts units 2..N to the right of unit 1 (`schlib._place_units`), outside that cell. On this board the TLV7022 unit B's INB+ stub landed on the stub of its own decoupling cap (a +3V3 power symbol), which joined VPD_C to +3V3; ERC showed it only as `multiple_net_names`. Fix: add the `_place_units` gap for each extra unit to the cell width (`_units_extra` in kicad/gen/root.py). Find it fast: union-find the wires and labels and print the coordinate where the two names meet.
