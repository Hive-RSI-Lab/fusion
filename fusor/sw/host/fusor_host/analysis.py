"""Turns run logs into count windows and a verdict.

Three kinds of counting window, taken from the telemetry:
  signal      state RUN, deuterium
  control     state RUN, light hydrogen: same voltage, current, interference
              and X-rays, no D-D neutrons
  background  high voltage off
The control only counts as a control if its mean voltage, current and pressure
match the signal's (MATCH). Logged "kv" is the multiplier top.
Controller time (the record's "t") is used for all durations.
"""

import json
from dataclasses import dataclass, field

from . import stats

MAX_GAP_S = 0.35        # a longer hole in the telemetry is not counted
ARC_VETO_S = 1.0        # dropped on each side of an arc (interference)
SETTLE_S = 2.0          # dropped after entering a window
BIN_S = 10.0            # bins for the dispersion test
MIN_SIGNAL_COUNTS = 10
MIN_SIGNAL_LIVE_S = 60.0
MIN_BACKGROUND_LIVE_S = 300.0
DISPERSION_P_MIN = 1e-3
# Control mean against signal mean, as a fraction of the signal's.
MATCH = {"kv": 0.05, "ma": 0.10, "mtorr": 0.10}
_FIELD = {"kv": "kv", "ma": "ma", "mtorr": "p2"}
_UNIT = {"kv": "kV", "ma": "mA", "mtorr": "mTorr"}


@dataclass
class Window:
    n: int = 0
    live: float = 0.0
    bins: list = field(default_factory=list)
    _bin_n: int = 0
    _bin_t: float = 0.0
    _sum: dict = field(default_factory=dict)     # value * time
    _time: dict = field(default_factory=dict)    # time with a readable value
    _sq: dict = field(default_factory=dict)      # value squared * time

    def add(self, n, dt, rec=None):
        for name, key in _FIELD.items():
            if rec is not None and rec.get(key) is not None:
                self._sum[name] = self._sum.get(name, 0.0) + rec[key] * dt
                self._time[name] = self._time.get(name, 0.0) + dt
                self._sq[name] = self._sq.get(name, 0.0) + rec[key] ** 2 * dt
        self.n += n
        self.live += dt
        self._bin_n += n
        self._bin_t += dt
        if self._bin_t >= BIN_S - 1e-6:
            self.bins.append(self._bin_n * BIN_S / self._bin_t)
            self._bin_n, self._bin_t = 0, 0.0

    def mean(self, name):
        """Time-weighted mean of "kv", "ma" or "mtorr"; None if never readable."""
        t = self._time.get(name)
        return self._sum[name] / t if t else None

    def spread(self, name):
        """Time-weighted standard deviation; None if never readable."""
        mean = self.mean(name)
        if mean is None:
            return None
        return max(0.0, self._sq[name] / self._time[name] - mean * mean) ** 0.5

    @property
    def rate(self):
        return self.n / self.live if self.live else 0.0


def read_log(path, gas=None):
    """Yield (record, gas, stream_id). Accepts the logger's files and the bare
    record lines of the simulator. A "meta" line changes the gas from there on."""
    stream = 0
    last_t = None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if not isinstance(obj, dict):
                continue
            if isinstance(obj.get("meta"), dict):
                gas = obj["meta"].get("gas", gas)
                continue
            if "t" not in obj or "state" not in obj:
                continue
            if last_t is not None and obj["t"] < last_t:
                stream += 1             # the controller restarted
            last_t = obj["t"]
            yield obj, gas, stream


