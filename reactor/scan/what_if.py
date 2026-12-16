#!/usr/bin/env python3
"""Diagnostics beside the R2 scan: what would make designs pass, and does the (n, T) grid step hide a pass.

    python scan/what_if.py settings     # whole scan, one setting changed at a time; needs the POPCON cache
    python scan/what_if.py grid         # the machines nearest the gate, POPCON re-run on a finer, hotter grid
    python scan/what_if.py blankets     # whole scan once per blanket option in plant.BLANKETS

Nothing here changes the gate or the headline in scan_tables.md. Both parts need results/scan.json.gz or
results/scan_cache from run_scan.py. They write results/what_if_settings.md, results/what_if_grid.md and results/what_if_blankets.md.
"""
import argparse
import dataclasses
import gzip
import json
import sys
import time
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_scan as rs  # noqa: E402

SC = rs.GATE_SCALINGS
A0 = rs.plant.Assumptions()


def asm(**k):
    return dict(SCAN_ASM=dict(rs.SCAN_ASM, **k))


def lim(**k):
    return dict(LIM=dict(rs.LIM, **k))


SETTINGS = [
    ("as gated", {}),
    ("heating wall-plug 0.55", asm(eta_heat=0.55)),
    ("heating wall-plug 0.6", asm(eta_heat=0.6)),
    ("heating wall-plug 0.7", asm(eta_heat=0.7)),
    ("dwell 120 s", dict(PULSE=dict(rs.PULSE, t_dwell=120.0))),
    ("dwell 60 s", dict(PULSE=dict(rs.PULSE, t_dwell=60.0))),
    ("thermal efficiency 0.42", asm(eta_th=0.42)),
    ("thermal efficiency 0.45", asm(eta_th=0.45)),
    ("site and cooling loads -10 %", asm(P_site_ref=0.9 * A0.P_site_ref, f_site=0.9 * A0.f_site)),
    ("site and cooling loads -20 %", asm(P_site_ref=0.8 * A0.P_site_ref, f_site=0.8 * A0.f_site)),
    ("coil life 8 full-power years", lim(coil_life=8.0)),
    ("q_par limit 50 GW/m^2", lim(q_par=50.0)),
    ("absorbed heating down to P_fus/100", dict(HEAT_FLOOR=1 / 100)),
    ("absorbed heating at least P_fus/30", dict(HEAT_FLOOR=1 / 30)),
    ("flat-top cap 4 h", dict(PULSE=dict(rs.PULSE, t_flat_cap=14400.0))),
]


def groups(job_list):
    g = {}
    for job in job_list:
        k = job[0]
        g.setdefault((k["family"], k["R0"], k["B0"], k["q_star"], k["scaling"]), {})[k["variant"]] = \
            str(rs.cache_path(job))
    return [(dict(family=k[0], R0=k[1], B0=k[2], q_star=k[3], scaling=k[4]), p, "full")
            for k, p in sorted(g.items()) if k[4] in SC]


def evaluate(tasks, patch, workers):
    """(summaries, designs) with run_scan's settings patched; the pool forks after the patch, so it inherits it."""
    old = {k: getattr(rs, k) for k in patch}
    try:
        for k, v in patch.items():
            setattr(rs, k, v)
        with get_context("fork").Pool(workers) as pool:
            res = pool.map(rs.evaluate_machine, tasks, chunksize=2)
        designs = [d for _, ds in res for d in ds]
        both = rs.both_scalings(designs)
        near = rs.closest_pairs(designs)
    finally:
        for k, v in old.items():
            setattr(rs, k, v)
    return [s for s, _ in res], designs, both, near


def qmax(summ, sc):
    return max((m["Q_eng_max"] for s in summ if s["key"]["scaling"] == sc and s["machine_ok"]
                for m in s["modes"].values() if m["Q_eng_max"] is not None), default=float("nan"))


def name(k):
    return f"{k['family']} R{k['R0']} B{k['B0']} q*{k['q_star']} {k['mode']} {k['P_inst']} MW"


def pair_cells(v):
    q = " / ".join(f"{v[s]['nom']['Q_eng']:.2f}" for s in SC)
    a = " / ".join("-" if v[s]["adv_retuned"] is None else f"{v[s]['adv_retuned']['Q_eng']:.2f}" for s in SC)
    c = " / ".join(f"{v[s]['per_kWe']:,.0f}" for s in SC)
    return q, a, c


