"""Garage check (D-D only): can a 2.45 MeV D-D neutron test the multiplier?
Reads (n,2n) cross sections from the ENDF/B-VIII.0 library at 2.45 and
14.06 MeV and the threshold. Writes results/dd_xs.json."""
import json
import os

import openmc.data

import blanket as b

lib = openmc.data.DataLibrary.from_xml(os.environ["OPENMC_CROSS_SECTIONS"])
out = {}
for nuc in ("Be9", "Pb208", "Pb206", "Pb207"):
    path = [l for l in lib.libraries if nuc in l["materials"]][0]["path"]
    d = openmc.data.IncidentNeutron.from_hdf5(path)
    xs = d.reactions[16].xs["294K"]
    out[nuc] = {"n2n_b_2.45MeV": round(float(xs(2.45e6)), 4),
                "n2n_b_14.06MeV": round(float(xs(14.06e6)), 4),
                "threshold_MeV": round(float(xs.x[0]) / 1e6, 3)}
    print(nuc, out[nuc])
b.save(out, "dd_xs.json")
