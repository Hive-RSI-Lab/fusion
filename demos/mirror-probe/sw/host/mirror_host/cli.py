"""Command line: field, sweep, scan, report, plot."""

import argparse
import os
import sys
import time

from . import field, langmuir, plot, profile
from .link import Board, BoardError, open_link

DEFAULT_POSITIONS = (0, 30, 60, 90, 120, 140, 180, 210, 240, 270)   # probe travel is 0-270 mm
GLOW_HOST_DIR = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "glow-paschen", "sw", "host"))


def _write(path, text):
    with open(path, "w") as f:
        f.write(text)
    print("wrote " + path)


# ---------------------------------------------------------------- field

RING_CHECK_MM = (10.0, 30.0, 50.0, 100.0)


def cmd_field(args):
    r_mids = args.r_mid or [field.R_MID_MM]
    print("On-axis field of the two ring magnets (z from the grounded plate gasket face)")
    head = "  z_mm     B_mT  " + "".join("  r(z) for %g mm" % r for r in r_mids)
    head += "   r_ce/r_probe at %g eV" % args.te
    print(head)
    for z in field.TABLE_Z_MM:
        b = field.b_mt(z)
        line = "%6.0f %8.1f  " % (z, b)
        line += "".join("  %13.1f" % field.flux_radius_mm(z, r) for r in r_mids)
        ratio = field.gyro_radius_mm(args.te, b) / field.PROBE_R_MM
        line += "   %8.2f%s" % (ratio, "" if ratio > 1 else "  (Te not reported)")
        print(line)
    zmin, bmin = field.b_min_mt()
    g, c = field.mirror_ratios()
    print("Bmin %.2f mT near z = %.0f mm; mirror ratio %.0f at the grounded end, %.0f at the cathode end"
          % (bmin, zmin, g, c))
    print("One ring alone on the bench, on its axis from its open (plate-side) face, for the gaussmeter check:")
    print("  " + "   ".join("%g mm %.1f mT" % (x, field.ring_t(x) * 1e3) for x in RING_CHECK_MM))
    if args.svg:
        _write(args.svg, plot.field_svg(tuple(r_mids)))
    return 0


# ---------------------------------------------------------------- sweep

def _board_for(spec, args):
    link = open_link(spec)
    return Board(link)


def _fit_text(fit):
    parts = ["Vf %.1f V" % fit.vf, "Iis %.2f uA" % (fit.i_is_a * 1e6)]
    if fit.te_ev:
        parts.append("Te %.2f +- %.2f eV" % (fit.te_ev, fit.te_err_ev or 0.0))
    if fit.vp is not None:
        parts.append("Vp %.1f V" % fit.vp)
    if fit.n_is_m3:
        parts.append("n %.2e m^-3" % fit.n_is_m3)
    if fit.flags:
        parts.append("[" + ", ".join(fit.flags) + "]")
    return ", ".join(parts)


TRAVEL_MM = (0.0, 270.0)
COARSE = {"vstart": -50.0, "vstop": 20.0, "steps": 70}   # 1 V steps to find V_p
FINE_STEP_V = 0.25
PAST_VP_V = 1.0          # the fine sweep stops this far above V_p
GLOW_SAFE_V = 50.0       # glow-ctl output below this before anyone touches the probe
PRESSURE_TOL = 0.20      # refuse a fill that ends more than 20 % above the set
                         # pressure (BUILD sets one pulse under 0.5 Pa; there is no
                         # pump to come back down, so later positions only drift up)
PARK_V = -30.0           # the probe waits here between sweeps, below V_p (not a second anode)
PARK_HELP = "probe voltage between sweeps, -50 to 0 V (default -30)"
FILL_MS = 2             # short pulses (BUILD: set the needle so one adds under 0.5 Pa)


def _record(sw, magnets, p_pa=None):
    rec = {"z_mm": sw["z_mm"], "magnets": magnets, "t": sw["t"], "runs": sw["runs"],
           "v": [round(x, 4) for x in sw["v"]], "i_a": sw["i_a"],
           "rng": sw.get("rng"), "dropped": sw.get("dropped", 0),
           "over": sw.get("over", 0), "v_nominal": sw.get("v_nominal", False)}
    if p_pa is not None:
        rec["p_pa"] = round(p_pa, 3)
    return rec


