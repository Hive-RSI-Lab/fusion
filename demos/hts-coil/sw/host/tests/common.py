"""Shared helpers: build the desktop sim once and run scripts through it."""

import json
import os
import subprocess

SIM_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sim"))
SIM = os.path.join(SIM_DIR, "build-host", "hts_sim")


def build_sim():
    subprocess.run(["make", "-s", "-C", SIM_DIR], check=True)


def run_script(tmp, name, steps, seconds, seed=1):
    """steps: [(seconds, line or dict)]. Returns the path of the output, which
    is a run log in the board's own format."""
    script = os.path.join(tmp, name + ".txt")
    out = os.path.join(tmp, name + ".jsonl")
    with open(script, "w") as f:
        for at, line in steps:
            f.write(f"{at} {line if isinstance(line, str) else json.dumps(line)}\n")
    with open(out, "w") as f:
        subprocess.run([SIM, "--script", script, "--seconds", str(seconds),
                        "--seed", str(seed)], stdout=f, check=True)
    return out


def session(ni, ic=30, n=25, stair_ms=1000):
    """The full measurement sequence: a ramp, a staircase, a step, a cal."""
    return [(0, f"!ic {ic}"), (0, f"!n {n}"), (0, f"!ni {1 if ni else 0}"),
            (0.5, "!reset"), (1, {"cmd": "arm"}),
            (3, {"cmd": "ramp", "a": 10, "aps": 5}),
            (7, {"cmd": "ramp", "a": 0, "aps": 5}),
            (11, {"cmd": "staircase", "step": 2, "a": 40, "ms": stair_ms}),
            (40, {"cmd": "ramp", "a": 10, "aps": 10}),
            (42, {"cmd": "step", "a": 15, "ms": 2000}),
            (46, {"cmd": "ramp", "a": 0, "aps": 10}),
            (50, {"cmd": "cal"})]
