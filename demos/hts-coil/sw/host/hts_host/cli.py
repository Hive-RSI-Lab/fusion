"""python3 -m hts_host run|report|export|coil"""

import argparse
import json
import os
import queue
import sys
import threading
import time

from . import analysis, coil
from .link import open_link
from .log import RunLog, export_csv

PING_S = 1.0
RECORD_STALE_S = 2.0
STOP_WAIT_S = 60.0
NI_TAU_MS = 20.0        # a fitted tau above this means turn-to-turn current

HELP = """commands (press RESET on the board before arm):
  arm | disarm         close or open the current loop (setpoint must be 0 to disarm)
  set A                jump the setpoint (ramped at the default rate)
  ramp A [A_PER_S]     ramp to A amps, at most 20 A/s
  stop                 end any test and ramp to zero
  trip                 trip the latch now: the coil dumps through the diode
  reset                after a trip, once the current is under 1 A
  status               one record now
  staircase STEP TOP [MS]   V-I curve: hold MS (default 2000) at each step
  step A [MS]          one step to A (at most 20 A away), field logged at 1 kHz
  heater MS            pulse the heater while holding a current
  cal                  ramp to 10 A and back: measures L and k
  cal tau MS | l UH | k K   set them by hand (NI coil: `cal tau` from a step first)
  note TEXT            add a line to the log
  !LINE                passed as is (the desktop sim takes plant lines: !ni 1, !reset)
  quit                 ramps to zero first"""


def _num(word, lo, hi, name):
    v = float(word)
    if not lo <= v <= hi:
        raise ValueError(f"{name} out of range {lo:g}..{hi:g}")
    return v


def parse_command(text):
    """A typed line -> ("send", dict) | ("meta", dict) | ("raw", line) |
    ("quit", None) | ("help", None) | ("none", None). Raises ValueError on
    nonsense. Ranges here only catch typing slips; the board checks its own."""
    words = text.split()
    if not words:
        return ("none", None)
    cmd, args = words[0].lower(), words[1:]
    if cmd in ("quit", "exit"):
        return ("quit", None)
    if cmd in ("help", "?"):
        return ("help", None)
    if cmd.startswith("!"):
        return ("raw", text.strip())
    if cmd == "note" and args:
        return ("meta", {"note": text.split(None, 1)[1].strip()})
    try:
        if cmd in ("arm", "disarm", "stop", "trip", "reset", "status") and not args:
            return ("send", {"cmd": cmd})
        if cmd == "set" and len(args) == 1:
            return ("send", {"cmd": "set", "a": _num(args[0], 0, 100, "current")})
        if cmd == "ramp" and 1 <= len(args) <= 2:
            out = {"cmd": "ramp", "a": _num(args[0], 0, 100, "current")}
            if len(args) == 2:
                out["aps"] = _num(args[1], 0.01, 20, "rate")
            return ("send", out)
        if cmd == "staircase" and 2 <= len(args) <= 3:
            out = {"cmd": "staircase", "step": _num(args[0], 0.01, 20, "step"),
                   "a": _num(args[1], 0, 100, "top current")}
            if len(args) == 3:
                out["ms"] = _num(args[2], 200, 60000, "hold")
            return ("send", out)
        if cmd == "step" and 1 <= len(args) <= 2:
            out = {"cmd": "step", "a": _num(args[0], 0, 100, "current")}
            if len(args) == 2:
                out["ms"] = _num(args[1], 0, 10000, "hold")
            return ("send", out)
        if cmd == "heater" and len(args) == 1:
            return ("send", {"cmd": "heater", "ms": _num(args[0], 1, 2000, "pulse")})
        if cmd == "cal":
            if not args:
                return ("send", {"cmd": "cal"})
            if len(args) % 2:
                raise ValueError("cal takes pairs: tau MS, l UH, k K")
            out = {"cmd": "cal"}
            keys = {"tau": ("tau_ms", 0, 10000), "l": ("l_uh", 1, 10000), "k": ("k", 0.1, 10)}
            for name, value in zip(args[::2], args[1::2]):
                if name.lower() not in keys:
                    raise ValueError(f"cal knows tau, l and k, not {name!r}")
                key, lo, hi = keys[name.lower()]
                out[key] = _num(value, lo, hi, name)
            return ("send", out)
    except ValueError as e:
        if "out of range" in str(e) or "cal" in str(e):
            raise
        raise ValueError(f"not a number in {text.strip()!r}") from e
    raise ValueError(f"not a command: {text.strip()!r} (try help)")


def _finite_pos(v):
    return isinstance(v, (int, float)) and v > 0


def _f(v, d=1):
    return "-" if v is None else f"{v:.{d}f}"


