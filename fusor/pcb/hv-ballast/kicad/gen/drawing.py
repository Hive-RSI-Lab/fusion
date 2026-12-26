"""The page of hv-ballast.kicad_sch, drawn by pcb-flow's scripts/schem_draw.py."""

N, R, MA, ARC_KV = 105, 470.0, 20.0, 52.2       # HV-DESIGN.md s.5; two boards in series share the arc
R_BOARD = N * R / 1000
PER_ROW = 15


def draw(p):
    p.title("High-voltage ballast, one of two boards", "hv-ballast.  Limits the current when the fusor arcs. Two of these sit in series between the high-voltage stack and the cathode. Works under oil.")

    s = p.section("chain", "1  105 resistors in series", "HIGH VOLTAGE: up to 60 kV (negative) from any point here to earth. In an arc, 26.1 kV from IN to OUT.")
    h = s.put("H1", (0, 0), "left", text="left")
    here, rows = None, N // PER_ROW
    for k in range(rows):
        refs = [f"R{i}" for i in range(k * PER_ROW + 1, (k + 1) * PER_ROW + 1)]
        even = k % 2 == 0
        start = h.start.right(4) if k == 0 else here
        row = s.chain(start, refs, "right" if even else "left", gap=4)
        if k == 0:
            s.wire(h.start, row[0].start)
        if k < rows - 1:
            out = row[-1].end.right(4) if even else row[-1].end.left(4)
            here = (out.down(6).left(4) if even else out.down(6).right(4))
            s.wire(row[-1].end, out, out.down(6), here)
        else:
            e = s.put("H2", row[-1].end.right(4), "right", text="right")
            s.wire(row[-1].end, e.start)

    c = p.section("sums", "2  Load on the resistors")
    c.table([["", "One board", "Each resistor", "Its rating"],
             ["Normal, 20 mA", f"{MA*R_BOARD/1000:.2f} kV, {MA**2*R_BOARD/1000:.1f} W", f"{MA*R/1000:.1f} V, {MA**2*R/1e6:.2f} W", "350 V, 3 W"],
             ["Arc, 0.53 A", f"{ARC_KV/2:.1f} kV", f"{ARC_KV*1000/210:.0f} V, about 6 mJ", "350 V; pulse rating not checked"]])
    c.note(f"105 x 470 ohm = {R_BOARD:.2f} kohm on each board.  Two boards: {2*R_BOARD:.1f} kohm\nArc current: 52.2 kV / {2*R_BOARD:.1f} kohm = {ARC_KV/(2*R_BOARD):.2f} A", "Resistance")

    d = p.section("drain", "3  How the charge drains", "This board stores no charge. The stack's 0.9 nF output column empties through it.")
    d.note(f"The dump contact earths the cathode end. The stack then empties through both boards:\n0.9 nF x {2*R_BOARD:.1f} kohm = {0.9*2*R_BOARD:.0f} us to fall to 37 %.  About 0.6 ms to fall below 50 V.\nUp to 1.5 J goes into the resistors at the 44 kV trip.", "Normal stop")
    d.note("The bleeders on the stack and the metering divider drain it instead.\nThe column takes about 10 s to fall below 50 V. The sum is on the hv-metering page.", "If the dump fails")
    d.note("Hook the feedthrough and the tank bushing to earth every time.", "Before you touch anything")

    m = p.section("fit", "4  Mounting")
    for i in range(4):
        m.mark(f"H{i + 3}", (1 + 7 * i, 1))
    m.note("Four corner holes with no copper. Use nylon or PEEK standoffs, 30 mm between the boards.\nThe corners sit at chain voltage. Stack both boards the same way round.")
    p.rows(["chain"], ["sums", "drain", "fit"])