def settings(workers, only=None):
    tasks = groups(rs.jobs())
    out = ["# What one changed setting does to the whole scan", "",
           "Written by `scan/what_if.py settings`. Diagnostics: the gate itself is the first row. Each row re-runs the "
           "systems stage on every machine (PT and NT, pulsed and steady) under both gate scalings with one setting "
           "changed. \"Pass\" means the same machine, mode and installed heating passes on both scalings. The adverse "
           "corner keeps its own 0.40 heating wall-plug and doubled cryoplant power.", "",
           "| setting | designs passing on both | machines passing | highest nominal Q_eng, IPB98 / 2026 fit | "
           "cheapest pass, else closest design | its nominal Q_eng | its adverse Q_eng, loads held | lean $/kWe |",
           "|---|---|---|---|---|---|---|---|"]
    for nm, patch in SETTINGS:
        t = time.time()
        summ, _, both, near = evaluate(tasks, patch, workers)
        v = both[0][1] if both else near[0][1]
        q, a, c = pair_cells(v)
        mach = len({rs.mkey(p[1][SC[0]]["key"])[:4] for p in both})
        out.append(f"| {nm} | {len(both)} | {mach} | {qmax(summ, SC[0]):.2f} / {qmax(summ, SC[1]):.2f} | "
                   f"{'' if both else 'closest: '}{name(v[SC[0]]['key'])} | {q} | {a} | {c} |")
        print(out[-1], f"{time.time() - t:.0f} s", flush=True)
    (rs.RESULTS / "what_if_settings.md").write_text("\n".join(out) + "\n")


N_FINE = (0.25, 0.95, 57)     # fraction of the Greenwald density, step 0.0125 (the scan's is 0.035)
T_FINE = (8.0, 40.0, 65)      # keV, step 0.5 (the scan's is 1.0, up to 30)


