"""The Pirani gauge: volts to pascals, and what the gas does to it.

The gauge outputs U = log10(p / 1 Pa) + 3.5 volts for air (0.1 Pa is 2.5 V,
1 kPa is 6.5 V). Argon and helium change the heat loss, so the reading is
off above 10 Pa: argon reads low, helium a little high.

The gas model is the firmware's (gc_pirani_factor in gc_core.c), which the
sim's gauge uses too: true / reading is 1.6 for argon up to 10 Pa, rising
by 0.4 per decade of true pressure above it (about 2.6 at 3 kPa); 1.0 for
helium up to 10 Pa, falling by 0.1 per decade (about 0.75 at 3 kPa). The
firmware's p_pa field is the same correction, so it matches correction()
here. The slopes are a model: a second gauge measures the real ones.
"""

import math

# true / reading up to 10 Pa, the change per decade of true pressure above
# it, and the one-sigma relative uncertainty of the result.
MODEL = {"air": (1.0, 0.0, 0.1), "ar": (1.6, 0.4, 0.3), "he": (1.0, -0.1, 0.3)}
VALID_V = (2.2, 8.5)
FAULT_V = (0.5, 10.2)


def volts_to_pa(volts):
    """The air-calibrated reading."""
    return 10.0 ** (volts - 3.5)


def pa_to_volts(p_pa):
    return math.log10(max(p_pa, 1e-3)) + 3.5


def valid(volts):
    return VALID_V[0] <= volts <= VALID_V[1]


def faulty(volts):
    return volts < FAULT_V[0] or volts > FAULT_V[1]


def factor(gas, p_true_pa):
    """true / reading at a true pressure (the firmware's gc_pirani_factor)."""
    f0, per_decade, _ = MODEL[gas]
    x = math.log10(p_true_pa / 10.0) if p_true_pa > 10.0 else 0.0
    return f0 + per_decade * x


def correction(gas, p_reading_pa):
    """(factor, relative uncertainty) for a reading in this gas: the true
    pressure is reading * factor. Solves p = reading * factor(p) the way the
    firmware's gc_pirani_true does."""
    u = MODEL[gas][2]
    if p_reading_pa <= 0:
        return MODEL[gas][0], u
    p = p_reading_pa * factor(gas, p_reading_pa)
    for _ in range(20):
        p = p_reading_pa * factor(gas, p)
    return p / p_reading_pa, u


def true_pressure(gas, volts, p2_pa=None):
    """(pressure in Pa, relative uncertainty, note). A second gauge, when the
    record carries its reading, is the true pressure and needs no correction."""
    if p2_pa is not None:
        return p2_pa, 0.03, "gauge2"
    raw = volts_to_pa(volts)
    f, u = correction(gas, raw)
    note = "pirani_uncorrected" if gas != "air" and raw > 10.0 else "pirani"
    return raw * f, u, note
