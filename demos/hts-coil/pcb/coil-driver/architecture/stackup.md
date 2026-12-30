# coil-driver: stackup (P2)

## Chosen stackup: JLC04161H-1080B

4 layers, 1.6 mm, 1 oz outer / 0.5 oz inner, PP 1080 er 3.91, L1-L2
0.2444 mm. Layer use: F.Cu signals and parts, In1.Cu solid GND, In2.Cu power
(+3V3, +12V, +5V_A islands) plus GND fill, B.Cu signals. USB D+/D- as a
90 ohm pair on F.Cu over In1.Cu (stackup table: 0.3888 mm width, 0.2444 mm
gap).

## Why

- The uV coil-tap front end (0.33 mV comparator hysteresis at the taps,
  24-bit ADS1220s) shares the board with a 1.2 MHz boost and an ESP32 radio.
  A solid GND plane right under the top layer keeps return currents
  under their own traces and the boost's loop field off the analog inputs.
- One-point ground: board GND meets the power return only at J_VBAT cell-;
  a solid plane makes that single tie well defined.
- Board currents are small (max about 2 A at VBUS), so 1 oz outer is enough.

## Rejected stackups

- JLC2313_1.6 (2 layers): no solid reference under the front end next to
  the boost; split returns would couple boost ripple into the taps and shunt
  sense.
- 2 oz 4-layer variants: no trace carries over 3 A; extra cost and coarser
  fine-pitch etching for nothing.
- 6 layers: cost, not needed for the routing density (one module, about 20
  small ICs).
