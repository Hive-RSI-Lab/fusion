# C2: current-shielded fusor grid (magnetic insulation of the cathode against ions)

**Label: fails.** Q_eng = 6.8e-6 at the nominal point (pessimistic 5.1e-5, optimistic 1.1e-5). All of it is
the fusion-off floor: beam heat goes through a small ORC, and fusion supplies 4e-9 of the gross. Q_sci = 4.3e-9.
The grid is not what limits a gas-filled fusor. Even a grid that no ion ever strikes leaves Q_sci at or below
2 sigma_DD / sigma_cx x E_fus / E_ion. That is 7.6e-9 at 60 keV and 3e-7 at 1 MeV. Full insulation needs about
0.1 MA per wire. That is a coil drawing several MW, and the copper melts in under 1 ms.

Kind: multiplier on the garage fusor (fusor/BUILD.md). Fuel: D-D. Size: 0.2 m (nominal chamber diameter 2 Rc).

## Mechanism

The cathode grid of a gridded IEC is built from copper tubes, and each tube carries a large current. The
azimuthal field round each wire then turns incoming deuterons away before they reach the surface. This is
the ion counterpart of the Polywell MaGrid, which uses current-carrying coils to keep electrons off the
anode. If no ion strikes the grid, the pass limit N = 1/(1-T), about 20 at T = 0.95, is gone, and so is the
grid heating.

## Physics chain (numbers are the nominal point: 60 kV, 20 mA, 0.1 Pa D2, Rg = 2.5 cm, Rc = 10 cm, 8 wires of radius 2 mm)

1. **Insulation condition (exact).** Canonical momentum along the wire is conserved:
   p_z - e A_z = const, with A_z = -(mu0 I / 2 pi) ln(r). An ion that starts with no momentum along the wire
   at distance L cannot reach the radius a if e mu0 I ln(L/a) / (2 pi) >= p. This is a Hull-type cutoff
   written for ions. With p/e = 0.050 T m at 60 keV and L/a = 9.8, I_crit = 109.6 kA per wire.
   The pessimistic point gives 89.5 kA, the optimistic 138.4 kA. The 1/ln makes the value insensitive to the
   geometry: I_crit(L/a = 20) runs from 48 kA at 20 keV to 341 kA at 1 MeV.
2. **Coil power and melt.** The nominal point runs at half of I_crit, 54.8 kA, with B = 5.5 T at the wire
   surface. Each wire is a copper tube with a 0.5 mm wall and 0.246 mOhm resistance. Eight wires, times 1.5
   for the feeds, draw 8.85 MW. The copper adiabatic melt action of 8e16 A^2 s/m^2 is reached in 0.81 ms.
   At full insulation (optimistic point) the coil draws 53.9 MW and melts in 0.31 ms. No steady-state bench
   version exists. A pulsed version adds no fusion energy, because Q_sci is set per ion, not per second.
3. **Passes left.** Partial insulation raises the per-crossing transparency to
   T_eff = 1 - (1-T)(1 - f_I) [invented interpolation], which is 0.975 at f_I = 0.5. No field acts on a fast
   neutral, though. Charge exchange D+ + D2 -> D + D2+ has a mean free path of 1.91 m at 0.1 Pa, which leaves
   0.90 survival per pass. Passes rise from 5.34 (plain grid) to 6.96.
4. **Yield per ion.** Y = n_D2 x 2 sigma_DD(E/2) x path = 9.5e-11 fusions per ion. The thick-target ceiling
   (the ion slows to rest in the gas; this does not depend on density) is 7.1e-8. The tighter bound is the
   yield before the first charge exchange, Y_cx = 2 sigma_DD(E/2) / sigma_cx(E). That gives 1.25e-10 at
   60 keV, so Q_sci,cx = 7.6e-9. Lowering the pressure does not help, because the ratio has no density in
   it. The optimistic point goes down to 1e-3 Pa: it gets 1860 passes, but its Q_sci of 5.8e-8 sits on the
   same 150 keV bound (5.79e-8).
5. **Q_sci** = Y x E_fus / (E_ion + secondaries) = 4.3e-9 at the nominal point.
6. **Ledger.** Fusion 5.2e-6 W against a 1.2 kW beam and an 8.85 MW coil.

| point | V kV | I mA | p Pa | I_wire kA | coil kW | melt ms | passes | P_fus W | Q_sci | perfect-grid ceiling | Q_eng |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pessimistic | 40 | 10 | 1 | 8.9 | 235.9 | 30.2 | 1.27 | 1.9e-6 | 4.79e-9 | 1.33e-6 | 5.07e-5 |
| nominal | 60 | 20 | 0.1 | 54.8 | 8848 | 0.81 | 6.96 | 5.2e-6 | 4.32e-9 | 4.32e-6 | 6.84e-6 |
| optimistic | 150 | 50 | 1e-3 | 138.4 | 53 889 | 0.31 | 1860 | 4.3e-4 | 5.80e-8 | 2.44e-5 | 1.12e-5 |

The pessimistic point is a check against reality. It gives 3.3e6 fusions/s, about 1.6e6 n/s, at 40 kV and
10 mA. That matches what amateur fusors report at that power (fusor/BUILD.md targets 1e5 to 1e6 n/s).

Multiplier over the same fusor with the coil off: x1.06 (pessimistic), x1.98 (nominal), x111 (optimistic).
The large optimistic factor comes only from the low pressure. At that pressure the plain grid loses every
ion within 17 passes, while charge exchange alone would allow 1860.

## Ceiling scan (printed by model.py)

