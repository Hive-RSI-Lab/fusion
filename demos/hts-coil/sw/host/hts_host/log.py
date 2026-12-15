"""Run logs: one JSON object per line, as the board sent it plus host time.

  {"t":..,"state":..,...,"host_t":..}       10 Hz record
  {"b":ms,"i":..,"vf":..,...,"host_t":..}   1 kHz burst during step and heater
  {"pt":n,"i":..,"v_uv":..,...}             one staircase point
  {"cal":1,"l_uh":..,"k":..}                a calibration result
  {"reply":..,"ok":..,"err":..}             the answer to a command
  {"tx":"..."}                              what the host sent (not pings)
  {"meta":{"note":..}}                      what only the operator knows
  {"raw":"..."}                             anything else (boot messages)
"""

import csv
import json
import time



def kind(obj):
    """Which kind of board line a parsed object is, or None."""
    if "t" in obj and "state" in obj:
        return "record"
    if "b" in obj:
        return "burst"
    if "pt" in obj:
        return "point"
    if "cal" in obj:
        return "cal"
    if "reply" in obj:
        return "reply"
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


def read_log(path):
    """Every board line of a log as (kind, obj); host lines are skipped.
    A torn last line (power cut mid-write) is skipped too."""
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            k = kind(obj) if isinstance(obj, dict) else None
            if k:
                out.append((k, obj))
    return out


RECORD_COLS = ("t", "state", "fault", "test", "end", "i", "i_set", "target", "didt",
               "vf_uv", "vh_uv", "vb_uv", "vc_uv", "b_mt", "t_coil", "t_hs", "vbat",
               "latch", "heater", "l_uh", "k", "tau_ms")
BURST_COLS = ("b", "i", "vf", "vh", "vb", "vc", "mt", "h")
POINT_COLS = ("pt", "i", "v_uv", "vb_uv", "t_coil")


def export_csv(path, prefix):
    """Write PREFIX-records.csv, -bursts.csv and -points.csv; returns the
    paths written (a kind with no lines gets no file)."""
    groups = {"record": [], "burst": [], "point": []}
    for k, obj in read_log(path):
        if k in groups:
            groups[k].append(obj)
    written = []
    for k, cols, name in (("record", RECORD_COLS, "records"),
                          ("burst", BURST_COLS, "bursts"),
                          ("point", POINT_COLS, "points")):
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
