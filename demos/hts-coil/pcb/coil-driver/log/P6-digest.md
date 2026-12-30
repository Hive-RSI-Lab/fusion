# P6 digest (placement), coil-driver

- Board: 100 x 100 mm, 4 layers (In1.Cu GND, In2.Cu +3V3), M3 hole 5 mm in from each corner. 286 footprints, all on the front.
- Gates: place PASS (1 warning: NT601, the net tie, has no courtyard), drc PASS (unconnected 499, expected before routing; not graded at P6).
- Placement: place_seed, then place_anneal. Seed-2 candidate adopted: hpwl 7180 to 4983 mm, crossings 1887 to 472, legal. The seed-1 candidate lost on every metric and failed place and drc.
- Fix round 1 of 8: J608, J610, D602, TP104 and JP601 moved for 2.5 mm hand room at the connectors (connector_mating).
- Silk: silk_place, then silk_fix. DRC silk 141 to 0. 25 refdes are hidden in dense rows; the board guide keeps every reference.
- Crowding: courtyard fill per 10 mm cell is 62 % at most (the U303/U305 analog cluster) and under 40 % in most cells.
- Routability proof (placement.md step 4):
  - Probe with no planes, 1 pass: 0.44. Probe with planes and stitch vias, 3 capped passes: 0.68 (193, then 167, then 152 open, still falling at the 600 s cap).
  - Full route_auto rehearsal on a stitched copy: completion 0.994. KRT and maze finishers did the routing after the Freerouting rung stalled. VBUS was the only net left, near J101/U101/C104, because the rehearsal skipped route_critical, which routes VBUS at its 1.45 mm width first.
  - route_critical --pad-window on the real board: every VBUS, BST_SW, +12V and HEAT_P pad can take its DRU width floor (J101 VBUS pads 2.49 mm widest against 1.45 mm).
  - The rehearsal also left 3 stitch-via pairs under the 0.5 mm hole-to-hole rule, from two stitch_vias runs on one copy. P7 stitches each net once.
- Note for pcb-flow: `stitch_vias --nets power` matched no nets right after planes_gen on this board; naming `+3V3` and `GND` works. Cause not found.
