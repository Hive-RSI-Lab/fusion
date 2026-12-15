r"""Fits on a run log, standard library only.

- V-I: staircase points to $V = V_0 + R I + V_c (I/I_c)^n$. The baseline
  (offset and any joint resistance) comes from the points below half the top
  current, where the power-law term is far below a microvolt for n > 10. The
  rest is a straight-line fit of ln V against ln I.
- tau: each 1 kHz burst with a current step. In a no-insulation coil the
  field follows the current through a first-order lag (current shares the
  turn-to-turn path); B = g I_L + c is fitted for each tau and the best tau
  kept, giving tau, the field per amp g and the Hall offset c together.
- L and k: 10 Hz records in steady ramps. Each ramp's dI/dt comes from a
  straight line through its currents (the per-record didt is too noisy to
  regress on), its voltage from the mean, less the offset at rest. Then
  $V_{full} = L\,dI/dt$ through the origin, and $V_{full} = k V_{half}$.
"""

import math

from . import log as runlog


def _lstsq(rows, ys):
    """Least squares for a few unknowns by normal equations (Gauss-Jordan)."""
    m = len(rows[0])
    a = [[0.0] * (m + 1) for _ in range(m)]
    for r, y in zip(rows, ys):
        for i in range(m):
            for j in range(m):
                a[i][j] += r[i] * r[j]
            a[i][m] += r[i] * y
    for c in range(m):
        p = max(range(c, m), key=lambda r: abs(a[r][c]))
        if abs(a[p][c]) < 1e-300:
            raise ValueError("singular fit")
        a[c], a[p] = a[p], a[c]
        for r in range(m):
            if r != c:
                f = a[r][c] / a[c][c]
                for j in range(c, m + 1):
                    a[r][j] -= f * a[c][j]
    return [a[i][m] / a[i][i] for i in range(m)]


def _finite(*xs):
    return all(isinstance(x, (int, float)) and math.isfinite(x) for x in xs)


