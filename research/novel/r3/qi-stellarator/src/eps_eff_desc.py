"""Effective ripple eps_eff(rho) of the W7-X standard configuration from the DESC example
equilibrium (Nemov 1/nu effective ripple, DESC 0.17 'effective ripple'). Writes
results/eps_eff_w7x.json. Run with the DESC env (see README); about 5-15 min on 4 cores."""
import json, os, sys, time
import numpy as np
from desc.examples import get
from desc.grid import LinearGrid

out = sys.argv[1] if len(sys.argv) > 1 else "results/eps_eff_w7x.json"
t0 = time.time()
eq = get("W7-X")
d = eq.compute(["R0", "a", "<beta>_vol", "<|B|>_axis", "V"])
geo = {k: float(np.ravel(d[k])[0]) for k in ["R0", "a", "<beta>_vol", "<|B|>_axis", "V"]}
rho = np.array([float(x) for x in os.environ.get("EPS_RHO", "0.2,0.4,0.6,0.8").split(",")])
grid = LinearGrid(rho=rho, M=eq.M_grid, N=eq.N_grid, NFP=eq.NFP, sym=False)
iot = grid.compress(eq.compute("iota", grid=grid)["iota"])
S = dict(X=int(os.environ.get("EPS_X", 32)), Y=int(os.environ.get("EPS_Y", 32)),
         field_period_transits=int(os.environ.get("EPS_FPT", 20)), num_pitch=int(os.environ.get("EPS_NP", 51)))
# DESC 0.17: the angle map the bounce integrals need is built by the objective, so use it.
from desc.objectives import EffectiveRipple
obj = EffectiveRipple(eq, grid=grid, **S)
obj.build(verbose=0)
eps = np.asarray(obj.compute(eq.params_dict))
res = dict(source="DESC 0.17.4 desc.examples W7-X (standard configuration)", geometry=geo, NFP=int(eq.NFP),
           rho=rho.tolist(), iota=np.asarray(iot).tolist(), eps_eff=np.asarray(eps).tolist(),
           settings=S, seconds=time.time() - t0)
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res))
