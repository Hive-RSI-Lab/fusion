"""OpenMC sphere (slab-equivalent) runs for a hot, helium-cooled Be12Ti multiplier zone in
front of an ARC FLiBe tank.  Reuses the r2 blanket-gain builders
(research/novel/r2/blanket-gain/src/blanket.py); only the beryllide bed material is new.
Writes neutronics.json next to this file.
Run from repo root (OpenMC env):
  source research/novel/r2/blanket-gain/src/env.sh
  heavy timeout 1800 .envs/openmc/bin/python research/invent/w6-hot-beryllide-multiplier/neutronics.py
Optional: argv[1] particles per batch, argv[2] comma-separated case tags (merged into the json).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "novel", "r2", "blanket-gain", "src"))
import openmc  # noqa: E402
import blanket as b  # noqa: E402


def be12ti():
    """Be12Ti, theoretical density 2.26 g/cc (Kawamura et al. 2003, Fusion Eng. Des. 69, 263)
    [measured]."""
    m = openmc.Material(name="Be12Ti")
    m.add_element("Be", 12.0, "ao")
    m.add_element("Ti", 1.0, "ao")
    m.set_density("g/cm3", 2.26)
    return m


def sic():
    """SiC/SiC canister, 2.7 g/cc effective (CVI composite) [measured]."""
    m = openmc.Material(name="SiC")
    m.add_element("Si", 1.0)
    m.add_element("C", 1.0)
    m.set_density("g/cm3", 2.7)
    return m


def bed(kind, packing, x_br=0.0):
    """Pebble/block bed: solids at `packing` of 0.90 of the zone, 8 vol% SiC canister and
    channel walls, rest helium.  x_br = fraction of the pebbles that are Li4SiO4 (Li-6 90 %)
    breeder pebbles mixed into the multiplier (HCPB-style mixed bed) to out-compete Ti capture."""
    mm = be12ti() if kind == "Be12Ti" else b.beryllium(1.0)
    parts = [(mm, 0.90 * packing * (1 - x_br)), (sic(), 0.08)]
    if x_br > 0:
        parts.append((b.li4sio4(90.0), 0.90 * packing * x_br))
    return b.mix(f"bed_{kind}_{packing}_{x_br}", parts)


def stack(kind, packing, t_mult, li6, t_bz=100.0, x_br=0.0):
    s = [("armour", b.tungsten(), 0.2, "fw"), ("fw", b.fw_mat(), 2.0, "fw")]
    if t_mult > 0:
        s.append(("mult", bed(kind, packing, x_br), t_mult, "mult"))
    s += [("bz", b.flibe_bz(li6), t_bz, "bz"),
          ("back", b.back_mat(), 5.0, "back"),
          ("shield", b.shield(), 30.0, "shield")]
    return s


# tag, multiplier, packing, bed thickness [cm], Li-6 % in FLiBe, breeder-pebble fraction in bed
CASES = [
    ("Be12Ti_p64_10_li90", "Be12Ti", 0.64, 10.0, 90, 0.0),
    ("Be12Ti_p64_15_li90", "Be12Ti", 0.64, 15.0, 90, 0.0),
    ("Be12Ti_p64_20_li90", "Be12Ti", 0.64, 20.0, 90, 0.0),
    ("Be12Ti_p64_30_li90", "Be12Ti", 0.64, 30.0, 90, 0.0),
    ("Be12Ti_p64_30_li90_br005", "Be12Ti", 0.64, 30.0, 90, 0.005),
    ("Be12Ti_p64_30_li90_br01", "Be12Ti", 0.64, 30.0, 90, 0.01),
    ("Be12Ti_p64_30_li90_br02", "Be12Ti", 0.64, 30.0, 90, 0.02),
    ("Be12Ti_p64_30_li90_br05", "Be12Ti", 0.64, 30.0, 90, 0.05),
    ("Be12Ti_p64_30_li90_br10", "Be12Ti", 0.64, 30.0, 90, 0.10),
    ("Be12Ti_p64_30_li90_br20", "Be12Ti", 0.64, 30.0, 90, 0.20),
    ("Be12Ti_p64_40_li90_br01", "Be12Ti", 0.64, 40.0, 90, 0.01),
    ("Be12Ti_p64_40_li90_br02", "Be12Ti", 0.64, 40.0, 90, 0.02),
    ("Be12Ti_p64_40_li90_br10", "Be12Ti", 0.64, 40.0, 90, 0.10),
    ("Be12Ti_p85_30_li90_br01", "Be12Ti", 0.85, 30.0, 90, 0.01),
    ("Be12Ti_p64_20_li90_br10", "Be12Ti", 0.64, 20.0, 90, 0.10),
    ("Be_p64_30_li90", "Be", 0.64, 30.0, 90, 0.0),
]

if __name__ == "__main__":
    parts = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else None   # optional case subset
    path = os.path.join(HERE, "neutronics.json")
    out = json.load(open(path)) if (only and os.path.exists(path)) else {}
    for tag, kind, pk, tm, li6, xbr in CASES:
        if only and tag not in only:
            continue
        b._cache.clear()
        model, roles = b.build_sphere(stack(kind, pk, tm, li6, x_br=xbr), particles=parts, batches=5)
        r = b.run(model, "w6be_" + tag, roles)
        out[tag] = {k: r[k] for k in ("M_bb", "M_all", "TBR", "heat_MeV_by_cell", "leakage", "cells")}
        print(tag, "M_bb %.4f M_all %.4f TBR %.3f" % (r["M_bb"][0], r["M_all"][0], r["TBR"][0]),
              {k: round(v, 3) for k, v in r["heat_MeV_by_cell"].items()}, flush=True)
    with open(path, "w") as fh:
        json.dump(out, fh, indent=1)
