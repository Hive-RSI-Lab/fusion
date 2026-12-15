"""SIDE STUDY (not a pure-fusion result): subcritical fission-fusion hybrid
blanket on the SFS-pinch cylinder (4 m column, 25 cm bore, electrode ends).
Stack: W 0.2 / FW 2 / fission zone 15 cm [50 vol% DU or Th metal + 40% PbLi
(90% Li-6) + 10% EUROFER] / PbLi-90 breeding zone 50 cm / back 5 / shield 30.
The fissile atom fraction eps of heavy metal (Pu-239 in DU, U-233 in Th) stands
in for in-blanket breeding over life.
Step 1 eigenvalue k_eff(eps) (photons off). Step 2 fixed-source (14.06 MeV
line source) at eps = 0 and at the eps where k_eff = 0.90 and 0.95.
M is reported three ways (see README): coupled n+photon heating, the same plus
the delayed-fission-gamma energy that coupled 'heating' omits (EGD from the
ENDF/B-VIII.0 MT458 data in the library), and neutron-only 'heating-local'.
Writes results/hybrid_keff.csv, results/hybrid_fixed.csv, results/hybrid.json.
Usage: hybrid.py KPARTS KBATCH FPARTS FBATCH"""
import csv
import os
import sys
import xml.etree.ElementTree as ET

import numpy as np
import openmc
import openmc.data

import blanket as b

KP = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
KB = int(sys.argv[2]) if len(sys.argv) > 2 else 40
FP = int(sys.argv[3]) if len(sys.argv) > 3 else 10000
FB = int(sys.argv[4]) if len(sys.argv) > 4 else 5
EPS = {"DU": [0.0, 0.03, 0.06, 0.09, 0.12, 0.15],
       "Th": [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]}
GEOM = dict(r_in=25.0, half_len=200.0, ends="electrode")
FUEL = {
    # metal densities [A]: DU 19.05 g/cc (range 18.9-19.1), Th 11.7 (11.5-11.7)
    "DU": dict(fert=[("U238", 0.998), ("U235", 0.002)], fis="Pu239", rho=19.05),
    "Th": dict(fert=[("Th232", 1.0)], fis="U233", rho=11.7),
}


def fuel_mat(kind, eps):
    f = FUEL[kind]
    m = openmc.Material(name=f"{kind}_{eps:.3f}")
    for n, w in f["fert"]:
        m.add_nuclide(n, (1 - eps) * w, "ao")
    if eps > 0:
        m.add_nuclide(f["fis"], eps, "ao")
    m.set_density("g/cm3", f["rho"])
    return m


def stack(kind, eps):
    fz = openmc.Material.mix_materials(
        [fuel_mat(kind, eps), b.pbli(90), b.eurofer()], [0.5, 0.4, 0.1], "vo",
        name=f"fz_{kind}_{eps:.3f}")
    return [("armour", b.tungsten(), 0.2, "fw"), ("fw", b.fw_mat(), 2.0, "fw"),
            ("fission", fz, 15.0, "fission"), ("bz", b.pbli_bz(90), 50.0, "bz"),
            ("back", b.back_mat(), 5.0, "back"), ("shield", b.shield(), 30.0, "shield")]


def end_stack():
    return [("electrode", b.copper_rod(), 10.0, "end"), ("end_shield", b.shield(), 30.0, "shield")]


_egd = {}


def egd(nuc, e_ev=1.0e6):
    """Delayed-photon fission energy (MeV) from the library HDF5 (MT458)."""
    if nuc not in _egd:
        xs = os.environ["OPENMC_CROSS_SECTIONS"]
        root = ET.parse(xs).getroot()
        path = None
        for lib in root.findall("library"):
            if lib.get("materials") == nuc:
                path = os.path.join(os.path.dirname(xs), lib.get("path"))
        d = openmc.data.IncidentNeutron.from_hdf5(path)
        fe = d.fission_energy
        _egd[nuc] = float(fe.delayed_photons(e_ev)) * 1e-6 if fe is not None else 0.0
    return _egd[nuc]


def run_k(kind, eps):
    m, roles = b.build_cyl(stack(kind, eps), end_stack=end_stack(), particles=KP,
                           batches=KB, photons=False, mode="eigenvalue", **GEOM)
    m.tallies = openmc.Tallies()
    wd = b.SCRATCH / "runs" / f"hyk_{kind}_{eps:.3f}"
    wd.mkdir(parents=True, exist_ok=True)
    sp = m.run(cwd=str(wd), threads=b.THREADS, output=False)
    with openmc.StatePoint(str(sp)) as s:
        k = s.keff
    return float(k.nominal_value), float(k.std_dev)


def run_fixed(kind, eps, parts):
    m, roles = b.build_cyl(stack(kind, eps), end_stack=end_stack(), particles=parts,
                           batches=FB, photons=True, **GEOM)
    r = b.run(m, f"hyf_{kind}_{eps:.4f}", roles, fission=True)
    nuc = r["nuclide"]
    fis = {n: d.get("fission", 0.0) for n, d in nuc.items() if d.get("fission", 0.0) > 0}
    corr = sum(f * egd(n) for n, f in fis.items())
    hl = sum(r.get("heating_local_n", {}).values())
    fert = "U238" if kind == "DU" else "Th232"
    return {
        "fuel": kind, "eps_fissile": round(eps, 4),
        "TBR": round(r["TBR"][0], 4), "TBR_sd": round(r["TBR"][1], 4),
        "M_coupled": round(r["M_all"][0], 4), "M_sd": round(r["M_all"][1], 4),
        "M_coupled_plus_EGD": round(r["M_all"][0] + corr / b.E_N, 4),
        "M_heating_local_n": round(hl / b.E_N, 4),
        "M_bb_plus_EGD": round(r["M_bb"][0] + corr / b.E_N, 4),
        "fissions_per_n": round(r["fission_rate"], 4),
        "fission_Qrec_MeV_per_n": round(r["fission_Q_rec_MeV"], 2),
        "EGD_corr_MeV_per_n": round(corr, 3),
        "fissile_bred_per_n": round(nuc.get(fert, {}).get("(n,gamma)", 0.0), 4),
        "wall_s": round(r["wall_s"], 1)}, r


if __name__ == "__main__":
    krows, frows, full = [], [], {"EGD_MeV": {}}
    for kind in FUEL:
        ks = []
        for e in EPS[kind]:
            k, sd = run_k(kind, e)
            ks.append(k)
            krows.append({"fuel": kind, "eps_fissile": e, "keff": round(k, 5), "sd": round(sd, 5)})
            print(krows[-1], flush=True)
        targets = [0.0]
        for kt in (0.90, 0.95):
            if ks[-1] >= kt:
                targets.append(float(np.interp(kt, ks, EPS[kind])))  # k rises with eps
        for e in targets:
            kk = float(np.interp(e, EPS[kind], ks))
            parts = int(FP * max(0.15, (1 - kk) / (1 - ks[0])))  # cost ~ 1/(1-k)
            row, r = run_fixed(kind, e, max(parts, 1000))
            row["keff_interp"] = round(kk, 4)
            frows.append(row)
            full[f"{kind}_{e:.4f}"] = {k2: v for k2, v in r.items() if k2 != "cells"}
            print(row, flush=True)
    full["EGD_MeV"] = dict(_egd)
    for name, rows in (("hybrid_keff.csv", krows), ("hybrid_fixed.csv", frows)):
        with open(b.TRACK / "results" / name, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[-1]))
            w.writeheader()
            w.writerows(rows)
    b.save(full, "hybrid.json")
