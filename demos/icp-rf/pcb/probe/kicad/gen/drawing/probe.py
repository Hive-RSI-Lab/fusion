"""The schematic of the probe board, drawn by schem_draw.py: sweeps a probe tip in the plasma and reads its current."""


def end(s, q, side="right", by=0):
    """The supply symbol or the name of a net at a point, after a stub."""
    e = getattr(q, {"right": "right", "left": "left", "up": "up", "down": "down"}[side])(by)
    if by:
        s.wire(q, e)
    s.power(e) if e.net.power else s.label(e, side)


def across(s, pin, refs, by, side="right"):
    """Capacitors from a chip's pin to ground, on the wire that leaves it; the net's name on top of the first."""
    k = s.bank(getattr(pin, side)(by), refs)
    s.wire(k[0].start if side == "right" else k[-1].start, pin)
    end(s, k[0].start, "up", 0 if k[0].start.net.power else 1)
    end(s, k[-1].end, "down")
    return k


def relay(s, k, q, d, r, rg, x):
    """One range relay under the resistor it shorts. Returns the two ends of the resistor's line."""
    u = s.ic(k, (x, 0), left="3 - 6", right="2 - 7 - 4 5", top="1", bottom="8", w=10, h=8,
             says={"3": "common", "6": "common", "2": "closed at rest", "7": "closed at rest"})
    a, b = u["3"].left(2), u["2"].right(2)
    s.wire(u["6"], u["6"].left(2), a)
    s.wire(u["3"], a)
    s.wire(u["7"], u["7"].right(2), b)
    s.wire(u["2"], b)
    a2, b2 = a.up(9), b.up(9)
    s.wire(a, a2)
    s.wire(b, b2)
    p = s.put(r, a2.right((b2.x - a2.x - 3) // 2), "right", pin="1")
    s.wire(a2, p.start)
    s.wire(p.end, b2)
    m = u["8"].down(4)
    s.wire(u["8"], m)
    t = s.put(q, m.down(1), "down", pin="D")
    s.wire(m, t["D"])
    f = s.put(d, m.right(9), "up", pin="A")
    s.wire(m, f.start)
    s.name(m.right(1))
    end(s, f.end, "up")
    g = t["G"].left(4)
    s.wire(t["G"], g)
    h = s.put(rg, g, "down", pin="1")
    end(s, h.end, "down")
    end(s, g, "left", 1)
    return a2, b2


def regulator(s, u, y, i, o, a, b, enable=None):
    """A three-pin regulator with a capacitor on each side."""
    u = s.ic(u, (0, y), left=i if not enable else f"{i} - {enable}", right=o + (" - 4" if enable else ""), bottom="1" if u == "U11" else "2", w=9)
    across(s, u[i], [a], 5, "left")
    if enable:
        s.wire(u[enable], u[enable].left(1), u[i].left(1))
    across(s, u[o], [b], 5)


def draw(p):
    p.title("Langmuir probe drive", "Sweeps a probe tip from -41.7 V to +41.3 V in the plasma and reads the current it draws.")
    p.anodes(D6="2", D7="2")

    s = p.section("in", "1  24 V in and bus", "One cable brings 24 V and the bus. J3 passes it on to the next board.")
    says = {"1": "24 V", "2": "bus A", "3": "bus B", "4": "GND"}
    a = s.ic("J2", (0, 0), right="1 2 3 4", w=6, says=says)
    b = s.ic("J3", (0, 9), right="1 2 3 4", w=6, says=says)
    for q in [a["2"], a["3"], b["1"], b["2"], b["3"]]:
        s.label(q, "right")
    t = s.put("D10", a["1"].right(11), "down", pin="1")
    s.wire(a["1"], t.start)
    s.name(a["1"].right(2))
    d = s.put("D11", t.start.right(7), "right", pin="A")
    s.wire(t.start, d.start)
    c = s.put("C46", d.end.right(5), "down")
    s.wire(d.end, c.start)
    s.power(c.start)
    s.note("D11 blocks a reversed cable. D10 clips surges.")

    s = p.section("buck", "2  3.3 V supply", "Makes 3.3 V for the digital side from the 24 V rail.")
    u = s.ic("U15", (0, 0), left="5 4", right="1 - - 6 - - - - - 3", bottom="2", w=8)
    k = s.bank(u["5"].left(11), ["C48", "C49"])
    s.wire(k[1].start, u["5"])
    s.wire(u["4"], u["4"].left(1), u["5"].left(1))
    s.power(k[0].start)
    c = s.put("C50", u["1"].right(4), "down")
    s.wire(u["1"], c.start)
    s.name(u["1"].right(0.5))
    s.wire(u["6"], c.end)
    d = s.put("D13", c.end.right(4), "down", pin="K")
    s.wire(c.end, d.start)
    s.name(u["6"].right(0.5))
    l = s.put("L2", d.start.right(3), "right")
    s.wire(d.start, l.start)
    r = s.chain(l.end.right(3).down(2), ["R18", "R19"], "down", gap=2)
    s.wire(l.end, l.end.right(3))
    s.wire(l.end.right(3), r[0].start)
    s.wire(r[0].end.down(1), u["3"])
    s.name(u["3"].right(0.5))
    k = s.bank(l.end.right(10), ["C51", "C52"])
    s.wire(l.end.right(3), k[0].start)
    s.power(k[1].start)
    s.note("0.765 V x (1 + 33.2k / 10k) = 3.3 V")

    s = p.section("usb", "3  USB", "For programming only. The board runs from 24 V, not from USB.")
    j = s.ic("J5", (0, 0), right="A4B9 B4A9 - A6 B6 A7 B7 - A8 B8 - A5 - B5", bottom="A1B12 B1A12 1 2 3 4", w=13)
    s.wire(j["A4B9"], j["A4B9"].right(1), j["B4A9"].right(1), j["B4A9"])
    s.label(j["A4B9"].right(1), "right")
    for a, b in (("A6", "B6"), ("A7", "B7")):
        s.wire(j[a], j[a].right(1), j[b].right(1), j[b])
        s.label(j[a].right(1), "right")
    for n, r, x in (("A5", "R20", 10), ("B5", "R21", 4)):
        q = s.put(r, j[n].right(x), "down")
        s.wire(j[n], q.start)
        s.name(j[n].right(0.5))
    v = s.ic("U17", (34, 2), left="1 3", right="6 4", top="5", bottom="2", w=8)
    for n in "13":
        s.label(v[n], "left")
    for n in "64":
        s.label(v[n], "right")
    s.note("U17 takes the static shocks of plugging in.\nR20 and R21 tell the computer that a device is plugged in.")

    s = p.section("cpu", "4  Controller", "Sets each sweep point, reads the converter and picks the range.")
    u = s.ic("U16", (0, 0), left="2 - - - - - 3 27 - 13 14 - 17 18 19 - 12 15 16 21 22 23 24 25 26 28 29",
             right="4 5 6 - 7 8 9 - 10 11 - - 20 - - - 30 31 32 33 34 35 36 37 38 39", bottom="1 40 41", w=16)
    for n in "3 27 13 14 17 18 19".split():
        s.label(u[n], "left")
    for n in "4 5 6 7 8 9 10 11".split():
        s.label(u[n], "right")
    k = s.bank(u["2"].left(10), ["C53", "C54"])
    s.wire(k[1].start, u["2"])
    s.power(k[0].start)
    r = s.put("R24", u["20"].right(6), "right", pin="1")
    s.wire(u["20"], r.start)
    s.name(u["20"].right(0.5))
    d = s.put("D14", r.end.right(6), "down", pin="A")
    s.wire(r.end, d.start)
    s.name(r.end.right(0.5))
    for y, r, c, w in ((3, "R22", "C55", "SW1"), (19, "R23", None, "SW2")):
        r = s.put(r, (-42, y), "down", pin="1")
        s.power(r.start)
        m = r.end.down(1)
        s.wire(r.end, m)
        w = s.put(w, m.down(1), "down")
        s.wire(m, w.start)
        e = m.right(7)
        s.wire(m, e)
        if c:
            s.put(c, e, "down")
        s.wire(e, e.right(2))
        s.label(e.right(2), "right")
    s.note("Hold BOOT and tap RESET to load a program. D14 is a status light for the program.")

    s = p.section("bus", "5  RS-485 bus", "Takes orders from the control box and sends readings back.")
    u = s.ic("U14", (0, 0), left="1 - - 2 3 - - - 4", right="6 - - - - - - - 7", top="8", bottom="5", w=8)
    s.label(u["1"], "left")
    s.label(u["4"], "left")
    s.wire(u["2"], u["2"].left(1), u["3"].left(1), u["3"])
    r = s.put("R17", u["2"].left(6), "down")
    s.wire(u["2"].left(1), r.start)
    s.wire(r.start, r.start.left(1))
    s.label(r.start.left(1), "left")
    c = s.put("C47", u["8"].up(3).right(8), "down")
    s.wire(u["8"], u["8"].up(3), c.start)
    s.power(c.start)
    d = s.ic("D12", u["6"].right(20), left="1 - - - - - - - 2", bottom="3", w=6)
    s.wire(u["6"], d["1"])
    s.wire(u["7"], d["2"])
    j = s.ic("J4", (u["6"].right(39).x, u["6"].y - 1), left="1 - - 2", w=8, says={"1": "bus A", "2": "to R16"})
    s.label(j["1"], "left")
    r = s.put("R16", j["2"].left(6), "down", pin="1")
    s.wire(j["2"], r.start)
    s.name(j["2"].left(5.5))
    end(s, r.end, "down")
    s.name(u["6"].right(13))
    s.name(u["7"].right(13))
    s.note("Bridge J4 only on the last board of the cable.\nR17 keeps this board silent until the program starts.")

    s = p.section("iso", "6  Isolation barrier", "Carries the control signals across. The left side is GND, the right side is AGND, the chamber.")
    for y, n, a, b in ((0, "U8", "C42", "C43"), (19, "U9", "C44", "C45")):
        u = s.ic(n, (0, y), left="1 7 - - - 3 4 5 - 6", right="16 10 - - - 14 13 12 - 11", bottom="2 8 - - 9 15", w=14)
        s.wire(u["7"], u["7"].left(1), u["1"].left(1))
        s.wire(u["10"], u["10"].right(1), u["16"].right(1))
        across(s, u["1"], [a], 11, "left")
        across(s, u["16"], [b], 11)
        for q in "3456":
            s.label(u[q], "left")
        for q in ("14", "13", "12", "11"):
            s.label(u[q], "right")
        s.wire(u["9"], u["9"].down(1), u["15"].down(1), u["15"])
        end(s, u["9"].down(1), "down", 1)
    s.note("U8, U9 and the two supply modules PS1 and PS2 are the only parts that cross the barrier.\n"
           "The board keeps at least 2.0 mm through air and 2.5 mm along the surface between the sides,\n"
           "for a 1.5 kV pulse. The names that end in _I are on the chamber side.")

    s = p.section("hv", "7  +48 V and -48 V", "Two isolated 24 V modules stacked. About 96 V between the outer rails.")
    ends_ = []
    for n, y, c, caps in (("PS1", 0, "C24", ("C26", "C27")), ("PS2", 17, "C25", ("C28", "C29"))):
        u = s.ic(n, (0, y), left="2 - - - - 3 - 5", right="6 - - - - 7 - - - - 8", bottom="1", w=13)
        across(s, u["2"], [c], 6, "left")
        x = u["6"].right(6)
        for a, b, c in (("6", "7", caps[0]), ("7", "8", caps[1])):
            k = s.put(c, u[a].to_x(x).down(1), "down")
            s.wire(u[a], u[a].to_x(x), k.start)
            s.wire(k.end, u[b].to_x(x))
            s.wire(u[b], u[b].to_x(x))
        for a in "678":
            e = u[a].to_x(x)
            if (n, a) not in (("PS1", "8"), ("PS2", "6")):
                end(s, e, "right", 5)
            ends_.append(e)
    s.wire(ends_[2], ends_[3])
    m = ends_[2].down(2)
    end(s, m, "right", 5)
    s.note("The board has +48 V and -48 V against AGND, 96 V from rail to rail.\n"
           "In a simulated +/-100 V surge on the tip the rails reach +/-52.5 V.\nThe middle taps give +24 V and -24 V for the small supplies.", title="Above 60 V")

    s = p.section("lv", "8  Quiet supplies", "Small regulators for the measuring parts, all on the chamber side.")
    regulator(s, "U10", 0, "3", "1", "C34", "C35")
    regulator(s, "U11", 13, "2", "3", "C36", "C37")
    regulator(s, "U12", 26, "3", "1", "C38", "C39")
    regulator(s, "U13", 39, "1", "5", "C40", "C41", "3")
    s.note("+24VA and -24VA come from section 7. A3V3 is the 3.3 V of the chamber side.")

    s = p.section("dac", "9  Sweep voltage", "A 16-bit converter sets each point of the sweep, 0 to 2.5 V.")
    r = s.ic("U3", (0, 0), left="2 - 1 3", right="6 - - - - 5 - 7 8", bottom="4", w=10)
    across(s, r["2"], ["C4"], 6, "left")
    c = s.put("C9", r["5"].right(4), "down", pin="1")
    s.wire(r["5"], c.start)
    s.name(r["5"].right(0.5))
    end(s, c.end, "down")
    c = s.put("C10", r["6"].right(12), "down", pin="1")
    s.wire(r["6"], c.start)
    end(s, c.end, "down")
    u = s.ic("U2", c.start.right(21), pin="2", left="2 - - 6 7 5", right="4 3", top="1", bottom="8", w=9)
    s.wire(c.start, u["2"])
    s.name(c.start.right(4))
    for n in "675":
        s.label(u[n], "left")
    s.wire(u["3"], u["3"].right(1), u["4"].right(1), u["4"])
    s.label(u["4"].right(1), "right")
    k = s.bank(u["1"].up(4).right(9), ["C1", "C2"])
    s.wire(u["1"], u["1"].up(4), k[0].start)
    end(s, k[0].start, "up", 1)
    end(s, k[1].end, "right", 1)
    s.note("One step is 2.5 V / 65536 = 38 uV here, and 1.27 mV at the tip.")

    s = p.section("amp", "10  Sweep amplifier", "Turns 0 to 2.5 V into +41.3 to -41.7 V at the output VO.")
    u = s.ic("U1", (0, 0), left="2 - - - 3", right="6 - - 5 8", top="7", bottom="1 - - - 4 9", w=11)
    end(s, u["1"], "down", 1)
    s.wire(u["4"], u["4"].down(1), u["9"].down(1), u["9"])
    end(s, u["4"].down(1), "down", 1)
    n = u["2"].left(4)
    r = s.put("R1", n.left(2), "left", pin="2")
    s.wire(n, r.start)
    s.wire(u["2"], n)
    s.name(u["2"].left(3.5))
    end(s, r.end, "left", 2)
    f = s.put("R5", (4, n.up(9).y), "right", pin="1")
    c = s.put("C5", (4, n.up(13).y), "right", pin="1")
    s.wire(n, n.up(9), f.start)
    s.wire(n.up(9), n.up(13), c.start)
    o = u["6"].right(3)
    s.wire(u["6"], o)
    s.wire(f.end, f.end.to_x(o), o)
    s.wire(c.end, c.end.to_x(o), f.end.to_x(o))
    q = o.right(5)
    s.wire(o, q)
    d = s.put("D8", q.up(1), "up", pin="A")
    s.wire(q, d.start)
    end(s, d.end, "up", 1)
    d = s.put("D9", q.down(1), "down", pin="K")
    s.wire(q, d.start)
    end(s, d.end, "down", 1)
    end(s, q, "right", 5)
    m = u["3"].left(6)
    s.wire(u["3"], m)
    s.name(u["3"].left(2.5))
    k = s.bank(m.left(8), ["R3", "C3"], pitch=8)
    end(s, k[0].end, "down")
    r = s.put("R2", k[0].start.left(2), "left", pin="2")
    s.wire(k[0].start, r.start)
    end(s, r.end, "left", 1)
    x = q.right(17)
    a = s.bank((x.x, x.y - 6), ["C31", "C30", "D6"])
    end(s, a[0].start, "up", 1)
    b = s.bank(a[0].end.down(3), ["C33", "C32", "D7"], pitch=a[1].start.x - a[0].start.x)
    s.wire(a[0].end, b[0].start)
    end(s, a[0].end.down(1.5), "left", 1)
    end(s, b[0].end, "down", 1)
    s.note("INP = 2.5 V x 10k / (10.7k + 10k) = 1.208 V.   VO = 34.2 x 1.208 V - 33.2 x DAC_OUT, with 33.2 = R5 / R1.\n"
           "D8 and D9 keep VO inside the rails. D6 and D7 stop the rails near 52.5 V when a surge pushes them up.\n"
           "The rails are 96 V apart. U1 is taken to stand 150 V in total: check that against its datasheet.")
    s.plot([([0, 2.5], [41.3, -41.7], "")], x="DAC_OUT, V", y="VO, V", title="Output against DAC voltage",
           points=[(0, 41.3, "+41.3 V"), (2.5, -41.7, "-41.7 V")], size=(16, 9), side="right", xlim=(0, 4), ylim=(-50, 50))

    s = p.section("shunt", "11  Current ranges", "The tip current runs through these resistors. A relay at rest shorts its resistor.")
    a, b = relay(s, "K2", "Q2", "D2", "R9", "R12", 0)
    c, d = relay(s, "K1", "Q1", "D1", "R10", "R11", 36)
    r = s.put("R8", a.left(8), "left", pin="2")
    s.wire(a, r.start)
    s.name(a.left(4))
    end(s, r.end, "left", 3)
    s.wire(b, c)
    s.name(b.right(3))
    end(s, d, "right", 2)
    s.table([["K2", "K1", "in the path", "full scale, 1.2 V"], ["rest", "rest", "10 ohm", "119 mA"],
             ["on", "rest", "10 + 91 = 101 ohm", "11.9 mA"], ["on", "on", "10 + 91 + 909 = 1010 ohm", "1.19 mA"]])
    s.note("On the first range the amplifier gives out first, at about 45 mA (estimate).\nThe closed contacts are taken as about 0.1 ohm. D1 and D2 catch the kick of the coils.\n"
           "All of this path swings with the tip, up to about 42 V from AGND.")

    s = p.section("tip", "12  RF filter and probe tip", "Keeps the 13.56 MHz of the plasma out of the amplifier.")
    a = s.put("C6", (0, 0), "down", pin="1").start
    end(s, a, "left", 3)
    l = s.put("L1", a.right(7), "right", pin="1")
    s.wire(a, l.start)
    f = l.end.right(3)
    c = s.put("C7", f, "down", pin="1")
    s.wire(l.end, f)
    s.name(l.end.right(0.5))
    g = f.right(10)
    s.wire(f, g)
    d = s.put("D4", g.up(1), "up", pin="A")
    s.wire(g, d.start)
    end(s, d.end, "up", 1)
    d = s.put("D5", g.down(1), "down", pin="C")
    s.wire(g, d.start)
    end(s, d.end, "down", 1)
    r = s.put("R4", g.right(5), "right", pin="1")
    s.wire(g, r.start)
    h = r.end.right(7)
    s.wire(r.end, h)
    s.name(r.end.right(3))
    v = s.chain(h, ["R6", "R7"], "down", gap=2)
    w = v[0].end.down(1)
    c = s.put("C8", w.right(8), "down", pin="1")
    s.wire(w, c.start)
    end(s, c.start, "right", 4)
    t = s.put("D3", h.right(17), "down", pin="1")
    s.wire(h, t.start)
    j = s.ic("J1", t.start.right(8), pin="5", left="5", bottom="1 2 3 4", w=8, says={"5": "tip"})
    s.wire(t.start, j["5"])
    s.mark("H5", (j["5"].x + 14, j["5"].y))
    s.note("The tip sweeps from -41.7 V to +41.3 V. J1 leads into the plasma, so RF voltage arrives on it.\n"
           "The board's papers give no number for that RF voltage. In their simulation the filter takes 53 dB off at 13.56 MHz.\n"
           "D3 and R4 take a surge first, D4 and D5 pass the rest to the rails.", title="RF and tip voltage")
    s.note("VS = tip x 127k / (10M + 127k) = tip / 79.7, so 41.7 V reads as 0.523 V.\nH5 is the lug that ties AGND to the chamber wall.")

    s = p.section("meas", "13  Reading current and voltage", "Two amplifiers bring the shunt drop and the tip voltage to the converter's level.")
    for y, n, l, r, top, bot, ct, cb, rr, cc in (
            (0, "U4", "3 - - - 2", "6 - - - 8", "7", "4 - - - 1 5", "C11", "C12", "R13", "C13"),
            (24, "U5", "3 - - - 4", "1", "5", "2", "C14", "C15", "R14", "C16")):
        u = s.ic(n, (0, y), left=l, right=r, top=top, bottom=bot, w=10)
        end(s, u["3"], "left", 1)
        o = u["6" if n == "U4" else "1"]
        q = s.put(rr, o.right(7), "right", pin="1")
        s.wire(o, q.start)
        s.name(o.right(2))
        c = s.put(cc, q.end.right(3), "down", pin="1")
        s.wire(q.end, c.start)
        end(s, c.end, "down")
        end(s, c.start, "right", 3)
        if n == "U4":
            end(s, u["2"], "left", 1)
            end(s, u["4"], "down", 1)
            s.wire(u["1"], u["1"].down(1), u["5"].down(1), u["5"])
            end(s, u["1"].down(1), "down", 1)
        else:
            z = u["4"].left(2)
            s.wire(u["4"], z, z.down(9), z.down(9).to_x(o.right(1)), o.right(1), route="vh")
        a = s.put(ct, (38, y - 2), "down", pin="1")
        b = s.put(cb, (47, y - 2), "down", pin="1")
        for e in (a, b):
            end(s, e.start, "up", 1)
            end(s, e.end, "down")
    s.note("U4 reads VO - S1, the drop over the shunt, with a gain of 1. U5 copies VS.\n"
           "2.49k and 2.2 nF: 1 / (2 pi R C) = 29 kHz.")

    s = p.section("adc", "14  Converter", "Reads current and tip voltage together, 24 bits, 32000 times a second.")
    u = s.ic("U6", (0, 0), left="3 4 - 6 5 - - - - 11 - - - - - - - - 17 - - - 18", right="14 16 15 - 12 13 - - 7 8 9 10", top="1 - 20", bottom="2 19", w=13)
    for n in "36":
        s.label(u[n], "left")
    for n in "14 16 15 12 13".split():
        s.label(u[n], "right")
    m = u["11"].left(12)
    s.wire(u["11"], m)
    s.name(u["11"].left(5))
    r = s.put("R15", m, "up", pin="2")
    end(s, r.end, "up", 1)
    c = s.put("C22", m, "down", pin="1")
    end(s, c.end, "down")
    k = s.ic("U7", u["17"].left(9), pin="3", right="3", left="4 1", bottom="2", w=9)
    s.wire(k["3"], u["17"])
    s.name(u["17"].left(6))
    s.wire(k["1"], k["1"].left(1), k["4"].left(1))
    across(s, k["4"], ["C23"], 6, "left")
    c = s.put("C21", u["18"].left(5), "down", pin="1")
    s.wire(u["18"], c.start)
    s.name(u["18"].left(4.5))
    end(s, c.end, "down")
    t = u["1"].up(4)
    s.wire(u["1"], t)
    s.wire(u["20"], u["20"].up(4))
    s.wire(t, u["20"].up(4))
    k = s.bank(u["20"].up(4).right(10), ["C17", "C18", "C19", "C20"])
    s.wire(u["20"].up(4), k[0].start)
    end(s, k[0].start, "up", 1)
    end(s, k[3].end, "right", 1)
    s.note("AIN0 is the current, AIN1 the tip voltage. Full scale is 1.2 V each way.\nU7 gives the 8.192 MHz clock. R15 and C22 hold the converter in reset for about a millisecond at power-up.")

    a = p.about("How it works")
    a.flow([("Controller U16", "steps through the sweep"), ("Isolators U8, U9", "across to the chamber side"), ("DAC U2", "0 to 2.5 V"),
            ("Amplifier U1", "+41.3 to -41.7 V"), ("Shunt", "three current ranges"), ("Filter and tip", "J1, into the plasma"),
            ("Converter U6", "current and tip voltage, back to U16")])
    p.rows(["in", "buck", "usb", "cpu", "bus"], ["iso", "hv", "lv", ("dac", "flags"), "amp"], ["shunt", "tip", "meas", "adc"])