def _sweep_warnings(sw):
    w = []
    if sw.get("v_nominal"):
        w.append("probe voltage not read back, the nominal staircase is used")
    if sw.get("over"):
        w.append("%d points over the 8 mA range dropped" % sw["over"])
    other = sw.get("dropped", 0) - sw.get("over", 0)
    if other > 0:
        w.append("%d points with no sample dropped" % other)
    return w


def sweep_to_vp(board, z, gas, b_mt, runs=None, out=print):
    """A quick 1 V sweep finds V_p, then the averaged fine sweep stops
    PAST_VP_V above it, so the tip stays off electron saturation, where it
    draws the most from the glow (DESIGN
    section 3). If the quick sweep finds no V_p the fine sweep runs to the top."""
    board.ensure_ready()
    coarse = board.sweep(float(z), n=1, **COARSE)
    vstop = COARSE["vstop"]
    try:
        f = langmuir.analyse(coarse["v"], coarse["i_a"], gas, b_mt=b_mt)
        if f.vp is not None:
            vstop = min(COARSE["vstop"], f.vp + PAST_VP_V)
    except langmuir.FitError:
        pass
    vstart = COARSE["vstart"]
    steps = int(round((vstop - vstart) / FINE_STEP_V))
    steps = max(10, min(400, steps))
    fine = {"vstart": vstart, "vstop": round(vstop, 2), "steps": steps}
    if runs:
        fine["n"] = runs
    board.ensure_ready()
    sw = board.sweep(float(z), **fine)
    for w in _sweep_warnings(sw):
        out("  warning: " + w)
    return sw


def _electron_flag(fit, i_a, current_ma):
    """The tip should take under 10 % of the glow current, or it changes the
    glow it measures (review P3)."""
    if fit is not None and current_ma and i_a and max(i_a) > 0.10 * current_ma * 1e-3:
        fit.flags.append("draws_glow")


