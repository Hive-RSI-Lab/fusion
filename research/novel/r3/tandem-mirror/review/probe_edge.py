import sys, json, os
T = sys.argv[1]
sys.path.insert(0, os.path.join(T, "src")); os.chdir(os.path.join(T, "src"))
import design as D
ADV_LED = dict(eta_heat=0.40, cryo_x=2.0, eta_dc=0.5)
out = []
Lc = 64.6
for B_ch in (25.,):
  for RB in (5.7, 5.8, 5.9, 6.0, 6.32):
    for B_c in (2.2, 2.3, 2.4, 2.5, 3.16, 3.5):
        kw = dict(B_ch=B_ch, L_c=Lc, B_c=B_c, RB=RB)
        try:
            ph = D.physics(**kw)
        except Exception as e:
            print(kw, "err", e); continue
        v = bool(ph["ok"] and ph.get("beta_ok", True) and ph.get("conv", 0) < 0.05)
        r = dict(kw, valid=v, kill=float(ph.get("kill_ratio", float("nan"))))
        if ph["ok"]:
            base = D.ledger(ph); r.update(Q_eng=base["Q_eng"], P_net=base["P_net"], L_tot=base["L_tot"], P_fus=float(ph["P_fus"]),
                                           wall=float(ph.get("wall_MW_m2", float("nan"))))
            r["Q_f020"] = D.ledger(ph, f_ec=0.20)["Q_eng"]
            try:
                pa = D.physics(**dict(kw, F=2.0, k_perp=0.5))
                if pa["ok"]:
                    la = D.ledger(pa, house=base["house"], **ADV_LED); r.update(adv_Q=la["Q_eng"], adv_net=la["P_net"])
            except Exception as e:
                r["adv_err"] = str(e)
        r = {k: (round(float(x), 4) if isinstance(x, float) else x) for k, x in r.items()}
        out.append(r); print(r, flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1, default=float)
