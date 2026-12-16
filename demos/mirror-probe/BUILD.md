# mirror-probe: build and bring-up

A step starts only when the step before it has passed. Each pass mark cites `safety.md` or `DESIGN.md`, or is marked **judgement** where neither sets a number. Read `safety.md` and `../glow-paschen/safety.md` in full before step 0.

This demo is built on a working glow-paschen rig. The order keeps the two new dangers apart as long as possible: the probe board is proved on the bench, the new plate and the probe seal are proved under vacuum with no HV, the negative module is proved into a dummy load, the plasma is measured with no magnets, and the magnets go on last.

---

## 0. Before anything is bought

| Gate | Pass mark | Source |
|---|---|---|
| glow-paschen built and through its step 7 (the air sweep) | Its pass marks met and logged | `../glow-paschen/BUILD.md` |
| Both safety files read in full by whoever will run it | Signed and dated on printed copies kept with the rig | `safety.md` |
| Nobody in the house with a pacemaker or other active implant, or they have agreed to stay 1 m away whenever the magnets are out of their boxes | Asked and answered | `safety.md`, M3 |
| A storage place for the magnets: two boxes at least 1 m apart, away from the boards, cards and phones | Chosen | `safety.md`, M1, M4 |
| The magnets are bought last, after step 7 below has passed | | **judgement** |
| A Hall gaussmeter to hand (for the field checks in step 8) and the magnet warning sign printed or bought | In the box with the magnets' storage boxes | `safety.md`, M3; `BOM.csv` |

---

## 1. Make the new parts

`cad/` builds every part (`cad/README.md`). Printed parts are PETG, 3 perimeters, 30 % infill, except the two magnet holders: 100 % infill, so a cup cannot crack round a ring (`safety.md`).

| Part | Qty | Notes |
|---|---|---|
| Grounded plate, 6061, 100 × 100 × 25 mm | 1 | `DESIGN.md` §2: centre hole 4.9 mm through; 1/4 NPT tapped radially into the front edge at mid-thickness, meeting a Ø5 hole drilled axially from the inner face at 14 mm off centre (inside the gasket bore); four blind M4 taps, 8 mm deep, on the outer face at 12 mm and 38 mm off the axis (`cad/out/drawings/`). Inner face flat and smooth where the gasket sits. A machine shop does this from the drawing |
| HV plate | the glow-paschen one | Remove its electrode and stem. A flush A2 M6 set screw in the centre hole, vacuum epoxy over it on the outer side. The same four blind M4 taps on the outer face for the holder, by the same shop |
| Guide tube, 304 stainless, 3/16" OD, 110 mm | 1 | Deburr inside and out. Epoxy into the plate's centre hole, flush with the inner face, square to the plate. Cure as the epoxy says |
| PTFE liner tube, 3/16" ID × 1/4" OD, 50 mm | 1 | Sand or turn its OD to 6.2 mm (check it slides into the ring's 6.35 mm bore), then push it over the guide tube against the plate's outer face before the ring goes on: it fills the ring's bore round the guide |
| Compression union, brass, 3/16" × 1/8", with PTFE ferrules on both sides (no brass ferrule) | 1 + spare ferrules | On the guide tube's outer end. The 3/16" PTFE ferrule seals on the guide without biting it, so the union comes off again to fit or remove the grounded ring (step 8) |
| Probe: alumina tube 3.2 mm OD, one piece, 500 mm; tungsten wire 0.25 mm | 1 + a spare | Thread the wire through; 4 mm of wire out of the inner end, cut square with flush cutters and checked with calipers; vacuum epoxy round the wire at the outer end; fold the last 10 mm of wire back on itself, push it and the coax centre conductor into one bare 0.5 mm² ferrule (the handle pin) and squeeze it flat with pliers (tungsten does not take solder); tug-test it, then seat the ferrule in the printed handle |
| Probe rail (two halves) and handle, printed | 1 each | Epoxy the alumina 15 mm into the handle through its 2.5 mm side hole and pot the crimped pin joint in the pocket. The outer half's end block parks the handle ($z = 0$); the block in the inner half stops its front face at $z = 270$, the tip then 33 mm from the HV plate (measure it once before the chamber is closed, `safety.md`, M6-M7). With the union fitted, the probe should slide freely through the post's 6 mm bore: if it binds, the rail is off the axis |
| Magnet holders, their feet and the cathode cup's screw caps | 2 + 2 + 4 | `DESIGN.md` §3. M4 × 12 brass countersunk screws into the plate's taps. The cathode cup's screw heads go under the printed caps |
| KF16 bellows, 300 mm, and the 1/4 NPT to KF16 adapter | 1 each | PTFE tape on the NPT thread, two wraps |
| Nylon tie rods, M6, 400 mm, with brass M6 nuts and washers | 4, 8 + 8 | Replace any steel nut or washer on the tie rods; test every fastener near the plates with a small magnet (`DESIGN.md` §2, *Fasteners*) |

**Check at build:** the alumina tube in the 1/8" ferrule. 3.2 mm is 0.126", so it should pass a 1/8" fitting's bore with a slight drag. If it does not pass, a 3 mm (0.118") alumina tube is the fallback, with a fresh PTFE ferrule.

