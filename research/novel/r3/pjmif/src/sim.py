"""Athena++ case builder and runner for the r3 PJMIF track.

Each case is a dict -> athinput file -> one Athena++ run (wrapped in `heavy`), outputs in
scratch (PJMIF_SCRATCH/runs/<name>/). Parsed summaries are returned as dicts.
Units: cm, us, g (velocity 1 = 10 km/s, pressure 1 = 1 Mbar, energy 1 = 1e5 J).
"""
import hashlib
import json
import math
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
ATHENA = os.path.join(REPO, ".envs", "athena", "bin", "athena_pjmif")
SCRATCH = os.environ.get("PJMIF_SCRATCH", os.path.join(os.environ.get("TMPDIR", "/tmp"), "a8917-r3-pjmif"))
RUNS = os.path.join(SCRATCH, "runs")
THREADS = int(os.environ.get("PJMIF_THREADS", "4"))
USE_HEAVY = os.environ.get("PJMIF_HEAVY", "1") == "1"

AMU = 1.66054e-24
EV_PRHO = 1.036427      # T[eV] = EV_PRHO * mbar[amu] * P/rho  (code units)


def p_from_T(rho, T_eV, mbar):
    return rho * T_eV / (EV_PRHO * mbar)


def athinput(name, mesh, problem, tlim, gamma=5.0 / 3.0, cfl=0.3, threads=THREADS):
    nx1 = mesh["nx1"]
    nx2 = mesh.get("nx2", 1)
    nbr = 1 if threads == 1 else (threads * 2 if nx1 % (threads * 2) == 0 else threads)
    x1rat = (mesh["x1max"] / mesh["x1min"]) ** (1.0 / nx1) if mesh.get("log", True) else 1.0
    if "x2max" in mesh and nx2 > 1:
        pass
    lines = [
        "<comment>", f"problem = {name}",
        "<job>", f"problem_id = {name}",
        "<time>", f"cfl_number = {cfl}", "nlim = -1", f"tlim = {tlim}", "integrator = vl2",
        "xorder = 2", "ncycle_out = 100000",
        "<mesh>", f"nx1 = {nx1}", f"x1min = {mesh['x1min']}", f"x1max = {mesh['x1max']}",
        f"x1rat = {x1rat:.12f}", f"ix1_bc = {mesh['ix1']}", f"ox1_bc = {mesh.get('ox1', 'outflow')}",
        f"nx2 = {nx2}", f"x2min = {mesh.get('x2min', 0.0)}", f"x2max = {mesh.get('x2max', math.pi)}",
        "ix2_bc = reflecting", "ox2_bc = reflecting",
        "nx3 = 1", "x3min = 0.0", f"x3max = {2 * math.pi}", "ix3_bc = periodic", "ox3_bc = periodic",
        f"num_threads = {threads}",
        "<meshblock>", f"nx1 = {nx1 // nbr}", f"nx2 = {nx2}", "nx3 = 1",
        "<hydro>", f"gamma = {gamma}", "dfloor = 1e-12", "pfloor = 1e-16", "sfloor = 0.0",
        "<problem>",
    ]
    for k, v in problem.items():
        lines.append(f"{k} = {v}")
    return "\n".join(lines) + "\n"


def case_hash(text):
    """Cache key: input deck + problem-generator source. Shell/jet runs never call the burn
    source, so its body is left out of their key (target-physics edits do not rerun Sim A)."""
    src = open(os.path.join(HERE, "pjmif_liner.cpp")).read()
    if "mode = target" not in text:
        a, b = src.find("void BurnSource("), src.find("void SetCell(")
        if 0 <= a < b:
            src = src[:a] + src[b:]
    return hashlib.sha1((text + src).encode()).hexdigest()[:12]


def run_case(name, mesh, problem, tlim, gamma=5.0 / 3.0, timeout=3600, quick=False, force=False,
             threads=None):
    threads = threads or (1 if mesh.get("nx2", 1) == 1 else THREADS)
    d = os.path.join(RUNS, name)
    os.makedirs(d, exist_ok=True)
    problem = dict(problem)
    problem["recfile"] = os.path.join(d, "rec")
    txt = athinput(name, mesh, problem, tlim, gamma, threads=threads)
    h = case_hash(txt)
    stamp = os.path.join(d, "done.json")
    if not force and os.path.exists(stamp):
        try:
            if json.load(open(stamp)).get("hash") == h:
                return d
        except Exception:
            pass
    inp = os.path.join(d, "athinput")
    open(inp, "w").write(txt)
    env = dict(os.environ, OMP_NUM_THREADS=str(threads), H2_HEAVY_AUTO_NOTIFY="0")
    cmd = [ATHENA, "-i", inp, "-d", d]
    if USE_HEAVY:
        cmd = (["heavy", "--quick"] if quick else ["heavy", "timeout", str(timeout)]) + cmd
    t0 = time.time()
    with open(os.path.join(d, "stdout.txt"), "w") as fo:
        rc = subprocess.call(cmd, stdout=fo, stderr=subprocess.STDOUT, env=env)
    wall = time.time() - t0
    if rc != 0:
        raise RuntimeError(f"case {name} failed rc={rc}; see {d}/stdout.txt")
    json.dump(dict(hash=h, wall_s=wall, cmd=" ".join(cmd[-4:])), open(stamp, "w"))
    return d


