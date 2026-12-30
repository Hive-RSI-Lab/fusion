"""Hand placement and hand routing of the neutron board's HV section.

Run with KiCad's python (pcbnew):
    <kicad>/bin/python3.11 kicad/gen/layout.py

Idempotent: it redraws the outline and slots, deletes every track and zone,
places and locks every part (HV parts, the CSA front end, the connectors,
the holes and the LV clusters), draws the HV copper as locked 0.5 mm F.Cu
tracks and the CSA input copper (CPL, CSA_IN, the J3 ground star) as locked
tracks. The other LV nets are left to route_auto (HV classes excluded).

Coordinates are local mm from the board's top-left corner.
Board 180 x 100 mm.  HV in the top band (y < 49), LV below.
"""
import subprocess
import sys
import pcbnew

PCB = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "kicad/neutron.kicad_pcb"
OX, OY = 24.48, 49.905          # file offset of the top-left corner
W, H = 180.0, 100.0
HV_W = 0.5

if "--clean" in sys.argv:
    # clean slate in a process of its own: removing items upsets the swig
    # type table for the rest of that process
    b = pcbnew.LoadBoard(PCB)
    # collect everything first: after one Remove() the swig types go stale
    kill = (list(b.GetTracks()) + list(b.Zones())
            + [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts])
    for it in kill:
        b.Remove(it)
    pcbnew.SaveBoard(PCB, b)
    sys.exit(0)
subprocess.run([sys.executable, __file__, PCB, "--clean"], check=True)
b = pcbnew.LoadBoard(PCB)
FP = {f.GetReference(): f for f in b.GetFootprints()}
# pad lists taken up front: later f.Pads() calls lose their swig type
PADS = {r: list(f.Pads()) for r, f in FP.items()}


