"""Does the assumed W7-X effective ripple (eps_eff 0.009) matter? Recalibrate gas-cal and pellet-cal with the
DESC value (results/eps_eff_w7x.json, mean over rho 0.2-0.8) and with 0.009 x 2, and report C_an and the
pellet-shot prediction. Usage: eps_sens.py results/eps_eff_w7x.json results/eps_sens.json"""
import json, sys, dataclasses
import numpy as np
import w7x
from transport import Model

d = json.load(open(sys.argv[1]))
eps_desc = float(np.mean(d["eps_eff"]))
out = {"eps_eff_desc_mean": eps_desc, "eps_eff_desc_profile": d["eps_eff"], "assumed": 0.009}
for eps in (eps_desc, 0.009, 0.018):
    w7x.M = dataclasses.replace(w7x.M, eps_eff0=eps)
    row = {}
    for name in ("gas-cal", "pellet-cal"):
        kw, shot, tgt = w7x.KINDS[name]
        C = w7x.calibrate(kw, tgt, 0.6 if shot == "gas" else 0.65, shape=shot)
        mod = Model(C_an=C, c_pl=w7x.C_PL, **kw)
        g = w7x.run(mod, "gas", 0.6, 5.0); p = w7x.run(mod, "pellet", 0.7, 5.0)
        row[name] = dict(C_an=C, gas_f=g["f_ren_abs"], gas_neo_share=g["neo_share_mid"],
                         pellet_f=p["f_ren_abs"], pellet_neo_share=p["neo_share_mid"])
    out[f"eps_eff {eps:.4f}"] = row
    print(f"eps {eps:.4f}", json.dumps(row))
json.dump(out, open(sys.argv[2], "w"), indent=1)
