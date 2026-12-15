"""Benchmarks before any scan is trusted.
B1  ARC FLiBe tokamak, Bae, Peterson & Shimwell, Nucl. Fusion 62 (2022) 066016:
    TBR 1.05367 and six-region heating 465.5 MW at 525 MW fusion (values as
    transcribed in reactor/neutronics/compare_bae.py). Geometry from
    reactor/neutronics/tokamak.py (case reactor/neutronics/cases/bae2022.json).
B2  EU DEMO HCPB, Pereslavtsev et al. (SOFT 2016, EUROfusion WPBBCP16_15579):
    3-D MCNP5/JEFF-3.2 TBR 1.37 (basic), global energy multiplication 1.35
    (2193 MW nuclear / 1628 MW neutron power at 2037 MW fusion).
    Our model: 1-D sphere of the homogenised HCPB stack, inboard 45 cm and
    outboard 82 cm breeder zones, area-weighted.
Writes results/bench.json and results/bench.csv."""
import csv
import json
import sys
from pathlib import Path

import blanket as b

PARTS = int(sys.argv[1]) if len(sys.argv) > 1 else 30000
BATCH = int(sys.argv[2]) if len(sys.argv) > 2 else 8
out = {}

# ---------------- B1 Bae ARC ----------------
import tokamak as tk
import run_case as rc
case = json.loads((b.REPO / "reactor/neutronics/cases/bae2022.json").read_text())
d = rc.design_from_case(case)
model, info = tk.build_model(d, particles=PARTS, batches=BATCH, photons=True)
model.settings.output = {"tallies": False, "summary": False}
roles = {c.name: ("bz" if c.name in ("cool_channel", "tank") else
                  "mult" if c.name == "multiplier" else
                  "fw" if c.name in ("fw", "vv_inner", "vv_outer") else "other")
         for c in model.geometry.get_all_cells().values()}
r = b.run(model, "B1_bae", roles)
S = tk.neutron_rate(d.p_fusion_mw)
mw = S * tk.MEV_J / 1e6
BAE_HEAT = {"fw": 7.96, "vv_inner": 35.59, "cool_channel": 72.39, "multiplier": 21.51,
            "vv_outer": 75.22, "tank": 252.84}
rows = []
tot = 0.0
for n, pub in BAE_HEAT.items():
    ours = r["heat_MeV_by_cell"][n] * mw
    tot += ours
    rows.append({"benchmark": "B1 Bae2022 ARC", "quantity": f"heating {n} (MW)",
                 "ours": round(ours, 2), "published": pub, "ratio": round(ours / pub, 4)})
rows.append({"benchmark": "B1 Bae2022 ARC", "quantity": "heating six regions (MW)",
             "ours": round(tot, 1), "published": 465.50, "ratio": round(tot / 465.5, 4)})
rows.append({"benchmark": "B1 Bae2022 ARC", "quantity": "M six regions",
             "ours": round(tot / (d.p_fusion_mw * b.E_N / b.E_DT), 4),
             "published": round(465.5 / (525 * b.E_N / b.E_DT), 4),
             "ratio": round(tot / 465.5, 4)})
rows.append({"benchmark": "B1 Bae2022 ARC", "quantity": "TBR",
             "ours": round(r["TBR"][0], 4), "published": 1.05367,
             "ratio": round(r["TBR"][0] / 1.05367, 4)})
out["B1"] = {"run": {k: r[k] for k in ("TBR", "M_all", "M_bb", "particles", "wall_s")},
             "heat_MW_by_cell": {k: v * mw for k, v in r["heat_MeV_by_cell"].items()}}

# ---------------- B2 Pereslavtsev HCPB 1-D ----------------
# period: 5 mm plate + 11 mm ceramic bed + 5 mm plate + 33 mm Be bed = 54 mm
f_plate = 10 / 54
steel = 0.7 * f_plate            # plates 70 vol% steel [A]
coolant = f_plate - steel


def hcpb_stack(t_bz):
    bz = b.mix(f"hcpb_peres_{t_bz}", [
        (b.eurofer(), steel),
        (b.li4sio4(60), (11 / 54) * 0.64),
        (b.beryllium(), (33 / 54) * 0.64)])
    return [("armour", b.tungsten(), 0.2, "fw"),
            ("fw", b.fw_mat(), 2.3, "fw"),
            ("bz", bz, t_bz, "bz"),
            ("bss", b.eurofer(0.4), 43.0, "back"),     # BSS: 40 vol% steel [A]
            ("vv", b.shield(), 30.0, "shield")]


w_in = 0.30   # inboard share of FW area [A; scan 0.25-0.40]
res2 = {}
for t in (45.0, 82.0):
    m, ro = b.build_sphere(hcpb_stack(t), particles=PARTS * 2, batches=BATCH)
    res2[t] = b.run(m, f"B2_hcpb_{int(t)}", ro)
out["B2"] = {str(t): {k: v[k] for k in ("TBR", "M_all", "M_bb", "T6", "T7", "n2n_Be")}
             for t, v in res2.items()}
for w in (0.25, 0.30, 0.40):
    tbr = w * res2[45.0]["TBR"][0] + (1 - w) * res2[82.0]["TBR"][0]
    mm = w * res2[45.0]["M_all"][0] + (1 - w) * res2[82.0]["M_all"][0]
    out["B2"][f"w_in={w}"] = {"TBR_1D": tbr, "M_1D": mm}
    if w == w_in:
        rows.append({"benchmark": "B2 Pereslavtsev2016 HCPB", "quantity": "M (global, 1-D vs 3-D)",
                     "ours": round(mm, 4), "published": 1.35, "ratio": round(mm / 1.35, 4)})
        rows.append({"benchmark": "B2 Pereslavtsev2016 HCPB",
                     "quantity": "TBR (1-D full coverage vs 3-D)",
                     "ours": round(tbr, 4), "published": 1.37, "ratio": round(tbr / 1.37, 4)})
out["rows"] = rows
b.save(out, "bench.json")
with open(b.TRACK / "results" / "bench.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(rows)
for row in rows:
    print(row)
