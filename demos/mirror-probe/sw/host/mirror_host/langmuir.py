"""One I-V sweep to Vf, ion saturation, Te, Vp, n (DESIGN section 6).

Sign convention is the board's: electron current into the probe is positive,
so the ion branch is negative. Voltages in volts, currents in amperes.
"""

import math

E = 1.602176634e-19
ME = 9.1093837e-31
AMU = 1.66053907e-27

GAS_AMU = {"ar": 39.948, "he": 4.0026, "h2": 2.016, "n2": 28.014}

TIP_AREA_M2 = 3.2e-6    # 0.25 mm tungsten, 4 mm exposed: pi*d*L plus the end
ION_FIT_V = 20.0        # the most negative 20 V give the ion line
SMOOTH_V = 1.5          # width of the dI/dV smoothing


class FitError(Exception):
    pass


class Fit:
    """The result of one sweep. Fields that could not be found are None."""

    FIELDS = ("vf", "i_is_a", "te_ev", "te_err_ev", "vp", "vp_int", "i_es_a",
              "n_is_m3", "n_e_m3", "te_lo_v", "te_hi_v", "te_points")

    def __init__(self):
        for k in self.FIELDS:
            setattr(self, k, None)
        self.flags = []
        self.ion_line = None          # (a, b): i = a + b v
        self.te_line = None           # (a, b): ln ie = a + b v
        self.sat_line = None          # (c0, c1): ie = c0 + c1 v

    def as_dict(self):
        d = {k: getattr(self, k) for k in self.FIELDS}
        d["flags"] = list(self.flags)
        return d


def ion_mass_kg(gas):
    try:
        return GAS_AMU[gas.lower()] * AMU
    except KeyError:
        raise FitError(f"unknown gas {gas!r}; use one of {sorted(GAS_AMU)}")


def vp_minus_vf_over_te(gas):
    """Vp - Vf in units of Te: 0.5 ln(M / 2 pi me), about 4.7 for argon."""
    return 0.5 * math.log(ion_mass_kg(gas) / (2 * math.pi * ME))


def i_is_expected_a(n_m3, te_ev, gas="ar", area=TIP_AREA_M2):
    return 0.61 * n_m3 * E * area * math.sqrt(te_ev * E / ion_mass_kg(gas))


def i_es_expected_a(n_m3, te_ev, area=TIP_AREA_M2):
    return 0.25 * n_m3 * E * area * math.sqrt(8 * te_ev * E / (math.pi * ME))


def moving_average(y, w):
    """Centred, with the window shrinking at the ends. w is forced odd."""
    w = max(1, int(w)) | 1
    h = w // 2
    out = []
    for k in range(len(y)):
        lo, hi = max(0, k - h), min(len(y), k + h + 1)
        out.append(sum(y[lo:hi]) / (hi - lo))
    return out


def linfit(x, y, w=None):
    """Weighted least squares y = a + b x. Returns (a, b, se_b, n)."""
    n = len(x)
    if n < 2:
        raise FitError("too few points for a line")
    if w is None:
        w = [1.0] * n
    sw = sum(w)
    mx = sum(wi * xi for wi, xi in zip(w, x)) / sw
    my = sum(wi * yi for wi, yi in zip(w, y)) / sw
    sxx = sum(wi * (xi - mx) ** 2 for wi, xi in zip(w, x))
    if sxx <= 0:
        raise FitError("degenerate line fit")
    sxy = sum(wi * (xi - mx) * (yi - my) for wi, xi, yi in zip(w, x, y))
    b = sxy / sxx
    a = my - b * mx
    if n > 2:
        s2 = sum(wi * (yi - a - b * xi) ** 2 for wi, xi, yi in zip(w, x, y)) / (n - 2)
        se = math.sqrt(max(s2, 0.0) / sxx)
    else:
        se = float("nan")
    return a, b, se, n


def _first_crossing(v, i):
    for k in range(len(v) - 1):
        if i[k] <= 0.0 < i[k + 1]:
            f = -i[k] / (i[k + 1] - i[k])
            return v[k] + f * (v[k + 1] - v[k])
    return None


def _peak(v, d, lo_k, hi_k):
    k = max(range(lo_k, hi_k), key=lambda j: d[j])
    if 0 < k < len(d) - 1:
        y0, y1, y2 = d[k - 1], d[k], d[k + 1]
        den = y0 - 2 * y1 + y2
        if den < 0:
            shift = 0.5 * (y0 - y2) / den
            if abs(shift) < 1:
                return v[k] + shift * (v[k + 1] - v[k]), k
    return v[k], k


