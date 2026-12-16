"""Byte pipes to the probe board: USB serial, TCP (QEMU's serial port), or a
local program such as the desktop simulator.

  /dev/ttyACM0  or  COM5         USB serial (the board's USB-Serial-JTAG)
  tcp:127.0.0.1:5555             the firmware running in QEMU
  exec:../sim/build-host/probe_sim
"""

import os
import select
import shlex
import socket
import subprocess


class Link:
    """read(timeout) returns whole lines; raises ConnectionError at the end."""

    def __init__(self):
        self._buf = b""

    def read(self, timeout=0.1):
        data = self._recv(timeout)
        if data:
            self._buf += data
        if len(self._buf) > 65536:          # no newline for 64 kB: noise
            self._buf = self._buf[-4096:]
        *lines, self._buf = self._buf.split(b"\n")
        return [ln.decode("utf-8", "replace").rstrip("\r") for ln in lines]

    def send(self, line):
        self._send(line.encode() + b"\n")


class TcpLink(Link):
    def __init__(self, host, port):
        super().__init__()
        self.sock = socket.create_connection((host, port), timeout=5)

    def _recv(self, timeout):
        if not select.select([self.sock], [], [], timeout)[0]:
            return b""
        data = self.sock.recv(4096)
        if not data:
            raise ConnectionError("the other end closed the connection")
        return data

    def _send(self, data):
        self.sock.sendall(data)

    def close(self):
        self.sock.close()


class ExecLink(Link):
    def __init__(self, command):
        super().__init__()
        self.proc = subprocess.Popen(shlex.split(command), stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE)

    def _recv(self, timeout):
        fd = self.proc.stdout.fileno()
        if not select.select([fd], [], [], timeout)[0]:
            return b""
        data = os.read(fd, 4096)
        if not data:
            raise ConnectionError("program ended")
        return data

    def _send(self, data):
        self.proc.stdin.write(data)
        self.proc.stdin.flush()

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()


class SerialLink(Link):
    def __init__(self, port, baud=115200):
        super().__init__()
        try:
            import serial
        except ImportError as e:
            raise SystemExit("serial ports need pyserial: pip install pyserial") from e
        # DTR/RTS low so that opening the port does not reset the board.
        self.ser = serial.Serial()
        self.ser.port, self.ser.baudrate = port, baud
        self.ser.dtr = self.ser.rts = False
        self.ser.timeout = 0.05
        self.ser.write_timeout = 1.0
        self.ser.open()

    def _recv(self, timeout):
        self.ser.timeout = timeout
        first = self.ser.read(1)
        return first + self.ser.read(self.ser.in_waiting) if first else b""

    def _send(self, data):
        self.ser.write(data)

    def close(self):
        self.ser.close()


def open_link(spec):
    if spec.startswith("tcp:"):
        host, _, port = spec[4:].rpartition(":")
        return TcpLink(host, int(port))
    if spec.startswith("exec:"):
        return ExecLink(spec[5:])
    return SerialLink(spec)


class BoardError(Exception):
    pass


class Refused(BoardError):
    """The board answered a command with ok:false."""


class Tripped(BoardError):
    """The board tripped while the host was waiting on it."""


