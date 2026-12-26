"""The page of cw-bleeder.kicad_sch, drawn by pcb-flow's scripts/schem_draw.py."""
from math import exp, log

KV, C_NF, R_G = 20.0, 2.7, 1.0          # one CW capacitor at its worst case: HV-DESIGN.md s.4 and s.7
TAU = C_NF * R_G


def draw(p):
    p.title("Bleeder for one 30 kV capacitor", "cw-bleeder.  Drains the capacitor it is bolted across. Six are built, one for each capacitor. Works under oil.")

    s = p.section("chain", "1  Ten resistors in series", "HIGH VOLTAGE: up to 20 kV from A to B, and up to 60 kV from the board to earth.")
    a = s.put("H1", (0, 0), "left")
    top = s.chain((3, 0), ["R1", "R2", "R3", "R4", "R5"], "right", gap=4)
    s.wire(a.start, top[0].start)
    far = top[-1].end.right(3)
    bot = s.chain(far.down(9).left(3), ["R6", "R7", "R8", "R9", "R10"], "left", gap=4)
    s.wire(top[-1].end, far, far.down(9), bot[0].start)
    b = s.put("H2", (0, 9), "left")
    s.wire(b.start, bot[-1].end)
    s.note("H1 and H2 are M4 eyelets. They bolt to the capacitor's two terminals, 50 mm apart.\nA notch 2 mm wide is cut between the two rows, because the full 20 kV sits across them at the eyelet end.", "How it fits")
    s.note("10 x 100 Mohm = 1 Gohm.  20 kV / 1 Gohm = 20 uA\n20 kV / 10 = 2 kV on each part. It is rated 3 kV.\n2 kV x 20 uA = 40 mW in each part. It is rated 1 W.", "Load on each resistor")

    t = p.section("drain", "2  How the charge drains", "One 2.7 nF capacitor, starting at 20 kV.")
    t.plot([([x / 2 for x in range(0, 41)], [KV * exp(-x / 2 / TAU) for x in range(0, 41)], "A to B")], x="seconds after switch-off", y="kV")
    t.note(f"1 Gohm x 2.7 nF = {TAU:.1f} s\nDown to 1 % (200 V): {TAU:.1f} s x ln(100) = {TAU*log(100):.1f} s\nDown to 50 V: {TAU:.1f} s x ln(400) = {TAU*log(400):.0f} s\nStored: 1/2 x 2.7 nF x (20 kV)^2 = {0.5*C_NF*KV**2/1000:.2f} J", "Time to drain", side="right")
    t.note("If one resistor breaks open, this board drains nothing.\nHook the terminals to earth before you touch them.", "Don't trust it alone", side="right")
    p.rows(["chain", "drain"])
