"""Fast-neutron fluence at the inboard coil, from a neutron-only run.

usage: coil_fast.py CASE.json OUTDIR [--particles N] [--batches B] [--threads T]

The HTS limit counts neutrons above 0.1 MeV only. A neutron below 0.1 MeV can
only get back above it by fission or (gamma,n), and this model has no fissile
material and no photonuclear transport; elastic up-scatter is an eV-scale
effect. So this run stops every neutron that falls under 0.1 MeV and leaves
photons out. The flux above 0.1 MeV is the same quantity the coupled run
scores, at a small fraction of the cost, because nearly all the time of the
coupled coil run goes into slow neutrons and photons in the shield.

Weight windows: one smooth function of radius, w(R), over the inboard leg. It
follows the fast flux itself, tallied in 5 cm radial bins averaged over
|z| < 100 cm, and is refined in a few short passes: each pass tallies the flux
with the windows of the pass before, so it sees deeper, and beyond the last
well-sampled bin the fall-off is carried on at the fitted rate. Averaging over
z keeps row-to-row noise out of the windows; such noise made the (r, z) MAGIC
windows split particles that only moved along the shield. The windows are
fixed before the scoring run starts.

Results (fluence per full-power year, life to 3e18 n/cm2, relative error, and
the spread between two halves of the batches) go to OUTDIR/coil_fast.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import openmc

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_case as rc  # noqa: E402  (also sets PATH and the data path)
import tokamak as tk  # noqa: E402

E_FAST = 0.1e6  # eV
DR = 5.0        # cm, radial bin of the windows


def radial_flux(model, cwd, r_grid, particles, batches, threads):
    """Fast flux against radius, |z| < 100 cm: (per cm3, relative error)."""
    mesh = openmc.CylindricalMesh(r_grid=r_grid, z_grid=[-100.0, 100.0],
                                  phi_grid=[0.0, 2 * np.pi])
    t = openmc.Tally(name="radial")
    t.filters = [openmc.MeshFilter(mesh), openmc.ParticleFilter(["neutron"])]
    t.scores = ["flux"]
    s = model.settings
    keep = (s.particles, s.batches, model.tallies)
    s.particles, s.batches, model.tallies = particles, batches, openmc.Tallies([t])
    cwd.mkdir(parents=True, exist_ok=True)
    sp_path = model.run(cwd=str(cwd), threads=threads, output=False)
    s.particles, s.batches, model.tallies = keep
    with openmc.StatePoint(str(sp_path)) as sp:
        tl = sp.get_tally(name="radial")
        mean, sd = tl.mean.ravel(), tl.std_dev.ravel()
    vol = np.pi * np.diff(r_grid ** 2) * 200.0
    rel = np.where(mean > 0, sd / np.where(mean > 0, mean, 1), np.inf)
    return mean / vol, rel


def radial_windows(flux, rel, r_grid, r_hold, max_rel=0.25, fit_cm=20.0):
    """Window lower bound against radius, 0.5 where the flux is highest.

    Walks inward from the peak; the first bin with a relative error above
    max_rel ends the sampled part, and the log-slope of the last fit_cm of it
    is carried on inward to r_hold, then held."""
    rc_ = 0.5 * (r_grid[1:] + r_grid[:-1])
    top = int(np.argmax(flux))
    j = top
    while j - 1 >= 0 and rel[j - 1] < max_rel and flux[j - 1] > 0:
        j -= 1
    n = max(3, int(round(fit_cm / DR)))
    sel = np.arange(j, min(j + n, top + 1))
    slope = np.polyfit(rc_[sel], np.log(flux[sel]), 1)[0] if len(sel) > 1 else 0.1
    slope = float(np.clip(slope, 0.03, 0.4))  # per cm
    w = np.full(len(rc_), np.nan)
    w[j:top + 1] = flux[j:top + 1]
    w[top + 1:] = flux[top]
    for m in range(j - 1, -1, -1):
        w[m] = w[m + 1] * np.exp(-slope * DR) if rc_[m] >= r_hold else w[m + 1]
    # never rises on the way in: a local flux bump is no reason to roulette
    w = np.minimum.accumulate(w[::-1])[::-1]
    return 0.5 * w / flux[top], float(rc_[j]), slope


def set_windows(model, w, r_grid, z_half):
    """w(R) on the inboard leg, looser by steps away from the midplane."""
    z = np.array([-z_half, -300.0, -200.0, -100.0, 100.0, 200.0, 300.0, z_half])
    loosen = np.array([30.0, 10.0, 3.0, 1.0, 3.0, 10.0, 30.0])
    mesh = openmc.CylindricalMesh(r_grid=r_grid, z_grid=z, phi_grid=[0.0, 2 * np.pi])
    lo = np.minimum(w[:, None] * loosen[None, :], 0.5)[:, None, :]  # (nr, nphi, nz)
    s = model.settings
    s.weight_windows = [openmc.WeightWindows(mesh, lo, upper_bound_ratio=5.0,
                                             particle_type="neutron")]
    s.weight_windows_on = True
    s.max_history_splits = 100_000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("outdir")
    ap.add_argument("--particles", type=int, default=20_000)
    ap.add_argument("--batches", type=int, default=40)
    ap.add_argument("--threads", type=int, default=18)
    ap.add_argument("--ww-particles", type=int, default=20_000)
    ap.add_argument("--ww-batches", type=int, default=5)
    ap.add_argument("--ww-passes", type=int, default=3)
    args = ap.parse_args()

    case = json.loads(Path(args.case).read_text())
    d = rc.design_from_case(case)
    out = Path(args.outdir)
    (out / "run").mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    model, info = tk.build_model(d, particles=args.particles, batches=args.batches,
                                 photons=False)
    model.settings.cutoff = {"energy_neutron": E_FAST}
    tally = next(t for t in model.tallies if t.name == "cells_flux_e")
    # one score per batch is kept through the statepoints' running sums only,
    # so also write a statepoint at half way to compare the two halves
    half = args.batches // 2
    model.tallies = openmc.Tallies([tally])
    R0 = info["design"]["R0"]
    r_grid = np.arange(0.0, np.floor(R0 / DR) * DR + 0.1, DR)
    if info["design"]["source"] == "ring":
        # keep the ring off a bin edge (OpenMC 0.16 mis-bins it; see tokamak.py)
        shift = (info["design"]["ring_r_cm"] + 0.5 * DR) % DR
        if shift > 1e-6:
            r_grid = np.concatenate(([0.0], np.arange(shift, r_grid[-1] + 0.1, DR)))
    names = [layer["name"] for layer in info["layers"]]
    r_front = min(info["curves"][names.index("coil_front") + 1][0])
    z_half = max(350.0, float(info["mesh"]["z_grid"][-1]))
    passes = []
    for i in range(args.ww_passes):
        flux, rel = radial_flux(model, out / f"pass{i}", r_grid, args.ww_particles,
                                args.ww_batches, args.threads)
        w, r_seen, slope = radial_windows(flux, rel, r_grid, r_front - 10.0)
        set_windows(model, w, r_grid, z_half)
        passes.append({"sampled_to_R_cm": r_seen, "slope_per_cm": slope,
                       "w_min": float(w.min()), "t_s": time.time() - t0})
        print(json.dumps(passes[-1]), flush=True)
    t_gen = time.time() - t0
    model.settings.statepoint = {"batches": [half, args.batches]}
    t1 = time.time()
    model.run(cwd=str(out / "run"), threads=args.threads, output=False)
    t_run = time.time() - t1

    S = tk.neutron_rate(d.p_fusion_mw)
    res = {"case": d.name, "particles": args.particles, "batches": args.batches,
           "ww_generation": {"particles": args.ww_particles, "batches": args.ww_batches,
                             "passes": passes, "window_lower_bound_vs_R": w.tolist()},
           "wall_s": {"windows": t_gen, "run": t_run}, "case_input": case, "cells": {}}

    def fluence(sp_path, cell):
        with openmc.StatePoint(str(sp_path)) as sp:
            df = sp.get_tally(name="cells_flux_e").get_pandas_dataframe()
        row = df[(df["cell"] == info["cell_ids"][cell]) & (df["energy low [eV]"] >= E_FAST - 1)].iloc[0]
        k = S * rc.SECONDS_PER_YEAR / info["volumes_cm3"][cell]
        return float(row["mean"]) * k, float(row["std. dev."]) * k

    def sp_file(b):
        return next((out / "run").glob(f"statepoint.{b:0{len(str(args.batches))}d}.h5"))

    for cell in ("coil_front_inboard_mid", "coil_front_inboard_rest", "coil_inboard"):
        res["cells"][cell] = fluence(sp_file(args.batches), cell)
    f, sd = res["cells"]["coil_front_inboard_mid"]
    f1, sd1 = fluence(sp_file(half), "coil_front_inboard_mid")
    f2 = (f * args.batches - f1 * half) / (args.batches - half)
    res["coil_fast_fluence_per_FPY"] = (f, sd)
    res["coil_rel_err"] = sd / f if f > 0 else None
    res["first_half_second_half"] = (f1, f2)
    res["coil_life_FPY_to_limit"] = rc.HTS_FAST_FLUENCE_LIMIT / f if f > 0 else float("inf")
    (out / "coil_fast.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("case", "coil_fast_fluence_per_FPY", "coil_rel_err",
                                          "first_half_second_half", "coil_life_FPY_to_limit",
                                          "wall_s")}))


if __name__ == "__main__":
    main()
