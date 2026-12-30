{
 "task": "block-series-voltage-reference-1",
 "slot": "block:B10",
 "kind": "block",
 "token": "series-voltage-reference",
 "phase": "P2",
 "assignment": [
  "research block 'series-voltage-reference': populate sourcing",
  "Populate the missing classes at this operating point with class-level records the coverage query can retrieve (applies keyed to the slot; level + envelope declarable at P2).",
  "The slot's checklist exists - fill only the classes it lists as missing; do not widen it.",
  "No principle parent exists: a record that states the principle (level principle, no envelope) plus one at topology/family level is the usual pair."
 ],
 "operating_point": {
  "vin_v": 5.0,
  "vout_v": 2.5,
  "iout_a": 0.001,
  "board_layers": 4,
  "ambient_max_c": 40,
  "initial_accuracy_max_pct": 0.2,
  "iout_ua": 500,
  "load_kind": "switched-cap",
  "output_cap_kind": "datasheet-defined"
 },
 "missing": [
  {
   "class": "sourcing",
   "min_level": "topology"
  }
 ],
 "reasons": [
  "no record satisfies the class at this operating point and maturity floor"
 ],
 "existing_knowledge": [
  {
   "id": "series-voltage-reference-error-stack",
   "level": "principle",
   "maturity": "approved",
   "classes": [
    "selection"
   ],
   "applies": {
    "topologies": [
     "series-voltage-reference"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "A series reference contributes NO offset and all gain: its error multiplies every reading, so it must be budgeted at the measurement, not at the reference. TI SNAA320B p5 Fig 4-2 draws it - the error bowtie opens linearly from mid-scale to positive and negative full scale - and gives the stack, Eq 1 worst case = accuracy + tempco + hysteresis + long-term drift + 1/f noise, Eq 2 the RSS of the same terms, with the note that a real system lands between the two but closer to RSS. p6 Table 4-1 works it for a 0.05% / 6 ppm-per-C part: initial accuracy 500 ppm, tempco 990 ppm (over -40 to +125 C), hysteresis 40 ppm, 1/f noise 15 ppm; worst case 1545 ppm, RSS 1110 ppm. Two lessons in those numbers: the tempco term dominates an uncalibrated design (990 of 1545 ppm), and the example openly omits solder shift, long-term drift and line/load regulation, so a real budget is worse than the table. p6 Table 5-1 says what calibration buys: a single-point (25 C) calibration removes initial accuracy, solder shift and thermal hysteresis; only multipoint removes temperature drift. An uncalibrated non-ratiometric board therefore carries every row, which is why part selection - not layout - is where this block's error budget is won or lost. Vendors spec each term separately (ADI ADR4520 Table 3 lists accuracy, TC, solder heat shift, hysteresis and long-term drift as five distinct rows), so the stack can always be assembled from the datasheet."
  },
  {
   "id": "series-voltage-reference-solder-shift-and-grade",
   "level": "topology",
   "maturity": "approved",
   "classes": [
    "sourcing"
   ],
   "applies": {
    "topologies": [
     "series-voltage-reference"
    ],
    "packages": [],
    "interfaces": [],
    "parts": []
   },
   "prose": "Two of this block's error terms are bought, not designed. GRADE: the ADR4520 B grade is +/-0.02 pct and 2 ppm/C, the A grade +/-0.04 pct and 4 ppm/C, in the same 8-lead SOIC (p3) - the suffix, not the base part number, is what the budget depends on, so a BOM or a distributor line item without it is not a specification. REFLOW: the same table lists SOLDER HEAT SHIFT +/-0.02 pct - as large as the entire B-grade initial accuracy. ADI p29 defines it as a permanent shift induced by reflow, \"caused by changes in the stress exhibited on the die by the package materials when these materials are exposed to high temperatures\", more pronounced with lead-free profiles. TI measured it (REF70 p19): 32 devices on 1.65 mm FR4 boards, 114 x 152 mm, lead-free paste, profile peaking near 250 C; the LCCC population centres at +0.03 pct and the VSSOP one at -0.04 pct - both larger than those parts' +/-0.025 pct accuracy spec (p9) - with the warning that \"higher shifts are also possible depending on the size, thickness, and material of the printed circuit board\". The actionable part is an assembly constraint: exposure to multiple reflows causes additional shifts, so \"if the PCB is exposed to multiple reflows, the device must be soldered in the last pass\". On an uncalibrated board none of this is recoverable - per SNAA320B p6 Table 5-1 solder shift is removed by calibration, nothing else."
  }
 ],
 "prior_tasks": [],
 "checklist": {
  "id": "series-voltage-reference",
  "requires": [
   {
    "class": "selection",
    "min_level": "topology",
    "note": "input headroom/dropout is a hard gate BEFORE any accuracy talk (per-VOUT, over temperature, at load), then the DC error ladder - initial accuracy, tempco grade, hysteresis, long-term drift, noise - stacked as one budget"
   },
   {
    "class": "decoupling",
    "min_level": "topology",
    "note": "the output capacitor is a stability component with a permitted RANGE (min AND max) plus an ESR band, and the bulk cap a switched-capacitor converter load needs at its REF pin must live inside that same window"
   },
   {
    "class": "thermal",
    "min_level": "topology",
    "note": "the ppm/C is a box, not a slope: converting it to error over the real range, plus thermal hysteresis (per excursion, per cycle) and self-heating"
   },
   {
    "class": "return-path",
    "min_level": "topology",
    "note": "IR drop from the reference output pin to the load pin is uncalibratable gain error - placement at the load, trace budget vs LSB/2, force/sense (Kelvin) when the part offers it"
   },
   {
    "class": "sourcing",
    "min_level": "topology",
    "note": "the grade suffix (not the base part number) sets accuracy and tempco, and reflow permanently shifts the output - assembly order is part of the spec"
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
  "id": "<series-voltage-reference-<what-the-rule-is>>",
  "classes": [
   "sourcing"
  ],
  "applies": {
   "topologies": [
    "series-voltage-reference"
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
  "origin": "research:block-series-voltage-reference-1",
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
  "task": "research/tasks/block-series-voltage-reference-1.json"
 },
 "commands": {
  "fetch": "scripts/research.py fetch --workspace . --task block-series-voltage-reference-1 --url <https://vendor/...pdf> --tier <vendor-layout|vendor-appnote|cross-vendor|forum> [--about <mpn>] [--expect pdf|html] [--part <LCSC|MPN>] (a host that refuses - 401/403/429 or a bot challenge - is recorded blocked_by_host, never evaded; --part then tries the distributor's hosted datasheet)",
  "validate": "scripts/research.py validate --workspace . --task block-series-voltage-reference-1",
  "status": "scripts/research.py status --workspace . --task block-series-voltage-reference-1"
 }
}