"""Shared helpers: build the simulator once and run scripts through it."""

import json
import os
import subprocess

SIM_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "sim")
SIM = os.path.abspath(os.path.join(SIM_DIR, "build-host", "fusor_sim"))


def build_sim():
    subprocess.run(["make", "-s", "-C", SIM_DIR], check=True)


def run_script(tmp, name, steps, seconds, seed=1):
    """steps: [(seconds, line)]. Returns the path of the telemetry file."""
    script = os.path.join(tmp, name + ".txt")
    out = os.path.join(tmp, name + ".jsonl")
    with open(script, "w") as f:
        for at, line in steps:
            f.write(f"{at} {line if isinstance(line, str) else json.dumps(line)}\n")
    with open(out, "w") as f:
        subprocess.run([SIM, "--script", script, "--seconds", str(seconds),
                        "--seed", str(seed)], stdout=f, check=True)
    return out


def fusion_run(tmp, name, h2=False, hv_seconds=150, kv=35, seed=1, faults=()):
    """400 s of background with the pump on, then one HV run."""
    start = 401
    steps = [(0, "!h2 1" if h2 else "!h2 0"), (1, {"cmd": "pump", "on": True}),
             (390, "!interlock_open 1"), (391, "!interlock_open 0"),  # the loop-open test
             (400, {"cmd": "arm"}), (start, {"cmd": "start", "kv": kv, "ma": 10}),
             *faults, (start + hv_seconds, {"cmd": "stop"})]
    steps.sort(key=lambda s: s[0])
    return run_script(tmp, name, steps, start + hv_seconds + 10, seed)


def record(t, state="SAFE", n_tot=0, hv=False, kv=0.0, arcs=0, **kw):
    r = {"t": int(t), "kv": kv, "ma": 0.0, "p1": None, "p2": None, "n_cps": 0,
         "gm_cps": 0, "state": state, "n_tot": n_tot, "gm_tot": 0, "set_kv": 0.0,
         "target_kv": 0.0, "p_sp": 0.0, "valve": 0.0, "il": True, "arcs": arcs,
         "pump": False, "hv": hv, "armed": False, "fault": "none"}
    r.update(kw)
    return r
