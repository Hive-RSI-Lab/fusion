"""Refuter (W6 r1) for w6-hot-beryllide-multiplier: the proposer's plant() re-run with corrections.

Imports the proposer's model.py (not edited).  Uses refute_neutronics.json (refute_neutronics.py,
OpenMC sphere with the r2 builders) for the engineered bed when it exists.

Corrections (tags as in the house rules):
 B1 coverage.  Nominal f_cov 0.70 needs a 30 cm bed + plenums on the inboard, where ARC has no radial
    room (the inboard build is set by the TF leg; Sorbom et al. FED 100 (2015) 378, Table 1/Fig. 1).
    Outboard share of first-wall area ~ (R0 + 2a/pi)/(2 R0) = 0.61 [extrapolated, thin shell], times
    wall-load peaking 1.05-1.15 [extrapolated], minus divertor and ICRF launcher areas: f_cov 0.55
    (0.45-0.62).
 B2 Li-6 burnup of the 1 % breeder pebbles.  The bed makes 0.82 tritons per covered source neutron
    from ~0.1 t of Li-6.  Trajectory integrated below; the bed drifts toward the pure-Be12Ti case
    (TBR 0.79, Ti captures).  Fix: 5 % breeder pebbles (br05).
 B3 engineered bed.  An 8 MPa helium pebble-bed box needs stiffening/cooling plates (HCPB breeding
    zones ~10 vol% steel; r2 blanket.py hcpb_bz default steel 0.10), inlet/outlet plenums, a back
    pressure wall and hot-duct insulation; pebble-packing 0.82 of the proposer's 0.90.  OpenMC result
    in refute_neutronics.json [invented engineering fractions, sized from HCPB practice].
 B4 anchor.  ARC's ledger M_n 1.2 is ARC's own blanket, which has a 1 cm Be multiplier on the outer
    vacuum vessel (Sorbom 2015, sec. 5.4.3).  The proposer anchors 1.2 to the no-Be r2 tank; the
    matching anchor is FLiBe-90 + 1 cm Be, interpolated between r2 flibe90_bz100 and _Be2
    [extrapolated, 1-D sphere].  The bed replaces that 1 cm.
 B5 leak and recirculation.  The bed's back is at 1250 K next to a ~900 K tank and a pressure wall
    that must stay below ~820-870 K (EUROFER/ODS creep, [extrapolated]); internal insulation in the
    hot plenum (HTGR hot-duct practice) leaks 5 % (3-8 %) [invented].  Tritium bred in the bed (~46 g
    per day) goes straight into the 119 kg/s turbine helium; side-stream purification plus Be dust
    filtration: 3 MW (2-4) [invented].
Run from the repo root:  .envs/sys/bin/python research/invent/w6-hot-beryllide-multiplier/refute.py
"""
import copy
import importlib.util
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("w6be", os.path.join(HERE, "model.py"))
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)
lg = m.lg

NB, SC = m.load()
NOM = m.POINTS["nominal"]

# B4: ARC-like anchor with 1 cm Be (linear between 0 and 2 cm Be in the r2 scan) [extrapolated]
SC = copy.deepcopy(SC)
_a, _b = SC["flibe90_bz100"], SC["flibe90_bz100_Be2"]
SC["flibe90_bz100_Be1i"] = {"M_bb": [0.5 * (_a["M_bb"][0] + _b["M_bb"][0])],
                            "TBR": [0.5 * (_a["TBR"][0] + _b["TBR"][0])]}
REF_BE1 = "flibe90_bz100_Be1i"

# Li4SiO4 (Li-6 90 %) molecule: 4 Li, 3.6 Li-6
M_LI4SIO4 = 4 * (0.9 * 6.0151 + 0.1 * 7.0160) + 28.086 + 4 * 15.999      # g/mol
N_A = 6.022e23
SEC_FPY = 3.156e7


def Q(case_dict_or_key, nb=NB, **kw):
    p = dict(NOM)
    p.update(kw)
    case = p.pop("case")
    key = case_dict_or_key if case_dict_or_key is not None else case
    if isinstance(key, dict):
        nb = {"_syn": key}
        key = "_syn"
    r, info = m.plant(nb, SC, key, **p)
    return float(r["Q_eng"]), info


# ---------------- B2: Li-6 burnup trajectory ----------------
XS = [0.0, 0.005, 0.01, 0.02, 0.05, 0.10, 0.20]
KEYS = ["Be12Ti_p64_30_li90", "Be12Ti_p64_30_li90_br005", "Be12Ti_p64_30_li90_br01",
        "Be12Ti_p64_30_li90_br02", "Be12Ti_p64_30_li90_br05", "Be12Ti_p64_30_li90_br10",
        "Be12Ti_p64_30_li90_br20"]