def cmd_sweep(args):
    if not TRAVEL_MM[0] <= args.at <= TRAVEL_MM[1]:
        print("error: probe travel is z = 0 to 270 mm", file=sys.stderr)
        return 1
    if args.runs is not None and not 1 <= args.runs <= 16:
        print("error: --runs is 1 to 16", file=sys.stderr)
        return 1
    if not -50.0 <= args.park <= 0.0:
        print("error: --park is -50 to 0 V", file=sys.stderr)
        return 1
    if args.out and os.path.exists(args.out):
        print("error: %s exists; give a new name" % args.out, file=sys.stderr)
        return 1
    b = field.b_mt(args.at) if args.magnets == "on" else 0.0
    board = _board_for(args.link, args)
    try:
        print("bringing the board up (rail, then the self-test, glow off)...")
        res = board.prepare(park=args.park)
        if res.get("skipped"):
            print("self-test already passed since the last reset")
        else:
            print("self-test passed (max |I| %s nA)" % res.get("max_i_na"))
        if args.ask:
            input("Light the glow, then press Enter: ")
        sw = sweep_to_vp(board, args.at, args.gas, b if b else None, args.runs)
    except (BoardError, TimeoutError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    finally:
        board.safe()
        board.link.close()
    try:
        fit = langmuir.analyse(sw["v"], sw["i_a"], args.gas, b_mt=b if b else None)
    except langmuir.FitError as e:
        print("sweep done, but it did not fit: %s" % e)
        fit = None
    else:
        print("z = %.0f mm, B = %.1f mT: %s" % (sw["z_mm"], b, _fit_text(fit)))
    if args.out:
        w = profile.LogWriter(args.out, {"gas": args.gas, "magnets": args.magnets})
        w.sweep(_record(sw, args.magnets))
        w.close()
        print("wrote " + args.out)
    if args.svg:
        _write(args.svg, plot.iv_svg(sw["v"], sw["i_a"], fit,
                                     "I-V at z = %.0f mm" % sw["z_mm"]))
    return 0 if fit else 2


# ---------------------------------------------------------------- scan

class PressureHigh(BoardError):
    """The fill ended above the window: the chamber has to be pumped down."""


AR_WARN = 0.8           # warn when the argon fraction may be under 80 %


class GlowHold:
    """Holds a glow through glow-ctl at one pressure and current. It imports
    glow_host from the glow-paschen package only when it is built."""

    def __init__(self, link_spec, gas, pressure_pa, current_ma, log_path=None, out=print,
                 purged=False):
        try:
            if GLOW_HOST_DIR not in sys.path:
                sys.path.insert(0, GLOW_HOST_DIR)
            from glow_host import cli as gcli
            from glow_host.link import open_link as gopen
            from glow_host.log import RunLog
        except ImportError as e:
            raise SystemExit(
                "scan with a glow-ctl link needs the glow_host package from the glow-paschen demo, "
                "expected at %s (%s). Pass 'none' as GLOW_LINK to run without it." % (GLOW_HOST_DIR, e))
        if gas not in ("ar", "he", "air"):
            raise SystemExit("glow-ctl knows the gases air, ar and he; got %r. Use 'none' as GLOW_LINK." % gas)
        self.gcli, self.out = gcli, out
        self.gas, self.pa, self.ma = gas, pressure_pa, current_ma
        self.log = RunLog(log_path or os.devnull)
        self.log.meta(gas=gas, pressure_pa=pressure_pa, current_ma=current_ma, tool="mirror_host")
        self.session = gcli.Session(gopen(link_spec), self.log, out=lambda *_: None)
        self.session.wait(lambda: self.session.last is not None, 10.0, "the first record")
        # A lower bound on the argon fraction: the gas found before the first
        # fill counts as air, or as argon after a purge (--purged, BUILD step 6),
        # a fall in pressure between fills (pumping) takes air and argon
        # alike, a rise (the leak) is air, and each fill is argon.
        self.ar_pa, self.p_last, self.p_base = 0.0, None, None
        self.ar_frac, self.p_before = None, None
        self.purged = purged

    def step(self):
        self.session.step(0.0)

    def on(self, seconds=50.0):
        """Arm, bring the pressure up, light the glow and wait for it to settle
        (glow-ctl's own limit is 60 s per glow, so one glow per position)."""
        try:
            self._on(seconds)
        except (BoardError, TimeoutError, ConnectionError):
            raise
        except Exception as e:          # glow_host's own errors (refused, tripped)
            raise BoardError("glow-ctl: %s" % e)

    def _on(self, seconds):
        s, g = self.session, self.gcli
        if s.tripped():
            s.request({"cmd": "reset"})
            s.wait(lambda: s.last["state"] == "SAFE", 5.0, "the reset")
        if s.last["state"] == "SAFE":
            # glow-ctl boots with polarity +1 and does not store it; this rig
            # has the negative module, so set it every time before arming.
            s.request({"cmd": "set", "gas": self.gas, "polarity": -1})
            s.request({"cmd": "arm"})
        if not s.wait(lambda: s.last["state"] == "ARMED", 20.0, "ARMED"):
            raise BoardError("glow-ctl did not arm (state %s, fault %s)"
                             % (s.last["state"], s.last.get("fault")))
        p0 = g.true_pa(s, self.gas)
        if self.p_base is None:
            self.p_base = p0
            self.ar_pa = p0 if self.purged else 0.0
        if self.p_last:
            self.ar_pa *= min(1.0, p0 / self.p_last)
        p_fill = g.fill_to(s, self.gas, self.pa, FILL_MS, 3000)
        self.ar_pa += max(0.0, p_fill - p0)
        self.p_last, self.p_before = p_fill, p0
        self.ar_frac = min(1.0, self.ar_pa / p_fill) if p_fill > 0 else None
        if p_fill > (1.0 + PRESSURE_TOL) * self.pa:
            raise PressureHigh("pressure %.2f Pa is more than %d %% above %.2f Pa: "
                               "pump down, then run the scan again from this position"
                               % (p_fill, round(100 * PRESSURE_TOL), self.pa))
        s.request({"cmd": "glow", "i_ma": self.ma, "s": min(300.0, seconds)})
        if not s.wait(lambda: s.last.get("test") == "glow", 20.0, "the glow to start"):
            raise BoardError("the glow did not start")
        s.wait(lambda: False, 3.0, "the glow to settle")
        if s.tripped():
            raise BoardError("glow-ctl tripped (%s)" % s.last.get("fault"))
        self.p_pa = g.true_pa(s, self.gas)       # logged with the sweep

    def off(self):
        """Stop the glow and disarm. Returns the output voltage glow-ctl reads
        once it is SAFE; raises BoardError if it is not SAFE (or TRIP) with
        the output under 50 V, so no one is told to touch the probe."""
        s = self.session
        if s.last and s.last["state"] not in ("SAFE", "TRIP"):
            s.send({"cmd": "stop"})
            s.wait(lambda: s.last.get("test") == "none", 10.0, "the glow to stop")
            s.request({"cmd": "disarm"})
            s.wait(lambda: s.last["state"] in ("SAFE", "TRIP"), 20.0, "SAFE")

        def low():
            return (s.last and s.last["state"] in ("SAFE", "TRIP")
                    and abs(s.last.get("out") or 0.0) < GLOW_SAFE_V)
        s.wait(low, 10.0, "the output to fall")
        if not low():
            last = s.last or {}
            raise BoardError("glow-ctl is not safe (state %s, output %s V): do not "
                             "touch the probe; key off and check the dump"
                             % (last.get("state"), last.get("out")))
        return s.last.get("out")

    def close(self):
        self.session.close()


def run_scan(board, positions, magnets, gas, log, glow=None, ask=None, out=print,
             runs=None, current_ma=None, pressure_pa=None):
    """For each position: ask for the probe to be moved (HV off and under
    50 V), light the glow, sweep, switch the glow off. With no glow link the
    operator lights and stops the glow when asked. Returns the sweep records."""
    done = []
    for z in positions:
        if ask:
            ask("move", z)
            if not glow:
                ask("light", z)
        b = field.b_mt(z) if magnets == "on" else None
        p_pa = pressure_pa
        if glow:
            try:
                glow.on()
            except PressureHigh as e:
                # the leak fills the chamber up over a scan: refills are expected
                if not ask:
                    raise
                out("z = %g mm: %s" % (z, e))
                glow.off()
                ask("pump", z)
                glow.on()
            p_pa = glow.p_pa
            if glow.ar_frac is not None and glow.ar_frac < AR_WARN:
                out("z = %g mm: argon may be as little as %.0f %% of the gas: purge "
                    "(BUILD step 6) or pump down and refill" % (z, 100 * glow.ar_frac))
            board.side = glow.step
        try:
            sw = sweep_to_vp(board, z, gas, b, runs, out)
        finally:
            board.side = None
            if glow:
                v = glow.off()
                out("glow off, glow-ctl output %.0f V" % (v or 0.0))
            elif ask:
                ask("off", z)
        rec = _record(sw, magnets, p_pa)
        if glow and glow.ar_frac is not None:
            rec["ar_frac_min"] = round(glow.ar_frac, 3)
            rec["p_before_pa"] = round(glow.p_before, 3)
            rec["p_base_pa"] = round(glow.p_base, 3)
        log.sweep(rec)
        done.append(rec)
        try:
            f = langmuir.analyse(sw["v"], sw["i_a"], gas, b_mt=b)
            _electron_flag(f, sw["i_a"], current_ma)
            out("z = %3.0f mm: %s" % (z, _fit_text(f)))
        except langmuir.FitError as e:
            out("z = %3.0f mm: swept, but no fit (%s)" % (z, e))
    return done


SIM_LINKS = ("exec:", "tcp:")


def _is_sim(spec):
    return spec.lower() == "none" or spec.startswith(SIM_LINKS)


def _ask_factory(args):
    if args.yes:
        return None

    def ask(stage, z):
        if stage == "move":
            input("HV disarmed and glow-ctl output under 50 V? Then move the probe "
                  "by its insulated handle to z = %g mm from the grounded plate, "
                  "and press Enter: " % z)
        elif stage == "light":
            input("Set %g Pa %s (pump down first if it is above), light the glow "
                  "at %g mA, then press Enter: " % (args.pressure, args.gas, args.current))
        elif stage == "pump":
            input("The glow is off and the HV disarmed. Open the isolation valve, pump "
                  "down to base, close it again, then press Enter to refill: ")
        else:
            input("Stop the glow and disarm the HV, then press Enter: ")
    return ask


def cmd_scan(args):
    try:
        positions = ([float(x) for x in args.positions.split(",")]
                     if args.positions else DEFAULT_POSITIONS)
    except ValueError:
        print("error: --positions is a comma list of numbers", file=sys.stderr)
        return 1
    if any(z < TRAVEL_MM[0] or z > TRAVEL_MM[1] for z in positions):
        print("error: probe travel is z = 0 to 270 mm", file=sys.stderr)
        return 1
    if not (args.pressure > 0 and args.current > 0):
        print("error: --pressure and --current must be above 0", file=sys.stderr)
        return 1
    if args.runs is not None and not 1 <= args.runs <= 16:
        print("error: --runs is 1 to 16", file=sys.stderr)
        return 1
    if not -50.0 <= args.park <= 0.0:
        print("error: --park is -50 to 0 V", file=sys.stderr)
        return 1
    if args.yes and not (_is_sim(args.probe_link) and _is_sim(args.glow_link)):
        print("error: --yes is only for the sim (exec: or tcp: links); on the rig "
              "the operator answers each prompt", file=sys.stderr)
        return 1
    if os.path.exists(args.out):
        print("error: %s exists; give a new name" % args.out, file=sys.stderr)
        return 1
    meta = {"gas": args.gas, "pressure_pa": args.pressure, "current_ma": args.current,
            "magnets": args.magnets, "park_v": args.park, "purged": args.purged,
            "tool": "mirror_host"}
    glow = None
    if args.glow_link.lower() != "none":
        glow = GlowHold(args.glow_link, args.gas, args.pressure, args.current,
                        (args.out + ".glow.jsonl") if args.out else None,
                        purged=args.purged)
    log = profile.LogWriter(args.out, meta)
    board = _board_for(args.probe_link, args)
    code = 0
    try:
        print("bringing the board up (rail, then the self-test, glow off)...")
        board.prepare(park=args.park)
        recs = run_scan(board, positions, args.magnets, args.gas, log, glow,
                        _ask_factory(args), runs=args.runs, current_ma=args.current,
                        pressure_pa=None if glow else args.pressure)
    except (BoardError, TimeoutError, ConnectionError) as e:
        print("scan stopped: %s" % e, file=sys.stderr)
        code = 1
    except KeyboardInterrupt:
        print("scan stopped by the operator", file=sys.stderr)
        code = 1
    finally:
        board.safe()
        board.link.close()
        if glow:
            try:
                glow.off()
            except Exception as e:      # the glow side trips safe by itself
                print("could not switch the glow off cleanly (%s); it trips on host_lost" % e,
                      file=sys.stderr)
            glow.close()
        log.close()
    print("wrote " + args.out)
    return code


# ---------------------------------------------------------------- report, plot

def cmd_report(args):
    meta, sweeps = profile.read_log(args.log)
    gas = args.gas or meta.get("gas", "ar")
    prof = profile.build_profile(sweeps, gas)
    bits = ["gas %s" % gas]
    if meta.get("pressure_pa") is not None:
        bits.append("%g Pa" % meta["pressure_pa"])
    if meta.get("current_ma") is not None:
        bits.append("%g mA" % meta["current_ma"])
    print("Run %s: %s, %d sweeps" % (os.path.basename(args.log), ", ".join(bits), len(sweeps)))
    for mag in ("on", "off"):
        if prof[mag]:
            print()
            print(profile.format_table(prof[mag], "Magnets " + mag))
    cmp_rows = profile.compare(prof)
    if cmp_rows:
        print("\nMagnets on over off:   z_mm   n_on/n_off   Te_on   Te_off")
        for z, ratio, ton, toff in cmp_rows:
            print("                    %6.0f %12s %7s %8s" % (
                z, "-" if ratio is None else "%.2f" % ratio,
                "-" if ton is None else "%.2f" % ton, "-" if toff is None else "%.2f" % toff))
    print("\nTe is shown only where r_ce/r_probe > 1; n there uses Te from the nearest usable positions (te_assumed).")
    return 0


def cmd_plot(args):
    meta, sweeps = profile.read_log(args.log)
    gas = meta.get("gas", "ar")
    prefix = args.prefix or os.path.splitext(args.log)[0]
    prof = profile.build_profile(sweeps, gas)
    _write(prefix + "-profile.svg", plot.profile_svg(prof, "Axial profile, " + gas))
    if args.iv:
        for s, row in zip(sweeps, profile.analyse_sweeps(sweeps, gas)):
            name = "%s-iv-%s-%03d.svg" % (prefix, row["magnets"], round(row["z_mm"]))
            _write(name, plot.iv_svg(s["v"], s["i_a"], row["fit"], "I-V at z = %.0f mm" % row["z_mm"]))
    return 0


# ---------------------------------------------------------------- main

def build_parser():
    p = argparse.ArgumentParser(prog="mirror_host", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("field", help="print the field table and flux tube radii")
    f.add_argument("--r-mid", type=float, action="append",
                   help="flux tube radius at the mid-plane in mm (repeatable; default 23.5)")
    f.add_argument("--te", type=float, default=3.0, help="Te in eV for r_ce/r_probe (default 3)")
    f.add_argument("--svg", help="also write the field and flux tube plot")
    f.set_defaults(fn=cmd_field)

    s = sub.add_parser("sweep", help="one averaged sweep at a position")
    s.add_argument("link", help="/dev/ttyACM0, tcp:HOST:PORT or exec:COMMAND")
    s.add_argument("--at", type=float, required=True, help="probe position z in mm")
    s.add_argument("--magnets", choices=("on", "off"), required=True)
    s.add_argument("--gas", default="ar", choices=sorted(langmuir.GAS_AMU))
    s.add_argument("--runs", type=int, help="sweeps averaged by the board (default: the board's)")
    s.add_argument("--park", type=float, default=PARK_V, help=PARK_HELP)
    s.add_argument("--out", help="run log to write")
    s.add_argument("--svg", help="I-V plot with the fits")
    s.add_argument("--ask", action="store_true", help="wait for Enter before sweeping "
                   "(light the glow by hand after the self-test)")
    s.set_defaults(fn=cmd_sweep)

    c = sub.add_parser("scan", help="guided axial scan with the glow held through glow-ctl")
    c.add_argument("probe_link")
    c.add_argument("glow_link", help="glow-ctl link, or 'none' to hold the glow by hand")
    c.add_argument("--gas", default="ar", choices=sorted(langmuir.GAS_AMU))
    c.add_argument("--pressure", type=float, required=True, help="Pa")
    c.add_argument("--current", type=float, required=True, help="glow current in mA")
    c.add_argument("--magnets", choices=("on", "off"), required=True)
    c.add_argument("--runs", type=int, help="sweeps averaged per position (1-16)")
    c.add_argument("--park", type=float, default=PARK_V, help=PARK_HELP)
    c.add_argument("--purged", action="store_true",
                   help="the chamber was purged with the run gas (BUILD step 6): count "
                        "the gas found before the first fill as that gas, not air")
    c.add_argument("--positions", help="comma list of z in mm (default 0,30,...,270 with 140)")
    c.add_argument("--out", default=None, help="run log (default scan-DATE.jsonl)")
    c.add_argument("--yes", action="store_true", help="do not wait for the operator (the sim)")
    c.set_defaults(fn=cmd_scan)

    r = sub.add_parser("report", help="profile tables from a run log")
    r.add_argument("log")
    r.add_argument("--gas", choices=sorted(langmuir.GAS_AMU))
    r.set_defaults(fn=cmd_report)

    g = sub.add_parser("plot", help="SVG profile (and I-V curves) from a run log")
    g.add_argument("log")
    g.add_argument("--prefix", help="output name prefix (default: the log's name)")
    g.add_argument("--iv", action="store_true", help="also one I-V plot per sweep")
    g.set_defaults(fn=cmd_plot)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.cmd == "scan" and not args.out:
        args.out = time.strftime("scan-%Y%m%d-%H%M%S.jsonl")
    try:
        return args.fn(args)
    except (BoardError, TimeoutError, ConnectionError, langmuir.FitError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
