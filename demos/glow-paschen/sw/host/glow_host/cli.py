"""python3 -m glow_host run|sweep|report|export|plot|table"""

import argparse
import json
import math
import os
import queue
import sys
import threading
import time

from . import analysis, gauge, paschen, plot
from .link import open_link
from .log import RunLog, export_csv

PING_BOARD_MS = 500         # board time between pings (the board trips after 3 s)
RECORD_STALE_S = 2.0        # wall time without records: stop pinging
DEAD_S = 10.0               # wall time without records: give up in a sweep
CLOSE_WAIT_BOARD_S = 20.0

HELP = """commands (the board starts in SAFE; every command gets a reply):
  arm | disarm         arm the HV chain (loop closed, VIN good), or stop and open it
  shot [vstart=V rate=V/S vmax=V]
                       ramp until breakdown (at most vmax, 2000), then back to zero
  series N [vstart= rate= vmax=]   N shots, one deion wait between
  glow [i_ma=MA s=SECONDS ...]     ramp to breakdown, hold the gap current
  decay V [rate=]      ramp to V, shut the module down with the dump open and log
                       the fall through bleeder and dividers; 1 kHz burst
  fill PA [ms= gap_ms=]            solenoid pulses until PA (at most 3000)
  stop | trip | reset | status | ping
  set KEY VALUE        ilim_ma glow_s deion_s gauge2, and while SAFE only:
                       gas (air ar he), polarity (1 or -1), ballast (ohms,
                       180000-230000), div_out div_anode (1800-2200)
  gas NAME | polarity SIGN         the same as set
  meta KEY=VALUE       gas=ar gap_mm=20 ... into the log (the report needs the gap)
  !LINE                passed as is (the desktop sim takes plant lines: !p 100)
  {"cmd":...}          raw JSON
  quit                 disarms first"""

RAMP_KEYS = {"vstart": (0, 2000), "rate": (0.1, 100), "vmax": (1, 2000)}
SET_NUM = {"ilim_ma": (0.05, 10), "glow_s": (1, 300), "ballast": (180e3, 230e3),
           "div_out": (1800, 2200), "div_anode": (1800, 2200), "deion_s": (0, 600),
           "gauge2": (0, 1), "polarity": (-1, 1)}


def _num(word, lo, hi, name):
    try:
        v = float(word)
    except ValueError:
        raise ValueError(f"{name}: {word!r} is not a number") from None
    if not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError(f"{name}: {word} out of range ({lo:g} to {hi:g})")
    return int(v) if v == int(v) and name in ("n", "ms", "gap_ms") else v


def _keyvals(words, allowed, cmd):
    out = {}
    for w in words:
        key, eq, val = w.partition("=")
        if not eq or key not in allowed:
            raise ValueError(f"{cmd} takes {', '.join(allowed)} as key=value, not {w!r}")
        lo, hi = allowed[key]
        out[key] = _num(val, lo, hi, key)
    return out


def parse_command(text):
    """A typed line to ("send", dict), ("raw", line), ("meta", dict), ("help",),
    ("quit",) or ("none",). ValueError says what is wrong."""
    text = text.strip()
    if not text:
        return ("none", None)
    if text[0] in "!{":
        return ("raw", text)
    words = text.split()
    cmd, args = words[0].lower(), words[1:]
    simple = ("arm", "disarm", "stop", "trip", "reset", "status", "ping")
    if cmd in simple and not args:
        return ("send", {"cmd": cmd})
    if cmd in ("help", "?"):
        return ("help", None)
    if cmd in ("quit", "exit"):
        return ("quit", None)
    if cmd == "meta":
        kv = {}
        for w in args:
            k, eq, v = w.partition("=")
            if not eq:
                raise ValueError("meta takes KEY=VALUE")
            try:
                kv[k] = float(v) if k == "gap_mm" else v
            except ValueError:
                raise ValueError(f"meta {k}: {v!r} is not a number") from None
        return ("meta", kv)
    if cmd == "shot":
        return ("send", {"cmd": "shot", **_keyvals(args, RAMP_KEYS, cmd)})
    if cmd == "series" and args:
        n = _num(args[0], 1, 1000, "n")
        return ("send", {"cmd": "series", "n": n, **_keyvals(args[1:], RAMP_KEYS, cmd)})
    if cmd == "glow":
        keys = dict(RAMP_KEYS, i_ma=(0.05, 10), s=(0.1, 300))
        return ("send", {"cmd": "glow", **_keyvals(args, keys, cmd)})
    if cmd == "decay" and args:
        v = _num(args[0], 10, 2000, "v")
        return ("send", {"cmd": "decay", "v": v, **_keyvals(args[1:], {"rate": (0.1, 100)}, cmd)})
    if cmd == "fill" and args:
        pa = _num(args[0], 0.1, 3000, "pa")
        return ("send", {"cmd": "fill", "pa": pa,
                         **_keyvals(args[1:], {"ms": (1, 200), "gap_ms": (1000, 60000)}, cmd)})
    if cmd == "set" and len(args) == 2:
        return ("send", _set_cmd(args[0].lower(), args[1]))
    if cmd in ("gas", "polarity") and len(args) == 1:
        return ("send", _set_cmd(cmd, args[0]))
    raise ValueError(f"not a command: {text!r} (try help)")


