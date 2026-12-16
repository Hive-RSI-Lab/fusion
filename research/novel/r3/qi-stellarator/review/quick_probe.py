"""Short probe (under 5 min): recalibrate gas-cal with and without the exchange fix and run the track's smallest
passing machine (gas-cal, peaked, R 12.74 B 11 P_aux 100, beta held 2.76 %) plus the Stellaris-shape density at
P_aux 200 MW. Usage: FIX=1 python quick_probe.py OUT.json"""
import json, os, sys, time
sys.argv = [sys.argv[0], sys.argv[1]]
t0 = time.time()
import fix_rerun as F
cal = {"gas-cal": (F.calib({}, 0.70), {})}
c06 = F.calib({}, 0.60)
cadv = c06 / cal["gas-cal"][0]
F.init(cal, cadv)
R = F.R
out = dict(fix=F.FIX, C_an=cal["gas-cal"][0], C_ADV=cadv)
s = R.beta_density(dict(group="size_peaked", model="gas-cal", R=12.74, a=1.3, B=11.0, V=None, P_aux=100.0, dens="peaked"))
out["size_12p74_11_100"] = F.L.size_ledger([s])[0]
r = R.run_case(dict(group="beta", model="gas-cal", dens="stellaris", P_aux=200.0))
out["stellaris_shape_P200"] = R.flat(r)
out["seconds"] = time.time() - t0
json.dump(out, open(sys.argv[1], "w"), indent=1, default=float)
z = out["size_12p74_11_100"]
print(F.FIX, out["C_an"], cadv, {k: z.get(k) for k in ("beta", "f_ren_net", "Q_eng", "P_net", "Q_eng_adv", "P_net_adv", "passes")})
print({k: out["stellaris_shape_P200"].get(k) for k in ("beta", "f_ren_net", "P_fus")})
