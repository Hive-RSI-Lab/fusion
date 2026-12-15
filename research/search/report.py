"""Turn a sweep run into the Pareto fronts and the ranked table.

Reads results/raw/<run>/{lhs,de}.jsonl.gz and writes, into results/:
  RESULTS.md      the summary: per-family counts, Pareto fronts, ranked table, what beats the
                  tokamak baseline (solid and speculative kept apart)
  pareto.csv      the non-dominated feasible points (Q_eng up, overnight cost down; and size)
  ranked.csv      best feasible design per family, solid and speculative, with its limiting
                  physics and its least certain assumption (by one-sigma sensitivity)
  families.csv    per-family evaluation counts, feasibility and the commonest limiting physics

"Solid" means feasible (every margin <= 1) and not speculative (no S-trust scaling and no
scaling outside its validity range). Speculative points are never ranked as wins.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import os
from collections import Counter, defaultdict

from .analysis import sensitivity
from .families import get
from .machine import score

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
RAW = os.path.join(RES, "raw")


def load(run):
    d = os.path.join(RAW, run)
    for name in ("lhs.jsonl.gz", "de.jsonl.gz"):
        path = os.path.join(d, name)
        if os.path.exists(path):
            with gzip.open(path, "rt") as fh:
                for line in fh:
                    yield json.loads(line)


def pareto(points, up="Q_eng", down="overnight"):
    """Non-dominated set: higher `up`, lower `down`."""
    pts = sorted((p for p in points if _f(p[up]) and _f(p[down])), key=lambda p: (p[down], -p[up]))
    out, best = [], -math.inf
    for p in pts:
        if p[up] > best:
            out.append(p)
            best = p[up]
    return out


def _f(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def latest_run():
    runs = [r for r in os.listdir(RAW) if os.path.exists(os.path.join(RAW, r, "meta.json"))]
    return max(runs, key=lambda r: os.path.getmtime(os.path.join(RAW, r, "meta.json")))


def _same_machine(row):
    """The family a ranked row physically is: 'base+fuel' running the base's default fuel is the base."""
    parts = row["family"].split("+")
    if parts[1:] == ["fuel"] and row["fuel"] == get(parts[0]).defaults.get("fuel"):
        return parts[0]
    return row["family"]


