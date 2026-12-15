"""Catalogue dimensions of the bought parts, in mm, each with where it came from.

Every number a model uses lives here, so a part swapped for another
supplier's changes in one place. `src` names the page the figure came from
(the same pages as ../BOM.csv where the part is priced). A figure marked
"envelope" is a box drawn round the part to check fit; confirm it on the
part you buy before cutting the cooler plate or the box.
"""
from __future__ import annotations

# Tape and coil (DESIGN.md s.1). Thickness 0.13 mm: Fujikura FYSC-SCH04.
TAPE = dict(w=4.0, t=0.13, src="Fujikura MT27 talk (Daibo), FYSC-SCH04 row: 4 mm x 0.13 mm")
COIL = dict(turns=50, r_in=15.0)

# Hall sensor, TO-92 (LPG) package, DRV5055A2.
TO92 = dict(w=4.0, h=3.15, t=1.52, lead_len=15.3, lead_w=0.45, element_depth=1.03,
            src="TI DRV5055 datasheet SBAS640C: LPG0003A outline (3.9-4.1 wide, 3.05-3.25 body, "
                "1.52 thick, leads 15.1-15.5) and Fig. 6-5 (Hall element 1030 um under the flat face)")

# TO-247 (Q1, Q2, Q3, Schottky): JEDEC TO-247-3 outline.
TO247 = dict(w=15.9, l=20.9, t=5.0, tab_t=2.0, hole_d=3.6, hole_from_top=6.15, lead_len=20.0,
             src="JEDEC TO-247AD outline as drawn in the IXYS IXTH80N075L2 datasheet (body 15.6-16.1 x "
                 "20.8-21.1 x 4.8-5.2, mounting hole 3.55-3.65)")

# LiFePO4 3.2 V 105 Ah prismatic cell, M6 studs.
CELL = dict(l=130.3, w=36.7, h=195.5, stud_d=6.0, stud_h=5.0, stud_pitch=67.0,
            src="EVE LF105 datasheet: 130.3 x 36.7, 195.5 without terminals, 200.5 with, terminals 67.0 apart")

# 125 A ANL fuse in its holder (Blue Sea 5005 class): envelope.
FUSE = dict(l=88.0, w=38.0, h=30.0, src="ANL fuse holder: an envelope, no drawing opened; confirm on the holder bought")

# Battery disconnect switch (E-stop), Blue Sea 6006 m-Series.
DISCONNECT = dict(w=71.8, h=50.0, knob_d=50.0, knob_h=25.0,
                  src="Blue Sea 6006: 2.825 in (71.8 mm) square body (harbourchandler.ca listing); depth not "
                      "published there, 50 mm body + 25 mm knob is an envelope")

# Ballast: 0.05 ohm 50 W aluminium-housed resistor Ohmite (Arcol) HS50 R05 J, 4 in parallel on one heatsink.
# Letters are the maker's drawing: A width over the flanges, D body width, C height, E body length,
# B length over the terminals, F x G fixing centres, L hole, K flange thickness (all max or nominal).
BALLAST_R = dict(body_l=49.1, base_w=28.0, body_w=14.2, h=14.8, over_l=72.5, fix_l=39.7, fix_w=21.4,
                 hole_d=3.2, flange_t=2.6,
                 src="Ohmite/Arcol HS series datasheet (HS_Resistors.pdf via the Digi-Key HS50-R05-J page), "
                     "HS50 row: A 28.0, B 72.5, C 14.8, D 14.2, E 49.1, F 39.7, G 21.4, K 2.6, L 3.2")
HEATSINK = dict(l=254.0, w=100.0, base_t=5.0, fin_h=15.0, fins=12, fin_t=2.0,
                src="ATS-EXL2-254-R0: 254 x 100 x 20 overall (Digi-Key page). Base thickness and fin count are "
                    "not published: drawn as a 5 mm base and 12 fins, an envelope")

# CPU tower cooler, Cooler Master Hyper 212 RGB Black Edition; held on the plate with its LGA115x bracket (75 mm).
COOLER = dict(w=120.0, d=79.6, h=158.8, base=40.0, base_h=8.0, fan_t=25.0, hole_pitch=75.0,
              src="Cooler Master product page: 120 x 79.6 x 158.8 with fan, fan 120 x 120 x 25; 4 direct-contact "
                  "heatpipes (no flat base plate, so the 6 mm aluminium plate spreads the heat). Base size not "
                  "published: drawn 40 x 40")

