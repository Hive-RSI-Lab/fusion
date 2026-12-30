{
 "task": "interface-usb-1",
 "slot": "interface:usb",
 "kind": "interface",
 "token": "usb",
 "phase": "P2",
 "assignment": [
  "research interface 'usb': populate diff-pair, return-path, emi, esd, decoupling, constraints-emission (application delta only - principle parents exist)",
  "Populate the missing classes at this operating point with class-level records the coverage query can retrieve (applies keyed to the slot; level + envelope declarable at P2).",
  "The slot's checklist exists - fill only the classes it lists as missing; do not widen it.",
  "Principle-level records exist for some of the missing CLASSES (buck-constraints-emission, buck-constraints-emission-layout-groups, buck-input-hot-loop, in-aggressor-separation, in-bias-current-return-path, in-constraints-emission, inamp-input-network-differential-cap-dominance, inamp-supply-decoupling-and-local-ground, mcu-decoupler-is-the-local-source, mcu-supply-pin-pair-decoupling, mcu-supply-return-continuity, precision-buffer-pin-decoupling-and-input-routing, sar-adc-constraints-emission, swd-debug-port-unkeyed-header-pin-order) - matched by class, not by this slot (a buck principle can show up for an Ethernet gap). Where one genuinely covers the mechanism, research the APPLICATION delta and link it in `generalizes`; where it does not, state the principle for this slot yourself (level principle, no envelope) plus the topology/family record."
 ],
 "operating_point": {
  "impedance_ohm": 90,
  "gap_mm": 0.2444,
  "max_skew_mm": 2,
  "max_uncoupled_mm": 5
 },
 "missing": [
  {
   "class": "diff-pair",
   "min_level": "topology"
  },
  {
   "class": "return-path",
   "min_level": "topology"
  },
  {
   "class": "emi",
   "min_level": "topology"
  },
  {
   "class": "esd",
   "min_level": "topology"
  },
  {
   "class": "decoupling",
   "min_level": "topology"
  },
  {
   "class": "constraints-emission",
   "min_level": "principle"
  }
 ],
 "reasons": [
  "no record satisfies the class at this operating point and maturity floor"
 ],
 "existing_knowledge": [
  {
   "id": "buck-constraints-emission",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "constraints-emission"
   ],
   "applies": {
    "topologies": [
     "buck"
    ],
    "packages": [],
    "interfaces": []
   },
   "prose": "What a buck block must emit into constraints.json for the pipeline: (1) power entries with current_a from the RAIL BUDGET (consumer sum + ~30% headroom, rounded to a design ceiling) and dt_c from ambient; (2) a thermal entry when regulator dissipation > ~0.5 W - for async parts add the Schottky's Vf * I * (1-D), the diode often out-heats the IC; (3) layout_notes for P6/P7: hot-loop grouping, SW containment/separation, FB routing - these become placement groups and route_critical facts; (4) a blocks entry ({topology: buck}) so knowledge retrieval keys on it."
  },
  {
   "id": "buck-constraints-emission-layout-groups",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "constraints-emission"
   ],
   "applies": {
    "topologies": [
     "buck"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "What a buck block must hand downstream beyond the generic power, thermal and blocks entries, because nothing later can infer it. (1) The thermal entry needs a COPPER-AREA target next to the watts: effective RthetaJA is set by copper area, layer count and the number of vias under the pad, the datasheet's tabulated figure is explicitly not a design number, and the vendor's area curve is drawn for a four-layer 2/1/1/2 oz stack - so a board with a different stack must state its own assumption or the temperature rise is fiction. (2) Layout notes must produce THREE placement groups, not one: the hot loop (IC plus C_IN plus the HF bypass hard against the VIN and PGND pins), the gate-drive capacitors (C_BOOT across BOOT-SW, C_VCC across VCC-GND, each at its own pins), and the FB divider at the FB pin with its sense connection taken at the output bank. A placer told only about the hot loop will happily scatter the other two. (3) Emit copper CONTINUITY as a route fact rather than a hope: no route may cross the ground pour under the hot loop, the SW node or the inductor, because a cut there was measured to cost the entire benefit of the plane. (4) The exposed-pad via array is a land-pattern fact that must travel with the footprint, since it is simultaneously the thermal path and the ground reference."
  },
  {
   "id": "buck-input-hot-loop",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "power-loop",
    "emi"
   ],
   "applies": {
    "topologies": [
     "buck"
    ],
    "packages": [],
    "interfaces": []
   },
   "prose": "Layout rule #1 for every buck: the input cap carries the DISCONTINUOUS switch current. C_IN plus a 100 nF HF bypass AT the VIN pin, on the SAME layer as the IC; the C_IN -> VIN -> GND -> C_IN loop must be the shortest loop on the board; SW-node copper minimal. At ~1 MHz switching this matters more than copper weight (usb-buck power.md s7-9; every vendor layout section says the same). Solid GND pour + vias under the IC. At P6 this is a placement GROUP (constraints placement.groups) anchored on the IC with the input ceramics + HF bypass as members, placed and locked BEFORE the annealer runs - the cost function does not know the loop exists."
  },
  {
   "id": "in-aggressor-separation",
   "level": "principle",
   "maturity": "verified",
   "classes": [
    "emi"
   ],
   "applies": {
    "topologies": [],
    "packages": [],
    "interfaces": [
     "in"
    ],
    "parts": []
   },
   "prose": "Vendor practice, read from a precision sensor board (01258b p17): \"Sensor traces are separated from power (top layer) and digital (bottom layer) traces to reduce crosstalk\"; the amplifier is placed \"as close to the sensor as possible\" and on the opposite surface from the noisy digital part, which \"minimizes electrical and thermal crosstalk\"; power traces are \"kept short, straight and above ground plane for minimal crosstalk\". p4 adds that low-profile parts have reduced electrical crosstalk. The in-amp data sheet's layout section (ina333 p20) says keep traces short, use a ground plane, place parts close to the device pins, and its Fig 40 draws the two input traces as an equal-width parallel pair with the gain resistor across the gain pads. Author reasoning only, not on any cited page: that the amplifier's own output is the largest aggressor next to the smallest signal, that the pair should run over unbroken reference copper with no split or slot, that nothing should be routed between the inputs as a rule, and that the tolerable coupling ratio is the error budget over the output swing."
  },
  {
   "id": "in-bias-current-return-path",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "return-path"
   ],
   "applies": {
    "topologies": [
     "inamp"
    ],
    "packages": [],
    "interfaces": [
     "in"
    ],
    "parts": []
   },
   "prose": "MERGED (U22 prep, 2026-08-31) from bb-amp research tasks interface-in-1 (INA333) and interface-in-2 (AD8226 + AN1298): one rule witnessed by three vendors. An in-amp presents a near-infinite input impedance and still draws bias current; if the source gives that current no DC path to the amplifier's ground it has nowhere to go. INA333 p16: \"Without a bias current path, the inputs float to a potential that exceeds the common-mode range ... and the input amplifiers will saturate.\" AD8226 layout page: \"The input bias current of the AD8226 must have a return path to ground. When the source, such as a thermocouple, cannot provide a return current path, one should be created, as shown in Figure 62.\" AN1298 p14: bias current \"must find a DC path to their home (i.e., Ground)\". All three draw the same legal forms - grounded transformer centre tap, a single resistor to ground for a thermocouple, a resistor per input behind ac-coupling caps (f_HP = 1/(2*pi*RC)) - and AD8226 Table 2 footnote 1 fixes the direction for a pnp input stage: current flows OUT of the part, so the network sinks it. A bridge whose excitation return shares this board's ground and arrives as a third conductor already IS the path. The output then parks near a rail however good the differential signal is, and no downstream calibration recovers it - the classic failure of this circuit class."
  },
  {
   "id": "in-constraints-emission",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "constraints-emission"
   ],
   "applies": {
    "topologies": [],
    "packages": [],
    "interfaces": [
     "in"
    ],
    "parts": []
   },
   "prose": "What this interface has to hand the rest of the pipeline. Two of the emissions are direct vendor consequences. The AD8226's layout page puts additional input-path series resistance \"close to the in-amp inputs, which minimizes their interaction with parasitic capacitance from the PCB traces\" - that is a placement GROUP anchored on the input pins, whose members are the terminal, both legs' series parts and any created bias-return resistors; the annealer will not discover it. The same page says the two paths' \"input source impedance and capacitance ... should be closely matched\", which is a route rule of EQUALITY between two nets - same length, width, via count, neighbourhood - and explicitly not a controlled-impedance rule; emitting gap, skew or uncoupled-length dims here types the slot wrong and lets a designer satisfy the constraint while destroying the measurement. The third emission is the screen: the sensor front-end paper treats it as a driven circuit node with a chosen potential, so it must enter the netlist and BOM with its landing node declared, not be left to assembly. And when the source cannot return the amplifier's bias current, the network that returns it is schematic content with BOM lines, inside the same group."
  },
  {
   "id": "inamp-input-network-differential-cap-dominance",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "diff-pair"
   ],
   "applies": {
    "topologies": [
     "inamp"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "An in-amp input network is deliberately ASYMMETRIC in its capacitors, and that asymmetry is the whole trick. ADI's Figure 63 (RFI Suppression) puts R = 4.02 kohm in each input leg, CC = 1 nF from each leg to ground, and CD = 10 nF bridging the two legs, with the printed relations FilterFrequency_DIFF = 1/(2*pi*R*(2*CD + CC)) and FilterFrequency_CM = 1/(2*pi*R*CC), where CD >= 10 CC. Those values put the common-mode pole at 39.6 kHz and the differential pole at 1.9 kHz, about 21x lower (derived). The reason is stated plainly: \"Mismatch between the R x CC at the positive input and the R x CC at the negative input degrades the CMRR of the AD8226. By using a value of CD that is one magnitude larger than CC, the effect of the mismatch is reduced and performance is improved.\" Two ordinary-tolerance 1 nF parts cannot be matched; one CD ten times larger sets the differential response instead. Placement rides along: series R in an input path \"should be placed close to the in-amp inputs, which minimizes their interaction with parasitic capacitance from the PCB traces\". The STRAY case is the same law with CD = 0: nothing is fitted, CC is whatever each trace, pad and pin field presents to ground, and nothing swamps its mismatch - so only geometry defends CMRR: equal length, mirrored neighbours, equal clearance to ground copper on both layers. SCOPE: this board fits no input R/C network. That is a block-only scope exclusion for this run, NOT a finding that the network is unnecessary."
  },
  {
   "id": "inamp-supply-decoupling-and-local-ground",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "decoupling",
    "return-path"
   ],
   "applies": {
    "topologies": [
     "inamp"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "The in-amp's own local power and ground environment, as its vendor specifies it. Three parts, all from the AD8226 LAYOUT section and its Figure 61. (a) Supply quality is a measurement parameter, not a housekeeping detail: \"A stable dc voltage should be used to power the instrumentation amplifier. Note that noise on the supply pins can adversely affect performance.\" A precision in-amp converts supply noise into output error through its finite PSR, and PSR is specified per gain. (b) Decoupling is two-tier and the tiers are placed differently: \"A 0.1 uF capacitor should be placed as close as possible to each supply pin. As shown in Figure 61, a 10 uF tantalum capacitor can be used farther away from the part. In most cases, it can be shared by other precision integrated circuits.\" So the HF cap is per pin and local; the bulk cap is per rail and may be shared - a distinction that matters when a layout tries to save parts by sharing the wrong one. (c) The reference and the load must return to the part's own local ground. Figure 61 is titled \"Supply Decoupling, REF, and Output Referred to Local Ground\" and draws exactly that; the text adds \"The output voltage of the AD8226 is developed with respect to the potential on the reference terminal. Care should be taken to tie REF to the appropriate local ground.\" Any IR drop between the REF return and the load return appears at the output multiplied by one - it is not divided by the gain."
  },
  {
   "id": "mcu-decoupler-is-the-local-source",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "decoupling",
    "return-path"
   ],
   "applies": {
    "topologies": [
     "mcu"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "An MCU's supply current is an average; the die draws it as nanosecond spikes on every clock and I/O edge. AN2519 s2.1: if all eight I/O of a port switch together the pulse can be several hundred mA, and unloaded it lasts only a few ns. \"Such a current spike cannot be delivered over long power supply lines; the main source is (or should be) the decoupling capacitor.\" So the LOOP the capacitor discharges through IS the component. AN2519 Fig 2-1 (Incorrect Decoupling) draws the cap far from the MCU with the high-current ellipse enclosing a long path that runs through the power and ground PLANES - the planes then carry the spike and the whole ground plane radiates, not just the loop. Fig 2-2 moves the cap against the pins so the ellipse encloses only the pad-to-pin path, and adds a series ferrite upstream so the spike never reaches the plane (its impedance must stay low enough to drop no significant DC). NXP AN13033 Fig 3 draws the same loop in section: cap on top, one via straight down to the GND plane, one to VDD, the \"local current loop\" closing vertically over a few mm. ST says it as a Caution under its own power-supply scheme: the filtering capacitors go as close as possible to, or directly below, the pins. Consequence: a correctly chosen decoupler placed 10 mm away is a different, worse component."
  },
  {
   "id": "mcu-supply-pin-pair-decoupling",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "decoupling"
   ],
   "applies": {
    "topologies": [
     "mcu"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "Count the decoupling bank by SUPPLY PIN and by RAIL, never by device. Three documents show it independently: AN2519 s2.1 - \"for devices with multiple pairs of power and ground pins it is essential that there is a decoupling capacitor for every pair of pins\"; ST Figure 12, whose bank is written per pin group (\"2 x 100 nF\" against \"2 x VDD\") under a Caution that each supply pair must be decoupled; and AN13033 Table 6, which tabulates a decoupling capacitor PER PIN in a separate column from the bulk/bypass per DOMAIN. The count follows the package, not the part number: in TSSOP-20 this part bonds one VDD (16), one VSS (15), one VDDA (5) and no VSSA, so it takes one digital pair's worth plus one analog; the same die in LQFP takes more. Two consequences: bulk is per rail and the HF cap is per pin, so a second bulk never repairs a missing per-pin cap; and pin geometry decides which cap is easy - VDD/VSS are adjacent here, a naturally tiny loop, while VDDA sits ten positions away and returns to that same VSS. The VALUES are per-part, not universal. ST Figure 12 gives THIS family 2 x 100 nF + 1 x 4.7 uF on the digital pair and 10 nF + 1 uF on VDDA/VSSA, calling them \"filtering ceramic\" with no dielectric code. AN13033 Table 6 gives a different part a different set: 0.1 uF X7R ceramic per pin plus 10 uF bulk per domain. AN2519 asks only for a tantalum or ceramic on the main supply. Take values from the part in hand, not from here."
  },
  {
   "id": "mcu-supply-return-continuity",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "return-path",
    "emi"
   ],
   "applies": {
    "topologies": [
     "mcu"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "Every supply pin's return is half the connection, and the MCU datasheet puts a NUMBER on how good it has to be: Table 18 allows at most 50 mV between different VDD power pins and at most 50 mV between all the different ground pins. That is a layout budget - IR drop plus L x di/dt across the designer's own copper, driven by the same nanosecond edges the decouplers serve - not a power-supply tolerance line. Two vendors converge on how to meet it. AN13033 s9.4.2: route above a solid and unbroken ground plane; do NOT split the ground plane into separate analog, digital and power planes, a single continuous ground plane is recommended; and no floating metal of any kind near the MCU pins - its Fig 13 draws a copper shape with no stitching via AND the same shape with only ONE via, both labelled NOT CORRECT, and the shape stitched at both ends as CORRECT. Its s9.3 covers the board that cannot afford a dedicated plane pair: the requirement does not relax, \"the major requirement is to ensure a good structure for the ground and for the power supply\". s9.4.3 lists current return loop areas and lack of power and ground planes among the five main sources of radiation. One recorded disagreement: AN2519 s2.2 wants a separate analog ground joined to digital ground at a single point at the supply. On a package that bonds no VSSA pin the question does not arise."
  },
  {
   "id": "precision-buffer-pin-decoupling-and-input-routing",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "decoupling",
    "emi",
    "return-path"
   ],
   "applies": {
    "topologies": [
     "precision-buffer"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "A precision follower's layout errors show up as DC offset, not as visible noise: the datasheet states RFI can generally be identified as a variation in offset voltage or DC signal levels with changes in the interfering RF field (p23). Four moves come straight from the vendor's layout example, fig 34 on that page. (1) A low-ESR ceramic bypass capacitor at EACH supply pin, drawn at both V+ and V- and returned to the plane, with 0.1 uF called out in the text and placed closely across the supply pins. (2) A ground plane on another layer under the part, with surface-mount components as close to the device pins as possible. (3) The feedback network placed right at the inverting pin with its two resistors adjacent to each other - annotated \"place components close to device and to each other to reduce parasitic errors\". (4) \"Run the input traces as far away from the supply lines as possible\"; the figure boxes the whole high-impedance input network away from the supply routing. The reason the bypass must be AT the pin is that the amplifier's own rejection collapses with frequency: p9 figs 4 and 5 show CMRR near 130 dB and PSRR near 110-120 dB at DC, both falling to roughly 20 dB by 100 kHz. Above a few kilohertz a rail or common-mode disturbance arrives at the output essentially unrejected, and only the local capacitor and the plane stop it."
  },
  {
   "id": "sar-adc-constraints-emission",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "constraints-emission"
   ],
   "applies": {
    "topologies": [
     "sar-adc"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "What a sar-adc block must hand the pipeline, and where each item comes from. (1) A blocks entry {topology: sar-adc} so knowledge retrieval keys on the slot. (2) A power entry for the analog rail carrying BOTH the average supply current and the reference path's dynamic load: ADS8326 p.26 warns the average reference current is small while the instantaneous demand is not, so the reference and any buffer - not the converter alone - size that rail. No thermal entry is warranted for a micropower part (p.19, under 10 mW from VDD). (3) layout_notes that become placement groups and route rules downstream: the reference bypass capacitor adjacent to the REF and GND pins, as close as possible to the pin (ADS8326 p.22), with any current-limiting resistor between the reference SOURCE and that capacitor rather than between capacitor and pin (same page); 0.1 uF plus 1-10 uF at VDD with a 5-10 ohm resistor isolating a shared digital rail (ADS8326 p.27 figs 44/45); the whole converter on analog ground with the digital zone toward the connector (AN688 p.2 fig 2b). (4) route_critical for +IN, -IN and REF - short, never parallel to DCLOCK/DOUT/CS (AN688 p.4 fig 7, I = C dV/dt) - and the -IN sense point stated explicitly, so the router cannot re-attach the measurement's reference terminal to convenient ground copper (ADS8326 p.20)."
  },
  {
   "id": "swd-debug-port-unkeyed-header-pin-order",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "selection",
    "return-path"
   ],
   "applies": {
    "topologies": [
     "swd-debug-port"
    ],
    "packages": [],
    "interfaces": [
     "swd"
    ],
    "parts": []
   },
   "prose": "A standard debug connector solves plug orientation MECHANICALLY, and it spends pins on the return. Infineon AN220270 Figure 20 draws the 10-pin Cortex connector - 1 VTref, 2 SWDIO/TMS, 3 GND, 4 SWCLK/TCK, 5 GND, 6 (SWO)/TDO, 7 (KEY) GND, 8 NC/TDI, 9 (GNDDetect) GND, 10 nRESET - and its note 2 reads: \"Position 7 (KEY) has no pin and serves only as a key to properly orient the connector.\" It is a 1.27 mm 10-way shrouded part (for example Samtec FTSH-105-01-L-DV-K) and 4 of its 10 positions are GND, one beside each signal, so every signal has a return next to it. A plain 0.1 inch header has neither the key nor those returns, so on an unkeyed header the pin ORDER is the only defence left. The geometry below is a DERIVATION, not a vendor claim, and no source cited here states it: reversing an n-position unkeyed header maps position i to (n+1)-i, so an odd pin count has exactly one self-mapping position, the centre, and putting the RAIL there is the only arrangement in which reversal still lands the board's rail on the connector's rail position. Whether that makes a reversed plug SAFE depends on the probe's rail pin being a sense input rather than a driver, which no cited source states. Figure 23 shows the rail pin's own role: VTref is fed from the target's I/O power domain out to connector pin 1, with 100 nF at the connector, and is the rail the target's debug pull-ups hang on. For an STM32 the default is the keyed STDC14 instead (swd-debug-port-stm32-stdc14-default)."
  },
  {
   "id": "buck-upstream-inrush-limit",
   "level": "topology",
   "maturity": "approved",
   "classes": [
    "inrush",
    "selection"
   ],
   "applies": {
    "topologies": [
     "buck"
    ],
    "interfaces": [
     "usb",
     "usb-fs",
     "usb-pd",
     "poe"
    ],
    "packages": []
   },
   "prose": "Upstream bulk limit trap: a buck's input capacitance is bounded by the SOURCE, not by the buck. USB 2.0 allows 10 uF || 44 ohm at attach (spec s7.2.4.1); a USB-PD sink is allowed 100 uF under contract (cSnkBulkPd); PoE has its own inrush envelope. Check the source's rule BEFORE sizing C_IN. Soft-start makes OUTPUT caps invisible to the source's inrush test (usb-buck power.md s6) - so the output bank is sized by load step, not by the source rule."
  }
 ],
 "prior_tasks": [],
 "checklist": {
  "id": "usb-fs",
  "requires": [
   {
    "class": "diff-pair",
    "min_level": "topology",
    "note": "90 ohm differential D+/D-: width/gap for the stackup, intra-pair skew, no stubs, series-resistor and connector pad discontinuities"
   },
   {
    "class": "return-path",
    "min_level": "topology",
    "note": "unbroken reference under the pair from connector to PHY, including layer changes"
   },
   {
    "class": "emi",
    "min_level": "topology",
    "note": "separation from switch nodes and inductors (the aggressor side lives in buck-switch-node-containment)"
   },
   {
    "class": "esd",
    "min_level": "topology",
    "note": "VBUS / D+ / D- ESD parts, their placement at the connector, and the return path for the strike"
   },
   {
    "class": "decoupling",
    "min_level": "topology",
    "note": "VBUS bulk within the attach limit + PHY rail decoupling"
   },
   {
    "class": "inrush",
    "min_level": "topology",
    "note": "attach capacitance limit set by the source (USB 2.0 s7.2.4.1 / PD contract)"
   },
   {
    "class": "selection",
    "min_level": "topology",
    "note": "receptacle, CC/BC1.2 handling, common-mode choke and ESD part choice"
   },
   {
    "class": "constraints-emission",
    "min_level": "principle",
    "note": "what the interface must emit into constraints.json (diff_pairs impedance/skew, high_speed, placement)"
   }
  ],
  "maturity": "approved"
 },
 "policy": {
  "tiers": "Source tiers, best first: vendor-layout (the subject part's OWN datasheet layout section / eval board / reference layout) > vendor-appnote (same vendor, the topology) > cross-vendor (another vendor's note on the same topology/interface) > forum (corroboration only - NEVER a record's sole source; the close step refuses it). Declare the tier per fetch (--tier); vendor community subdomains are forced to forum. Prefer the highest tier that actually covers the operating point; two independent tiers beat one when they disagree - record the disagreement in prose.",
  "visual_reads": "Cited pages must be READ VISUALLY (Read the quarantined PDF page as an image): layout figures are the highest-value content and text extraction cannot see them. Every sources[] entry carries `page` and a `note` saying WHAT WAS READ there (figure/table/section and its claim); figure descriptions land in the record prose. The second reader re-reads exactly those pages to refute you.",
  "quarantine": "Every source enters the workspace through research.py fetch ONLY (allowlisted https download or a local file registered against an allowlisted origin URL); records may cite only ledger files (research/sources/<file>) - validate refuses anything else.",
  "maturity": "Write status draft + maturity draft. The second reader flips a record to verified; the owner approves after promotion. Never self-declare higher."
 },
 "allowlist": [
  {
   "domain": "ti.com",
   "kind": "vendor"
  },
  {
   "domain": "analog.com",
   "kind": "vendor"
  },
  {
   "domain": "st.com",
   "kind": "vendor"
  },
  {
   "domain": "nxp.com",
   "kind": "vendor"
  },
  {
   "domain": "microchip.com",
   "kind": "vendor"
  },
  {
   "domain": "infineon.com",
   "kind": "vendor"
  },
  {
   "domain": "onsemi.com",
   "kind": "vendor"
  },
  {
   "domain": "rohm.com",
   "kind": "vendor"
  },
  {
   "domain": "renesas.com",
   "kind": "vendor"
  },
  {
   "domain": "monolithicpower.com",
   "kind": "vendor"
  },
  {
   "domain": "diodes.com",
   "kind": "vendor"
  },
  {
   "domain": "richtek.com",
   "kind": "vendor"
  },
  {
   "domain": "torexsemi.com",
   "kind": "vendor"
  },
  {
   "domain": "semtech.com",
   "kind": "vendor"
  },
  {
   "domain": "silabs.com",
   "kind": "vendor"
  },
  {
   "domain": "nordicsemi.com",
   "kind": "vendor"
  },
  {
   "domain": "espressif.com",
   "kind": "vendor"
  },
  {
   "domain": "wch-ic.com",
   "kind": "vendor"
  },
  {
   "domain": "wiznet.io",
   "kind": "vendor"
  },
  {
   "domain": "realtek.com",
   "kind": "vendor"
  },
  {
   "domain": "nexperia.com",
   "kind": "vendor"
  },
  {
   "domain": "toshiba.com",
   "kind": "vendor"
  },
  {
   "domain": "toshiba.semicon-storage.com",
   "kind": "vendor"
  },
  {
   "domain": "vishay.com",
   "kind": "vendor"
  },
  {
   "domain": "littelfuse.com",
   "kind": "vendor"
  },
  {
   "domain": "bourns.com",
   "kind": "vendor"
  },
  {
   "domain": "epc-co.com",
   "kind": "vendor"
  },
  {
   "domain": "gansystems.com",
   "kind": "vendor"
  },
  {
   "domain": "ftdichip.com",
   "kind": "vendor"
  },
  {
   "domain": "sensirion.com",
   "kind": "vendor"
  },
  {
   "domain": "cirrus.com",
   "kind": "vendor"
  },
  {
   "domain": "ablic.com",
   "kind": "vendor"
  },
  {
   "domain": "aosmd.com",
   "kind": "vendor"
  },
  {
   "domain": "mpsind.com",
   "kind": "vendor"
  },
  {
   "domain": "latticesemi.com",
   "kind": "vendor"
  },
  {
   "domain": "xilinx.com",
   "kind": "vendor"
  },
  {
   "domain": "amd.com",
   "kind": "vendor"
  },
  {
   "domain": "murata.com",
   "kind": "vendor"
  },
  {
   "domain": "tdk.com",
   "kind": "vendor"
  },
  {
   "domain": "product.tdk.com",
   "kind": "vendor"
  },
  {
   "domain": "kemet.com",
   "kind": "vendor"
  },
  {
   "domain": "samsungsem.com",
   "kind": "vendor"
  },
  {
   "domain": "yageo.com",
   "kind": "vendor"
  },
  {
   "domain": "we-online.com",
   "kind": "vendor"
  },
  {
   "domain": "we-online.de",
   "kind": "vendor"
  },
  {
   "domain": "coilcraft.com",
   "kind": "vendor"
  },
  {
   "domain": "sumida.com",
   "kind": "vendor"
  },
  {
   "domain": "pulseelectronics.com",
   "kind": "vendor"
  },
  {
   "domain": "belfuse.com",
   "kind": "vendor"
  },
  {
   "domain": "hirose.com",
   "kind": "vendor"
  },
  {
   "domain": "jst.com",
   "kind": "vendor"
  },
  {
   "domain": "jst-mfg.com",
   "kind": "vendor"
  },
  {
   "domain": "molex.com",
   "kind": "vendor"
  },
  {
   "domain": "te.com",
   "kind": "vendor"
  },
  {
   "domain": "amphenol.com",
   "kind": "vendor"
  },
  {
   "domain": "gct.co",
   "kind": "vendor"
  },
  {
   "domain": "lcsc.com",
   "kind": "distributor"
  },
  {
   "domain": "jlcpcb.com",
   "kind": "distributor"
  },
  {
   "domain": "digikey.com",
   "kind": "distributor"
  },
  {
   "domain": "mouser.com",
   "kind": "distributor"
  },
  {
   "domain": "arrow.com",
   "kind": "distributor"
  },
  {
   "domain": "farnell.com",
   "kind": "distributor"
  },
  {
   "domain": "newark.com",
   "kind": "distributor"
  },
  {
   "domain": "rs-online.com",
   "kind": "distributor"
  },
  {
   "domain": "usb.org",
   "kind": "standards"
  },
  {
   "domain": "ieee.org",
   "kind": "standards"
  },
  {
   "domain": "ipc.org",
   "kind": "standards"
  },
  {
   "domain": "jedec.org",
   "kind": "standards"
  },
  {
   "domain": "electronics.stackexchange.com",
   "kind": "forum"
  },
  {
   "domain": "eevblog.com",
   "kind": "forum"
  }
 ],
 "forum_hosts": [
  "e2e.ti.com",
  "ez.analog.com",
  "community.st.com",
  "community.nxp.com",
  "community.infineon.com",
  "forum.digikey.com",
  "forum.microchip.com",
  "devzone.nordicsemi.com"
 ],
 "caps": {
  "depth_per_gap": 4,
  "sources_acquired": 0,
  "sources_remaining": 4,
  "attempts_used": 0,
  "attempts_cap": 12
 },
 "record_schema": {
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "hwde knowledge record",
  "type": "object",
  "required": [
   "id",
   "classes",
   "applies",
   "rule",
   "prose",
   "sources",
   "status",
   "origin"
  ],
  "additionalProperties": false,
  "properties": {
   "id": {
    "type": "string",
    "pattern": "^[a-z0-9][a-z0-9-]*$"
   },
   "classes": {
    "type": "array",
    "minItems": 1,
    "items": {
     "type": "string"
    }
   },
   "applies": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
     "topologies": {
      "type": "array",
      "items": {
       "type": "string"
      }
     },
     "packages": {
      "type": "array",
      "items": {
       "type": "string"
      }
     },
     "interfaces": {
      "type": "array",
      "items": {
       "type": "string"
      }
     },
     "parts": {
      "type": "array",
      "items": {
       "type": "string"
      }
     }
    }
   },
   "rule": {
    "oneOf": [
     {
      "type": "null"
     },
     {
      "type": "object",
      "minProperties": 1,
      "properties": {
       "enforced_by": {
        "type": [
         "string",
         "null"
        ]
       }
      },
      "additionalProperties": {
       "type": [
        "string",
        "number",
        "boolean",
        "null"
       ]
      }
     }
    ]
   },
   "prose": {
    "type": "string",
    "minLength": 1,
    "maxLength": 1500
   },
   "sources": {
    "type": "array",
    "minItems": 1,
    "items": {
     "type": "object",
     "required": [
      "file"
     ],
     "additionalProperties": false,
     "properties": {
      "file": {
       "type": "string",
       "minLength": 1
      },
      "page": {
       "type": "integer",
       "minimum": 1
      },
      "section": {
       "type": "string"
      },
      "note": {
       "type": "string"
      }
     }
    }
   },
   "status": {
    "type": "string",
    "enum": [
     "active",
     "draft",
     "superseded"
    ]
   },
   "origin": {
    "type": "string",
    "minLength": 1
   },
   "level": {
    "type": "string",
    "enum": [
     "principle",
     "topology",
     "family",
     "part",
     "instance"
    ]
   },
   "envelope": {
    "type": [
     "object",
     "null"
    ]
   },
   "envelope_note": {
    "type": "string",
    "minLength": 1,
    "maxLength": 600
   },
   "maturity": {
    "type": "string",
    "enum": [
     "draft",
     "verified",
     "approved",
     "proven"
    ]
   },
   "generalizes": {
    "type": "array",
    "items": {
     "type": "string"
    }
   },
   "approval": {
    "type": "object",
    "required": [
     "by",
     "date"
    ],
    "additionalProperties": false,
    "properties": {
     "by": {
      "type": "string",
      "minLength": 1
     },
     "date": {
      "type": "string",
      "pattern": "^\\d{4}-\\d{2}-\\d{2}$"
     },
     "note": {
      "type": "string"
     }
    }
   },
   "verification": {
    "type": "object",
    "required": [
     "by",
     "date"
    ],
    "additionalProperties": false,
    "properties": {
     "by": {
      "type": "string",
      "minLength": 1
     },
     "date": {
      "type": "string",
      "pattern": "^\\d{4}-\\d{2}-\\d{2}$"
     },
     "note": {
      "type": "string"
     }
    }
   },
   "evidence": {
    "type": "array",
    "items": {
     "type": "object",
     "required": [
      "workspace",
      "event",
      "date"
     ],
     "additionalProperties": false,
     "properties": {
      "workspace": {
       "type": "string",
       "minLength": 1
      },
      "board": {
       "type": "string"
      },
      "event": {
       "type": "string",
       "minLength": 1
      },
      "date": {
       "type": "string",
       "pattern": "^\\d{4}-\\d{2}-\\d{2}$"
      },
      "results": {
       "type": "string"
      },
      "note": {
       "type": "string"
      }
     }
    }
   }
  }
 },
 "record_template": {
  "id": "<usb-<what-the-rule-is>>",
  "classes": [
   "diff-pair"
  ],
  "applies": {
   "topologies": [],
   "packages": [],
   "interfaces": [
    "usb"
   ],
   "parts": []
  },
  "rule": null,
  "prose": "<the rule + why, incl. the figure descriptions you read; <= 1500 chars; ASCII>",
  "sources": [
   {
    "file": "research/sources/<file from research.py fetch>",
    "page": 1,
    "note": "<what was READ on that page: fig/table + claim>"
   }
  ],
  "status": "draft",
  "origin": "research:interface-usb-1",
  "level": "topology",
  "envelope": {
   "<dim>_<unit>": {
    "min": 0,
    "max": 0
   },
   "<name>_kind": {
    "in": [
     "<value>"
    ]
   }
  },
  "maturity": "draft",
  "generalizes": [],
  "envelope_note": "<what the rule scales with, and why these bounds>"
 },
 "checklist_schema": {
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "hwde coverage checklist",
  "type": "object",
  "required": [
   "id",
   "kind",
   "applies",
   "requires",
   "maturity",
   "origin"
  ],
  "additionalProperties": false,
  "properties": {
   "id": {
    "type": "string",
    "pattern": "^[a-z0-9][a-z0-9-]*$"
   },
   "kind": {
    "const": "coverage-checklist"
   },
   "applies": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
     "topologies": {
      "type": "array",
      "items": {
       "type": "string"
      }
     },
     "interfaces": {
      "type": "array",
      "items": {
       "type": "string"
      }
     }
    }
   },
   "requires": {
    "type": "array",
    "minItems": 1,
    "items": {
     "type": "object",
     "required": [
      "class",
      "min_level"
     ],
     "additionalProperties": false,
     "properties": {
      "class": {
       "type": "string"
      },
      "min_level": {
       "type": "string",
       "enum": [
        "principle",
        "topology",
        "family",
        "part",
        "instance"
       ]
      },
      "note": {
       "type": "string"
      }
     }
    }
   },
   "maturity": {
    "type": "string",
    "enum": [
     "draft",
     "verified",
     "approved",
     "proven"
    ]
   },
   "approval": {
    "type": "object",
    "required": [
     "by",
     "date"
    ],
    "additionalProperties": false,
    "properties": {
     "by": {
      "type": "string",
      "minLength": 1
     },
     "date": {
      "type": "string",
      "pattern": "^\\d{4}-\\d{2}-\\d{2}$"
     },
     "note": {
      "type": "string"
     }
    }
   },
   "verification": {
    "type": "object",
    "required": [
     "by",
     "date",
     "digest",
     "planted",
     "basis"
    ],
    "additionalProperties": false,
    "properties": {
     "by": {
      "type": "string",
      "minLength": 1
     },
     "date": {
      "type": "string",
      "pattern": "^\\d{4}-\\d{2}-\\d{2}$"
     },
     "note": {
      "type": "string"
     },
     "digest": {
      "type": "string",
      "pattern": "^[0-9a-f]{64}$"
     },
     "key_sha256": {
      "type": "string",
      "pattern": "^[0-9a-f]{64}$"
     },
     "planted": {
      "type": "object",
      "required": [
       "total",
       "caught"
      ],
      "additionalProperties": false,
      "properties": {
       "total": {
        "type": "integer",
        "minimum": 0
       },
       "caught": {
        "type": "integer",
        "minimum": 0
       },
       "kinds": {
        "type": "array",
        "items": {
         "type": "string"
        }
       }
      }
     },
     "basis": {
      "type": "object",
      "additionalProperties": {
       "type": "array",
       "minItems": 1,
       "items": {
        "type": "string",
        "minLength": 1
       }
      }
     }
    }
   },
   "sources": {
    "type": "array",
    "items": {
     "type": "object",
     "required": [
      "file"
     ],
     "additionalProperties": false,
     "properties": {
      "file": {
       "type": "string",
       "minLength": 1
      },
      "page": {
       "type": "integer",
       "minimum": 1
      },
      "section": {
       "type": "string"
      },
      "note": {
       "type": "string"
      }
     }
    }
   },
   "prose": {
    "type": "string",
    "maxLength": 1500
   },
   "origin": {
    "type": "string",
    "minLength": 1
   }
  }
 },
 "checklist_template": null,
 "classes": [
  "constraints-emission",
  "creepage",
  "decoupling",
  "diff-pair",
  "emi",
  "esd",
  "feedback",
  "inrush",
  "power-loop",
  "return-path",
  "selection",
  "sequencing",
  "sourcing",
  "thermal",
  "thermal-via"
 ],
 "levels": [
  "principle",
  "topology",
  "family",
  "part",
  "instance"
 ],
 "envelope_units": [
  "v",
  "mv",
  "kv",
  "a",
  "ma",
  "ua",
  "w",
  "mw",
  "kw",
  "hz",
  "khz",
  "mhz",
  "ghz",
  "ns",
  "us",
  "ms",
  "s",
  "c",
  "k",
  "mm",
  "um",
  "cm",
  "m",
  "pf",
  "nf",
  "uf",
  "mf",
  "nh",
  "uh",
  "mh",
  "ohm",
  "mohm",
  "kohm",
  "mohms",
  "pct",
  "oz",
  "mbps",
  "gbps",
  "bps",
  "layers",
  "pins",
  "v_per_ns",
  "v_per_us",
  "a_per_ns",
  "a_per_us"
 ],
 "paths": {
  "records": "research/records/<id>.yaml",
  "checklists": "research/checklists/<id>.yaml",
  "sources": "research/sources/",
  "task": "research/tasks/interface-usb-1.json"
 },
 "commands": {
  "fetch": "scripts/research.py fetch --workspace . --task interface-usb-1 --url <https://vendor/...pdf> --tier <vendor-layout|vendor-appnote|cross-vendor|forum> [--about <mpn>] [--expect pdf|html] [--part <LCSC|MPN>] (a host that refuses - 401/403/429 or a bot challenge - is recorded blocked_by_host, never evaded; --part then tries the distributor's hosted datasheet)",
  "validate": "scripts/research.py validate --workspace . --task interface-usb-1",
  "status": "scripts/research.py status --workspace . --task interface-usb-1"
 }
}