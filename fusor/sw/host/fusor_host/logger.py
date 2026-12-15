"""Run logs: one JSON object per line.

  {...record..., "host_t": unix_seconds}   telemetry, as the controller sent it
  {"reply": ..., "ok": ..., "host_t": ...}
  {"tx": "...", "host_t": ...}             what the host sent
  {"meta": {"gas": "d2"}, "host_t": ...}   what only the operator knows
  {"raw": "...", "host_t": ...}            anything else (boot messages)
"""

import json
import time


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
        if isinstance(obj, dict) and (("t" in obj and "state" in obj) or "reply" in obj):
            return self._write(obj)
        return self._write({"raw": line})

    def close(self):
        self.f.close()
