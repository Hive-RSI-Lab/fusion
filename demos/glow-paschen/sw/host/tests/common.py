"""Shared helpers: build the desktop sim once and run scripts through it."""

import json
import os
import subprocess

SIM_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sim"))
SIM = os.path.join(SIM_DIR, "build-host", "glow_sim")


def build_sim():
    subprocess.run(["make", "-s", "-C", SIM_DIR], check=True)


def run_script(tmp, name, steps, seconds, seed=1):
    """steps: [(seconds, line or dict)]. Returns the path of the output: the
    board's lines as the sim printed them (not yet a run log)."""
    script = os.path.join(tmp, name + ".txt")
    out = os.path.join(tmp, name + ".out")
    with open(script, "w") as f:
        for at, line in steps:
            f.write(f"{at} {line if isinstance(line, str) else json.dumps(line)}\n")
    with open(out, "w") as f:
        subprocess.run([SIM, "--script", script, "--seconds", str(seconds),
                        "--seed", str(seed)], stdout=f, check=True)
    return out


def lines(path):
    """The sim's output as parsed objects."""
    with open(path) as f:
        return [json.loads(ln) for ln in f if ln.startswith("{")]
