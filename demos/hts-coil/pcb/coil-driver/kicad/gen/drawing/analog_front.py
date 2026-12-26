"""The page of analog_front.kicad_sch, drawn by pcb-flow's scripts/schem_draw.py."""


def supply(s, u, pin, caps, out=9, turn=1, h=3):
    t = u[pin].up(h)
    s.wire(u[pin], t)
    x = t.right(out * turn)
    for n, c in enumerate(caps):
        k = s.put(c, x.right(8 * n * turn), "down", pin="1")
        s.wire(t if n == 0 else x.right(8 * (n - 1) * turn), k.start)
    try:
        s.power(t)
    except Exception:
        s.label(t, "up")


def adc(s, ref, left, rs, pull):
    u = s.ic(ref, (0, 0), left=left, right="2 - - - 1 - - - 16 - - - 15 - - - 14", top="12 - - - - 13", bottom="4 5 3 8", w=20)
    for pin, r in zip(("2", "1", "16", "15", "14"), rs):
        k = s.put(r, u[pin].right(15), "right", pin="2", text="split")
        s.wire(u[pin], k.start)
        if pin != "2":
            s.name(u[pin].right(2))
        s.label(k.end, "right")
    q = s.put(pull, u["2"].right(10), "up", pin="1")
    s.name(u["2"].right(2))
    return u


