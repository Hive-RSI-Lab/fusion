"""Best M per breeder family subject to a TBR floor, from the sphere scan.
The 1-D TBR is converted to a 3-D estimate with the factor measured in
benchmark B2 (Pereslavtsev 2016 3-D TBR / our 1-D TBR of the same stack).
Writes results/pareto.csv."""
import csv
import json

import blanket as b

RES = b.TRACK / "results"
bench = json.loads((RES / "bench.json").read_text())
f3d = 1.37 / bench["B2"]["w_in=0.3"]["TBR_1D"]
rows = list(csv.DictReader(open(RES / "sphere_scan.csv")))
out = []
for fam in ("flibe", "pbli", "hcpb", "li"):
    rs = [r for r in rows if r["kind"] == fam]
    for floor_lab, key, floor in (("TBR_1D>=1.15", "TBR", 1.15),
                                  ("TBR_1D>=1.05", "TBR", 1.05),
                                  ("TBR_3Dest>=1.05", "TBR3", 1.05)):
        ok = [r for r in rs if float(r["TBR"]) * (f3d if key == "TBR3" else 1) >= floor]
        if not ok:
            out.append({"family": fam, "constraint": floor_lab, "case": "none"})
            continue
        best = max(ok, key=lambda r: float(r["M_bb"]))
        out.append({"family": fam, "constraint": floor_lab, "case": best["case"],
                    "M_bb": best["M_bb"], "M_all": best["M_all"], "TBR_1D": best["TBR"],
                    "TBR_3D_est": round(float(best["TBR"]) * f3d, 3)})
    hi = max(rs, key=lambda r: float(r["M_bb"]))
    out.append({"family": fam, "constraint": "none (max M)", "case": hi["case"],
                "M_bb": hi["M_bb"], "M_all": hi["M_all"], "TBR_1D": hi["TBR"],
                "TBR_3D_est": round(float(hi["TBR"]) * f3d, 3)})
keys = ["family", "constraint", "case", "M_bb", "M_all", "TBR_1D", "TBR_3D_est"]
with open(RES / "pareto.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=keys)
    w.writeheader()
    w.writerows(out)
print("f_3D =", round(f3d, 4))
for r in out:
    print(r)
