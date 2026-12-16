"""Compare a bae2022 run of run_case.py with Bae et al. 2022 (Nucl. Fusion 62 066016).

Usage: python compare_bae.py RUNDIR/results.json  > table.md

Published values (OpenMC column unless stated):
  TBR 1.05367 +- 0.00014 (MCNP 1.05382, Shift 1.05334), Table 4 / text.
  Region heating, MW at 525 MW fusion, Table 5 (neutron + photon, OpenMC).
  Magnet fast fluence (E > 0.1 MeV) 6.464e17 +- 3.89e15 n/cm2 per efpy (Shift,
  20 billion histories, uniform volumetric plasma source, "magnet region" not
  defined further), giving ~4.64 efpy to 3e18 n/cm2.
  TF coil fill: 50 vol % Cu, 50 vol % SS316L at 8.48 g/cm3 (Table 2).
Coil fluence is judged on runs/bae2022_uniform (uniform source and Bae's coil
fill, as the Shift run); the ring-source run in RUNDIR is shown as a
sensitivity. Coil heating has no number in Bae; it is set beside Sorbom 2015
Table 6 (MCNP, 0.014 MW in the TF coils), whose build differs.
Tolerances (ours/published - 1) are set in neutronics.md: TBR 3 %, region
heating 10 %, total heating 5 %, coil fluence within a factor of 2.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scan import load_results  # noqa: E402  (reads coil_fast.json too)

BAE_TBR = (1.05367, 0.00014)
BAE_HEAT = {  # region -> (MW, our cell names)
    "First wall, tungsten": (7.96, ["fw"]),
    "Inner vacuum vessel": (35.59, ["vv_inner"]),
    "Cooling channel": (72.39, ["cool_channel"]),
    "Be multiplier": (21.51, ["multiplier"]),
    "Outer vacuum vessel": (75.22, ["vv_outer"]),
    "Blanket tank": (252.84, ["tank"]),
}
BAE_HEAT_TOTAL = 465.50
BAE_COIL_FLUENCE = (6.464e17, 3.89e15)
SORBOM_TF_HEAT_MW = 0.014
TOL = {"tbr": 0.03, "region": 0.10, "total": 0.05, "coil_factor": 2.0}
UNIFORM = Path(__file__).resolve().parent / "runs" / "bae2022_uniform" / "coil_fast.json"


def verdict(ok):
    return "within" if ok else "**outside**"


def main(path):
    r = load_results(Path(path).parent)
    h = r["heating_MW"]
    rows = []
    tbr, tbr_sd = r["TBR"]
    e = tbr / BAE_TBR[0] - 1
    rows.append(("TBR", f"{tbr:.4f} ± {tbr_sd:.4f}", f"{BAE_TBR[0]:.5f}", f"{e:+.1%}",
                 f"±{TOL['tbr']:.0%}", verdict(abs(e) <= TOL["tbr"])))
    tot = 0.0
    for name, (pub, cells) in BAE_HEAT.items():
        m = sum(h[c][0] for c in cells)
        s = sum(h[c][1] ** 2 for c in cells) ** 0.5
        tot += m
        e = m / pub - 1
        rows.append((f"Heating, {name} (MW)", f"{m:.2f} ± {s:.2f}", f"{pub:.2f}", f"{e:+.1%}",
                     f"±{TOL['region']:.0%}", verdict(abs(e) <= TOL["region"])))
    e = tot / BAE_HEAT_TOTAL - 1
    rows.append(("Heating, sum of the six regions (MW)", f"{tot:.1f}", f"{BAE_HEAT_TOTAL:.1f}",
                 f"{e:+.1%}", f"±{TOL['total']:.0%}", verdict(abs(e) <= TOL["total"])))
    import json
    lo, hi = 1 / TOL["coil_factor"], TOL["coil_factor"]
    band = f"×{lo:.1f} to ×{hi:.0f}"

    def coil_rows(label, c, judged):
        f, sd = c["coil_fast_fluence_per_FPY"]
        ratio = f / BAE_COIL_FLUENCE[0]
        h1, h2 = c["first_half_second_half"]
        out = [(f"Coil fast fluence, hot spot, {label} (n/cm² per FPY)",
                f"{f:.3g} ± {sd / f:.0%} (halves {h1:.2g}, {h2:.2g})",
                f"{BAE_COIL_FLUENCE[0]:.3g}", f"×{ratio:.2f}", band if judged else "",
                verdict(lo <= ratio <= hi) if judged else "sensitivity, not judged")]
        cells = c.get("cells", {})
        for cell, what in (("coil_front_inboard_rest", "front 3 cm beyond z = ±50 cm"),
                           ("coil_inboard", "rest of the inboard leg")):
            if cell in cells:
                x = cells[cell][0]
                out.append((f"  … {what}, {label}", f"{x:.3g}", "", f"×{x / BAE_COIL_FLUENCE[0]:.2f} of Bae's value", "", ""))
        out.append((f"Coil life to 3e18 n/cm², {label} (FPY)",
                    f"{c['coil_life_FPY_to_limit']:.1f}", "4.64", "", "", ""))
        return out

    if UNIFORM.exists():
        rows += coil_rows("uniform source, Bae coil fill", json.loads(UNIFORM.read_text()), True)
    else:
        rows.append(("Coil fast fluence, uniform source", "not run", f"{BAE_COIL_FLUENCE[0]:.3g}",
                     "", band, "no run, not judged"))
    ring = Path(path).parent / "coil_fast.json"
    if ring.exists():
        rows += coil_rows("ring source, winding-pack fill", json.loads(ring.read_text()), False)
    hin, hout = r["coil_heating_inboard_MW"], r["coil_heating_outboard_MW_scaled"]
    tot = hin[0] + hout[0]
    rows.append(("TF coil nuclear heating, inboard + 35 % of outboard (kW)",
                 f"{1e3 * tot:.1f} ± {1e3 * (hin[1] ** 2 + hout[1] ** 2) ** 0.5:.1f}",
                 f"{1e3 * SORBOM_TF_HEAT_MW:.0f} (Sorbom 2015)", f"×{tot / SORBOM_TF_HEAT_MW:.2f}",
                 "", "different build, not judged"))
    print("| Quantity | This model | Bae 2022 | Ours/Bae | Tolerance | Verdict |")
    print("|---|---|---|---|---|---|")
    for row in rows:
        print("| " + " | ".join(row) + " |")
    print()
    print(f"Histories: {r['particles_total']:.3g} analog, "
          f"{r.get('coil_histories') or 0:.3g} fast-neutron coil run (ring); "
          f"wall time of the last invocation {r.get('wall_s', 0) / 60:.0f} min (finished stages are reused).")
    other = {k: v[0] for k, v in h.items() if not any(k in c for _, c in BAE_HEAT.values())}
    print("Heating outside Bae's six regions (MW): "
          + ", ".join(f"{k} {v:.2f}" for k, v in sorted(other.items(), key=lambda x: -x[1]) if v > 0.005))


if __name__ == "__main__":
    main(sys.argv[1])
