"""The track's peaked-density size scan (reactor.size_plan_peaked, 80 rows, beta held at 2.76 %) with the
exchange fix (FIX=1) or as-is (FIX=0), using C_an from results/fix_rerun.json (or _control.json).
Usage: FIX=1 python size_fixed.py CHUNK NCHUNK      -> results/parts/size_fix{FIX}_{CHUNK}.json
       FIX=1 python size_fixed.py merge             -> results/size_scan_fix{FIX}.json"""
import json, os, sys, glob
sys_argv = sys.argv[1:]
sys.argv = [sys.argv[0], "x"]
import fix_rerun as F
from multiprocessing import Pool
tag = "1" if F.FIX else "0"
src = json.load(open("results/fix_rerun.json" if F.FIX else "results/fix_rerun_control.json"))
cal = {"gas-cal": (src["C_an"]["gas-cal"], {}), "pellet-cal": (src["C_an"]["pellet-cal"], {})}
cadv = src["C_ADV"]
F.init(cal, cadv)
os.makedirs("results/parts", exist_ok=True)
if sys_argv[0] == "merge":
    rows = [r for p in sorted(glob.glob(f"results/parts/size_fix{tag}_*.json")) for r in json.load(open(p))]
    sl = F.L.size_ledger(rows)
    out = dict(fix=F.FIX, C_an={k: v[0] for k, v in cal.items()}, C_ADV=cadv, n_rows=len(sl),
               smallest=F.L.smallest(sl), cheapest=F.L.smallest(sl, by_cost=True),
               rows=[{k: v for k, v in r.items() if k != "passes_sudo"} for r in sl])
    json.dump(out, open(f"results/size_scan_fix{tag}.json", "w"), indent=1, default=float)
    for r in sl:
        print(r["model"], r["R0"], r["B"], r["P_aux"], round(float(r.get("beta") or 0), 4), r.get("f_ren_net"), r.get("Q_eng"), r.get("Q_eng_adv"), r.get("passes"))
    print("smallest", json.dumps(out["smallest"], default=float)[:1500])
    print("cheapest", json.dumps(out["cheapest"], default=float)[:1500])
else:
    c, nc = int(sys_argv[0]), int(sys_argv[1])
    cases = F.R.size_plan_peaked()[c::nc]
    with Pool(4, initializer=F.init, initargs=(cal, cadv)) as p:
        rows = p.map(F.R.beta_density, cases, chunksize=1)
    json.dump(rows, open(f"results/parts/size_fix{tag}_{c}.json", "w"), default=float)
    print("chunk", c, len(rows))
