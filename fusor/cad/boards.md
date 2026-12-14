# Fusor electronics: board outlines, holes and the in-oil layout

For mech (`cad/fusor_cad/`). Electrical source: `fusor/pcb/README.md` and
`fusor/pcb/HV-DESIGN.md`. All sizes in mm. Each board's KiCad file in
`fusor/pcb/<board>/kicad/` holds the exact outline; this file is the summary.

## 1. Boards

| Board | Lives in | Outline (L x W) | Holes | Height over board (max part) | Connectors / edges |
|---|---|---|---|---|---|
| controller | PETG box, air | BOARD_OUTLINES | | | |
| neutron | metal box at the tube, air | BOARD_OUTLINES | | | |
| hv-inverter | metal box beside the tank, air | BOARD_OUTLINES | | | |
| hv-metering | oil | BOARD_OUTLINES | | | |
| hv-ballast (qty 2, stacked) | oil | BOARD_OUTLINES | | | |
| cw-bleeder (qty 6, one across each UHV-6A) | oil | BOARD_OUTLINES | | | |

Rows marked BOARD_OUTLINES are filled from each board's DRC'd file when the
board is finished.

## 2. In-oil items: envelopes and HV ends

Voltages are at light load (worst case, -59.8 kV out; HV-DESIGN.md section 4).
The output is negative. "Clearance" is the gap needed through oil to the tank
wall or floor (grounded) at 1.5 kV/mm, never less than 10 mm.

| Item | Envelope (x by y by z) | Voltage | Clearance to wall / floor | Notes |
|---|---|---|---|---|
| T1, HV transformer | 65 x 115 x 160 tall | core at COM (0 V); secondary hot end swings +-10.1 kV | 10 (hot end), core may touch a grounded bracket | Wind the secondary with its COM end at the top. Primary leads (about 25 A at 43 V, 30 kHz) leave through the LV feedthrough (section 5). |
| CW stack | 170 x 150 x 100 on a G10 base | graded along x: stage 1 is -20..+10 kV, stage 2 -40..-10 kV, stage 3 -60..-30 kV | 14 at stage 1, 27 at stage 2, 40 at stage 3 | Two columns of 3 UHV-6A (60 dia x 26 long each) bolted terminal to terminal with 50 mm brass spacers, column centres 80 apart; diodes bridge the columns; bleeder boards on top. Input end (stage 1) faces T1. |
| hv-ballast | 130 x 110 x 60 (2 boards on 25 mm standoffs) | all at -50..-60 kV | 40 on every side, floor included | Input from CW stage 3, output to the cathode node. |
| Cathode node | 40 x 40 x 40 | -60 kV | 40 | The meeting point: ballast output, HV cable end, dump contact, divider top. |
| hv-metering | 300 x 12 x 40, on edge | linear: 0 V at the shunt end to -60 kV at the top end | 0..40, rising with the voltage | Top end at the cathode node, shunt (low) end toward T1. Ground lead to the tank star point. |

### Rules between items (not wired together)

Gap through oil >= the voltage difference / 1.5 kV/mm, taking each item's
worst-case range. `fusor/pcb/tank_layout.py` checks every pair and the walls
for the arrangement below; run it after any change (`python3 tank_layout.py`,
it prints PASS or each violation).

### Oil cover and head space

- Oil over any part above 30 kV: >= 50. Over the rest: >= 25.
- Head space from oil surface to lid: >= 25. Diala S4 ZX-I expands about 0.07 %/K,
  so about 0.8 L for 40 K on 30 L; 25 mm over a 500 x 290 surface is 3.6 L.
- Nothing at HV may sit in the head-space air: the oil does the insulating.

## 3. Suggested arrangement (passes `tank_layout.py`)

Origin at the inside corner of the tank floor; x along the length from the T1
end, y across, z up.

| Item | Origin (x, y, z) | Size (x, y, z) |
|---|---|---|
| T1 | 15, 60, 20 | 65, 115, 160 |
| CW stack | 100, 45, 45 | 170, 150, 100 |
| hv-ballast | 285, 60, 45 | 130, 110, 60 |
| Cathode node | 420, 95, 50 | 40, 40, 40 |
| hv-metering | 160, 237, 45 | 300, 12, 40 |

Smallest tank inside for this arrangement: **500 L x 290 W x 230 H**, oil
205 deep (about 30 L). The current tank (400 x 220 x 250) is too small; mech
owns the resize. Items sit on G10 or PTFE standoffs, never on bare metal
brackets except the T1 core.

```
 x ->   0        100                 285            420   500
 y=290 +--------------------------------------------------+
       |              [ hv-metering 0 V ......... -60 kV ]|
       |                                                  |
       | [T1]  [ CW stage1 | stage2 | stage3 ] [ballast] (K)|
       |  0V    -20..+10    -40..-10  -60..-30   -60   -60 |
 y=0   +--------------------------------------------------+
   LV feedthrough                          bushing over (K)
```

## 4. HV cable, bushing and cathode node

- The bushing goes in the lid straight above the cathode node (x about 440, y about 115).
- The HV cable runs through the bushing bore with its insulation unbroken and
  ends >= 40 below the oil surface on the cathode node. Cut the shield back
  about 60 from the end, in oil, and stress-cone it or leave the cut >= 40 below the surface.
- Requirement: the bushing's inner end must be submerged, or the cable must
  carry its full insulation through the air gap. The current bushing spigot ends
  about 22 below the lid, which is in the head space, so the cable insulation
  has to carry the voltage there.

## 5. Penetrations and safety parts

| Item | Where | Notes |
|---|---|---|
| LV primary feedthrough | tank wall at the T1 end, about z 150 | two studs, >= 30 A, low voltage (43 V, 30 kHz). Keep the leads twisted. |
| Metering / sense feedthrough | tank wall at the T1 end | 4 pins: HV_MON, I_MON, COM, oil-temperature switch loop. Low voltage. |
| Dump contact | over the cathode node | spring-closed earthing contact to the tank star point; when open, >= 40 gap in oil. Driven by a 24 V solenoid held open by the interlock loop, mounted on the lid above the oil, through an insulating push rod (PTFE or G10) >= 40 long in oil. Lever if the solenoid stroke is short. |
| Manual grounding hook | through the lid or a port | an earthed hook on an insulating stick, used every time the lid comes off. |
| Oil-temperature switch | tank wall, below the oil line | KSD301 60 degC normally closed, in series in the interlock loop. |
| Tank star point | one stud on the tank | COM of T1 core, metering shunt ground, dump contact, cable shield, mains PE. |