def interp_case(x):
    """Linear interpolation of M_bb, TBR, bed heat and bed (n,t) in breeder-pebble fraction x."""
    for i in range(len(XS) - 1):
        if XS[i] <= x <= XS[i + 1]:
            w = (x - XS[i]) / (XS[i + 1] - XS[i])
            a, b = NB[KEYS[i]], NB[KEYS[i + 1]]
            f = lambda g: (1 - w) * g(a) + w * g(b)           # noqa: E731
            return {"M_bb": [f(lambda c: c["M_bb"][0])], "TBR": [f(lambda c: c["TBR"][0])],
                    "heat_MeV_by_cell": {"mult": f(lambda c: c["heat_MeV_by_cell"]["mult"])},
                    "nt": f(lambda c: c["cells"]["mult"]["H3-production"][0])}
    raise ValueError(x)


def burnup(x0, f_cov, years=4.0, dt=0.02, packing=0.64, solid=0.90, **kw):
    P_n = lg.evaluate(lg.arc_reference())["P_n"]
    S_n = P_n * 1e6 / (14.06 * 1.602e-13)
    v_bed = f_cov * m.A_FW * 0.30
    n0 = v_bed * solid * packing * x0 * 2400e3 / M_LI4SIO4 * 3.6 * N_A    # Li-6 atoms
    nt_be = NB[KEYS[0]]["cells"]["mult"]["H3-production"][0]               # Be/Ti/Li-7 part, not Li-6
    n, t, out = n0, 0.0, []
    while t <= years + 1e-9:
        x = x0 * n / n0
        c = interp_case(x)
        q, info = Q(c, f_cov=f_cov, **kw)
        out.append((t, x, q, 0.92 * info["tbr"]))
        n -= max(c["nt"] - nt_be, 0.0) * f_cov * S_n * dt * SEC_FPY
        n = max(n, 0.0)
        t += dt
    first = max(c0["nt"] for c0 in [interp_case(x0)]) - nt_be
    rate0 = first * f_cov * S_n * SEC_FPY / n0
    return out, n0 * 6.0151 / N_A / 1e3, rate0


def avg(traj, T):
    pts = [p for p in traj if p[0] <= T + 1e-9]
    return sum(p[2] for p in pts) / len(pts), min(p[3] for p in pts)


