"""Run one tokamak neutronics case and write a results JSON.

usage: run_case.py CASE.json OUTDIR [--particles N] [--batches B] [--threads T]

CASE.json holds Design overrides plus optional "layers_kw" (kwargs to
tokamak.arc_like_layers). Results (per source neutron and scaled to the
case's fusion power) go to OUTDIR/results.json.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import openmc

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tokamak as tk  # noqa: E402

# the openmc executable lives next to this interpreter; default data path
os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")
os.environ.setdefault(
    "OPENMC_CROSS_SECTIONS",
    str(Path(__file__).resolve().parents[2] / ".envs/nucdata/endfb-viii.0-hdf5/cross_sections.xml"))

SECONDS_PER_YEAR = 3.15576e7
HTS_FAST_FLUENCE_LIMIT = 3e18  # n/cm2, E > 0.1 MeV (Bromberg & Tekula 2001, as used by Sorbom 2015 and Bae 2022)


def design_from_case(case: dict) -> tk.Design:
    case = dict(case)
    layers_kw = case.pop("layers_kw", {})
    case.pop("comment", None)
    d = tk.Design(**case)
    d.layers = tk.arc_like_layers(**layers_kw)
    return d


def postprocess(sp_path: Path, info: dict, d: tk.Design) -> dict:
    sp = openmc.StatePoint(str(sp_path))
    S = tk.neutron_rate(d.p_fusion_mw)  # n/s
    mev_to_mw = S * tk.MEV_J / 1e6
    ids = info["cell_ids"]
    vols = info["volumes_cm3"]

    t = sp.get_tally(name="cells")
    df = t.get_pandas_dataframe()
    out = {"cells": {}}
    name_of = {v: k for k, v in ids.items()}
    for _, row in df.iterrows():
        cname = name_of[int(row["cell"])]
        c = out["cells"].setdefault(cname, {})
        score = {"(n,Xt)": "H3-production"}.get(row["score"], row["score"])
        scale = 1e-6 if score == "heating" else 1.0  # OpenMC heating is eV/source
        c[score] = (float(row["mean"]) * scale, float(row["std. dev."]) * scale)

    tf = sp.get_tally(name="cells_flux_e").get_pandas_dataframe()
    for _, row in tf.iterrows():
        cname = name_of[int(row["cell"])]
        if row["energy low [eV]"] >= 0.1e6 - 1:
            out["cells"][cname]["fast_flux_tl"] = (float(row["mean"]), float(row["std. dev."]))

    def ssum(names, score):
        m = sum(out["cells"][n][score][0] for n in names if n in out["cells"])
        v = sum(out["cells"][n][score][1] ** 2 for n in names if n in out["cells"])
        return m, v ** 0.5

    all_cells = list(out["cells"])
    tbr = ssum(all_cells, "H3-production")
    heat = ssum(all_cells, "heating")
    res = {
        "case": d.name,
        "particles_total": int(sp.n_particles * sp.n_batches),
        "runtime_s": float(sp.runtime["total"]) if hasattr(sp, "runtime") else None,
        "neutron_rate_per_s": S,
        "TBR": tbr,
        "TBR_by_cell": {n: out["cells"][n]["H3-production"] for n in all_cells
                        if out["cells"][n]["H3-production"][0] > 0},
        "heating_MeV_per_n": heat,
        "energy_multiplication": (heat[0] / tk.E_DT_NEUTRON_MEV, heat[1] / tk.E_DT_NEUTRON_MEV),
        "heating_MW": {n: (out["cells"][n]["heating"][0] * mev_to_mw,
                           out["cells"][n]["heating"][1] * mev_to_mw) for n in all_cells},
        "heating_total_MW": (heat[0] * mev_to_mw, heat[1] * mev_to_mw),
        "neutron_power_MW": d.p_fusion_mw * tk.E_DT_NEUTRON_MEV / tk.E_DT_TOTAL_MEV,
        "first_wall_area_m2": info["first_wall_area_cm2"] / 1e4,
    }
    res["neutron_wall_load_MW_m2"] = res["neutron_power_MW"] / res["first_wall_area_m2"]

    # coil
    coil_in = ["coil_front_inboard_mid", "coil_front_inboard_rest", "coil_inboard"]
    coil_out = ["coil_front_outboard", "coil_outboard"]
    h_in = ssum(coil_in, "heating")
    h_out = ssum(coil_out, "heating")
    res["coil_heating_inboard_MW"] = (h_in[0] * mev_to_mw, h_in[1] * mev_to_mw)
    res["coil_heating_outboard_MW_scaled"] = (h_out[0] * mev_to_mw * d.coil_outboard_fill,
                                              h_out[1] * mev_to_mw * d.coil_outboard_fill)
    res["coil_heating_W_per_cm3_peak"] = (
        out["cells"]["coil_front_inboard_mid"]["heating"][0] * mev_to_mw * 1e6
        / vols["coil_front_inboard_mid"])
    tl = out["cells"]["coil_front_inboard_mid"]["fast_flux_tl"]
    v = vols["coil_front_inboard_mid"]
    flux = (tl[0] / v * S, tl[1] / v * S)  # n/cm2/s, E > 0.1 MeV
    res["coil_fast_flux_n_cm2_s"] = flux
    fl_fpy = flux[0] * SECONDS_PER_YEAR
    res["coil_fast_fluence_per_FPY"] = (fl_fpy, flux[1] * SECONDS_PER_YEAR)
    res["coil_fast_fluence_10FPY"] = 10 * fl_fpy
    res["coil_life_FPY_to_limit"] = HTS_FAST_FLUENCE_LIMIT / fl_fpy if fl_fpy > 0 else float("inf")
    res["coil_rel_err"] = tl[1] / tl[0] if tl[0] > 0 else None

    res["volumes_cm3"] = vols
    return res


def generate_weight_windows(model, info, outdir: Path, args):
    """One MAGIC run (windows updated after every batch) on a coarse
    cylindrical mesh, neutron windows only, single energy group. The final
    windows are written to weight_windows.h5 and loaded, fixed, for the
    production run, so the production tallies come from one unchanging
    variance-reduction scheme."""
    r = info["mesh"]["r_grid"]
    z = info["mesh"]["z_grid"]
    if args.ww_mesh == "inboard":
        # Generate windows only where they are kept (R < R0, |z| < 2 m): the
        # MAGIC iterations then spend no splitting on the outboard leg, and
        # the generation stays cheap enough for every coil case of the scan.
        R0 = info["design"]["R0"]
        r_top = 10.0 * np.ceil(R0 / 10.0)
        mesh = openmc.CylindricalMesh(r_grid=np.linspace(0.0, r_top, int(r_top // 10) + 1),
                                      z_grid=np.linspace(-200.0, 200.0, 41),
                                      phi_grid=[0.0, 2 * np.pi])
    else:
        mesh = openmc.CylindricalMesh(r_grid=np.linspace(0.0, r[-1], int(r[-1] // 10) + 1),
                                      z_grid=np.linspace(z[0], z[-1], int((z[-1] - z[0]) // 10) + 1),
                                      phi_grid=[0.0, 2 * np.pi])
    particles = ["neutron"]  # photons ride on the neutron windows' splitting
    s = model.settings
    keep = (s.particles, s.batches, model.tallies)
    s.particles, s.batches = args.ww_particles, args.ww_batches
    s.weight_window_generators = [
        openmc.WeightWindowGenerator(mesh, particle_type=p, method="magic",
                                     max_realizations=args.ww_batches, update_interval=1)
        for p in particles]
    for g in s.weight_window_generators:
        # skip bins whose flux is still noisy, so one lucky track cannot set a
        # near-zero window that splits every later particle into thousands
        g.update_parameters = {"value": "mean", "threshold": 0.5, "ratio": 5.0}
    s.max_history_splits = 1000
    s.weight_windows_on = True
    model.tallies = openmc.Tallies()
    gen = outdir / "ww_gen"
    gen.mkdir(exist_ok=True)
    if not (gen / "weight_windows.h5").exists():
        model.run(cwd=str(gen), threads=args.threads, output=False)
    wws = openmc.WeightWindowsList.from_hdf5(gen / "weight_windows.h5")
    # Keep the windows only on the inboard leg (R < R0): that is where the
    # coil hot spot is. Global MAGIC windows split every history ~1e3 times
    # across the big outboard shield and coil, ~200x slower for no gain at
    # the inboard coil. Outboard bins and |z| > 2 m become analog (-1).
    R0 = info["design"]["R0"]
    for w in wws:
        rc = 0.5 * (w.mesh.r_grid[1:] + w.mesh.r_grid[:-1])
        zc = 0.5 * (w.mesh.z_grid[1:] + w.mesh.z_grid[:-1])
        off = (rc[:, None] >= R0) | (np.abs(zc)[None, :] > 200.0)  # (nr, nz)
        lo, up = w.lower_ww_bounds.copy(), w.upper_ww_bounds.copy()
        lo[off[:, None, :]], up[off[:, None, :]] = -1.0, -1.0
        if args.ww_fill == "extrapolate":
            names = [layer["name"] for layer in info["layers"]]
            r_front = min(info["curves"][names.index("coil_front") + 1][0])
            lo, up = extrapolate_inward(lo, up, rc, zc, R0, r_hold=r_front - 10.0)
        w.lower_ww_bounds, w.upper_ww_bounds = lo, up
    s.particles, s.batches, model.tallies = keep
    s.weight_window_generators = []
    s.weight_windows = wws
    s.weight_windows_on = True
    s.max_history_splits = 1000


def extrapolate_inward(lo, up, rc, zc, R0, r_hold=0.0, fit_bins=3, ratio_range=(1.5, 30.0),
                       floor=1e-14):
    """Carry the windows on into the bins MAGIC never reached.

    A few thousand generation histories set windows only as deep as the
    analog flux is well sampled, which ends inside the inboard shield; the
    coil behind it stays analog and its tally gets almost no particles. In
    each z row of the inboard leg this walks inward from R0 to the last bin
    of the contiguous run of set windows, fits the attenuation per bin over
    the deepest `fit_bins` set bins (clamped to `ratio_range`), and fills
    every bin further in with the same exponential fall-off. The bounds
    follow the flux, so continuing its fall-off keeps the particle
    population roughly constant as it crosses the shield. Bins centred
    inward of r_hold (just behind the coil front, where the hot-spot tally
    sits) keep the last value: splitting deeper into the coil buys nothing.
    Arrays are (nr, nphi, nz, ne), as OpenMC stores them; -1 means no window.
    """
    lo, up = lo.copy(), up.copy()
    inner = np.where(rc < R0)[0]
    for k in np.where(np.abs(zc) <= 200.0)[0]:
        for p in range(lo.shape[1]):
            for e in range(lo.shape[3]):
                col = lo[inner, p, k, e]
                i = len(inner) - 1
                while i >= 0 and col[i] <= 0:      # skip analog bins at the R0 edge
                    i -= 1
                j = i
                while j - 1 >= 0 and col[j - 1] > 0:
                    j -= 1                          # j = deepest bin of the set run
                if i < 0 or i - j + 1 < 2:
                    continue
                seg = col[j:min(j + fit_bins, i + 1)]
                ratio = (seg[-1] / seg[0]) ** (1.0 / (len(seg) - 1))
                ratio = float(np.clip(ratio, *ratio_range))
                span = up[inner[j], p, k, e] / lo[inner[j], p, k, e]
                v = col[j]
                for m in range(j - 1, -1, -1):
                    if rc[inner[m]] >= r_hold:
                        v = max(col[j] / ratio ** (j - m), floor)
                    lo[inner[m], p, k, e], up[inner[m], p, k, e] = v, v * span
    return lo, up


COIL_KEYS = ("coil_heating_inboard_MW", "coil_heating_outboard_MW_scaled",
             "coil_heating_W_per_cm3_peak", "coil_fast_flux_n_cm2_s",
             "coil_fast_fluence_per_FPY", "coil_fast_fluence_10FPY",
             "coil_life_FPY_to_limit", "coil_rel_err")


def _model_hash(model) -> str:
    """Hash of the model as OpenMC reads it (geometry, materials, settings,
    tallies), so a statepoint is reused only for the same inputs."""
    import hashlib
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        model.export_to_model_xml(f"{t}/model.xml")
        return hashlib.sha256(Path(f"{t}/model.xml").read_bytes()).hexdigest()


def run_or_reuse(model, run_dir, particles, batches, threads):
    """Run the model in run_dir, or reuse a finished statepoint there.

    A run that was cut off by a time limit after this stage finished does not
    have to be repeated: the statepoint is reused when its particle and batch
    counts match the request and the model hash stored beside it matches
    the model now built (a changed case or code means a new run).
    """
    sp = run_dir / f"statepoint.{batches}.h5"
    stamp = run_dir / "model.sha256"
    h = _model_hash(model)
    if sp.exists() and stamp.exists() and stamp.read_text().strip() == h:
        try:
            with openmc.StatePoint(str(sp)) as old:
                if old.n_particles == particles and old.n_batches == batches:
                    print(f"reusing {sp}")
                    return sp
        except Exception:
            pass
    stamp.unlink(missing_ok=True)
    out = Path(model.run(cwd=str(run_dir), threads=threads, output=False))
    stamp.write_text(h + "\n")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("outdir")
    ap.add_argument("--particles", type=int, default=1_000_000,
                    help="analog coupled n-gamma run: TBR, heating, M, maps")
    ap.add_argument("--batches", type=int, default=10)
    ap.add_argument("--threads", type=int, default=int(os.environ.get("OMP_NUM_THREADS", "16")))
    ap.add_argument("--no-photons", action="store_true")
    ap.add_argument("--coil-particles", type=int, default=0,
                    help="weight-window run for the inboard coil (0 = skip)")
    ap.add_argument("--ww-batches", type=int, default=4,
                    help="MAGIC generation batches before the coil run")
    ap.add_argument("--ww-particles", type=int, default=3000)
    ap.add_argument("--ww-mesh", choices=("full", "inboard"), default="full",
                    help="mesh the MAGIC generation runs on (windows are kept inboard either way)")
    ap.add_argument("--ww-fill", choices=("extrapolate", "none"), default="extrapolate",
                    help="carry the windows exponentially into the inboard bins MAGIC did not reach")
    args = ap.parse_args()

    case = json.loads(Path(args.case).read_text())
    d = design_from_case(case)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    # 1. analog run
    model, info = tk.build_model(d, particles=args.particles, batches=args.batches,
                                 photons=not args.no_photons)
    (outdir / "info.json").write_text(json.dumps(info))
    run_dir = outdir / "analog"
    run_dir.mkdir(exist_ok=True)
    sp_path = run_or_reuse(model, run_dir, args.particles, args.batches, args.threads)
    res = postprocess(Path(sp_path), info, d)
    res["analog_wall_s"] = time.time() - t0

    # 2. coil run with inboard weight windows, cell tallies only
    if args.coil_particles:
        t1 = time.time()
        model, info = tk.build_model(d, particles=args.coil_particles, batches=args.batches,
                                     photons=not args.no_photons)
        model.tallies = openmc.Tallies([t for t in model.tallies
                                        if t.name in ("cells", "cells_flux_e")])
        generate_weight_windows(model, info, outdir, args)
        run_dir = outdir / "coil"
        run_dir.mkdir(exist_ok=True)
        sp_path = run_or_reuse(model, run_dir, args.coil_particles, args.batches, args.threads)
        rc = postprocess(Path(sp_path), info, d)
        res["analog_coil"] = {k: res[k] for k in COIL_KEYS}
        res.update({k: rc[k] for k in COIL_KEYS})
        res["coil_source"] = "weight-window run"
        res["coil_particles_total"] = rc["particles_total"]
        res["ww_generation"] = {"batches": args.ww_batches, "particles": args.ww_particles,
                                "mesh": args.ww_mesh, "fill": args.ww_fill}
        res["coil_wall_s"] = time.time() - t1
    else:
        res["coil_source"] = "analog run"

    res["wall_s"] = time.time() - t0
    res["case_input"] = case
    (outdir / "results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res.get(k) for k in ("case", "TBR", "energy_multiplication",
                                              "coil_fast_fluence_per_FPY", "coil_life_FPY_to_limit",
                                              "coil_rel_err", "analog_wall_s", "coil_wall_s")}, indent=1))


if __name__ == "__main__":
    main()
