"""Catalogue dimensions of the bought parts, in mm, each with where it came from.

Every number a model uses lives here, so a part swapped for another
supplier's changes in one place. `src` names the page the figure came from
(the same pages as BOM.csv); a figure marked `std` is the ConFlat standard,
which every maker builds to (flanges from different makers mate).
"""
from __future__ import annotations

IN = 25.4

# ConFlat flanges (std: the ConFlat dimension table every maker publishes,
# e.g. Kurt J. Lesker's "ConFlat flange dimensions" page and MDC's catalogue).
CF = {
    # name: OD, bolt circle, bolts, hole d, thickness, tube OD, tube wall, bolt
    "2.75": dict(od=2.75 * IN, bc=2.312 * IN, n=6, hole=0.264 * IN, t=0.50 * IN,
                 tube_od=1.50 * IN, wall=0.065 * IN, bolt="1/4-28 UNF"),
    "4.50": dict(od=4.50 * IN, bc=3.628 * IN, n=8, hole=0.328 * IN, t=0.69 * IN,
                 tube_od=2.50 * IN, wall=0.065 * IN, bolt="5/16-24 UNF"),
    "6.00": dict(od=6.00 * IN, bc=5.128 * IN, n=16, hole=0.328 * IN, t=0.78 * IN,
                 tube_od=4.00 * IN, wall=0.083 * IN, bolt="5/16-24 UNF"),
}

# Chamber: 6 in. CF 6-way cross, 304 SS (Kurt J. Lesker C6-0600 class).
# a = flange face to cross centre.
CROSS = dict(flange="6.00", a=135.0, src="DN100CF 6-way cross, 270 mm face to face (Metallic Flex CF fittings table)")

# Zero-length reducers: a thick 6 in. flange tapped for the small flange.
REDUCER = {
    "6.00-2.75": dict(t=0.88 * IN, bore=1.50 * IN, src="Accu-Glass 200317 or Duniway A0600X275T (both 1.50 in bore); thickness assumed"),
    "6.00-4.50": dict(t=0.88 * IN, bore=2.50 * IN, src="Duniway A0600X450T (2.50 in bore, BOM F5); thickness assumed"),
}

# HV feedthrough, 2.75 in. CF, rated >= 50 kV DC. Envelope of a 50-60 kV
# ceramic feedthrough with a single conductor (air side ends in a threaded
# stud for the cable's corona ball).
HVFT = dict(flange="2.75", kv=50, air_len=150.0, air_od=1.245 * IN, vac_len=55.0, vac_od=1.00 * IN,
            pin_d=0.062 * IN, pin_vac=15.0, pin_air=20.0,
            src="SST KT44581 page (50 kV, 0.062 in pin) and SST HV connector datasheet "
                "(plug ~1.245 in OD, insulator ~1.00 in OD); lengths are envelopes to confirm with SST")

# Viewport 2.75 in. CF, Kodial glass, zero-length.
VIEWPORT = dict(flange="2.75", view_d=1.40 * IN, glass_t=3.3, height=0.50 * IN,
                src="Accu-Glass 112402 VPG-1.4-275 (1.40 in view); thickness not published, CF std used")
# Lead-glass X-ray shield that bolts on the air side of the viewport (2 mm Pb eq).
LGS = dict(od=2.75 * IN, t=0.75 * IN, src="Accu-Glass 115001 LGS-150-275; thickness assumed")

# 2.75 in. CF tee (gauge tree) and 2.75 in. CF to KF16 adapter.
TEE275 = dict(a=2.00 * IN, src="Nor-Cal 3T-150 class 2.75 CF tee; a assumed")
KF16 = dict(flange_od=30.0, len_cf=1.38 * IN, tube_od=0.75 * IN, src="Nor-Cal ANC-NW-16-275 class; length assumed")

# Gauges (envelopes): Pirani with 0-10 V out, capacitance manometer 0-100 mTorr class.
PIRANI = dict(d=40.0, len=95.0, src="Pfeiffer TPR 280 class active Pirani, KF16; envelope assumed")
CDG = dict(d=63.0, len=110.0, src="Inficon CDG025D class capacitance gauge, KF16; envelope assumed")

# Turbo pump, DN63CF (4.5 in. CF) inlet, HiPace 80 class.
TURBO = dict(flange="4.50", body_d=97.0, height=155.2, src="Pfeiffer HiPace 80 DN63 CF-F manual (97 mm body, 155.2 mm high)")

# Two-stage rotary vane rough pump (3-6 CFM class): box envelope.
ROUGH = dict(l=385.0, w=210.0, h=315.0, src="VEVOR VP245 5 CFM 2-stage page (385 x 210 x 315 mm; page inch figures disagree)")

# Deuterium needle valve (leak valve) on 2.75 in. CF: envelope.
LEAK = dict(body=60.0, len=110.0, src="variable leak valve on 2.75 CF class")

# He-3 proportional counter (surplus, 1 in. x ~6 in. active).
HE3 = dict(d=25.4, len=200.0, src="surplus He-3 tube, 1 in. diameter class")

# T-slot aluminium extrusion 30 x 30 (8 mm slot).
TSLOT = dict(w=30.0, src="30x30 B-type T-slot extrusion")


def cf(size: str) -> dict:
    return CF[size]