def main():
    print("== refute w6-hot-beryllide-multiplier ==")
    q0, i0 = Q(None)
    print(f"reproduced proposer nominal: Q_eng {q0:.3f} (proposer 2.183), M_n {i0['M_n']:.3f}, g {i0['g']:.3f}, "
          f"3-D TBR {0.92 * i0['tbr']:.3f}")
    q_mult, _ = Q(None, hot=False)
    print(f"  multiplication only (bed at ARC temperature): {q_mult:.3f}")

    print("\n-- B2 Li-6 burnup of the breeder pebbles (proposer stack, f_cov 0.70, nominal plant) --")
    for x0 in (0.01, 0.02, 0.05):
        tr, kg, rate0 = burnup(x0, NOM["f_cov"])
        a2, tmin2 = avg(tr, 2.0)
        a4, tmin4 = avg(tr, 4.0)
        q_t = {round(p[0], 2): p for p in tr}
        print(f"  x0 {x0:.3f}: Li-6 {kg:6.1f} kg, initial burn {rate0 * 100:5.1f} %/FPY; "
              f"x(1 FPY) {q_t[1.0][1]:.4f} Q {q_t[1.0][2]:.3f}; x(2 FPY) {q_t[2.0][1]:.4f} Q {q_t[2.0][2]:.3f}; "
              f"mean Q over 2 FPY {a2:.3f} (min 3-D TBR {tmin2:.3f}), over 4 FPY {a4:.3f} (min TBR {tmin4:.3f})")

    print("\n-- one correction at a time on the proposer nominal --")
    rows = [("B1 f_cov 0.55", dict(f_cov=0.55)),
            ("B4 anchor ARC 1 cm Be", dict(ref_key=REF_BE1)),
            ("B5 leak 5 %, extra 3 MW", dict(leak=0.05, extra=3.0))]
    for lab, kw in rows:
        q, info = Q(None, **kw)
        print(f"  {lab:34s} Q_eng {q:.3f} ({q - q0:+.3f}); 3-D TBR {0.92 * info['tbr']:.3f}")
    tr, _, _ = burnup(0.01, NOM["f_cov"])
    a2, tmin = avg(tr, 2.0)
    print(f"  {'B2 2-FPY mean with Li-6 burnup':34s} Q_eng {a2:.3f} ({a2 - q0:+.3f}); min 3-D TBR {tmin:.3f}")
    q5, i5 = Q(None, case="Be12Ti_p64_30_li90_br05")
    print(f"  {'B2 fix: 5 % breeder pebbles':34s} Q_eng {q5:.3f} ({q5 - q0:+.3f}); 3-D TBR {0.92 * i5['tbr']:.3f}")

    eng = None
    path = os.path.join(HERE, "refute_neutronics.json")
    if os.path.exists(path):
        with open(path) as fh:
            eng = json.load(fh)
        print("\n-- B3 engineered bed (refute_neutronics.json, OpenMC sphere) --")
        for k, v in eng.items():
            h = v["heat_MeV_by_cell"]
            q, info = Q(k, nb=eng)
            print(f"  {k:18s} M_bb {v['M_bb'][0]:.4f}  TBR {v['TBR'][0]:.3f}  bed heat {h['mult']:.2f} MeV  "
                  f"FW+armour {h['armour'] + h['fw']:.2f}  -> Q_eng {q:.3f}  3-D TBR {0.92 * info['tbr']:.3f}")
        qr = Q("repro_br01", nb=eng)[0]
        d_eng1 = Q("eng_br01", nb=eng)[0] - qr
        d_eng5 = Q("eng_br05", nb=eng)[0] - Q(None, case="Be12Ti_p64_30_li90_br05")[0] if "eng_br05" in eng else None
        print(f"  engineering penalty at nominal: br01 {d_eng1:+.3f}" +
              (f", br05 {d_eng5:+.3f} (vs proposer br05 stack)" if d_eng5 is not None else ""))

    print("\n-- corrected points (5 % breeder, engineered bed if available, ARC-anchored) --")
    case_c = "eng_br05" if eng and "eng_br05" in eng else "Be12Ti_p64_30_li90_br05"
    nb_c = eng if case_c.startswith("eng") else NB
    pts = {
        "pessimistic": dict(f_cov=0.45, T_out=1150.0, dp=0.05, leak=0.08, extra=4.0, ref_key="flibe90_bz100_Be2"),
        "nominal":     dict(f_cov=0.55, T_out=1250.0, dp=0.04, leak=0.05, extra=3.0, ref_key=REF_BE1),
        "optimistic":  dict(f_cov=0.62, T_out=1300.0, dp=0.035, leak=0.03, extra=2.0, ref_key="flibe90_bz100"),
    }
    res = {}
    for name, kw in pts.items():
        q, info = Q(case_c, nb=nb_c, **kw)
        qm, _ = Q(case_c, nb=nb_c, hot=False, **kw)
        res[name] = q
        print(f"  {name:12s} Q_eng {q:.3f} (multiplication only {qm:.3f})  M_n {info['M_n']:.3f}  g {info['g']:.3f}  "
              f"3-D TBR {0.92 * info['tbr']:.3f}")
    # burnup drift of the 5 % bed over 2 FPY, applied as a delta
    tr5, kg5, r5 = burnup(0.05, 0.55)
    a5, _ = avg(tr5, 2.0)
    d5 = a5 - tr5[0][2]
    print(f"  5 % bed burnup: {r5 * 100:.1f} %/FPY initial, 2-FPY mean shift {d5:+.3f} (included below)")
    res = {k: v + d5 for k, v in res.items()}

    print("\n-- comparison: cold r2 Be (no hot bed) on the same corrected basis (ARC 1 cm Be anchor) --")
    for key in ("flibe90_bz100_Be15", "flibe90_bz100_Be20"):
        for f in (0.55, 1.0):
            q, info = Q(key, nb=SC, f_cov=f, hot=False, extra=0.0, leak=0.0, ref_key=REF_BE1)
            print(f"  {key} f_cov {f:.2f}: Q_eng {q:.3f}, 3-D TBR {0.92 * info['tbr']:.3f}")
    kw = dict(pts["nominal"])
    lo, hi = 0.2, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        kw["f_cov"] = mid
        lo, hi = (mid, hi) if Q(case_c, nb=nb_c, **kw)[0] + d5 < lg.BAR_Q_ENG else (lo, mid)
    print(f"  f_cov needed for the bar on the corrected nominal: {hi:.3f}")
    print("\nsummary (2-FPY mean):", {k: round(v, 3) for k, v in res.items()})


if __name__ == "__main__":
    main()
