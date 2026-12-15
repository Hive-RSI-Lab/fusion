"""Published machine points each family model must reproduce before the sweep trusts it.

Each case: the family, the inputs taken from the paper (geometry, field, current, density,
temperature, heating), and the published outputs with a relative tolerance. The tolerance is
stated per quantity: 0-D models with parabolic profiles cannot do better than about 20-30 % on
fusion power (benchmark.md: cfspopcon misses SPARC by +47 % with its default settings).

`check(case)` returns rows (quantity, model, published, ratio, tolerance, pass).
tests/test_validation.py runs every case; README.md shows the table (`python3 -m search validate`).
"""
from __future__ import annotations

from .families import get as get_family, modules
from .machine import score

CASES = []   # filled below and from each family module's VALIDATION list


def case(name, family, src, params, published, note=""):
    CASES.append(dict(name=name, family=family, src=src, params=params, published=published, note=note))


# ---------------------------------------------------------------- tokamaks
case("ITER Q=10 baseline", "tokamak", "ITER",
     dict(R0=6.2, A=3.1, kappa=1.85, kappa_a=1.70, B0=5.3, Ip=15.0, n_avg=1.01, T=8.9, ti_te=8.1 / 8.9, Zeff=1.72,
          f_He=0.032, Zimp=7, c_W=0.0, P_aux=50.0, nu_n=1.0, nu_T=3.0, mode="pulsed", t_flat=400, magnet="lts",
          q95=3.0),
     {"P_fus": (500, 0.30), "W": (353, 0.20), "H_req": (1.0, 0.25), "beta_N": (1.9, 0.25), "fGW": (0.85, 0.15)},
     "Zimp 7 lumps Be 2 % and Ar 0.14 % so the fuel share n_DT/n_e is the published 0.83")
case("SPARC V2 PRD", "tokamak", "SPARC",
     dict(R0=1.85, A=1.85 / 0.57, kappa=1.97, kappa_a=1.75, B0=12.2, Ip=8.7, n_avg=3.1, T=7.3, Zeff=1.5, f_He=0.06,
          Zimp=8, c_W=1.5e-5, P_aux=11.1, nu_n=1.43, nu_T=2.5, mode="pulsed", t_flat=10, magnet="hts", q95=3.4,
          d_in=0.15),
     {"P_fus": (140, 0.30), "W": (22.3, 0.20), "H_req": (1.0, 0.25), "beta_N": (1.0, 0.25), "fGW": (0.37, 0.15),
      "P_rad": (11.8, 0.30)})
case("ARC V0 (2015)", "tokamak", "ARC1",
     dict(R0=3.3, A=3.3 / 1.13, kappa=1.84, kappa_a=141 / (2 * 3.14159 ** 2 * 3.3 * 1.13 ** 2), B0=9.2, Ip=7.8,
          n_avg=1.3, T=14.0, Zeff=1.5, f_He=0.05, Zimp=8, c_W=1e-5, nu_n=1.4, nu_T=2.0, mode="steady",
          magnet="hts", q95=7.2, gamma_cd=0.3),
     {"P_fus": (525, 0.30), "H_req": (1.8, 0.25), "beta_N": (2.59, 0.25), "fGW": (0.67, 0.15),
      "f_bs": (0.63, 0.25), "P_aux": (38.6, 0.35)},
     "P_aux is computed: the current drive needed with the bootstrap model and gamma_CD 0.3")


def all_cases():
    out = list(CASES)
    for m in modules():
        out.extend(getattr(m, "VALIDATION", []))
    return out


def check(c):
    fam = get_family(c["family"])
    r = score(fam, c["params"])
    if not r["ok"]:
        raise RuntimeError(f"{c['name']}: {r['error']}")
    rows = []
    for k, (pub, tol) in c["published"].items():
        v = r["info"][k] if k in r["info"] else r[k]
        ratio = v / pub
        rows.append(dict(q=k, model=v, published=pub, ratio=ratio, tol=tol, ok=abs(ratio - 1) <= tol))
    return rows, r


def table():
    lines = ["| machine | quantity | model | published | ratio | tolerance |", "|---|---|---|---|---|---|"]
    for c in all_cases():
        rows, _ = check(c)
        for x in rows:
            mark = "" if x["ok"] else " **FAIL**"
            lines.append(f"| {c['name']} | {x['q']} | {x['model']:.3g} | {x['published']:.3g} | "
                         f"{x['ratio']:.2f}{mark} | ±{x['tol']:.0%} |")
    return "\n".join(lines)
