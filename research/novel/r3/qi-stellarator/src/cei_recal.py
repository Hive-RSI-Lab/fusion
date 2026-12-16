"""Check: does the chi_e/chi_i (c_ei) sensitivity of concept 1 survive recalibration on W7-X?

The reactor sensitivity rows (reactor.py, group 'sens') change c_ei but keep the gas-cal C_an found with c_ei 1.
Here C_an is refitted on the W7-X gas shot (f_ren 0.70) for each c_ei, then the Stellaris-machine curves
(flat, Stellaris shape, pellet c_pinch 0 and 1) are rerun over the P_aux grid and read at reactor beta 2.76 %.
Usage: cei_recal.py ../results/cei_recal.json
"""
import json, os, sys
from multiprocessing import Pool
import numpy as np
import w7x
import reactor as R
from ledger import fren_at_beta

C_EI = (0.5, 1.0, 2.0)
DENS = [dict(dens="flat"), dict(dens="stellaris"), dict(dens="pellet", c_pinch=0.0), dict(dens="pellet", c_pinch=1.0)]
CAL = {}


def _models():
    return {f"gas-cal c_ei {c}": (CAL[c], {}) for c in CAL}


def _run(spec):
    R.models = _models
    return R.run_case(spec)


def main(out):
    w7 = {}
    for c in C_EI:
        CAL[c] = w7x.calibrate(dict(c_ei=c), target=0.70)
        g = w7x.run(w7x.Model(C_an=CAL[c], c_pl=w7x.C_PL, c_ei=c), "gas", 0.6, 5.0)
        w7[c] = dict(C_an=CAL[c], gas_Te0=g["Te0"], gas_Ti0=g["Ti0"], gas_f_ren_abs=g["f_ren_abs"])
    specs = [dict(group="beta", model=f"gas-cal c_ei {c}", c_ei=c, P_aux=P, **d)
             for c in C_EI for d in DENS for P in R.P_GRID]
    with Pool(int(os.environ.get("NPROC", "4"))) as p:
        rows = p.map(_run, specs)
    curves = fren_at_beta(rows, groups=("beta",))
    res = dict(note="C_an refitted on the W7-X gas shot (f_ren 0.70) for each chi_e/chi_i; Stellaris machine, beta 2.76 %",
               w7x=w7, curves=[{k: v for k, v in c.items() if k in ("model", "density", "reaches_beta", "beta_min", "beta_max",
                                "f_ren_net_at_beta", "P_aux_at_beta", "Q_eng_nominal_at_beta", "P_net_at_beta",
                                "f_ren_net_at_beta_max")} for c in curves])
    json.dump(res, open(out, "w"), indent=1, default=float)
    for c in res["curves"]:
        print(c["model"], c["density"], c["f_ren_net_at_beta"], c.get("Q_eng_nominal_at_beta"), c.get("P_net_at_beta"))


if __name__ == "__main__":
    main(sys.argv[1])
