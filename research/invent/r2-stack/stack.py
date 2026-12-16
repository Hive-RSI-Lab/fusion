#!/usr/bin/env python3
"""Round 2: the r1 survivors stacked on reactor/plant.py, scored where the R2 gate is scored.

    python research/invent/r2-stack/stack.py      # prints the table; writes research/invent/r2-stack/stack.md

Machines: ARC V0 (plant._arc2015's operating point) and the scan's closest R2 design, PT R7.5 B11 q* 3.36
(18.8 MA, 50 MW installed), re-evaluated by reactor/scan/run_scan.evaluate_machine from the POPCON cache with
the lever patched into the scan's settings (the scan's own adverse re-tune, loads held at design size, both
gate scalings).

Two columns:
  gate    heating wall-plug 0.5, eta_th 0.40, blanket "assumed" M 1.2: the values the gate fixes.
  levers  each lever at its own efficiency, with its refuter's penalty loads; then all of them together.

Penalties (from the r1 checks, research/invent/*/critique.md and deep/check.md):
  klystron LHCD: chain eta = 0.95 (supply) x eta_k x 0.76 (transmission) / 1.02 (2 % auxiliaries);
                 checker eta_k 0.70 -> 0.4955, refuter eta_k 0.60 -> 0.425.
  sCO2:          eta_net 0.4641 with CO2 seal make-up 2.008 MW at P_th 653.4 MW (0.307 % of P_th, charged in
                 f_site); low end: intermediate-loop fallback, eta 0.4467, seal load, loop pump 1 % of P_th.
  blanket:       plant.BLANKETS["design"] (own 3-D neutronics, M 1.190, 3 cm Be); be20_provisional shown as a
                 labelled sensitivity only until afbeb's 3-D be20out case lands.
Adverse corner for a heating lever: the gate derates heating wall-plug 0.5 -> 0.40 (x 0.8); a lever gets the same
x 0.8 on its own value.
"""
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "reactor"))
sys.path.insert(0, str(ROOT / "reactor" / "scan"))
import plant  # noqa: E402
import run_scan as rs  # noqa: E402


def chain(eta_k):
    return 0.95 * eta_k * 0.76 / 1.02


F_SEAL = 2.008 / 653.4
SCO2 = 0.4641
LOOP = 0.4467
F_LOOP_PUMP = 0.01
A0 = plant.Assumptions()

GATE = dict(eta_heat=0.5, eta_th=0.40, f_add=0.0, blanket="assumed")
LEVERS = [
    ("gate", {}),
    ("klystron LHCD, checker (klystron 0.70)", dict(eta_heat=chain(0.70))),
    ("klystron LHCD, refuter (klystron 0.60)", dict(eta_heat=chain(0.60))),
    ("sCO2 direct, seal load", dict(eta_th=SCO2, f_add=F_SEAL)),
    ("sCO2 intermediate loop (low end)", dict(eta_th=LOOP, f_add=F_SEAL + F_LOOP_PUMP)),
    ("blanket design, 3 cm Be (M 1.190)", dict(blanket="design")),
    ("blanket be20 provisional (sensitivity)", dict(blanket="be20_provisional")),
    ("all, high: klystron checker + sCO2 + design blanket",
     dict(eta_heat=chain(0.70), eta_th=SCO2, f_add=F_SEAL, blanket="design")),
    ("all, low: klystron refuter + sCO2 loop + design blanket",
     dict(eta_heat=chain(0.60), eta_th=LOOP, f_add=F_SEAL + F_LOOP_PUMP, blanket="design")),
    ("sCO2 + design blanket, heating at gate 0.5",
     dict(eta_th=SCO2, f_add=F_SEAL, blanket="design")),
]

R75 = dict(family="PT", R0=7.5, B0=11.0, q_star=3.36)
P_INST = 50.0


def r75_tasks():
    g = {}
    for job in rs.jobs():
        k = job[0]
        if all(k[x] == v for x, v in R75.items()) and k["scaling"] in rs.GATE_SCALINGS:
            g.setdefault(k["scaling"], {})[k["variant"]] = str(rs.cache_path(job))
    return [(dict(R75, scaling=sc), p, "full") for sc, p in sorted(g.items())]


