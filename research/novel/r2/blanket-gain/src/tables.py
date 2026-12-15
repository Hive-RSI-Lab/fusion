"""Markdown tables from results/*.csv for the README (writes results/tables.md).
Pure formatting: no new numbers."""
import csv
import sys

import blanket as b

RES = b.TRACK / "results"


def fmt(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return str(v)
    if x != x:
        return "n/a"
    if abs(x) >= 100:
        return f"{x:.1f}"
    if abs(x) >= 0.01 or x == 0:
        return f"{x:.3f}"
    return f"{x:.2e}"


def table(name, cols, filt=None):
    p = RES / name
    if not p.exists():
        return f"(missing {name})\n"
    rows = list(csv.DictReader(open(p)))
    if filt:
        rows = [r for r in rows if filt(r)]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(fmt(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    parts = []
    parts.append("## sphere_scan\n" + table("sphere_scan.csv", ["case", "TBR", "TBR_sd", "M_bb", "M_all", "M_sd", "n2n_Be", "n2n_Pb", "leakage"]))
    parts.append("## pareto\n" + table("pareto.csv", ["family", "constraint", "case", "M_bb", "M_all", "TBR_1D", "TBR_3D_est"]))
    parts.append("## geom_scan\n" + table("geom_scan.csv", ["geometry", "stack", "TBR", "TBR_sd", "M_bb", "M_all", "M_sd", "heat_rod_end_MeV", "heat_shield_MeV", "leakage"]))
    parts.append("## m_by_geometry\n" + table("m_by_geometry.csv", None or list(next(csv.reader(open(RES / "m_by_geometry.csv")))) if (RES / "m_by_geometry.csv").exists() else ["geometry"]))
    parts.append("## plant_check\n" + table("plant_check.csv", list(next(csv.reader(open(RES / "plant_check.csv")))) if (RES / "plant_check.csv").exists() else ["concept"]))
    parts.append("## plant\n" + table("plant.csv", ["concept", "case", "stack", "M", "gain_var", "gain_central", "Q_eng_at_central", "gain_req_for_Qeng1", "gain_req_change_vs_r1_pct"]))
    parts.append("## hybrid_keff\n" + table("hybrid_keff.csv", list(next(csv.reader(open(RES / "hybrid_keff.csv")))) if (RES / "hybrid_keff.csv").exists() else ["fuel"]))
    parts.append("## hybrid_fixed\n" + table("hybrid_fixed.csv", list(next(csv.reader(open(RES / "hybrid_fixed.csv")))) if (RES / "hybrid_fixed.csv").exists() else ["fuel"]))
    txt = "\n".join(parts)
    (RES / "tables.md").write_text(txt)
    if "-q" not in sys.argv:
        print(txt)
