# LEARNINGS -  (workspace learnings)

Workspace-local. Every entry gets a date, tags (stage tag first: P0-P10), and a
one-line claim as its title. `learnings.py compile --workspace .` turns new
entries into `learnings/queue.yaml`; the `promote` verb rules on them.
Research tasks (research.py close) append their entries here automatically.

## 2026-12-14 [P2][research][knowledge][interface:usb] research task interface-usb-1: 6 verified record(s) for interface:usb
Gap: research interface 'usb': populate diff-pair, return-path, emi, esd, decoupling, constraints-emission (application delta only - principle parents exist)
Operating point: {"gap_mm": 0.2444, "impedance_ohm": 90, "max_skew_mm": 2, "max_uncoupled_mm": 5}
Missing classes: diff-pair, return-path, emi, esd, decoupling, constraints-emission

Verified records (second reader signed). Promotion = the research verb's promote step (copies record + sources into the library), then the queue ruling with kind knowledge_record targeting reference/knowledge/records/<id>.yaml, then the owner's approval block:
- usb-constraints-emission [constraints-emission] research/records/usb-constraints-emission.yaml
- usb-esd-array-at-connector-short-ground [esd] research/records/usb-esd-array-at-connector-short-ground.yaml
- usb-fs-pair-90ohm-symmetric-no-stubs [diff-pair] research/records/usb-fs-pair-90ohm-symmetric-no-stubs.yaml
- usb-pair-aggressor-and-antenna-separation [emi] research/records/usb-pair-aggressor-and-antenna-separation.yaml
- usb-pair-continuous-ground-reference [return-path] research/records/usb-pair-continuous-ground-reference.yaml
- usb-vbus-entry-and-module-rail-decoupling [decoupling] research/records/usb-vbus-entry-and-module-rail-decoupling.yaml
Sources (quarantined, sha-pinned in the task ledger):
- research/sources/esp-hardware-design-guidelines-en-master-esp32s3.pdf tier vendor-layout sha256 92c7fe15956f <https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/esp-hardware-design-guidelines-en-master-esp32s3.pdf>
- research/sources/spraar7j.pdf tier cross-vendor sha256 4a14e9b00afc <https://www.ti.com/lit/pdf/spraar7>
- research/sources/usblc6-2.pdf tier vendor-layout sha256 bc30154f310c <https://www.st.com/resource/en/datasheet/usblc6-2.pdf>
Task file: research/tasks/interface-usb-1.json

## 2026-12-14 [P2][research][knowledge][block:B10] research task block-series-voltage-reference-1: 3 verified record(s) for block:B10
Gap: research block 'series-voltage-reference': populate sourcing
Operating point: {"ambient_max_c": 40, "board_layers": 4, "initial_accuracy_max_pct": 0.2, "iout_a": 0.001, "iout_ua": 500, "load_kind": "switched-cap", "output_cap_kind": "datasheet-defined", "vin_v": 5.0, "vout_v": 2.5}
Missing classes: sourcing

Verified records (second reader signed). Promotion = the research verb's promote step (copies record + sources into the library), then the queue ruling with kind knowledge_record targeting reference/knowledge/records/<id>.yaml, then the owner's approval block:
- series-voltage-reference-orderable-number-is-the-spec [sourcing] research/records/series-voltage-reference-orderable-number-is-the-spec.yaml
- series-voltage-reference-solder-shift-in-0p2-budget [sourcing] research/records/series-voltage-reference-solder-shift-in-0p2-budget.yaml
- series-voltage-reference-sot23-0p2-class-grade-ladder [sourcing] research/records/series-voltage-reference-sot23-0p2-class-grade-ladder.yaml
Sources (quarantined, sha-pinned in the task ledger):
- research/sources/ref30.pdf tier vendor-layout sha256 71c2732f8244 <https://www.ti.com/lit/ds/symlink/ref30.pdf>
- research/sources/21653c.pdf tier cross-vendor sha256 096ae31c379d <https://ww1.microchip.com/downloads/en/DeviceDoc/21653c.pdf>
Task file: research/tasks/block-series-voltage-reference-1.json

## 2026-12-14 [P2][research][knowledge][block:B3] research task block-boost-1: 10 verified record(s) for block:B3
Gap: research block 'boost': produce its coverage checklist, then populate it
Operating point: {"board_layers": 4, "integration_kind": "integrated-fet", "iout_a": 0.4, "pdiss_w": 0.85, "rectifier_kind": "diode", "source_kind": "usb", "switching_kind": "hard", "vin_v": 5.0, "vout_v": 12.0}
Missing classes: coverage-checklist

