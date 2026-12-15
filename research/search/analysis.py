"""Least-certain assumption by sensitivity, for the ranked table.

For a candidate, every scaling it used is pushed one sigma the unfavourable way (value times or
divided by the scaling's `unc`, whichever does more damage) and the candidate is re-scored.
Damage: breaking a limit counts first (ranked by how far the worst margin goes), then the drop in
Q_eng. The scaling whose one-sigma push does the most damage is the least certain assumption; the push
also shows whether the candidate survives (stays feasible with Q_eng > 1) under it.
"""
from __future__ import annotations

import math

from .machine import score
from .scaling import REGISTRY


def sensitivity(family, p, base=None):
    base = base or score(family, p, keep_info=False)
    if not base.get("ok"):
        return dict(ok=False)
    q0 = base["Q_eng"]
    rows = []
    for key in base["scalings"]:
        s = REGISTRY.get(key)
        if s is None or s.unc <= 1.0:
            continue
        worst = None
        for m in (s.unc, 1 / s.unc):
            r = score(family, p, {key: m}, keep_info=False)
            ok = bool(r.get("ok"))
            q = r["Q_eng"] if ok else -math.inf
            feas = ok and r["feasible"]
            mm = max((v if v == v else 1e9) for v in r["margins"].values()) if ok and r["margins"] else 1e9
            # damage order: infeasible beats feasible; then the worse margin; then the lower gain
            dmg = (0, -mm, q) if not feas else (1, q, -mm)
            if worst is None or dmg < worst[0]:
                worst = (dmg, m, q, feas, mm)
        rows.append(dict(scaling=key, trust=s.trust, unc=s.unc, mult=worst[1], Q_eng=worst[2],
                         feasible=bool(worst[3]), max_margin=worst[4], dQ=worst[2] - q0, _dmg=worst[0]))
    rows.sort(key=lambda r: r["_dmg"])
    for r in rows:
        r.pop("_dmg")
    return dict(ok=True, Q_eng=q0, rows=rows, least_certain=rows[0]["scaling"] if rows else "",
                survives_all=all(r["feasible"] and r["Q_eng"] > 1 for r in rows))
