"""The page of io.kicad_sch, drawn by pcb-flow's scripts/schem_draw.py."""


def draw(p):
    p.title("Connectors, heater and fan", "Coil driver. Every wire to the rig lands here. The coil current itself, up to 90 A, never touches this board.")

    s = p.section("sense", "1  Sensor wires", "Highest voltage here: 5 V. Each pin says what to connect.")
    J = [("J601", "1 - 2 - 3 - 4", {"1": "coil +", "2": "coil -", "3": "coil middle", "4": "shield"}),
         ("J602", "1 - 2 - 3 - 4", {"1": "shunt 1 +", "2": "shunt 1 -", "3": "shunt 2 +", "4": "shunt 2 -"}),
         ("J605", "1 - 2 - 3 - 4", {"1": "force +", "2": "sense +", "3": "sense -", "4": "force -"}),
         ("J604", "1 - 2 - 3", {"1": "+3.3 V", "2": "signal", "3": "return"}),
         ("J606", "1 - 2", {"1": "thermistor", "2": "return"}),
         ("J608", "1 - 2", {"1": "loop out", "2": "loop back"})]
    for n, (j, pins, says) in enumerate(J):
        u = s.ic(j, (38 * (n % 3), 17 * (n // 3)), left="", right=pins, w=13, pin="1", says=says)
        if j == "J604":
            s.wire(u["1"], u["1"].right(5))
            s.power(u["1"].right(5))
    s.note("J604 crosses two wires: the field sensor's own pins are in another order. Check the cable before you plug it in.\n"
           "J608 runs through the key, the lid switch and the 70 °C thermostat on the ballast. Any break trips the board.", title="Before you connect")

    s = p.section("gate", "2  Gate wires", "To the transistors on the heatsink. Highest voltage here: about 12 V.")
    s.ic("J603", (0, 0), left="", right="1 - 4 - 2 - 5 - 3 - 6", w=14, pin="1",
         says={"1": "Q1 gate", "4": "Q1 source", "2": "Q2 gate", "5": "Q2 source", "3": "Q3 gate", "6": "return"})
    s.note("Q3 is the coil switch. If Q3 fails shorted, only the\nhand switch stops the current. The 125 A fuse takes\nminutes to open at 175 A.", title="Coil switch")

    s = p.section("bat", "3  Cell voltage", "One lithium cell. Highest voltage here: 3.65 V.")
    j = s.ic("J607", (0, 0), left="", right="1 - - - - - - - 2", w=10, pin="1", says={"1": "cell +", "2": "cell -"})
    k = s.put("R601", j["1"].right(9), "right", pin="1")
    s.wire(j["1"], k.start)
    s.name(j["1"].right(2))
    a = k.end.right(3)
    s.wire(k.end, a)
    s.put("R602", a, "down", pin="1")
    b = a.right(9)
    s.wire(a, b)
    s.put("C601", b, "down", pin="1")
    s.label(b, "right")
    n = s.ic("NT601", j["2"].right(12), left="1", right="2", w=8, pin="1")
    s.wire(j["2"], n["1"])
    s.name(j["2"].right(2))
    s.note("A 3.65 V cell reads as %.2f V. NT601 is the only place the board's\nground meets the power return. Don't join them anywhere else." % (3.65 * 300 / 400), title="Reading it")

    s = p.section("heat", "4  Quench heater", "Warms the coil on purpose for a test. Highest voltage here: 5 V.")
    f = s.put("F601", (0, 0), "right", pin="1", text="above")
    v = f.start.left(6)
    s.wire(f.start, v)
    s.power(v)
    a = f.end.right(5)
    s.wire(f.end, a)
    d = s.put("D601", a.down(12), "up", pin="2")
    s.wire(a, d.end)
    q = s.put("Q601", d.start.down(4), "down")
    s.wire(d.start, q["D"])
    g = q["G"].left(3)
    s.wire(q["G"], g)
    s.put("R604", g, "down", pin="1")
    k = s.put("R603", g.left(3), "left", pin="2")
    s.wire(g, k.start)
    s.label(k.end, "left")
    t = s.put("TP602", a.right(10), "right")
    s.wire(a, t.start)
    s.label(a, "up")
    s.label(d.start, "right")
    s.ic("JP601", (46, 16), left="2", right="1 - 3", w=12, pin="2")
    j = s.ic("J609", (46, 0), left="1 - 2 - 3 - 4", right="", w=14, pin="1", says={"1": "heater 1 +", "2": "heater 1 -", "3": "heater 2 +", "4": "heater 2 -"})
    h = j["1"].left(8)
    s.wire(j["1"], h)
    s.power(h)
    h = j["3"].left(8)
    s.wire(j["3"], h)
    s.power(h)
    s.note("The 10 Ω heater takes 5² / 10 = 2.5 W. Firmware limits a pulse to 2 s. F601 opens on a short and resets itself.\n"
           "JP601 picks heater 1 or heater 2.", title="Limits")

    s = p.section("fan", "5  Fan", "Highest voltage here: 12 V.")
    j = s.ic("J610", (0, 0), left="", right="2 - 1 - 3 - 4", w=12, pin="1", says={"2": "+12 V", "1": "return", "3": "speed out", "4": "speed set"})
    k = s.put("R606", (26, 12), "right", pin="1")
    s.label(k.start, "left")
    u = s.ic("D603", (44, 12), left="3", right="1 - 2", w=8, pin="3")
    s.wire(k.end, u["3"])
    s.name(k.end.right(3))
    n = u["1"].right(4)
    s.wire(u["1"], n)
    s.wire(u["2"], u["2"].right(4), n)
    c = s.put("C602", n.right(6), "down", pin="1")
    s.wire(n, c.start)
    r = s.put("R607", c.start.right(9), "down", pin="1")
    s.wire(c.start, r.start)
    s.name(n.right(7))
    q = s.put("Q602", (82, 12), "down")
    s.wire(r.start, q["G"].to_x(r.start), q["G"])
    d = s.put("D602", q["D"].up(4), "up", pin="2")
    s.wire(q["D"], d.start)
    s.power(d.end)
    s.label(d.start, "right")
    q = s.put("Q603", (104, 12), "down")
    s.label(q["D"], "right")
    s.label(q["G"], "left")
    a = s.put("R605", (26, 0), "up", pin="2").start
    b = a.right(16)
    s.put("D604", b, "down", kind="clamp", pins="3 2 1")
    t = s.put("TP601", b.right(12), "right")
    s.wire(a, b)
    s.wire(b, t.start)
    s.name(a.right(1))
    s.note("Q602 switches the fan's return. C602 holds it on for about 100 kΩ x 10 nF = 1 ms, so a fast speed signal\n"
           "on Q603 doesn't cut its power. The fan also runs while the processor restarts.", title="How it works")

    s = p.section("holes", "6  Mounting", "Four plain holes.")
    for n, h in enumerate(("H601", "H602", "H603", "H604")):
        s.mark(h, (12 * n, 0))

    p.rows(["sense", "gate"], ["bat", "heat"], ["fan"], ["holes"])
