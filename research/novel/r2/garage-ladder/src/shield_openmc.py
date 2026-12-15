"""OpenMC: dose per source neutron at the 3 m operator line behind a spherical HDPE shell. [N]

Point isotropic 2.45 MeV D-D source at the origin, HDPE (C2H4, 0.95 g/cm3, S(a,b) c_H_in_CH2) shell from
r = 15 cm to 15 + t cm, void elsewhere (no room return: a floor/wall albedo adds roughly 10-30 %, see README).
Tallies: neutron and photon flux in a thin shell 295-305 cm weighted with ICRP-116 AP effective-dose
coefficients (openmc.data.dose_coefficients). Coupled n-gamma so H(n,g) 2.2 MeV capture gammas count.
Benchmark: t = 0 against the analytic 1/(4 pi r^2) fluence times the same coefficient and against h*(10) = 416 pSv cm^2.
Run: python shield_openmc.py <workdir> <results_json> [particles] [threads]
"""
import json
import os
import sys
import warnings

warnings.filterwarnings("ignore", message="Another .* instance already exists")

import numpy as np
import openmc
import openmc.data

R_IN = 15.0
R_TALLY = (295.0, 305.0)


def build_and_run(t_cm, workdir, particles, threads):
    os.makedirs(workdir, exist_ok=True)
    openmc.reset_auto_ids()
    hdpe = openmc.Material(name="HDPE")
    hdpe.add_element("C", 1.0)
    hdpe.add_element("H", 2.0)
    hdpe.set_density("g/cm3", 0.95)
    hdpe.add_s_alpha_beta("c_H_in_CH2")
    mats = openmc.Materials([hdpe])

    s_in = openmc.Sphere(r=R_IN)
    s_out = openmc.Sphere(r=R_IN + max(t_cm, 1e-3))
    s_t1 = openmc.Sphere(r=R_TALLY[0])
    s_t2 = openmc.Sphere(r=R_TALLY[1])
    s_end = openmc.Sphere(r=R_TALLY[1] + 5.0, boundary_type="vacuum")
    cells = [openmc.Cell(region=-s_in)]
    shell = openmc.Cell(region=+s_in & -s_out, fill=hdpe if t_cm > 0 else None)
    cells.append(shell)
    cells.append(openmc.Cell(region=+s_out & -s_t1))
    tcell = openmc.Cell(region=+s_t1 & -s_t2)
    cells.append(tcell)
    cells.append(openmc.Cell(region=+s_t2 & -s_end))
    geom = openmc.Geometry(openmc.Universe(cells=cells))

    st = openmc.Settings()
    st.run_mode = "fixed source"
    st.particles = particles
    st.batches = 10
    st.photon_transport = True
    src = openmc.IndependentSource()
    src.space = openmc.stats.Point((0, 0, 0))
    src.angle = openmc.stats.Isotropic()
    src.energy = openmc.stats.Discrete([2.45e6], [1.0])
    src.particle = "neutron"
    st.source = src
    st.seed = 12345

    tallies = openmc.Tallies()
    for part in ("neutron", "photon"):
        e, c = openmc.data.dose_coefficients(part, "AP")      # pSv cm2
        tl = openmc.Tally(name=f"dose_{part}")
        tl.filters = [openmc.CellFilter([tcell]), openmc.ParticleFilter([part]),
                      openmc.EnergyFunctionFilter(e, c, interpolation="cubic")]
        tl.scores = ["flux"]
        tallies.append(tl)
        tf = openmc.Tally(name=f"flux_{part}")
        tf.filters = [openmc.CellFilter([tcell]), openmc.ParticleFilter([part])]
        tf.scores = ["flux"]
        tallies.append(tf)
    model = openmc.Model(geometry=geom, materials=mats, settings=st, tallies=tallies)
    sp = model.run(cwd=workdir, threads=threads, output=False)
    vol = 4.0 / 3.0 * np.pi * (R_TALLY[1] ** 3 - R_TALLY[0] ** 3)
    res = {"t_cm": t_cm}
    with openmc.StatePoint(sp) as s:
        for part in ("neutron", "photon"):
            d = s.get_tally(name=f"dose_{part}")
            f = s.get_tally(name=f"flux_{part}")
            res[f"dose_pSv_per_n_{part}"] = float(d.mean.ravel()[0] / vol)
            res[f"dose_relerr_{part}"] = float(d.std_dev.ravel()[0] / max(d.mean.ravel()[0], 1e-300))
            res[f"fluence_per_cm2_{part}"] = float(f.mean.ravel()[0] / vol)
    return res


def main():
    workdir, out_json = sys.argv[1], sys.argv[2]
    particles = int(sys.argv[3]) if len(sys.argv) > 3 else 100000
    threads = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    rows = []
    for t in (0.0, 5.0, 10.0, 20.0, 30.0):
        r = build_and_run(t, os.path.join(workdir, f"t{int(t)}"), particles, threads)
        r["dose_pSv_per_n_total"] = r["dose_pSv_per_n_neutron"] + r["dose_pSv_per_n_photon"]
        rows.append(r)
    r_mid = 300.0
    e, c = openmc.data.dose_coefficients("neutron", "AP")
    h_ap = float(np.interp(2.45e6, e, c))
    analytic_fluence = 1.0 / (4 * np.pi * r_mid ** 2)
    bench = {"r_cm": r_mid, "analytic_fluence_per_cm2": analytic_fluence,
             "openmc_fluence_per_cm2_t0": rows[0]["fluence_per_cm2_neutron"],
             "ratio_openmc_over_analytic": rows[0]["fluence_per_cm2_neutron"] / analytic_fluence,
             "icrp116_AP_pSvcm2_2.45MeV": h_ap, "hstar10_pSvcm2_used_in_fusor_safety": 416.0,
             "analytic_dose_pSv_per_n_AP": h_ap * analytic_fluence,
             "analytic_dose_pSv_per_n_hstar10": 416.0 * analytic_fluence}
    for r in rows:
        r["transmission_vs_bare"] = r["dose_pSv_per_n_total"] / rows[0]["dose_pSv_per_n_total"]
    with open(out_json, "w") as f:
        json.dump({"particles_per_batch": particles, "batches": 10, "rows": rows, "benchmark_unshielded": bench,
                   "openmc_version": openmc.__version__}, f, indent=1)


if __name__ == "__main__":
    main()
