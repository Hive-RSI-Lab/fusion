# P7 digest (routing), coil-driver

- Gates: drc_routed PASS 0/0 (attempt 2; attempt 1 failed on 7 C102/R102 silk warnings). check_silk pass. 0 unconnected.
- Order: route_critical (power: VBUS at 1.45 mm, BST_SW, +12V, HEAT_P; then the USB pair), GND/+3V3 stitch vias, route_auto --tries 3 (341 open to 0), route_quality and route_improve, VBUS transition fix, route_cleanup snap to 45 degrees (89 snapped, 138 jogs merged), teardrops (823 of 830), silk_place.
- USB pair: 90 ohm, skew 0.305 mm; via counts 4 vs 2 accepted (12 Mbit/s).
- VBUS: J101 A4B9 was joined by a 0.025 mm sliver. A 0.55 mm F.Cu neck inside the J101 courtyard, added vias and per-tap current overrides (from a DC solve) clear check_current. Two +3V3 single-via warnings stay, advisory (plane-fed).
- check_diffpair: 12 warnings, all judged in Decided lines. 10 are "trunk is open" on pairs whose far ends fan out to separate resistors; pcb-flow PR #1950 rewords that message.
- pcb-flow fixes found on this board: #1943, #1944, #1945, #1947 (diff-pair gap rule), #1950, #1952 (remediation doc).
- Owed to P8: check_ratings on the 0.8 mm HEAT_P neck at 1.5 A; verify parity warning (extra_footprint).
