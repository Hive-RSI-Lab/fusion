"""The schematic of the match board, drawn by schem_draw.py: what the RF line measures, and the two tuning motors."""
from math import log10


def ends(s, points):
    """A name at the right-hand end of each point's own stub."""
    for q in points:
        s.label(q, "right")


def low_pass(s, a, r, c, at=4):
    """1k and 100 nF from point a, the filtered name on the right."""
    r = s.put(r, a.right(at), "right")
    s.wire(a, r.start)
    c = s.put(c, r.end.right(3), "down")
    s.wire(r.end, c.start)
    s.wire(c.start, c.start.right(2))
    s.label(c.start.right(2), "right")
    return c


def driver(p, k, u, c, r, j, addr):
    """One stepper driver. c and r are the first capacitor and resistor of the axis."""
    C, R = lambda n: f"C{c + n}", lambda n: f"R{r + n}"
    s = p.section(f"drv{k}", f"{7 + 2 * k}  Motor driver {k}", f"Turns the motor of tuning capacitor {k}. Bus address {addr}.")
    u = s.ic(u, (0, 0), left="15 - - - - - - 8 - - - - - - 16 19 2 14 11 - - 17 - - - - - 9 12",
             right="28 22 - - 6 - - 5 - - 4 - - - 24 21 26 1 - 23 27", bottom="3 18 29 7 10 13 20 25", w=16)
    a = s.put(C(4), u["15"].left(4), "down")
    s.wire(a.start, u["15"])
    s.power(a.start)
    b = s.bank(u["8"].left(10), [C(2), C(3)])
    s.wire(b[0].start, b[1].start)
    s.wire(b[1].start, u["8"])
    s.wire(b[0].start, b[0].start.left(1))
    s.label(b[0].start.left(1), "left")
    for n in "16 19 2 14 11".split():
        s.label(u[n], "left")
    v = u["17"].left(14)
    d = s.put(R(2), v.up(1), "up", pin="2")
    s.power(d.end)
    e = s.put(R(3), v.down(1), "down")
    s.wire(d.start, v)
    s.wire(v, e.start)
    s.wire(v, u["17"])
    s.name(v.right(1))
    s.put(C(7), u["17"].left(4), "down")
    x = u["28"].right(9)
    b = s.bank(x, [C(0), C(1)])
    s.wire(u["28"], b[0].start)
    s.wire(b[0].start, b[1].start)
    s.wire(u["22"], u["22"].right(1), u["28"].right(1))
    s.power(b[1].start)
    q = s.put(C(6), u["6"].right(3), "up")
    s.wire(u["6"], q.start)
    s.wire(q.end, u["28"].right(3))
    q = s.put(C(5), u["5"].right(3), "down")
    s.wire(u["5"], q.start)
    s.wire(q.end, u["4"])
    m = s.ic(j, u["24"].right(16), left="1 2 3 4", w=7, says={"1": "coil A", "2": "coil A", "3": "coil B", "4": "coil B"})
    for a, b in zip("24 21 26 1".split(), "1234"):
        s.wire(u[a], m[b])
        s.name(u[a].right(5))
    for n, x, ref in (("23", 10, R(0)), ("27", 4, R(1))):
        q = s.put(ref, u[n].right(x), "down")
        s.wire(u[n], q.start)
    g = [u[n].down(1) for n in "3 18 29 7 10 13 20 25".split()]
    for n, q in zip("3 18 29 7 10 13 20 25".split(), g):
        s.wire(u[n], q)
    for a, b in zip(g, g[1:]):
        s.wire(a, b)
    s.power(g[0])
    if k == 1:
        s.note("Motor current: TVREF1 = 3.3 V x 5.1 / 15.1 = 1.11 V.\n"
               "1.11 / 2.5 x 0.325 V / (0.11 + 0.02) ohm / 1.41 = 0.79 A rms.\n"
               "0.02 ohm is the chip's own path to the sense resistor.")
    else:
        s.note("The same circuit as driver 1, with pin 9 at 3.3 V instead of ground.\nBoth drivers share the one-wire setup line TMC_UART.")


