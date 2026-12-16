# mirror-probe: safety case

This was written before any hardware. It builds on `../glow-paschen/safety.md`: everything in that file applies here as well. This file adds what is new: two very strong magnets, a probe that reaches into the plasma, and a negative supply. Read both before buying a part, and again before every session.

## What the demo is

It reuses the glow-paschen chamber: a glass tube about 50 mm across and 300 mm long, closed by two aluminium end plates and pumped down and run at about 5-30 Pa of argon or helium (roughly 0.04-0.2 Torr). This time the two end plates are the electrodes. A large ring magnet sits on the outside of each plate, on the axis, and the pair makes a simple magnetic mirror: about 5.5 mT in the middle of the tube and 130-260 mT at the ends (calculated, see DESIGN.md). The glow column follows the field lines and narrows to a bright spot on the axis at each plate. A small Langmuir probe slides along the axis through the grounded plate and measures the plasma's electron temperature and density at each position.
- **Power.** The same certified 24 V supply and the same control board as glow-paschen. The HV module is the negative version, Analog Technologies AHV24VN2KV10MAW, 0 to -2 kV at up to 10 mA[^ahvn]. The HV plate is the cathode, at up to -2 kV; the grounded plate is the anode, so the plasma sits within a few tens of volts of ground and the probe electronics can be referenced to ground. A second small board drives the probe between -50 V and +20 V. Its highest rail is -55.6 V, under the 60 V DC limit for safety extra-low voltage (SELV) in dry conditions, so the probe circuit is not itself a shock hazard unless the cathode's HV reaches it (M6).
- **Gases.** Room air, argon and helium only, at 5-30 Pa while running. **No hydrogen, deuterium or tritium**, and no flammable gas of any kind.
- **What it is not.** At these pressures the glow is collisional: the field guides and pins the electrons, but this is not hot-plasma confinement. Nothing here makes fusion, neutrons or hard X-rays.

## Hazards and controls

H1-H12 of `../glow-paschen/safety.md` all apply, with the changes below. The new hazards are M1-M7.

| # | Hazard | How bad | Controls |
|---|---|---|---|
| H1 (changed) | **Electric shock.** The supply is negative: up to -2 kV on the HV end plate, its lead, the ballast, the HV module and **the HV-side magnet**, which sits on that plate and conducts through its nickel coating | Treat as lethal, as in glow-paschen | Everything in glow-paschen's *HV rules*. The HV-side magnet counts as a live HV part: it sits inside the interlocked enclosure in an insulating printed holder, and the grounding stick touches the HV plate before any hand goes near the magnet. The dump relay, bleeder and dividers work for either polarity (DESIGN.md). Stored energy is estimated as in glow-paschen (the datasheet gives the same 100 ms fall time into 200 kΩ[^ahvn]) and is measured at bring-up |
| M1 | **Magnet pinch and crush.** Each ring is an N42 neodymium ring 50.8 mm across and 50.8 mm long, rated at about 136 kg (300 lb) of pull to a steel plate[^kj]. Two of them, or one and a steel object, snap together from a long way off. The supplier's own page calls them dangerous and says they can pinch very hard and cause great harm[^kj] | Crushed or broken fingers; worse between the two magnets | Only one magnet out of its keeper at a time; the other stays in its box at least 1 m away. Each magnet is handled in its printed holder, never bare, and is slid into place, not lowered onto it. Clear the bench of steel first. Gloves are no protection against crushing: keep fingers off the faces. Two people when mounting. Never put a magnet in a pocket |
| M2 | **Chipping and flying pieces.** Sintered NdFeB is brittle. A magnet that snaps onto another magnet or onto steel can chip or shatter and throw sharp fragments; a steel tool can fly to it | Eye injury, cuts | Safety glasses whenever a magnet is out of its box. Non-magnetic tools near the magnets: aluminium, brass, plastic, and A2/A4 stainless only where needed. The chamber itself is non-magnetic (aluminium plates, nylon rods, brass and 304 stainless fittings). Store each magnet on a steel keeper plate in its box |
| M3 | **Medical implants.** A strong field can upset pacemakers, defibrillators, insulin pumps and some other implants | Can be serious for a person with an implant | Anyone with a pacemaker or other active implant stays at least 1 m from the magnets and the chamber, and is told before the magnets come out. Calculated on-axis field of one ring: about 1.8 mT at 200 mm, 0.6 mT at 300 mm, 0.14 mT at 500 mm, 0.02 mT at 1 m. A sign on the enclosure says so |
| M4 | **Damage to equipment.** The field wipes magnetic-stripe cards, can upset phones, watches and hard disks, and pulls on steel in the pump, the HV module's transformer and the gauge | Damaged things; a pump dragged towards a magnet is also a crush hazard | Pump, HV module, Pirani gauge, valves, boards, ballast, gas cylinder and laptop at least 300 mm from either magnet (the layout in DESIGN.md §7 does this, and the CAD checks it). The plate adapter, the bellows, its two clamps and the cross bodies are non-magnetic 304 stainless and may come closer. No cards or phones on the bench near them. The 24 V supply and the boards stay outside the enclosure as in glow-paschen |
| M5 | **Heat and magnets.** The magnets are rated to 80 °C[^kj]. The ballast reaches up to 20 W in glow-paschen and the cathode plate warms in a long run | Above 80 °C the magnet loses strength for good. Not a hazard to people, but the demo stops working | The ballast heatsink sits at the far end of the enclosure, away from both magnets. Firmware glow-time limit as in glow-paschen (default 60 s). Check the HV plate's temperature by hand (HV off, grounded) between long runs |
| M6 | **Probe at high voltage.** The probe is a thin tungsten wire in an alumina tube, reaching into the plasma. If the plasma arcs to it, or the probe is pushed onto the cathode, it can carry the cathode's -2 kV back to the probe board | Shock at the probe connector; a destroyed probe board | The probe board treats its probe input as HV: a 1 kΩ, 2 W pulse-rated series resistor and an anti-series TVS pair to ground at the jack (the 200 kΩ ballast already limits what the cathode can push to 10 mA), a hardware window comparator that disables the driver without firmware if the probe leaves about -57 to +26 V, 10 mm creepage in a marked HV area, and conformal coating. The probe is moved only when the host asks, after it has turned the glow off and read the HV under 50 V, and only by its printed handle, never by the alumina or the coax. The probe travel is limited by a fixed block printed in the rail meeting the handle, and the alumina is epoxied in the handle, so the tip cannot come closer than 33 mm to the cathode plate (z = 270 mm). The probe connector is on the open deck outside the cover, on the probe board, and is unplugged only with the HV dumped |
| M7 | **Probe seal.** The probe slides through a compression fitting with a PTFE ferrule. Air pressure pushes the probe inward with under 1 N, and an over-tightened fitting cracks the alumina | A leak; a broken alumina tube falling into the chamber | Hard stops in both directions, outside the seal: the rail's end block holds the handle at the parked position (outer stop), and a fixed block in the rail meets the handle's front face at z = 270 (inner stop); the alumina is epoxied into the handle, so neither stop can slip. The alumina never slides out of the fitting. Move the probe only with the HV off. Tighten the fitting to just seal (a leak check with the Pirani gauge after each move). Alumina is inert: a broken piece is fished out with the chamber vented |