def _set_cmd(key, value):
    if key == "gas":
        if value not in paschen.GASES:
            raise ValueError("gas is air, ar or he")
        return {"cmd": "set", "gas": value}
    if key not in SET_NUM:
        raise ValueError(f"set knows {', '.join(SET_NUM)} and gas, not {key!r}")
    lo, hi = SET_NUM[key]
    v = _num(value, lo, hi, key)
    if key == "polarity" and v not in (-1, 1):
        raise ValueError("polarity is 1 or -1")
    return {"cmd": "set", key: v}


def _f(v, d=1):
    return "-" if v is None else f"{v:.{d}f}"


def status_line(r):
    t = r.get("test")
    test = f" {t}" if t and t != "none" else ""
    return (f"{r['state']:<6}{test}  OUT {_f(r.get('out'), 0)} V  ANODE {_f(r.get('anode'), 0)} V  "
            f"I {_f(r.get('i_ma'), 3)} mA  p {_f(r.get('p_pa'), 1)} Pa  "
            f"shots {r.get('shots')}  fault {r.get('fault')}"
            + (f"  LOST {r['drops']} lines" if r.get("drops") else ""))


class CommandRefused(Exception):
    pass


class Session:
    """The control loop. Pings go out from step() only, once per 500 ms of
    board time, and only while records arrive: a host that cannot see the
    board must let it trip on host_lost."""

    def __init__(self, link, log, out=print):
        self.link, self.log, self.out = link, log, out
        self.last = None
        self.last_record_at = None
        self.last_ping_t = None
        self.last_status = 0.0
        self.last_test = None
        self.stale_said = False
        self.done = False
        self.events = []            # shot, glow, fill, decay lines, in order
        self.replies = []
        self.cfg = None
        self.bursts = 0

    # sending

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

    # receiving

    def _record(self, obj, now):
        changed = self.last is None or (obj["state"], obj.get("test"), obj.get("fault")) != (
            self.last["state"], self.last.get("test"), self.last.get("fault"))
        self.last, self.last_record_at = obj, now
        self.stale_said = False
        self.last_test = obj.get("test")
        if changed or now - self.last_status >= 2.0:
            self.out(status_line(obj))
            self.last_status = now

    def _event(self, obj):
        self.events.append(obj)
        if "shot" in obj:
            self.out(f"shot {obj['shot']}: {obj.get('end')}, Vb {_f(obj.get('vb'), 0)} V "
                     f"at {_f(obj.get('p_pa'), 1)} Pa")
        elif "glow" in obj:
            self.out(f"glow: {obj.get('end')}, Vb {_f(obj.get('vb'), 0)} V, "
                     f"{_f(obj.get('v_glow'), 0)} V at {_f(obj.get('i_ma'), 2)} mA")
        elif "fill" in obj:
            self.out(f"fill: {obj.get('end')} at {_f(obj.get('p_pa'), 1)} Pa, "
                     f"{obj.get('pulses')} pulses")
        elif "decay" in obj:
            self.out(f"decay: {obj.get('end')} from {_f(obj.get('v'), 0)} V, "
                     f"{_f(obj.get('t_s'), 2)} s")

    def step(self, timeout=0.05):
        for line in self.link.read(timeout):
            obj = self.log.rx(line)
            now = time.monotonic()
            if "state" in obj and "t" in obj:
                self._record(obj, now)
            elif "reply" in obj:
                self.replies.append(obj)
                ok = "ok" if obj.get("ok") else f"REFUSED, {obj.get('err')}"
                self.out(f"{obj['reply']}: {ok}")
            elif "cfg" in obj:
                self.cfg = obj
            elif "b" in obj:
                self.bursts += 1
            elif any(k in obj for k in ("shot", "glow", "fill", "decay")):
                self._event(obj)
        now = time.monotonic()
        fresh = self.last_record_at is not None and now - self.last_record_at < RECORD_STALE_S
        if fresh:
            t = self.last["t"]
            if self.last_ping_t is None or t - self.last_ping_t >= PING_BOARD_MS \
                    or t < self.last_ping_t:
                self.send({"cmd": "ping"})
                self.last_ping_t = t
        elif self.last_record_at is not None and not self.stale_said:
            self.out("NO RECORDS: not pinging; the board trips on host_lost after 3 s")
            self.stale_said = True

    # waiting (the sweep)

    def board_s(self):
        return self.last["t"] / 1000.0 if self.last else 0.0

    def wait(self, pred, board_s, what):
        """Step until pred() or board_s of board time has passed."""
        start = self.board_s()
        wall = time.monotonic()
        while True:
            self.step(0.02)
            if pred():
                return True
            if self.last and self.board_s() - start > board_s:
                return False
            if time.monotonic() - max(wall, self.last_record_at or 0) > DEAD_S:
                raise ConnectionError(f"no records from the board while waiting for {what}")

    def request(self, obj, board_s=20.0):
        """Send a command and return its reply; CommandRefused if not ok."""
        n = len(self.replies)
        self.send(obj)
        if not self.wait(lambda: len(self.replies) > n, board_s, f"the reply to {obj['cmd']}"):
            raise CommandRefused(f"no reply to {obj['cmd']}")
        rep = self.replies[n]
        if not rep.get("ok"):
            raise CommandRefused(f"{obj['cmd']} refused: {rep.get('err')}")
        return rep

    def wait_idle(self, board_s, what):
        return self.wait(lambda: self.last and self.last.get("test") == "none"
                         and self.last["state"] in ("ARMED", "SAFE", "TRIP"), board_s, what)

    def tripped(self):
        return bool(self.last) and self.last["state"] == "TRIP"

    def energised(self):
        r = self.last
        return bool(r) and r["state"] not in ("SAFE", "TRIP")

    def close(self):
        """Disarm before leaving. If that cannot finish (link gone, or
        Ctrl-C), the board trips on host_lost and dumps the output."""
        try:
            if self.energised():
                self.send({"cmd": "disarm"})
                self.out("disarming before quitting")
                self.wait(lambda: self.last["state"] in ("SAFE", "TRIP"),
                          CLOSE_WAIT_BOARD_S, "disarm")
        except (OSError, ConnectionError, KeyboardInterrupt):
            self.out("could not disarm; the board trips on host_lost")
        finally:
            self.link.close()
            self.log.close()


