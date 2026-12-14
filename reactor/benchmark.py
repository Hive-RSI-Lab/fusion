"""R1 benchmark: our cfspopcon setup against published operating points.

For each machine we ask cfspopcon for three points on the (<n_e>, <T_e>) grid:
  best_Q   - maximize Q under the case's own limits (aux power, Greenwald, H-mode access, P_fus cap);
  matched  - maximize Q with P_fusion held within +-5% of the published value.
The matched point is the fair comparison: published Q is often set by other limits (steady-state current
drive in ARC), so a higher best_Q does not by itself mean disagreement.
  pinned   - values interpolated to the published <n_e>, <T_e>: the like-for-like test of the 0-D model.

Usage:  python reactor/benchmark.py [--json reactor/results/benchmark.json]
Writes a markdown table to stdout. Published values are in PUBLISHED with their sources.
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plant import Plant  # noqa: E402
from run_popcon import run  # noqa: E402

CASES = Path(__file__).resolve().parent / "cases"

# Published operating points, from reactor/benchmarks.md (each value cited there by table).
# n: volume-average electron density in 1e19 m^-3; T: volume-average electron temperature in keV;
# P_heat: launched/absorbed external heating plus ohmic, MW; tau_E in s.
PUBLISHED = {
    "SPARC_PRD": dict(src="SPARC V2 PRD, Creely et al. 2020, doi:10.1017/S0022377820001257, T1-T2",
                      P_fus=140.0, Q=11.0, P_heat=12.8, n=31.0, T=7.3, tau_E=0.77, H98=1.0),
    "ARC_V3A": dict(src="ARC V3A, Hillesheim et al. 2026, doi:10.1017/S0022377826101706, T2-T4",
                    P_fus=1133.0, Q=51.0, P_heat=22.3, n=24.4, T=11.4, tau_E=0.93, H98=0.9),
    "ITER_Q10": dict(src="ITER 500 MW inductive, ITER Technical Basis 2002 (IAEA EDA No. 24), T4.3.1-1",
                     P_fus=500.0, Q=10.0, P_heat=51.0, n=11.3, T=8.9, tau_E=3.4, H98=1.0),
    "ARC": dict(src="ARC V0, Sorbom et al. 2015, arXiv:1409.3540, T1 (secondary: H98 1.8, RF set by current drive)",
                P_fus=525.0, Q=13.6, P_heat=38.6, n=13.0, T=14.0, tau_E=0.64, H98=1.8),
}


def case_points(case: str) -> dict:
    """best_Q: the case's own point. matched: max Q with P_fus within 5% of published.
    pinned: interpolated to the published <n_e>, <T_e> (no limits), the like-for-like check of the 0-D physics."""
    d = yaml.safe_load((CASES / case / "input.yaml").read_text())
    pts = d["points"]
    (name, base), = pts.items()
    pub = PUBLISHED[case]
    matched = json.loads(json.dumps(base))
    matched["where"]["P_fusion"] = dict(min=0.95 * pub["P_fus"], max=1.05 * pub["P_fus"], units="MW")
    pinned = {"interp_to": {"average_electron_density": {"value": pub["n"], "units": "n19"},
                            "average_electron_temp": {"value": pub["T"], "units": "keV"}}}
    return {"best_Q": base, "matched": matched, "pinned": pinned}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path)
    ap.add_argument("cases", nargs="*", default=list(PUBLISHED))
    a = ap.parse_args()
    if a.json:
        a.json = a.json.resolve()
    out = {}
    for c in a.cases:
        res = run(CASES / c, {"points": case_points(c)})
        for k, row in res.items():
            if row.get("P_fusion"):
                bal = Plant(P_fus=row["P_fusion"], P_aux=row["P_auxiliary_launched"]).balance()
                row["Q_eng"] = round(bal["Q_eng"], 3)
                row["P_net"] = round(bal["P_net"], 1)
        out[c] = res
        print(c, json.dumps(res), flush=True)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1))
    print("\n| Case | Point | P_fus MW | Q | P_aux MW | <n_e> 1e19 | <T_e> keV | f_GW | tauE s | Q_eng | Published |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for c, res in out.items():
        p = PUBLISHED[c]
        pubtxt = f"P_fus {p['P_fus']:g}, Q {p['Q']:g}, P_heat {p['P_heat']:g}, n {p['n']:g}, T {p['T']:g}, tauE {p['tau_E']:g}"
        for k, r in res.items():
            print(f"| {c} | {k} | {r.get('P_fusion')} | {r.get('Q')} | {r.get('P_auxiliary_launched')} | "
                  f"{r.get('average_electron_density')} | {r.get('average_electron_temp')} | "
                  f"{r.get('greenwald_fraction')} | {r.get('energy_confinement_time')} | {r.get('Q_eng')} | {pubtxt} |")


if __name__ == "__main__":
    main()
