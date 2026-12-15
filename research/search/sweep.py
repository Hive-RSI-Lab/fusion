"""Brute-force sweep: Latin hypercube sampling plus differential evolution over every family and
every hybrid, all scored by machine.score on the same plant ledger.

Phase 1 (lhs)  n points per family on a Latin hypercube of the family's unit cube (choice
               parameters take a slice of their coordinate each).
Phase 2 (de)   differential evolution (rand/1/bin) per family and per objective, seeded with
               the family's best LHS points. Objectives:
                 gain        maximise Q_eng, broken margins penalised
                 gain_solid  the same, but speculative points are penalised too, so the
                             optimiser looks for the best point that rests only on M/E scalings
                 coe         minimise cost of electricity at P_net > 0, margins penalised

Every evaluation is written (compact) to results/raw/<run>/*.jsonl.gz; report.py reads them.
Runs in a process pool; each evaluation is ~0.1 ms, so the cost is in the bookkeeping.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import random
import time
from multiprocessing import Pool

import numpy as np

from .families import all_families, get
from .machine import score

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "results", "raw")

KEEP = ("family", "fuel", "Q_eng", "Q_sci", "P_net", "P_fus", "P_recirc", "duty", "overnight", "COE", "size",
        "geom", "feasible", "n_broken", "limiting", "limiting_value", "top_recirc", "speculative",
        "least_certain")


def compact(r: dict, phase: str) -> dict:
    """What we keep per evaluation: headline numbers, the parameters, the reasons."""
    if not r.get("ok"):
        return dict(family=r["family"], ok=False, error=r["error"][:160], phase=phase, params=_jsonable(r["params"]))
    c = {k: r[k] for k in KEEP}
    c.update(ok=True, phase=phase, params=_jsonable(r["params"]), reasons=r["speculative_reasons"][:6])
    m = r["margins"]
    c["broken"] = sorted((k for k, v in m.items() if not v <= 1.0), key=lambda k: -_num(m[k]))[:4]
    for k in ("Q_eng", "P_net", "P_fus", "P_recirc", "overnight", "COE", "size", "limiting_value"):
        c[k] = _round(c[k])
    return c


def _num(x):
    return 1e9 if isinstance(x, float) and math.isnan(x) else x


def _round(x):
    if isinstance(x, float) and math.isfinite(x):
        return float(f"{x:.5g}")
    return None if isinstance(x, float) else x


def _jsonable(p):
    return {k: (_round(v) if isinstance(v, float) else v) for k, v in p.items()}


# ---------------------------------------------------------------- unit cube <-> parameters

_FAM = {}


def fam(key):
    if key not in _FAM:
        _FAM[key] = get(key)
    return _FAM[key]


def point(f, u):
    p = {k: prm.sample(float(x)) for (k, prm), x in zip(f.params.items(), u)}
    p.update(f.defaults)
    return p


def lhs(n, d, rng):
    """Latin hypercube: each column a random permutation of strata with a uniform jitter."""
    u = (np.argsort(rng.random((n, d)), axis=0) + rng.random((n, d))) / n
    return np.minimum(u, 1 - 1e-12)


# ---------------------------------------------------------------- objectives

def objective(r, kind):
    """Lower is better. Infeasible and failing points get a penalty that still has a slope."""
    if not r.get("ok"):
        return 1e6
    pen = 0.0
    for v in r["margins"].values():
        v = _num(v)
        if v > 1:
            pen += 10.0 * min(v - 1, 10.0)
    if kind == "gain_solid" and r["speculative"]:
        pen += 5.0 + 2.0 * len(r["speculative_reasons"])
    q = r["Q_eng"]
    q = q if math.isfinite(q) else -10.0
    if kind in ("gain", "gain_solid"):
        return -min(q, 50.0) + pen
    if kind == "coe":
        coe = r["COE"]
        if not (r["P_net"] > 0 and math.isfinite(coe)):
            return 1e4 + pen - min(q, 50.0)
        return math.log(coe) + pen
    raise ValueError(kind)


# ---------------------------------------------------------------- workers

def _lhs_chunk(args):
    key, U = args
    f = fam(key)
    out = []
    for u in U:
        out.append(compact(score(f, point(f, u), keep_info=False), "lhs"))
    return key, out


def _de(args):
    key, kind, seeds, pop, gens, seed = args
    f = fam(key)
    rng = np.random.default_rng(seed)
    d = len(f.params)
    X = rng.random((pop, d))
    for i, s in enumerate(seeds[: pop // 2]):
        X[i] = s
    rec = []

    def ev(u):
        r = score(f, point(f, np.clip(u, 0, 1 - 1e-12)), keep_info=False)
        rec.append(compact(r, f"de:{kind}"))
        return objective(r, kind)

    F = np.array([ev(x) for x in X])
    for g in range(gens):
        for i in range(pop):
            a, b, c = X[rng.choice([j for j in range(pop) if j != i], 3, replace=False)]
            mut = a + rng.uniform(0.5, 0.9) * (b - c)
            cross = rng.random(d) < 0.8
            cross[rng.integers(d)] = True
            trial = np.where(cross, mut, X[i])
            # reflect into the cube rather than pile up on the faces
            trial = np.where(trial < 0, -trial, trial)
            trial = np.where(trial > 1, 2 - trial, trial)
            trial = np.clip(trial, 0, 1 - 1e-12)
            ft = ev(trial)
            if ft <= F[i]:
                X[i], F[i] = trial, ft
    best = int(np.argmin(F))
    return key, kind, float(F[best]), X[best].tolist(), rec


# ---------------------------------------------------------------- driver

def _parent(key):
    """'tokamak+fuel+dc' -> 'tokamak'; plain and invented families have none."""
    return key.split("+", 1)[0] if "+" in key else None


def _map_u(child, pp):
    """A parent's parameter dict as a unit vector in the child's space: the same physical point.
    Parameters the parent lacks (modifier knobs) start at the low end of their range, closest to it."""
    out = []
    for k, prm in child.params.items():
        x = pp.get(k)
        if x is None:
            out.append(0.0)
        elif prm.choices:
            out.append((prm.choices.index(x) + 0.5) / len(prm.choices) if x in prm.choices else 0.0)
        else:
            out.append(min(max(prm.unit(x), 0.0), 1 - 1e-12))
    return out


def run(keys=None, n=20000, pop=40, gens=60, workers=None, seed=1, tag=None, kinds=("gain", "gain_solid", "coe"),
        log=print):
    fams = [f for f in all_families() if keys is None or f.key in keys]
    tag = tag or time.strftime("%Y%m%d-%H%M%S")
    out = os.path.join(RAW, tag)
    os.makedirs(out, exist_ok=True)
    workers = workers or max(1, (os.cpu_count() or 2) - 2)
    rng = np.random.default_rng(seed)
    t0 = time.time()
    meta = dict(tag=tag, seed=seed, n=n, pop=pop, gens=gens, kinds=list(kinds), families=[f.key for f in fams],
                started=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    counts = {}
    best_u = {}
    chunk = 500
    with Pool(workers) as pool, gzip.open(os.path.join(out, "lhs.jsonl.gz"), "wt") as fh:
        jobs = []
        U_all = {}
        for f in fams:
            U = lhs(n, len(f.params), rng)
            U_all[f.key] = U
            jobs += [(f.key, U[i:i + chunk]) for i in range(0, n, chunk)]
        # keep, per family, the unit vectors of its best points for seeding DE
        scored = {f.key: [] for f in fams}
        idx = {f.key: 0 for f in fams}
        for key, recs in pool.imap(_lhs_chunk, jobs):
            base = idx[key]
            for j, r in enumerate(recs):
                fh.write(json.dumps(r) + "\n")
                c = counts.setdefault(key, dict(n=0, ok=0, feasible=0, solid=0))
                c["n"] += 1
                if r["ok"]:
                    c["ok"] += 1
                    c["feasible"] += r["feasible"]
                    c["solid"] += r["feasible"] and not r["speculative"]
                    if r["feasible"]:
                        scored[key].append((-(r["Q_eng"] or -10), base + j, not r["speculative"]))
            idx[key] += len(recs)
        log(f"lhs: {sum(c['n'] for c in counts.values())} evaluations in {time.time() - t0:.0f} s")
        for key, s in scored.items():
            s.sort()
            solid = [i for _, i, ok in s if ok][:10]
            anyp = [i for _, i, ok in s][:10]
            best_u[key] = dict(gain=[U_all[key][i].tolist() for i in anyp],
                               gain_solid=[U_all[key][i].tolist() for i in solid],
                               coe=[U_all[key][i].tolist() for i in anyp])
        del U_all

        t1 = time.time()
        # Two waves: the plain families first, then each hybrid seeded with its parent's DE optimum
        # mapped into its own space, so a hybrid can never rank below the parent point it contains
        # (skeptic review C, bug 3: unseeded tokamak+fuel found 2.7 where the baseline gives 4.155).
        by_key = {f.key: f for f in fams}
        seq = {f.key: i for i, f in enumerate(fams)}
        waves = [[f for f in fams if _parent(f.key) not in by_key], [f for f in fams if _parent(f.key) in by_key]]
        de_best = []
        top = {}          # family -> {"any": (Q, params), "solid": (Q, params)} over every DE record
        with gzip.open(os.path.join(out, "de.jsonl.gz"), "wt") as fd:
            for wave in waves:
                de_jobs = []
                for f in wave:
                    par = _parent(f.key)
                    for k in kinds:
                        seeds = list(best_u[f.key][k])
                        if par in top:
                            seeds = [_map_u(f, q[1]) for q in top[par].values()] + seeds
                        de_jobs.append((f.key, k, seeds, pop, gens, seed * 1000 + seq[f.key]))
                for key, kind, fbest, ubest, rec in pool.imap_unordered(_de, de_jobs):
                    t = top.setdefault(key, {})
                    for r in rec:
                        fd.write(json.dumps(r) + "\n")
                        if r["ok"] and r["feasible"] and math.isfinite(r["Q_eng"] or math.nan):
                            for c in ("any", "solid") if not r["speculative"] else ("any",):
                                if c not in t or r["Q_eng"] > t[c][0]:
                                    t[c] = (r["Q_eng"], r["params"])
                    counts[key]["de"] = counts[key].get("de", 0) + len(rec)
                    de_best.append(dict(family=key, kind=kind, objective=fbest, u=ubest))
        log(f"de: {sum(c.get('de', 0) for c in counts.values())} evaluations in {time.time() - t1:.0f} s")
    meta.update(counts=counts, de_best=de_best, seconds=round(time.time() - t0, 1),
                evaluations=sum(c["n"] + c.get("de", 0) for c in counts.values()))
    with open(os.path.join(out, "meta.json"), "w") as fm:
        json.dump(meta, fm, indent=1)
    log(f"done: {meta['evaluations']} evaluations, {meta['seconds']} s -> {out}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].replace("\n", " "))
    ap.add_argument("--families", nargs="*", help="family keys (default: all, hybrids included)")
    ap.add_argument("-n", type=int, default=20000, help="LHS points per family")
    ap.add_argument("--pop", type=int, default=40)
    ap.add_argument("--gens", type=int, default=60)
    ap.add_argument("--workers", type=int)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--tag")
    a = ap.parse_args(argv)
    run(a.families, a.n, a.pop, a.gens, a.workers, a.seed, a.tag)


if __name__ == "__main__":
    main()