def fit_power_law(points, vc_uv, floor_uv=1.0):
    """points: [{"i": A, "v_uv": uV}, ...] from one staircase. vc_uv: the
    criterion voltage for this coil (1 uV/cm of tape). Returns a dict, or
    None when fewer than two points rise above the baseline by floor_uv."""
    pts = sorted((p["i"], p["v_uv"]) for p in points if _finite(p.get("i"), p.get("v_uv")))
    if len(pts) < 2:
        return None
    top = pts[-1][0]
    low = [p for p in pts if p[0] <= 0.5 * top]
    if len(low) >= 3:
        r_uv, v0 = _lstsq([(i, 1.0) for i, _ in low], [v for _, v in low])
    elif low:
        r_uv, v0 = 0.0, sorted(v for _, v in low)[len(low) // 2]
    else:
        r_uv, v0 = 0.0, 0.0
    rise = [(i, v - v0 - r_uv * i) for i, v in pts if i > 0]
    use = [(i, v) for i, v in rise if v > floor_uv]
    if len(use) < 2:
        return None
    n, b = _lstsq([(math.log(i), 1.0) for i, _ in use], [math.log(v) for _, v in use])
    if not n > 0:
        return None
    ic = math.exp((math.log(vc_uv) - b) / n)
    res = [math.log(v) - (n * math.log(i) + b) for i, v in use]
    out = {"ic_a": ic, "n": n, "v0_uv": v0, "r_nohm": r_uv * 1e3,
           "points": len(pts), "used": len(use),
           "rms_log": math.sqrt(sum(r * r for r in res) / len(res)),
           "extrapolated": max(v for _, v in use) < vc_uv, "ic_crossing_a": None}
    # The measured crossing, where two neighbouring points bracket Vc.
    for (i1, v1), (i2, v2) in zip(rise, rise[1:]):
        if v1 > 0 and v2 > 0 and v1 < vc_uv <= v2:
            f = math.log(vc_uv / v1) / math.log(v2 / v1)
            out["ic_crossing_a"] = i1 + f * (i2 - i1)
            break
    return out


def power_law_v(i, ic_a, n, vc_uv):
    return vc_uv * (i / ic_a) ** n


def bursts(lines, gap_ms=5):
    """Burst lines split into runs with no gap over gap_ms."""
    runs, cur, last = [], [], None
    for k, obj in lines:
        if k != "burst":
            continue
        if not _finite(obj.get("b"), obj.get("i"), obj.get("mt")):
            continue
        if last is not None and not 0 < obj["b"] - last <= gap_ms:
            runs.append(cur)
            cur = []
        cur.append(obj)
        last = obj["b"]
    if cur:
        runs.append(cur)
    return runs


def _lag_fit(run, tau_s):
    """B = g * I_L + c with I_L the current through a first-order lag of
    tau_s, settled at the first sample. Returns (rss, g, c)."""
    il, xs = run[0]["i"], []
    prev = run[0]
    for s in run:
        dt = (s["b"] - prev["b"]) / 1000.0
        if dt > 0:
            a = math.exp(-dt / tau_s) if tau_s > 0 else 0.0
            # Exact for a current that moves linearly between samples.
            w = (1.0 - a) * tau_s / dt if tau_s > 0 else 1.0
            il = a * il + (1.0 - w) * s["i"] + (w - a) * prev["i"]
        xs.append(il)
        prev = s
    ys = [s["mt"] for s in run]
    g, c = _lstsq([(x, 1.0) for x in xs], ys)
    return sum((y - g * x - c) ** 2 for x, y in zip(xs, ys)), g, c


def fit_tau(run, min_step_a=1.0, lo_ms=0.5, hi_ms=5000.0):
    """One burst run -> {"tau_ms", "g_mt_per_a", "c_mt", "rms_mt", ...}, or
    None if the current did not move by min_step_a (a heater pulse). The
    field is fitted to the lagged current for each tau on a log grid, then
    refined by golden-section search; "at_floor" means the field followed
    the current within lo_ms (an insulated coil)."""
    if len(run) < 50:
        return None
    cur = [s["i"] for s in run]
    if max(cur) - min(cur) < min_step_a:
        return None
    try:
        grid = [lo_ms * (hi_ms / lo_ms) ** (k / 60.0) for k in range(61)]
        rss = [_lag_fit(run, t / 1000.0)[0] for t in grid]
        k = min(range(len(grid)), key=rss.__getitem__)
        a = math.log(grid[max(k - 1, 0)])
        b = math.log(grid[min(k + 1, len(grid) - 1)])
        f = lambda x: _lag_fit(run, math.exp(x) / 1000.0)[0]
        r = (math.sqrt(5) - 1) / 2
        x1, x2 = b - r * (b - a), a + r * (b - a)
        f1, f2 = f(x1), f(x2)
        for _ in range(40):
            if f1 < f2:
                b, x2, f2 = x2, x1, f1
                x1 = b - r * (b - a)
                f1 = f(x1)
            else:
                a, x1, f1 = x1, x2, f2
                x2 = a + r * (b - a)
                f2 = f(x2)
        tau_ms = math.exp((a + b) / 2)
        res, g, c = _lag_fit(run, tau_ms / 1000.0)
    except ValueError:
        return None
    return {"tau_ms": tau_ms, "g_mt_per_a": g, "c_mt": c,
            "rms_mt": math.sqrt(res / len(run)), "at_floor": k == 0,
            "at_ceiling": k == len(grid) - 1,
            "from_a": cur[0], "to_a": cur[-1], "samples": len(run)}


def ramp_segments(records, min_len=5):
    """Runs of consecutive RAMP records moving one way, trimmed by one record
    at each end (the rate is still settling there)."""
    segs, cur = [], []
    for r in records:
        ok = (r.get("state") == "RAMP" and _finite(r.get("t"), r.get("i"), r.get("vf_uv"),
                                                   r.get("vh_uv"), r.get("target")))
        d = ok and (1 if r["target"] > r["i"] else -1)
        if cur and (not ok or d != cur[-1][0] or r["t"] - cur[-1][1]["t"] > 150):
            segs.append([x for _, x in cur])
            cur = []
        if ok:
            cur.append((d, r))
    if cur:
        segs.append([x for _, x in cur])
    return [s[1:-1] for s in segs if len(s) - 2 >= min_len]


def fit_l_k(records, max_i=None, tau_ms=0.0):
    """-> {"l_uh", "k", "v0_uv", "ramps"} or None. max_i keeps the fit below
    any resistive onset (default: no limit). tau_ms, for an NI coil, drops
    the first 4 tau of each ramp, while the voltage is still rising to
    L dI/dt (left in, it reads L about 15 % low on a 1 s ramp)."""
    rest = sorted(r["vf_uv"] for r in records
                  if r.get("state") in ("ARMED", "HOLD") and _finite(r.get("vf_uv"))
                  and abs(r.get("didt") or 0.0) < 2.0
                  and (max_i is None or abs(r.get("i") or 0.0) <= max_i))
    v0 = rest[len(rest) // 2] if rest else 0.0
    pts, half = [], []
    for seg in ramp_segments(records):
        if max_i is not None and max(abs(r["i"]) for r in seg) > max_i:
            continue
        seg = [r for r in seg if r["t"] - seg[0]["t"] >= 4.0 * tau_ms]
        if len(seg) < 3:
            continue
        try:
            slope, _ = _lstsq([(r["t"] / 1000.0, 1.0) for r in seg], [r["i"] for r in seg])
        except ValueError:
            continue
        if abs(slope) < 0.5:
            continue
        pts.append((slope, sum(r["vf_uv"] for r in seg) / len(seg) - v0))
        half += [(r["vh_uv"], r["vf_uv"] - v0) for r in seg]
    if not pts:
        return None
    l_uh = sum(d * v for d, v in pts) / sum(d * d for d, _ in pts)
    k = sum(h * f for h, f in half) / sum(h * h for h, _ in half)
    return {"l_uh": l_uh, "k": k, "v0_uv": v0, "ramps": len(pts)}


def summarise(path, vc_uv, floor_uv=1.0, max_i_lk=None):
    """Everything report needs from one log."""
    lines = runlog.read_log(path)
    recs = [o for k, o in lines if k == "record"]
    pts = [o for k, o in lines if k == "point"]
    # Point numbers restart at 0 with each staircase.
    stairs, cur = [], []
    for p in pts:
        if cur and p["pt"] <= cur[-1]["pt"]:
            stairs.append(cur)
            cur = []
        cur.append(p)
    if cur:
        stairs.append(cur)
    faults = []
    for p, r in zip([None] + recs, recs):
        if r.get("state") == "TRIP" and (p is None or p.get("state") != "TRIP"):
            faults.append((r["t"], r.get("fault")))
    ends = []
    for p, r in zip([None] + recs, recs):
        # "end" is sticky, so a test ends where "test" falls back to none.
        if p and p.get("test") not in (None, "none") and r.get("test") == "none":
            ends.append((r["t"], r.get("end")))
    taus = [f for f in (fit_tau(r) for r in bursts(lines)) if f]
    tau_ms = next((f["tau_ms"] for f in taus if not f["at_floor"]), None)
    if tau_ms is None:
        tau_ms = next((r["tau_ms"] for r in reversed(recs) if _finite(r.get("tau_ms"))), 0.0)
    currents = [r["i"] for r in recs if _finite(r.get("i"))]
    temps = [r["t_coil"] for r in recs if _finite(r.get("t_coil"))]
    return {
        "records": len(recs),
        "seconds": (recs[-1]["t"] - recs[0]["t"]) / 1000.0 if len(recs) > 1 else 0.0,
        "i_max": max(currents) if currents else None,
        "t_coil": (min(temps), max(temps)) if temps else None,
        "trips": faults,
        "ends": ends,
        "stairs": [(s, fit_power_law(s, vc_uv, floor_uv)) for s in stairs],
        "taus": taus,
        "tau_used_ms": tau_ms,
        "lk": fit_l_k(recs, max_i=max_i_lk, tau_ms=tau_ms),
        "cals": [o for k, o in lines if k == "cal"],
    }