def check_label(path, gas):
    """A gas given by hand for one log must not contradict the log itself."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if isinstance(obj, dict) and isinstance(obj.get("meta"), dict):
                said = obj["meta"].get("gas")
                if said and said != gas:
                    raise ValueError(f"{path} is labelled {gas} here but the log says {said}")


def _kind(rec, gas, min_kv):
    # kv is null while the reading is invalid (K1 off or just pulled in). K1
    # off is itself proof that HV is off; K1 just pulled in proves nothing.
    kv = rec["kv"]
    if rec["state"] == "RUN" and rec["hv"]:
        if min_kv is not None and (kv is None or kv < min_kv):
            return None
        return {"d2": "signal", "h2": "control"}.get(gas)
    if rec["hv"] or rec["state"] == "FAULT":
        return None
    if kv is not None and kv < 1.0:
        return "background"
    # K1 off (HV_ENABLE low too): the inverter has no 12 V, so HV is off by
    # construction even though HV_MON is not a reading then.
    if kv is None and rec.get("k1") == 0:
        return "background"
    return None


def windows(path_gas_pairs, min_kv=None, counter="n_tot"):
    """Sum counts and live time per window kind over one or more logs.
    path_gas_pairs: [(path, default_gas)]."""
    out = {k: Window() for k in ("signal", "control", "background")}
    for path, gas in path_gas_pairs:
        rows = list(read_log(path, gas))
        arcs_at = [(s, r["t"] / 1000.0) for (p, _, _), (r, _, s) in
                   zip(rows, rows[1:]) if r["arcs"] > p["arcs"]]
        since = None
        for (prev, pgas, pstream), (rec, rgas, stream) in zip(rows, rows[1:]):
            t0, t1 = prev["t"] / 1000.0, rec["t"] / 1000.0
            kind = _kind(rec, rgas, min_kv)
            if stream != pstream or _kind(prev, pgas, min_kv) != kind:
                kind, since = None, None
            if kind is None:
                continue
            if since is None:
                since = t0
            dt, n = t1 - t0, rec[counter] - prev[counter]
            if dt <= 0 or dt > MAX_GAP_S or n < 0 or t0 - since < SETTLE_S:
                continue
            if any(s == stream and t1 > a - ARC_VETO_S and t0 < a + ARC_VETO_S
                   for s, a in arcs_at):
                continue
            out[kind].add(n, dt, rec)
    return out


def judge(w):
    """The rule for saying a neutron rate above background has been measured.

    MEASURED needs every one of:
      1. signal live time >= 60 s, background >= 300 s, >= 10 signal counts
      2. signal over background at >= 5 sigma (exact binomial test)
      3. a hydrogen control run at least as long as the signal run
      4. signal over control at >= 5 sigma
      5. control not above background at 3 sigma
      6. control at the same mean voltage, current and pressure as the signal,
         and both runs holding them steady (standard deviation within MATCH), so
         that equal means cannot hide different excursions
      7. counts in all three windows scatter no more than Poisson allows
    CANDIDATE: at least 3 sigma over background, but something above is missing.
    NOT_DETECTED: less than that.
    """
    s, c, b = w["signal"], w["control"], w["background"]
    r = {
        "counts": {k: v.n for k, v in w.items()},
        "live_s": {k: round(v.live, 1) for k, v in w.items()},
        "cps": {k: v.rate for k, v in w.items()},
    }
    missing = []
    if s.live < MIN_SIGNAL_LIVE_S:
        missing.append(f"signal live time {s.live:.0f} s < {MIN_SIGNAL_LIVE_S:.0f} s")
    if b.live < MIN_BACKGROUND_LIVE_S:
        missing.append(f"background live time {b.live:.0f} s < {MIN_BACKGROUND_LIVE_S:.0f} s")
    if s.n < MIN_SIGNAL_COUNTS:
        missing.append(f"only {s.n} signal counts (< {MIN_SIGNAL_COUNTS})")

    p_bg = stats.p_excess(s.n, s.live, b.n, b.live)
    r["sigma_vs_background"] = stats.sigma_of_p(p_bg)
    r["li_ma_vs_background"] = stats.li_ma(s.n, s.live, b.n, b.live)
    if s.live and b.live:
        r["net_cps"], r["net_cps_err"] = stats.net_rate(s.n, s.live, b.n, b.live)
    if p_bg > stats.P_5SIGMA:
        missing.append("signal over background is below 5 sigma")

    if c.live == 0:
        missing.append("no hydrogen control run")
    else:
        p_sc = stats.p_excess(s.n, s.live, c.n, c.live)
        p_cb = stats.p_excess(c.n, c.live, b.n, b.live)
        r["sigma_vs_control"] = stats.sigma_of_p(p_sc)
        r["sigma_control_vs_background"] = stats.sigma_of_p(p_cb)
        if c.live < s.live:
            missing.append("control run is shorter than the signal run")
        if p_sc > stats.P_5SIGMA:
            missing.append("signal over control is below 5 sigma")
        if p_cb < stats.P_3SIGMA:
            missing.append("control is above background: interference or X-ray pickup")

    r["operating_point"] = {k: {n: w[k].mean(n) for n in MATCH}
                            for k in ("signal", "control")}
    if s.live and c.live:
        for name, tol in MATCH.items():
            a, z = s.mean(name), c.mean(name)
            unit = _UNIT[name]
            if a is None or z is None:
                missing.append(f"{unit} not readable, so the control cannot be matched")
            elif abs(z - a) > tol * abs(a):
                missing.append(f"control ran at {z:.1f} {unit} and the signal at {a:.1f} {unit}:"
                               " not the same operating point")

    for kind, v in (("signal", s), ("control", c)):
        for name, tol in MATCH.items():
            mean, spread = v.mean(name), v.spread(name)
            if mean is not None and spread > tol * abs(mean):
                missing.append(f"{kind} run was not steady: {mean:.1f} ± {spread:.1f}"
                               f" {_UNIT[name]}")

    for name, v in w.items():
        ratio, p = stats.dispersion_p(v.bins)
        r.setdefault("dispersion", {})[name] = ratio
        if p < DISPERSION_P_MIN:
            missing.append(f"{name} counts are not Poisson (variance/mean {ratio:.1f}):"
                           " interference or a moving operating point")

    if not missing:
        r["verdict"] = "MEASURED"
    elif s.n and p_bg <= stats.P_3SIGMA:
        r["verdict"] = "CANDIDATE"
    else:
        r["verdict"] = "NOT_DETECTED"
    r["missing"] = missing
    return r


def analyse(path_gas_pairs, min_kv=None):
    return judge(windows(path_gas_pairs, min_kv))