def r75(s):
    old = dict(SCAN_ASM=rs.SCAN_ASM, BLANKET=rs.BLANKET, adverse_asm=rs.adverse_asm)
    eh = s["eta_heat"]
    rs.SCAN_ASM = dict(rs.SCAN_ASM, eta_heat=eh, eta_th=s["eta_th"], f_site=A0.f_site + s["f_add"])
    rs.BLANKET = s["blanket"]
    rs.adverse_asm = lambda asm, Pc: replace(asm, eta_heat=0.8 * eh, P_cryo_override=2 * Pc)
    try:
        out = {}
        for t in r75_tasks():
            _, designs = rs.evaluate_machine(t)
            ds = [d for d in designs if d["machine_ok"] and d["key"]["P_inst"] == P_INST]
            out[t[0]["scaling"]] = max(ds, key=lambda d: (rs.d_margin(d), -d["per_kWe"]))
        return out
    finally:
        for k, v in old.items():
            setattr(rs, k, v)


def arc(s):
    """ARC V0 on the full plant.py ledger; adverse plasma is Astra's adverse case (absorbed heating 38.6 -> 105 MW
    at 525 MW), heating wall-plug x 0.8, cryoplant x 2, loads held."""
    op = plant._arc2015()["op"]
    b = plant.BLANKETS[s["blanket"]]
    asm = replace(A0, M_n=b.M_hot, M_low=b.M_low, eta_th=s["eta_th"], f_site=A0.f_site + s["f_add"],
                  eta_heat=s["eta_heat"])
    nom = plant.power_ledger(op, asm)
    adv = plant.power_ledger(replace(op, P_heat=105.0),
                             replace(asm, eta_heat=0.8 * s["eta_heat"], P_cryo_override=2 * nom["P_cryo"]))
    return nom["Q_eng"], adv["Q_eng"]


def adv_q(d):
    return d["adv_retuned"]["Q_eng"] if d.get("adv_retuned") else float("nan")


def main():
    rows = []
    for name, ch in LEVERS:
        s = dict(GATE, **ch)
        a = arc(s)
        r = r75(s)
        rows.append((name, s, a, r))
        print(name, f"ARC {a[0]:.3f}/{a[1]:.3f}",
              {sc: (round(d["nom"]["Q_eng"], 3), round(adv_q(d), 3), d["key"]["mode"]) for sc, d in r.items()},
              flush=True)
    g = rows[0]
    sc = rs.GATE_SCALINGS
    out = ["# Round 2 stack on reactor/plant.py", "",
           "Generated by `research/invent/r2-stack/stack.py`; see its docstring for every efficiency and penalty.", "",
           "Q_eng nominal / adverse (adverse: the scan's re-tuned adverse plasma, loads held). "
           "R7.5 = PT R7.5 B11 q* 3.36, 50 MW installed. Gate: nominal >= 3 and adverse > 1 on both scalings.", "",
           "| Case | heat wp | eta_th | blanket | ARC V0 | R7.5 " + " | R7.5 ".join(rs.SC_LABEL[x] for x in sc)
           + " | Δ R7.5 worse nominal | Δ R7.5 worse adverse |",
           "|---|---|---|---|---|" + "---|" * len(sc) + "---|---|"]
    def worse(r):
        return min(r[x]["nom"]["Q_eng"] for x in sc), min(adv_q(r[x]) for x in sc)
    gn, ga = worse(g[3])
    for name, s, a, r in rows:
        wn, wa = worse(r)
        out.append(f"| {name} | {s['eta_heat']:.3f} | {s['eta_th']:.4f} | {s['blanket']} | {a[0]:.2f} / {a[1]:.2f} | "
                   + " | ".join(f"{r[x]['nom']['Q_eng']:.2f} / {adv_q(r[x]):.2f}" for x in sc)
                   + f" | {wn - gn:+.3f} (to 3: {3 - wn:+.3f}) | {wa - ga:+.3f} |")
    Path(__file__).with_name("stack.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    return rows


if __name__ == "__main__":
    main()
