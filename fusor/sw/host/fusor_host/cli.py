"""python -m fusor_host run|report|calib|bubble"""

import argparse
import csv
import json
import os
import queue
import sys
import threading
import time

from . import analysis, calib, report, stats
from .logger import RunLog
from .transport import open_link

PING_S = 1.0
RECORD_STALE_S = 2.0
NOTEBOOK = "calibration.jsonl"

HELP = """commands:
  pump on|off          rough the chamber
  arm                  required before start, lapses after 10 s (runs the K1 self-test, about 2 s, before start)
  start KV [MA [MTORR]]
  set KV [MA [MTORR]]  change a running setpoint
  stop                 HV off, pump stays on
  off                  HV and pump off
  reset                clear a fault once its cause is gone
  gas d2|h2            which bottle is connected (HV off only)
  note TEXT            add a line to the log
  quit                 stops HV first (USB)"""


def parse_command(text):
    """A typed line -> ("send", dict) | ("meta", dict) | ("raw", line) |
    ("quit", None) | ("help", None). Raises ValueError on nonsense."""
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
    if cmd in ("arm", "stop", "off", "reset") and not args:
        return ("send", {"cmd": cmd})
    if cmd == "pump" and args in (["on"], ["off"]):
        return ("send", {"cmd": "pump", "on": args[0] == "on"})
    if cmd in ("start", "set") and 1 <= len(args) <= 3:
        out = {"cmd": cmd}
        for key, value in zip(("kv", "ma", "mtorr"), args):
            out[key] = float(value)
            if not 0 <= out[key] < 1000:
                raise ValueError(f"{key} out of range")
        return ("send", out)
    if cmd == "gas" and args in (["d2"], ["h2"]):
        return ("meta", {"gas": args[0]})
    if cmd == "note" and args:
        return ("meta", {"note": text.split(None, 1)[1].strip()})
    raise ValueError(f"not a command: {text.strip()!r} (try help)")


def status_line(r):
    def n(v, d=1):
        return "-" if v is None else f"{v:.{d}f}"
    # kv and ma are null while the loop is open or only just closed: never show
    # that as 0 kV.
    hv = "reading invalid" if r["kv"] is None else f"{n(r['kv'])} kV {n(r['ma'])} mA"
    return (f"{r['state']:<8} {hv}  p1 {n(r['p1'])}  "
            f"p2 {n(r['p2'])} mTorr  n {r['n_cps']}/s (total {r['n_tot']})  "
            f"gm {r['gm_cps']}/s  fault {r['fault']}")


class Session:
    """The control loop. Pings are sent from step() only, never from another
    thread: if this loop hangs, the controller loses its host and drops HV."""

    def __init__(self, link, log, gas, plot=None, out=print):
        self.link, self.log, self.plot, self.out = link, log, plot, out
        self.last = None
        self.last_record_at = None
        self.last_ping = 0.0
        self.last_status = 0.0
        self.stale_said = False
        self.done = False
        self.log.meta(gas=gas)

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
        elif kind == "send":
            self.send(value)
        elif kind == "raw":
            self.send(value)
        elif kind == "meta":
            if "gas" in value and self.last and self.last["hv"]:
                self.out("stop HV before changing the gas")
                return
            self.log.meta(**value)

    def step(self, timeout=0.1):
        for line in self.link.read(timeout):
            obj = self.log.rx(line)
            now = time.monotonic()
            if "state" in obj:
                changed = self.last is None or obj["state"] != self.last["state"]
                self.last, self.last_record_at = obj, now
                self.stale_said = False
                if self.plot:
                    self.plot.add(obj)
                if changed or now - self.last_status >= 2.0:
                    self.out(status_line(obj))
                    self.last_status = now
            elif "reply" in obj:
                if obj["ok"]:
                    self.out(f"{obj['reply']}: ok")
                else:
                    self.out(f"{obj['reply']}: REFUSED, {obj.get('err')}")
        now = time.monotonic()
        fresh = self.last_record_at is not None and now - self.last_record_at < RECORD_STALE_S
        # No ping while blind: a host that cannot see the controller must not
        # keep HV alive.
        if fresh and now - self.last_ping >= PING_S:
            self.send({"cmd": "ping"})
            self.last_ping = now
        elif not fresh and self.last_record_at is not None and not self.stale_said:
            self.out("NO TELEMETRY: not pinging, the controller will drop HV")
            self.stale_said = True
        if self.plot and not self.plot.draw():
            self.done = True

    def close(self):
        """Stop HV on the way out, if this link is the one that runs it."""
        if self.link.can_start_hv:
            try:
                self.send({"cmd": "stop"})
                for line in self.link.read(0.3):
                    self.log.rx(line)
            except (OSError, ConnectionError):
                self.out("could not send stop; the controller drops HV on its own")
        self.link.close()
        self.log.close()


