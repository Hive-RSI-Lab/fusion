"""Energy multiplication split by region, for the plant model.

  python region_split.py [CASE ...]     (names under runs/scan/; default: design cases)

M is nuclear heating (neutrons + photons, coupled run) per source neutron
divided by 14.06 MeV, so the regions add up to the case's M. Groups:

  first wall   W armour
  vessel       inner + outer Inconel vacuum vessel and the tank wall
  blanket      FLiBe channel, Be multiplier and FLiBe tank
  shield       TF shield
  coils        TF coils (inboard leg + 35 % of the outboard shell, as in
               run_case.py); this heat is removed at cryogenic temperature

Heat a 0.40 cycle can use: the blanket column alone, or
  blanket + FW + VV   which adds the first wall and vessel, which ARC cools with the
                      FLiBe channel, so they run at blanket temperature.
Shield and coil heat count in neither.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GROUPS = {
    "first wall": ("fw",),
    "vessel": ("vv_inner", "vv_outer", "tank_wall"),
    "blanket": ("cool_channel", "multiplier", "tank"),
    "shield": ("shield",),
}
DEFAULT = ["base", "design_be3_wcb4c", "design_be3_wcb4c_60", "be20_wcb4c", "be20out_wcb4c"]


def split(res):
    pn = res["neutron_power_MW"]
    h = {k: v[0] for k, v in res["heating_MW"].items()}
    out = {g: sum(h.get(c, 0.0) for c in cells) / pn for g, cells in GROUPS.items()}
    coil_mw = res["coil_heating_inboard_MW"][0] + res["coil_heating_outboard_MW_scaled"][0]
    out["coils"] = coil_mw / pn
    out["M"] = res["energy_multiplication"][0]
    out["M_err"] = res["energy_multiplication"][1]
    out["blanket + FW + VV"] = out["blanket"] + out["first wall"] + out["vessel"]
    out["TBR"] = res["TBR"][0]
    out["coil_kW"] = 1e3 * coil_mw
    return out


def main(names):
    cols = ["first wall", "vessel", "blanket", "shield", "coils", "M",
            "blanket + FW + VV"]
    print("| Case | TBR | " + " | ".join(f"M, {c}" if c not in ("M",) else "M total" for c in cols)
          + " |")
    print("|---" * (len(cols) + 2) + "|")
    for n in names:
        p = os.path.join(HERE, "runs", "scan", n, "results.json")
        if not os.path.exists(p):
            print(f"| {n} | not run |" + " |" * len(cols))
            continue
        s = split(json.load(open(p)))
        cells = []
        for c in cols:
            if c == "coils":
                cells.append(f"{s[c]:.1e} ({s['coil_kW']:.2g} kW)")
            elif c == "M":
                cells.append(f"{s[c]:.3f} ± {s['M_err']:.3f}")
            else:
                cells.append(f"{s[c]:.3f}")
        print(f"| {n} | {s['TBR']:.3f} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main(sys.argv[1:] or DEFAULT)