def draw(p):
    p.title("Measurements", "Coil driver. Reads the coil's voltage, current, field and temperature. The trip circuits use the same signals.")

    s = p.section("taps", "1  Coil voltage taps", "Wires from the coil. Highest voltage here: 5 V. The clamps hold a spike to about 0.6 V past the supply.")
    for n, (r, d) in enumerate((("R303", "D301"), ("R304", "D302"), ("R305", "D303"))):
        k = s.put(r, (31 * n, 0), "right", pin="1")
        s.label(k.start, "left")
        e = k.end.right(5)
        s.wire(k.end, e)
        s.put(d, e, "down", kind="clamp", pins="3 2 1")
        s.wire(e, e.right(9))
        s.label(e.right(9), "right")
    k = s.put("R336", (88, 0), "down", pin="1")
    s.label(k.start, "right")
    s.note("10 kΩ in each wire keeps a coil fault from pushing real current into the board. R336 grounds the cable's shield.", title="Protection")

    s = p.section("ina", "4  Coil amplifiers", "Gain 100. Highest voltage here: 5 V.")
    for n, (u, r, c) in enumerate((("U301", "R301", "C301"), ("U302", "R302", "C302"))):
        u = s.ic(u, (41 * n, 0), left="3 - 1 - - - - - 8 - 2", right="6 - - - 5", top="7", bottom="4", w=11)
        supply(s, u, "7", [c])
        v = u["5"].right(5)
        s.wire(u["5"], v)
        s.power(v)
        x = u["1"].left(6)
        s.wire(u["1"], x)
        k = s.put(r, x.down(1), "down", pin="1")
        s.wire(x, k.start)
        s.wire(k.end, u["8"].to_x(k.end), u["8"])
    s.note("Gain = 1 + 100 kΩ / 1.01 kΩ = %.0f. The output rests at 2.5 V. U301 reads the whole coil and U302 reads one half.\n"
           "If one half warms up first, the two stop matching. The trip at 10 mV is on the safety page." % (1 + 100 / 1.01), title="Reading it")

    s = p.section("ref", "2  2.5 V reference", "Every measurement and trip point is set from this. Highest voltage here: 5 V.")
    u = s.ic("U305", (0, 0), left="1", right="2", bottom="3", w=10)
    a = u["1"].left(8)
    s.wire(u["1"], a)
    s.put("C307", a, "down", pin="1")
    s.power(a)
    b = u["2"].right(5)
    s.wire(u["2"], b)
    s.put("C308", b, "down", pin="1")
    s.power(b)
    k = s.put("R310", b.right(7), "right", pin="1")
    s.wire(b, k.start)
    s.label(k.end, "right")
    s.note("The processor reads this and expects 2.45 to 2.55 V.", title="Check")

    s = p.section("scale", "3  Scaling for the processor", "Its pins stop at 3.3 V. Highest voltage here: 5 V.")
    for n, (a, b, c) in enumerate((("R306", "R307", "C313"), ("R308", "R309", None))):
        k = s.put(a, (38 * n, 0), "right", pin="1")
        s.label(k.start, "left")
        e = k.end.right(3)
        s.wire(k.end, e)
        s.put(b, e, "down", pin="1")
        if c:
            f = e.right(9)
            s.wire(e, f)
            s.put(c, f, "down", pin="1")
            e = f
        s.label(e, "right")
    s.note("Coil signal x %.2f, so 5 V reads as %.1f V.   Field sensor x %.2f." % (15 / 25, 5 * 15 / 25, 30 / 40), title="Dividers")

    s = p.section("amp", "5  Shunt amplifiers", "They feed the 48 A trip. Highest voltage here: 3.3 V.")
    for n, (ip, inn, out, rp, rg, rn, rf, rm, cm) in enumerate((
            ("3", "2", "1", "R317", "R318", "R315", "R316", "R323", "C316"),
            ("5", "6", "7", "R321", "R322", "R319", "R320", "R324", "C317"))):
        more = {"top": "8", "bottom": "4"} if n == 0 else {}
        u = s.ic("U306", (69 * n, 0), unit=n + 1, left="%s - - - %s" % (inn, ip), right="- - %s" % out, w=11, **more)
        if n == 0:
            supply(s, u, "8", ["C309", "C318"], 8)
        a = u[ip].left(13)
        s.wire(a, u[ip])
        s.name(a.right(1))
        s.put(rg, a, "down", pin="1")
        k = s.put(rp, a.left(5), "left", pin="2")
        s.wire(a, k.start)
        s.label(k.end, "left")
        b = u[inn].left(3)
        s.wire(b, u[inn])
        k = s.put(rn, b.left(15), "left", pin="2")
        s.wire(b, k.start)
        s.label(k.end, "left")
        e = u[out].right(4)
        s.wire(u[out], e)
        lo = b.down(17)
        f = s.put(rf, lo.right(7), "right", pin="1")
        s.wire(b, lo, f.start)
        s.wire(f.end, f.end.to_x(e), e)
        k = s.put(rm, e.right(9), "right", pin="1")
        s.wire(e, k.start)
        s.label(e, "down")
        c = s.put(cm, k.end.right(3), "down", pin="1")
        s.wire(k.end, c.start)
        s.label(c.start, "right")
    k = s.put("R337", (30, -11), "right", pin="1")
    s.wire(k.start, k.start.left(5))
    s.power(k.start.left(5))
    s.label(k.end, "right")
    s.note("Gain = 200 kΩ / 4.99 kΩ = %.1f. At 48 A a 1.5 mΩ shunt gives 72 mV, and the output is %.2f V.\n"
           "The coil current itself, up to 90 A, never touches this board." % (200 / 4.99, .072 * 200 / 4.99), title="Reading it")

    s = p.section("adc1", "6  Coil voltage converter", "Highest voltage here: 5 V.")
    u = adc(s, "U303", "11 - 10 - 7 - 6 - 9", ("R329", "R326", "R327", "R328", "R330"), "R338")
    supply(s, u, "12", ["C303"], 8, -1, 7)
    supply(s, u, "13", ["C304"], 6, 1, 7)

    s = p.section("adc2", "7  Shunt converter", "Precise current readings. Highest voltage here: 5 V.")
    u = adc(s, "U304", "11 - - - 10 - - - 7 - - - 6 - - - 9", ("R334", "R331", "R332", "R333", "R335"), "R339")
    v = u["9"].left(5)
    s.wire(u["9"], v)
    s.power(v)
    supply(s, u, "12", ["C305"], 8, -1, 7)
    supply(s, u, "13", ["C306"], 6, 1, 7)
    for a, b, ra, rb, c in (("11", "10", "R311", "R312", "C314"), ("7", "6", "R313", "R314", "C315")):
        x = u[a].left(12)
        y = u[b].left(12)
        s.wire(u[a], x)
        s.wire(u[b], y)
        s.name(x.right(3))
        s.name(y.right(3))
        k = s.put(c, x, "down", pin="1")
        s.wire(k.end, y)
        for q, r in ((x, ra), (y, rb)):
            k = s.put(r, q.left(6), "left", pin="2", text="split")
            s.wire(q, k.start)
            s.label(k.end, "left")

    s = p.section("rtd", "8  Coil temperature", "Reads a PT100 sensor on four wires. Highest voltage here: 3.3 V.")
    u = s.ic("U307", (0, 0), left="1 2 - - - 3 4 - 5 - 7 - - - 8 - 9", right="13 - 12 - 11 - 14 - 18", top="20 19", bottom="6 10 15 16 21 - 17", w=20)
    t = u["20"].up(3)
    s.wire(u["20"], t)
    s.wire(u["19"], u["19"].up(3), t)
    x = u["19"].up(3)
    for n, c in enumerate(("C310", "C311")):
        k = s.put(c, x.right(8 + 9 * n), "down", pin="1")
        s.wire(x if n == 0 else x.right(8), k.start)
    s.power(t)
    a = u["1"].left(4)
    s.wire(u["1"], a)
    s.wire(u["2"], u["2"].left(4), a)
    b = u["4"].left(4)
    s.wire(u["4"], b)
    s.wire(u["3"], u["3"].left(4), b)
    x = a.left(8)
    k = s.put("R325", x, "down", pin="1")
    s.wire(a, x)
    s.wire(k.end, b.to_x(k.end), b)
    x = u["7"].left(12)
    k = s.put("C312", x, "down", pin="1")
    s.wire(u["7"], x)
    s.wire(k.end, u["8"].to_x(k.end), u["8"])
    s.label(x, "left")
    s.label(u["8"].to_x(k.end), "left")
    q = s.put("R340", u["13"].right(12), "up", pin="1")
    s.wire(u["13"], q.start)
    s.label(q.start, "right")
    s.ic("U308", (48, 4), left="1 - 3 - 4 - 6", right="5", bottom="2", w=10)
    s.note("R325 is 400 Ω, 0.1 %. The chip compares the sensor with it. U308 clamps static on the four sensor wires.", title="Reading it")

    p.rows(["taps", "ref", "scale"], ["ina", "amp"], ["adc1", "adc2", "rtd"])