Verified records (second reader signed). Promotion = the research verb's promote step (copies record + sources into the library), then the queue ruling with kind knowledge_record targeting reference/knowledge/records/<id>.yaml, then the owner's approval block:
- boost-constraints-emission [constraints-emission] research/records/boost-constraints-emission.yaml
- boost-enable-softstart-sequencing [sequencing] research/records/boost-enable-softstart-sequencing.yaml
- boost-fb-divider-compensation [feedback] research/records/boost-fb-divider-compensation.yaml
- boost-io-capacitors-dc-bias [decoupling] research/records/boost-io-capacitors-dc-bias.yaml
- boost-no-disconnect-inrush [inrush] research/records/boost-no-disconnect-inrush.yaml
- boost-output-hot-loop [power-loop, emi] research/records/boost-output-hot-loop.yaml
- boost-output-loop-placement [power-loop, emi] research/records/boost-output-loop-placement.yaml
- boost-power-control-ground-join [return-path] research/records/boost-power-control-ground-join.yaml
- boost-rectifier-selection-thermal [selection, thermal] research/records/boost-rectifier-selection-thermal.yaml
- boost-switch-current-selection [selection] research/records/boost-switch-current-selection.yaml
Coverage checklist(s) for an independent verifier (checklist_verify.py packet / rule):
- boost research/checklists/boost.yaml (10 classes)
Sources (quarantined, sha-pinned in the task ledger):
- research/sources/tps61085.pdf tier vendor-layout sha256 1bb954788393 <https://www.ti.com/lit/ds/symlink/tps61085.pdf>
- research/sources/slva372d.pdf tier vendor-appnote sha256 27f8a71623f2 <https://www.ti.com/lit/an/slva372d/slva372d.pdf>
- research/sources/00002085a.pdf tier cross-vendor sha256 40323b1d2590 <https://ww1.microchip.com/downloads/en/appnotes/00002085a.pdf>
Task file: research/tasks/block-boost-1.json

## 2026-12-14 [P2][research][knowledge][block:B2] research task block-linear-regulator-1: 1 verified record(s) for block:B2
Gap: research block 'linear-regulator': populate decoupling (application delta only - principle parents exist)
Operating point: {"board_layers": 4, "cooling_kind": "natural-convection", "cout_stability_kind": "ceramic-stable", "iout_a": 0.4, "pdiss_w": 0.78, "source_kind": "usb", "tab_net_kind": "vout", "variant_kind": "fixed", "vin_v": 5.0, "vout_v": 3.3}
Missing classes: decoupling

Verified records (second reader signed). Promotion = the research verb's promote step (copies record + sources into the library), then the queue ruling with kind knowledge_record targeting reference/knowledge/records/<id>.yaml, then the owner's approval block:
- linear-regulator-ceramic-stable-io-caps [decoupling] research/records/linear-regulator-ceramic-stable-io-caps.yaml
Sources (quarantined, sha-pinned in the task ledger):
- research/sources/tlv1117lv.pdf tier vendor-layout sha256 84091b2a9521 <https://www.ti.com/lit/ds/symlink/tlv1117lv.pdf>
- research/sources/ldl1117.pdf tier cross-vendor sha256 ffbb9e03f7f6 <https://www.st.com/resource/en/datasheet/ldl1117.pdf>
Task file: research/tasks/block-linear-regulator-1.json

## 2026-12-14 [P2][research][knowledge][block:B4] research task block-linear-regulator-2: 2 verified record(s) for block:B4
Gap: research block 'linear-regulator': populate thermal-via, decoupling (application delta only - principle parents exist)
Operating point: {"board_layers": 4, "cooling_kind": "natural-convection", "cout_stability_kind": "ceramic-stable", "iout_a": 0.04, "pdiss_w": 0.28, "tab_net_kind": "none", "variant_kind": "fixed", "vin_v": 12.0, "vout_v": 5.0}
Missing classes: thermal-via, decoupling

Verified records (second reader signed). Promotion = the research verb's promote step (copies record + sources into the library), then the queue ruling with kind knowledge_record targeting reference/knowledge/records/<id>.yaml, then the owner's approval block:
- linear-regulator-lp2985-low-noise-cap-set [decoupling] research/records/linear-regulator-lp2985-low-noise-cap-set.yaml
- linear-regulator-no-tab-sot23-lead-copper-vias [thermal-via] research/records/linear-regulator-no-tab-sot23-lead-copper-vias.yaml
Sources (quarantined, sha-pinned in the task ledger):
- research/sources/lp2985.pdf tier vendor-layout sha256 29a9758cb28a <https://www.ti.com/lit/ds/symlink/lp2985.pdf>
- research/sources/sbva076a.pdf tier vendor-appnote sha256 b2c3b0289204 <https://www.ti.com/lit/an/sbva076a/sbva076a.pdf>
- research/sources/slvae85a.pdf tier vendor-appnote sha256 db5b9c175dae <https://www.ti.com/lit/an/slvae85a/slvae85a.pdf>
Task file: research/tasks/block-linear-regulator-2.json
