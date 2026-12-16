"""Summarise a TORAX pulse .nc: flat-top means of P_fusion, f_bootstrap, li3, v_loop_lcfs and H98."""
import json
import sys

import numpy as np
import xarray as xr

path = sys.argv[1]
t_from = float(sys.argv[2]) if len(sys.argv) > 2 else 1500.0
ds = xr.open_datatree(path)
sc = ds["scalars"].to_dataset() if "scalars" in ds else ds.to_dataset()
t = np.asarray(sc["time"])
out = {}
sel = t >= t_from
for k in ("P_fusion", "f_bootstrap", "li3", "v_loop_lcfs", "H98", "T_e_volume_avg", "W_thermal_total", "q95",
          "P_alpha_total", "Q_fusion"):
    if k in sc:
        v = np.asarray(sc[k])
        out[k + "_flat"] = float(np.mean(v[sel]))
        out[k + "_end"] = float(v[-1])
pf = np.asarray(sc["P_fusion"])
out["t_end"] = float(t[-1])
out["P_fusion_max"] = float(pf.max())
out["t_at_max"] = float(t[np.argmax(pf)])
for tt in (100, 140, 200, 300, 600, 1000, 2000, 4000, 6000):
    if tt <= t[-1]:
        i = int(np.argmin(abs(t - tt)))
        out[f"Pfus_t{tt}"] = float(pf[i])
print(json.dumps(out, indent=1))
