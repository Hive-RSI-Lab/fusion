"""Plant ledger (deep/ledger_rerun.q_eng, unchanged) fed with converged N=400 values. Diagnostic only:
no converged point near 525 MW exists, so this shows how far below the bar the converged burns sit."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "deep"))
import ledger_rerun as lr

out = {}
for tag in ("H98_N400", "H98_lockH_N400"):
    s = json.load(open(os.path.join(HERE, "runs", tag + "_summary.json")))
    s["name"] = tag
    for P_ec in (0.0, 7.5):
        try:
            o = lr.q_eng(s, P_ec)
            out[f"{tag} P_ec {P_ec}"] = dict(Q=o["Q"], t_flat_h=o["t_flat"] / 3600, R0=o["R0"])
        except Exception as e:  # ledger may not close for a non-burning point
            out[f"{tag} P_ec {P_ec}"] = dict(error=repr(e))
        print(tag, P_ec, out[f"{tag} P_ec {P_ec}"])
json.dump(out, open(os.path.join(HERE, "runs", "ledger_conv.json"), "w"), default=float, indent=1)
