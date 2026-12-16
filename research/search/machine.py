"""Score one candidate: family model -> Design -> whole-plant ledger and cost -> one flat record.

The record is what the sweep stores and the report ranks:
  Q_eng, Q_sci (fusion over plasma input), P_net (MW), overnight (M$), COE ($/MWh), size (m, R_eq on plant.py's scale),
  feasible (every margin <= 1), limiting (the margin closest to or over its limit),
  speculative (+ reasons), least_certain (scaling key), plus the family's own physics numbers.
"""
from __future__ import annotations

import math
import traceback

from .ledger import evaluate as ledger_evaluate, harness_assumptions
from .scaling import Ctx

# Plant-level judgement scalings live here so every family is scored the same way.


def _q_sci(d, info=None) -> float:
    """Fusion power over the power put into the plasma (steady heating plus the cycle-averaged
    driver energy that reaches the target). Below 1 the plant's Q_eng is mostly recovered driver heat.
    A model whose driver heat is net of recovered energy reports the gross input as info['P_plasma_in']."""
    p_in = (info or {}).get("P_plasma_in")
    if p_in is None:
        p_in = float(d.P_heat) + float(d.P_drv_heat)
    return float(d.P_fus) / p_in if p_in > 0 else math.inf


def score(family, p: dict, mult: dict | None = None, *, keep_info=True) -> dict:
    ctx = Ctx(mult)
    try:
        d, info = family.model(p, ctx)
        r = ledger_evaluate(d, harness_assumptions())
    except (ValueError, ZeroDivisionError, OverflowError, FloatingPointError) as e:
        return dict(family=family.key, ok=False, error=f"{type(e).__name__}: {e}",
                    trace=traceback.format_exc(limit=3), params=dict(p))
    margins = {k: float(v) for k, v in ctx.margins.items()}
    bad = {k: v for k, v in margins.items() if not (v <= 1.0)}      # NaN counts as broken
    limiting = max(margins, key=lambda k: (margins[k] if not math.isnan(margins[k]) else 1e9)) if margins else ""
    br = r["breakdown"]
    top_load = max(br, key=br.get) if br else ""
    rec = dict(
        family=family.key, name=d.name, ok=True, params=dict(p), fuel=d.fuel,
        Q_eng=float(r["Q_eng"]), Q_sci=_q_sci(d, info), P_net=float(r["P_net"]), P_fus=float(d.P_fus), P_gross=float(r["P_gross"]),
        P_recirc=float(r["P_recirc"]), duty=float(r["duty"]),
        overnight=float(r["overnight"]), COE=float(r["COE"]),
        per_kWe=float(r["cost"]["per_kWe_net"]), size=float(d.geom.R_eq), geom=d.geom.kind,
        feasible=not bad, n_broken=len(bad), limiting=limiting,
        limiting_value=margins.get(limiting, float("nan")), margins=margins,
        top_recirc=top_load, speculative=ctx.speculative, speculative_reasons=ctx.speculative_reasons(),
        least_certain=ctx.least_certain(), scalings=sorted(ctx.used),
    )
    if keep_info:
        rec["info"] = {k: (float(v) if isinstance(v, (int, float)) else v) for k, v in info.items()}
    return rec