def run_many(cases, workers=3):
    """cases: list of dicts with run_case kwargs. Returns list of run dirs (same order)."""
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(run_case, **c) for c in cases]
        return [f.result() for f in futs]


def load_ts(d):
    return np.loadtxt(os.path.join(d, "rec_ts.txt"), ndmin=2)


def load_final(d):
    """target mode -> dict; shell/jets -> (per-theta table, header dict)."""
    path = os.path.join(d, "rec_final.txt")
    txt = open(path).read().split("\n")
    if txt[0].startswith("#"):
        hdr = txt[0].lstrip("#").split()
        h = {hdr[i]: float(hdr[i + 1]) for i in range(0, len(hdr) - 1, 2)}
        return np.loadtxt(path, ndmin=2), h
    return {l.split()[0]: float(l.split()[1]) for l in txt if l.strip()}


# ----------------------------------------------------------------------------------- target (Sim B)
LH17 = dict(RT=3.5, rhoT=6e-5, TT=100.0, LL=1.0, rhoL=0.09, TL=1.5, mbarL=131.29 / 2, v0=5.5)


def target_case(name, tau0, f_alpha=1.0, nx1=320, nx2=1, LL=1.0, tlim=0.9, seeds=None, rmin=0.04,
                rmax=None, quick=None, timeout=5400, **over):
    p = dict(LH17)
    p.update(over)
    LLc = LL
    # constant liner mass per LH17 Table III 2e: thicker liner at same KE -> lower density
    m_ref = (LH17["RT"] + LH17["LL"]) ** 3 - LH17["RT"] ** 3
    p["rhoL"] = LH17["rhoL"] * m_ref / ((p["RT"] + LLc) ** 3 - p["RT"] ** 3) * over.get("mass_factor", 1.0)
    p.pop("mass_factor", None)
    p["LL"] = LLc
    p.update(dict(mode="target", tau0=tau0, f_alpha=f_alpha, rec_dt=0.002, r_rec=p["RT"],
                  rho_vac=1e-7, p_vac=p_from_T(1e-7, 1.5, p["mbarL"])))
    if seeds:
        p.update(seeds)
    rmax = rmax or max(6.0, (p["RT"] + LLc) * 1.35)
    mesh = dict(nx1=nx1, nx2=nx2, x1min=rmin, x1max=rmax, ix1="reflecting", ox1="outflow")
    if quick is None:
        quick = nx2 == 1
    return dict(name=name, mesh=mesh, problem=p, tlim=tlim, quick=quick, timeout=timeout)


def target_summary(d, E0_MJ=None):
    """Stagnation = time of peak volume-mean target pressure. CR uses the minimum equivalent
    radius of the c>0.5 region up to 0.05 us after that time (late-time numerical mixing of the
    target scalar would otherwise shrink the tagged volume after bounce)."""
    ts = load_ts(d)
    fin = load_final(d)
    t, Y, V, Req, Tm, Pmax, Pm, rms = (ts[:, i] for i in range(8))
    a = ts[:, 8:14]
    i_st = int(np.argmax(Pm))
    win = (t <= t[i_st] + 0.05) & (V > 0)
    i_min = int(np.argmin(np.where(win, Req, np.inf)))
    out = dict(Y_MJ=float(Y[-1]), CR=float(fin["RT"] / Req[i_min]), Tmax_keV=float(Tm.max() / 1e3),
               T_at_stag_keV=float(Tm[i_st] / 1e3),
               Pmean_max_Mbar=float(Pm.max()), Pmax_Mbar=float(Pmax.max()), t_stag=float(t[i_st]),
               t_minR=float(t[i_min]), rms_dR_R_at_minR=float(rms[i_min]),
               rms_dR_R_at_stag=float(rms[i_st]),
               a_l_at_minR={f"l{l}": float(a[i_min, j]) for j, l in enumerate((1, 2, 3, 4, 6, 8))},
               Y_frac_last10pct=float(Y[-1] - Y[int(0.9 * len(Y))]) / max(Y[-1], 1e-30),
               E_end_MJ=float(ts[-1, 14]), E_start_MJ=float(ts[0, 14]))
    if E0_MJ:
        out["G"] = out["Y_MJ"] / E0_MJ
    return out


def lh17_E0_MJ(LL=1.0, mass_factor=1.0):
    p = LH17
    mL = 4 * math.pi / 3 * ((p["RT"] + p["LL"]) ** 3 - p["RT"] ** 3) * p["rhoL"] * mass_factor
    KE = 0.5 * mL * p["v0"] ** 2 * 0.1                        # MJ
    VT = 4 * math.pi / 3 * p["RT"] ** 3
    ET = 1.5 * p_from_T(p["rhoT"], p["TT"], 1.2575) * VT * 0.1  # MJ
    return KE + ET, KE, ET, mL
