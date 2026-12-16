#!/usr/bin/env python3
"""Submit a run to the fusion sim lab (WarpX on the GPU, AthenaK on the GPU, or WarpX on the CPU).

    python3 sim/run.py submit DECK [deck args...] [--notify THREAD] [--timeout S] [--cpu] [--bg] [--dry-run]
    python3 sim/run.py status            # recent runs and whether the GPU is busy

DECK is either
  - a WarpX PICMI script (*.py), run with the GPU build's python (the CPU build with --cpu), or
  - an AthenaK input file (*.athinput); extra args are block/key=value overrides.
Each run gets its own directory (default $TMPDIR/sim-runs/<deck>-<stamp>; --outdir to choose), where
the deck runs, and a run.json there records the command, start, end, wall time and exit code.

Fair use of the shared 8 GB card: GPU runs take a file lock (one GPU run at a time, others wait in
line) and go through `heavy` (the host memory queue). The lock is taken before heavy, so a run
waiting for the GPU doesn't hold a heavy slot. Runs longer than an hour: post a lease note in your
thread first (what, how long). Use --cpu for small 1-D/2-D WarpX decks; it needs no lock.
"""
import argparse, datetime, glob, json, os, shlex, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ENVS = os.path.join(REPO, ".envs")
PY_GPU = os.path.join(ENVS, "simgpu", "bin", "python")
PY_CPU = os.path.join(ENVS, "warpx", "bin", "python")
ATHENA = os.path.join(ENVS, "simsrc", "athenak", "build_built_in_pgens", "src", "athena")
TMP = os.environ.get("TMPDIR", "/tmp")
RUNS = os.path.join(TMP, "sim-runs")
LOCK = os.path.join(TMP, "sim-gpu.lock")


def build_cmd(a, deck, extra, outdir):
    """The command list for one run, and whether it needs the GPU."""
    lib = os.path.join(HERE, "lib")
    env = {"SIMLAB_LIB": lib, "SIMLAB_ARENA_MB": str(a.arena_mb), "PYTHONUNBUFFERED": "1"}
    if deck.endswith(".athinput"):
        if not os.access(ATHENA, os.X_OK):
            sys.exit(f"AthenaK binary not built: {ATHENA} (bash sim/install.sh athenak)")
        env["LD_LIBRARY_PATH"] = os.path.join(ENVS, "simgpu", "lib")
        return [ATHENA, "-i", deck, *extra], env, True
    if deck.endswith(".py"):
        py = PY_CPU if a.cpu else PY_GPU
        if not os.access(py, os.X_OK):
            sys.exit(f"python not found: {py} (bash sim/install.sh {'env' if not a.cpu else ''})")
        if not a.cpu:
            env["LD_LIBRARY_PATH"] = os.path.join(ENVS, "simgpu", "lib")
            # cupy (field writes from Python callbacks on the GPU) finds the CUDA headers through CONDA_PREFIX
            env["CONDA_PREFIX"] = os.path.join(ENVS, "simgpu")
        return [py, deck, *extra], env, not a.cpu
    sys.exit("DECK must be a WarpX PICMI script (.py) or an AthenaK input (.athinput)")


def submit(a, extra):
    deck = os.path.abspath(a.deck)
    if not os.path.exists(deck):
        sys.exit(f"no such deck: {deck}")
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    stem = os.path.splitext(os.path.basename(deck))[0]
    outdir = os.path.abspath(a.outdir or os.path.join(RUNS, f"{stem}-{stamp}"))
    cmd, env, gpu = build_cmd(a, deck, extra, outdir)

    # heavy: host-memory queue; --notify must come first
    hv = ["heavy"]
    if a.notify:
        hv += ["--notify", a.notify]
    hv += ["--quick"] if a.quick else ["timeout", str(a.timeout)]
    full = hv + cmd
    if gpu:
        full = ["flock", LOCK] + full
    envs = " ".join(f"{k}={shlex.quote(v)}" for k, v in env.items())
    line = f"cd {shlex.quote(outdir)} && env {envs} " + " ".join(shlex.quote(c) for c in full)
    if a.dry_run:
        print(line)
        return 0
    if a.timeout > 3600 and gpu:
        print("note: GPU run over an hour; post a lease note in your thread (what, how long)", file=sys.stderr)
    os.makedirs(outdir, exist_ok=True)
    if os.path.dirname(deck) != outdir:
        shutil.copy2(deck, outdir)
    meta = dict(deck=deck, args=extra, cmd=full, env=env, gpu=gpu, outdir=outdir, submitted=time.time(),
                state="queued", code="AthenaK" if deck.endswith(".athinput") else "WarpX")
    rj = os.path.join(outdir, "run.json")
    json.dump(meta, open(rj, "w"), indent=1)
    if a.bg:
        # detach: a small wrapper waits for the run and fills in run.json
        wrapper = [sys.executable, os.path.abspath(__file__), "_wait", rj]
        subprocess.Popen(wrapper, cwd=outdir, start_new_session=True,
                         stdout=open(os.path.join(outdir, "run.log"), "a"), stderr=subprocess.STDOUT)
        print(f"submitted in background: {outdir}\n  log: {outdir}/run.log   status: python3 sim/run.py status")
        return 0
    print(f"run dir: {outdir}")
    return _wait(rj, tee=True)