def _stdin_thread(q):
    for line in sys.stdin:
        q.put(line)
    q.put(None)


def _open(args):
    path = args.log or time.strftime("run-%Y%m%d-%H%M%S.jsonl")
    log = RunLog(path)
    log.meta(gas=args.gas, gap_mm=args.gap)
    return path, Session(open_link(args.link), log)


def cmd_run(args):
    path, session = _open(args)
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


# ---- sweep -------------------------------------------------------------

def sweep_pressures(lo, hi, points):
    if points < 1 or lo <= 0 or hi < lo:
        raise ValueError("a sweep needs 0 < --from <= --to and at least 1 point")
    if points == 1:
        return [lo]
    r = (hi / lo) ** (1.0 / (points - 1))
    return [lo * r ** i for i in range(points)]


FILL_FACTOR = {"air": 1.0, "ar": 2.6, "he": 1.0}


def true_pa(session, gas):
    r = session.last
    return gauge.true_pressure(gas, r["pir_v"], r.get("p2_pa"))[0]


def fill_to(session, gas, target_pa, fill_ms, gap_ms):
    """Pulse gas in until the true pressure is at the target. The firmware
    stops its own fill by a cautious reading (argon reads low); the host
    asks for the target scaled by the same ratio and repeats on `pulses`."""
    for _ in range(40):
        p = true_pa(session, gas)
        if p >= 0.93 * target_pa:
            return p
        raw = gauge.volts_to_pa(session.last["pir_v"])
        f_true = gauge.correction(gas, raw)[0]
        ask = min(3000.0, target_pa * FILL_FACTOR[gas] / f_true) if session.last.get(
            "p2_pa") is None else min(3000.0, target_pa)
        n = len(session.events)
        session.request({"cmd": "fill", "pa": round(ask, 1), "ms": fill_ms, "gap_ms": gap_ms})
        if not session.wait(lambda: any("fill" in e for e in session.events[n:]),
                            60 * gap_ms / 1000.0 + 30, "the fill to end"):
            raise ConnectionError("a fill did not end")
        end = [e for e in session.events[n:] if "fill" in e][0]["end"]
        session.wait(lambda: False, 3.0, "the gauge to settle")
        if end not in ("pulses", "target"):
            raise CommandRefused(f"fill ended on {end}")
    raise CommandRefused("could not reach the pressure in 40 fills")


