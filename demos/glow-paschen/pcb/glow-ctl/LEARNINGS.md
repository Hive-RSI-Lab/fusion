# LEARNINGS - glow-ctl (workspace learnings)

Workspace-local. Every entry gets a date, tags (stage tag first: P0-P10), and a
one-line claim as its title.

## 2026-12-15 [P6][place_anneal][load] On a loaded host, place_anneal's default 80 moves per cluster cannot finish
145 movable clusters at 80 moves each ran past a minute per epoch at load ~50
on 20 cores; three runs died at 40-60 min with no output (the script writes
only at the end). `--moves-per-cluster 12 --max-epochs 110` finished in 31-39
min per seed and still cut HPWL from 5968 mm to 3640 mm (seed 1 of 3, legal, 0
violations). Run seeds in parallel under heavy and pick the best.

## 2026-12-16 [P6][route_probe][load] A route probe that times out inside Freerouting pass 1 is not a routability reading
`route_auto --probe` gave 0.36 completion, but its log shows pass 1 alone took
9 min and the session ended on its timeout mid-pass. Read probe.log before
acting on a low probe; on a loaded host the full ladder is the check.

## 2026-12-16 [P6][place_edit] Pre-routed HV copper makes place_edit refuse without --allow-routed
The divider chains are routed before placement (fixed parts). place_edit
refuses any later op until `--allow-routed`; that is safe when no op touches a
part the pre-route lands on, and drc_routed after routing re-checks it.

## 2026-12-16 [P6][rules][footprint] USB-C 16P footprint pads sit 0.100 mm apart, under the 0.1016 mm floor
The drc gate flags J2's own pads. A scoped rule (pad-to-pad, both in J2, 0.09
mm = JLC 4-layer floor) in kicad/gen/hv_rules.py fixes it without lowering
the board floor.

## P7: route_auto stall guard vs a slow first pass
Freerouting writes no log line and no .ses until a pass completes. On a loaded host (load ~45 on 20 cores) pass 1 of a 445-net board took 9 min in the probe, and in the full route rung 1 went silent past the default 900 s `--stall-s` and was killed as "wedged" with 0 passes. When the probe's pass-1 time is above ~1/3 of `--stall-s`, raise `--stall-s` (3600 used here) rather than reading the kill as a wedged router.
