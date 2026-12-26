"""The first page of the coil driver's schematic, drawn by pcb-flow's scripts/schem_draw.py."""


def draw(p):
    p.title("Coil driver", "Sets the current in a superconducting coil and switches it off when anything goes wrong. "
            "The coil current, up to 90 A, stays off this board.")

    s = p.section("pages", "Pages", "Click a box to open its page. A name on a wire is the same wire on every page.")
    taps = "COIL_P COIL_N COIL_CT TAP_SHLD S1_P S1_N S2_P S2_N HALL_RAW RTD_FP RTD_SP RTD_SN RTD_FN"
    read = "COIL_FAST I1_MON I2_MON HALL VREF_MON SPI_SCLK SPI_MOSI SPI_MISO CS_ADC1 DRDY_ADC1 CS_ADC2 DRDY_ADC2 CS_RTD DRDY_RTD"
    gate = "Q1G Q1S Q2G Q2S Q3G"
    trip = "NTC_HS SW_SENSE TRIP_SENSE CMP_COIL CMP_OC CMP_OT LOOP_OK WDOG_KICK TRIP_REQ"
    usb = "USB_DP USB_DN"
    own = "FAN_PWM HEATER_EN1 VBAT_MON"
    gap = " - - - - - - - - - - - - "
    io = s.sheet("io", (0, 0), "Connectors", "Every wire to the rig,\nthe heater and the fan",
                 right=taps + gap + gate + " - - - - - - - - - - - NTC LOOP_IN - " + own, w=17)
    af = s.sheet("analog_front", (31, 0), "Measurements", "Coil voltage, current,\nfield and temperature",
                 left=taps, right=read + " - INA1_OUT OC1_AMP OC2_AMP", w=20)
    lo = s.sheet("loop", (31, 25), "Current loops", "Hold the coil current\nat the setpoint",
                 left=gate + " - S1_P S1_N S2_P S2_N", right="I2C_SDA I2C_SCL - DAC_VOUT ARMED", w=20)
    sa = s.sheet("safety", (31, 41), "Safety trips", "Open the coil switch\nwithout the processor",
                 left="NTC LOOP_IN - INA1_OUT OC1_AMP OC2_AMP - DAC_VOUT Q3G", right=trip + " ARMED", w=20)
    mc = s.sheet("mcu", (65, 0), "Processor", "ESP32-S3. It can trip the\nboard but not clear a trip",
                 left=read + " - - - - - - - - - - - I2C_SDA I2C_SCL - - - - - - - - - - - - - - " + trip, right=usb + " - " + own, w=18)
    pw = s.sheet("power", (94, 0), "Power", "USB-C in, and every\nsupply made from it", left=usb, w=16)
    for x, y, names, far in ((io, af, taps, 4), (af, mc, read, 4), (io, lo, gate, 4), (io, sa, "NTC LOOP_IN", 4),
                             (lo, mc, "I2C_SDA I2C_SCL", 4), (sa, mc, trip, 4), (mc, pw, usb, 3)):
        for n in names.split():
            s.wire(x[n], y[n])
            s.name(x[n].right(far))

    s = p.section("how", "How it works", "Highest voltage on the board: about 12 V. The transistors, shunts, cell and fuse are off the board.")
    s.flow([("Processor", "asks for a current"), ("Setpoint", "0 to 71.4 mV"), ("Two loops", "compare with the shunts"),
            ("Q1 and Q2", "off the board"), ("Coil", "up to 90 A")])
    s.table([("What trips it", "Limit"),
             ("Coil voltage", "10 mV either way"),
             ("Current, either channel", "48 A"),
             ("Heatsink", "80 \u00b0C, or sensor unplugged"),
             ("Processor stops", "50 ms without a kick"),
             ("Arm loop", "any contact open"),
             ("Processor asks", "at once")])
    s.table([("Supply", "Feeds"),
             ("VBUS, 5 V", "Everything, from USB-C"),
             ("+3V3", "Processor, latch, shunt amplifiers"),
             ("+12V", "Fan and gate drive"),
             ("+12V_A", "Loop amplifiers"),
             ("+5V_A", "Coil amplifiers, comparators"),
             ("+3V3_A", "Setpoint DAC, field sensor")], side="right")
    s.note("A trip opens Q3 and pulls both gates low, without the processor.\n"
           "If Q3 fails shorted, only the hand switch stops the current.\n"
           "Stay within reach of it whenever the cell is connected.", title="Safety limit")
    p.rows(["pages"], ["how"])