def do_sweep(session, gas, gap_mm, pressures, shots, rate, fill_ms, gap_ms, out=print):
    """Arm, then for each pressure above the present one: fill, series. The
    rig has no pump in the loop, so a sweep goes up in pressure."""
    session.log.meta(gas=gas, gap_mm=gap_mm)
    if not session.wait(lambda: session.last is not None, 10.0, "the first record"):
        raise ConnectionError("no records from the board")
    if session.tripped():
        session.request({"cmd": "reset"})
        session.wait(lambda: session.last["state"] == "SAFE", 5.0, "the reset")
    if session.last["state"] == "SAFE":
        session.request({"cmd": "set", "gas": gas})
        session.request({"cmd": "arm"})
    if not session.wait(lambda: session.last["state"] == "ARMED", 10.0, "ARMED"):
        raise CommandRefused(f"did not arm (state {session.last['state']}, "
                             f"fault {session.last.get('fault')})")
    done = 0
    for target in pressures:
        p = true_pa(session, gas)
        if target < 0.85 * p:
            out(f"skip {target:.0f} Pa: below the present {p:.0f} Pa and there is no pump here")
            continue
        p = fill_to(session, gas, target, fill_ms, gap_ms)
        pred = paschen.vb(gas, p, gap_mm)
        if pred is None or pred > 1900.0:
            out(f"skip {target:.0f} Pa: the table predicts no breakdown under 1.9 kV")
            continue
        vstart = max(50.0, 0.6 * pred)
        n = len(session.events)
        session.request({"cmd": "series", "n": shots, "vstart": round(vstart),
                         "rate": rate, "vmax": 2000})
        span = (2000.0 - vstart) / rate + 60.0
        got = lambda: sum(1 for e in session.events[n:] if "shot" in e) >= shots
        if not session.wait(got, shots * (span + 30), "the series") or session.tripped():
            raise CommandRefused(f"series stopped at {target:.0f} Pa (state "
                                 f"{session.last['state']}, fault {session.last.get('fault')})")
        session.wait_idle(60.0, "the series to finish")
        done += 1
    if session.last["state"] == "ARMED":
        session.request({"cmd": "disarm"})
        session.wait(lambda: session.last["state"] == "SAFE", CLOSE_WAIT_BOARD_S, "SAFE")
    return done


def cmd_sweep(args):
    path, session = _open(args)
    print(f"logging to {path}")
    try:
        done = do_sweep(session, args.gas, args.gap,
                        sweep_pressures(args.lo, args.hi, args.points),
                        args.shots, args.rate, args.fill_ms, args.fill_gap_ms)
        print(f"{done} pressures measured")
        rc = 0
    except (CommandRefused, ConnectionError) as e:
        print(f"sweep stopped: {e}", file=sys.stderr)
        rc = 1
    except KeyboardInterrupt:
        rc = 130
    finally:
        session.close()
    if rc == 0:
        sys.stdout.write(report_text(analysis.analyse(path)))
    return rc


# ---- reports -----------------------------------------------------------

