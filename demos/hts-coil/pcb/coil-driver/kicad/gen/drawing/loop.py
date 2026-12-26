"""The page of loop.kicad_sch, drawn by pcb-flow's scripts/schem_draw.py."""

FS = 3.3 / (1 + 1 / 22.1) / 44.2 * 1000


def draw(p):
    p.title("Current loops", "Coil driver. Two amplifiers hold the coil current at the setpoint. The latch can pull every gate low without the processor.")

    s = p.section("dac", "1  Setpoint", "The processor sets the current here. Highest voltage here: 3.3 V, and 12 V on the clamp gate.")
    u = s.ic("U401", (0, 0), left="SCL SDA A0", right="VOUT", top="VDD", bottom="VSS", w=12)
    c = s.bank(u["VDD"].up(3).right(14), ["C401", "C402"])
    s.wire(u["VDD"], u["VDD"].up(3))
    s.wire(u["VDD"].up(3), c[0].start)
    s.power(u["VDD"].up(3))
    a = s.put("R401", u["SDA"].left(17), "up", pin="2")
    b = s.put("R402", u["SCL"].left(6), "up", pin="2")
    s.wire(u["SDA"], a.start)
    s.wire(u["SCL"], b.start)
    s.label(a.start, "left")
    s.label(b.start, "left")
    r = s.put("R403", u["VOUT"].right(16), "right", pin="1")
    s.wire(u["VOUT"], r.start)
    s.label(u["VOUT"].right(5), "down")
    q = s.put("Q401", r.end.right(9).down(4), "down")
    s.wire(r.end, q["D"], route="hv")
    s.note("A 3.3 V DAC output gives %.1f mV at\nthe shunts. Firmware stops at 69.8 mV.\n"
           "The hardware trips at 71.9 mV: 48 A\nin one 1.5 mΩ shunt." % FS, title="Limits", at=u["VOUT"].right(3).down(6))
    s.note("When the latch trips, Q401 pulls the setpoint to zero. R403 keeps\nthe DAC from fighting it.", title="Clamp", at=u["SDA"].left(22).down(9))

    for n, (sec, rt, rb, r1m, rin, rk, cf, rf, amp, rg, qc, rgs, dz, cac) in enumerate((
            ("ch1", "R404", "R405", "R420", "R422", "R408", "C406", "R409", ("3", "2", "1"), "R412", "Q402", "R414", "D401", "C408"),
            ("ch2", "R406", "R407", "R421", "R423", "R410", "C407", "R411", ("5", "6", "7"), "R413", "Q403", "R415", "D402", "C409")), 1):
        s = p.section(sec, "%d  Channel %d" % (n + 3, n),
                      "Drives the gate of Q%d, off the board, until its shunt voltage equals the setpoint. Highest voltage here: about 12 V." % n)
        plus, minus, out = amp
        u = s.ic("U402", (0, 0), unit=n, left="%s - - %s" % (plus, minus), right="- %s" % out, w=12,
                 **({"top": "V+", "bottom": "V-"} if n == 1 else {}))
        if n == 1:
            c = s.put("C403", u["V+"].up(3).right(16), "down")
            s.wire(u["V+"], u["V+"].up(3))
            s.wire(u["V+"].up(3), c.start)
            s.power(u["V+"].up(3))
        mid = u[plus].left(43)
        s.wire(mid, u[plus])
        s.put(rt, mid, "up", pin="2")
        s.put(rb, mid, "down", pin="1")
        i = s.put(rin, u[minus].left(5), "left", pin="2")
        s.wire(i.start, u[minus])
        node = i.end.left(4)
        s.wire(i.end, node)
        k = s.put(rk, node.left(5), "left", pin="2")
        s.wire(node, k.start)
        m = s.put(r1m, node.down(8), "left", pin="2")
        s.wire(node, node.down(8))
        f = s.chain(node.down(8).right(4), [rf, cf], "right", gap=4)
        s.wire(node.down(8), f[0].start)
        e = u[out].right(5)
        s.wire(u[out], e)
        s.wire(f[1].end, f[1].end.to_x(e), e)
        g = s.put(rg, e.right(6), "right", pin="1")
        s.wire(e, g.start)
        q = s.put(qc, g.end.right(9).down(4), "down")
        s.wire(g.end, q["D"], route="hv")
        x = q["D"].to_y(g.end).right(12)
        s.wire(q["D"].to_y(g.end), x)
        z = s.put(dz, x, "down", pin="1")
        h = s.put(rgs, x.right(12), "down", pin="1")
        s.wire(x, h.start)
        s.wire(z.end, h.end)
        cc = s.put(cac, h.end.right(12), "down", pin="1")
        s.wire(h.end, cc.start)
        s.label(h.start, "right")
        s.label(cc.start, "right")
        if n == 1:
            s.note("The setpoint divider ends at the shunt's own low side, so the voltage\n"
                   "lost in the cable doesn't add to the current.", title="Where R405 goes", at=mid.down(12))
            s.note("47 nF gives 64 to 66° of phase margin and 4 to 5.5 % overshoot in the simulation.", title="C406", at=x.down(9).left(2))
            s.note("R420 winds the amplifier down while the latch is tripped, so the current\nrestarts from zero.", title="After a trip", at=x.down(12).left(2))
        else:
            s.note("D%s stops the gate 15 V above the source. The source lead has no other tie to\n"
                   "board ground: the coil current must not return through this board." % dz[1:], title="Gate protection", at=x.down(9).left(2))

    s = p.section("clamp", "2  Clamp drive", "Holds every gate low unless the latch is armed. Highest voltage here: about 12 V.")
    q = s.put("Q404", (0, 0), "down")
    r = s.put("R416", q["D"].up(4), "up", pin="2")
    s.wire(q["D"], r.start)
    s.wire(q["D"].up(2), q["D"].up(2).right(5))
    s.name(q["D"].up(2).right(5))
    g = s.put("R417", q["G"].left(9), "down", pin="1")
    s.wire(g.start, q["G"])
    s.label(g.start, "left")
    s.note("R416 turns the clamps on as soon as 12 V rises.\nR417 keeps the board off until the logic has power.", title="Safe at power-up")

    s = p.section("q3", "3  Series switch drive", "Turns on Q3, off the board. Highest voltage here: about 12 V.")
    u = s.ic("U403", (0, 0), left="IN+ - IN-", right="OUT", top="VDD", bottom="GND", w=12)
    c = s.bank(u["VDD"].up(3).right(22), ["C404", "C405"])
    s.wire(u["VDD"], u["VDD"].up(3))
    s.wire(u["VDD"].up(3), c[0].start)
    s.power(u["VDD"].up(3))
    r = s.put("R418", u["OUT"].right(10), "right", pin="1")
    s.wire(u["OUT"], r.start)
    h = s.put("R419", r.end.right(6), "down", pin="1")
    s.wire(r.end, h.start)
    s.label(h.start, "right")
    s.note("Every trip opens Q3. If Q3 fails short, only the hand switch\n"
           "stops the current: stay at the bench, within reach of it,\nwhenever the cell is connected.", title="Safety limit")

    p.rows(["dac", "clamp", "q3"], ["ch1"], ["ch2"])