## Changes to the HV rules
Glow-paschen's HV rules 1-8 apply as written, with these additions:
1. **Polarity.** The control board knows which module is fitted (firmware `polarity -1`, set only in SAFE, see DESIGN.md). With the negative module fitted the grounding stick goes to the **HV plate**, which is the cathode here.
2. **The HV-side magnet** is a live part (H1 above). Its holder is printed in PETG or ABS at least 3 mm thick on every side that can be touched.
3. **The probe board** gets its own self-test before each session: with the glow off, the HV disarmed and the probe in, a sweep must show an open circuit (under 500 nA at every point once the board's own divider current is subtracted).
4. **No reed switch near a magnet.** A reed switch closes in a strong field, so a lid reed near a ring could read "shut" with the lid open. The mirror add-on replaces glow-paschen's lid reed with a second mechanical door switch (Omron D4NS, the same as its other one), and the dump reed relay sits at least 350 mm from both magnets, where one ring gives under 0.5 mT. The lid, loop and dump tests are repeated with the magnets fitted (BUILD.md step 8).

## Before every session
Glow-paschen's list, plus:
- [ ] Nobody with a pacemaker or active implant within 1 m; the sign is on the enclosure
- [ ] Both magnets in their holders, holders screwed down; no loose steel on the bench
- [ ] Pump, HV module, gauge and cylinder at least 300 mm from either magnet
- [ ] Probe alumina firm in its handle (epoxy); probe parked at its outer stop
- [ ] Probe board self-test passed, glow off
- [ ] The magnet warning sign on the enclosure, facing the side people approach from

## After every session
Glow-paschen's list, plus:
- Park the probe at its outer stop before venting.
- If the magnets come off, take them off one at a time and put each in its box before touching the other.

## Regulation in Canada (general terms)
Everything in glow-paschen's section applies: no nuclear substance and no ionising radiation leaves the glass, so the Canadian Nuclear Safety Commission's licensing does not apply. Do not change the supply to a higher voltage without a new safety case. Compressed gases are carried and stored under the federal Transportation of Dangerous Goods Regulations as described there.
- **Magnets.** The supplier sends these rings by ground only[^kj]. Strongly magnetised material is restricted on aircraft, so do not carry them in air baggage or send them by air.
- **Showing it in public.** At a school or workplace, the provincial occupational health and safety rules for electrical work and compressed gases apply as in glow-paschen. Add the implant warning to the sign and keep the magnets in their holders the whole time.

[^ahvn]: [Analog Technologies, AHV24VN2KV10MAW datasheet](https://www.analogtechnologies.com/document/AHV24VN2KV10MAW.pdf)
[^kj]: [K&J Magnetics, RY04Y0 neodymium ring magnet](https://www.kjmagnetics.com/ry04y0-neodymium-ring-magnet)