**Pass mark:** the assembly in `cad/` matches the bench: the probe axis runs through the centre of both plates; the gauge, valves, boards, HV module and ballast plate at least 300 mm from where the magnets will sit, and both D4NS switches and the perfboard at least 350 mm (`safety.md`, M4 and HV rule 4); the cover sits on its rim over the chamber only, with the probe rail and probe board on the open deck, and both shutters close their slots round the probe and the bellows. Measure with a ruler.

---

## 2. The probe board on USB only

The board comes from the fab assembled except for the through-hole connectors (`pcb/probe-drv/`). Solder those, wash off the flux, then check with nothing on the probe jack.

| Check | Pass mark | Source |
|---|---|---|
| Short check: 24 V input, 5 V, 3.3 V and the negative rail to GND | Each above 100 Ω with a meter | **judgement** |
| Bench supply at 24 V, current limit 200 mA | Draws under 100 mA idle; 5 V and 3.3 V within 3 % | **judgement** |
| The negative rail and the probe jack at power-up and with the ESP held in reset | Rail at 0 V (NEG_EN low); jack at 0 V (DRV_EN low) | `DESIGN.md` §4, *Hardware off-switch* |
| `ready`, then read the negative rail | -55.6 V ± 3 % | `DESIGN.md` §4, *Rails* |
| `selftest` with the jack open | Passes: VPROBE within 0.5 V, the fitted divider line within its limits (slope within 40 nS), under 500 nA at every step after it is subtracted | `DESIGN.md` §5, *Self-test*; `safety.md`, *HV rules* 3 |
| A 10.0 kΩ 0.1 % resistor from the jack to GND, one sweep | HIGH range: $I = V_{probe}/10\,\mathrm{k\Omega}$ within 1 % from -50 to +20 V (±5 mA); also against a bench meter in series at -40 V and +15 V, within 1 % | `DESIGN.md` §4, *Current sense* |
| A 1.00 MΩ 1 % resistor from the jack to GND, one sweep | LOW range: within 2 % from -50 to +20 V (±50 µA, all on LOW) | `DESIGN.md` §4 |
| The comparator: board in SAFE (driver off; the `probe_hv` check runs in every state), then four fresh 9 V batteries in series (about 36 V, measured first) through a 1 kΩ resistor, plus to the jack and minus to GND, for one second | HWTRIP goes low, firmware trips `probe_hv` (not `overcurrent`: the driver is off, so its current limit cannot hold the jack below the trip), and `ready` is refused until `reset` (FAULT_CLR). 36 V is used because the comparator's upper edge can sit anywhere from +26 to +28.8 V; the TVS pair holds the jack near +29 V and takes about 7 mA | `DESIGN.md` §4, §5, *Limits* |
| Creepage round the probe jack and the VPROBE divider top | At least 10 mm to low-voltage copper, measured with calipers; coating applied after the checks above | `safety.md`, M6 |

---

## 3. Software

Install ESP-IDF v5.5.6 and flash `sw/firmware/` (probe-drv) as in `../glow-paschen/BUILD.md` step 3. The glow-ctl board boots with `polarity` +1 and does not store it, so the host's `scan` sends it before every arm (`DESIGN.md` §5). When driving glow-ctl by hand with the negative module fitted, send it yourself in SAFE first:

```
{"cmd":"set","polarity":-1}
```

If it is missed, the first ramp trips with fault `polarity` within 20 ms and the dump relay closes; nothing else happens.

The host software needs Python 3.10 or newer and `pyserial`. Before any hardware, run a whole axial scan against the sim (`sw/README.md` has the exact commands). The field table is printed by:

```
cd sw/host
python3 -m mirror_host field
```

**Pass mark:** the sim scan runs end to end and the field table matches `DESIGN.md` §1.

---

## 4. The vacuum with the new plate and the probe, no HV module

Assemble the stack with the new grounded plate, the bellows and the probe in its seal, parked at the outer stop. No magnets.

