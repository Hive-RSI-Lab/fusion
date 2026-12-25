"""Dump the radial build of our closest power-plant design (reactor/scan.md: PT, R0 7.5 m) as R-Z curves, in metres.

PYTHONDONTWRITEBYTECODE=1 .envs/openmc/bin/python media/src/export_reactor.py OUT.json
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reactor" / "neutronics"))
import tokamak as T  # noqa: E402

# reactor/scan/run_scan.py, family PT: eps 0.2554, edge elongation 1.8, delta95 0.361 times the 1.8 edge ratio.
# The layers are the design blanket's (reactor/neutronics.md): the ARC build with 3 cm of beryllium.
R0, EPS, KAPPA, DELTA = 750.0, 0.2554, 1.8, 0.361 * 1.8
d = T.Design(R0=R0, a=R0 * EPS, kappa=KAPPA, delta=DELTA, layers=T.arc_like_layers(multiplier_cm=3.0))
curves, plasma = T.layer_curves(d, n=180)
pts = lambda c: [[round(float(r) / 100, 5), round(float(z) / 100, 5)] for r, z in zip(*c)]
out = {"R0": d.R0 / 100, "a": d.a / 100, "kappa": d.kappa, "delta": d.delta, "plasma": pts(plasma),
       "curves": [pts(c) for c in curves], "layers": [L.name for L in d.layers]}
Path(sys.argv[1]).write_text(json.dumps(out))
r, z = curves[-1]
print(len(curves), "curves", d.R0, d.a, d.kappa, d.delta, f"coils {2 * r.max() / 100:.1f} m across, {(z.max() - z.min()) / 100:.1f} m tall")