# Shunt 50 A / 75 mV (Accuenergy class).
SHUNT = dict(l=104.0, w=21.5, h=12.0, hole_pitch=62.0, hole_d=8.5, term_pitch=85.0, stud_d=5.0,
             src="Accuenergy Shunt-50A 75 mV drawing: 104.0 x 21.5 base, 2 x 8.5 holes at 62.0, M5 terminals "
                 "85.0 apart; height an envelope (confirm on the shunt bought)")

# Lead cable: 4 AWG (21 mm^2) flexible copper, welding cable class.
LEAD = dict(od=11.0, src="4 AWG welding cable class, 11 mm over the jacket as an envelope (confirm on the cable bought)")

# Lid interlock: Littelfuse 59140 flange-mount reed sensor (normally open, closes with the magnet near)
# and its 57140 actuator magnet in the lid. Lifting the lid opens the loop; no force on the lid.
REED = dict(l=23.0, w=14.0, h=6.0, slot_w=3.2, slot_l=3.81, slot_x=7.0, operate=(9.0, 16.0),
            release=(10.0, 17.0),
            src="Littelfuse 59140 datasheet rev 3/25/22 (mm.digikey.com .../4748/59140_3-25-22.pdf): body 23.0 x "
                "14.0 x 6.0, one 3.20 x 3.81 mounting slot; with the 57140 actuator it operates at 9-16 mm and "
                "releases at 10-17 mm. Slot position drawn 7 mm from centre, an envelope")
MAGNET = dict(l=23.0, w=14.0, h=6.0, slot_w=3.2, slot_l=3.81, slot_x=7.0,
              src="Littelfuse 57140-000 actuator, same 23.0 x 14.0 x 6.0 outline as the 59140 (same datasheet; "
                  "Digi-Key CA 57140-000 page)")

# Arm key switch: E-Switch KO128G2007, 19 mm panel hole.
KEYSWITCH = dict(hole_d=19.0, bezel_d=23.0, body_l=35.0,
                 src="E-Switch KO128 series: 19 mm panel cut-out; bezel and body length an envelope")

# Cryogenic PT100: Evosensors 4-wire probe, 1/8 in x 2 in 316 SS sheath.
PT100 = dict(d=3.2, l=50.8, lead_d=2.4,
             src="Evosensors 4-wire cryogenic RTD probe page: 3.2 mm sheath, 50.8 mm long, PFA lead 2.4 mm")

# Quench heater: TE ROX3SJ10R, 10 ohm 3 W metal oxide, axial.
HEATER = dict(d=5.5, l=16.0, src="TE ROX3 series, 3 W axial body about 5.5 dia x 16 (envelope; confirm on the part)")

# Coil-driver board: pcb/coil-driver/; outline not fixed yet, 4 x M3 plated holes.
BOARD = dict(l=100.0, w=80.0, t=1.6, hole_in=4.0, comp_h=15.0,
             src="placeholder until pcb/coil-driver/kicad exists (requirements: 4 x M3 plated holes, no outline cap)")

# Ballast over-temperature cut-out: KSD301 class bimetal thermostat, 70 C normally closed, flange mount.
THERMOSTAT = dict(l=24.0, w=10.0, h=9.0, src="KSD301 class flange-mount thermostat, about 24 over the flange, "
                  "body 15 dia x 9: an envelope; confirm on the part bought")

# Hardware drawn in the assembly.
STANDOFF = dict(af=5.5, src="M3 hex standoff, 5.5 mm across flats (drawn as a 6 mm round)")
ROD = dict(d=4.0, spacer_od=8.0, spacer_id=4.5, washer_od=20.0, washer_t=1.6, m4_washer_od=9.0, nut_af=7.0, nut_h=3.2,
           src="M4 threaded rod; 8 mm OD aluminium tube as spacers; M4 x 20 penny washer under the fins, plain M4 washer (9 OD) and nut (7 AF, 3.2) on top")
