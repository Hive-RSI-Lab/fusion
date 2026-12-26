"""The page of hv-metering.kicad_sch, drawn by pcb-flow's scripts/schem_draw.py."""
from math import exp, log

KV, R_G, C_NF = 60.0, 3.0, 0.9         # worst case, divider, output column: HV-DESIGN.md s.6 and s.7
ALONE = R_G * C_NF
BOTH = ALONE / 2                       # the bleeders put another 3 Gohm across the same column


def draw(p):
    p.title("High-voltage metering", "hv-metering.  Turns the cathode voltage and the beam current into two small signals. Works under oil, at the bottom of the tank.")

    s = p.section("div", "1  Voltage divider: 30 x 100 Mohm", "HIGH VOLTAGE: up to 60 kV (negative) at HV_IN. It falls by 2 kV across each resistor.")
    h = s.put("H1", (0, 0), "left", text="left")
    r1 = s.chain((5, 0), [f"R{i}" for i in range(1, 11)], "right", gap=4)
    s.wire(h.start, r1[0].start)
    t1 = r1[-1].end.right(3)
    r2 = s.chain(t1.down(7).left(3), [f"R{i}" for i in range(11, 21)], "left", gap=4)
    s.wire(r1[-1].end, t1, t1.down(7), r2[0].start)
    t2 = r2[-1].end.left(4)
    r3 = s.chain(t2.down(7).right(4), [f"R{i}" for i in range(21, 31)], "right", gap=4)
    s.wire(r2[-1].end, t2, t2.down(7), r3[0].start)
    lo = r3[-1].end.right(2)
    s.wire(r3[-1].end, lo)
    s.label(lo, "right")
    s.text(t1.down(3.5).right(1), "40 kV")
    s.text(t2.down(3.5).left(4), "20 kV")
    s.note("30 x 100 Mohm = 3 Gohm.  60 kV / 3 Gohm = 20 uA\n60 kV / 30 = 2 kV on each part (rated 3 kV).  2 kV x 20 uA = 40 mW (rated 1 W)", "Load on each resistor")

    v = p.section("hv", "3  Voltage signal, MON_HV", "Low voltage in normal use. DIV_LO sits near 0 V.")
    g = v.ic("GDT1", (3, 2.5), top=["1"], bottom=["2"], w=4, h=2, names=False)
    r = v.put("R31", (10, 0), "down", pin="1")
    q = v.put("R34", (14, 0), "right", pin="1")
    d = v.put("D1", (20, 0), "down", pin="1")
    v.wire(g[1], g[1].to_y(0), q.start)
    v.label(g[1].to_y(0), "left")
    v.wire(q.end, d.start)
    v.label(d.start, "right")
    y = 8
    for x in (g[2], r.end, d.end):
        v.wire(x, x.to_y(y))
    v.wire(g[2].to_y(y), d.end.to_y(y))
    v.label(d.end.to_y(y), "right")
    v.note("The hv-inverter board holds this wire at 0 V and measures the current.\n20 uA x 150 kohm = 3.0 V for 60 kV. The simulation gives 2.94 V, 2 % low,\nbecause R31 takes a little of the current.", "What it reads")
    v.note("R31 catches the current: 20 uA x 100 kohm = 2 V, not kilovolts.", "If the cable is unplugged")

    c = p.section("cur", "4  Beam current signal, MON_I", "Low voltage in normal use. COM is the low end of the high-voltage stack.")
    h2 = c.put("H2", (0, 0), "left", text="left")
    a = c.put("R32", (4, 0), "down", pin="1")
    b = c.put("R33", (9, 0), "down", pin="1")
    g2 = c.ic("GDT2", (15, 2.5), top=["1"], bottom=["2"], w=4, h=2, names=False)
    k = c.put("R35", (21, 0), "right", pin="1")
    d2 = c.put("D2", (27, 0), "down", pin="1")
    c.wire(h2.start, k.start)
    c.wire(k.end, d2.start)
    c.label(d2.start, "right")
    c.name(h2.start.right(1))
    c.wire(g2[1], g2[1].to_y(0))
    for x in (a.end, b.end, g2[2], d2.end):
        c.wire(x, x.to_y(8))
    c.wire(a.end.to_y(8), d2.end.to_y(8))
    c.label(d2.end.to_y(8), "right")
    c.note("R32 and R33 side by side = 100 ohm.  20 mA gives 2.0 V, 30 mA gives 3.0 V.", "What it reads")
    c.note("An arc sends 0.53 A through 100 ohm: 53 V. GDT2 stays off, because it fires at 90 V.\nA flashover past the ballast is far bigger. GDT2 fires, and R35 and D2 protect the output.", "In a fault")

    j = p.section("out", "5  Cable to hv-inverter, and earth")
    u = j.ic("J1", (12, 0), left=["1", "2", "3", "4"], w=8, says={"1": "HV signal", "2": "current", "3": "earth", "4": "shield"})
    h3 = j.put("H3", (0, 9), "left", text="left")
    j.label(h3.start, "right")
    for n in "1234":
        j.label(u[n], "left")
    j.mark("H4", (1, 13), text="right")
    j.mark("H5", (9, 13), text="right")
    j.note("H3 goes to the earth stud on the tank.\nPin 4 is the cable's shield, earthed at this end.\nH4 and H5 only hold the board.")

    t = p.section("drain", "2  How the charge drains", "The output column of the stack: 0.9 nF at up to 60 kV.")
    xs = [x / 4 for x in range(0, 81)]
    t.plot([(xs, [KV * exp(-x / BOTH) for x in xs], "with bleeders"), (xs, [KV * exp(-x / ALONE) for x in xs], "divider alone")], x="seconds after switch-off", y="kV")
    t.note(f"The dump contact earths the output through the ballast in about 90 us.", "Normal stop", side="right")
    t.note(f"The six bleeders add 3 Gohm across the column: 3 || 3 = 1.5 Gohm.\n1.5 Gohm x 0.9 nF = {BOTH:.2f} s.  Down to 50 V: x ln(1200) = {BOTH*log(1200):.0f} s\nWith every bleeder open, this divider alone:\n3 Gohm x 0.9 nF = {ALONE:.1f} s.  Down to 50 V: {ALONE*log(1200):.0f} s\nThe HV cable (about 0.2 nF) isn't counted.", "If the dump fails", side="right")
    t.note("Hook the feedthrough and the tank bushing to earth every time.\nA meter that reads 0 kV is no proof.", "Before you touch anything", side="right")
    p.rows(["div", "drain"], ["hv", "cur", "out"])