def analyse(v, i, gas="ar", area=TIP_AREA_M2, b_mt=None, te_assumed=None):
    """Fit one sweep. v ascending (volts), i amperes (electron positive).

    b_mt     field at the probe in mT: Te is then reported only where the
             electron gyroradius is above the tip radius (DESIGN section 1)
    te_assumed  Te to use for n where the field makes the fitted one unusable
    """
    from . import field

    if len(v) != len(i) or len(v) < 20:
        raise FitError("need at least 20 points")
    mass = ion_mass_kg(gas)
    fit = Fit()
    dv = (v[-1] - v[0]) / (len(v) - 1)
    if dv <= 0:
        raise FitError("voltages must ascend")
    sm = moving_average(i, 5)

    # floating potential: the zero crossing of the lightly smoothed curve
    vf = _first_crossing(v, sm)
    if vf is None:
        raise FitError("current never crosses zero: no floating potential")
    fit.vf = vf

    # ion line from the most negative 20 V
    sel = [k for k in range(len(v)) if v[k] <= v[0] + ION_FIT_V and v[k] < vf]
    if len(sel) < 5:
        raise FitError("no ion branch below the floating potential")
    a, b, _, _ = linfit([v[k] for k in sel], [i[k] for k in sel])
    fit.ion_line = (a, b)
    i_is = -(a + b * vf)
    fit.i_is_a = i_is
    if i_is <= 0:
        raise FitError("ion saturation current is not negative")
    ie = [i[k] - (a + b * v[k]) for k in range(len(v))]
    sigma = math.sqrt(sum((i[k] - a - b * v[k]) ** 2 for k in sel) / max(len(sel) - 2, 1))

    # plasma potential: the peak of the smoothed dI/dV above Vf
    w = int(round(SMOOTH_V / dv)) | 1
    s2 = moving_average(i, max(w, 3))
    d = [0.0] * len(v)
    for k in range(1, len(v) - 1):
        d[k] = (s2[k + 1] - s2[k - 1]) / (v[k + 1] - v[k - 1])
    kf = max(1, next(k for k in range(len(v)) if v[k] >= vf))
    if kf >= len(v) - 3:
        raise FitError("floating potential at the end of the sweep")
    vp, kp = _peak(v, d, kf, len(v) - 1)
    if kp >= len(v) - 2:
        fit.flags.append("no_knee")      # the sweep ended before the knee
        vp = None
    fit.vp = vp

    k_ratio = vp_minus_vf_over_te(gas)
    top = vp if vp is not None else v[-1]
    te0 = max((top - vf) / k_ratio, 0.3)

    # Te: weighted line fit to ln Ie between Vf and the knee
    lo, hi = vf + 0.5 * te0, top - (te0 if vp is not None else 0.0)
    pts = [k for k in range(len(v))
           if lo <= v[k] <= hi and ie[k] > max(3 * sigma, 1e-12)]
    if len(pts) < 5:
        fit.flags.append("te_failed")
    else:
        x = [v[k] for k in pts]
        y = [math.log(ie[k]) for k in pts]
        wt = [ie[k] ** 2 for k in pts]
        ta, tb, se, _ = linfit(x, y, wt)
        if tb <= 0:
            fit.flags.append("te_failed")
        else:
            fit.te_line = (ta, tb)
            fit.te_ev = 1.0 / tb
            fit.te_err_ev = se / tb ** 2 if se == se else None
            fit.te_lo_v, fit.te_hi_v, fit.te_points = lo, hi, len(pts)

    # electron saturation and the second estimate of Vp
    if vp is not None:
        sat = [k for k in range(len(v)) if v[k] >= vp + 1.0]
        if len(sat) >= 4:
            c0, c1, _, _ = linfit([v[k] for k in sat], [ie[k] for k in sat])
            fit.sat_line = (c0, c1)
            fit.i_es_a = c0 + c1 * vp
        else:
            k0 = min(range(len(v)), key=lambda j: abs(v[j] - vp))
            fit.i_es_a = sum(ie[max(0, k0 - 1):k0 + 2]) / len(ie[max(0, k0 - 1):k0 + 2])
        if fit.te_line and fit.sat_line:
            f = lambda x: math.exp(fit.te_line[0] + fit.te_line[1] * x) - \
                (fit.sat_line[0] + fit.sat_line[1] * x)
            xa, xb = vf, v[-1]
            if f(xa) < 0 < f(xb):
                for _ in range(60):
                    xm = 0.5 * (xa + xb)
                    if f(xm) < 0:
                        xa = xm
                    else:
                        xb = xm
                fit.vp_int = 0.5 * (xa + xb)
                te = fit.te_ev or te0
                if abs(fit.vp_int - vp) > max(2.0, te):
                    fit.flags.append("vp_disagree")

    # field: is the electron side usable at this position?
    magnetised = False
    if b_mt is not None:
        te_probe = fit.te_ev if fit.te_ev else te0
        magnetised = not field.te_usable(te_probe, b_mt)
        if magnetised:
            fit.flags.append("magnetised")
        # Along B the alumina sleeve upstream of the tip shades part of the
        # flux tube the electrons arrive on, so the electron side is only
        # indicative with the magnets on; the ion side is not shaded.
        if b_mt > 0:
            fit.flags.append("e_shadowed")

    # densities
    te_n = fit.te_ev
    if magnetised or te_n is None:
        if te_assumed is not None:
            te_n = te_assumed
            fit.flags.append("te_assumed")
        elif te_n is None:
            te_n = te0
            fit.flags.append("te_assumed")
    if te_n:
        fit.n_is_m3 = i_is / (0.61 * E * area * math.sqrt(te_n * E / mass))
        if fit.i_es_a and fit.i_es_a > 0 and fit.te_ev:
            fit.n_e_m3 = fit.i_es_a / (0.25 * E * area *
                                       math.sqrt(8 * fit.te_ev * E / (math.pi * ME)))
    if magnetised:
        fit.flags.append("ne_cut")
    # the ion line reaches into the transition region: I_is reads high
    if fit.te_ev and vf - (v[0] + ION_FIT_V) < 3.0 * fit.te_ev:
        fit.flags.append("ion_window")
    # the two densities should agree within a factor 2 (the sheath is thick
    # next to a 0.125 mm tip, so a factor 2-3 is the honest error on either)
    if fit.n_is_m3 and fit.n_e_m3 and fit.n_is_m3 > 0:
        r = fit.n_e_m3 / fit.n_is_m3
        if r > 2.0 or r < 0.5:
            fit.flags.append("n_disagree")
    return fit
