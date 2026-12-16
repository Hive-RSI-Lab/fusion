"""From shots to the Paschen curve.

The formula V = B pd / (ln pd + c), c = ln A - ln ln(1 + 1/gamma), is linear in
the variables y = pd/V and x = ln pd:  y = x/B + c/B.  A straight-line fit
gives B and c. A and gamma enter only through c, so the curve cannot tell them
apart: the minimum is at pd = e exp(-c) and V = e B exp(-c) whatever gamma is.
A is reported for a gamma that is given (the table's by default), as
A = exp(c) ln(1 + 1/gamma). This is stated in the report.
"""

import math
import statistics

from . import gauge, paschen
from .log import read_log, read_meta

POINT_TOL = 0.12        # shots whose pressures differ by less than this are one point


def shots_from_log(entries, gas, gap_mm, use_gauge2=None):
    """The breakdowns of a log as dicts with the pressure and pd.

    entries: read_log() output. The pressure comes from the second gauge when
    the last record before the shot carries it, else from the Pirani volts of
    the shot line with the gas correction."""
    out = []
    last = {}
    for k, o in entries:
        if k == "record":
            last = o
        elif k == "shot" and o.get("end") == "breakdown" and o.get("vb") is not None:
            p2 = last.get("p2_pa")
            if use_gauge2 is False:
                p2 = None
            if o.get("pir_v") is not None:
                p, u, note = gauge.true_pressure(gas, o["pir_v"] * 1.0, p2)
            else:
                p, u, note = o["p_pa"], 0.1, "record"
            out.append({"shot": o.get("shot"), "p_pa": p, "u_rel": u, "note": note,
                        "vb": float(o["vb"]), "pd": paschen.pd_of(p, gap_mm)})
    return out


def group_points(shots, tol=POINT_TOL):
    """Shots at one pressure (within tol) become one point: the mean and the
    sample standard deviation of V_b."""
    groups = []
    for s in sorted(shots, key=lambda s: s["p_pa"]):
        if groups and s["p_pa"] <= groups[-1][-1]["p_pa"] * (1 + tol) and \
                s["p_pa"] <= groups[-1][0]["p_pa"] * (1 + 2 * tol):
            groups[-1].append(s)
        else:
            groups.append([s])
    pts = []
    for g in groups:
        vs = [s["vb"] for s in g]
        pts.append({
            "p_pa": statistics.fmean(s["p_pa"] for s in g),
            "pd": statistics.fmean(s["pd"] for s in g),
            "vb": statistics.fmean(vs),
            "sd": statistics.stdev(vs) if len(vs) > 1 else 0.0,
            "n": len(g),
            "note": g[0]["note"],
        })
    return pts


def _line_fit(xs, ys, ws):
    sw = sum(ws)
    mx = sum(w * x for w, x in zip(ws, xs)) / sw
    my = sum(w * y for w, y in zip(ws, ys)) / sw
    sxx = sum(w * (x - mx) ** 2 for w, x in zip(ws, xs))
    if sxx <= 0:
        raise ValueError("the points need at least two different pressures")
    sxy = sum(w * (x - mx) * (y - my) for w, x, y in zip(ws, xs, ys))
    slope = sxy / sxx
    return slope, my - slope * mx


def fit_paschen(points, gamma=None, gas="air", exclude_left=True):
    """Fit B and c to points (group_points output). Returns a dict with B, c,
    A (for gamma), gamma, pd_min, v_min, rms_pct, n_used, used (the points)."""
    pts = [p for p in points if p["pd"] > 0 and p["vb"] > 0]
    if len(pts) < 3:
        raise ValueError("a fit needs at least 3 pressures with a breakdown")
    if gamma is None:
        gamma = paschen.GASES[gas][2]
    used = pts
    for _ in range(2):
        xs = [math.log(p["pd"]) for p in used]
        ys = [p["pd"] / p["vb"] for p in used]
        ws = [(p["vb"] / p["pd"]) ** 2 for p in used]       # equal relative error
        slope, icpt = _line_fit(xs, ys, ws)
        if slope <= 0:
            raise ValueError("the points do not follow Paschen's law (V_b falls with pd)")
        b, c = 1.0 / slope, icpt / slope
        if not exclude_left:
            break
        pd_min = math.e * math.exp(-c)
        keep = [p for p in pts if p["pd"] >= 0.9 * pd_min]
        if len(keep) < 3 or len(keep) == len(used):
            break
        used = keep
    a = math.exp(c) * math.log(1.0 + 1.0 / gamma)
    pd_min = math.e * math.exp(-c)
    res = []
    for p in used:
        v = paschen.vb_pd(p["pd"], a, b, gamma)
        if v:
            res.append((v - p["vb"]) / p["vb"])
    return {"B": b, "c": c, "A": a, "gamma": gamma, "pd_min": pd_min,
            "v_min": math.e * b * math.exp(-c),
            "rms_pct": 100.0 * math.sqrt(sum(r * r for r in res) / len(res)) if res else None,
            "n_used": len(used), "used": used}


