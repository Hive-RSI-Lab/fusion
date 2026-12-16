"""Catalogue dimensions of the bought parts, in mm, each with where it came from.

Every number a model uses lives here, so a part swapped for another
supplier's changes in one place. `src` names where the figure came from
(rows of ../../../glow-paschen/BOM.csv for the shared parts, ../../BOM.csv for the rest). A figure marked
"envelope" is a box or cylinder drawn round the part to check fit; no maker's
drawing was opened for it, so confirm it on the part you buy before drilling
the base plate or printing the brackets.
"""
from __future__ import annotations

# ---- chamber
GLASS = dict(od=51.0, id=47.0, l=300.0,
             src="glow-paschen BOM line 6: Corning Pyrex BS-051, 51 mm OD x 2.0 mm wall; cut to 300 (DESIGN.md s.2)")
SLEEVE = dict(od=8.0, id=6.4, src="glow-paschen BOM line 46: 8 mm OD borosilicate tube; ID 6.4 is an envelope (fits over M6)")
M6 = dict(d=6.0, nut_af=10.0, nut_h=5.0, washer_od=12.0, washer_t=1.6,
          src="ISO 4032 M6 nut (10 AF, 5.2 high), ISO 7089 M6 washer (12 OD, 1.6 thick); nylon parts the same size")
LUG = dict(d=9.0, h=6.0, src="M4 screw head plus a ring lug: envelope")

# ---- vacuum
KF16 = dict(flange_d=30.0, flange_t=4.0, tube_od=19.05,
            src="ISO-KF DN16 flange: 30 mm OD; 3/4 in (19.05) stub tube. Flange thickness 4 is an envelope")
CROSS = dict(arm=40.0, src="glow-paschen BOM line 8, 4-way cross: centre to flange face 40 is an envelope (listing has no drawing)")
CLAMP = dict(od=40.0, id=30.2, w=10.0, src="KF16 hinged clamp ring: envelope (wing nut not drawn)")
NPT_KF = dict(thread_d=13.7, thread_l=10.0, hex_af=19.05, hex_l=15.0, neck_l=11.0,
              src="1/4 NPT is 13.716 OD (ASME B1.20.1); hex 3/4 in, lengths an envelope (glow-paschen BOM lines 7, 13)")
PIRANI = dict(neck_d=19.05, neck_l=12.0, body_d=40.0, body_l=80.0, plug_d=20.0, plug_l=25.0,
              src="Thyracont VCP63MV (glow-paschen BOM line 3): envelope; confirm against the manual's drawing")
VALVE = dict(face=40.0, body=36.0, bonnet_d=24.0, bonnet_l=32.0, wheel_d=40.0, wheel_t=10.0,
             src="GDJ-16 right-angle valve (glow-paschen BOM line 9): face-to-axis 40 and body 36 are an envelope")
SOLENOID = dict(body=22.0, body_l=25.0, coil=32.0, coil_h=40.0,
                src="Beduan 24 V NC 1/8 NPT (glow-paschen BOM line 15): envelope")
NEEDLE = dict(d=16.0, l=22.0, stem_d=10.0, stem_l=18.0, knob_d=20.0, knob_t=10.0,
              src="HongBoW 1/8 NPT needle valve (glow-paschen BOM line 14): envelope")
FLARE = dict(hex_af=17.5, l=30.0,
             src="1/4 SAE flare male x 1/4 NPT female brass adapter (glow-paschen BOM line 12): envelope")
HOSE = dict(od=12.0, src="R410A charging hose, 1/4 SAE flare ends (glow-paschen BOM line 11): 12 OD envelope")
GAS_TUBE = dict(od=6.35, src="1/4 in tube to the gas train")

# ---- HV
MODULE = dict(l=82.0, w=55.0, h=28.0,
              src="AHV24VN2KV10MAW, the negative twin of glow-paschen's AHV24V2KV10MAW, same case (BOM.csv line 2, DESIGN.md s.2): 82 x 55 x 28")
BALLAST_R = dict(body_l=30.0, body_w=16.0, h=15.0, flange_l=36.0, flange_w=28.0, flange_t=2.0, over_l=46.0,
                 src="10 W aluminium-housed resistor, HS10/RH-10 class (glow-paschen BOM line 29): envelope")
HV_WIRE = dict(od=3.5, src="silicone HV wire, >= 10 kV: 3.5 OD envelope")
PERF_ENV = dict(h=12.0, src="reed relay, 100 k dump and 10 x 2 M bleeder on the perfboard: 12 high envelope")

# ---- control
BOARD = dict(l=120.0, w=90.0, t=1.6, comp_h=20.0, hv_block=(10.0, 10.0, 12.0), lv_conn_h=12.0, lv_conn_w=10.0,
             src="glow-ctl board (pcb/glow-ctl/): outline and part heights an envelope until the layout is final")
STANDOFF_M4 = dict(af=7.0, h=25.0, src="M4 x 25 brass hex standoff (7 AF)")
EARTH_STUD = dict(d=6.0, l=25.0, nut_af=10.0, nut_h=5.0, src="glow-paschen BOM line 48 earth stud kit, M6 x 25: envelope")
GLAND_PG9 = dict(hole=15.5, body_d=22.0, out_l=20.0, nut_af=19.0, nut_t=5.0,
                 src="PG9 nylon cable gland: 15.2 thread, 19 AF; envelope")
