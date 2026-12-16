# mirror-probe: design

This demo puts a simple magnetic mirror on the glow-paschen chamber and measures what it does to the plasma.
- **The rig.** The same glass tube (300 mm long, 47 mm bore) and the same pump, gas train, gauge, control board and control box as `../glow-paschen/`, on a new base with a cover over the chamber only (§7). The disc electrodes come out: the two end plates are the electrodes, 306 mm apart (300 mm of glass and a 3 mm gasket at each end). A large N42 ring magnet sits on the outside of each plate, on the axis, and the two make a mirror field: about 5.5 mT in the middle, 134 mT at the grounded end and 263 mT at the cathode end. A negative 0-2 kV module runs a glow along the whole tube in argon at 5-30 Pa. A Langmuir probe, a 4 mm tungsten tip 0.25 mm across on a 3.2 mm alumina tube, slides along the axis through the grounded plate.
- **What it shows and measures:**
  - the glow column pinched by the field: it narrows toward each end and ends in a bright spot on the axis at each plate, where it is broad and fills the tube with the magnets off. The column's edge should follow the field line through the tube wall at the middle (§1, *Flux tube*);
  - at each probe position along the axis: the electron temperature $T_e$, the density $n$ (from the ion saturation current), the floating potential $V_f$ and the plasma potential $V_p$, with the magnets on and off;
  - how the profile changes with pressure, which sets how strongly the electrons are tied to the field lines (§1).
- **What it is not.** At 5-30 Pa the plasma is collisional and cold (a few eV). The field guides and pins the electrons, but this is not confinement of a hot plasma, and it says nothing about the loss cone of a hot one. That needs a few millipascals and a hot filament, as in the UCC mirror rig in `../README.md`.

The reactor question it answers at bench scale: what does a magnetic field do to how a plasma's electrons move, and how do you measure $T_e$ and $n$ in it? A magnetic-mirror reactor (WHAM, in `../README.md`) and every tokamak's edge rely on the first, and the Langmuir probe is still the standard edge diagnostic.

Safety is in `safety.md`, written first, on top of `../glow-paschen/safety.md`. This file is the single spec for the CAD (`cad/`), the probe board (`pcb/probe-drv/`), the firmware (`sw/firmware/`) and the host software (`sw/host/`). Everything not changed here is as in `../glow-paschen/DESIGN.md`.

## 1. Physics and ranges

**Field.** Each RY04Y0 ring is N42, 50.8 mm OD, 6.35 mm ID, 50.8 mm long, magnetised through its length[^kj]. On the axis, a uniformly magnetised ring of remanence $B_r$, inner radius $a$, outer radius $b$ and length $L$ gives, at a distance $x$ from its face,

$$B(x) = \frac{B_r}{2}\left[f(x,b) - f(x,a)\right], \qquad f(x,R) = \frac{x+L}{\sqrt{(x+L)^2+R^2}} - \frac{x}{\sqrt{x^2+R^2}}$$