def stop(p, k, j, c, r, q, u, pot):
    """Switches, hardware stop and position pot of one axis."""
    C, R = lambda n: f"C{c + n}", lambda n: f"R{r + n}"
    s = p.section(f"stop{k}", f"{8 + 2 * k}  Switches and stop {k}",
                  "The end switch stops the motor by itself, without the controller.")
    j = s.ic(j, (0, 0), right="1 2 - - - - - - - - 3 4", w=7,
             says={"1": "Home", "2": "GND", "3": "End", "4": "GND"})
    for n, a, b, d in (("1", 0, 1, 0), ("3", 2, 3, 1)):
        m = j[n].right(8)
        s.wire(j[n], m)
        s.name(j[n].right(0.5))
        x = s.put(R(a), m, "up", pin="2")
        s.power(x.end)
        x = s.put(R(b), m.right(3), "right")
        s.wire(m, x.start)
        z = s.put(C(d), x.end.right(3), "down")
        s.wire(x.end, z.start)
        if n == "1":
            s.wire(z.start, z.start.right(2))
            s.label(z.start.right(2), "right")
    t = z.start.right(3)
    s.wire(z.start, t)
    s.wire(t, t.up(2))
    s.label(t.up(2), "right")
    x = s.put(R(4), t.right(3), "right")
    s.wire(t, x.start)
    n = x.end.right(6)
    s.wire(x.end, n)
    t = s.put(q, n.down(3), "down", pin="D")
    s.wire(n, t["D"])
    g = t["G"].left(3)
    s.wire(t["G"], g)
    s.put(R(5), g, "down")
    s.wire(g, g.left(2))
    s.label(g.left(2), "left")
    v = s.ic(u, n.right(17), left="2 - - - - - - 1", right="- - - 4", top="5", bottom="3", w=7)
    s.wire(n, v["2"])
    s.name(n.right(1))
    e = v["1"].left(5)
    s.wire(e, v["1"])
    x = s.put(R(6), e, "up", pin="2")
    s.power(x.end)
    s.wire(e, e.left(1))
    s.label(e.left(1), "left")
    z = s.put(C(2), v["5"].up(1).right(7), "down")
    s.wire(v["5"], v["5"].up(1), z.start)
    s.power(z.start)
    s.label(v["4"], "right")
    b = s.ic(pot, (0, 19), right="1 2 3", w=7, says={"1": "3.3 V", "2": "wiper", "3": "GND"})
    s.wire(b["2"], b["2"].right(8))
    s.name(b["2"].right(2))
    x = s.put(R(7), b["2"].right(8), "right")
    z = s.put(C(3), x.end.right(3), "down")
    s.wire(x.end, z.start)
    s.wire(z.start, z.start.right(2))
    s.label(z.start.right(2), "right")
    if k == 1:
        s.note(f"{u} turns the driver off (ENN1 high) when EN1_N is high or the end switch is open.\n"
               "The end switch is normally closed, so a broken wire stops the motor too. Home is normally open.\n"
               "OVR1 high lets the controller drive back off the end switch. R33 keeps the motor off until the controller starts.")
    else:
        s.note("The same circuit as for motor 1.")


