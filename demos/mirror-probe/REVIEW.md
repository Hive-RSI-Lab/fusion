# mirror-probe: independent review and fixes

An agent that did not build this package reviewed it on Opus on 2026-12-16. It read safety.md, DESIGN.md, BUILD.md, BOM.csv, sw/ and the probe board's blocks.md, and recomputed the field and stray-field numbers. It found no blockers, 4 major problems and 6 minor ones. A second Opus review checked the mechanics (cad/) after the enclosure was re-laid; see *Mechanics* below.

It confirmed these without changes:
- The field model: minimum 5.53 mT at z = 143.5 mm, mirror ratios 24.2 and 47.5.
- The stray-field distances in safety.md: about 0.6 mT at 300 mm and 0.4 mT at 350 mm.
- The HV interlock order, and that the probe sits at 0 V before the driver is enabled.
- The firmware's scaling and limits against blocks.md (12 mA and 118.8 µA full scale, the VNEG divider, the probe dividers, the comparator thresholds).

**Tests at review:** firmware host tests 31 in 3 programs, host 30 OK.

**Tests after the fixes:** firmware host tests 54 in 3 programs (8 + 14 + 32), 0 failures; host 36 OK, no skips; QEMU and CAD as listed at the end.

## Major

| # | Finding | Fix |
|---|---|---|
| 1 | The fill gas is mostly air. The pump floor is 3.3-5 Pa and runs are at 8 Pa. At the old leak mark (1 Pa/min) the 20 % pressure window ran out after about two positions, so a scan could not finish | BUILD step 6 purges three times (fill to about 100 Pa, pump to base). The leak mark for this demo is 0.1 Pa/min, ten times tighter than glow-paschen (DESIGN §2, *Gas purity*). `scan --purged` lets the host track an argon-fraction lower bound from base and fill pressures, logs it per position, and warns under 80 %. When the window runs out the host asks the operator to pump down and refill, then carries on (it no longer aborts) |
| 2 | A probe parked at 0 V acts as a second anode and pulls the plasma potential | The firmware holds the probe at a park voltage in READY and after each sweep: default −30 V, set with `set park` between −50 and 0 V (`--park` on the host). A step 6 check sweeps with the probe parked at −50 V and at −30 V; the floating and plasma potentials must agree within 0.5 V |
| 3 | The self-test bounds (200 nA, 6 nS) could fail good boards, and a failed self-test blocks sweeps | Widened to 500 nA worst point (SMBJ58A leakage near standoff is nonlinear) and 40 nS slope (common-mode room for the INA149 and OPA455). A 40 nS error is a 25 MΩ leak, still easy to see. DESIGN, BUILD step 2 and safety.md agree |
| 4 | The 3.2 mm alumina sleeve shadows the field lines the electrons follow | DESIGN says the ion side gives the density and the electron side is indicative only with the magnets on. Te is reported only where the electron gyroradius is over 5 tip radii (z about 85-200 mm at 3 eV). The host marks electron-side results as `e_shadowed` when the magnets are on |

## Minor

| # | Finding | Fix |
|---|---|---|
| 5 | The tip draws the full electron saturation current at the plasma potential (about the whole 2 mA glow), so a sweep 4 V past it drains the discharge | The fine sweep stops 1 V past the plasma potential (`PAST_VP_V = 1.0`); DESIGN wording fixed |
| 6 | The positions nearest the cathode may sit in the cathode dark space | BUILD step 6 measures the dark band. Positions closer than its edge plus 10 mm are left out of the step 7 and step 9 pass marks |
| 7 | The comparator test had a 1 V margin over the driver's current limit and could log an overcurrent instead | The test runs in SAFE with the driver off (the `probe_hv` check runs in every state). It must trip `probe_hv`, and `ready` is refused until `reset`. Duplicate cell removed |
| 8 | Stale constants in sw/README.md and part names in hal_pins.h comments | README gives ±12 mA, ±118.8 µA and VNEG = 2.5 + (Vpin − 2.5)·28. hal_pins.h comments say OPA455 and −55.6 V |
| 9 | The BOM disagreed with DESIGN and the board | Row 7 says OPA455 and LM5164. The KF16 adapter for the new grounded plate is its own row (qty 1). The SMA cable is now a 1 m BNC RG-174 cable, cut at the handle end. The 2 mm banana pair is now a bare 0.5 mm² ferrule crimped over the folded tungsten and the coax centre conductor (tungsten does not take solder) |
| 10 | Small numbers that disagreed across the docs | safety.md says 5-30 Pa while running. sw/README uses `--pressure 8` and the 85-200 mm Te range, and puts `$HOME/.local/bin` on PATH. The fill-pulse comment says under 0.5 Pa (2 ms pulses), as BUILD does. BUILD step 8 says about 4 % less field at the wall |

## Found after the review

| # | Finding | Fix |
|---|---|---|
| 11 | A sim test failed about one run in six with "set refused: sweep running". The self-test event comes at the end of the self-test sweep, but the board then spends PC_PARK_MS ramping back to 0 V before it is READY, and the host's `set park` landed in that window. A real board would refuse it the same way | `Board.prepare()` waits for READY after the self-test event, as `sweep()` already did after a sweep record. 15 repeat runs of the host tests then passed |

