"""Run logs: one JSON object per line, as the board sent it plus host time.

  {"t":..,"state":..,...,"host_t":..}       10 Hz record
  {"b":ms,"out":..,"an":..,...}             1 kHz burst (breakdown, decay)
  {"shot":n,"end":..,"vb":..,...}           the end of a shot
  {"glow":1,"end":..,...}                   the end of a glow
  {"fill":1,"end":..,"p_pa":..}             the end of a fill
  {"decay":1,"end":..,"v":..,"t_s":..}      the end of a decay
  {"cfg":1,...}                             the settings, after status
  {"reply":..,"ok":..,"err":..}             the answer to a command
  {"tx":"..."}                              what the host sent (not pings)
  {"meta":{"gas":..,"gap_mm":..}}           what only the operator knows
  {"raw":"..."}                             anything else (boot messages)
"""

import csv
import json
import time

KINDS = (("shot", "shot"), ("glow", "glow"), ("fill", "fill"), ("decay", "decay"),
         ("cfg", "cfg"), ("reply", "reply"))


def kind(obj):
    """Which kind of board line a parsed object is, or None."""
    if "t" in obj and "state" in obj:
        return "record"
    if "b" in obj:
        return "burst"
    for key, name in KINDS:
        if key in obj:
            return name
    return None


class RunLog:
    def __init__(self, path):
        self.path = path
        self.f = open(path, "a", encoding="utf-8")

    def _write(self, obj):
        obj["host_t"] = round(time.time(), 3)
        self.f.write(json.dumps(obj, separators=(",", ":")) + "\n")
        self.f.flush()
        return obj

    def meta(self, **kw):
        return self._write({"meta": kw})

    def tx(self, line):
        return self._write({"tx": line})

    def rx(self, line):
        try:
            obj = json.loads(line)
        except ValueError:
            obj = None
        if isinstance(obj, dict) and kind(obj):
            return self._write(obj)
        return self._write({"raw": line})

    def close(self):
        self.f.close()


def _lines(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except ValueError:
                continue            # a torn last line (power cut mid-write)
            if isinstance(obj, dict):
                yield obj


def read_log(path):
    """Every board line of a log as (kind, obj); host lines are skipped."""
    return [(k, o) for o in _lines(path) if (k := kind(o))]


def read_meta(path):
    """The merged meta lines of a log (later ones win)."""
    out = {}
    for o in _lines(path):
        if isinstance(o.get("meta"), dict):
            out.update(o["meta"])
    return out


RECORD_COLS = ("t", "state", "fault", "test", "sp", "out", "anode", "i_ma", "p_pa",
               "pir_v", "p2_pa", "photo_v", "vin", "vps", "loop", "wdog", "shots",
               "gas", "dump", "sdn", "pulses", "v_glow", "i_set_ma")
BURST_COLS = ("b", "out", "an", "i_ma", "ph")
SHOT_COLS = ("shot", "end", "vb", "t_s", "rate", "p_pa", "pir_v")


def export_csv(path, prefix):
    """Write PREFIX-records.csv, -bursts.csv and -shots.csv; returns the paths
    written (a kind with no lines gets no file)."""
    groups = {"record": [], "burst": [], "shot": []}
    for k, obj in read_log(path):
        if k in groups:
            groups[k].append(obj)
    written = []
    for k, cols, name in (("record", RECORD_COLS, "records"),
                          ("burst", BURST_COLS, "bursts"),
                          ("shot", SHOT_COLS, "shots")):
        if not groups[k]:
            continue
        out = f"{prefix}-{name}.csv"
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for obj in groups[k]:
                w.writerow(["" if obj.get(c) is None else obj.get(c) for c in cols])
        written.append(out)
    return written
