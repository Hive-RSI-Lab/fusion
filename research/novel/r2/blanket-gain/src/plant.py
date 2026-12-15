"""Plant ledgers of the round-1 survivors with the blanket multiplication M
computed here. For each concept: Q_eng at the round-1 assumption (M = 1.1 or
the concept's own) and at the M of the best blanket that still breeds, in the
geometry that fits the concept; and the gain variable needed for Q_eng = 1.
Formulas and parameters are the round-1 critics' (research/novel/r1), checked
to reproduce their numbers at their M (see results/plant_check.csv).
M enters as the thermal-power factor 0.8 M + 0.2 (neutrons carry 14.06 of
17.59 MeV; the alpha 20 % is not multiplied).
Writes results/plant.csv, results/plant_check.csv, results/m_by_geometry.csv,
results/plant.json."""
import contextlib
import csv
import io
import json
import sys

import numpy as np
from scipy.optimize import brentq

import blanket as b

RES = b.TRACK / "results"
F = lambda M: 0.8 * M + 0.2
f_n = b.E_N / b.E_DT  # 0.7993


# ---------------------------------------------------------------- ledgers
def sfs(M, Qd, r=0.0, fB=0.88, eta_tr=0.9, eta_th=0.4, eta_r=0.9):
    return eta_th * (Qd * F(M) + 1 - r * fB) / (1 / eta_tr - eta_r * r * fB)


def mirror(M, Q, eta_dc=0.0, eta_th=0.42, eta_h=0.85, p_o=0.068):
    return (eta_th * 0.8 * M * Q + (1 + 0.2 * Q) * (eta_dc + eta_th * (1 - eta_dc))) / (1 / eta_h + p_o)


def arc(M, Q, eta_th=0.4, eta_aux=0.4, P_aux=38.6, P_fix=20.0):
    return eta_th * (Q * F(M) + 1) / (1 / eta_aux + P_fix / P_aux)


# QI stellarator: reuse r1 c2_stell.py physics (imported, it prints on import)
sys.path.insert(0, str(b.REPO / "research/novel/r1/scripts/astra"))
with contextlib.redirect_stdout(io.StringIO()):
    import c2_stell as cs


def stell_point(rho=2.0):
    f = cs.f_steady(rho)
    Pf, Ph, Q, W = cs.ledger(f)
    return Pf / 1e6, Ph / 1e6


def stell(M, Q, Ph=None, rho=2.0):
    """Q = P_f/P_h with P_h held at the rho point; r1 ledger
    gross = 0.42 (P_f + P_h) generalised to 0.42 (P_f F(M) + P_h)
    (the r1 code is the M = 1 case)."""
    if Ph is None:
        Ph = stell_point(rho)[1]
    return 0.42 * (Q * Ph * F(M) + Ph) / (Ph / cs.eta_h + cs.other / 1e6)


def liquidline(M, Qf, eta_th=0.45, eta_ch=0.9):
    return Qf * F(M) * eta_th * eta_ch


def uvfi(M, G, eta_d=0.07, eta_th=0.45, r1_form=False):
    return eta_d * G * eta_th * (M if r1_form else F(M))


def steadymag(M, G, eta_L=0.10, eta_th=0.45, E_L=1.0, f=10.0, P_bop=15.0):
    return eta_th * F(M) * G * E_L * f / (E_L * f / eta_L + P_bop)


def magfuse(M, G):
    """r1: 1.7 at L = 1 cm, G ~ 37, M = 1.1; Q_eng taken proportional to
    G F(M) (driver energy per shot fixed) [A]."""
    return 1.7 * (G / 37.0) * F(M) / F(1.1)


def dhe3(M, Qeng_at_M1=1.35, f_neut=0.05):
    """D-He3 ST: neutron share of fusion power f_neut [A 0.02-0.08]; only that
    share is multiplied. Q_eng scales with 1 - f_neut + f_neut M'."""
    return Qeng_at_M1 * (1 - f_neut + f_neut * (M / 1.0))


CONCEPTS = [
    # name, geometry, ledger(M,x), x name, central x, r1 M, r1 value, kwargs label
    ("SFS pinch, no recovery, 3 us", "pinch_electrode", lambda M, x: sfs(M, x, r=0.0), "Q_d", 3.50, 1.1, 1.72),
    ("SFS pinch, r=0.8 recovery, 3 us", "pinch_electrode", lambda M, x: sfs(M, x, r=0.8), "Q_d", 3.50, 1.1, 3.42),
    ("SFS pinch, no recovery, 1 us", "pinch_electrode", lambda M, x: sfs(M, x, r=0.0), "Q_d", 1.27, 1.1, None),
    ("Centrifugal mirror, eta_dc=0", "mirror_rod", lambda M, x: mirror(M, x, 0.0), "Q_p", 1.51, 1.1, 0.89),
    ("Centrifugal mirror, eta_dc=0.6", "mirror_rod", lambda M, x: mirror(M, x, 0.6), "Q_p", 1.51, 1.1, 1.25),
    ("Centrifugal mirror, eta_dc=0.6, Q_p=7", "mirror_rod", lambda M, x: mirror(M, x, 0.6), "Q_p", 7.0, 1.1, None),
    ("ARC-class tokamak (baseline)", "torus", arc, "Q", 13.6, 1.1, 2.08),
    ("QI stellarator, rho=2", "torus", stell, "Q", None, 1.0, 1.90),
    ("LiquidLine (1-D)", "sphere", liquidline, "Q_f", 4.75, 1.1, 2.08),
    ("UV-FI, eta_d=0.07", "sphere", uvfi, "G", 40.0, 1.1, 1.38),
    ("SteadyMag, eta_L=0.10", "sphere", steadymag, "G", 30.0, 1.15, 1.31),
    ("MagFuse, L=1 cm", "sphere", magfuse, "G", 37.0, 1.1, 1.70),
    ("D-He3 ST (hot-ion)", "torus", lambda M, x: dhe3(M), "-", None, 1.0, None),
]