def status_line(r):
    t = r.get("test")
    test = f" {t}" if t and t != "none" else ""
    return (f"{r['state']:<5}{test}  I {_f(r.get('i'))} A (set {_f(r.get('i_set'))})  "
            f"Vb {_f(r.get('vb_uv'), 0)} uV  Vc {_f(r.get('vc_uv'), 0)} uV  "
            f"B {_f(r.get('b_mt'), 2)} mT  coil {_f(r.get('t_coil'))} K  "
            f"sink {_f(r.get('t_hs'))} C  fault {r.get('fault')}")


class Session:
    """The control loop. Pings go out from step() only, and only while records
    arrive: a host that cannot see the board must let it trip on host_lost."""

    def __init__(self, link, log, out=print):
        self.link, self.log, self.out = link, log, out
        self.last = None
        self.last_record_at = None
        self.last_ping = 0.0
        self.last_status = 0.0
        self.last_test = None
        self.stale_said = False
        self.done = False

    def send(self, obj_or_line):
        line = (obj_or_line if isinstance(obj_or_line, str)
                else json.dumps(obj_or_line, separators=(",", ":")))
        self.link.send(line)
        if line != '{"cmd":"ping"}':
            self.log.tx(line)

    def command(self, text):
        try:
            kind, value = parse_command(text)
        except ValueError as e:
            self.out(str(e))
            return
        if kind == "quit":
            self.done = True
        elif kind == "help":
            self.out(HELP)
        elif kind in ("send", "raw"):
            self.send(value)
        elif kind == "meta":
            self.log.meta(**value)

    def _record(self, obj, now):
        changed = self.last is None or (obj["state"], obj.get("test"), obj.get("fault")) != (
            self.last["state"], self.last.get("test"), self.last.get("fault"))
        self.last, self.last_record_at = obj, now
        self.stale_said = False
        test = obj.get("test")
        if self.last_test not in (None, "none") and test == "none":
            self.out(f"test ended: {obj.get('end')}")
        self.last_test = test
        if changed or now - self.last_status >= 2.0:
            self.out(status_line(obj))
            self.last_status = now

    def step(self, timeout=0.1):
        for line in self.link.read(timeout):
            obj = self.log.rx(line)
            now = time.monotonic()
            if "state" in obj and "t" in obj:
                self._record(obj, now)
            elif "reply" in obj:
                ok = "ok" if obj.get("ok") else f"REFUSED, {obj.get('err')}"
                self.out(f"{obj['reply']}: {ok}")
            elif "pt" in obj:
                self.out(f"point {obj['pt']}: {_f(obj.get('i'), 2)} A, "
                         f"{_f(obj.get('v_uv'), 1)} uV")
            elif "cal" in obj:
                self.out(f"cal: L {_f(obj.get('l_uh'), 2)} uH, k {_f(obj.get('k'), 4)}")
        now = time.monotonic()
        fresh = self.last_record_at is not None and now - self.last_record_at < RECORD_STALE_S
        if fresh and now - self.last_ping >= PING_S:
            self.send({"cmd": "ping"})
            self.last_ping = now
        elif not fresh and self.last_record_at is not None and not self.stale_said:
            self.out("NO RECORDS: not pinging; the board trips on host_lost after 3 s")
            self.stale_said = True

    def energised(self):
        r = self.last
        return bool(r) and (abs(r.get("i") or 0.0) >= 1.0 or (r.get("i_set") or 0.0) > 0.0)

    def close(self, wait_s=STOP_WAIT_S):
        """Ramp to zero before leaving. If the ramp cannot finish (link gone,
        or Ctrl-C), the board trips on host_lost and dumps the coil."""
        try:
            if self.energised():
                self.send({"cmd": "stop"})
                self.out("ramping to zero before quitting (Ctrl-C leaves now; the "
                         "board then dumps the coil after 3 s)")
                end = time.monotonic() + wait_s
                while time.monotonic() < end:
                    self.step()
                    if not self.energised() and self.last["state"] != "RAMP":
                        break
        except (OSError, ConnectionError, KeyboardInterrupt):
            self.out("could not finish the ramp; the board trips on host_lost")
        finally:
            self.link.close()
            self.log.close()


def _stdin_thread(q):
    for line in sys.stdin:
        q.put(line)
    q.put(None)


def cmd_run(args):
    path = args.log or time.strftime("run-%Y%m%d-%H%M%S.jsonl")
    session = Session(open_link(args.link), RunLog(path))
    print(f"logging to {path}")
    print(HELP)
    q = queue.Queue()
    threading.Thread(target=_stdin_thread, args=(q,), daemon=True).start()
    try:
        while not session.done:
            session.step()
            while not q.empty() and not session.done:
                line = q.get()
                if line is None:
                    session.done = True
                else:
                    session.command(line)
    except KeyboardInterrupt:
        pass
    except ConnectionError as e:
        print(f"link lost: {e}")
    finally:
        session.close()
    return 0


