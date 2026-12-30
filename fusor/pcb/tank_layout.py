#!/usr/bin/env python3
"""In-oil layout check for the fusor HV tank.

Places the in-oil items as boxes, splits each one into slices with their own
voltage range, and checks every slice against the tank walls, the oil surface
and every other item's slices. Prints the smallest tank that holds the layout
and exits 1 on any violation.

Rules (HV-DESIGN.md section 8):
- gap through oil >= |dV| / 1.5 kV/mm between any two points that are not wired together;
- to a tank wall or floor (0 V): >= |V| / 1.5 kV/mm, and never under 10 mm;
- oil cover over any slice: >= 50 mm if |V| > 30 kV, else >= 25 mm;
- head space from oil surface to lid: >= 25 mm (expansion, see boards.md);
- creepage along a support (G10 standoff) from any slice to the floor: >= 1 mm per kV
  of the slice's worst voltage, so an HV item sits at least that high above the floor.

Coordinates: mm, tank inside corner at the origin, x along the length
(transformer end at x = 0), y across, z up from the floor. Voltages in kV,
signed (the output is negative), at light load (59.8 kV, the worst case).
"""
import itertools
import sys

E = 1.5            # kV/mm design stress in oil
VP = 10.1          # kV, secondary peak at light load (sim light_load)
VOUT = -6 * VP     # -60.6 kV, CW output at light load
WALL_MIN = 10.0
COVER_HI, COVER_LO, HEAD = 50.0, 25.0, 25.0
CREEP = 1.0        # mm per kV along a support surface to earth
TANK = (650, 290, 250)   # inside size of the tank as built (fusor/cad/boards.md)

# Item sizes (mm). Board outlines come from the board folders' reports.
T1 = (65, 115, 160)           # UU93 on its side: core 30 + windings on G10 tubes
CW = (170, 150, 100)          # 2 columns x 3 UHV-6A (60 dia x 26) at 50 mm pitch, 80 mm apart, bleeders on top
BAL = (280, 130, 45)          # hv-ballast: 2 boards of 130 x 280 (pcb/hv-ballast), stacked 30 mm apart, 280 along x
MET = (320, 12, 40)           # hv-metering on edge: 320 long (pcb/hv-metering), 40 tall, 12 thick with parts
TERM = (40, 40, 40)           # cathode node: cable end, dump contact, divider top

x0 = 13                 # T1 winding (+-10 kV) needs only 10 mm to the wall
t1 = ((x0, 60, 20), T1)
cw_x = x0 + T1[0] + 20
cw = ((cw_x, 45, 65), CW)
bal_x = cw_x + CW[0] + 15
bal = ((bal_x, 60, 65), BAL)
term_x = bal_x + BAL[0] + 5
term = ((term_x, 95, 70), TERM)
met_x = term_x + TERM[0] - MET[0]                 # divider top under the cathode node
met = ((met_x, 45 + CW[1] + 42, 65), MET)


def slices(name, box, axis, vstart, vend, n, vswing=0.0):
    """Split box along axis into n slices, voltage linear from vstart to vend,
    each slice also swinging by +-vswing (AC on the CW input column)."""
    (o, s) = box
    out = []
    for i in range(n):
        lo = list(o)
        sz = list(s)
        sz[axis] = s[axis] / n
        lo[axis] = o[axis] + i * sz[axis]
        va = vstart + (vend - vstart) * i / n
        vb = vstart + (vend - vstart) * (i + 1) / n
        out.append((name, tuple(lo), tuple(sz), min(va, vb) - vswing, max(va, vb) + vswing))
    return out


S = []
S += slices("T1", t1, 0, 0, 0, 1, vswing=VP)                 # winding swings +-Vp, core at 0
# CW stage k (x slice k of the column pair): the AC column node sits at
# -(2k+1)Vp +- Vp and the DC column node at -2(k+1)Vp; stage 0 also holds the
# input node at +-Vp. Ranges are widened by one Vp to stay conservative.
CW_STAGES = [(-2 * VP, VP), (-4 * VP, -VP), (VOUT, -3 * VP)]
for k, (lo, hi) in enumerate(CW_STAGES):
    name, o, sz, _, _ = slices("CW", cw, 0, 0, 0, 3)[k]
    S.append((name, o, sz, lo, hi))
