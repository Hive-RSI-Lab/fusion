"""Cross-check with the open code Athena++ (first attempt): axisymmetric one-jet cone cells, N 36-400.
Reads the Athena++ recorder tables left in $PJMIF_SCRATCH/runs/A_* (made by simA.py after build_athena.sh)
and writes results/athena_xcheck.json. Not on the verdict path: an order-of-magnitude check of jet3d."""
import glob, json, os, re
import simA
S = os.environ.get("PJMIF_SCRATCH", os.path.join(os.environ.get("TMPDIR", "/var/tmp"), "a8917-r3-pjmif"))
out = {}
for d in sorted(glob.glob(os.path.join(S, "runs", "A_*"))):
    if not os.path.exists(os.path.join(d, "done.json")):
        continue
    n = os.path.basename(d)
    try:
        r, _ = simA.flux_summary(d, 5.5)
    except Exception as e:  # noqa: BLE001
        out[n] = dict(error=str(e)); continue
    N = int(re.search(r"N(\d+)", n).group(1))
    out[n] = dict(N=N, **{k: r[k] for k in ("mass_flux_rms_rel", "impulse_rms_rel", "impulse_max_over_mean", "thickness_fwhm_equiv_cm", "dR_arrival_rms_cm")})
    print(n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out[n].items()})
if out:
    json.dump(dict(code="Athena++ (rev 5756e631), spherical-polar 2-D cone, HLLC, adiabatic", cases=out),
              open(os.path.join(os.path.dirname(__file__), "..", "results", "athena_xcheck.json"), "w"), indent=1)
else:
    print("no Athena++ runs found; run src/build_athena.sh and src/simA.py A first")