def m_table():
    rows = list(csv.DictReader(open(RES / "geom_scan.csv")))
    out = {}
    for g in sorted({r["geometry"] for r in rows}):
        rs = [r for r in rows if r["geometry"] == g]
        d = {}
        for lab, tmin in (("TBR>=1.05", 1.05), ("TBR>=1.15", 1.15)):
            ok = [r for r in rs if float(r["TBR"]) >= tmin]
            if ok:
                best = max(ok, key=lambda r: float(r["M_bb"]))
                worst = min(ok, key=lambda r: float(r["M_bb"]))
                d[lab] = dict(stack=best["stack"], M_bb=float(best["M_bb"]),
                              M_all=float(best["M_all"]), TBR=float(best["TBR"]),
                              low_stack=worst["stack"], low_M_bb=float(worst["M_bb"]))
        d["max_any"] = max(float(r["M_bb"]) for r in rs)
        out[g] = d
    return out


def x_req(fun, M, lo=1e-3, hi=1e4):
    try:
        return brentq(lambda x: fun(M, x) - 1.0, lo, hi)
    except ValueError:
        return float("nan")


if __name__ == "__main__":
    MT = m_table()
    hyb = []
    if (RES / "hybrid_fixed.csv").exists():
        hyb = list(csv.DictReader(open(RES / "hybrid_fixed.csv")))
    Pf2, Ph2 = stell_point(2.0)
    check, rows = [], []
    for name, g, fun, xn, x0, M1, q1 in CONCEPTS:
        if x0 is None and name.startswith("QI"):
            x0 = Pf2 / Ph2
        if q1 is not None:
            check.append({"concept": name, "M": M1, xn: x0, "r1_Q_eng": q1,
                          "this_code": round(fun(M1, x0), 3)})
        mt = MT.get(g, {})
        cases = [("r1 assumption", M1, "")]
        for lab in ("TBR>=1.05", "TBR>=1.15"):
            if lab in mt:
                cases.append((f"best M_bb, {lab}", mt[lab]["M_bb"], mt[lab]["stack"]))
                cases.append((f"lowest M_bb, {lab}", mt[lab]["low_M_bb"], mt[lab]["low_stack"]))
                cases.append((f"best M_all, {lab}", mt[lab]["M_all"], mt[lab]["stack"] + " (incl. shield/electrode heat)"))
        if g == "pinch_electrode":
            for h in hyb:
                cases.append((f"HYBRID {h['fuel']} k={h['keff_interp']}",
                              float(h["M_bb_plus_EGD"]), f"eps={h['eps_fissile']} TBR={h['TBR']}"))
        base_req = x_req(fun, M1) if xn != "-" else float("nan")
        for lab, M, st in cases:
            q = fun(M, x0) if x0 is not None or xn == "-" else float("nan")
            xr = x_req(fun, M) if xn != "-" else float("nan")
            rows.append({"concept": name, "geometry": g, "case": lab, "stack": st,
                         "M": round(M, 4), "gain_var": xn, "gain_central": x0 if x0 is None else round(x0, 3),
                         "Q_eng_at_central": round(q, 3),
                         "gain_req_for_Qeng1": round(xr, 3),
                         "gain_req_change_vs_r1_pct": round(100 * (xr / base_req - 1), 1)
                         if base_req == base_req and xr == xr else ""})
    for nm, data in (("plant.csv", rows), ("plant_check.csv", check),
                     ("m_by_geometry.csv", [dict(geometry=g, **{f"{k}_{kk}": vv for k, v in d.items()
                                                               if isinstance(v, dict) for kk, vv in v.items()},
                                                 max_any_M_bb=d["max_any"]) for g, d in MT.items()])):
        keys = []
        for r in data:
            for k in r:
                if k not in keys:
                    keys.append(k)
        with open(RES / nm, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            w.writerows(data)
    b.save({"m_by_geometry": MT, "plant": rows, "check": check,
            "stell_rho2": {"P_f_MW": Pf2, "P_h_MW": Ph2}}, "plant.json")
    for r in check:
        print(r)
    for r in rows:
        print(r)
