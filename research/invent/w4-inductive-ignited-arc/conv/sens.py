"""Diagnostic sensitivities at N=200 (not part of the convergence claim): what it would take to hold the burn."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import transport_conv as tc
from eped import eped

def run(tag, lockH=False, Tscale=1.0, **kw):
    ped = dict(eped()); ped["p_ped"] *= Tscale; ped["T_ped"] *= Tscale
    P = tc.PulseC(chi_rule="H98", ped=ped, N=200, H98=1.976, **kw)
    P.lock_H = lockH
    s = P.run()
    r = {k: s.get(k) for k in ("Pfus_flat", "fbs_flat", "li_flat", "H98_flat", "Tped_flat", "fH_flat", "t_flat", "V_flat", "T0_flat")}
    print(tag, json.dumps(r, default=lambda x: round(float(x), 3)))
    return tag, r

if __name__ == "__main__":
    out = dict([
        run("Tped6.5_free", Tscale=6.5 / 4.039),
        run("Tped6.5_lockH", lockH=True, Tscale=6.5 / 4.039),
        run("RLTc8_free", RLTc=8.0),
        run("RLTc8_lockH", lockH=True, RLTc=8.0),
        run("Tped6.5_RLTc8_lockH", lockH=True, Tscale=6.5 / 4.039, RLTc=8.0),
        run("Paux50_flat_free", P_ctrl=50.0),
    ])
    json.dump(out, open(os.path.join(HERE, "runs", "sens.json"), "w"), default=float, indent=1)
