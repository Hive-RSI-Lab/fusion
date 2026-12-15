"""Checks behind review/R-review.md (reactor track R1 to R4).

Run from reactor/ (each section is a few seconds to two minutes; the scan cache must exist):

    heavy --quick ../.envs/sys/bin/python ../review/r_review_checks.py ledger cost
    heavy --quick ../.envs/sys/bin/python ../review/r_review_checks.py divertor
    heavy --quick ../.envs/sys/bin/python ../review/r_review_checks.py h1

Sections
    ledger    headline machine: re-tuned adverse corner against the line-Greenwald cap, and
              one-at-a-time ledger sensitivities (findings 1, 3, 4)
    cost      lean against fabricated cost basis for the headline and the ranking (finding 5)
    divertor  an ITER-like plasma through the same model, for q_parallel and P_sep*B/R (finding 7)
    h1        headline machine under the 2026 fit used as published, H = 1.0 (finding 2);
              writes three POPCON grids to $TMPDIR/r_review_h1/

Nothing here writes into the repo.
"""
import gzip
import json
import math
import os
import sys
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REACTOR = os.path.join(HERE, "..", "reactor")
sys.path.insert(0, os.path.join(REACTOR, "scan"))
sys.path.insert(0, REACTOR)

import plant  # noqa: E402
import popcon  # noqa: E402
import run_scan as rs  # noqa: E402

HEAD = ("PT", 9.0, 7.0, 2.6)  # family, R0 m, B0 T, q*


def _jobs(sc):
    return [j for j in rs.jobs()
            if (j[0]["family"], j[0]["R0"], j[0]["B0"], j[0]["q_star"], j[0]["scaling"]) == HEAD + (sc,)]


def _head(sc, P=150, paths=None):
    key = dict(family=HEAD[0], R0=HEAD[1], B0=HEAD[2], q_star=HEAD[3], scaling=sc)
    paths = paths or {j[0]["variant"]: str(rs.cache_path(j)) for j in _jobs(sc)}
    _, des = rs.evaluate_machine((key, paths, "full"))
    return [d for d in des if d["key"]["mode"] == "pulsed" and (P is None or d["key"]["P_inst"] == P)]


def _held(d, asm=None):
    """Re-tuned adverse Q_eng and net MWe with the site and cooling load, pumps and fuel cycle held
    at their nominal (design) value. The adverse (n, T) is the one the scan chose, not re-optimised."""
    asm = asm or plant.Assumptions()
    op = plant.OperatingPoint(**d["op"])
    opa = plant.OperatingPoint(**d["adv_retuned"]["op"])
    led = plant.power_ledger(op, asm)
    cryo = math.ceil(led["P_cryo"] * 10) / 10
    la = plant.power_ledger(opa, rs.adverse_asm(asm, cryo))
    r = led["P_th_burn"] / la["P_th_burn"]
    held = replace(asm, f_site=asm.f_site * r, f_pump=asm.f_pump * r,
                   p_fuel_cycle=asm.p_fuel_cycle * op.P_fus / opa.P_fus)
    lh = plant.power_ledger(opa, rs.adverse_asm(held, cryo))
    return f"Q_eng {lh['Q_eng']:.3f}, net {lh['P_net']:.0f} MWe"