def build(run=None, top=10, sens=True, out=RES):
    run = run or latest_run()
    meta = json.load(open(os.path.join(RAW, run, "meta.json")))
    fams = defaultdict(lambda: dict(n=0, ok=0, feasible=0, solid=0, lim=Counter(), err=Counter(), spec=Counter()))
    best = {}            # (family, solid) -> record
    feas_solid, feas_spec = [], []
    for r in load(run):
        f = fams[r["family"]]
        f["n"] += 1
        if not r["ok"]:
            f["err"][r["error"].split(":")[0] + ": " + r["error"].split(":")[1][:50] if ":" in r["error"] else r["error"]] += 1
            continue
        f["ok"] += 1
        f["lim"][r["limiting"]] += 1
        if not r["feasible"] or not _f(r["Q_eng"]):
            continue
        f["feasible"] += 1
        solid = not r["speculative"]
        f["solid"] += solid
        for reason in r["reasons"]:
            f["spec"][reason.split(":")[0].split(" is ")[0]] += 1
        (feas_solid if solid else feas_spec).append(_slim(r))
        k = (r["family"], solid)
        if k not in best or r["Q_eng"] > best[k]["Q_eng"]:
            best[k] = r
    front_solid = pareto(feas_solid)
    front_spec = pareto(feas_spec)
    front_size = pareto(feas_solid, down="size")

    # ranked table: best design per family, solid first, then speculative
    ranked = sorted(best.values(), key=lambda r: (r["speculative"], -r["Q_eng"]))
    rows = []
    for r in ranked:
        fam = get(r["family"])
        p = r["params"]
        full = score(fam, p, keep_info=True)
        s = sensitivity(fam, p, full) if sens and full.get("ok") else {}
        rows.append(dict(
            family=r["family"], solid=not r["speculative"], fuel=r["fuel"], Q_eng=r["Q_eng"], Q_sci=full.get("Q_sci"), P_net=r["P_net"],
            P_fus=r["P_fus"], overnight=r["overnight"], COE=r["COE"], size=r["size"],
            limiting=r["limiting"], limiting_value=r["limiting_value"], top_recirc=r["top_recirc"],
            least_certain=s.get("least_certain", r["least_certain"]),
            Q_at_1sigma=((s["rows"][0]["Q_eng"] if s["rows"][0]["feasible"] else "infeasible") if s.get("rows") else None),
            survives_1sigma=s.get("survives_all"),
            speculative_because="; ".join(dict.fromkeys(r["reasons"])),
            params=json.dumps(p, sort_keys=True), phase=r["phase"]))
    solid_rows = [x for x in rows if x["solid"]]
    # a +fuel hybrid that picked its base family's own fuel is that base machine (the fuel module adds
    # nothing else), so a tokamak+fuel at D-T counts as a tokamak, both for the baseline and for "beats"
    tok = [x for x in solid_rows if _same_machine(x) == "tokamak"]
    baseline = max(x["Q_eng"] for x in tok) if tok else None
    above = [x for x in rows if baseline is not None and _same_machine(x) != "tokamak" and x["Q_eng"] > baseline]
    # a design whose fusion power is below its plasma input (Q_sci < 1) earns its Q_eng from recovered
    # driver or heating power, not from fusion; it is listed apart, never counted as beating the baseline
    beats = [x for x in above if x["Q_sci"] is not None and x["Q_sci"] >= 1]
    no_fusion = [x for x in above if x not in beats]

    os.makedirs(out, exist_ok=True)
    _csv(os.path.join(out, "ranked.csv"), rows)
    _csv(os.path.join(out, "pareto.csv"),
         [dict(front="solid:cost", **x) for x in front_solid] + [dict(front="speculative:cost", **x) for x in front_spec]
         + [dict(front="solid:size", **x) for x in front_size])
    fam_rows = [dict(family=k, n=v["n"], ok=v["ok"], feasible=v["feasible"], solid=v["solid"],
                     top_limiting="; ".join(f"{a} {b}" for a, b in v["lim"].most_common(3)),
                     top_speculative="; ".join(f"{a} {b}" for a, b in v["spec"].most_common(3)),
                     top_error="; ".join(f"{a} ({b})" for a, b in v["err"].most_common(2)))
                for k, v in sorted(fams.items())]
    _csv(os.path.join(out, "families.csv"), fam_rows)
    md = _markdown(run, meta, fam_rows, rows, front_solid, front_spec, front_size, baseline, beats, top, no_fusion)
    with open(os.path.join(out, "RESULTS.md"), "w") as fh:
        fh.write(md)
    return dict(run=run, rows=rows, baseline=baseline, beats=beats, front_solid=front_solid, front_spec=front_spec)


def _slim(r):
    return {k: r[k] for k in ("family", "fuel", "Q_eng", "P_net", "overnight", "COE", "size", "limiting", "phase")}


def _csv(path, rows):
    if not rows:
        open(path, "w").close()
        return
    keys = list(rows[0])
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys)
        w.writeheader()
        w.writerows(rows)


def _g(x, fmt="{:.3g}"):
    if isinstance(x, str):
        return x
    return "–" if x is None or (isinstance(x, float) and not math.isfinite(x)) else fmt.format(x)


