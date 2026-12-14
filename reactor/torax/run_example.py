"""Smoke test for TORAX: run a bundled example config and print the final core values.
Usage: python reactor/torax/run_example.py [basic_config|iterhybrid_rampup|...]"""
import importlib
import sys
import time

import torax

name = sys.argv[1] if len(sys.argv) > 1 else "basic_config"
cfg = importlib.import_module(f"torax.examples.{name}").CONFIG
# torax 2.0.0: the bundled chi-timestep examples omit max_steps and fail with NotImplementedError.
tsc = cfg.setdefault("time_step_calculator", {})
if tsc.get("calculator_type") == "chi":
    tsc.setdefault("max_steps", 20000)
t0 = time.time()
tc = torax.ToraxConfig.from_dict(cfg)
out = torax.run_simulation(tc)
data_tree = out[0] if isinstance(out, tuple) else out
if hasattr(data_tree, "simulation_output_to_xr"):  # torax 2.0 returns (DataTree, StateHistory) or StateHistory
    data_tree = data_tree.simulation_output_to_xr()
if isinstance(out, tuple):
    for o in out:
        if hasattr(o, "children") and "scalars" in getattr(o, "children", {}):
            data_tree = o
print("torax", torax.__version__, name, f"wall {time.time()-t0:.1f} s")
scal = data_tree.scalars if hasattr(data_tree, "scalars") else data_tree["scalars"]
for k in ("Q_fusion", "P_alpha_total", "Ip", "W_thermal_total", "tau_E", "H98", "fgw_n_e_volume_avg"):
    if k in scal:
        v = scal[k].values
        print(f"{k}: final {float(v[-1]):.4g}")
print("time points:", len(data_tree.time) if hasattr(data_tree, "time") else "?")
