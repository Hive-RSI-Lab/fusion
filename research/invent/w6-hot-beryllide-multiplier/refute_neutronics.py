"""Refuter's OpenMC check (W6 r1): the proposer's 30 cm Be12Ti + Li4SiO4 bed with the structure an
8 MPa helium-cooled pebble-bed box needs.  Reuses the proposer's bed materials (neutronics.py) and
the r2 builders; does not edit either.  Writes refute_neutronics.json next to this file.

Engineered stack (all [invented] engineering choices, sized from HCPB practice):
  armour W 0.2 | FW EUROFER 2.0 (75 vol% steel, as r2) | inlet plenum 2 cm He |
  bed 30 cm: pebbles at 0.82 x packing, 8 vol% EUROFER stiffening/cooling plates (HCPB breeding
  zones carry ~10 vol% steel, r2 hcpb_bz default steel=0.10), 4 vol% SiC canisters, rest He |
  back pressure wall 2 cm EUROFER (75 vol%) | outlet plenum + insulation 5 cm (He) |
  FLiBe-90 tank 100 cm | back 5 cm | shield 30 cm.
Run from the repo root:
  source research/novel/r2/blanket-gain/src/env.sh
  BG_SCRATCH=$TMPDIR/w6ref-bg heavy timeout 1800 .envs/openmc/bin/python \
      research/invent/w6-hot-beryllide-multiplier/refute_neutronics.py 20000
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "novel", "r2", "blanket-gain", "src"))
import blanket as b  # noqa: E402

_spec = importlib.util.spec_from_file_location("w6be_n", os.path.join(HERE, "neutronics.py"))
nb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nb)


def bed_eng(packing, x_br, steel=0.08, sic_f=0.04, solid=0.82):
    parts = [(nb.be12ti(), solid * packing * (1 - x_br)), (nb.sic(), sic_f), (b.eurofer(), steel)]
    if x_br > 0:
        parts.append((b.li4sio4(90.0), solid * packing * x_br))
    return b.mix(f"bedeng_{packing}_{x_br}_{steel}", parts)


def he_gap():
    return b.mix("he_gap", [(b.eurofer(), 0.0001)])


def stack_eng(packing, x_br, t_bed=30.0, steel=0.08):
    return [("armour", b.tungsten(), 0.2, "fw"), ("fw", b.fw_mat(), 2.0, "fw"),
            ("plen_in", he_gap(), 2.0, "fw"),
            ("mult", bed_eng(packing, x_br, steel=steel), t_bed, "mult"),
            ("pwall", b.fw_mat(), 2.0, "back"),
            ("plen_out", he_gap(), 5.0, "back"),
            ("bz", b.flibe_bz(90), 100.0, "bz"),
            ("back", b.back_mat(), 5.0, "back"),
            ("shield", b.shield(), 30.0, "shield")]


CASES = {
    "repro_br01": lambda: nb.stack("Be12Ti", 0.64, 30.0, 90, x_br=0.01),
    "eng_br01": lambda: stack_eng(0.64, 0.01),
    "eng_br05": lambda: stack_eng(0.64, 0.05),
    "eng_br01_nosteel": lambda: stack_eng(0.64, 0.01, steel=0.0),
}

if __name__ == "__main__":
    parts = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    out = {}
    for tag, fn in CASES.items():
        b._cache.clear()
        model, roles = b.build_sphere(fn(), particles=parts, batches=5)
        r = b.run(model, "w6ref_" + tag, roles)
        out[tag] = {k: r[k] for k in ("M_bb", "M_all", "TBR", "heat_MeV_by_cell", "leakage", "cells")}
        print(tag, "M_bb %.4f M_all %.4f TBR %.3f" % (r["M_bb"][0], r["M_all"][0], r["TBR"][0]),
              {k: round(v, 3) for k, v in r["heat_MeV_by_cell"].items()}, flush=True)
    with open(os.path.join(HERE, "refute_neutronics.json"), "w") as fh:
        json.dump(out, fh, indent=1)
