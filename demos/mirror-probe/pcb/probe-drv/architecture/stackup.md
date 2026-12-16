# probe-drv stackup

## Chosen stackup: JLC04161H-1080B

4 layers, 1.6 mm, 1 oz outer / 0.5 oz inner, the same as glow-ctl (same fab, same impedance
tables). L1 signals + parts, L2 (In1.Cu) GND plane, L3 (In2.Cu) +3V3 / +5V / +24V pours, L4 signals.
The HV area (PROBE net, 10 mm creepage) has no inner-layer copper under it except the PROBE trace's own
path: the planes are cut back 10 mm from every PROBE pad and track (keepout in constraints.json).
USB D+/D− 90 Ω differential over the L2 plane.