| Check | Pass mark | Source |
|---|---|---|
| Pump down | Base pressure under 5 Pa within 15 min (the Ø5 port pumps more slowly than glow-paschen's) | **judgement**; `DESIGN.md` §2 |
| Close the isolation valve; log the rise for 2 min | Under 0.1 Pa/min (ten times tighter than glow-paschen: every glow in step 7 lasts about 50 s, and leaked air dilutes the argon) | `DESIGN.md` §2, *Gas purity* |
| Move the probe through its whole travel and back, 5 times; log the rise again | Still under 0.1 Pa/min, and the stops hold the tip between the parked position and 33 mm from the HV plate | `safety.md`, M7 |
| Watch the tip at the inner stop through the glass | About 33 mm, and never under 30 mm, from the HV plate, measured on the outside of the tube with a ruler | `safety.md`, M6 |

**Needle valve.** With the pump valved off at base, send single 2 ms `fill` pulses of the gas you will run and watch the gauge. Close the needle valve until one pulse adds under 0.5 Pa. `scan` fills in these pulses and must not overshoot the 20 % window round its pressure.

A leak at the probe seal: loosen the union nut, reseat the ferrule, tighten a quarter turn past finger-tight, no more (the alumina cracks).

---

## 5. The negative HV chain into a dummy load

Fit the AHV24VN2KV10MAW in place of the positive module, on the same standoffs and connector. Dummy load as in `../glow-paschen/BUILD.md` step 5 (408 kΩ). The chamber is not connected.

| Check | Pass mark | Source |
|---|---|---|
| `arm` and a 200 V shot with `polarity 1` still set (a deliberate mistake) | TRIP with fault `polarity` within a fraction of a second | `DESIGN.md` §5, *glow-ctl* |
| `polarity -1`, then glow-paschen step 5's checks at -500, -1000 and -2000 V | All pass as there, with negative readings | `../glow-paschen/BUILD.md` step 5 |
| Meter on the HV lead after every disarm, grounding stick hooked on | Under 10 V | `safety.md`, *HV rules* 1 |

---

## 6. First glow and probe sweep, no magnets

HV off, lid open, grounding stick on the HV plate. Connect the HV lead to the HV plate (the cathode). Connect the probe board's coax to the probe handle. Pump to base, `fill` to 5 Pa in air.

| Check | Pass mark | Source |
|---|---|---|
| `glow` at 2 mA | Breaks down below 2 kV and holds 2 mA ± 10 %; the glow fills the tube | `DESIGN.md` §1, *Breakdown* (about 240 V estimated, higher with the wall losses) |
| Probe at $z = 140$ mm, one averaged `sweep --at 140 --magnets off` with the glow running | A clean curve: ion current flat and small at -50 V, an exponential rise, a knee near or above 0 V. The host reports $T_e$ between 1 and 10 eV and $V_f$ below 0 V | `DESIGN.md` §1, *Langmuir probe*; **judgement** for the bands |
| `set park -50`, sweep again at 140 mm; then `set park -30` | $V_f$ and $V_p$ within 0.5 V of the sweep before: the parked probe is not taking part in the discharge | `DESIGN.md` §3, *park*; **judgement** for the band |
| Stop the glow, sweep again | Back to the open-circuit reading (under 500 nA after the self-test's line is subtracted) | `safety.md`, *HV rules* 3 |

Then purge with argon (`../glow-paschen/BUILD.md` step 8 has the cylinder checks): fill to about 100 Pa, pump down to base, three times. Fill to 8 Pa and repeat.

**The dark band.** With the argon glow at 8 Pa and 2 mA, look at the cathode end through the glass: a dark gap separates the HV plate from the bright negative glow. Measure its width on the outside of the tube with a ruler and write it down. A probe inside it sits in the cathode sheath, not in the plasma, and its fit means nothing. Positions closer to the HV plate than the band's edge plus 10 mm are left out of the pass marks in steps 7 and 9 (the host still sweeps and logs them).

---

## 7. The axial scan, no magnets

```
python3 -m mirror_host scan PROBE_PORT GLOW_PORT --gas ar --pressure 8 --current 2 --magnets off --purged
```

It fills, lights the glow and, at each position, turns the glow off, waits until the HV reads under 50 V and then asks you to move the probe. Move it only when asked, by the printed handle, never by the alumina or the coax, and with the other hand off the rig. It relights, checks the pressure is still within 20 % and sweeps (a coarse pass, then a fine one up to $V_p$ + 1 V). Leaked air piles up between positions; when the pressure has drifted out of the 20 % window the host turns the glow off and asks you to pump down and refill, so expect a refill every few positions. `--purged` says the step 6 purge was done; the host logs the lowest argon fraction it can vouch for and warns when it falls under 80 %. Then `report` and `plot` on the log. A point flagged `draws_glow` took more than a tenth of the glow current: repeat that position with `--runs 1` and a lower `--current` only if the flag repeats.

**Pass mark:** $n$ and $T_e$ at the 10 default positions from $z = 0$ to $270$ mm, less any inside the dark band (step 6), each with a fit error under 20 %; $n$ between $10^{14}$ and $10^{17}$ m⁻³ (**judgement**, from the current table in `DESIGN.md` §1).

---

## 8. The magnets

Buy them now. They come by ground, each in its own box with a keeper. Clear the bench of steel. Safety glasses on. Two people. HV off, 24 V off, grounding stick on the HV plate (`safety.md`, M1-M3, H1).

| Check | Pass mark | Source |
|---|---|---|
| One magnet out (the other in its box, 1 m away), on a wooden ruler, a Hall gaussmeter that reads to at least 400 mT on the axis at 10, 30, 50 and 100 mm from its open face (`python3 -m mirror_host field` prints the values) | 332, 121, 50 and 11 mT, each within 15 %. Then the same for the second ring | `DESIGN.md` §1, *Field*; **judgement** for the band |
| A compass at its outer face | Note which end the needle points to; mark the face | `DESIGN.md` §3, *Orientation* |
| The grounded magnet first, the chamber vented: withdraw the probe and set it aside, take the union off the guide tube, push the ring into its cup on the bench, slide cup and ring over the guide tube onto the plate, four brass M4 screws (driven down the cup's 8.5 mm bores with a long brass or stainless screwdriver, not a steel one), refit the union and the probe | Seated flat, holder tight, a fresh PTFE ferrule; pump down and pass step 4's leak check again | `safety.md`, M1, M7 |
| The cathode magnet last, the same way onto the HV plate, its marked face the same way round as the first | Seated flat; the compass check repeated on both outer faces | `safety.md`, M1 |
| The probe still slides through the guide tube and its liner in the grounded magnet | Full travel, same leak rise as step 4 | `safety.md`, M7 |
| The plates' temperature after a 60 s glow at 2 mA | Warm at most, well under 80 °C | `safety.md`, M5 |
| The gaussmeter on the outside of the glass at the middle ($z = 150$ mm), chamber vented | About 5.2 mT (5.5 mT on the axis, about 4 % less at the wall), within 15 % | `DESIGN.md` §1, *Field* |
| With both magnets fitted: lid open, loop broken (E-stop) and the dump test, as in `../glow-paschen/BUILD.md`, including 20 dumps into the dummy load | Each opens the loop and the dump closes every time. The lid switch is the second D4NS (mechanical, no reed) and the dump reed relay, mounted in the perfboard's back-left corner (the farthest from the cathode ring), sits at least 350 mm from both magnets: measure it | `safety.md`, H1 and HV rule 4 |

---

## 9. Magnets on: the column and the scans

1. **The column.** Argon at 8 Pa, `glow` at 2 mA. Photograph the column from the side through the cover, a millimetre scale taped to the cover. `python3 -m mirror_host field --r-mid 23.5 --svg column.svg` prints $r(z)$. **Pass mark:** the column narrows toward both ends and ends in a spot under 15 mm across on each plate (**judgement**; the model says 7-10 mm for the field line through the wall).
2. **The axial scan**, as step 7 with `--magnets on`, at the same positions. **Pass mark:** at least 8 of 10 positions fit, not counting those inside the dark band; the host marks the positions where $T_e$ is not reported (the strong field near the ends, `DESIGN.md` §1, *The field and the probe*).
3. **Pressure.** Sweeps at $z = 140$ and $z = 30$ mm at 5, 8, 12, 20 and 30 Pa, magnets on and off (`DESIGN.md` §9).
4. **Helium** at 15 Pa, one axial scan.

---

## 10. After every session

`safety.md`, *After every session*, and glow-paschen's: HV to zero, disarm, key out, 24 V off; wait a minute, open the lid, grounding stick on the HV plate; park the probe at its outer stop; cylinder closed and regulator bled; pump valve closed before the pump goes off; vent slowly. The magnets may stay in their holders on the rig; if they come off, one at a time, each into its box.

---

## 11. Cost

`BOM.csv` lists every part that glow-paschen does not already have, with its supplier, link and price in CAD. Nothing is bought by this project: the list is handed over for the person to order.