class Board:
    """The probe board's JSON lines over a Link.

    Keeps the last status, the events and the sweep records, and pings while it
    waits (the firmware trips if a sweep goes 3 s without a command).
    """

    PING_S = 0.5

    def __init__(self, link, log=None):
        self.link = link
        self.log = log                  # optional callable(direction, text)
        self.status = {}
        self.events = []
        self.sweeps = []
        self.replies = []
        self._last_ping = 0.0
        self.side = None                # called on every wait tick (a second board)

    # -- lines in and out
    def send(self, cmd):
        import json
        text = json.dumps(cmd, separators=(",", ":"))
        if self.log:
            self.log("tx", text)
        self.link.send(text)

    def pump(self, timeout=0.1):
        import json
        got = []
        for line in self.link.read(timeout):
            if self.log:
                self.log("rx", line)
            try:
                o = json.loads(line)
            except ValueError:
                continue                # boot text and the like
            if not isinstance(o, dict):
                continue
            got.append(o)
            rec = o.get("rec")
            if rec == "status":
                self.status = o
            elif rec == "event":
                self.events.append(o)
            elif rec == "sweep":
                self.sweeps.append(o)
            elif "reply" in o:
                self.replies.append(o)
        return got

    def ping(self):
        import time
        self._last_ping = time.monotonic()
        self.send({"cmd": "ping"})

    def _tick(self, timeout):
        import time
        if time.monotonic() - self._last_ping >= self.PING_S:
            self.ping()
        if self.side:
            self.side()
        return self.pump(timeout)

    # -- waiting
    def wait(self, pred, timeout, what="the board"):
        """Pump until pred() is true. Raises Tripped if a trip arrives that the
        caller is not waiting for, TimeoutError at the deadline."""
        import time
        end = time.monotonic() + timeout
        n_ev = len(self.events)
        while True:
            if pred():
                return
            for ev in self.events[n_ev:]:
                if ev.get("event") == "trip":
                    raise Tripped("board tripped: %s" % ev.get("fault"))
            n_ev = len(self.events)
            if self.status.get("state") == "TRIP" and not pred():
                raise Tripped("board is in TRIP (%s)" % self.status.get("fault"))
            if time.monotonic() > end:
                raise TimeoutError("timed out waiting for " + what)
            self._tick(0.05)

    def request(self, cmd, timeout=5.0):
        """Send {"cmd": name, ...} and wait for its reply. Raises Refused."""
        name = cmd["cmd"]
        mark = len(self.replies)
        self.send(cmd)
        import time
        end = time.monotonic() + timeout
        while True:
            for r in self.replies[mark:]:
                if r.get("reply") == name:
                    if not r.get("ok"):
                        raise Refused("%s refused: %s" % (name, r.get("err", "?")))
                    return r
            if time.monotonic() > end:
                raise TimeoutError("no reply to " + name)
            self._tick(0.05)

    def state(self):
        return self.status.get("state")

    def wait_state(self, state, timeout):
        self.wait(lambda: self.state() == state, timeout, "state " + state)

    # -- the procedures
    def ensure_ready(self, timeout=30.0):
        """Bring the board back to READY. It drops to SAFE by itself after
        10 s with no command (a prompt the operator sat at); the self-test
        result survives that, so this does not repeat the self-test."""
        self.request({"cmd": "status"})
        self.wait(lambda: bool(self.status), 5.0, "a status line")
        if self.state() == "TRIP":
            raise Tripped("board is in TRIP (%s)" % self.status.get("fault"))
        if self.state() == "SAFE":
            self.request({"cmd": "ready"})
        self.wait_state("READY", timeout)

    def prepare(self, timeout=30.0, force_selftest=False, park=None):
        """Reset a trip, bring the rail up, run the self-test unless the board
        says it already passed one since its last reset (status "selftest":1).
        Raises BoardError if the self-test fails. Then sets the park voltage
        (where the probe waits between sweeps) when one is given. Returns the
        self-test event, or {"pass": 1, "skipped": True} when it was not repeated."""
        self.request({"cmd": "status"})
        self.wait(lambda: bool(self.status), 5.0, "a status line")
        if self.state() == "TRIP":
            self.request({"cmd": "reset"})
            self.wait_state("SAFE", 5.0)
        if self.state() == "SAFE":
            self.request({"cmd": "ready"})
        self.wait_state("READY", timeout)
        if self.status.get("selftest") == 1 and not force_selftest:
            self._park(park)
            return {"pass": 1, "skipped": True}
        n = len(self.events)
        self.request({"cmd": "selftest"})
        self.wait(lambda: any(e.get("event") == "selftest" for e in self.events[n:]),
                  timeout, "the self-test result")
        res = [e for e in self.events[n:] if e.get("event") == "selftest"][-1]
        # The event comes at the end of the self-test sweep; the board then
        # ramps back to 0 V and refuses a set until it is READY again.
        self.wait_state("READY", 5.0)
        if not res.get("pass"):
            raise BoardError("self-test failed (worst %s nA off the line, max dV %s V, "
                             "offset %s uA, leak %s nS): is the glow off, the probe "
                             "out of the plasma, and the cover shut?"
                             % (res.get("max_i_na"), res.get("max_dv"),
                                res.get("off_ua"), res.get("leak_ns")))
        self._park(park)
        return res

    def _park(self, park):
        if park is not None:
            self.request({"cmd": "set", "park": float(park)})

    def sweep(self, z_mm=None, timeout=30.0, **settings):
        """One averaged sweep. Returns a dict: z_mm, t, v (V), i_a (A), runs."""
        if z_mm is not None:
            settings["z_mm"] = z_mm
        if settings:
            self.request(dict(settings, cmd="set"))
        mark = len(self.sweeps)
        self.request({"cmd": "sweep"})
        self.wait(lambda: len(self.sweeps) > mark, timeout, "the sweep record")
        rec = self.sweeps[-1]
        self.wait_state("READY", 5.0)        # the board returns to park first
        return decode_sweep(rec)

    def stop(self):
        try:
            self.request({"cmd": "stop"}, 2.0)
        except (BoardError, TimeoutError):
            pass

    def safe(self):
        """End of a session: stop any sweep, then reset, which takes READY
        to SAFE at once (the rail off) rather than after the 10 s idle drop."""
        self.stop()
        try:
            self.request({"cmd": "reset"}, 2.0)
        except (BoardError, TimeoutError):
            pass


def decode_sweep(rec):
    """A board sweep record to volts and amperes.

    The measured probe voltage is used when it is complete and rising, else
    the nominal staircase, and the result says so ("v_nominal": True).
    Points the board could not measure (null, range '?') and points that
    went over range on HIGH (range 'X') are dropped; "dropped" counts them
    and "rng" keeps the range letters of the points that are left."""
    n = int(rec["n"])
    vs, ve = float(rec["vstart"]), float(rec["vstop"])
    nominal = [vs + (ve - vs) * k / (n - 1) for k in range(n)]
    i_raw = rec.get("i_ua")
    if not isinstance(i_raw, list) or len(i_raw) != n:
        raise BoardError("sweep record has %s currents for %d points"
                         % (len(i_raw) if isinstance(i_raw, list) else "no", n))
    vp = rec.get("vp")
    v, v_nominal = nominal, True
    if isinstance(vp, list) and len(vp) == n:
        known = [(k, x) for k, x in enumerate(vp) if x is not None]
        if len(known) == n and all(b > a for (_, a), (_, b) in zip(known, known[1:])):
            v, v_nominal = [float(x) for x in vp], False
    rng = rec.get("rng")
    if not isinstance(rng, str) or len(rng) != n:
        rng = None
    keep = [k for k in range(n)
            if i_raw[k] is not None and (rng is None or rng[k] not in "X?")]
    return {"z_mm": rec.get("z_mm"), "t": rec.get("t"), "seq": rec.get("seq"),
            "runs": rec.get("runs"),
            "v": [v[k] for k in keep],
            "i_a": [float(i_raw[k]) * 1e-6 for k in keep],
            "rng": "".join(rng[k] for k in keep) if rng else None,
            "dropped": n - len(keep), "over": rng.count("X") if rng else 0,
            "v_nominal": v_nominal}
