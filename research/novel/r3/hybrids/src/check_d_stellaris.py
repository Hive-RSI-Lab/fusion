"""Cross-check of the hybrid-D ledger against round 2: the parent QI model evaluated at the fixed published Stellaris
point A (R 12.74 m, a 1.3 m, B 9 T, <beta> 2.76 %), with f_ren 1.0 and 0.8, on the same held-house-load ledger.
Round 2 (recent-results track) found Q_eng 2.0-2.7 at f_ren 1.0 and 0.99-1.13 at f_ren 0.8 for this class [N, r2].
Writes results/check_D_stellaris.json."""
import json
import numpy as np
import common as C
import hyb_d_qi as D


def ev(T, f_ren_adv, beta=0.0276):
    x = {k: np.array([v]) for k, v in dict(R=12.74, A=12.74 / 1.3, B=9.0, beta=beta, Te=T, tr=1.0, fch=0.0, rho=3.0).items()}
    nom = dict(D.NOM, hybrid=False)
    adv = dict(D.ADV, hybrid=False, k_i=0.0, f_ren=f_ren_adv)
    pn = D.phys(x, nom)
    bn, held, e = D.plant(x, pn, nom)
    # f_ren 0.8 at nominal heating efficiency (the r2 definition) and at the lab adverse corner
    p8 = D.phys(x, dict(nom, f_ren=f_ren_adv))
    b8, _, _ = D.plant(x, p8, nom, None)
    pa = D.phys(x, adv)
    ba, _, _ = D.plant(x, pa, adv, held)
    g = lambda d, k: float(np.asarray(d[k]).ravel()[0])
    return dict(T=float(T), Pf=g(pn, 'Pf'), tau=g(pn, 'tau'), Ph_nom=g(pn, 'Phi') + g(pn, 'Phe'),
                Qn=g(bn, 'Q_eng'), netn=g(bn, 'P_net'), Q_fren08_nomheat=g(b8, 'Q_eng'), Pf_fren08=g(p8, 'Pf'),
                Ph_fren08=g(p8, 'Phi') + g(p8, 'Phe'), Qa=g(ba, 'Q_eng'), neta=g(ba, 'P_net'), house=float(np.sum([np.ravel(v)[0] for v in held.values()])))


rows = [ev(T, 0.8) for T in (8, 10, 12, 14, 16)]
C.dump('check_D_stellaris.json', dict(point='Stellaris A (published)', r2=dict(Q_fren1='2.0-2.7', Q_fren08='0.99-1.13'), rows=rows))
for r in rows:
    print({k: round(v, 3) for k, v in r.items()})
