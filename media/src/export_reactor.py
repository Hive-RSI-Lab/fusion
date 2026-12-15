"""Dump the radial build of the ARC-class benchmark tokamak (reactor/neutronics/tokamak.py) as R-Z curves.

PYTHONDONTWRITEBYTECODE=1 .envs/openmc/bin/python media/src/export_reactor.py OUT.json
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reactor" / "neutronics"))
import tokamak as T  # noqa: E402

d = T.Design(layers=T.arc_like_layers())
curves, plasma = T.layer_curves(d, n=145)
pts = lambda c: [[round(float(r) / 100, 5), round(float(z) / 100, 5)] for r, z in zip(*c)]
out = {"R0": d.R0 / 100, "a": d.a / 100, "kappa": d.kappa, "delta": d.delta, "plasma": pts(plasma),
       "curves": [pts(c) for c in curves], "layers": [L.name for L in d.layers]}
Path(sys.argv[1]).write_text(json.dumps(out))
print(len(curves), "curves", d.R0, d.a, d.kappa, d.delta)