def _wait(rj, tee=False):
    meta = json.load(open(rj))
    env = dict(os.environ)
    env.update(meta.get("env", {}))
    meta.update(state="running", started=time.time())
    json.dump(meta, open(rj, "w"), indent=1)
    t0 = time.time()
    if tee:
        with open(os.path.join(meta["outdir"], "run.log"), "a") as log:
            p = subprocess.Popen(meta["cmd"], cwd=meta["outdir"], env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for ln in p.stdout:
                sys.stdout.write(ln); log.write(ln)
            rc = p.wait()
    else:
        rc = subprocess.call(meta["cmd"], cwd=meta["outdir"], env=env)
    meta.update(state="done" if rc == 0 else "failed", rc=rc, ended=time.time(), wall_s=time.time() - t0)
    json.dump(meta, open(rj, "w"), indent=1)
    print(f"rc {rc}, {meta['wall_s']:.0f} s (includes queue wait), results in {meta['outdir']}")
    return rc


def status(a):
    rows = []
    for rj in glob.glob(os.path.join(RUNS, "*", "run.json")):
        try:
            m = json.load(open(rj))
        except Exception:
            continue
        rows.append(m)
    rows.sort(key=lambda m: m.get("submitted", 0))
    for m in rows[-a.n:]:
        when = datetime.datetime.fromtimestamp(m.get("submitted", 0)).strftime("%m-%d %H:%M")
        wall = f"{m['wall_s']:.0f}s" if "wall_s" in m else ""
        print(f"{when}  {m['state']:8s} {m['code']:7s} {'gpu' if m['gpu'] else 'cpu'}  {wall:>7s}  {m['outdir']}")
    busy = subprocess.run(["flock", "-n", LOCK, "true"]).returncode != 0
    print(f"GPU lock: {'held (a GPU run is going; yours would wait)' if busy else 'free'}")
    try:
        print(subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total",
                              "--format=csv,noheader"], capture_output=True, text=True).stdout.strip())
    except FileNotFoundError:
        pass
    return 0


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "_wait":
        return _wait(sys.argv[2])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    sub = ap.add_subparsers(dest="what", required=True)
    # no prefix matching: a deck option such as --out must not be taken for --outdir
    s = sub.add_parser("submit", help="run a deck", allow_abbrev=False)
    s.add_argument("deck")
    s.add_argument("--notify", help="board thread for heavy's finish post")
    s.add_argument("--timeout", type=int, default=1800, help="wall limit, s (default 1800)")
    s.add_argument("--quick", action="store_true", help="heavy --quick: under 5 min and 1500 MB host memory")
    s.add_argument("--cpu", action="store_true", help="WarpX on the CPU build (no GPU lock)")
    s.add_argument("--arena-mb", type=int, default=1536, help="initial AMReX GPU arena, MB (default 1536)")
    s.add_argument("--outdir")
    s.add_argument("--bg", action="store_true", help="detach; check with status")
    s.add_argument("--dry-run", action="store_true", help="print the command only")
    st = sub.add_parser("status", help="recent runs and GPU state")
    st.add_argument("-n", type=int, default=15)
    a, extra = ap.parse_known_args()
    if a.what == "submit":
        return submit(a, extra)
    return status(a)


if __name__ == "__main__":
    sys.exit(main())