def ledger():
    print("== re-tuned corner against the line-Greenwald cap (headline, 150 MW installed)")
    for cap in (1.0, 0.95, 0.90, 0.85):
        rs.LIM["f_GW_line"] = cap
        for sc in ("IPB98", "ITPA26"):
            for d in _head(sc):
                a, n = d["adv_retuned"], d["nom"]
                print(f"cap {cap} {sc}: nominal Q_eng {n['Q_eng']:.2f} (f_GW_line {n['f_GW_line']:.2f}) |",
                      "re-tuned adverse: none" if a is None else
                      f"re-tuned adverse Q_eng {a['Q_eng']:.3f}, net {a['P_net']:.0f} MWe, n19 {a['n19']:.1f}, "
                      f"T {a['T_keV']:.0f}, P_heat {a['P_heat']:.0f}, f_GW_line {a['f_GW_line']:.3f}, P_fus {a['P_fus']:.0f}",
                      "| gate_retuned", d["gate_retuned"])
    rs.LIM["f_GW_line"] = 1.0

    print("== ledger sensitivities, one at a time: nominal / re-tuned adverse Q_eng")
    asm = plant.Assumptions()
    for sc in ("IPB98", "ITPA26"):
        d = _head(sc)[0]
        op = plant.OperatingPoint(**d["op"])
        opa = plant.OperatingPoint(**d["adv_retuned"]["op"])
        led = plant.power_ledger(op, asm)
        cryo = math.ceil(led["P_cryo"] * 10) / 10

        def Q(asm_n, asm_a=None, op_n=op, op_a=opa):
            ln = plant.power_ledger(op_n, asm_n)
            la = plant.power_ledger(op_a, rs.adverse_asm(asm_a or asm_n, cryo))
            return f"{ln['Q_eng']:.3f} / {la['Q_eng']:.3f} (net {ln['P_net']:.0f} / {la['P_net']:.0f} MWe)"

        la = plant.power_ledger(opa, rs.adverse_asm(asm, cryo))
        print(sc, "as scanned:", Q(asm))
        print("  adverse loads MWe:", {k: round(v, 1) for k, v in la["breakdown"].items()}, f"gross {la['P_gross']:.0f}")
        print("  nominal loads MWe:", {k: round(v, 1) for k, v in led["breakdown"].items()}, f"gross {led['P_gross']:.0f}")
        # The plant is built for the nominal thermal power. These hold the loads sized by it at
        # their design value in the adverse case instead of scaling them down with the lower power.
        r = led["P_th_burn"] / la["P_th_burn"]
        print("  site and cooling load held at design value in the adverse case:",
              Q(asm, replace(asm, f_site=asm.f_site * r)))
        print("  the same, plus pumps and fuel cycle held at design value:",
              Q(asm, replace(asm, f_site=asm.f_site * r, f_pump=asm.f_pump * r,
                             p_fuel_cycle=asm.p_fuel_cycle * op.P_fus / opa.P_fus)))
        print("  half of the site and cooling load scales with power:",
              Q(asm, replace(asm, f_site=asm.f_site * (1 + r) / 2)))
        for dwell in (300.0, 600.0):
            print(f"  dwell {dwell:.0f} s:", Q(asm, None, replace(op, t_dwell=dwell), replace(opa, t_dwell=dwell)))
        print("  eta_th 0.38:", Q(replace(asm, eta_th=0.38)))
        print("  M_n 1.1:", Q(replace(asm, M_n=1.1)))
        print("  ICRF wall-plug 0.5 (nominal case only; the adverse case is 0.40 already):",
              Q(replace(asm, eta_wp=dict(asm.eta_wp, ICRF=0.5))))
        print("  adverse fusion power 5% lower:", Q(asm, None, op, replace(opa, P_fus=opa.P_fus * 0.95)))
        print(f"  CS: stored energy {asm.e_CS_GJ_per_m3 * HEAD[1] ** 3:.1f} GJ, recharge power in a 60 s dwell "
              f"{led.get('P_cs_charge', float('nan')):.0f} MW, cycle average {led['breakdown']['CS/PF recharge']:.1f} MWe")


def cost():
    asm = plant.Assumptions()
    print("== headline cost, lean against fabricated basis (150 MW installed)")
    for sc in ("IPB98", "ITPA26"):
        d = _head(sc)[0]
        op = plant.OperatingPoint(**d["op"])
        led = plant.power_ledger(op, asm)
        for basis in ("lean", "fabricated"):
            c = plant.cost(replace(op, P_heat=150.0), led, plant.CostAssumptions(basis=basis))
            print(f"{sc} {basis}:", {k: round(v, 1) for k, v in c.items() if isinstance(v, float)})
    print("== ranking of designs that pass re-tuned on both scalings, by the worse $/kWe")
    D = json.load(gzip.open(os.path.join(REACTOR, "results", "scan.json.gz")))["results"]["full"]["designs"]
    print("stored designs", len(D), "strict passes", sum(bool(x["gate"]) for x in D),
          "re-tuned passes", sum(bool(x["gate_retuned"]) for x in D))
    by = {}
    for x in D:
        k = x["key"]
        by.setdefault((k["family"], k["R0"], k["B0"], k["q_star"], k["mode"], k["P_inst"]), {})[k["scaling"]] = x
    rows = []
    for kk, v in by.items():
        if len(v) == 2 and all(y["gate_retuned"] for y in v.values()):
            fab = []
            for y in v.values():
                op = plant.OperatingPoint(**y["op"])
                led = plant.power_ledger(op, asm)
                fab.append(plant.cost(replace(op, P_heat=float(kk[5])), led,
                                      plant.CostAssumptions(basis="fabricated"))["per_kWe_net"])
            rows.append((max(y["per_kWe"] for y in v.values()), max(fab), kk))
    print("passing on both scalings:", len(rows))
    for name, order in (("lean", sorted(rows)), ("fabricated", sorted(rows, key=lambda r: r[1]))):
        print(f"top 5 by {name}:")
        for r in order[:5]:
            print(f"  lean {r[0]:.0f}  fabricated {r[1]:.0f}  {r[2]}")


