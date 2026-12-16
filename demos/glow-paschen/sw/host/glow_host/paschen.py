"""Paschen's law and the table in DESIGN.md section 1.

  V_b = B pd / (ln(A pd) - ln ln(1 + 1/gamma))

pd is in Torr cm (1 Torr = 133.322 Pa), A in 1/(Torr cm), B in V/(Torr cm).
"""

import math

PA_PER_TORR = 133.322
LIMIT_V = 2000.0        # what the module can deliver

# gas -> (A, B, gamma, Chen's V_min, Chen's pd_min); gamma is set so that the
# model's minimum lands at Chen's pd_min.
GASES = {
    "air": (15.0, 365.0, 0.046, 327.0, 0.567),
    "ar": (12.0, 180.0, 0.019, 137.0, 0.9),
    "he": (3.0, 34.0, 0.012, 156.0, 4.0),
}
GAS_NAMES = {"air": "Air", "ar": "Argon", "he": "Helium"}


def constants(gas):
    a, b, g, _, _ = GASES[gas]
    return {"A": a, "B": b, "gamma": g}


def pd_of(p_pa, gap_mm):
    """Pressure times gap in Torr cm."""
    return p_pa / PA_PER_TORR * (gap_mm / 10.0)


def ln_term(gamma):
    return math.log(math.log(1.0 + 1.0 / gamma))


def vb_pd(pd, a, b, gamma):
    """Breakdown voltage at pd, or None where the formula has none (the
    denominator is not positive)."""
    if pd <= 0:
        return None
    den = math.log(a * pd) - ln_term(gamma)
    if den <= 0.05:
        return None
    return b * pd / den


def vb(gas, p_pa, gap_mm):
    a, b, g, _, _ = GASES[gas]
    return vb_pd(pd_of(p_pa, gap_mm), a, b, g)


def minimum(a, b, gamma):
    """(pd_min, V_min) of the formula."""
    pd = math.e * math.log(1.0 + 1.0 / gamma) / a
    return pd, math.e * b * math.log(1.0 + 1.0 / gamma) / a


def pd_min_pa(gas, gap_mm):
    a, b, g, _, _ = GASES[gas]
    pd = minimum(a, b, g)[0]
    return pd / (gap_mm / 10.0) * PA_PER_TORR


# The rows of the table: gas, gap in mm.
TABLE_ROWS = (("air", 10), ("air", 20), ("ar", 10), ("ar", 20), ("he", 10), ("he", 20))
TABLE_PA = (10, 30, 100, 300, 1000, 3000)


def table():
    """[(label, [volts or None for 'above 2 kV' ...], minimum_pa)]"""
    rows = []
    for gas, gap in TABLE_ROWS:
        vals = []
        for p in TABLE_PA:
            v = vb(gas, p, gap)
            vals.append(None if v is None or v > LIMIT_V else v)
        rows.append((f"{GAS_NAMES[gas]}, {gap} mm", vals, pd_min_pa(gas, gap)))
    return rows


def table_text():
    head = "Gas, gap      " + "".join(f"{p:>7} Pa" for p in TABLE_PA) + "   Minimum at"
    lines = [head]
    for label, vals, pmin in table():
        cells = "".join(f"{'-':>10}" if v is None else f"{round(v, -1):>10.0f}" for v in vals)
        lines.append(f"{label:<14}{cells}   {pmin:.0f} Pa")
    lines.append("- means above 2 kV (or no breakdown in the formula)")
    return "\n".join(lines)
