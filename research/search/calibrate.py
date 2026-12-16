"""Calibration against reactor/plant.py: the search's tokamak, pinned at plant.py's reference plasmas,
must score what plant.py scores.

For each case the tokamak family is run at the case's geometry, field, plasma current, density,
heating power and heating mix, with the temperature bisected until its fusion power equals the case's.
This checks the plant side only (the plasma is pinned, so its confinement margin is not tested). Its
Design then goes through the search ledger twice:

  * on the case's own plant.py assumptions (ARC 2015 carries the paper's blanket gain, efficiency and
    heating wall-plugs): this tests that the family's Design and the ledger reproduce plant.py;
  * on the harness assumptions every swept design is scored on (ledger.harness_assumptions): this is
    what the search would report for that machine.

The test (tests/test_calibration.py): both within 10% of plant.py's own figure (1.97 and 2.41).
The 0.5 column shows the same machine with every heating system at 0.5 wall-plug (ledger.ETA_HEAT).

ARC 2015 and ARC V0 are one machine (same size, field, fusion and heating power). plant.py's two
figures differ because ARC 2015 takes the paper's LHCD + ICRF mix and blanket gain, and V0 prices all
38.6 MW as ICRF at 0.70. A uniform wall-plug cannot see the mix, so it gives both the same score and
cannot be within 10% of both. Left to itself the family prices V0's current drive as LHCD and scores
it 1.83 (the last column), so plant.py's 2.41 is the optimistic one of the two.
"""
from __future__ import annotations

from . import ledger as L
from .families import tokamak as T
from .ledger import plant
from .scaling import Ctx

TOL = 0.10


def _cases():
    c = plant._arc2015()
    yield dict(name="ARC 2015", op=c["op"], phys=c["phys"], Ip=7.8, n_avg=1.3, mode="steady", published=1.97)
    yield dict(name="ARC V0", op=plant.R2_EXAMPLE, phys={}, Ip=7.8, n_avg=1.3, mode="steady", published=2.41)
    yield dict(name="pulsed example", op=plant.PULSED_EXAMPLE, phys={}, Ip=7.8, n_avg=1.3, mode="pulsed",
               published=None)


def pinned(case, T_keV, own_mix=True):
    op = case["op"]
    p = dict(R0=op.R0, A=op.R0 / op.a, kappa=op.kappa, B0=op.B0, Ip=case["Ip"], n_avg=case["n_avg"], T=T_keV,
             P_aux=op.P_heat, mode=case["mode"], magnet="hts", fuel="DT")
    if own_mix:
        tot = sum(op.heating.values())
        p["heating"] = {k: v / tot for k, v in op.heating.items()}
    if case["mode"] == "pulsed":
        p["t_flat"] = op.t_flat
    ctx = Ctx()
    d, info = T.model(p, ctx)
    return d, info


def match(case, lo=3.0, hi=60.0):
    """Bisect the temperature until the family's fusion power equals the case's."""
    target = case["op"].P_fus
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if pinned(case, m)[0].P_fus < target:
            lo = m
        else:
            hi = m
    return pinned(case, 0.5 * (lo + hi)) + (0.5 * (lo + hi),)


def rows():
    out = []
    for c in _cases():
        asm_case = plant.Assumptions(**c["phys"])
        q_plant = plant.evaluate(c["op"], asm_case)["Q_eng"]
        d, info, T_keV = match(c)
        q_same = L.evaluate(d, asm_case)["Q_eng"]
        q_harness = L.evaluate(d, L.harness_assumptions())["Q_eng"]
        q_family = L.evaluate(pinned(c, T_keV, own_mix=False)[0], L.harness_assumptions())["Q_eng"]
        q_half = L.evaluate(d, plant.Assumptions(eta_heat=0.5))["Q_eng"]
        out.append(dict(case=c["name"], published=c["published"], plant=q_plant, family_on_case=q_same,
                        harness=q_harness, harness_eta05=q_half, family_mix=q_family, ratio=q_harness / q_plant,
                        P_fus=d.P_fus, T_keV=T_keV, heating=dict(d.heating), t_dwell=d.t_dwell,
                        ok=abs(q_harness / q_plant - 1) <= TOL and abs(q_same / q_plant - 1) <= TOL))
    return out


def table(rs=None):
    rs = rs or rows()
    L_ = ["| case | plant.py Q_eng | family on the case's assumptions | harness Q_eng | harness / plant.py | "
          "all heating at 0.5 | within 10% | harness, family's own heating mix |",
          "|---|---:|---:|---:|---:|---:|---|---:|"]
    for r in rs:
        L_.append(f"| {r['case']} | {r['plant']:.3f} | {r['family_on_case']:.3f} | {r['harness']:.3f} | "
                  f"{r['ratio']:.3f} | {r['harness_eta05']:.3f} | {'yes' if r['ok'] else 'NO'} | {r['family_mix']:.3f} |")
    return "\n".join(L_)


def main(argv=None):
    rs = rows()
    print(table(rs))
    return 0 if all(r["ok"] for r in rs) else 1
