"""Command line: validate the models, sweep, report, or score one point.

  python3 -m search validate              published machines against the models (table)
  python3 -m search calibrate             the pinned ARC cases against reactor/plant.py (table)
  python3 -m search families              every family and hybrid, with its parameters
  python3 -m search score KEY [k=v ...]   one design, full record (defaults: mid-range)
  python3 -m search sweep [-n N] ...      Latin hypercube + differential evolution, all families
  python3 -m search report [--run TAG]    Pareto fronts and the ranked table into results/
"""
from __future__ import annotations

import json
import sys


def _validate():
    from .validation import all_cases, check
    bad = 0
    for c in all_cases():
        rows, _ = check(c)
        for r in rows:
            bad += not r["ok"]
            print(f"{c['name'][:44]:44s} {r['q']:16s} model {r['model']:<11.4g} published {r['published']:<11.4g} "
                  f"ratio {r['ratio']:.3f} (tol {r['tol']:.0%}) {'ok' if r['ok'] else 'FAIL'}")
    print("all within tolerance" if not bad else f"{bad} outside tolerance")
    return 1 if bad else 0


def _families():
    from .families import all_families
    for f in all_families():
        print(f"{f.key}: {f.name}")
        for k, p in f.params.items():
            rng = f"{list(p.choices)}" if p.choices else f"{p.lo:g}..{p.hi:g}{' log' if p.log else ''}"
            print(f"    {k:10s} {rng}  {p.doc}")


def _val(v):
    for t in (int, float):
        try:
            return t(v)
        except ValueError:
            pass
    return {"true": True, "false": False}.get(v.lower(), v)


def _score(args):
    from .families import get
    from .machine import score
    f = get(args[0])
    p = f.point(**{k: _val(v) for k, v in (a.split("=", 1) for a in args[1:])})
    print(json.dumps(score(f, p), indent=1, default=str))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "validate":
        sys.exit(_validate())
    if cmd == "calibrate":
        from .calibrate import main as m
        sys.exit(m(rest))
    if cmd == "families":
        return _families()
    if cmd == "score":
        return _score(rest)
    if cmd == "sweep":
        from .sweep import main as m
        return m(rest)
    if cmd == "report":
        from .report import main as m
        return m(rest)
    print(__doc__)
    return 2