| E_ion keV | thick-target Y /ion | Q_sci max (thick target) | Q_sci before first cx | I_crit kA (L/a = 20) |
|---|---|---|---|---|
| 20 | 1.0e-9 | 1.83e-7 | 3.1e-10 | 48.2 |
| 40 | 1.90e-8 | 1.73e-6 | 2.45e-9 | 68.2 |
| 60 | 7.10e-8 | 4.32e-6 | 7.60e-9 | 83.5 |
| 100 | 2.73e-7 | 9.96e-6 | 2.34e-8 | 107.8 |
| 150 | 7.01e-7 | 1.71e-5 | 5.79e-8 | 132.1 |
| 300 | 2.99e-6 | 3.64e-5 | 2.73e-7 | 186.8 |
| 1000 | 2.28e-5 | 8.30e-5 | 3.08e-7 | 341.0 |

The thick-target column only applies if every fast neutral is ionised again and returned to the beam.
Nothing in the device does that. Both columns fall more than 1e4 short of Q_sci = 1.

## Inputs

| input | value | source | tag |
|---|---|---|---|
| D-D cross-section | Bosch-Hale S-factor | Bosch & Hale 1992, Nucl. Fusion 32, 611, Table IV | [measured] (fit to data) |
| D+ + D2 charge exchange | 6.5e-16 cm^2 at 10 keV/u, 2.5e-17 at 100 keV/u | Barnett 1990, ORNL-6086 (H+ + H2 recommended curve), read off the curve to +-30 % | [extrapolated] |
| D in D2 stopping | 1.0e-14 eV cm^2 per molecule above 50 keV/u, scaling as v below | Bethe formula (I = 19.2 eV) and Lindhard-Scharff velocity scaling; x0.7 to 1.3 across the points | [extrapolated] |
| insulation current | I_crit = 2 pi p / (e mu0 ln(L/a)) | canonical momentum conservation (exact for an infinite straight wire) | [measured] (law), geometry [invented] |
| partial transparency | T_eff = 1 - (1-T)(1 - f_I) | interpolation | [invented] |
| copper resistivity | 1.72e-8 ohm m | CRC Handbook | [measured] |
| copper melt action | 8e16 A^2 s/m^2 | fuse and exploding-wire practice (adiabatic copper melt integral 8 to 9e16) | [measured] |
| feed and bus factor | x1.5 on coil power | estimate | [invented] |
| secondary electrons per ion on the grid, gamma | 3 / 2 / 0 | Hagstrum-type yields for 40 to 150 keV D+ on W/Cu are 1 to 5 (e.g. Baragiola 1993, NIM B 78, 223) | [extrapolated] |
| HV supply efficiency | 0.85 | commercial switch-mode HV supplies | [extrapolated] |
| heat to electric | 0.03 / 0.05 / 0.08 | sub-kW ORC / Stirling at about 100 C source; Quoilin et al. 2013, Renew. Sust. Energy Rev. 22, 168 (small ORC 5 to 10 % at low source temperature) | [extrapolated] |
| turbo + rough pump | 0.8 kW | fusor/BUILD.md pump set (turbo about 0.1 kW, scroll or rotary vane 0.5 to 0.7 kW) | [measured] |
| chiller | 1.0 kW | small recirculating chiller for the grid feed (the coil itself would need far more) | [extrapolated] |
| controls, DAQ, diagnostics | 0.5 kW | bench PC, gauges, neutron counter | [extrapolated] |
| HV supply idle | 0.1 kW | supply standby | [extrapolated] |
| D2 gas handling | 0.05 kW | needle valve, controller | [extrapolated] |

## Ledger and the dominant load

Nominal: gross 6.05e-2 kW, all of it beam heat through the ORC. Recirculating power is 8852 kW, of which the
coil takes 8848 kW, the bench balance of plant 2.45 kW and the HV supply 1.4 kW. Q_eng = 6.8e-6. The coil
dominates at every point: 236 kW pessimistic, 53.9 MW optimistic. With the coil off (the plain fusor), recirculation is 3.9 kW
and Q_eng = 0.06 kW / 3.9 kW = 0.015. All of that is beam heat that the HV supply put in and the ORC takes
back out. Fusion supplies a 4e-9 share of the gross at
nominal (5e-9 pessimistic, 6e-8 optimistic).

## Sensitivity

No single assumption brings this close to the bar. Q_sci is 1e8 short at nominal and still more than 1e4
short at the best-case thick-target ceiling for 1 MeV ions.
- A superconducting wire would remove the coil load. Q_eng would then stop at the beam-heat floor of
  about 0.015, because Q_sci stays below 1e-4. Even that floor needs the cryocooler, which is not counted
  here.
- Lowering the gas pressure raises the pass count, not Q_sci, because the charge-exchange-limited yield has
  no density in it.
- A x2 error in the charge-exchange cross-section moves Q_sci by x2.

## Decisive uncertainty

Is there any way to keep a fast ion in a gas-target device past its first charge exchange? A magnetically
insulated grid removes the grid loss, but charge exchange is next in line and caps Q_sci at
2 sigma_DD / sigma_cx x E_fus / E_ion, at most about 3e-7. Getting past that needs a gas-free well, which
means a trapped, non-neutral or plasma device. That is where the other two C2 folders go.

## Cheapest experiment

Fit one fusor grid wire with a pulsed feed and drive 5 to 10 kA through it for 1 ms from a 1 to 2 kJ
capacitor bank. Use the existing garage fusor, about CAD 2 000 to 4 000 for the bank, switch and feedthrough.
Run at 40 kV, 1 Pa, and record the grid current and the neutron rate during the pulse. The prediction is a
grid ion current drop of about f_I (about 10 %) and a neutron rate change of 6 % or less. That would confirm
that the grid is not the limit and that charge exchange is.

## Physical laws

None are evaded. The insulation is ordinary canonical-momentum conservation. Its cost is the coil power,
which is in the ledger.