def measured_minimum(points):
    """The lowest point and a parabola through it and its neighbours, in
    (ln pd, V). Returns (pd, V) or None when the minimum is at an end."""
    pts = sorted((p for p in points if p["pd"] > 0), key=lambda p: p["pd"])
    if len(pts) < 3:
        return None
    i = min(range(len(pts)), key=lambda k: pts[k]["vb"])
    if i in (0, len(pts) - 1):
        return None
    x = [math.log(pts[k]["pd"]) for k in (i - 1, i, i + 1)]
    y = [pts[k]["vb"] for k in (i - 1, i, i + 1)]
    d = [(x[0] - x[1]) * (x[0] - x[2]), (x[1] - x[0]) * (x[1] - x[2]),
         (x[2] - x[0]) * (x[2] - x[1])]
    qa = sum(yy / dd for yy, dd in zip(y, d))
    qb = -sum(yy * (x[(k + 1) % 3] + x[(k + 2) % 3]) / dd
              for k, (yy, dd) in enumerate(zip(y, d)))
    if qa <= 0:
        return None
    xm = -qb / (2 * qa)
    if not x[0] <= xm <= x[2]:
        return None
    qc = y[0] - qa * x[0] ** 2 - qb * x[0]
    return math.exp(xm), qa * xm * xm + qb * xm + qc


def compare_chen(gas, pd_min, v_min):
    _, _, _, vc, pdc = paschen.GASES[gas]
    return {"v_min_chen": vc, "pd_min_chen": pdc,
            "v_min_pct": 100.0 * (v_min - vc) / vc,
            "pd_min_pct": 100.0 * (pd_min - pdc) / pdc}


# The decay runs with the dump relay open and the module shut down, so OUT
# discharges through the bleeder and both divider strings in parallel (DESIGN
# section 3). The values below are the built parts; a cfg record in the log
# replaces the ballast and divider ratios with the board's settings.
R_BLEEDER = 20e6
R_DIV_BOTTOM = 100e3            # the divider ratio times this is the string
DEFAULT_CFG = {"ballast": 204e3, "div_out": 2001.0, "div_anode": 2001.0}


def r_parallel(cfg=None):
    """Ohms across OUT during a decay: bleeder, OUT divider, and ballast plus
    the ANODE divider."""
    c = dict(DEFAULT_CFG)
    for k in c:
        if cfg and isinstance(cfg.get(k), (int, float)) and cfg[k] > 0:
            c[k] = float(cfg[k])
    g = (1.0 / R_BLEEDER + 1.0 / (c["div_out"] * R_DIV_BOTTOM)
         + 1.0 / (c["ballast"] + c["div_anode"] * R_DIV_BOTTOM))
    return 1.0 / g


def fit_decay(entries, v_floor=20.0, cfg=None):
    """tau and C from the 1 kHz burst of a decay.

    The charge leaves through R_parallel (bleeder and dividers, see
    r_parallel) and, when something is on the anode (the bring-up dummy load,
    a glow), through the ballast as the logged gap current. C is the charge
    that left divided by the voltage it fell: OUT is a straight line in
    Q(t) = integral of (OUT / R_parallel + I_gap) dt, of slope -1/C. With no
    gap current this is tau / R_parallel. tau is the fit of ln OUT in t.
    The last cfg record before the burst gives the calibration unless cfg is
    passed. Returns None when there is no decay in the log."""
    ts, vs, ims = [], [], []
    seen_cfg = None
    for k, o in entries:
        if k == "cfg" and not ts:
            seen_cfg = o
        elif k == "burst" and o.get("out") is not None:
            ts.append(o["b"] / 1000.0)
            vs.append(o["out"])
            i = o.get("i_ma")
            ims.append(i / 1000.0 if isinstance(i, (int, float)) else 0.0)
    if not vs:
        return None
    peak = max(range(len(vs)), key=lambda i: vs[i])
    keep = [i for i in range(peak, len(vs)) if vs[i] >= v_floor]
    if len(keep) < 5:
        return None
    slope, _ = _line_fit([ts[i] for i in keep], [math.log(vs[i]) for i in keep],
                         [1.0] * len(keep))
    if slope >= 0:
        return None
    r_par = r_parallel(cfg if cfg is not None else seen_cfg)
    qs, q = [0.0], 0.0
    for j in range(1, len(keep)):
        a, b = keep[j - 1], keep[j]
        q += 0.5 * (vs[a] / r_par + ims[a] + vs[b] / r_par + ims[b]) * (ts[b] - ts[a])
        qs.append(q)
    k_q, _ = _line_fit(qs, [vs[i] for i in keep], [1.0] * len(keep))
    if k_q >= 0:
        return None
    i_max = max(ims[i] for i in keep)
    return {"tau_ms": -1000.0 / slope, "c_nf": -1e9 / k_q, "r_par_mohm": r_par / 1e6,
            "i_gap_max_ma": i_max * 1000.0, "n": len(keep)}


def analyse(path, gas=None, gap_mm=None):
    """Everything the report needs from a run log."""
    entries = read_log(path)
    meta = read_meta(path)
    gas = gas or meta.get("gas") or "air"
    gap = gap_mm or meta.get("gap_mm")
    if not gap:
        raise ValueError("the log has no gap: pass --gap MM or log it with meta")
    shots = shots_from_log(entries, gas, float(gap))
    pts = group_points(shots)
    out = {"gas": gas, "gap_mm": float(gap), "shots": shots, "points": pts,
           "fit": None, "minimum": measured_minimum(pts), "decay": fit_decay(entries)}
    if len(pts) >= 3:
        out["fit"] = fit_paschen(pts, gas=gas)
    return out