def _stdin_thread(q):
    for line in sys.stdin:
        q.put(line)
    q.put(None)


def cmd_run(args):
    path = args.log or time.strftime("run-%Y%m%d-%H%M%S.jsonl")
    plot = None
    if not args.no_plot:
        try:
            from .plot import LivePlot
            plot = LivePlot()
        except Exception as e:  # no matplotlib, or no display
            print(f"no live plot ({e}); status lines only")
    session = Session(open_link(args.link), RunLog(path), args.gas, plot)
    print(f"logging to {path}")
    if not session.link.can_start_hv:
        print("TCP link: monitoring, stop and off only")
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


def _pairs(logs, gas):
    """LOG or LOG:gas arguments -> [(path, gas)]."""
    out, seen = [], set()
    for item in logs:
        path, sep, g = item.rpartition(":")
        if sep and g in ("d2", "h2"):
            analysis.check_label(path, g)
        else:
            path, g = item, gas
        if os.path.realpath(path) in seen:
            raise ValueError(f"{path} is given twice; its counts would be counted twice")
        seen.add(os.path.realpath(path))
        out.append((path, g))
    return out


def cmd_report(args):
    pairs = _pairs(args.logs, args.gas)
    notebook = args.calib if os.path.exists(args.calib) else None
    text, _ = report.markdown(pairs, args.min_kv, notebook)
    if args.png:
        report.png(pairs, args.png)
        text += f"\n![run]({os.path.relpath(args.png, os.path.dirname(args.out or '.') or '.')})\n"
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


def cmd_bubble(args):
    r = calib.bubble_source_rate(args.bubbles, args.sensitivity, args.distance_cm,
                                 args.seconds, args.sensitivity_rel_err,
                                 args.background_bubbles)
    calib.append_entry(args.calib, "bubble", {
        **r, "bubbles_per_usv": args.sensitivity, "distance_cm": args.distance_cm,
        "run_log": os.path.basename(args.run_log) if args.run_log else None,
        "note": args.note})
    if r["source_n_per_s"] is None:
        print(f"nothing above background: source below {r['upper_limit_n_per_s']:.3g} "
              f"neutrons/s at 95 % (recorded in {args.calib})")
    else:
        print(f"{r['dose_usv']:.3g} uSv; source about {r['source_n_per_s']:.3g} "
              f"± {r['source_n_per_s_err']:.2g} neutrons/s (recorded in {args.calib})")
    return 0


def total_counts(path):
    """All neutron counts and live time of a log, whatever the state."""
    n, live, prev = 0, 0.0, None
    for rec, _, stream in analysis.read_log(path):
        if prev and prev[1] == stream:
            dt = (rec["t"] - prev[0]["t"]) / 1000.0
            dn = rec["n_tot"] - prev[0]["n_tot"]
            if 0 < dt <= analysis.MAX_GAP_S and dn >= 0:
                n, live = n + dn, live + dt
        prev = (rec, stream)
    return n, live


def _bubble_for(args, on_logs):
    """The last bubble entry and the log it was exposed beside."""
    b = calib.latest(args.calib, "bubble")
    if not b:
        raise SystemExit("no bubble entry: give --source-rate, or record one with `bubble`")
    if b.get("source_n_per_s") is None:
        raise SystemExit("the last bubble entry saw nothing above background")
    for path, gas in on_logs:
        if os.path.basename(path) == b.get("run_log"):
            return b, (path, gas)
    raise SystemExit("the last bubble entry was not exposed beside these logs: record it "
                     "with `bubble --run-log LOG`, or give --source-rate")


def _same_exposure(bubble_s, live_s):
    if not 0.9 * bubble_s <= live_s <= 1.1 * bubble_s:
        raise SystemExit(f"the bubble detector was exposed for {bubble_s:.0f} s but the log "
                         f"counts {live_s:.0f} s: they must cover the same stretch")


