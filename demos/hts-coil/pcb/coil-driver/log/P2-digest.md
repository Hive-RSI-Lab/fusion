# P2 digest: coil-driver

- Architecture written by the architect agent: architecture/blocks.md, sheets.md, power_tree.md, stackup.md, constraints.json, design/calcs.yaml (ledger passes).
- Six sheets: power, mcu, analog_front, loop, safety, io. GPIO map unchanged from DESIGN.md 3.3.
- Stackup JLC04161H-1080B, 4 layers.
- Overcurrent trip 72 mV per shunt (48 A) after the coordinator's spec change; x40 amps on +3V3 with 0.36 V swing headroom.
- Relaxed: ADS1220 #2 PGA bypass gain 4; heater PTC 0.75 A hold; Hall divided by 0.75.
- Coverage: 7 slots, 2 covered, 5 gaps -> research tasks block-boost-1, interface-usb-1, block-linear-regulator-1, block-linear-regulator-2, block-series-voltage-reference-1.
- Open: VBUS 2.09 A worst case (3 A supply recommended), 74LVC1G123 K factor, comparator CM range, +5V_A LDO package thermal.