def _markdown(run, meta, fam_rows, rows, fs, fp, fz, baseline, beats, top, no_fusion=()):
    L = [f"# Concept search results (run `{run}`)", "",
         f"{meta['evaluations']:,} evaluations over {len(meta['families'])} families and hybrids "
         f"({meta['n']:,} Latin-hypercube points each, then differential evolution on three objectives), "
         f"{meta['seconds']:.0f} s. Every point is scored on the same whole-plant ledger (`reactor/plant.py`).", "",
         "**Solid** = feasible (every margin within its limit) and resting only on measured or design-study "
         "scalings inside their validity ranges. **Speculative** = feasible only with an unvalidated (S) "
         "scaling or outside a scaling's range: listed, never counted as a win.", ""]
    L += ["## Families", "", "| family | evaluated | ran | feasible | solid | commonest limiting physics |",
          "|---|---:|---:|---:|---:|---|"]
    for f in fam_rows:
        L.append(f"| {f['family']} | {f['n']:,} | {f['ok']:,} | {f['feasible']:,} | {f['solid']:,} | {f['top_limiting']} |")
    L += ["", "## Ranked: best feasible design per family", "",
          f"Tokamak baseline (best solid tokamak, counting a tokamak+fuel that chose D-T as a tokamak): Q_eng = {_g(baseline)}.", "",
          "| # | family | class | fuel | Q_eng | Q_sci | P_net MW | overnight M$ | COE $/MWh | size m | limiting | least certain (1σ push → Q_eng) |",
          "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for i, r in enumerate(rows[: max(top, len(rows))], 1):
        L.append(f"| {i} | {r['family']} | {'solid' if r['solid'] else 'speculative'} | {r['fuel']} | {_g(r['Q_eng'])} | {_g(r['Q_sci'], '{:.3g}')} | "
                 f"{_g(r['P_net'], '{:.0f}')} | {_g(r['overnight'], '{:.0f}')} | {_g(r['COE'], '{:.0f}')} | {_g(r['size'], '{:.2g}')} | "
                 f"{r['limiting']} {_g(r['limiting_value'], '{:.2f}')} | {r['least_certain']} → {_g(r['Q_at_1sigma'])} |")
    L += ["", "## Beats the tokamak baseline", ""]
    if not beats:
        L.append("Nothing outside the tokamak family beats the baseline.")
    for r in beats:
        tag = "solid" if r["solid"] else f"speculative ({r['speculative_because']})"
        L.append(f"- {r['family']}: Q_eng {_g(r['Q_eng'])}, {tag}. Limiting: {r['limiting']}; least certain: {r['least_certain']}.")
    for r in no_fusion:
        L.append(f"- (not counted) {r['family']}: Q_eng {_g(r['Q_eng'])} but Q_sci {_g(r['Q_sci'], '{:.3g}')} < 1, "
                 "so its gain is recovered input power, not fusion.")
    for title, front in (("Pareto front, solid: Q_eng against overnight cost", fs),
                         ("Pareto front, speculative: Q_eng against overnight cost", fp),
                         ("Pareto front, solid: Q_eng against size", fz)):
        L += ["", f"## {title}", ""]
        rows = front
        if len(front) > 25:  # spread the 25 shown rows along the whole front so its top end is not cut off
            rows = [front[round(i * (len(front) - 1) / 24)] for i in range(25)]
            L += [f"{len(front)} points on the front; 25 shown, spread evenly from cheapest to highest gain "
                  "(all in `pareto.csv`).", ""]
        L += ["| family | fuel | Q_eng | P_net MW | overnight M$ | size m | limiting |", "|---|---|---:|---:|---:|---:|---|"]
        for p in rows:
            L.append(f"| {p['family']} | {p['fuel']} | {_g(p['Q_eng'])} | {_g(p['P_net'], '{:.0f}')} | {_g(p['overnight'], '{:.0f}')} | "
                     f"{_g(p['size'], '{:.2g}')} | {p['limiting']} |")
    L += ["", "Files: `ranked.csv` (with each design's parameters), `pareto.csv`, `families.csv`.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].replace("\n", " "))
    ap.add_argument("--run")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--no-sens", action="store_true")
    a = ap.parse_args(argv)
    r = build(a.run, a.top, not a.no_sens)
    print(f"{r['run']}: {len(r['rows'])} ranked, baseline {r['baseline']}, {len(r['beats'])} beat it")


if __name__ == "__main__":
    main()
