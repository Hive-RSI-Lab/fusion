"""Byte pipes to the coil driver: USB serial, TCP (QEMU's serial port), or a
local program such as the desktop simulator.

  /dev/ttyACM0  or  COM5         USB serial (the board's USB-Serial-JTAG)
  tcp:127.0.0.1:5555             the firmware running in QEMU
  exec:../sim/build-host/hts_sim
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