def divertor():
    """An ITER-like plasma (R 6.2 m, 5.3 T, 15 MA, 10.1e19, 8.9 keV, H98 1.0) through the scan's own
    POPCON with the PT family's profile settings, to compare q_parallel and P_sep*B/R with the headline."""
    fam0 = rs.FAMILIES["PT"]
    f = {k: fam0[k] for k in ("profiles", "nu_ne", "nu_ni", "Ti_Te", "a_LT", "impurities",
                              "triangularity_ratio_sep_to_psi95") if k in fam0}
    f.update(eps=2.0 / 6.2, kappa_A=1.70, delta95=0.33)
    best = None
    for qs in np.linspace(2.0, 4.2, 12):
        o = popcon.run(dict(R0=6.2, B0=5.3, q_star=float(qs), CS_flux=100.0), f,
                       dict(H=1.0, nu_T=rs.NU_T, extra_O=0.0), "ITER98y2",
                       (10.1 * 0.999, 10.1 * 1.001, 2, 8.9 * 0.999, 8.9 * 1.001, 2))
        ip = float(o["plasma_current"][0, 0]) / 1e6
        if best is None or abs(ip - 15.0) < abs(best[0] - 15.0):
            best = (ip, qs, o)
    ip, qs, o = best
    g = lambda k: float(o[k][0, 0])  # noqa: E731
    print(f"ITER-like: q* {qs:.2f}, Ip {ip:.1f} MA, P_fus {g('P_fusion'):.0f} MW (published 500), "
          f"P_aux {g('P_auxiliary_absorbed'):.0f}, P_SOL {g('power_crossing_separatrix'):.0f} MW, "
          f"P_SOL/P_LH {g('ratio_of_P_SOL_to_P_LH'):.2f}, lambda_q {g('lambda_q'):.2f} mm, "
          f"q_par {g('q_parallel'):.1f} GW/m2, PB/R {g('PB_over_R'):.0f} MW T/m, f_GW {g('greenwald_fraction'):.2f}")
    for sc in ("IPB98", "ITPA26"):
        n = _head(sc)[0]["nom"]
        print(f"headline {sc}: q_par {n['q_par']:.1f} GW/m2, PB/R {n['PB_over_R']:.0f}, P_SOL {n['P_SOL']:.0f} MW, "
              f"P_rad {n['P_rad']:.0f} MW") if all(k in n for k in ("q_par", "PB_over_R", "P_SOL", "P_rad")) \
            else print(f"headline {sc} nominal record:", {k: (round(v, 3) if isinstance(v, float) else v)
                                                          for k, v in n.items() if k != "op"})


def h1():
    """The headline machine under the 2026 fit as published: H = 1.0 nominal, 0.85 adverse. The scan
    multiplies the fit by the family's H98 0.89 although the fit already carries its 0.8958 metal-wall factor."""
    out_dir = os.path.join(os.environ.get("TMPDIR", "."), "r_review_h1")
    os.makedirs(out_dir, exist_ok=True)
    paths = {}
    for key, machine, family, variant, scaling, grid in _jobs("ITPA26"):
        v = dict(variant)
        v["H"] = v["H"] + (1.0 - rs.FAMILIES["PT"]["H"])
        o = popcon.run(machine, family, v, scaling, grid)
        o.pop("dims", None)
        paths[key["variant"]] = os.path.join(out_dir, key["variant"] + ".npz")
        np.savez_compressed(paths[key["variant"]], **o)
        print(key["variant"], "H", round(v["H"], 3), "done", flush=True)
    for d in _head("ITPA26", P=None, paths=paths):
        a, n = d["adv_retuned"], d["nom"]
        print(f"installed {d['key']['P_inst']} MW: ${d['per_kWe']:.0f}/kWe, nominal Q_eng {n['Q_eng']:.3f} "
              f"(net {n['P_net']:.0f} MWe, P_fus {n['P_fus']:.0f}, P_heat {n['P_heat']:.0f}) | strict adverse",
              d["adv"] and round(d["adv"]["Q_eng"], 3), "| re-tuned adverse",
              a and f"Q_eng {a['Q_eng']:.3f}, net {a['P_net']:.0f} MWe, P_heat {a['P_heat']:.0f}, f_GW_line {a['f_GW_line']:.2f}",
              "| gate", d["gate"], "gate_retuned", d["gate_retuned"],
              "| re-tuned adverse with design-sized loads held:", a and _held(d))


if __name__ == "__main__":
    sections = dict(ledger=ledger, cost=cost, divertor=divertor, h1=h1)
    for name in sys.argv[1:] or ["ledger", "cost"]:
        sections[name]()
