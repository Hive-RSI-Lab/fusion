"""OpenMC sphere (slab-equivalent) runs for the lithium heat-pipe outboard blanket.

Reuses the r2 blanket-gain builders (research/novel/r2/blanket-gain/src/blanket.py); only the
heat-pipe zone material is new.  Writes neutronics.json next to this file.
Run from repo root (OpenMC env):
  source research/novel/r2/blanket-gain/src/env.sh
  heavy timeout 1800 .envs/openmc/bin/python research/invent/w6-field-aligned-heatpipe/neutronics.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "novel", "r2", "blanket-gain", "src"))
import openmc  # noqa: E402
import blanket as b  # noqa: E402


def li_hot(li6, rho=0.43):
    """Liquid Li at ~1400 K: 0.43 g/cc [extrapolated from Davison 1968, NASA TN D-4650]."""
    m = openmc.Material(name=f"Li_hot_{li6}")
    m.add_element("Li", 1.0, "ao", enrichment=li6, enrichment_target="Li6", enrichment_type="ao")
    m.set_density("g/cm3", rho)
    return m


def tzm():
    """TZM molybdenum alloy, 10.22 g/cc; Ti 0.5, Zr 0.08 wt% (vendor spec) [measured]."""
    m = openmc.Material(name="TZM")
    m.add_element("Mo", 99.42, "wo")
    m.add_element("Ti", 0.5, "wo")
    m.add_element("Zr", 0.08, "wo")
    m.set_density("g/cm3", 10.22)
    return m


def hp_zone(li6, f_li, f_st):
    """Heat-pipe zone: wicked TZM plates + liquid Li films/pools, rest Li vapour (~void)."""
    return b.mix(f"hp_{li6}_{f_li}_{f_st}", [(li_hot(li6), f_li), (tzm(), f_st)])


def hp_stack(li6, t, f_li, f_st=0.08, t_shield=30.0):
    return [("armour", b.tungsten(), 0.2, "fw"),
            ("fw", tzm(), 0.4, "fw"),              # evaporator face, 4 mm TZM
            ("bz", hp_zone(li6, f_li, f_st), t, "bz"),
            ("back", b.back_mat(), 5.0, "back"),
            ("shield", b.shield(), t_shield, "shield")]


CASES = [
    ("li90_hp100_f30", 90, 100.0, 0.30),
    ("li90_hp100_f50", 90, 100.0, 0.50),
    ("li90_hp130_f50", 90, 130.0, 0.50),
    ("li7.5_hp100_f50", 7.5, 100.0, 0.50),
    ("li90_hp100_f70", 90, 100.0, 0.70),
]

if __name__ == "__main__":
    parts = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    out = {}
    for tag, li6, t, f in CASES:
        b._cache.clear()
        model, roles = b.build_sphere(hp_stack(li6, t, f), particles=parts, batches=5)
        r = b.run(model, "w6hp_" + tag, roles)
        out[tag] = {k: r[k] for k in ("M_bb", "M_all", "TBR", "heat_MeV_by_cell", "leakage")}
        print(tag, "M_bb %.4f M_all %.4f TBR %.3f" % (r["M_bb"][0], r["M_all"][0], r["TBR"][0]),
              {k: round(v, 3) for k, v in r["heat_MeV_by_cell"].items()}, flush=True)
    with open(os.path.join(HERE, "neutronics.json"), "w") as fh:
        json.dump(out, fh, indent=1)
