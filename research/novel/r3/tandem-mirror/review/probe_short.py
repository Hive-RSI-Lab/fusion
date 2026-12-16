import sys, json, os
T = sys.argv[1]
sys.path.insert(0, os.path.join(T, "src")); os.chdir(os.path.join(T, "src"))
import design as D
out=[]
for B_c in (3.16, 3.5, 4.0):
    for L_c in (22., 26., 31.2, 36.):
        ph = D.physics(B_ch=25., L_c=L_c, B_c=B_c, RB=6.32)
        v = bool(ph["ok"] and ph.get("beta_ok", True) and ph.get("conv", 0) < 0.05)
        r = dict(B_c=B_c, L_c=L_c, valid=v)
        if ph["ok"]:
            led = D.ledger(ph); r.update(Q=round(led["Q_eng"],3), net=round(led["P_net"],1), L_tot=led["L_tot"], kill=round(float(ph["kill_ratio"]),3), wall=round(float(ph["wall_MW_m2"]),2), P_fus=round(float(ph["P_fus"])))
        print(r, flush=True); out.append(r)
json.dump(out, open(sys.argv[2], "w"), indent=1, default=float)
