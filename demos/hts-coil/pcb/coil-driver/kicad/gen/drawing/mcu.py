"""The page of mcu.kicad_sch, drawn by pcb-flow's scripts/schem_draw.py."""


def draw(p):
    p.title("Processor", "Coil driver. An ESP32-S3 sets the current and logs readings. It can trip the board but can't clear a trip.")

    s = p.section("cpu", "1  Processor", "Highest voltage here: 3.3 V.")
    u = s.ic("U201", (0, 0), left="3 27 - 13 14 - 36 37 - 39 38 4 5 6 7 12 - 10 11 - 15 16 26",
             right="19 20 21 - 18 17 28 29 22 23 - 8 9 31 30 - 24 25 34 35 - 32 33", top="2", bottom="1 40 41", w=26)
    t = u["2"].up(3)
    s.wire(u["2"], t)
    k = s.put("C201", t.right(9), "down", pin="1")
    s.wire(t, k.start)
    m = s.put("C202", t.right(18), "down", pin="1")
    s.wire(k.start, m.start)
    s.power(t)

    s = p.section("btn", "3  Reset and boot", "Hold BOOT and tap RESET to load firmware. Highest voltage here: 3.3 V.")
    a = s.put("R201", (0, 0), "up", pin="2").start
    s.put("SW201", a, "down")
    c = s.put("C203", a.right(12), "down", pin="1")
    s.wire(a, c.start)
    s.label(c.start, "right")
    b = s.put("SW202", (30, 0), "down").start
    s.label(b, "right")
    s.note("This RESET restarts the processor. It doesn't clear a trip.\nThe trip's own RESET is SW501 on the safety page.", title="Two RESET buttons")

    s = p.section("safe", "4  Safe while it restarts", "What the board does when no firmware is running. Highest voltage here: 3.3 V.")
    k = s.put("R203", (0, 0), "up", pin="2")
    s.label(k.start, "right")
    k = s.put("R204", (20, 0), "down", pin="1")
    s.label(k.start, "right")
    s.note("The fan runs. The watchdog gets no kick, so after 50 ms the board trips.", title="Result")

    s = p.section("trip", "5  Which trip was it?", "Copies of the trip lines. Low means a fault. Highest voltage here: 3.3 V.")
    for n, r in enumerate(("R205", "R206", "R207", "R208")):
        k = s.put(r, (0, 5 * n), "right", pin="1")
        s.label(k.start, "left")
        s.label(k.end, "right")
    s.note("The 10 kΩ resistors keep a wrongly set\nprocessor pin from holding a trip line high.", title="Why resistors")

    s = p.section("uart", "2  Serial port and power light", "Highest voltage here: 3.3 V.")
    s.ic("J201", (0, 0), left="", right="1 - 2 - 3", w=12, pin="1", says={"1": "out", "2": "in", "3": "ground"})
    k = s.put("R202", (24, -2), "down", pin="1")
    s.power(k.start)
    d = s.put("D201", k.end.down(4), "down", pin="1")
    s.wire(k.end, d.start)
    s.name(k.end.down(2))

    p.rows([("cpu", "uart"), ("btn", "safe", "trip")])
