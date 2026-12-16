"""Brute-force sweep: Latin hypercube sampling plus differential evolution over every family and
every hybrid, all scored by machine.score on the same plant ledger.

Phase 1 (lhs)  n points per family on a Latin hypercube of the family's unit cube (choice
               parameters take a slice of their coordinate each).
Phase 2 (de)   differential evolution (rand/1/bin with a current-to-best pull) per family and
               per objective, `restarts` runs each: the first seeded with the family's best LHS
               points (and its parent's optimum for a hybrid), the rest blind. Objectives:
                 gain        maximise Q_eng, broken margins penalised
                 gain_solid  the same, but speculative points are penalised too, so the
                             optimiser looks for the best point that rests only on M/E scalings
                 coe         minimise cost of electricity at P_net > 0, margins penalised
                 gain_small  gain_solid with fusion power held to P_FUS_SMALL (500 MW)
                 capex_small minimise overnight cost per net MW under the same cap, solid only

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

P_FUS_SMALL = 500.0     # MW, the "small machine" cap of the second ranked view, on cycle-average fusion power


def p_fus_avg(r):
    """Cycle-average fusion power, the one quantity the cap applies to for every family: flat-top times duty
    for pulsed tokamaks, the shot-rate average for rep-rated families (their duty is 1)."""
    return r["P_fus"] * (r.get("duty") or 1.0)
INFEASIBLE_KEEP = 20    # DE writes every allowed point and one in this many of the others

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
    # parameters keep full precision: a point rounded to 5 digits can sit just past a margin and
    # rescore as infeasible (skeptic E on full7)
    return {k: (v if math.isfinite(v) else None) if isinstance(v, float) else v for k, v in p.items()}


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
    """Lower is better. Feasibility comes first: any point that breaks a margin (or, for the solid
    objectives, rests on a speculative claim, or breaks the small cap) scores 1e3 plus a sloped
    penalty, so it can never beat an allowed point, yet DE still has a gradient back into the
    allowed region. (Skeptic D on full5: a soft 10-per-unit penalty let the population settle in the
    slightly infeasible region and left the best allowed points under-explored.)"""
    if not r.get("ok"):
        return 1e6
    bad = 0.0
    for v in r["margins"].values():
        v = _num(v)
        if v > 1:
            bad += min(v - 1, 10.0)
    if kind in ("gain_small", "capex_small"):
        bad += min(max(p_fus_avg(r) / P_FUS_SMALL - 1, 0.0), 10.0)
    if kind in ("gain_solid", "gain_small", "capex_small") and r["speculative"]:
        bad += 1.0 + 0.5 * len(r["speculative_reasons"])
    q = r["Q_eng"]
    q = q if math.isfinite(q) else -10.0
    if kind in ("gain", "gain_solid", "gain_small"):
        # a tiny cost term (worth about 0.001 in Q_eng over the whole cost range) breaks ties, so inputs
        # that do not move Q_eng, such as target or shot cost, settle at their cheapest instead of
        # wherever DE left them (skeptic E on full7)
        c = r["per_kWe"] if r["P_net"] > 0 else r["overnight"]
        o = -min(q, 50.0) + (1e-4 * math.log(c) if (isinstance(c, (int, float)) and math.isfinite(c) and c > 0) else 0.0)
    elif kind == "capex_small":
        o = math.log(r["per_kWe"]) if r["P_net"] > 0 else 50.0 - min(q, 50.0)
    elif kind == "coe":
        coe = r["COE"]
        o = math.log(coe) if (r["P_net"] > 0 and math.isfinite(coe)) else 50.0 - min(q, 50.0)
    else:
        raise ValueError(kind)
    return 1e3 + 100.0 * bad + o if bad > 0 else o


# ---------------------------------------------------------------- workers

def _lhs_chunk(args):
    key, U = args
    f = fam(key)
    out = []
    for u in U:
        out.append(compact(score(f, point(f, u), keep_info=False), "lhs"))
    return key, out


def _de(args):
    """One DE run: rand/1/bin, half the moves pulled halfway to the current best (current-to-best),
    F in [0.4, 0.9], CR 0.85, reflecting walls. Writes every allowed point it meets and one in
    INFEASIBLE_KEEP of the rest, so the raw files stay a few hundred MB at full size."""
    key, kind, seeds, pop, gens, seed = args
    f = fam(key)
    rng = np.random.default_rng(seed)
    d = len(f.params)
    X = rng.random((pop, d))
    for i, s in enumerate(seeds[: pop // 2]):
        X[i] = s
    rec = []
    n_eval = [0]

    def ev(u):
        r = score(f, point(f, np.clip(u, 0, 1 - 1e-12)), keep_info=False)
        o = objective(r, kind)
        n_eval[0] += 1
        if (r.get("ok") and r["feasible"]) or n_eval[0] % INFEASIBLE_KEEP == 0:
            rec.append(compact(r, f"de:{kind}"))
        return o

    F = np.array([ev(x) for x in X])
    for g in range(gens):
        for i in range(pop):
            a, b, c = X[rng.choice([j for j in range(pop) if j != i], 3, replace=False)]
            if rng.random() < 0.5:
                a = 0.5 * (a + X[int(np.argmin(F))])
            mut = a + rng.uniform(0.4, 0.9) * (b - c)
            cross = rng.random(d) < 0.85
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
    return key, kind, float(F[best]), X[best].tolist(), rec, n_eval[0]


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


def run(keys=None, n=20000, pop=64, gens=200, workers=None, seed=1, tag=None, restarts=3, kinds=("gain", "gain_solid", "coe", "gain_small", "capex_small"),
        log=print):
    fams = [f for f in all_families() if keys is None or f.key in keys]
    tag = tag or time.strftime("%Y%m%d-%H%M%S")
    out = os.path.join(RAW, tag)
    os.makedirs(out, exist_ok=True)
    workers = workers or max(1, (os.cpu_count() or 2) - 2)
    rng = np.random.default_rng(seed)
    t0 = time.time()
    meta = dict(tag=tag, seed=seed, n=n, pop=pop, gens=gens, restarts=restarts, infeasible_keep=INFEASIBLE_KEEP, kinds=list(kinds), families=[f.key for f in fams],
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
                        scored[key].append((-(r["Q_eng"] or -10), base + j, not r["speculative"],
                                            p_fus_avg(r) <= P_FUS_SMALL))
            idx[key] += len(recs)
        log(f"lhs: {sum(c['n'] for c in counts.values())} evaluations in {time.time() - t0:.0f} s")
        for key, s in scored.items():
            s.sort()
            solid = [i for _, i, ok, _s in s if ok][:10]
            small = [i for _, i, ok, sm in s if ok and sm][:10]
            anyp = [i for _, i, ok, _s in s][:10]
            best_u[key] = dict(gain=[U_all[key][i].tolist() for i in anyp],
                               gain_solid=[U_all[key][i].tolist() for i in solid],
                               coe=[U_all[key][i].tolist() for i in anyp],
                               gain_small=[U_all[key][i].tolist() for i in small],
                               capex_small=[U_all[key][i].tolist() for i in small])
        del U_all

        t1 = time.time()
        # Two waves: the plain families first, then each hybrid seeded with its parent's DE optimum
        # mapped into its own space, so a hybrid can never rank below the parent point it contains
        # (skeptic review C, bug 3: unseeded tokamak+fuel found 2.7 where the baseline gives 4.155).
        by_key = {f.key: f for f in fams}
        seq = {f.key: i for i, f in enumerate(fams)}
        waves = [[f for f in fams if _parent(f.key) not in by_key], [f for f in fams if _parent(f.key) in by_key]]
        de_best = []
        top = {}          # family -> {"any" / "solid" / "small": (Q, params)} over every DE record
        kind_best = {}    # (family, objective) -> (objective value, unit vector), best over restarts
        with gzip.open(os.path.join(out, "de.jsonl.gz"), "wt") as fd:
            for wave in waves:
                de_jobs = []
                for f in wave:
                    par = _parent(f.key)
                    for k in kinds:
                        seeds = list(best_u[f.key][k])
                        if par in top:
                            seeds = [_map_u(f, q[1]) for q in top[par].values()] + seeds
                        if (par, k) in kind_best:
                            # the parent's optimum for this same objective (its cheapest small plant,
                            # say), which the best-Q_eng points above need not include
                            seeds = [_map_u(f, point(fam(par), kind_best[(par, k)][1]))] + seeds
                        # restart 0 starts from the seeds; the others start blind, so one bad basin
                        # cannot hold the family's best (skeptic D saw seeded runs stall at 0.75
                        # where the blind ones found 2.8)
                        for rs in range(restarts):
                            de_jobs.append((f.key, k, seeds if rs == 0 else [], pop, gens,
                                            seed * 100000 + seq[f.key] * 100 + rs))
                for key, kind, fbest, ubest, rec, n_ev in pool.imap_unordered(_de, de_jobs):
                    t = top.setdefault(key, {})
                    for r in rec:
                        fd.write(json.dumps(r) + "\n")
                        if r["ok"] and r["feasible"] and math.isfinite(r["Q_eng"] or math.nan):
                            cls = ["any"] if r["speculative"] else ["any", "solid"]
                            if not r["speculative"] and p_fus_avg(r) <= P_FUS_SMALL:
                                cls.append("small")
                            for c in cls:
                                if c not in t or r["Q_eng"] > t[c][0]:
                                    t[c] = (r["Q_eng"], r["params"])
                    counts[key]["de"] = counts[key].get("de", 0) + n_ev
                    de_best.append(dict(family=key, kind=kind, objective=fbest, u=ubest))
                    if (key, kind) not in kind_best or fbest < kind_best[(key, kind)][0]:
                        kind_best[(key, kind)] = (fbest, ubest)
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
    ap.add_argument("--pop", type=int, default=64)
    ap.add_argument("--gens", type=int, default=200)
    ap.add_argument("--restarts", type=int, default=3, help="DE runs per family and objective; the first seeded, the rest blind")
    ap.add_argument("--workers", type=int)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--tag")
    a = ap.parse_args(argv)
    run(a.families, a.n, a.pop, a.gens, a.workers, a.seed, a.tag, a.restarts)


if __name__ == "__main__":
    main()