def report_text(s, vc_uv):
    tc = s["t_coil"] or (None, None)
    out = [f"{s['records']} records over {s['seconds']:.0f} s; peak {_f(s['i_max'])} A; "
           f"coil {_f(tc[0])}..{_f(tc[1])} K"]
    for t, fault in s["trips"]:
        out.append(f"TRIP at {t / 1000:.1f} s: {fault}")
    for t, end in s["ends"]:
        out.append(f"test ended at {t / 1000:.1f} s: {end}")
    for n, (pts, fit) in enumerate(s["stairs"], 1):
        top = max(p["i"] for p in pts) if pts else 0.0
        if not fit:
            out.append(f"staircase {n}: {len(pts)} points, too few above the floor to fit; "
                       f"last step {top:.1f} A, so Ic is above it")
            continue
        extra = (f" (extrapolated: no point reached Vc, so Ic is above the last step, {top:.1f} A;"
                 " if the run ended in a `track` trip the circuit ran out of reach)"
                 if fit["extrapolated"] else "")
        cross = (f"; Vc crossed at {fit['ic_crossing_a']:.2f} A"
                 if fit.get("ic_crossing_a") else "")
        out.append(f"staircase {n}: Ic {fit['ic_a']:.2f} A, n {fit['n']:.1f} at "
                   f"Vc {vc_uv:.0f} uV{extra}{cross}; {fit['used']} of {fit['points']} "
                   f"points, rms {fit['rms_log']:.3f} in ln V")
    for n, f in enumerate(s["taus"], 1):
        edge = (" (at the ceiling: step longer)" if f["at_ceiling"]
                else " (the field follows the current: an insulated coil)"
                if f["at_floor"] or f["tau_ms"] <= NI_TAU_MS else "")
        out.append(f"step {n} ({f['from_a']:.1f} to {f['to_a']:.1f} A): tau "
                   f"{f['tau_ms']:.1f} ms{edge}, Hall {f['g_mt_per_a']:.4f} mT/A, "
                   f"offset {f['c_mt']:.3f} mT")
    if s["lk"]:
        lk = s["lk"]
        out.append(f"ramps: L {lk['l_uh']:.1f} uH, k {lk['k']:.4f} from {lk['ramps']} ramps")
    for c in s["cals"]:
        out.append(f"board cal: L {_f(c.get('l_uh'), 2)} uH, k {_f(c.get('k'), 4)}")
    ni = [f for f in s["taus"] if not f["at_floor"] and f["tau_ms"] > NI_TAU_MS]
    if ni:
        tau = ni[-1]["tau_ms"]
        out.append(f"NI coil (tau {tau:.0f} ms): its V-I curve includes the current that "
                   "crosses between turns, so n reads low; Ic is still the criterion "
                   "crossing")
        lk = s["lk"]
        if lk and any(_finite_pos(c.get("l_uh")) and c["l_uh"] < 0.95 * lk["l_uh"]
                      for c in s["cals"]):
            out.append(f"board cal reads L low: it ran without tau. Send `cal tau {tau:.0f}`, "
                       "then `cal`")
    return "\n".join(out) + "\n"


def cmd_report(args):
    vc = args.vc_uv
    if vc is None:
        vc = coil.ic_criterion_v(coil.Coil()) * 1e6
    s = analysis.summarise(args.log, vc, max_i_lk=args.max_i)
    text = report_text(s, vc)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


def cmd_export(args):
    prefix = args.prefix or os.path.splitext(args.log)[0]
    for path in export_csv(args.log, prefix):
        print(path)
    return 0


def cmd_coil(args):
    return coil.main()


def build_parser():
    p = argparse.ArgumentParser(prog="hts_host", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("run", help="connect, log and control")
    r.add_argument("link", help="/dev/ttyACM0, COM5, tcp:HOST:PORT or exec:PROGRAM")
    r.add_argument("--log")
    r.set_defaults(func=cmd_run)

    r = sub.add_parser("report", help="Ic, n, tau, L and k from a run log")
    r.add_argument("log")
    r.add_argument("--vc-uv", type=float,
                   help="criterion voltage (default 1 uV/cm over the wound tape)")
    r.add_argument("--max-i", type=float, help="fit L and k only on ramps below this")
    r.add_argument("--out")
    r.set_defaults(func=cmd_report)

    r = sub.add_parser("export", help="CSV files from a run log")
    r.add_argument("log")
    r.add_argument("--prefix")
    r.set_defaults(func=cmd_export)

    r = sub.add_parser("coil", help="the coil table in DESIGN.md section 1")
    r.set_defaults(func=cmd_coil)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