GLAND_PG7 = dict(hole=12.8, body_d=18.0, out_l=16.0, nut_af=15.0, nut_t=4.0,
                 src="PG7 nylon cable gland: 12.5 thread, 15 AF; envelope")
CABLE = dict(od=6.0, src="loop cable to J_LOOP: envelope")

# ---- interlocks
D4NS = dict(w=30.0, d=30.0, h=78.0, key_w=10.0, key_t=4.0, key_l=30.0, key_in=20.0,
            src="Omron D4NS-1CF (glow-paschen BOM line 35): 30 x 30 x 78 is an envelope with the head on top; "
                "key 10 x 4 x 30 enters the head 20 deep (envelope)")
REED = dict(d=8.0, l=38.1, operate=(0.0, 3.7),
            src="Littelfuse 59070 threaded cylinder switch, 57070 magnet (glow-paschen BOM line 52): M8 x 1.25 barrel, "
                "38.10 long; operate gap 3.7 (datasheet pull-in at the low end), confirm on the pair bought")
MAGNET = dict(d=8.0, l=38.1, src="Littelfuse 57070 magnet: M8 barrel, 38.10 long, same envelope as the switch")

# ---- control box devices (22 mm range; panel hole 22.3)
PANEL_HOLE = 22.3
KEYSWITCH = dict(bezel=30.0, bezel_h=8.0, body_d=30.0, body_l=45.0,
                 src="Omron A22NK (glow-paschen BOM line 33): 22.3 cutout from the page; bezel and depth an envelope")
ESTOP = dict(head_d=40.0, head_h=30.0, body_d=30.0, body_l=45.0,
             src="IDEC AB6E (glow-paschen BOM line 34): 22 mm; head and depth an envelope")
LAMP = dict(bezel=30.0, bezel_h=10.0, body_d=30.0, body_l=40.0,
            src="Schneider XB5EVB4 (glow-paschen BOM line 36): 22 mm cutout from the page; envelope")

# ---- base
FOOT = dict(d=25.0, h=10.0, src="rubber bumper foot, 25 x 10: envelope")

# ---- mirror-probe: magnets, probe, bellows (BOM.csv here is this demo's)
RING = dict(od=50.8, id=6.35, l=50.8, src="K&J Magnetics RY04Y0 (BOM.csv): 2 in OD x 1/4 in ID x 2 in long")
SET_SCREW = dict(d=6.0, l=10.0, src="M6 x 10 A2 grub screw, ISO 4026")
CSK_M4 = dict(d=4.0, head_d=8.0, head_h=2.0, l=12.0, core=3.2,
              src="M4 x 12 brass countersunk screw, ISO 2009 (8 head, 90 degrees): envelope; the core is drawn in the tapped plate")
GUIDE = dict(od=4.76, id=3.34, l=110.0, src="BOM.csv: 304 tube 3/16 in OD x 0.028 in wall")
LINER = dict(od=6.2, id=4.8, l=50.0, src="PTFE tube 3/16 in ID x 1/4 in OD, pushed onto the guide and its OD sanded or turned to 6.2 so it slides into the 6.35 ring bore (BUILD.md)")
UNION = dict(hex_af=11.1, l=45.0, over=19.0, bore=3.3,
             src="3/16 x 1/8 in brass compression union with PTFE ferrules both ends, so it comes off the guide (BOM.csv): 7/16 in hex, 45 long, an envelope; no page found")
ALUMINA = dict(od=3.18, id=1.6, l=500.0, src="single-bore alumina 3.2 OD x 1.6, one 500 length (design review item 6)")
TIP = dict(d=0.25, l=4.0, src="tungsten wire 0.25 mm, 4 exposed past the alumina (design review item 6)")
PIN = dict(d=2.0, l=12.0, src="bare tin-plated 0.5 mm2 ferrule (BOM.csv) crimped on the tungsten and the coax centre conductor: envelope")
COAX = dict(od=2.8, max_l=1000.0, src="RG-174 (BOM.csv): 2.8 OD, 1 m")
BELLOWS = dict(od=25.0, bore=16.0, l=300.0, bend_r=40.0,
               src="KF16 stainless bellows, 300 long (design review item 2): 25 OD and 40 bend radius are an envelope")
KF_BLANK = dict(t=4.0, src="KF16 blank flange (glow-paschen BOM): 4 thick is an envelope")
VENT_VALVE = dict(d=20.0, l=40.0, stem_d=10.0, stem_l=18.0, knob_d=20.0, knob_t=10.0, socket=10.0,
                  src="1/4 NPT female brass needle valve (glow-paschen BOM vent valve): envelope")
VENT_FILTER = dict(d=15.0, l=20.0, src="1/4 NPT sintered bronze breather (glow-paschen BOM): envelope")
STANDOFF_NYLON = dict(af=8.0, h=50.0, src="M4 x 50 nylon hex standoff, 8 AF: lifts the live ballast plate")
PROBE_BOARD = dict(l=120.0, w=80.0, comp_h=20.0, jack_d=12.0, jack_out=10.0, jack_y=40.0, jack_h=8.0,
                   src="pcb/probe-drv/constraints.json: 120 x 80, BNC jack on the left edge; heights an envelope")