def draw(p):
    p.title("Match board",
            "Measures the RF line at 13.56 MHz and turns two motor-driven capacitors until the plasma coil looks like 50 ohm.")

    s = p.section("rf", "1  RF line and pickups", "The full RF power runs from J4 to J5. Two small samples are taken from it.")
    j = s.ic("J4", (0, 0), right="1", bottom="2", w=7, says={"1": "RF in"})
    t = s.ic("T1", (42, 0), left="1", right="2", bottom="4 - - 3", w=9, h=4)
    o = s.ic("J5", (84, 0), left="1", bottom="2", w=7, says={"1": "RF out"})
    tap = j["1"].right(7)
    s.wire(j["1"], tap)
    s.wire(tap, t["1"])
    s.name(tap.right(8))
    s.wire(t["2"], o["1"])
    s.name(t["2"].right(8))
    c = s.chain(tap.down(1), ["C7", "C8", "R10"], "down", gap=2)
    s.wire(tap, c[0].start)
    s.name(c[0].end.down(1).right(0))
    v = c[1].end.down(1)

    def divide(v, ref, foot, cap, x):
        a = s.put(ref, v.right(x), "right")
        s.wire(v, a.start)
        b = s.put(foot, a.end.right(3), "down")
        s.wire(a.end, b.start)
        d = s.put(cap, b.start.right(6), "right")
        s.wire(b.start, d.start)
        s.name(b.start.right(1))
        s.label(d.end, "right")

    divide(v, "R11", "R12", "C9", 6)
    s.name(v.right(1))
    i = t["3"].to_y(v)
    s.wire(t["3"], i)
    b = s.bank(i.right(5), ["R13", "R14"])
    s.wire(i, b[0].start)
    s.wire(b[0].start, b[1].start)
    s.name(i.right(1))
    divide(b[1].start, "R15", "R16", "C10", 4)
    s.text((13, -4.5), "HIGH RF VOLTAGE: up to 374 V peak at 700 W into a 2:1 mismatch, 447 V peak into an open at 500 W.", bold=True)
    s.note("Voltage: C7 and C8 in series are 1 pF, 11.7k at 13.56 MHz. Into about 20 ohm, then 51 / 231: 0.38 mV for each volt on the line.\n"
           "Current: T1 is 1:20 into R13 and R14, 5 ohm together, so 0.25 V per amp. Then 51 / 671: 19 mV per amp.\n"
           "At 50 ohm both samples are the same size. V_CV carries half the line voltage, up to 187 V peak at 2:1.\n"
           "Copper gaps on the board: 2.5 mm around the RF line, 1.25 mm around V_CV. The coil side, at kilovolts, is not on this board.")

    s = p.section("det", "2  Gain and phase detector", "U2 compares the two samples: how big, and how far apart in time.")
    u = s.ic("U2", (0, 0), left="2 6 - - 3 - - - 5 - - - 14 - - - 8", right="13 12 - - - - - 9 10 - - - - - 11", top="4", bottom="1 7", w=12)
    for n in ("2", "6"):
        s.label(u[n], "left")
    top = u["4"].up(2)
    s.wire(u["4"], top)
    rail = u["3"].left(14)
    last = None
    for n, ref in zip("3 5 14 8".split(), ("C3", "C4", "C5", "C6")):
        c = s.put(ref, u[n].left(7), "left")
        s.wire(u[n], c.start)
        s.name(u[n].left(5.5))
        q = c.end.to_x(rail)
        s.wire(c.end, q)
        s.wire(q, last if last else q.to_y(top))
        last = q
    s.wire(rail.to_y(top), top)
    s.name(top.left(8))
    b = s.bank(top.right(8), ["C2", "C1"])
    s.wire(top, b[0].start)
    s.wire(b[0].start, b[1].start)
    f = s.put("FB1", b[1].start.right(4), "right", pin="2")
    s.wire(b[1].start, f.start)
    s.wire(f.end, f.end.right(3))
    s.power(f.end.right(3))
    for (a, b), r, c in ((("13", "12"), "R1", "C11"), (("9", "10"), "R2", "C12"), (("11", None), "R3", "C13")):
        low_pass(s, u[a], r, c, 9)
        if b:
            s.wire(u[b], u[b].right(1), u[a].right(1))
        s.name(u[a].right(2))
    zs = [5 * 1.05 ** n for n in range(80)]
    s.plot([(zs, [0.9 + 0.6 * log10(z / 50) for z in zs], "VMAG")], x="Size of the load, ohm", y="V",
           points=[(50, 0.9, "")], side="right")
    s.note("VMAG = 0.9 V + 30 mV per dB:\n0.9 V at 50 ohm, the marked point.\nVPHS changes 10 mV per degree.\n"
           "C7 makes the voltage sample\nlead by 90 degrees, so a pure\nresistance reads 90 degrees: 0.9 V.", side="right")

    s = p.section("in", "3  24 V in and motor bus", "One cable brings 24 V and the bus. J2 passes it on to the next board.")
    a = s.ic("J1", (0, 0), right="1 2 3 4", w=6, says={"1": "24 V", "2": "bus A", "3": "bus B", "4": "GND"})
    b = s.ic("J2", (0, 9), right="1 2 3 4", w=6, says={"1": "24 V", "2": "bus A", "3": "bus B", "4": "GND"})
    for n in "23":
        s.label(a[n], "right")
    ends(s, [b[n] for n in "123"])
    f = s.put("F1", a["1"].right(10), "right")
    s.wire(a["1"], f.start)
    s.name(a["1"].right(2))
    d = s.put("D1", f.end.right(7), "right", pin="A")
    s.wire(f.end, d.start)
    s.name(f.end.right(1))
    k = s.bank(d.end.right(4), ["D2", "C14", "C15"])
    s.wire(d.end, k[0].start)
    s.wire(k[0].start, k[1].start)
    s.wire(k[1].start, k[2].start)
    s.power(k[1].start)
    e = s.put("D4", k[2].start.right(7), "down", pin="K")
    s.wire(k[2].start, e.start)
    s.label(e.end.down(1), "right")
    s.wire(e.end, e.end.down(1))
    s.note("F1 is a 3 A fuse that resets itself. D1 blocks a reversed cable, D2 clips surges.\n"
           "D4 lets a USB cable alone run the controller, so it can be programmed on a desk.\nThe rail is then near 4.6 V and the motors don't run.")

    s = p.section("buck", "4  3.3 V supply", "Makes 3.3 V from the 24 V rail.")
    u = s.ic("U5", (0, 0), left="5 4", right="1 - - 6 - - - - - 3", bottom="2", w=8)
    k = s.bank(u["5"].left(11), ["C16", "C17"])
    s.wire(k[0].start, k[1].start)
    s.wire(k[1].start, u["5"])
    s.wire(u["4"], u["4"].left(1), u["5"].left(1))
    s.power(k[0].start)
    c = s.put("C18", u["1"].right(4), "down")
    s.wire(u["1"], c.start)
    s.name(u["1"].right(0.5))
    s.wire(u["6"], c.end)
    d = s.put("D3", c.end.right(4), "down", pin="K")
    s.wire(c.end, d.start)
    s.name(u["6"].right(0.5))
    l = s.put("L1", d.start.right(3), "right")
    s.wire(d.start, l.start)
    r = s.chain(l.end.right(3).down(2), ["R20", "R21"], "down", gap=2)
    s.wire(l.end, l.end.right(3))
    s.wire(l.end.right(3), r[0].start)
    s.wire(r[0].end.down(1), u["3"])
    s.name(u["3"].right(0.5))
    k = s.bank(l.end.right(10), ["C19", "C20"])
    s.wire(l.end.right(3), k[0].start)
    s.wire(k[0].start, k[1].start)
    s.power(k[1].start)
    s.note("0.765 V x (1 + 33.2k / 10k) = 3.3 V")

    s = p.section("usb", "5  USB", "For programming, and to run the controller without 24 V.")
    j = s.ic("J3", (0, 0), right="A4B9 B4A9 - A6 B6 A7 B7 - A8 B8 - A5 - B5", bottom="A1B12 B1A12 1 2 3 4", w=13)
    s.wire(j["A4B9"], j["A4B9"].right(1), j["B4A9"].right(1), j["B4A9"])
    k = s.put("C21", j["A4B9"].right(6), "down")
    s.wire(j["A4B9"].right(1), k.start)
    s.wire(k.start, k.start.right(2))
    s.label(k.start.right(2), "right")
    for a, b in (("A6", "B6"), ("A7", "B7")):
        s.wire(j[a], j[a].right(1), j[b].right(1), j[b])
        s.label(j[a].right(1), "right")
    for n, r, x in (("A5", "R4", 10), ("B5", "R5", 4)):
        q = s.put(r, j[n].right(x), "down")
        s.wire(j[n], q.start)
        s.name(j[n].right(0.5))
    v = s.ic("U3", (34, 2), left="1 3", right="6 4", top="5", bottom="2", w=8)
    for n in "13":
        s.label(v[n], "left")
    for n in "64":
        s.label(v[n], "right")
    s.note("U3 takes the static shocks of plugging in.\nR4 and R5 tell the charger to send 5 V.")

    s = p.section("cpu", "7  Controller", "Reads the detector and the pots, and steps the motors.")
    u = s.ic("U1", (0, 0), left="2 - - - - - 3 27 - 13 14 - 39 38 6 - 4 5 - 7 12 17 18 - 15 28 29 30 36 37",
             right="19 20 21 35 31 - 22 8 9 24 32 - 33 34 - - 10 11 23 - 25 - 26 - - 16", bottom="1 40 41", w=16)
    for n in "3 27 13 14 39 38 6 4 5 7 12 17 18".split():
        s.label(u[n], "left")
    for n in "19 20 21 35 31 22 8 9 24 32 10 11 23 25".split():
        s.label(u[n], "right")
    k = s.bank(u["2"].left(10), ["C22", "C23"])
    s.wire(k[0].start, k[1].start)
    s.wire(k[1].start, u["2"])
    s.power(k[0].start)
    r = s.put("R22", u["33"].right(6), "right")
    s.wire(u["33"], r.start)
    s.name(u["33"].right(0.5))
    s.wire(r.end, r.end.right(1), r.end.right(1).to_y(u["34"]), u["34"])
    s.wire(r.end.right(1), r.end.right(2))
    s.label(r.end.right(2), "right")
    for n, r, d, x in (("26", "R8", "D5", 22), ("16", "R9", "D6", 8)):
        r = s.put(r, u[n].right(9), "right")
        s.wire(u[n], r.start)
        s.name(u[n].right(0.5))
        d = s.put(d, r.end.right(x - 6 if n == "26" else 8), "down", pin="A")
        s.wire(r.end, d.start)
        s.name(r.end.right(0.5))
    for y, r, c, w in ((3, "R6", "C24", "SW1"), (19, "R7", None, "SW2")):
        r = s.put(r, (-42, y), "down", pin="1")
        s.power(r.start)
        m = r.end.down(1)
        s.wire(r.end, m)
        w = s.put(w, m.down(1), "down")
        s.wire(m, w.start)
        e = m.right(7)
        s.wire(m, e)
        if c:
            c = s.put(c, e, "down")
        s.wire(e, e.right(2))
        s.label(e.right(2), "right")
    s.note("D5 is a status light for the program. D6 lights when the line is matched.\n"
           "R22 joins the send pin and the listen pin onto the drivers' one-wire line.\nHold BOOT and tap RESET to load a program.")

    s = p.section("bus", "6  Motor bus", "RS-485: takes orders from the control box.")
    u = s.ic("U4", (0, 0), left="1 - - 2 3 - - - 4", right="6 - - - - - - - 7", top="8", bottom="5", w=8)
    r = s.put("R18", u["1"].left(3), "up", pin="2")
    s.wire(r.start, u["1"])
    s.power(r.end)
    s.wire(r.start, r.start.left(4))
    s.label(r.start.left(4), "left")
    s.wire(u["2"], u["2"].left(1), u["3"].left(1), u["3"])
    r = s.put("R17", u["2"].left(6), "down")
    s.wire(u["2"].left(1), r.start)
    s.wire(r.start, r.start.left(1))
    s.label(r.start.left(1), "left")
    s.label(u["4"], "left")
    c = s.put("C25", u["8"].up(3).right(8), "down")
    s.wire(u["8"], u["8"].up(3), c.start)
    s.power(c.start)
    d = s.ic("D7", u["6"].right(20), left="1 - - - - - - - 2", bottom="3", w=6)
    s.wire(u["6"], d["1"])
    s.wire(u["7"], d["2"])
    r = s.chain(u["6"].right(9), ["R19", "JP1"], "down", gap=2)
    s.name(r[0].end.down(1))
    s.name(u["6"].right(13))
    s.name(u["7"].right(13))
    s.note("Bridge JP1 only on the last board of the cable.\nR17 keeps this board silent until the program starts.")

    driver(p, 1, "U6", 26, 23, "J6", 0)
    driver(p, 2, "U8", 38, 35, "J9", 1)
    stop(p, 1, "J7", 34, 27, "Q1", "U7", "J8")
    stop(p, 2, "J10", 46, 39, "Q2", "U9", "J11")

    s = p.section("pad", "8  Padder relay", "Switches an extra capacitor into the matching network.")
    r = s.put("R47", (0, 0), "right", pin="1")
    s.label(r.start, "left")
    g = r.end.right(7)
    s.wire(r.end, g)
    s.name(r.end.right(0.5))
    s.put("R48", g, "down")
    q = s.put("Q3", g.right(4), "down", pin="G")
    s.wire(g, q["G"])
    l = q["D"].up(2)
    s.wire(q["D"], l)
    j = s.ic("J12", (30, l.up(3).y), left="1 - - 2", w=6, says={"1": "24 V", "2": "switched"})
    d = s.put("D8", l.right(5), "up", pin="A")
    s.wire(l, d.start)
    s.wire(d.start, j["2"])
    s.name(j["2"].left(6))
    s.wire(d.end, j["1"])
    s.power(d.end)
    s.note("D8 catches the coil's kick when Q3 turns off.")

    s = p.section("holes", "Mounting holes", "All four join ground.")
    for n in range(4):
        s.power(s.mark(f"H{n + 1}", (n * 6, 0)).start)

    a = p.about("How it works")
    a.flow([("RF line", "J4 to J5, 700 W"), ("Two pickups", "voltage and current"), ("Detector U2", "size and phase of the load"),
            ("Controller U1", "decides which way to turn"), ("Drivers U6, U8", "two stepper motors"), ("Tuning capacitors", "until the load is 50 ohm")])
    p.rows(["rf", "det", "in", "buck"], [("usb", "bus"), "cpu", ("pad", "holes", "flags")], ["drv1", "stop1", "drv2", "stop2"])
