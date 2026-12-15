"""Shared helpers for fusion sim-lab decks (WarpX PICMI scripts and their analysis).

A deck does:
    import sys, os; sys.path.insert(0, os.environ.get("SIMLAB_LIB", "<repo>/sim/lib"))
    import simlab
    sim = picmi.Simulation(..., **simlab.warpx_kwargs())
    ...
    simlab.write_result("result.json", {...})

run.py sets SIMLAB_LIB and SIMLAB_ARENA_MB. The GPU is 8 GB and shared, so the AMReX arena
starts small (default 1536 MB) and grows on demand instead of grabbing 3/4 of the card.
"""
import json, math, os, time
import numpy as np

QE = 1.602176634e-19
ME = 9.1093837015e-31
MP = 1.67262192369e-27
AMU = 1.66053906660e-27
EPS0 = 8.8541878128e-12
MU0 = 1.25663706212e-6
C = 299792458.0
M_D = 2.01410177811 * AMU          # deuteron mass would subtract me; WarpX examples use atomic mass, so do we
M_T = 3.01604928 * AMU
M_HE4 = 4.00260325413 * AMU


def warpx_kwargs():
    """Extra picmi.Simulation kwargs for the shared GPU (harmless on the CPU build)."""
    mb = int(os.environ.get("SIMLAB_ARENA_MB", "1536"))
    return dict(amrex_the_arena_init_size=mb * 1024 * 1024, amrex_the_arena_is_managed=False)


def fit_exp(t, y, tmin=None, tmax=None):
    """Least-squares fit of log(y) = log(A) + g t on [tmin, tmax]. Returns (g, A, r2)."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    m = np.isfinite(y) & (y > 0)
    if tmin is not None: m &= t >= tmin
    if tmax is not None: m &= t <= tmax
    if m.sum() < 3:
        return float("nan"), float("nan"), float("nan")
    p = np.polyfit(t[m], np.log(y[m]), 1)
    res = np.log(y[m]) - np.polyval(p, t[m])
    r2 = 1 - res.var() / max(np.log(y[m]).var(), 1e-300)
    return float(p[0]), float(math.exp(p[1])), float(r2)


def peaks(t, y):
    """Indices of local maxima of y (strict, interior)."""
    y = np.asarray(y)
    return np.where((y[1:-1] > y[:-2]) & (y[1:-1] >= y[2:]))[0] + 1


def write_result(path, d):
    d = dict(d)
    d.setdefault("written", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    with open(path, "w") as f:
        json.dump(d, f, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o))
    print("wrote", path)


def check(name, measured, expected, rel_tol=None, abs_tol=None):
    """One measured-vs-theory line for a validation table."""
    err = measured - expected
    rel = abs(err) / abs(expected) if expected else float("inf")
    ok = True
    if rel_tol is not None: ok &= rel <= rel_tol
    if abs_tol is not None: ok &= abs(err) <= abs_tol
    return dict(name=name, measured=float(measured), expected=float(expected),
                rel_err=float(rel), rel_tol=rel_tol, abs_tol=abs_tol, passed=bool(ok))


REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def athena_bin():
    """AthenaK binary (CUDA build from sim/install.sh); SIMLAB_ATHENA overrides."""
    return os.environ.get("SIMLAB_ATHENA",
                          os.path.join(REPO, ".envs", "simsrc", "athenak", "build_built_in_pgens", "src", "athena"))


def run_athena(athinput, overrides, cwd, log=None):
    """Run AthenaK on one input file with block/key=value overrides, in cwd. Returns wall seconds."""
    import subprocess
    t0 = time.time()
    cmd = [athena_bin(), "-i", os.path.abspath(athinput), *[f"{k}={v}" for k, v in overrides.items()]]
    with open(log or os.devnull, "a") as f:
        subprocess.run(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, check=True)
    return time.time() - t0
