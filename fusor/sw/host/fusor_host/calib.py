"""Calibration of the He-3 channel and bubble-detector entries.

The He-3 calibration is one number for one geometry: counts per second per
source neutron per second. Move the tube, the moderator or the chamber and it
has to be measured again.
"""

import json
import math
from datetime import datetime, timezone

# Ambient dose equivalent per unit fluence, H*(10)/Phi, at 2.51 MeV:
# IAEA Technical Reports Series 403, table 2.III (from ICRP 74).
H10_PER_FLUENCE_PSV_CM2 = 413.0


MAX_EFFICIENCY_REL_ERR = 0.5


def poisson_upper(n, confidence=0.95):
    """The largest mean that still gives n or fewer counts (1 - confidence) of
    the time. 3.0 for n = 0 at 95 %."""
    def cdf(mu):
        term = total = math.exp(-mu)
        for k in range(1, n + 1):
            term *= mu / k
            total += term
        return total

    lo, hi = 0.0, n + 10.0 + 5.0 * math.sqrt(n + 1)
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) > 1 - confidence else (lo, mid)
    return hi


def bubble_source_rate(bubbles, bubbles_per_usv, distance_cm, seconds,
                       sensitivity_rel_err=0.20, background_bubbles=0):
    """Neutrons per second from the source, from a bubble detector reading.

    bubbles_per_usv is printed on the detector. sensitivity_rel_err is its
    calibration uncertainty; 0.20 is an assumption, use the certificate's.
    The answer treats the source as a point and ignores room scatter and
    chamber-wall shadowing, so read it as an estimate, good to tens of percent.
    background_bubbles: what an exposure of the same length gives with HV off.
    With nothing above that background there is no rate, only a 95 % upper
    limit ("upper_limit_n_per_s"; the sensitivity error is not in it).
    """
    if (bubbles < 0 or background_bubbles < 0 or bubbles_per_usv <= 0
            or distance_cm <= 0 or seconds <= 0):
        raise ValueError("bubbles >= 0; sensitivity, distance and time > 0")

    def rate_of(count):
        dose = count / bubbles_per_usv
        fluence = dose * 1e6 / H10_PER_FLUENCE_PSV_CM2
        return dose, fluence, fluence * 4.0 * math.pi * distance_cm ** 2 / seconds

    net = bubbles - background_bubbles
    dose_usv, fluence, rate = rate_of(max(net, 0))
    out = {"bubbles": bubbles, "background_bubbles": background_bubbles,
           "dose_usv": dose_usv, "fluence_cm2": fluence, "seconds": seconds,
           "source_n_per_s": None, "source_n_per_s_err": None}
    if net <= 0:
        out["upper_limit_n_per_s"] = rate_of(poisson_upper(bubbles))[2]
        return out
    rel = math.sqrt((bubbles + background_bubbles) / net ** 2
                    + sensitivity_rel_err ** 2)
    out.update(source_n_per_s=rate, source_n_per_s_err=rate * rel)
    return out


def efficiency(net_cps, net_cps_err, source_n_per_s, source_err):
    """Counts per source neutron, with the two errors added in quadrature."""
    if net_cps <= 0 or source_n_per_s <= 0:
        raise ValueError("needs a positive net rate and source rate")
    eff = net_cps / source_n_per_s
    rel = math.hypot(net_cps_err / net_cps, source_err / source_n_per_s)
    if rel > MAX_EFFICIENCY_REL_ERR:
        raise ValueError(f"the efficiency would be uncertain by {100 * rel:.0f} %"
                         f" (limit {100 * MAX_EFFICIENCY_REL_ERR:.0f} %):"
                         " collect more counts or bubbles")
    return {"efficiency": eff, "efficiency_err": eff * rel}


def source_rate(net_cps, net_cps_err, eff, eff_err):
    if eff <= 0:
        raise ValueError("efficiency must be > 0")
    rate = net_cps / eff
    err = math.hypot(net_cps_err / eff, rate * eff_err / eff)
    return {"source_n_per_s": rate, "source_n_per_s_err": err}


def dead_time_correct(measured_cps, dead_s):
    """Non-paralysable dead time."""
    live = 1.0 - measured_cps * dead_s
    if live <= 0:
        raise ValueError("rate saturates this dead time")
    return measured_cps / live


def plateau(points, max_slope_pct_per_100v=10.0, min_points=3):
    """Find the He-3 tube's counting plateau.

    points: [(volts, counts, seconds)] from a bias scan with a fixed source.
    Returns the widest run of voltages over which the fitted rate changes by no
    more than max_slope_pct_per_100v, with the operating voltage at its lower
    third (less gas gain, longer tube life), or None.
    """
    pts = sorted((float(v), c / t) for v, c, t in points if t > 0)
    best = None
    for i in range(len(pts)):
        for j in range(i + min_points, len(pts) + 1):
            xs, ys = zip(*pts[i:j])
            mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
            sxx = sum((x - mx) ** 2 for x in xs)
            if my <= 0 or sxx == 0:
                continue
            slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
            pct = abs(slope) * 100.0 / my * 100.0
            fits = all(abs(y - (my + slope * (x - mx))) <= 0.15 * my
                       for x, y in zip(xs, ys))
            width = xs[-1] - xs[0]
            if fits and pct <= max_slope_pct_per_100v and (
                    best is None or width > best["to_v"] - best["from_v"]):
                best = {"from_v": xs[0], "to_v": xs[-1], "cps": my,
                        "slope_pct_per_100v": pct,
                        "operate_v": xs[0] + width / 3.0}
    return best


def append_entry(path, kind, data):
    """Add one dated calibration or bubble entry to a JSON-lines notebook."""
    entry = {"when": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "kind": kind, **data}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def read_entries(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    except FileNotFoundError:
        return []


def latest(path, kind):
    found = [e for e in read_entries(path) if e.get("kind") == kind]
    return found[-1] if found else None