def report_text(a):
    g = a["gas"]
    out = [f"{paschen.GAS_NAMES[g]}, gap {a['gap_mm']:g} mm: {len(a['shots'])} breakdowns "
           f"at {len(a['points'])} pressures"]
    out.append("   p (Pa)     pd (Torr cm)    Vb (V)   spread   n")
    for p in a["points"]:
        out.append(f"{p['p_pa']:9.1f} {p['pd']:14.3f} {p['vb']:11.1f} {p['sd']:8.1f} {p['n']:3d}")
    if any(p["note"] == "pirani_uncorrected" for p in a["points"]):
        out.append("NOTE: pressures above 10 Pa in this gas come from the Pirani with the "
                   "gas correction only (about 30 % uncertain); a second gauge would fix it")
    fit = a["fit"]
    if fit:
        out.append(f"fit on {fit['n_used']} points (left branch excluded): "
                   f"B {fit['B']:.1f} V/(Torr cm), c {fit['c']:.3f}, "
                   f"A {fit['A']:.2f} 1/(Torr cm) for gamma {fit['gamma']:g}, "
                   f"rms {_f(fit['rms_pct'], 1)} %")
        out.append("A and gamma cannot be told apart by the curve (only c = ln A - "
                   "ln ln(1+1/gamma) enters); A is quoted for the table's gamma")
        out.append(f"fitted minimum: {fit['v_min']:.0f} V at pd {fit['pd_min']:.3f} Torr cm")
        ref = paschen.GASES[g]
        out.append(f"table constants: A {ref[0]:g}, B {ref[1]:g}; "
                   f"fit differs A {100 * (fit['A'] / ref[0] - 1):+.0f} %, "
                   f"B {100 * (fit['B'] / ref[1] - 1):+.0f} %")
        cmp_ = analysis.compare_chen(g, fit["pd_min"], fit["v_min"])
        out.append(f"Chen: {cmp_['v_min_chen']:.0f} V at {cmp_['pd_min_chen']:g} Torr cm "
                   f"(fit {cmp_['v_min_pct']:+.0f} % in V, {cmp_['pd_min_pct']:+.0f} % in pd)")
    else:
        out.append("fewer than 3 pressures: no fit")
    if a["minimum"]:
        out.append(f"lowest point by a parabola: {a['minimum'][1]:.0f} V at pd "
                   f"{a['minimum'][0]:.3f} Torr cm")
    if a["decay"]:
        d = a["decay"]
        out.append(f"decay: tau {d['tau_ms']:.1f} ms, C {d['c_nf']:.0f} nF "
                   f"(through bleeder and dividers, {d['r_par_mohm']:.1f} Mohm"
                   + (f", and up to {d['i_gap_max_ma']:.2f} mA through the ballast"
                      if d.get("i_gap_max_ma", 0) > 0.01 else "")
                   + f") from {d['n']} samples")
    return "\n".join(out) + "\n"


def cmd_report(args):
    text = report_text(analysis.analyse(args.log, args.gas, args.gap))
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


def cmd_plot(args):
    a = analysis.analyse(args.log, args.gas, args.gap)
    out = args.out or os.path.splitext(args.log)[0] + ".svg"
    with open(out, "w", encoding="utf-8") as f:
        f.write(plot.svg(a))
    print(out)
    return 0


def cmd_table(args):
    print(paschen.table_text())
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="glow_host", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    def link_args(r):
        r.add_argument("link", help="/dev/ttyACM0, COM5, tcp:HOST:PORT or exec:PROGRAM")
        r.add_argument("--log")
        r.add_argument("--gas", choices=list(paschen.GASES), default="air")
        r.add_argument("--gap", type=float, default=10.0, help="gap in mm, as measured")

    r = sub.add_parser("run", help="connect, log and control")
    link_args(r)
    r.set_defaults(func=cmd_run)

    r = sub.add_parser("sweep", help="fill, series, next pressure; then the fit")
    link_args(r)
    r.add_argument("--from", dest="lo", type=float, default=20.0, help="Pa")
    r.add_argument("--to", dest="hi", type=float, default=3000.0, help="Pa")
    r.add_argument("--points", type=int, default=15)
    r.add_argument("--shots", type=int, default=5)
    r.add_argument("--rate", type=float, default=25.0, help="V/s")
    r.add_argument("--fill-ms", type=int, default=50)
    r.add_argument("--fill-gap-ms", type=int, default=2000)
    r.set_defaults(func=cmd_sweep)

    for name, fn, helptext in (("report", cmd_report, "the fit from a run log"),
                               ("plot", cmd_plot, "the curve as an SVG")):
        r = sub.add_parser(name, help=helptext)
        r.add_argument("log")
        r.add_argument("--gas", choices=list(paschen.GASES))
        r.add_argument("--gap", type=float)
        r.add_argument("--out")
        r.set_defaults(func=fn)

    r = sub.add_parser("export", help="CSV files from a run log")
    r.add_argument("log")
    r.add_argument("--prefix")
    r.set_defaults(func=cmd_export)

    r = sub.add_parser("table", help="the table in DESIGN.md section 1")
    r.set_defaults(func=cmd_table)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