## Mechanics

The second Opus review read cad/ (the parts, the assembly, the tests, the drawings), DESIGN.md, BUILD.md and BOM.csv, and checked the fits against each other. It found one blocker, four major problems and eight minor ones (#11 turned out to be part of #1).

| # | Finding | Fix |
|---|---|---|
| 1 | Blocker: once the union's 3/16 in side was swaged with a brass ferrule, its 11 mm nut was trapped on the guide tube, and neither the grounded ring's 6.35 mm bore nor the cup's 5.2 mm cap hole could pass over it, so the ring could not be fitted | Both sides of the union take PTFE ferrules. The 1/8 in side seals on the sliding probe; the 3/16 in side seals on the guide and lets the union come off, so the holders slide along the axis over the guide tube and its liner onto the plate. A row for the 3/16 in PTFE ferrules was added (DESIGN §2, BUILD, BOM) |
| 2 | The inner travel stop was a friction collar on the alumina tube; if it slipped, the tip could reach the cathode (at z = 303 mm) | A fixed block in the inner rail's channel meets the handle's front face at z = 270 mm (`X_STOP`); the outer rail half has an end block for z = 0. The alumina is epoxied 15 mm into the handle. The collar part, its drawing and its BOM mention are gone (safety.md M6 and M7, BUILD) |
| 3 | The PTFE liner (1/4 in stock) was line-to-line in the ring's 6.35 mm bore and over the 4.76 mm guide tube | The liner OD is sanded or turned to 6.2 mm before it is pushed onto the guide (CAD, BUILD, BOM) |
| 4 | DESIGN said the holders were slid sideways onto the plate, which the parts do not allow | DESIGN says they slide along the axis over the guide tube and its liner, with the union off |
| 5 | The probe was held in three places (handle, guide tube, rail post) that would not line up, so it would bind | The post's bore is 6 mm, clear of the 3.2 mm alumina, so it only steadies it; the handle and the guide tube set the line. BUILD checks the probe slides freely before the epoxy sets |
| 6 | The collar's screw was threaded into plastic | Moot: the collar is gone (#2) |
| 7 | The tests did not check the stops or the shutters against the parts | `test_stops_set_the_travel` checks that the handle meets the outer block at z = 0 and the inner block at `Z_MAX`, so the travel equals `Z_MAX`, and that the handle stops short of the union; `test_tip_from_cathode` checks the tip is 33 ± 0.5 mm from the cathode at `Z_MAX`; `test_probe_axis_through_bores` covers both rings; `test_shutters_close_slots` checks the shutter geometry |
| 8 | BUILD did not say where the dump reed relay goes on the perfboard | In its back-left corner (low x, high y), the farthest point from the cathode ring and at least 350 mm from both magnets; BUILD measures it (DESIGN §7) |
| 9 | The cup's M4 screw heads sit 47 mm down 8.5 mm bores next to the magnets, so they need a long non-magnetic screwdriver, and no BOM row had one (the thread engagement itself is adequate) | A screwdriver with a shaft of 100 mm or more, A2 stainless or titanium, is a BOM row (estimated) and is named in BUILD step 8 |
| 10 | The magnet cup's bore (51.2 mm) and the plate's guide hole (4.8 mm) were too tight for the parts they take | Cup ID 51.6 mm, plate guide hole 4.9 mm. The cup's OD went from 57.2 to 57.6 mm to keep its 3 mm wall (`test_cathode_cup_walls` caught it) |
| 11 | A brass ferrule swaged on the 304 stainless guide tube | Gone with #1: both sides take PTFE ferrules |
| 12 | Names and numbers that disagreed: a 36 mm tip distance in a comment, the coax pocket "open at the bottom", a gold-plated solder pin, the HV module part number, "Vp + 4 V" in DESIGN §6, an unpriced union | The comment went with the collar; the pocket is open at the top; the pin is a crimped bare 0.5 mm² ferrule everywhere; the module is AHV24VN2KV10MAW (negative); the fine sweep stops at Vp + 1 V; cad/README gives the HV module at x = 314.8 mm. The union stays an estimated BOM row |
| 13 | The KF16 clamps' wing nuts sit about 50 mm from the rings and might be zinc-plated steel | The glow-paschen kit page (opened 2026-12-16) says aluminium clamps with stainless wing nuts and screws, and a stainless centring ring; DESIGN asks for a magnet check on the parts. No new row |

**BOM after these fixes:** 1,495.19 CAD priced from opened pages plus 816 CAD estimated (220 of it the probe board), 2,311.19 CAD on top of glow-paschen.

**Tests at the end (2026-12-16, after all the fixes above):** firmware host tests 54 in 3 programs (8 + 14 + 32), 0 failures; host 36 OK; QEMU 7 of 7 scenarios; CAD `./build.sh` builds the 27 parts and passes 126 tests.
