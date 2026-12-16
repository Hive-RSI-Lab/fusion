"""Turn a sweep run into the Pareto fronts and the ranked table.

Reads results/raw/<run>/{lhs,de}.jsonl.gz and writes, into results/:
  RESULTS.md      the summary: per-family counts, Pareto fronts, ranked table, what beats the
                  tokamak baseline (solid and speculative kept apart)
  pareto.csv      the non-dominated feasible points (Q_eng up, overnight cost down; and size)
  ranked.csv      best feasible design per family, solid and speculative, with its limiting
                  physics and its least certain assumption (by one-sigma sensitivity)
  small.csv       the small-machine view: per family, the best design with cycle-average fusion power at or under
                 P_FUS_SMALL (500 MW), by Q_eng and by overnight cost per net MW
 families.csv    per-family Latin-hypercube counts, feasibility and the commonest limiting physics
                  (an unbiased sample of the box), plus the number of DE evaluations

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

from . import ledger
from .analysis import sensitivity
from .calibrate import table as calibration_table
from .families import get
from .machine import score
from .sweep import P_FUS_SMALL, p_fus_avg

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


PRUNE_AT = 200_000


def _fronts(points, downs):
    """The union of the Pareto fronts of `points` (Q_eng up, each of `downs` down)."""
    keep = {}
    for down in downs:
        for p in pareto(points, down=down):
            keep[id(p)] = p
    return list(keep.values())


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


def _rescore_heat(row, eta):
    """Q_eng of a ranked row with every heating system at wall-plug `eta` (ledger.ETA_HEAT)."""
    old = ledger.ETA_HEAT
    try:
        ledger.ETA_HEAT = eta
        r = score(get(row["family"]), json.loads(row["params"]))
    finally:
        ledger.ETA_HEAT = old
    return r["Q_eng"] if r.get("ok") else None


Q_TIE = 1e-2     # points within 1 % of a family's best Q_eng count as tied; the cheapest of them is shown
                 # (the baseline and the beats still compare each family's best Q_eng, not the shown point's)


def _cost_key(r):
    c = cost_per_MWe(r)
    return (0, c) if c is not None else (1, r["overnight"] if _f(r["overnight"]) else math.inf)


def _offer(pool, k, r):
    """Keep, per key, the points within Q_TIE of the best Q_eng seen that no other such point beats on
    both Q_eng and cost. DE leaves free inputs that do not move Q_eng (target or shot cost, spare
    margins) wherever they landed, so the highest-Q point alone can carry an arbitrary cost."""
    cand = pool.setdefault(k, [])
    qmax = max([x["Q_eng"] for x in cand] + [r["Q_eng"]])
    ck = _cost_key(r)
    if any(x["Q_eng"] >= r["Q_eng"] and _cost_key(x) <= ck for x in cand):
        return
    cand[:] = [x for x in cand if x["Q_eng"] >= qmax * (1 - Q_TIE) and not (r["Q_eng"] >= x["Q_eng"] and ck <= _cost_key(x))]
    if r["Q_eng"] >= qmax * (1 - Q_TIE):
        cand.append(r)


def _pick(pool):
    return {k: min(v, key=_cost_key) for k, v in pool.items() if v}


def build(run=None, top=10, sens=True, out=RES):
    run = run or latest_run()
    meta = json.load(open(os.path.join(RAW, run, "meta.json")))
    fams = defaultdict(lambda: dict(n=0, ok=0, feasible=0, solid=0, lim=Counter(), err=Counter(), spec=Counter()))
    best_pool, small_pool = {}, {}   # (family, solid) -> near-best-Q candidates (all, and under P_FUS_SMALL)
    small_c = {}                     # (family, solid) -> lowest cost per net MW under P_FUS_SMALL
    feas_solid, feas_spec = [], []
    for r in load(run):
        # the family counts come from the Latin hypercube only, an unbiased sample of each family's
        # box; DE points crowd the optimum and are written only in part (sweep.INFEASIBLE_KEEP)
        f = fams[r["family"]] if r.get("phase") == "lhs" else dict(n=0, ok=0, feasible=0, solid=0, lim=Counter(),
                                                                     err=Counter(), spec=Counter())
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
        # keep memory flat on long runs: thin each list to its fronts once it grows
        if len(feas_solid) > PRUNE_AT:
            feas_solid[:] = _fronts(feas_solid, ("overnight", "size"))
        if len(feas_spec) > PRUNE_AT:
            feas_spec[:] = _fronts(feas_spec, ("overnight",))
        k = (r["family"], solid)
        _offer(best_pool, k, r)
        if p_fus_avg(r) <= P_FUS_SMALL:
            _offer(small_pool, k, r)
            c = cost_per_MWe(r)
            if c is not None and (k not in small_c or c < cost_per_MWe(small_c[k])):
                small_c[k] = r
    best, small_q = _pick(best_pool), _pick(small_pool)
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
            Q_eng_best=max(x["Q_eng"] for x in best_pool[(r["family"], not r["speculative"])]),
            P_fus=r["P_fus"], overnight=r["overnight"], cost_per_MWe=cost_per_MWe(r),
            Q_eng_small=(small_q[k]["Q_eng"] if (k := (r["family"], not r["speculative"])) in small_q else None),
            cost_per_MWe_small=(cost_per_MWe(small_c[k]) if k in small_c else None),
            COE=r["COE"], size=r["size"],
            limiting=r["limiting"], limiting_value=r["limiting_value"], top_recirc=r["top_recirc"],
            least_certain=s.get("least_certain", r["least_certain"]),
            Q_at_1sigma=((s["rows"][0]["Q_eng"] if s["rows"][0]["feasible"] else "infeasible") if s.get("rows") else None),
            survives_1sigma=s.get("survives_all"),
            speculative_because="; ".join(dict.fromkeys(r["reasons"])),
            params=json.dumps(p, sort_keys=True), phase=r["phase"]))
    small_rows = _small_rows(small_q, small_c, sens)
    solid_rows = [x for x in rows if x["solid"]]
    # a +fuel hybrid that picked its base family's own fuel is that base machine (the fuel module adds
    # nothing else), so a tokamak+fuel at D-T counts as a tokamak, both for the baseline and for "beats"
    tok = [x for x in solid_rows if _same_machine(x) == "tokamak"]
    baseline = max(x["Q_eng_best"] for x in tok) if tok else None
    above = [x for x in rows if baseline is not None and _same_machine(x) != "tokamak" and x["Q_eng_best"] > baseline]
    # a design whose fusion power is below its plasma input (Q_sci < 1) earns its Q_eng from recovered
    # driver or heating power, not from fusion; it is listed apart, never counted as beating the baseline
    beats = [x for x in above if x["Q_sci"] is not None and x["Q_sci"] >= 1]
    no_fusion = [x for x in above if x not in beats]
    # a hybrid is compared with its own parent at the same class: '+dc' on a speculative tokamak
    # earns only what the modifier adds over the speculative tokamak (skeptic E on full7); one that
    # does not beat its parent's best is above the baseline only through the parent and is listed
    # apart, not as a beat (skeptic F on full8)
    for x in beats:
        par = [y for y in rows if y["family"] == x["family"].split("+")[0] and y["solid"] == x["solid"]]
        x["parent_Q_eng"] = par[0]["Q_eng_best"] if par and "+" in x["family"] else None
    via_parent = [x for x in beats if x["parent_Q_eng"] is not None and x["Q_eng_best"] <= x["parent_Q_eng"]]
    beats = [x for x in beats if x not in via_parent]
    # the parents themselves when they are above the baseline (a speculative tokamak is not a beat:
    # it is the baseline's own machine outside its scalings' ranges)
    parents_above = [y for y in rows if not y["solid"] and "+" not in y["family"] and baseline is not None
                     and y["Q_eng_best"] > baseline and not any(y is x for x in beats)
                     and any("+" in x["family"] and x["family"].split("+")[0] == y["family"] for x in beats + via_parent)]
    # plant.py's flat 0.5 heating wall-plug beside the per-system values this harness uses
    base_row = max(tok, key=lambda x: x["Q_eng_best"]) if tok else None
    baseline_05 = None
    for x in ([base_row] if base_row else []) + beats:
        x["Q_eng_heat05"] = _rescore_heat(x, 0.5)
    if base_row:
        baseline_05 = base_row["Q_eng_heat05"]
    # the runner-up machine at the same flat 0.5: the stellarator heats with ECRH at 0.35 and the
    # tokamak's best design with ICRF at 0.70, so the gap between them depends on that choice (skeptic F)
    stell = [x for x in solid_rows if _same_machine(x) == "stellarator"]
    stell_row = max(stell, key=lambda x: x["Q_eng_best"]) if stell else None
    if stell_row:
        stell_row["Q_eng_heat05"] = _rescore_heat(stell_row, 0.5)

    os.makedirs(out, exist_ok=True)
    _csv(os.path.join(out, "ranked.csv"), rows)
    _csv(os.path.join(out, "small.csv"), small_rows)
    _csv(os.path.join(out, "pareto.csv"),
         [dict(front="solid:cost", **x) for x in front_solid] + [dict(front="speculative:cost", **x) for x in front_spec]
         + [dict(front="solid:size", **x) for x in front_size])
    fam_rows = [dict(family=k, n=v["n"], ok=v["ok"], feasible=v["feasible"], solid=v["solid"],
                     de_evaluations=meta.get("counts", {}).get(k, {}).get("de", 0),
                     top_limiting="; ".join(f"{a} {b}" for a, b in v["lim"].most_common(3)),
                     top_speculative="; ".join(f"{a} {b}" for a, b in v["spec"].most_common(3)),
                     top_error="; ".join(f"{a} ({b})" for a, b in v["err"].most_common(2)))
                for k, v in sorted(fams.items())]
    _csv(os.path.join(out, "families.csv"), fam_rows)
    md = _markdown(run, meta, fam_rows, rows, front_solid, front_spec, front_size, baseline, beats, top, no_fusion, small_rows,
                   baseline_05, stell_row, via_parent, parents_above)
    with open(os.path.join(out, "RESULTS.md"), "w") as fh:
        fh.write(md)
    return dict(run=run, rows=rows, baseline=baseline, beats=beats, small=small_rows, front_solid=front_solid, front_spec=front_spec)


def cost_per_MWe(r):
    """Overnight cost per net electric megawatt (M$/MWe); None when the plant makes no net power."""
    return r["overnight"] / r["P_net"] if r["P_net"] > 0 and _f(r["overnight"]) else None


def _small_rows(small_q, small_c, sens):
    """One row per (family, class, pick): pick 'gain' is the highest Q_eng under the cap, 'cost' the
    lowest overnight cost per net MW (only where some design makes net power)."""
    rows = []
    for pick, table in (("gain", small_q), ("cost", small_c)):
        for (key, solid), r in table.items():
            fam, p = get(key), r["params"]
            full = score(fam, p, keep_info=True)
            s = sensitivity(fam, p, full) if sens and full.get("ok") else {}
            rows.append(dict(
                family=key, solid=solid, pick=pick, fuel=r["fuel"], Q_eng=r["Q_eng"], Q_sci=full.get("Q_sci"),
                P_fus=r["P_fus"], P_fus_avg=p_fus_avg(r), P_net=r["P_net"], overnight=r["overnight"],
                cost_per_MWe=cost_per_MWe(r), COE=r["COE"], size=r["size"], limiting=r["limiting"], limiting_value=r["limiting_value"],
                least_certain=s.get("least_certain", r["least_certain"]),
                Q_at_1sigma=((s["rows"][0]["Q_eng"] if s["rows"][0]["feasible"] else "infeasible")
                             if s.get("rows") else None),
                speculative_because="; ".join(dict.fromkeys(r["reasons"])),
                params=json.dumps(p, sort_keys=True), phase=r["phase"]))
    rows.sort(key=lambda x: (not x["solid"], x["pick"] != "gain", -x["Q_eng"]))
    return rows


def _small_md(small_rows):
    """The small-machine section of RESULTS.md."""
    by = {(x["family"], x["solid"], x["pick"]): x for x in small_rows}
    solid = [x for x in small_rows if x["solid"] and x["pick"] == "gain"]
    spec = [x for x in small_rows if not x["solid"] and x["pick"] == "gain"]
    L = ["", f"## Small machines: fusion power at or under {P_FUS_SMALL:.0f} MW", "",
         "Q_eng rewards size (fixed loads spread over a bigger plant), so this view caps the fusion power "
         "averaged over the cycle for every family (flat-top times duty for a pulsed tokamak, the shot-rate "
         "average for a pulsed driver; a pulsed tokamak's flat-top runs above the cap). The sweep optimises "
         "for it directly: evolution runs for Q_eng and for overnight cost per net MW, both under the cap. "
         "Q_eng above 1 is needed to go small but is not enough: a row that makes only a few MW net (a "
         "single-driver machine pinned below the cap by its driver's yield and rate) is not a plant. Cost "
         "per net MWe is overnight cost over net electric power; there is none where the plant makes no "
         "net power.", ""]
    head = ["| family | fuel | Q_eng | Q_sci | P_fus MW, cycle average | P_net MW | size m | M$ per net MWe | limiting | "
            "least certain (1σ push → Q_eng) | cheapest design: M$ per net MWe (its Q_eng, P_net MW) |",
            "|---|---|---:|---:|---:|---:|---:|---:|---|---|---|"]

    def line(x):
        c = by.get((x["family"], x["solid"], "cost"))
        cheap = f"{_g(c['cost_per_MWe'])} ({_g(c['Q_eng'])}, {_g(c['P_net'], '{:.0f}')})" if c else "–"
        return (f"| {x['family']} | {x['fuel']} | {_g(x['Q_eng'])} | {_g(x['Q_sci'])} | {_g(x['P_fus_avg'])} | "
                f"{_g(x['P_net'], '{:.0f}')} | {_g(x['size'], '{:.2g}')} | {_g(x['cost_per_MWe'])} | "
                f"{x['limiting']} {_g(x['limiting_value'], '{:.2f}')} | {x['least_certain']} → "
                f"{_g(x['Q_at_1sigma'])} | {cheap} |")

    can = [x for x in solid if x["Q_eng"] > 1]
    cannot = [x for x in solid if not x["Q_eng"] > 1]
    L += ["### Best solid design per family", "",
          ("Solid families that make net power under the cap: " + ", ".join(x["family"] for x in can) + ".") if can
          else "No solid design makes net power under the cap.", ""]
    if can:
        L += head + [line(x) for x in can]
    if cannot:
        # their "best" point is often a degenerate one (fusion power near zero, Q_eng near zero), so it
        # is named, not tabulated; small.csv keeps the full rows
        L += ["", "No solid design makes net power under the cap in: " + ", ".join(
            f"{x['family']} (best Q_eng {_g(x['Q_eng'], '{:.2f}')}, limited by {x['limiting']})" for x in cannot)
            + ". Their rows are in `small.csv`."]
    L += ["", "### Best speculative design per family", "",
          "These rest on at least one unvalidated or out-of-range scaling, so they show where a family "
          "might go small, not that it can.", ""] + head + [line(x) for x in spec]
    return L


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


def _markdown(run, meta, fam_rows, rows, fs, fp, fz, baseline, beats, top, no_fusion=(), small_rows=(), baseline_05=None,
              stell_row=None, via_parent=(), parents_above=()):
    L = [f"# Concept search results (run `{run}`)", "",
         f"{meta['evaluations']:,} evaluations over {len(meta['families'])} families and hybrids "
         f"({meta['n']:,} Latin-hypercube points each, then differential evolution on five objectives), "
         f"{meta['seconds']:.0f} s. Every point is scored on the same whole-plant ledger (`reactor/plant.py`).", "",
         "**Solid** = feasible (every margin within its limit) and resting only on measured or design-study "
         "scalings inside their validity ranges. **Speculative** = feasible only with an unvalidated (S) "
         "scaling or outside a scaling's range: listed, never counted as a win.", ""]
    L += ["## Calibration against the plant ledger", "",
          "The search's tokamak, pinned at `reactor/plant.py`'s reference plasmas and their heating mix "
          "(`calibrate.py`):", "", calibration_table(), ""]
    L += ["## Families", "", "Counts are over the Latin hypercube, an even sample of each family's box; "
          "the last column is the differential-evolution evaluations on top.", "",
          "| family | sampled | ran | feasible | solid | commonest limiting physics | DE evaluations |",
          "|---|---:|---:|---:|---:|---|---:|"]
    for f in fam_rows:
        L.append(f"| {f['family']} | {f['n']:,} | {f['ok']:,} | {f['feasible']:,} | {f['solid']:,} | {f['top_limiting']} | "
                 f"{f['de_evaluations']:,} |")
    L += ["", "## Ranked: best feasible design per family", "",
          f"Tokamak baseline (best solid tokamak, counting a tokamak+fuel that chose D-T as a tokamak): Q_eng = {_g(baseline)} "
          f"with plant.py's per-system heating wall-plugs; {_g(baseline_05)} with every heating system at 0.5 "
          "(for the design shown). Each row shows the cheapest design within 1 % of its family's best Q_eng, so "
          "a row's Q_eng can sit up to 1 % under that best; the baseline and the beats compare the bests."
          + (f" Best solid stellarator: Q_eng {_g(stell_row['Q_eng_best'])}; {_g(stell_row.get('Q_eng_heat05'))} with every "
             "heating system at 0.5, so the tokamak's lead depends on its ICRF heating at 0.70 (the stellarator's "
             "ECRH is 0.35) and on the divertor limit (see the README)." if stell_row else ""), "",
          "The last column pushes the fixed design shown, which usually sits on several limits at once, so "
          "'infeasible' there means that design breaks, not that the family does: re-optimised under the same "
          "push, the solid tokamak and stellarator lose only a few per cent (`REVIEW.md`, round 5).", "",
          "| # | family | class | fuel | Q_eng | Q_sci | P_fus MW | P_net MW | overnight M$ | M$ per net MWe | Q_eng at ≤500 MW fusion | COE $/MWh | size m | limiting | least certain (1σ push → Q_eng) |",
          "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    for i, r in enumerate(rows[: max(top, len(rows))], 1):
        L.append(f"| {i} | {r['family']} | {'solid' if r['solid'] else 'speculative'} | {r['fuel']} | {_g(r['Q_eng'])} | {_g(r['Q_sci'], '{:.3g}')} | "
                 f"{_g(r['P_fus'], '{:.0f}')} | {_g(r['P_net'], '{:.0f}')} | {_g(r['overnight'], '{:.0f}')} | "
                 f"{_g(r['cost_per_MWe'])} | {_g(r['Q_eng_small'])} | {_g(r['COE'], '{:.0f}')} | {_g(r['size'], '{:.2g}')} | "
                 f"{r['limiting']} {_g(r['limiting_value'], '{:.2f}')} | {r['least_certain']} → {_g(r['Q_at_1sigma'])} |")
    L += _small_md(small_rows)
    L += ["", "## Beats the tokamak baseline", ""]
    if not beats:
        L.append("Nothing outside the tokamak family beats the baseline.")
    for r in beats:
        tag = "solid" if r["solid"] else f"speculative ({r['speculative_because']})"
        par = f" Its parent {r['family'].split('+')[0]} ({'solid' if r['solid'] else 'speculative'}) reaches {_g(r['parent_Q_eng'])} alone." \
            if r.get("parent_Q_eng") is not None else ""
        L.append(f"- {r['family']}: best Q_eng {_g(r['Q_eng_best'])}; shown design {_g(r['Q_eng'])} ({_g(r.get('Q_eng_heat05'))} at 0.5 heating), {tag}. "
                 f"Limiting: {r['limiting']}; least certain: {r['least_certain']}.{par}")
    for r in via_parent:
        L.append(f"- (not counted) {r['family']}: best Q_eng {_g(r['Q_eng_best'])}, no more than its parent "
                 f"{r['family'].split('+')[0]} ({'solid' if r['solid'] else 'speculative'}) reaches alone "
                 f"({_g(r['parent_Q_eng'])}), so the modifier adds nothing; it is above the baseline only through the parent.")
    for r in parents_above:
        what = "the baseline's own machine" if r["family"] == "tokamak" else "a plain family"
        L.append(f"- (not counted) {r['family']} (speculative): best Q_eng {_g(r['Q_eng_best'])}, {what} "
                 f"outside its scalings' ranges ({r['speculative_because']}). The hybrids above stand on it.")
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
    L += ["", "Files: `ranked.csv` (with each design's parameters), `small.csv`, `pareto.csv`, `families.csv`.", ""]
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
