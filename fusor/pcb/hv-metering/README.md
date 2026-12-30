# hv-metering

In-oil metering board at the bottom of the HV tank. It does two jobs:

- **HV divider.** 30 × 100 MΩ CRHV2512 (3 GΩ) runs from HV_IN (the cathode node, the ballast output; −60 kV at the worst case) to DIV_LO. R31 (100 kΩ) goes from DIV_LO to EARTH. DIV_LO feeds J_OUT pin 1 (MON_HV) through R34 (1 kΩ).
  - The hv-inverter TIA holds MON_HV at virtual ground. It reads the chain current: 20 µA at 60 kV through Rf 150 kΩ gives 3.0 V.
  - If the cable is unplugged, R31 holds MON_HV to about 2 V.
- **Beam-current shunt.** R32 ∥ R33 (2 × 200 Ω 1 W = 100 Ω) runs from COM (the CW stack's low end) to EARTH. COM feeds J_OUT pin 2 (MON_I) through R35 (1 kΩ). 30 mA gives 3 V.
- **Protection.** Each of the two signal nodes has a 90 V GDT to EARTH (GDT1 on DIV_LO, GDT2 on COM). After its 1 kΩ, each also has an SMBJ5.0CA TVS (D1 on MON_HV, D2 on MON_I).
- **J_OUT (J1, 4-pin 5.08 mm terminal block):**
  1. MON_HV
  2. MON_I
  3. EARTH
  4. SHIELD (tied to EARTH)

## Board

- Outline 320 × 40 mm, 2 layers, 1.6 mm FR4, 3 mm corner radius.
- Chain:
  - R1..R30 sit in one row at y = 8 mm, 9 mm pitch, from x = 15 to x = 276.
  - Each resistor is joined to the next by a short straight track.
  - The low-end block (R31-R35, GDT1/2, D1/2, J1) sits at x ≈ 240-318.
- Routed slot: 2 mm wide, 45 mm long (Edge.Cuts, x 240-285, y 14-16). It separates the chain's low end from the COM/shunt area.
- Holes, measured from the outline's top-left corner:
  - H1 HV_IN eyelet at (6, 8);
  - H2 COM eyelet at (267, 23);
  - H3 EARTH eyelet at (267, 34);
  - H1-H3 use the MountingHole_4.3mm_M4_Pad footprint (plated, for M4 ring lugs);
  - H4 at (311, 7.5) and H5 at (311, 24) are plain M4 mounting holes (NPTH).
  - J1 sits at (306, 34).
- No mounting hole at the HV end. The G10 standoff bolts through the HV_IN eyelet, so nothing else metal sits within 40 mm of HV_IN. That standoff is ≥ 60 mm from the eyelet to anything earthed (1 mm per kV of creepage, HV-DESIGN §8): the board's bottom edge sits 65 mm above the tank floor (`../tank_layout.py`).
- Height including parts:
  - About 16 mm at J1 (the block is 14 mm tall).
  - About 3 mm along the chain.
  - Add the M4 lug and nut stack at the eyelets.

## Measured on the layout (kicad/gen/hv_measure.py → reports/hv-creepage.json)

| Pair | ΔV | Through oil | Along the surface |
|---|---|---|---|
| HV_IN to LOW (COM/EARTH/signal copper) | 60 kV | — | 250.47 mm = 0.24 kV/mm |
| Adjacent chain nodes (one resistor's pads), worst | 2 kV | 4.86 mm = 0.41 kV/mm | 4.86 mm = 0.41 kV/mm |
| N27 to LOW | 6 kV | 13.22 mm | 32.01 mm |
| N28 to LOW | 4 kV | 9.20 mm | 23.15 mm |
| N29 to LOW | 2 kV | 4.86 mm | 4.86 mm |

- Limits (HV-DESIGN.md §8): ≤ 2 kV/mm across an oil gap, ≤ 1 kV/mm along a surface.
- Spec targets met:
  - ≥ 250 mm from HV_IN to the low end;
  - no copper within 40 mm of HV_IN except the chain.
- The nearest low-side copper to HV_IN is the COM eyelet H2.

## Sims (sim/, run by `pcb-flow sim_run --dir sim` → reports/sim.json, all PASS)

| Bench | What | Result | Bound |
|---|---|---|---|
| divider.cir | TIA output, HV_IN at −60 / −50 / 0 kV | 2.941 / 2.451 / 0.000 V | 2.90-3.05 / 2.42-2.55 / ±0.01 |
| unplugged.cir | MON_HV, cable off, R31 alone | −2.000 V at 60 kV, −1.667 V at 50 kV | −2.1 to −1.8 |
| arc.cir | cathode arc 0.53 A × 1 ms into the shunt | COM 48.9 V (GDT2 stays off), MON_I 7.71 V, D2 41 mA | COM < 72 V, MON_I ≤ 10 V |
| surge.cir | flashover past the ballast: 2 kA, 5 MHz damped sine, τ 200 ns, into COM | COM held at ±600 V by GDT2, MON_I +7.96 / −7.95 V | \|MON_I\| ≤ 10 V |
| surge_div.cir | HV_IN collapse −60 kV ringing to 0 (5 MHz, τ 200 ns), chain 0.2 pF per resistor plus 0.05 pF stray | DIV_LO +89 / −49 V, MON_HV +7.76 / −2.74 V | \|MON_HV\| ≤ 10 V |

Notes on the benches:

- GDT model:
  - A switch fires when |V| > 600 V, the worst-case impulse breakdown from the datasheet. It is not the 90 V DC sparkover.
  - It drops out below 10 V, at the current zero.
  - On resistance is 5 mΩ, with a 15 V arc and 1.5 pF.
- TVS model: two anti-series diodes with BV 6.7 V, so the clamp is about 7.7 V at tens of mA.
- Each bench sets `.options rshunt=1e16`. Without it, sim_run injects rshunt=1e9, and 1 GΩ on every chain node would load the 100 MΩ chain about 600-fold.
- Discrepancy vs the spec's 3.0 V figure: the TIA reads 2.941 V at 60 kV, 2 % low. About 40 mV sits on DIV_LO across the two 1 kΩ resistors (R34 and the controller's input 1 kΩ), so 0.4 µA leaks into R31. Calibrate it out.

## Flow and results

- Generator:
  - `kicad/gen/root.py` (schematic);
  - `kicad/gen/layout.py` (placement, straight chain tracks, slot, low-end routing).
- HV rules: `kicad/gen/hv_rules.py` reads `kicad/hv_nets.json` and merges the oil block into `kicad/hv-metering.kicad_dru`. It sets per-pair clearance and creepage from each node's voltage.
- Measurement: `kicad/gen/hv_dump.py` (KiCad python), then `kicad/gen/hv_measure.py` (shapely).
- Raw KiCad DRC: 0 violations, 0 unconnected, 0 schematic-parity issues.
- Gates (reports/):
  - ERC PASS
  - place PASS
  - drc_routed PASS (0)
  - verify PASS, 8 warnings (see below)
  - dfm PASS (0)
  - sim_due PASS
- Verify warnings, accepted:
  - 1 check_body_clash: J1's 3D body is 0.69 mm outside its courtyard.
  - 7 check_esd:
    - clamps 16-28 mm from J1;
    - no ground plane via;
    - R35 sits before D2;
    - one via on MON_I;
    - COM coupling.
  - The threat these parts handle is a surge from the board side, not ESD at J1. The spec puts the 1 kΩ before the TVS to limit its current.
- Fab package:
  - `fab/hv-metering_gerbers.zip`
  - `fab/BOM.csv`, `fab/CPL.csv`, `fab/BOM-full.csv`

## BOM (one board)

| Part | MPN | LCSC | Refs | Qty | Unit USD |
|---|---|---|---|---|---|
| 100 MΩ 1 % 3 kV 2512 | CRHV2512AF100MFKE5 | C2073729 | R1-R30 | 30 | 2.91 |
| 100 kΩ 1 % 1206 | KTR18EZPF1003 | C510124 | R31 | 1 | 0.0218 |
| 200 Ω 1 % 1 W 2512 | 25121WF2000T4E | C921014 | R32, R33 | 2 | 0.0427 |
| 1 kΩ 1 % 1 W 2512 | 25121WF1001T4E | C54315 | R34, R35 | 2 | 0.0353 |
| 90 V GDT | 2R090SD-8 | C48642401 | GDT1, GDT2 | 2 | 0.2974 |
| TVS 5 V bidirectional 600 W | SMBJ5.0CA | C113975 | D1, D2 | 2 | 0.0518 |
| 4-pin 5.08 mm terminal block | DB128V-5.08-4P-GN-S | C2915641 | J1 | 1 | 0.4124 |

The URL for each part is https://www.lcsc.com/product-detail/<LCSC>.html.

## Decided

- Decided: outline 320 × 40 mm (the spec said about 300 × 40). Thirty resistors at 9 mm pitch plus the low-end block need it to keep HV_IN to LOW ≥ 250 mm. Measured: 250.47 mm.
- Decided: H1 at x = 6 mm, with the chain from x = 15 mm. The pad edge is about 1.7 mm from the board edge.
- Decided: net names DIV_LO (chain bottom) and MON_HV (J_OUT pin 1, after R34).
- Decided: J_OUT pin 4 SHIELD tied to EARTH on this board. The shield is grounded at the tank end.
- Decided: no HV-end mounting holes. The G10 standoff goes through the HV_IN eyelet.
- Decided: hand-placed straight chain tracks rather than route_auto. MON_I runs on B.Cu through one via.
- Decided: oil spacing as per-pair DRC rules merged into the .kicad_dru. rules_gen voltages are IPC-2221 in air.
- Decided: in the sims, GDTs are modelled at their 600 V impulse breakdown, the worst case for the protected nodes.

## Unverified

- **SMBJ5.0CA leakage.** It is up to 800 µA at 5 V (datasheet maximum). Typical parts are far lower, but at 2-3 V the leakage through the 1 kΩ can shift MON_I. Unplugged, it can also pull MON_HV. Calibrate at 0 and 30 mA and at a known HV. If the drift matters, choose a lower-leakage TVS.
- **GDT impulse behaviour.** The simple switch model ignores the rise-time dependence of breakdown, glow-to-arc transition and arc energy in the 200 Ω resistors.
- **Shunt loop inductance and EARTH lead inductance** are not modelled. With ns current they add L·di/dt on COM before GDT2 fires.
- **CRHV2512 voltage coefficient and parasitic capacitance.** The chain's 0.2 pF per part is a guess.
- **Oil impregnation and coating.** No conformal coat is in the fab files.
- **J1's 3D body vs courtyard, and the wire-entry direction**, need checking against the cable route.
