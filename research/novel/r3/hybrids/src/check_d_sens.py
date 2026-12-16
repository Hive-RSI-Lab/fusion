"""Sensitivity of hybrid D at its best 2 GW design point (results/hyb_D_parts/D_robust_2000MW.json), point held fixed:
channelled fraction fch, wave-loss share w_loss, adverse ion-transport exponent k_i, prompt alpha loss f_aloss, f_ren.
Gives the kill thresholds quoted in the README.  Writes results/check_D_sens.json."""
import json
import os
import numpy as np
import common as C
import hyb_d_qi as D

x0 = json.load(open(os.path.join(C.RES, 'hyb_D_parts', 'D_robust_2000MW.json')))['best_x']


def ev(x, nom, adv):
    X = {q: np.array([v], float) for q, v in x.items()}
    pn, pa = D.phys(X, nom), D.phys(X, adv)
    bn, held, _ = D.plant(X, pn, nom)
    ba, _, _ = D.plant(X, pa, adv, held)
    f = lambda d, k: round(float(np.ravel(d[k])[0]), 4)
    return dict(Qn=f(bn, 'Q_eng'), netn=f(bn, 'P_net'), Qa=f(ba, 'Q_eng'), neta=f(ba, 'P_net'), Pf=f(pn, 'Pf'))


out = dict(x0=x0, base=ev(x0, D.NOM, D.ADV))
out['fch'] = [dict(fch=v, **ev(dict(x0, fch=v), D.NOM, D.ADV)) for v in np.round(np.arange(0, 0.71, 0.025), 3)]
out['w_loss_both'] = [dict(w=v, **ev(x0, dict(D.NOM, w_loss=v), dict(D.ADV, w_loss=max(v, 0)))) for v in (0, .1, .2, .3, .5, .7, 1.0)]
out['k_i_adv'] = [dict(k_i=v, **ev(x0, D.NOM, dict(D.ADV, k_i=v))) for v in (0, .5, 1, 1.5, 2, 3)]
out['f_aloss_both'] = [dict(f=v, **ev(x0, dict(D.NOM, f_aloss=v), dict(D.ADV, f_aloss=v))) for v in (.02, .05, .1, .2, .3)]
out['f_ren_adv'] = [dict(f_ren=v, **ev(x0, D.NOM, dict(D.ADV, f_ren=v))) for v in (.6, .7, .8, .9, 1.0)]
out['f_ren_nom'] = [dict(f_ren=v, **ev(x0, dict(D.NOM, f_ren=v), D.ADV)) for v in (.8, .9, 1.0, 1.1)]
fq = [(r['fch'], r['Qn']) for r in out['fch']]
thr = next((a for a, q in fq if q >= 3), None)
out['fch_threshold_Qn3_fixed_point'] = thr
C.dump('check_D_sens.json', out)
print('base', out['base'], 'fch threshold for Qn>=3 at fixed point', thr)
for k in ('fch', 'w_loss_both', 'k_i_adv', 'f_aloss_both', 'f_ren_adv', 'f_ren_nom'):
    print(k, [tuple(r.values()) for r in out[k]][:30])