def near_machines(n):
    """The machines nearest the gate on both scalings, plus the highest nominal Q_eng machines on each."""
    with gzip.open(rs.RESULTS / "scan.json.gz", "rt") as f:
        full = json.load(f)["results"]["full"]
    keep = []
    for _, v in rs.per_machine(rs.closest_pairs(full["designs"])):
        k = rs.mkey(v[SC[0]]["key"])[:4]
        if k not in keep:
            keep.append(k)
        if len(keep) >= n:
            break
    for sc in SC:
        ms = [(max(m["Q_eng_max"] or 0 for m in s["modes"].values()), s["key"]) for s in full["machines"]
              if s["machine_ok"] and s["key"]["scaling"] == sc]
        for _, k in sorted(ms, key=lambda t: -t[0])[:n // 2]:
            k = (k["family"], k["R0"], k["B0"], k["q_star"])
            if k not in keep:
                keep.append(k)
    return keep


def grid(workers, n):
    keep = near_machines(n)
    coarse, fine = [], []
    for job in rs.jobs():
        key, machine, family, variant, scaling, g = job
        if (key["family"], key["R0"], key["B0"], key["q_star"]) in keep and key["scaling"] in SC:
            nGW = g[1] / rs.N_GRID[1]
            coarse.append(job)
            fine.append((key, machine, family, variant, scaling,
                         (N_FINE[0] * nGW, N_FINE[1] * nGW, N_FINE[2], *T_FINE)))
    rs.run_popcon(fine, workers)
    rows = {}
    for tag, jl in (("scan", coarse), ("fine", fine)):
        summ, des, both, _ = evaluate(groups(jl), {}, workers)
        rows[tag] = (summ, des, both)
    out = ["# Does the (n, T) grid step hide a pass?", "",
           "Written by `scan/what_if.py grid`. The machines nearest the gate and those with the highest nominal Q_eng, "
           "POPCON re-run on a finer and hotter grid: density in steps of 0.0125 of the Greenwald density (scan: 0.035) "
           f"and temperature in steps of 0.5 keV up to {T_FINE[1]:.0f} keV (scan: 1 keV up to 30). Same gate, same limits.", "",
           "| machine | highest nominal Q_eng, scan grid (IPB98 / 2026 fit) | same, fine grid | closest design on the fine grid | "
           "nominal Q_eng | adverse Q_eng, loads held | n, T of the nominal points | passes on both |",
           "|---|---|---|---|---|---|---|---|"]
    body = []
    for k in keep:
        sel = lambda s: (s["key"]["family"], s["key"]["R0"], s["key"]["B0"], s["key"]["q_star"]) == k
        q = {t: [qmax([s for s in rows[t][0] if sel(s)], sc) for sc in SC] for t in rows}
        near = rs.closest_pairs([d for d in rows["fine"][1] if sel(d)])
        npass = sum(1 for p in rows["fine"][2] if rs.mkey(p[1][SC[0]]["key"])[:4] == k)
        if not near:
            continue
        m, v = near[0]
        qn, a, _ = pair_cells(v)
        nt = " / ".join(f"{v[s]['nom']['n19']:.1f}, {v[s]['nom']['T_keV']:.1f}" for s in SC)
        f2 = lambda x: "none" if x != x else f"{x:.2f}"
        body.append((-m, f"| {k[0]} R{k[1]} B{k[2]} q*{k[3]} | {f2(q['scan'][0])} / {f2(q['scan'][1])} | {f2(q['fine'][0])} / "
                     f"{f2(q['fine'][1])} | {v[SC[0]]['key']['mode']} {v[SC[0]]['key']['P_inst']} MW | {qn} | {a} | {nt} | "
                     f"{npass} |"))
    out += [b for _, b in sorted(body)]
    out += ["", f"Designs passing on both scalings: {len(rows['scan'][2])} on the scan grid, {len(rows['fine'][2])} on the fine grid, "
            f"over {len(keep)} machines (machines with no point inside the limits on the fine grid are left out of the table).",
            "", "\"none\": no operating point inside the plasma limits on that grid. Under the 2026 fit these machines are "
            "over-ignited or outside the limits at every point up to 30 keV; their only points sit at 33 to 39 keV."]
    (rs.RESULTS / "what_if_grid.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


def blanket_cells(b, d):
    """Be, first-wall heat and tritium breeding of blanket b at design d's operating point."""
    s = rs.plant.blanket_summary(b, rs.plant.OperatingPoint(**d["op"]), rs.scan_ca())
    tbr = "-" if s["TBR"] is None else (f"{s['TBR']:.3f}" if s["TBR_3d"] == s["TBR"] else
                                       f"{s['TBR']:.3f} 1-D, ~{s['TBR_3d']:.2f} 3-D")
    fw = "-" if s["q_fw_nuc"] is None else f"{s['P_fw_nuc']:.0f} MW, {s['q_fw_nuc']:.2f} MW/m^2"
    return tbr, f"{s['be_t']:.0f} t, ${s['be_M']:.0f}M", fw


M_SWEEP = (1.30, 1.35, 1.38, 1.39, 1.40, 1.45, 1.50)


def blankets(workers, names=None):
    """The whole scan once per blanket option, then the base closest design under each option."""
    tasks = groups(rs.jobs())
    names = names or list(rs.plant.BLANKETS)
    out = ["# The scan under each blanket option", "",
           "Written by `scan/what_if.py blankets`. Each row re-runs the systems stage on every machine under both gate "
           "scalings with the blanket from `plant.BLANKETS`: its multiplication (heat taken out at blanket temperature, "
           "the only heat that counts toward the 0.40 cycle) in the ledger, its Be layer in the cost, and its extra "
           "radial build in the TF coil (inboard field and coil size). Shield heat is a separate line, off the cycle. "
           "Coil life keeps the scan's wall-load scaling for every option. Only an option from this lab's own "
           "neutronics model (not provisional) can count for the gate.", "",
           "| blanket | M at blanket temperature / shield | source | designs passing on both | machines passing | "
           "highest nominal Q_eng, IPB98 / 2026 fit | cheapest pass, else closest design | its nominal Q_eng | "
           "its adverse Q_eng, loads held | lean $/kWe | tritium breeding | Be inventory and cost at that design | "
           "first-wall nuclear heat |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    base = None
    for nm in names:
        b = rs.plant.BLANKETS[nm]
        t = time.time()
        summ, _, both, near = evaluate(tasks, dict(BLANKET=nm), workers)
        if nm == "assumed":
            base = near[0][1]
        v = both[0][1] if both else near[0][1]
        q, a, c = pair_cells(v)
        mach = len({rs.mkey(p[1][SC[0]]["key"])[:4] for p in both})
        old = rs.BLANKET
        rs.BLANKET = nm
        tbr, be, fw = blanket_cells(nm, v[SC[0]])
        rs.BLANKET = old
        src = ("provisional: " if b.provisional else "") + b.src
        out.append(f"| {b.name} | {b.M_hot:.3f} / {b.M_low:.3f} | {src} | {len(both)} | {mach} | "
                   f"{qmax(summ, SC[0]):.2f} / {qmax(summ, SC[1]):.2f} | {'' if both else 'closest: '}"
                   f"{name(v[SC[0]]['key'])} | {q} | {a} | {c} | {tbr} | {be} | {fw} |")
        print(out[-1], f"{time.time() - t:.0f} s", flush=True)
    if base is not None:
        k0 = base[SC[0]]["key"]
        paths = {g[0]["scaling"]: g[1] for g in tasks if (g[0]["family"], g[0]["R0"], g[0]["B0"], g[0]["q_star"]) ==
                 (k0["family"], k0["R0"], k0["B0"], k0["q_star"])}
        out += ["", f"## The closest design at M 1.2 ({name(k0)}) under each blanket", "",
                "Same machine, mode and installed heating; the operating point is re-picked under each option.", "",
                "| blanket | nominal Q_eng, IPB98 / 2026 fit | adverse Q_eng re-tuned, loads held (net MWe) | "
                "lean $/kWe | passes on both | inboard coil field (T) | Be |", "|---|---|---|---|---|---|---|"]
        for nm in names:
            b = rs.plant.BLANKETS[nm]
            r = {}
            for sc in SC:
                key = dict(family=k0["family"], R0=k0["R0"], B0=k0["B0"], q_star=k0["q_star"], scaling=sc)
                r[sc] = rs._eval_at(key, paths[sc], k0["mode"], k0["P_inst"], dict(BLANKET=nm))
            if any(x is None for x in r.values()):
                out.append(f"| {b.name} | no point within limits | - | - | no | - | - |")
                continue
            old = rs.BLANKET
            rs.BLANKET = nm
            ca = rs.scan_ca()
            tf = rs.tf_margins(k0["R0"], rs.FAMILIES[k0["family"]]["eps"] * k0["R0"],
                               rs.plant.OperatingPoint(**r[SC[0]]["op"]).kappa, k0["B0"], ca)
            _, be, _ = blanket_cells(nm, r[SC[0]])
            rs.BLANKET = old
            ad = " / ".join("-" if r[s]["adv_retuned"] is None else
                            f"{r[s]['adv_retuned']['Q_eng']:.2f} ({r[s]['adv_retuned']['P_net']:.0f})" for s in SC)
            ok = all(r[s]["gate_retuned"] for s in SC)
            qn = " / ".join(f"{r[s]['nom']['Q_eng']:.2f}" for s in SC)
            kw = " / ".join(f"{r[s]['per_kWe']:,.0f}" for s in SC)
            out.append(f"| {b.name} | {qn} | {ad} | {kw} | {'yes' if ok else 'no'} | "
                       f"{tf['B_peak']:.1f} (limit {rs.LIM['B_peak']:.0f}) | {be} |")
    out += ["", "## Pass count against multiplication at the design build", "",
            "The design option (3 cm Be, ARC build) with only M at blanket temperature changed: the multiplication a "
            "blanket must reach, with no extra build, before designs pass on both scalings.", "",
            "| M at blanket temperature | designs passing on both | machines passing | cheapest pass, else closest "
            "design | its nominal Q_eng | its adverse Q_eng, loads held | lean $/kWe |", "|---|---|---|---|---|---|---|"]
    for M in M_SWEEP:
        b = dataclasses.replace(rs.plant.BLANKETS["design"], name=f"design at M {M:.2f}", M_hot=M)
        nm = f"_m{M:.2f}"
        rs.plant.BLANKETS[nm] = b
        try:
            _, _, both, near = evaluate(tasks, dict(BLANKET=nm), workers)
        finally:
            del rs.plant.BLANKETS[nm]
        v = both[0][1] if both else near[0][1]
        q, a, c = pair_cells(v)
        mach = len({rs.mkey(p[1][SC[0]]["key"])[:4] for p in both})
        out.append(f"| {M:.2f} | {len(both)} | {mach} | {'' if both else 'closest: '}{name(v[SC[0]]['key'])} | "
                   f"{q} | {a} | {c} |")
        print(out[-1], flush=True)
    (rs.RESULTS / "what_if_blankets.md").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("settings", "grid", "blankets"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--machines", type=int, default=14)
    o = ap.parse_args()
    if o.part == "settings":
        settings(o.workers)
    elif o.part == "blankets":
        blankets(o.workers)
    else:
        grid(o.workers, o.machines)
