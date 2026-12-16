"""Collect runs/*_summary.json into runs/table.json and print a markdown convergence table."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "runs")
K = ("Pfus_flat", "fbs_flat", "li_flat", "H98_flat", "t_flat", "V_flat", "fH_flat", "Tped_flat", "T0_flat", "Pfus_access_Hmax")
tab = {}
for c in ("H98", "floor", "H98_lockH"):
    for N in (100, 200, 400):
        s = json.load(open(os.path.join(R, f"{c}_N{N}_summary.json")))
        tab[f"{c}_N{N}"] = {k: s.get(k) for k in K}
json.dump(tab, open(os.path.join(R, "table.json"), "w"), indent=1)
print("| case | N | P_fus MW | f_bs | li3 | H98 | flat-top s | V_loop V | H-mode frac | T_ped keV | P_fus H-mode peak (50 MW aux) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for k, v in tab.items():
    c, N = k.rsplit("_N", 1)
    print(f"| {c} | {N} | {v['Pfus_flat']:.1f} | {v['fbs_flat']:.3f} | {v['li_flat']:.3f} | {v['H98_flat']:.2f} | {v['t_flat']:.0f} | "
          f"{v['V_flat']:.3f} | {v['fH_flat']:.3f} | {v['Tped_flat']:.2f} | {v['Pfus_access_Hmax']:.1f} |")
print()
for c in ("H98", "floor", "H98_lockH"):
    a, b = tab[f"{c}_N200"], tab[f"{c}_N400"]
    print(c, "200->400 %:", {k: round(100 * (b[k] - a[k]) / a[k], 2) for k in ("Pfus_flat", "fbs_flat", "li_flat")})