def cmd_efficiency(args):
    src, src_err = args.source_rate, args.source_err
    if src is not None and src_err is None:
        raise SystemExit("--source-rate needs --source-err")
    if args.run_log:
        pairs = _pairs(args.run_log, "d2")
        w = analysis.windows(pairs)
        verdict = analysis.judge(w)
        if verdict["verdict"] != "MEASURED":
            raise SystemExit("no calibration from a signal that is not measured:\n- "
                             + "\n- ".join(verdict["missing"]))
        # the hydrogen control, not HV off: it also carries the HV pickup
        sig, ctrl = w["signal"], w["control"]
        on, off = (sig.n, sig.live), (ctrl.n, ctrl.live)
        if src is None:
            b, pair = _bubble_for(args, pairs)
            beside = analysis.windows([pair])["signal"]
            _same_exposure(b["seconds"], beside.live)
            on = (beside.n, beside.live)
    elif args.source_log and args.background_log:
        on, off = total_counts(args.source_log), total_counts(args.background_log)
        if src is None:
            b, _ = _bubble_for(args, [(args.source_log, None)])
            _same_exposure(b["seconds"], on[1])
    else:
        raise SystemExit("give --run-log, or --source-log and --background-log")
    if not on[1] or not off[1]:
        raise SystemExit("a counting window is empty")
    net, err = stats.net_rate(on[0], on[1], off[0], off[1])
    if src is None:
        src, src_err = b["source_n_per_s"], b["source_n_per_s_err"]
    r = calib.efficiency(net, err, src, src_err)
    calib.append_entry(args.calib, "efficiency", {
        **r, "net_cps": net, "source_n_per_s": src, "geometry": args.geometry})
    print(f"efficiency {r['efficiency']:.3g} ± {r['efficiency_err']:.2g} counts per neutron "
          f"(recorded in {args.calib})")
    return 0


def cmd_plateau(args):
    points = []
    with open(args.csv, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            try:
                points.append(tuple(float(x) for x in row[:3]))
            except ValueError:
                continue            # heading
    r = calib.plateau([p for p in points if len(p) == 3])
    if not r:
        print("no plateau: check the discriminator threshold and take more points")
        return 1
    print(f"plateau {r['from_v']:.0f} to {r['to_v']:.0f} V, "
          f"{r['slope_pct_per_100v']:.1f} %/100 V; operate at {r['operate_v']:.0f} V")
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="fusor_host", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    r = sub.add_parser("run", help="connect, log, plot and control")
    r.add_argument("link", help="/dev/ttyACM0, COM5, tcp:HOST:PORT or exec:PROGRAM")
    r.add_argument("--gas", choices=("d2", "h2"), required=True)
    r.add_argument("--log")
    r.add_argument("--no-plot", action="store_true")
    r.set_defaults(func=cmd_run)

    r = sub.add_parser("report", help="verdict and summary of logs")
    r.add_argument("logs", nargs="+", help="LOG or LOG:d2 / LOG:h2")
    r.add_argument("--gas", choices=("d2", "h2"), help="for logs that do not say")
    r.add_argument("--min-kv", type=float, help="count signal and control at or above this")
    r.add_argument("--calib", default=NOTEBOOK)
    r.add_argument("--out")
    r.add_argument("--png")
    r.set_defaults(func=cmd_report)

    r = sub.add_parser("bubble", help="enter a bubble-detector reading")
    r.add_argument("--bubbles", type=int, required=True)
    r.add_argument("--sensitivity", type=float, required=True, help="bubbles per uSv, from the vial")
    r.add_argument("--sensitivity-rel-err", type=float, default=0.20)
    r.add_argument("--distance-cm", type=float, required=True, help="source centre to detector")
    r.add_argument("--seconds", type=float, required=True)
    r.add_argument("--background-bubbles", type=int, default=0,
                   help="from an exposure of the same length with HV off")
    r.add_argument("--run-log", help="log of the run the detector sat beside")
    r.add_argument("--note", default="")
    r.add_argument("--calib", default=NOTEBOOK)
    r.set_defaults(func=cmd_bubble)

    c = sub.add_parser("calib", help="He-3 tube calibration").add_subparsers(
        dest="what", required=True)
    r = c.add_parser("efficiency", help="counts per source neutron for this geometry")
    r.add_argument("--run-log", nargs="+",
                   help="LOG or LOG:h2; D2 runs, the H2 control and background")
    r.add_argument("--source-log", help="log with a calibrated source in place")
    r.add_argument("--background-log")
    r.add_argument("--source-rate", type=float, help="neutrons/s; default: last bubble entry")
    r.add_argument("--source-err", type=float)
    r.add_argument("--geometry", default="", help="where tube and moderator sit")
    r.add_argument("--calib", default=NOTEBOOK)
    r.set_defaults(func=cmd_efficiency)
    r = c.add_parser("plateau", help="pick the tube bias from a scan: volts,counts,seconds")
    r.add_argument("csv")
    r.set_defaults(func=cmd_plateau)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