S += slices("BAL", bal, 0, VOUT, VOUT, 1)
S += slices("TERM", term, 0, VOUT, VOUT, 1)
S += slices("MET", met, 0, 0, VOUT * 1.0, 10)                # 0 V at the shunt end, HV at the top

# Items wired to each other (no gap rule between them).
JOINED = {("T1", "CW"), ("CW", "BAL"), ("BAL", "TERM"), ("TERM", "MET")}


def gap(a, b):
    d2 = 0.0
    for k in range(3):
        lo1, hi1 = a[1][k], a[1][k] + a[2][k]
        lo2, hi2 = b[1][k], b[1][k] + b[2][k]
        d = max(lo2 - hi1, lo1 - hi2, 0.0)
        d2 += d * d
    return d2 ** 0.5


def main():
    bad = []
    L = max(s[1][0] + s[2][0] + max(abs(s[3]), abs(s[4])) / E for s in S)
    W = max(s[1][1] + s[2][1] + max(abs(s[3]), abs(s[4])) / E for s in S)
    oil = max(s[1][2] + s[2][2] + (COVER_HI if max(abs(s[3]), abs(s[4])) > 30 else COVER_LO) for s in S)
    L, W = max(L, max(s[1][0] + s[2][0] for s in S) + WALL_MIN), max(W, max(s[1][1] + s[2][1] for s in S) + WALL_MIN)
    H = oil + HEAD
    if H > TANK[2] or L > TANK[0] or W > TANK[1]:
        bad.append(f"layout needs {L:.0f} x {W:.0f} x {H:.0f} mm, tank is {TANK}")
    for s in S:
        v = max(abs(s[3]), abs(s[4]))
        need = max(v / E, WALL_MIN)
        for k, name in ((0, "x0 wall"), (1, "y0 wall"), (2, "floor")):
            if s[1][k] < need - 1e-6:
                bad.append(f"{s[0]} slice at {s[1]} is {s[1][k]:.0f} mm from {name}, needs {need:.0f}")
        for k, name in ((0, "far x wall"), (1, "far y wall")):
            far = TANK[k] - (s[1][k] + s[2][k])
            if far < need - 1e-6:
                bad.append(f"{s[0]} slice at {s[1]} is {far:.0f} mm from {name}, needs {need:.0f}")
        if v > 30 and s[1][2] < v * CREEP - 1e-6:
            bad.append(f"{s[0]} slice at {s[1]} sits {s[1][2]:.0f} mm above the floor, creepage needs {v * CREEP:.0f}")
    for a, b in itertools.combinations(S, 2):
        if a[0] == b[0] or (a[0], b[0]) in JOINED or (b[0], a[0]) in JOINED:
            continue
        dv = max(a[4] - b[3], b[4] - a[3])
        need = dv / E
        g = gap(a, b)
        if g < need - 1e-6:
            bad.append(f"{a[0]}@{a[1]} to {b[0]}@{b[1]}: gap {g:.0f} mm, dV {dv:.1f} kV needs {need:.0f}")
    print("item  origin(x,y,z)       size(x,y,z)")
    for name, (o, s) in (("T1", t1), ("CW", cw), ("BAL", bal), ("TERM", term), ("MET", met)):
        print(f"{name:5} {str(o):19} {s}")
    print(f"minimum tank inside: L {L:.0f} x W {W:.0f} x H {H:.0f} mm, oil depth {oil:.0f} mm, "
          f"oil {L * W * oil / 1e6:.1f} L")
    for b in bad:
        print("FAIL", b)
    print("PASS" if not bad else f"{len(bad)} violation(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
