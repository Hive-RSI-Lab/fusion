{
 "task": "block-linear-regulator-2",
 "slot": "block:B4",
 "kind": "block",
 "token": "linear-regulator",
 "phase": "P2",
 "assignment": [
  "research block 'linear-regulator': populate thermal-via, decoupling (application delta only - principle parents exist)",
  "Populate the missing classes at this operating point with class-level records the coverage query can retrieve (applies keyed to the slot; level + envelope declarable at P2).",
  "The slot's checklist exists - fill only the classes it lists as missing; do not widen it.",
  "Principle-level records exist for some of the missing CLASSES (inamp-supply-decoupling-and-local-ground, mcu-decoupler-is-the-local-source, mcu-supply-pin-pair-decoupling, precision-buffer-pin-decoupling-and-input-routing) - matched by class, not by this slot (a buck principle can show up for an Ethernet gap). Where one genuinely covers the mechanism, research the APPLICATION delta and link it in `generalizes`; where it does not, state the principle for this slot yourself (level principle, no envelope) plus the topology/family record."
 ],
 "operating_point": {
  "vin_v": 12.0,
  "vout_v": 5.0,
  "iout_a": 0.04,
  "pdiss_w": 0.28,
  "board_layers": 4,
  "cooling_kind": "natural-convection",
  "cout_stability_kind": "ceramic-stable",
  "tab_net_kind": "none",
  "variant_kind": "fixed"
 },
 "missing": [
  {
   "class": "thermal-via",
   "min_level": "topology"
  },
  {
   "class": "decoupling",
   "min_level": "topology"
  }
 ],
 "reasons": [
  "no record satisfies the class at this operating point and maturity floor"
 ],
 "existing_knowledge": [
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
   "id": "linear-regulator-1117-output-cap-esr-window",
   "level": "family",
   "maturity": "approved",
   "classes": [
    "feedback",
    "decoupling"
   ],
   "applies": {
    "topologies": [
     "linear-regulator"
    ],
    "packages": [
     "SOT-223",
     "TO-252"
    ],
    "interfaces": [],
    "parts": [
     "AMS1117",
     "AMS1117-3.3",
     "LM1117"
    ]
   },
   "prose": "The 1117 output cap is a compensation element. LM1117 p15: minimum 10 uF if a tantalum is used, \"the ESR of the output capacitor should range between 0.3 ohm to 22 ohm\", 22 uF for the adjustable part with CADJ. AMS1117 p4 gives no ESR bound - only \"part of the device frequency compensation\", 22 uF solid tantalum \"will ensure stability for all operating conditions\", and without an adjust bypass \"smaller capacitors can be used with equally good results\". So 22 uF is conservative, TI's tantalum floor is 10 uF, and a FIXED 1117 has no adjust terminal. PROVENANCE: the window sits in LM1117 section 9, which opens (p14) with TI's note that these sections are \"not part of the TI component specification\" - guidance, not a guaranteed limit. CONSEQUENCE, restating the bound only: a candidate qualifies only if ITS OWN datasheet puts ESR inside 0.3-22 ohm; under 0.3 ohm it is outside the window. No source here states any dielectric family's ESR: \"does THIS 22 uF part qualify\" is a P3 part-slot question needing that part's datasheet, absent here. Why a floor exists is SLVA115A's mechanism (the loop needs an ESR zero); its p6 conclusion contrasts newer LDOs \"inherently ceramic capacitor stable\" with this older generation, where ESR \"is very important to consider\". INFERENCE: no 1117 page gives a frequency for 0.3 ohm; SLVA115A p2/p6 read ESR as the capacitor's minimum over frequency - the conservative reading, settled on a marginal part by ring count."
  },
  {
   "id": "linear-regulator-copper-is-the-heatsink",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "thermal"
   ],
   "applies": {
    "topologies": [
     "linear-regulator"
    ],
    "packages": [
     "SOT-223",
     "TO-252"
    ],
    "interfaces": [],
    "parts": []
   },
   "prose": "A linear regulator turns the whole input-output difference into heat: PD = (VIN-VOUT)*IL + VIN*IG, continuous, at full load (LM1117 p18 eq 2-3). No layout choice reduces it - the only freedom is where the heat goes. In a still-air SMD design the path is junction -> tab/lead -> board copper -> air, so the copper attached to the tab IS the heatsink and its AREA is a first-class design variable: the headline theta_JA on page 1 of a datasheet is only the value for whatever copper the vendor's test board carried. Size it in this order (LM1117 p18 eq 4-5): PD; TR(max) = TJ(max) - TA(max); required RthJA = TR(max)/PD; then read the copper area off the vendor's own area table - noting that this whole procedure sits in LM1117 section 9, which TI opens (p14) by disclaiming as \"not part of the TI component specification\". Placement matters as much as area. TI measured 16 SOT-223 copper layouts in one cubic foot of still air (AN-1028 p3, Table 1 + Fig 3 - pads 0.0123 to 1 sq in, top only / bottom only / half-and-half): RthJA falls from about 110 to about 40 C/W with area, and putting ALL the copper on the component side is 10-15 C/W better than either other placement at equal area (p4 conclusions). Those absolute values belong to AN-1028's power-MOSFET test vehicle, not to a 1117 - carry the shape (area helps, top side wins) and take absolute numbers from the part's own table."
  },
  {
   "id": "linear-regulator-esr-zero-compensation",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "feedback"
   ],
   "applies": {
    "topologies": [
     "linear-regulator"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "Why an older linear regulator names an ESR RANGE instead of just a capacitance. Its loop has three poles (SLVA115A Fig 1, p2): the dominant pole in the error amplifier, a LOAD pole set by COUT x RLOAD that moves with load current, and the pass-device pole from the pass element's parasitic capacitance. A three-pole high-gain loop cannot be stable, so it is compensated with a zero, and the cheapest zero available is the output capacitor's own ESR - fZ(ESR) = 1/(2*pi*RESR*COUT). Both ends of the window follow. Too LITTLE ESR puts fZ too high, so the gain crosses 0 dB at -40 dB/decade instead of -20: ringing, then oscillation. Too MUCH ESR puts fZ so low that the gain is still above 0 dB when the pass-device pole arrives. That is why this generation of datasheets plots a REGION OF STABILITY of ESR vs output current (Fig 2) rather than one number. Two practical consequences. The plotted ESR is the capacitor's MINIMUM ESR over frequency (note under Fig 2), so compare the window against the ESR at the capacitor's impedance minimum, not its 120 Hz value. And the test that settles it is a fast load transient: four rings or fewer means enough phase margin (p3-5 - a TPS76050 with 2.2 uF ceramic rings; the same cap plus 1 ohm does not). SLVA115A is written for PNP/PMOS pass elements - take the mechanism here, the numbers from the part."
  },
  {
   "id": "linear-regulator-live-tab-thermal-vias",
   "level": "topology",
   "maturity": "approved",
   "classes": [
    "thermal-via"
   ],
   "applies": {
    "topologies": [
     "linear-regulator"
    ],
    "packages": [
     "SOT-223",
     "TO-252"
    ],
    "interfaces": [],
    "parts": [
     "AMS1117",
     "AMS1117-3.3",
     "LM1117"
    ]
   },
   "prose": "On 1117-class parts the tab is the OUTPUT, not ground - AMS1117 p1 pin connections (1 GND/ADJ, 2 VOUT, 3 VIN) with the TO-252 view labelled TAB IS OUTPUT, and LM1117 p3 Fig 6-1 (DCY 4-pin SOT top view) labelled \"Tab is VOUT\" with Table 6-1 giving VOUT as SOT-223 pins 2 and 4, pin 4 being the tab. Two consequences for the heat path. (1) The top-side heatsink pour IS the VOUT net. The generic advice - \"put extra copper on the bottom of the board connected to the top pad by through-hole thermal vias\" (AN-1028 p4) - is only available when the far-side copper is on the SAME net, i.e. a VOUT island; a via from that pour to a GND plane is a short, not a heat path. Vendor two-sided theta_JA data presumes the stitch: AN-1028 p8 says its two-sided boards carry 0.02 in plated vias between the planes. (2) The stitch is not needed to make the far-side plane work: AMS1117 p5 states the spreading layer need not be electrically connected and that the FR-4 couples the tab pad to a plane opposite or inside. So on 2 layers with a GND bottom the move is a large top-side VOUT pour with the ground plane continuous underneath it and NO vias through it; any bottom-side VOUT island is stitched only to its own net."
  }
 ],
 "prior_tasks": [],
 "checklist": {
  "id": "linear-regulator",
  "requires": [
   {
    "class": "selection",
    "min_level": "topology",
    "note": "headroom at VIN(min) against the SPECIFIED dropout, current and package against continuous dissipation, and what the fixed vs adjustable variant needs at zero load - this is the class that decides the part\n"
   },
   {
    "class": "thermal",
    "min_level": "topology",
    "note": "copper area -> theta_JA. A linear regulator's pour IS its heatsink, so this class sizes the board before placement starts; a headline theta_JA without the copper area behind it is not coverage\n"
   },
   {
    "class": "thermal-via",
    "min_level": "topology",
    "note": "what the tab/pad copper may be stitched to. A tab that is a live node (VOUT on 1117-class parts) forbids the ordinary stitch-to-the-plane move, so the heat path must be settled before the pour is drawn\n"
   },
   {
    "class": "feedback",
    "min_level": "topology",
    "note": "the output capacitor IS the loop compensation. This generation of linear regulator needs an ESR zero in the loop (SLVA115A) and states its compensated region as a RANGE - 0.3 to 22 ohm on the LM1117 (p15) - so a capacitor whose ESR falls outside the window of the chosen part is outside that part's compensated region. What this class demands of a designer is therefore an acceptance test, not a banned-parts list: before an output capacitor is committed, ITS OWN datasheet must put its ESR inside the window the regulator states. The job of this row is to make the designer go and get that number. Re-ask it PER PART - the window and even its existence are part-specific, a newer ceramic-stable LDO inverts the rule outright, which is why the covering record's envelope is keyed on cout_stability_kind. (The one page-level datapoint in this task's ledger on a real capacitor is SLVA115A p4, which describes its 2.2 uF ceramic DUT as \"low ESR\" - qualitative, one part, and not a statement about ceramics in general.)\n"
   },
   {
    "class": "decoupling",
    "min_level": "topology",
    "note": "the input bypass and output bank the datasheet actually requires, by the part TYPE it names and not by value alone - both 1117 datasheets name a tantalum on input and output (LM1117 p14/p15, AMS p4), which is a fact about what those pages specify, not a claim about any dielectric's properties\n"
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
  "id": "<linear-regulator-<what-the-rule-is>>",
  "classes": [
   "thermal-via"
  ],
  "applies": {
   "topologies": [
    "linear-regulator"
   ],
   "packages": [],
   "interfaces": [],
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
  "origin": "research:block-linear-regulator-2",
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
  "task": "research/tasks/block-linear-regulator-2.json"
 },
 "commands": {
  "fetch": "scripts/research.py fetch --workspace . --task block-linear-regulator-2 --url <https://vendor/...pdf> --tier <vendor-layout|vendor-appnote|cross-vendor|forum> [--about <mpn>] [--expect pdf|html] [--part <LCSC|MPN>] (a host that refuses - 401/403/429 or a bot challenge - is recorded blocked_by_host, never evaded; --part then tries the distributor's hosted datasheet)",
  "validate": "scripts/research.py validate --workspace . --task block-linear-regulator-2",
  "status": "scripts/research.py status --workspace . --task block-linear-regulator-2"
 }
}