def V(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


def loc(v):
    return (round(pcbnew.ToMM(v.x) - OX, 4), round(pcbnew.ToMM(v.y) - OY, 4))


def rect(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(V(x1, y1))
    s.SetEnd(V(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    b.Add(s)


rect(0, 0, W, H)
# creepage slots under the HV-to-LV bridging caps (2 mm wide, centred
# between the pads); C29, C30 and C39 have leads formed to 12 mm and C31, C53
# are 15 mm film parts (formed_caps.py), so the 10 mm rule holds unwaived
SLOTS = [(30, 37.75, 42, 39.75),     # C53  GMF / GND
         (54, 38.5, 66, 40.5),       # C39  GM_ANODE / GMP
         (137, 38.5, 158, 40.5),     # C29 + C30  HVF1, HVF2 / GND
         (167, 38.5, 177, 40.5)]     # C31  ANODE / CPL
for s in SLOTS:
    rect(*s)


# ---- placement -------------------------------------------------------------
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def place(ref, x, y, net=None, d=None, rot=0):
    f = FP[ref]
    if f.IsFlipped():
        f.Flip(f.GetPosition(), False)
    f.SetPosition(V(x, y))
    if net is None:
        f.SetOrientationDegrees(rot)
    else:
        want = DIRS[d]
        for r in (0, 90, 180, 270):
            f.SetOrientationDegrees(r)
            p = [q for q in PADS[ref] if q.GetNetname() == "/" + net][0]
            px, py = loc(p.GetPosition())
            dx, dy = px - x, py - y
            if (want[0] and dx * want[0] > 0.3 and abs(dy) < 0.3) or \
               (want[1] and dy * want[1] > 0.3 and abs(dx) < 0.3):
                break
        else:
            raise SystemExit(f"{ref}: no rotation puts {net} {d}")
    f.SetLocked(True)


def P(ref, num):
    for q in PADS[ref]:
        if q.GetNumber() == str(num):
            return loc(q.GetPosition())
    raise KeyError(ref + "." + str(num))


def T(net, *pts, w=HV_W):
    """Polyline on F.Cu; a point is (x, y) or 'REF.pad'."""
    n = b.FindNet("/" + net)
    if n is None:
        raise SystemExit("no net " + net)
    xy = [P(*p.split(".")) if isinstance(p, str) else p for p in pts]
    for a, c in zip(xy, xy[1:]):
        if a == c:
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a))
        t.SetEnd(V(*c))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(n)
        t.SetLocked(True)
        b.Add(t)


# holes, connectors
for r, (x, y) in {"H1": (4, 4), "H2": (176, 4), "H3": (4, 96), "H4": (176, 96)}.items():
    place(r, x, y)
place("J1", 40, 95)
place("J2", 172, 20)          # ANODE  -> panel SHV bulkhead (flying lead)
place("J4", 60, 22)           # GM_ANODE -> GM tube anode lead
place("J3", 165, 62)          # GND for the SHV shield
place("J5", 50, 62)           # GND for the GM tube cathode

# ---- GM section ------------------------------------------------------------
place("C51", 14, 6, "SW2", "left")
place("D19", 17, 12, "GA1", "up")
place("D20", 23, 12, "GA1", "up")
place("C52", 20, 18, "VB2", "left")
place("R63", 30, 18, "GMRAW", "left")
GD = ["GMRAW", "GD1", "GD2", "GD3", "GD4"]
for i, r in enumerate(["R58", "R59", "R60", "R61", "R72"]):
    place(r, 24, 24 + 5 * i, GD[i], "up")
place("C53", 35, 38.75, "GMF", "up")
for i, r in enumerate(["R64", "R65", "R66", "R67"]):
    place(r, 41 + 4.9 * i, 30, ["GMF", "GR1", "GR2", "GR3"][i], "left")
place("C39", 60, 39.5, "GM_ANODE", "up")
# boost-2 divider kept low so FB2 is > 10 mm from GD1
place("R51", 20.6, 36, "VB2", "up")
place("R52", 20.6, 41, "OV2A", "up")
place("D18", 13.6, 40, "VB2", "up")
place("C50", 17, 41, "VB2", "up")
place("L2", 8, 47, "SW2", "right")
place("Q2", 19, 50, "SW2", "left")

# ---- neutron CW ladder ------------------------------------------------------
A = ["SW1", "CWA1", "CWA2", "CWA3", "CWA4", "CWA5"]
B = ["VB1", "CWB1", "CWB2", "CWB3", "CWB4", "HVRAW"]
for k, ref in enumerate(["C15", "C17", "C19", "C21", "C23"]):
    place(ref, 78 + 12 * k, 6, A[k], "left")
for k, ref in enumerate(["C16", "C18", "C20", "C22", "C24"]):
    place(ref, 84 + 12 * k, 18, B[k], "left")
for k in range(5):
    place(f"D{5 + 2 * k}", 81 + 12 * k, 12, A[k + 1], "up")
    place(f"D{6 + 2 * k}", 87 + 12 * k, 12, A[k + 1], "up")

# divider (16 x 75M): R11..R19 along y = 26 (HV right), R20 down x = 89,
# R21/R22 along y = 33.6, R68..R71 down x = 101.5 to TAP1
DV = ["HVRAW"] + [f"DV{i}" for i in range(1, 16)] + ["TAP1"]
for i in range(9):
    place(f"R{11 + i}", 135.5 - 5.5 * i, 26, DV[i], "right")
place("R20", 89, 30, "DV9", "up")
place("R21", 92.8, 33.6, "DV10", "left")
place("R22", 98.6, 33.6, "DV11", "left")
for i, r in enumerate(["R68", "R69", "R70", "R71"]):
    place(r, 101.5, 37.5 + 5.1 * i, DV[12 + i], "up")

# independent bleeder (5 x 20M 2512): HVRAW -> BL1..BL4 -> GND
place("R73", 133.91, 33, "HVRAW", "right")
place("R74", 125.71, 33, "BL1", "right")
place("R75", 117.51, 33, "BL2", "right")
place("R76", 114.44, 39.2, "BL3", "up")
place("R77", 114.44, 47.4, "BL4", "up")

# filter
place("R28", 142, 23.5, "HVRAW", "up")
place("R29", 148, 30, "HVF1", "left")
place("R30", 158, 30, "HVF2", "left")
place("R31", 166.2, 26, "HVL", "left")
place("C29", 142, 39.5, "HVF1", "up")
place("C30", 153, 39.5, "HVF2", "up")
place("C31", 172, 39.5, "ANODE", "up")

# neutron boost
place("L1", 70, 47, "SW1", "right")
place("Q1", 81, 51.5, "SW1", "left")
place("D4", 76, 40, "VB1", "up")
place("C14", 81, 41, "VB1", "up")
for i, r in enumerate(["R3", "R4", "R5"]):
    place(r, 84.5, 35 + 5 * i, ["VB1", "OV1A", "OV1B"][i], "up")

# ---- CSA front end, right under C31 / next to J3 ------------------------------
place("R32", 172, 52.8, "CPL", "up")          # 2.2k MELF 0207, pulse rated
place("D21", 167.8, 52.5, "CPL", "up")        # GDT arc clamp, CPL -> J3 ground
place("U5", 171.4, 61, rot=180)               # TLC2272A: CSA (A) + shaper (B)
place("D15", 176.55, 52, "CSA_IN", "left")    # BAV199 clamp
place("C33", 175.4, 57, "CSA_IN", "up")       # 10p C0G feedback
place("R33", 177.8, 57, "CSA_IN", "up")       # 100M feedback

# U10 (GM error amp) right at the GM divider foot
place("U10", 29.5, 47.6, rot=0)


# ---- LV clusters ---------------------------------------------------------------
def bbox(ref):
    f = FP[ref]
    if hasattr(f, "BuildCourtyardCaches"):
        f.BuildCourtyardCaches()
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    x1, y1 = loc(bb.GetOrigin())
    x2, y2 = loc(bb.GetEnd())
    return x1, y1, x2, y2


def grid(x0, x1, y0, items, gap=1.2):
    """Row-pack parts left to right from (x0, y0), wrapping at x1."""
    x, y, rowh = x0, y0, 0.0
    for it in items:
        ref, rot = (it, 0) if isinstance(it, str) else it
        f = FP[ref]
        if f.IsFlipped():
            f.Flip(f.GetPosition(), False)
        f.SetOrientationDegrees(rot)
        f.SetPosition(V(50, 50))
        bx1, by1, bx2, by2 = bbox(ref)
        w, h = bx2 - bx1, by2 - by1
        if x + w > x1 and x > x0:
            x, y, rowh = x0, y + rowh + gap, 0.0
        f.SetPosition(V(50 + x - bx1, 50 + y - by1))
        f.SetLocked(True)
        x += w + gap
        rowh = max(rowh, h)
    return y + rowh


# CSA shaper, VMID and +12A filter under U5
print("grid(166, 179.4 end", grid(166, 179.4, 66, ["C34", "R34", "C35", "R35", "C32", "C37",
                      "R36", "R37", "C36", "R1", "C7"]))
# discriminator (U6) and the one-shots (U7, U8), > 8 mm from the CSA nets
print("grid(130, 157 end", grid(130, 157, 62, ["U6", ("RV2", 0), "R38", "R39", "R40", "R78", "R41", "R42",
                    "U7", "C40", "R46", "C41", "R47",
                    "U8", "C42", "R48", "C43", "R49", "R45"]))
# neutron error amp U4 at the divider foot (TAP1)
print("grid(104, 124 end", grid(104, 124, 57, ["U4", "R23", ("RV1", 90), "C26", "R24", "C25",
                    "R26", "R27", "C28"]))
# neutron boost controller U3 beside Q1
yb = grid(88, 100, 49, ["U3", "R9", "R10", "R7", "R8", "C13"])
print("U3 rows end", yb, "C rows end", grid(76, 100, max(59, yb + 1.2), ["R6", "C12", "D3", "C10", "C11", "R2", "C8"]))
# GM error amp parts around U10
print("E end", grid(33, 55, 50, ["R62", "C27", ("RV3", 90), "R25", "D17", "R79", "R80",
                  "C55", "C54"]))
# GM pulse clamp at C39's low pin
print("F end", grid(57, 66, 49, ["D16", "R43", "R44", "C38"]))
# GM boost controller U9 beside Q2
print("grid(2, 27 end", grid(2, 27, 55, ["R54", "R55", "C49",
                 "R53", "C48", "C46", "C47", "R50"]))
# U9 right at Q2's gate pin (review C1): OUT2 -> R56 -> GATE2 in ~7 mm,
# R57 gate-source pulldown beside the pins, VCC caps under U9
place("U9", 28.6, 54.0, rot=0)
place("R56", 24.9, 52.3, rot=90)
place("R57", 24.9, 48.9, rot=90)
place("C44", 27.8, 59.6, rot=0)
place("C45", 29.2, 62.0, rot=0)
# power entry beside J1
print("grid(50, 100, 88 end", grid(50, 100, 88, ["D1", "D2", "C1", "C2", "C3", "C9", "U1", "C4", "C5",
                   "U2", "C6"]))

missing = [r for r, f in FP.items() if not f.IsLocked()]
if missing:
    raise SystemExit("unplaced: " + " ".join(sorted(missing)))

# ---- HV copper ---------------------------------------------------------------


def top(ref):
    return min((q for q in PADS[ref]), key=lambda q: loc(q.GetPosition())[1]).GetNumber()


def bot(ref):
    return max((q for q in PADS[ref]), key=lambda q: loc(q.GetPosition())[1]).GetNumber()


def lft(ref):
    return min((q for q in PADS[ref]), key=lambda q: loc(q.GetPosition())[0]).GetNumber()


def rgt(ref):
    return max((q for q in PADS[ref]), key=lambda q: loc(q.GetPosition())[0]).GetNumber()


def R(ref, side):
    return f"{ref}." + {"t": top, "b": bot, "l": lft, "r": rgt}[side](ref)


def XY(ref, side):
    return P(*R(ref, side).split("."))


T("GA1", R("C51", "r"), (23, 6), R("D20", "t"))
T("GA1", (17, 6), R("D19", "t"))
T("GMRAW", R("D20", "b"), (23, 18), R("C52", "r"))
T("GMRAW", (23, 18), (24, 18), R("R58", "t"))
T("GMRAW", (24, 18), R("R63", "l"))
for a, c, net in [("R58", "R59", "GD1"), ("R59", "R60", "GD2"), ("R60", "R61", "GD3"),
                  ("R61", "R72", "GD4")]:
    T(net, R(a, "b"), R(c, "t"))
T("GMF", R("R63", "r"), (35, 18), R("C53", "t"))
T("GMF", (35, 30), R("R64", "l"))
for a, c, net in [("R64", "R65", "GR1"), ("R65", "R66", "GR2"), ("R66", "R67", "GR3")]:
    T(net, R(a, "r"), R(c, "l"))
T("GM_ANODE", R("R67", "r"), (60, 30), R("C39", "t"))
T("GM_ANODE", (60, 30), "J4.1")
T("VB2", R("D19", "b"), (17, 18), R("C52", "l"))
T("VB2", (17, 18), R("C50", "t"))
T("VB2", (17, XY("R51", "t")[1]), R("R51", "t"))
T("VB2", (17, XY("D18", "t")[1]), R("D18", "t"))
T("OV2A", R("R51", "b"), R("R52", "t"))
sw2x = XY("L2", "r")[0]
T("SW2", R("C51", "l"), (sw2x, 6), R("L2", "r"))
T("SW2", R("L2", "r"), (sw2x, 50), "Q2.4")
T("SW2", R("D18", "b"), (sw2x, XY("D18", "b")[1]))

# neutron ladder: A strips on y = 6, B strips on y = 18
caps_a = ["C15", "C17", "C19", "C21", "C23"]
caps_b = ["C16", "C18", "C20", "C22", "C24"]
for k in range(5):                      # CWA(k+1): C(a_k).r -> C(a_k+1).l
    net = A[k + 1]
    d1, d2 = f"D{5 + 2 * k}", f"D{6 + 2 * k}"
    end = R(caps_a[k + 1], "l") if k < 4 else (P(d2, 1)[0], 6)
    T(net, R(caps_a[k], "r"), end)
    T(net, (81 + 12 * k, 6), R(d1, "t"))
    T(net, (87 + 12 * k, 6), R(d2, "t"))
for k in range(5):                      # CWB(k+1) / HVRAW: C(b_k).r -> C(b_k+1).l
    net = B[k + 1]
    d1 = f"D{6 + 2 * k}"
    if k < 4:
        T(net, R(caps_b[k], "r"), R(caps_b[k + 1], "l"))
        T(net, R(f"D{7 + 2 * k}", "b"), (93 + 12 * k, 18))
    T(net, R(d1, "b"), (87 + 12 * k, 18))
# HVRAW: C24.r -> R28 top, tap down to R11 and on down to the bleeder R73
T("HVRAW", R("C24", "r"), (142, 18), R("R28", "t"))
hx = XY("R11", "r")[0]
T("HVRAW", (hx, 18), R("R11", "r"), (hx, XY("R73", "r")[1]), R("R73", "r"))
# VB1
T("VB1", R("D5", "b"), (81, 18), R("C16", "l"))
T("VB1", (81, 18), R("C14", "t"))
T("VB1", (81, XY("R3", "t")[1]), R("R3", "t"))
T("VB1", (81, XY("D4", "t")[1]), R("D4", "t"))
T("OV1A", R("R3", "b"), R("R4", "t"))
T("OV1B", R("R4", "b"), R("R5", "t"))
# SW1
sw1x = XY("L1", "r")[0]
T("SW1", R("C15", "l"), (sw1x, 6), R("L1", "r"))
T("SW1", R("L1", "r"), (sw1x, XY("Q1", "l")[1]), "Q1.4")
T("SW1", R("D4", "b"), (sw1x, XY("D4", "b")[1]))
# divider
for i in range(8):
    T(DV[i + 1], R(f"R{12 + i}", "r"), R(f"R{11 + i}", "l"))
T("DV9", R("R19", "l"), (89, 26), R("R20", "t"))
T("DV10", R("R20", "b"), (89, 33.6), R("R21", "l"))
T("DV11", R("R21", "r"), R("R22", "l"))
T("DV12", R("R22", "r"), (101.5, 33.6), R("R68", "t"))
for a, c, net in [("R68", "R69", "DV13"), ("R69", "R70", "DV14"), ("R70", "R71", "DV15")]:
    T(net, R(a, "b"), R(c, "t"))
# bleeder
T("BL1", R("R73", "l"), R("R74", "r"))
T("BL2", R("R74", "l"), R("R75", "r"))
T("BL3", R("R75", "l"), (XY("R76", "t")[0], XY("R75", "l")[1]), R("R76", "t"))
T("BL4", R("R76", "b"), R("R77", "t"))
# filter
T("HVF1", R("R28", "b"), R("C29", "t"))
T("HVF1", (142, 30), R("R29", "l"))
T("HVF2", R("R29", "r"), R("R30", "l"))
T("HVF2", (153, 30), R("C30", "t"))
T("HVL", R("R30", "r"), (XY("R31", "l")[0], XY("R30", "r")[1]), R("R31", "l"))
T("ANODE", R("R31", "r"), (172, 26), R("C31", "t"))
T("ANODE", (172, 26), "J2.1")
# LV stubs off the bridging caps' low pins
for ref, net, y in [("C53", "GND", 47.5), ("C39", "GMP", 47.5), ("C29", "GND", 48),
                    ("C30", "GND", 48)]:
    x, y0 = XY(ref, "b")
    T(net, (x, y0), (x, y))

# ---- CSA input copper: CPL and CSA_IN kept short, J3 ground star -------------
LV_W = 0.3
cx, cy = XY("C31", "b")
r32t, r32b = XY("R32", "t"), XY("R32", "b")
d21t, d21b = XY("D21", "t"), XY("D21", "b")
T("CPL", (cx, cy), r32t, w=LV_W)
T("CPL", (cx, cy + 1.6), (d21t[0], cy + 1.6), d21t, w=LV_W)
u = {n: P("U5", n) for n in range(1, 9)}
T("CSA_IN", r32b, u[2], w=LV_W)
c33t, r33t = XY("C33", "t"), XY("R33", "t")
d15 = P("D15", 3)
T("CSA_IN", r32b, (c33t[0], r32b[1]), c33t, w=LV_W)
T("CSA_IN", (c33t[0], r32b[1]), (r33t[0], r32b[1]), r33t, w=LV_W)
T("CSA_IN", d15, (d15[0], r32b[1]), w=LV_W)
c33b, r33b = XY("C33", "b"), XY("R33", "b")
yo = u[1][1] + 0.1
T("CSA_OUT", u[1], (u[1][0], yo), (c33b[0], yo), c33b, w=LV_W)
T("CSA_OUT", (c33b[0], yo), (r33b[0], yo), r33b, w=LV_W)
# VMID: U5 pin 3 to pin 5 between the pin rows
T("VMID", u[3], (u[3][0], 61), (u[5][0], 61), u[5], w=LV_W)
# GDT and U5 ground both land on J3 (SHV shield): arc current never crosses
# the CSA ground
j3 = P("J3", 1)
T("GND", d21b, (j3[0], d21b[1]), "J3.1", w=0.8)
T("GND", (j3[0], u[4][1]), u[4], w=0.8)

pcbnew.SaveBoard(PCB, b)
print("layout: placed", sum(1 for f in b.GetFootprints() if f.IsLocked()), "locked parts,",
      len(b.GetTracks()), "tracks")