With $B_r = 1.30$ T (N42), the cathode magnet's face 15 mm from the plasma (12 mm plate and 3 mm gasket) and the grounded magnet's face 28 mm from it (the new 25 mm plate and the gasket), the two rings, poles in the same direction so their fields add, give along the axis ($z$ from the glass end at the grounded plate, 3 mm inside the plate's inner face past the gasket; `sw/host/mirror_host/field.py`, which the tests check against this table):

| $z$ (mm) | 0 | 30 | 60 | 90 | 120 | 140 | 180 | 210 | 240 | 270 | 300 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| $B$ (mT) | 134.1 | 37.6 | 15.6 | 8.5 | 6.0 | 5.54 | 6.8 | 10.7 | 21.9 | 61.6 | 263.0 |

- The minimum is 5.54 mT at $z \approx 140$ mm. The mirror ratio is 24 at the grounded end and 47 at the cathode end.
- Decided: a ring, not a solid disc, so the probe passes through the grounded magnet on the axis. The model gives a solid 2-inch disc only 2-5 % more field in the plasma.
- The two rings attract each other with about 0.3 N at this spacing (dipole estimate), so the holders carry no real load. One ring's on-axis field falls to 1.8 mT at 200 mm, 0.6 mT at 300 mm and 0.02 mT at 1 m (`safety.md`, M3-M4).
- The model ignores the steel in the bench, the pump and the module (kept 300 mm away) and the ring's real magnetisation (±3 % in $B_r$). A Hall gaussmeter reading to at least 400 mT (in `BOM.csv`) checks it at bring-up, in two steps: each ring alone on the bench, on its axis at 10, 30, 50 and 100 mm from its open face (332, 121, 50 and 11 mT; `mirror_host field` prints them), within 15 %; then both rings on the chamber, at the middle against the outside of the glass, where the model gives 5.5 mT on the axis and about 6 % less at the wall. A phone magnetometer saturates long before the ends, so it serves only for the middle reading.

**Flux tube.** The field is weak and smooth in the middle, so the field lines through the plasma follow $r(z) = r_{mid}\sqrt{B_{min}/B(z)}$. The field line through the tube wall at the middle ($r = 23.5$ mm) reaches $r = 4.8$ mm at the grounded plate and $r = 3.4$ mm at the cathode. Electrons tied to field lines can reach the plates only inside these spots, so the glow should narrow to a bright spot a few millimetres across on each plate. `field.py` prints $r(z)$ for any $r_{mid}$, and `plot.py` draws it over the tube outline at 1:1 for comparison with a photo.

**Magnetised electrons, unmagnetised ions.** At the minimum, an electron at 3 eV circles with a gyroradius of 1.05 mm (1.36 mm at 5 eV). An argon ion at room temperature ($v = \sqrt{2kT/M}$) has a gyroradius of about 27 mm, more than the tube's 23.5 mm radius, and at these pressures it hits a gas atom every millimetre or so, long before it completes a turn: ions are not magnetised anywhere except very near the ends. How tightly the electrons are tied depends on how many times they circle between collisions, $\omega_{ce}\tau$ (with a rough electron-argon cross-section of $1.5\times10^{-19}$ m², 3 eV):

| Pressure | 3 Pa | 5 Pa | 8 Pa | 20 Pa | 30 Pa |
|---|---|---|---|---|---|
| $\omega_{ce}\tau$ at the minimum | 8.7 | 5.2 | 3.3 | 1.3 | 0.9 |

The glow-paschen pump (a two-stage rotary-vane pump) is asked for a base under 5 Pa, and this chamber pumps through a narrow port, so the run window is argon at 5-30 Pa, default 8 Pa: from strongly tied electrons at 5 Pa to almost free ones at 30 Pa, where the field does little in the middle of the tube. A pressure scan across this window is one of the measurements. Decided: no points below 5 Pa; reaching them needs a better pump, which is not in this demo.

**Gas purity.** Pumped to 3-5 Pa and filled to 8 Pa once, the gas would be half air, and a leak of 1 Pa/min (enough for glow-paschen's single points) adds about 0.8 Pa of air in each 50 s glow. The ion fit assumes argon's mass and the Pirani's argon correction assumes pure argon, so both drift with the mix. So the build purges three times (fill to about 100 Pa of argon, pump down) and asks for a leak under 0.1 Pa/min. `scan --purged` logs with each sweep the pressure before the fill, the base pressure and a lower bound on the argon fraction (air from the leak only, or the whole base counted as air without `--purged`), and warns under 80 %. When a fill lands above the 20 % window, `scan` stops the glow and asks for a pump-down and refill, then carries on from the same position: over a 10-position scan, refills are expected.

**Breakdown.** Across 300 mm, argon at 3-10 Pa is $pd \approx 0.7$-2.3 Torr·cm, around its Paschen minimum. The uniform-field formula of glow-paschen gives (volts; — means above 2 kV):

| Gas | 1 Pa | 2 Pa | 3 Pa | 5 Pa | 10 Pa | 20 Pa |
|---|---|---|---|---|---|---|
| Air | 1060 | 210 | 210 | 240 | 350 | 540 |
| Argon | — | 270 | 170 | 170 | 210 | 310 |
| Helium | — | — | — | — | 180 | 140 |

A long, narrow tube loses charge to its wall, which this formula ignores, so real breakdown is higher. The field (parallel to the applied field) reduces that loss. The firmware's normal `glow` test finds it either way. Helium runs at 10-30 Pa, where its electrons are less magnetised; argon is the main gas.

**Langmuir probe.** The probe tip is a cylinder of tungsten 0.25 mm across and 4 mm long, area about $3.2\times10^{-6}$ m² (`langmuir.py`, `TIP_AREA_M2`). Decided: 0.25 mm, not 0.5 mm, so the tip draws less of the glow's current (below). Swept from well below to just above the plasma potential, its current gives:
- **Ion saturation** (probe far negative): $I_{is} = 0.61\, n e A \sqrt{k T_e/M}$ (Bohm), which gives $n$ once $T_e$ is known.
- **Electron temperature** (the transition region): after subtracting the ion current, $\ln I_e$ rises linearly with $V$ with slope $1/T_e$ ($T_e$ in volts).
- **Plasma potential** $V_p$: the knee, where the electron current stops growing exponentially (the peak of $dI/dV$).
- **Floating potential** $V_f$: where the current is zero, $V_f \approx V_p - T_e\,\tfrac12\ln(M/2\pi m_e)$, about $4.7\,T_e$ below $V_p$ for argon.

**Expected currents** (planar estimates for the 3.2×10⁻⁶ m² tip; density in m⁻³):

| Gas, $n$, $T_e$ | $I_{is}$ | $I_{es}$ | $V_p - V_f$ |
|---|---|---|---|
| Ar, $10^{14}$, 2 eV | 0.07 µA | 0.012 mA | 9 V |
| Ar, $10^{15}$, 3 eV | 0.8 µA | 0.16 mA | 14 V |
| Ar, $10^{16}$, 5 eV | 11 µA | 1.9 mA | 23 V |
| He, $10^{16}$, 5 eV | 34 µA | 1.9 mA | 18 V |

So the probe board measures from about 0.1 µA to 8 mA (two ranges, §4), and sweeps from -50 V to +20 V.
- **Thick sheath.** The Debye length is 0.17 mm at $10^{16}$ m⁻³ and 5 eV, 0.4 mm at $10^{15}$ and 3 eV and 1 mm at $10^{14}$, as large as the tip's 0.125 mm radius or larger. The ion current then grows with bias instead of saturating, and the Bohm formula above is only an estimate: $T_e$ and $V_p$ are good to about 10-20 %, but the absolute density only to a factor of 2-3. The ratios that the experiments use (magnets on against off, one position against another) are much better than that, because the same error is in both. The host reports $n$ from the ion side and $n_e$ from the electron side and flags `n_disagree` when they differ by more than a factor of 2.
- **The probe must not take over the glow.** Above $V_p$ the tip collects electron saturation current, which in a weak glow can be a real part of the discharge current. The host sweeps in two passes: a coarse 1 V sweep finds $V_p$, then the fine 0.25 V sweep stops at $V_p + 1$ V instead of +20 V (`cli.py`, `sweep_to_vp`). Even 1 V past $V_p$ the tip draws its full electron saturation current, about 1.9 mA at $10^{16}$ m⁻³, which is most of a 2 mA glow, so the flag `draws_glow` (the probe drew more than 10 % of the glow current) is expected on dense points; it marks how much the glow was disturbed for the last few steps, not a failed sweep. Between sweeps the probe waits at the park voltage, -30 V (`--park`, -50 to 0 V), where it draws only ion current: held at 0 V, a few volts below $V_p$, it would draw a large share of the electron current and compete with the anode, which with the magnets on reaches the plasma only through a thin ring of field lines.
- **The ion fit needs room.** The ion line is fitted to the most negative 20 V; if $V_f$ sits less than $3T_e$ above that window the fit includes electron current, and the host flags `ion_window`. The plasma sits near the anode, which is grounded (§2), so $V_p$ is expected a few volts above ground and $V_f$ 10-25 V below it.

**The field and the probe.** The tip is a 0.125 mm radius cylinder lying along the field. In the middle the electron gyroradius (about 1 mm) is larger than the tip, but toward the ends it shrinks below it and the electron current is cut and the knee bent. Worse, the tip's 3.2 mm alumina sleeve lies on the axis just upstream of the tip, and it is wider than the gyroradius everywhere: electrons coming along the field from the sleeve's side are blocked. So with the magnets on the electron side of the curve (the electron saturation current, $V_p$ and $T_e$) is indicative only, and the host flags every such fit `e_shadowed`. Ions are unmagnetised throughout, so $n$ comes from ion saturation everywhere. The host marks every sweep with $B$ and $r_{ce}/r_{probe}$ at its position and reports $T_e$ only where the ratio is above 5 (at 3 eV, $z$ about 85-200 mm); elsewhere it uses the $T_e$ measured with the magnets off. Decided: ratio 5, not 1, so the knee is not bent by the tip itself.

## 2. Chamber changes

| Part | Value | Notes |
|---|---|---|
| Electrodes | None: the glow-paschen discs and stems come out. The HV plate is the cathode; its centre M6 hole is closed with a flush A2 set screw and a dab of vacuum epoxy on the outer side. The grounded plate is the anode. The HV plate gets the same four blind M4 taps as the grounded plate for its magnet holder | 306 mm between the plates' inner faces. Decided: the plates themselves, so no electrode in the tube shadows the field lines (the probe's own alumina does, §1) |
| Supply | Analog Technologies AHV24VN2KV10MAW: 0 to -2 kV at up to 10 mA, $V_{out} = -400 \times V_{CTRL}$, same pinout, SDN and timing as the positive module[^ahvn] | Swapped for the glow-paschen module on the same four standoffs. Decided: negative, so the anode, the plasma and the probe sit near ground and the probe board does not float at kilovolts |
| HV chain | As glow-paschen (bleeder, dump, 200 kΩ ballast, dividers). The dividers already read either polarity through VMID | The glow-ctl firmware runs with `polarity -1` (§5) |
| Grounded plate | New: 6061, 100 × 100 × 25 mm (the glow-paschen one is 12 mm). Centre hole 4.9 mm for the probe guide tube, sealed with vacuum epoxy. Pump port: a 1/4 NPT tapped radially into the front edge at mid-thickness, meeting an axial Ø5 hole from the inner face at $r = 14$ mm (inside the 44 mm gasket bore). Four blind M4 taps, 8 mm deep, on the outer face at $y = \pm 12$, $z = \pm 38$ mm off the axis for the magnet holder's ears | Decided: radial port, because the magnet covers the middle of the outer face. Pumping through Ø5 × 50 mm is about 0.2 L/s at a few pascals, enough for a 0.5 L chamber |
| Probe guide | 3/16" (4.76 mm) OD × 0.028" wall 304 stainless tube, 110 mm long, epoxied in the plate's centre hole flush with the inner face. It passes through the magnet's 6.35 mm bore and ends 31 mm past the magnet's outer face, inside a 3/16" × 1/8" brass compression reducing union (45 mm long, 19 mm of it over the guide) that stops 12 mm short of the holder. Both sides take PTFE ferrules: the 3/16" one seals on the guide and lets the union come off it (a swaged brass ferrule would not, and the grounded ring could then never go on or off), the 1/8" one seals on the 3.2 mm alumina probe tube and lets it slide | The 0.8 mm gap round the guide tube in the magnet bore is taken by a 50 mm PTFE liner, 3/16" ID × 1/4" OD, pushed over the guide tube before the ring goes on, its OD sanded or turned to 6.2 mm so it slides into the 6.35 mm bore (a nominal 1/4" tube is a press fit). Check at build: a 1/8" fitting's bore on a 3.2 mm (0.126") tube (`BUILD.md`) |
| KF16 line | Radial port → a new 1/4 NPT male to KF16 adapter → a 300 mm KF16 flexible bellows, out through a slot in the cover's front wall (closed round it by a printed shutter) and down to the bench → the two glow-paschen KF16 crosses in a line on printed stands: the first with the Pirani gauge and the vent valve and filter, the second with the KF16 blank and the gas inlet (solenoid and needle valve) → the right-angle pump valve → the pump | Keeps the gauge, the valves and the solenoid 300 mm from the grounded magnet (`safety.md`, M4). The plate adapter, the bellows, its two clamps and the cross bodies are 304 stainless and may come closer |
| Fasteners | Every nut, washer and screw within 150 mm of a magnet is brass, nylon or A2/A4 stainless checked with a small magnet first: the glow-paschen nylon tie rods keep their nylon or brass nuts and washers; no zinc-plated steel on either plate | A steel nut on the outer face sits about 15 mm from the ring's edge and would jump to it (`safety.md`, M1). The BOM carries brass M6 nuts and washers. The KF16 clamps about 50 mm from the rings are the glow-paschen ones, aluminium with stainless wing nuts and screws (the kit's page); check them with the small magnet too |
| Pressure | Run at 5-30 Pa in argon (default 8 Pa) and 15-30 Pa in helium. The Pirani's argon factor 1.6 holds below 10 Pa[^vcp]; above 10 Pa glow_host applies its per-decade gas model and still marks the point `pirani_uncorrected`, as in glow-paschen. Above 10 Pa the second gauge (if fitted) is the reading to trust | Decided: no points below 5 Pa, because the glow-paschen pump bottoms out near 3.3 Pa (§1). `scan` holds the fill pressure within 20 % or stops |

## 3. Magnets

| Part | Value | Notes |
|---|---|---|
| Magnets | 2 × K&J Magnetics RY04Y0: N42 NdFeB, 50.8 mm OD, 6.35 mm ID, 50.8 mm long, axially magnetised, Ni-Cu-Ni plated, rated 80 °C, about 136 kg pull to a steel plate[^kj] | Decided: one solid ring per side, not a stack of smaller magnets, so there is no assembly of magnets to make by hand (`safety.md`, M1) |
| Orientation | Both rings with the same pole toward the cathode, so they attract and their fields add along the axis | Check with a compass before mounting: the needle points the same way at both rings' outer faces |
| Holders | Printed PETG cups, 3 mm walls, open on the plate side so each ring sits flat on its plate's outer face, with two ears held by four M4 × 12 brass countersunk screws into the plate's blind taps, and a printed foot under the ears on the base. The grounded cup has a 5.2 mm hole for the guide tube (the PTFE liner fills the ring's bore, §2). The cathode cup covers the ring on every side but the plate side, its screw heads are recessed under printed caps, and it and its foot keep 30 mm from any grounded part (`safety.md`, H1; checked in `cad/`) | A ring is pushed into its cup on the bench, slid along the axis over the guide tube and its liner onto the plate (the union off), then screwed down |
| Keepers | Each ring stored in its shipping box on a steel keeper plate | `safety.md`, M1-M2 |

## 4. Probe and probe board (`pcb/probe-drv/`)

**Probe.**
- Tip: tungsten wire, 0.25 mm, 4 mm out of the alumina (§1, collecting area 3.2e-6 m²). The wire runs the whole length inside one single-bore alumina tube, 3.2 mm OD and 500 mm long (no joint: a joint inside the guide would leak and catch), sealed at the outer end with vacuum epoxy round the wire. Tungsten does not take solder, so it is folded and crimped with the coax centre conductor into a bare 0.5 mm² ferrule, the pin, seated in a printed handle. $z$ is the tip's end measured from the glass end at the grounded plate, as in §1.
- Travel: from the glass end ($z = 0$) to $z = 270$ mm, where the tip is 33 mm from the HV plate's inner face (`safety.md`, M6). The handle runs in a printed rail on the open deck: the rail's end block holds it at the parked position ($z = 0$, outer stop), and a fixed block printed in the rail's channel meets the handle's front face at $z = 270$ (inner stop). The alumina is epoxied 15 mm into the handle, so neither stop can slip; the post at the rail's inner end only steadies the alumina through a 6 mm clearance bore. A scale on the rail reads the position to 1 mm. Decided: moved by hand with the HV off; the host asks for the position before each sweep.
- Lead: a 1 m RG-174 BNC cable with one end cut off, from the handle pin to the probe board's BNC jack, on the open deck.

**Board.** A small separate board, the same toolchain as glow-ctl (ESP32-S3, ADS131M family, KiCad), on printed standoffs on the open deck outside the cover, beside the rail, powered from the same certified 24 V supply. It carries no HV.

| Block | Spec | Notes |
|---|---|---|
| Input | 24 V on a 2-pin pluggable terminal block, reverse-polarity FET, 1.1 A PTC fuse, SMBJ24A TVS | |
| Rails | +24 V (input, filtered) and -55.6 V from an LM5164 inverting buck-boost (FB 453k/10k); 5 V buck (LMR16030), 3.3 V LDO, a REF5025 2.5 V reference and a 1.25 V VMID buffer | Decided: no rail beyond 60 V DC, so the board is SELV throughout. The negative rail is enabled by a GPIO (NEG_EN) and off at reset; VNEG_MON reads it through a 10k/270k offset divider (0.43 V at -55.6 V, 2.41 V when off). The 24 V input must be 23.3-25.2 V: below that the +20 V end runs out of headroom and firmware caps it (§5) |
| Sweep driver | A 16-bit DAC (DAC80501, zero code at power-up, 0-2.5 V) into an OPA455 (150 V, ±45 mA, enable and flag) on +24 V / -55.6 V: $V_{DRV} = 29.48\,V_{DAC} - 52.47$, so -52.5 V to +21.2 V (the DAC is held at the -50 V code, 0.0838 V, or above, 1.5 V clear of where the driver runs out of negative rail), which firmware limits to -50..+20 V. Two clamp integrators pull the setpoint back when the shunt current passes ±9 mA. A 100k bleed holds a disabled output near 0 V | The OPA455's flag (over-temperature or current limit) reads on DRV_FLAG. A second OPA455, a follower, buffers the shunt's probe side so the INA149's 380 kΩ inputs do not load it |
| Current sense | A 909 Ω 0.1 % shunt in the driver output (909 Ω, not 1 kΩ, keeps the sense amplifier inside its output swing at 9 mA with a low supply), read by an INA149 (±275 V common mode, referred to 12 V). Two ADC channels: HIGH, a difference amplifier (gain 0.11) about VMID at 0.100 V/mA, ±12 mA full scale; LOW, HIGH times 101 about VMID at 10.1 mV/µA, ±118.8 µA full scale. Firmware uses LOW while it is under 0.9 of full scale | Range 0.1 µA to 8 mA, which covers the §1 table. Above 8 mA a point is flagged and the 8 mA / 5 ms trip stops the sweep (§5) |
| Probe voltage | Read on the probe side of the protection resistor through a 10 MΩ 3 kV resistor over 120 kΩ 0.1 % to VMID (1.235 V + 0.011858·$V_{probe}$), so the reading is the probe's true potential whatever the drops in the shunt and protection resistor | Firmware's model of this divider is 10.12 MΩ to VMID; the self-test fits and subtracts the current it draws (§5) |
| Input protection | Between driver and probe connector: a 1 kΩ 2 W pulse-rated series resistor; at the BNC jack an anti-series TVS pair (SMBJ26A and SMBJ58A) to ground, which starts to conduct near +29 V and -64 V (and clamps a surge below 100 V). No gas discharge tube: the TVS pair holds the probe below 100 V and the plasma side is a ballasted, current-limited glow. 10 mm creepage from the connector and divider top to every low-voltage part | If the probe touched the cathode the 200 kΩ ballast limits the current to 10 mA and the glow-ctl supply trips; the TVS pair and the 1 kΩ take it for that time |
| ADC | ADS131M04 (4 channels, 24 bit, simultaneous): HIGH, LOW, VPROBE and the driver output (a check on the driver), clocked at 8.192 MHz from GPIO17 | 4-8 kSPS |
| MCU | ESP32-S3 module, USB-C to the host (USB-Serial-JTAG), a status LED, a boot button | Same as glow-ctl |
| Spectrometer header | A 10-pin header with 5 V, 3.3 V, two GPIO, a clock-capable GPIO and one spare ADC input, for a Hamamatsu C12880MA micro-spectrometer later | Not fitted in v1 (§8) |
| Connectors | Probe: BNC panel jack on the board edge in the HV area. 24 V in on a 2-pin pluggable block. USB-C. A 2-pin loop sense input, through an EL357N optocoupler (isolated, at least 4 mm), that taps the glow-ctl arm loop's return after the lid switch, so the probe board knows when the lid is open or the loop is broken without loading the loop | |
| Hardware off-switch | NEG_EN and DRV_EN have pull-downs, so the negative rail and the driver are off at reset and whenever the MCU is not driving them. A window comparator on VPROBE (outside about -57 V to +26 V; with tolerances +26 to +28.8 V) sets a latch that disables the driver through an AND gate with DRV_EN, without firmware, until FAULT_CLR. Firmware's own window is -58 V to +28 V | `safety.md`, M6. Tested at build with 36 V from four 9 V batteries through 1 kΩ on the probe jack (`BUILD.md`) |

**ESP32-S3 pin map** (firmware is written to it; a moved pin is changed here first):

| GPIO | Signal | Dir |
|---|---|---|
| 1 | V24_MON (ADC1, 24 V through a divider) | in |
| 2 | VNEG_MON (ADC1, -55.6 V through an offset divider) | in |
| 4 | LOOP_OK (high with the lid closed) | in |
| 5 | NEG_EN (high turns the -55.6 V converter on) | out |
| 6 | DRV_EN (high enables the OPA455 output, ANDed with HWTRIP) | out |
| 7 | DRV_FLAG (low on the OPA455 thermal or current flag) | in |
| 8 | HWTRIP (low when the VPROBE comparator has tripped) | in |
| 9 | FAULT_CLR (a high pulse clears the comparator latch) | out |
| 10 | ADC_CS | out |
| 11 | SPI MOSI | out |
| 12 | SPI SCLK | out |
| 13 | SPI MISO | in |
| 14 | ADC_DRDY | in |
| 15 | ADC_SYNC_RST | out |
| 16 | DAC_CS | out |
| 17 | ADC_CLKIN (8.192 MHz from LEDC) | out |
| 38 | LED_STATUS | out |
| 39 | LED_FAULT | out |
| 40, 41, 42, 47, 48 | spectrometer header (CLK, ST, EOS, TRG, spare) | |
| 18, 21, 35, 36, 37 | spare, to a test header (18 also takes the spectrometer's video out) | |

Do not use GPIO 0, 3, 45, 46 (strapping), 19/20 (USB), 26-34 (flash) or 43/44 (UART0, kept spare).

## 5. Firmware (`sw/firmware/`)

**glow-ctl.** The glow-paschen firmware unchanged except for `polarity` (+1 at every boot and not stored, -1 with the negative module; settable only in SAFE, so the host's `scan` sets it before each arm). All setpoints, limits and readings are magnitudes; the firmware multiplies OUT and ANODE by the polarity before using them, and trips with fault `polarity` if OUT goes the wrong way for 20 ms once a test drives the module (an unlabelled module swap; at arm the module is off, so the sign cannot be read there). Used here: `arm`, `glow` (a held discharge at a current setpoint, default 2 mA), `fill`, `stop`, `disarm`.

**probe-drv** (new, ESP-IDF v5.5.6, esp32s3, laid out like `../glow-paschen/sw/firmware/`):
- `components/probe_core`: the sweep controller, pure C. `components/probe_plant`: a plasma and probe model (below). `main/`: the IDF glue with `hal_esp.c` and `hal_sim.c`. `test/host`: Unity tests of the controller on the plant. `fw.json`: the QEMU scenarios.
- **States.** SAFE (negative rail off, driver disabled, DAC at the 0 V code) → READY (rails up, driver enabled at 0 V, then held at the park voltage, default -30 V, `set park` -50 to 0 V; the self-test ends at 0 V) → SWEEP → READY. TRIP on any fault; `reset` returns to SAFE.
- **Sweep.** From `vstart` (default -50 V) to `vstop` (default +20 V) in `steps` (default 280, 0.25 V) with `dwell` per step (default 2 ms, 1 ms settle and 1 ms averaged), then back to the park voltage. `n` sweeps averaged (default 4). Each sweep is one record: the step voltages, VPROBE, the current from the range in use, the range flags and the time.
- **Limits** (each a trip): current magnitude over 8 mA for 5 ms (`overcurrent`: the probe touching the cathode's plasma sheath or an arc); VPROBE outside -58 V to +28 V or HWTRIP low (`probe_hv`: HV reaching the probe; the driver is disabled and the negative rail off at once, and the hardware comparator has already disabled the driver); VNEG outside -53 to -59 V once it has had 20 ms to settle, or not in that window 500 ms after NEG_EN (`rail`); the driver's thermal flag; the loop sense showing the lid open (`lid`); no host command for 3 s during a sweep (`host_lost`); the ADC not reading for 20 ms. A current over 8 mA that does not last 5 ms marks the point 'X' instead (the driver's clamp holds it near 9 mA). Not a trip: 10 s in READY with no command drops back to SAFE, rail and driver off. With the 24 V input under 23.3 V the top of the sweep is capped at 19 V or 3.3 V under the input, whichever is lower.
- **Self-test** (`selftest`, required before the first sweep after power-up, glow off and the probe in the tube or open): 70 steps of 1 V. VPROBE must track the setpoint within 0.5 V. The current read on LOW is the divider's own current plus the amplifiers' offsets, a straight line in VPROBE; firmware fits that line (offsets within 60 µA on each channel, fitted fresh every run: the worst good board shows about 48 µA from the HIGH difference stage's 0.1 % resistors; slope within 40 nS of the 10.12 MΩ divider's, which leaves room for the INA149's and the buffer's common-mode error over a 70 V sweep), stores it, and subtracts it from every later point. After the subtraction no step may read over 500 nA (the SMBJ58A's leakage near its standoff is not a straight line). Decided: 500 nA and 40 nS, not 200 nA and 6 nS; a 40 nS error is a 25 MΩ leak, still far above any probe current worth measuring.
- **Host link.** Newline-delimited JSON over USB serial, as glow-ctl: a status record at 10 Hz, one line per sweep, commands `ping`, `ready`, `sweep`, `stop`, `selftest`, `set` (sweep defaults, calibration), `status`, `trip`, `reset`, each answered with `{"reply":..,"ok":..}`.
- **Plant.** The probe in a plasma with a given $n$, $T_e$, $V_p$ and ion mass: ion current with Bohm flux and a slowly growing sheath, electron current exponential below $V_p$ and saturating above it, cut by a factor that falls with $B$ (set from position); noise of the ADC and amplifier; an open-probe mode for the self-test; a fault mode where VPROBE jumps to -2 kV through the protection network.

## 6. Host software (`sw/host/`)
- **Package.** `mirror_host`, Python, standard library only. It imports `glow_host` from `../../glow-paschen/sw/host` for the glow-ctl link and log (`tests` and the CLI set the path).
  - `field.py`: the ring formula in §1, the table, $B(z)$, the mirror ratios, $r(z)$ for a flux tube, and $r_{ce}/r_{probe}$ at a position, $T_e$ and $B$;
  - `langmuir.py`: one sweep to $V_f$ (zero crossing), ion saturation (a straight-line fit to the most negative 20 V, extrapolated), $T_e$ (a straight-line fit to $\ln I_e$ between $V_f$ and the knee, with its error), $V_p$ (the peak of a smoothed $dI/dV$, checked against the intersection of the transition and saturation lines), $n$ from $I_{is}$ and $T_e$ with the gas's ion mass, and $n_e$ from $I_{es}$ as a cross-check, flagged where the field cuts it;
  - `profile.py`: sweeps grouped by position into an axial profile of $n$, $T_e$, $V_f$, $V_p$ with errors, magnets-on against magnets-off;
  - `link.py`: the probe board's link (serial, TCP or `exec:` for the sim);
  - `plot.py`: standalone SVGs with no plotting library: an I-V curve with its fits, the axial profile, and the field and flux tube over the tube outline at 1:1;
  - `cli.py`: `python3 -m mirror_host field` prints §1's table and the single-ring values for the gaussmeter check; `sweep LINK --at 140 --magnets on` runs one averaged sweep at a position and logs it (`--ask` waits for the operator first); `scan PROBE_LINK GLOW_LINK --gas ar --pressure 8 --current 2 --magnets on` runs the guided axial scan: it fills to the pressure in 2 ms pulses, lights and holds the glow through glow-ctl, and at each position turns the glow off, waits until the HV reads under 50 V, asks the operator to move the probe, relights and checks the pressure is still within 20 % before it sweeps. Each sweep is a coarse 1 V pass, then a fine 0.25 V pass up to $V_p$ + 1 V, so the probe never draws full electron saturation; a point whose electron current passes 10 % of the glow current is flagged `draws_glow`. `--magnets` is required and logged with every record. `--yes` (no operator) works only with sim links. `--out` never overwrites a log. `report LOG` and `plot LOG` for the results.
- **Sim.** `sw/sim/` builds probe_core and probe_plant into a desktop program, so the host runs with no board (`exec:` link). The plant's profile is set from the command line ($n$, $T_e$ and $V_p$ against $z$).
- **Tests.** Python's unittest: the field table against §1 to 0.1 mT, synthetic I-V curves with noise (fitted $T_e$ within 10 %, $n$ within 20 %), and a whole scan against the sim.

## 7. Mechanics (`cad/`)
Built from `../glow-paschen/cad/`: the same parts catalogue, cradles, printed rim and control box, on a new base. What changes:
- **Base and cover.** A 960 × 571 mm aluminium base on printed feet. The polycarbonate cover (555 × 571 × 250 mm, on the printed rim) covers only the high-x end: the tube, the magnets and a back row of electronics. The low-x 405 mm of the base is an open deck for the probe rail, the handle and the probe board, which carry no HV. The probe leaves the cover through a slot in its low-x wall and the bellows through a slot in its front wall; each slot is closed round its part by a printed shutter. The control box stands on the bench in front of the base.
- **Chamber.** The new 25 mm grounded plate with its radial port in the front edge, the guide tube, liner and union, no electrodes, the set screw in the HV plate, on the glow-paschen cradles and nylon tie rods (four 400 mm rods).
- **Magnet holders.** The two printed cups of §3 with their ring inside, each on its plate's outer face and a printed foot. The cathode cup is at least 30 mm from the polycarbonate and from any grounded part.
- **Probe.** The alumina tube, tip, handle and rail (with its two stop blocks), drawn at the parked position and checked at both ends of its travel: the tip never closer than 30 mm to the cathode plate (33 mm at $z = 270$), the handle never inside the cover.
- **Gas train.** The plate adapter and the 300 mm bellows run out of the front wall and down to the bench, where the two crosses and the pump valve stand in a line on printed stands (§2).
- **Layout.** The Pirani gauge, the valves, the side adapters, the vent parts, the blank, the gas-train clamps, the boards, the HV module and the ballast each at least 300 mm from either magnet's nearest face (`safety.md`, M4). The lid interlock is two Omron D4NS safety switches in series, one in each back corner of the cover, with their keys on brackets inside the cover's back wall; there is no reed switch on the lid, because the magnets' field could hold one closed. The switches, their keys and the perfboard with the dump reed relay stand at least 350 mm from both magnets (`safety.md`, HV rule 4); the relay itself goes in the perfboard's back-left corner (low x, high y), the farthest from the cathode ring, for margin. The stainless plate adapter, bellows, its two clamps and the cross bodies are exempt.
- **Checks** as in glow-paschen, plus the 300 and 350 mm magnet keep-outs, the probe travel and stops, the probe axis through both rings' bores, the shutters and the 30 mm HV clearances (`cad/README.md` lists them).

## 8. Spectrometer
Decided: v1 uses a transmission diffraction grating film over a phone camera, looking at the column through the polycarbonate. It shows the argon and helium lines and how the colour changes along the axis, at almost no cost. The probe board carries a header for a Hamamatsu C12880MA micro-spectrometer as an upgrade; `BOM.csv` lists it as an option, not in the core total.

## 9. Experiments
1. **Magnets off.** The glow-paschen chamber with the new plates and no magnets: an axial scan of $n$, $T_e$, $V_p$ in argon at 8 Pa, 2 mA. The glow fills the tube.
2. **Magnets on.** The same scan, at the same positions, so every ratio compares like with like. Photograph the column (grating off) with a millimetre scale on the cover and compare its edge with $r(z)$.
3. **Pressure.** At the middle ($z = 140$ mm) and near the grounded end ($z = 30$ mm), sweeps at 5, 8, 12, 20 and 30 Pa, magnets on and off: the ratio of $n$ on and off against $\omega_{ce}\tau$ (5.2 down to 0.9 at 3 eV, §1). Expect the effect to fade towards 30 Pa.
4. **Helium.** One scan in helium at 15 Pa for the lighter ion.

The last positions before the cathode can lie in the negative glow, the bright band next to the cathode that widens as the pressure falls. Its electrons are not a single Maxwellian, so read the band's edge off the photograph and treat the fits inside it as qualitative.

[^kj]: [K&J Magnetics, RY04Y0 neodymium ring magnet](https://www.kjmagnetics.com/ry04y0-neodymium-ring-magnet)
[^ahvn]: [Analog Technologies, AHV24VN2KV10MAW datasheet](https://www.analogtechnologies.com/document/AHV24VN2KV10MAW.pdf)
[^vcp]: [Thyracont, VSP/VCP 0-10 V operating manual](https://thyracont-vacuum.com/download/243306)
