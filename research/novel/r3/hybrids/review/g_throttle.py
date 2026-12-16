"""Reviewer's bracket: what if the PARENT could spend its own nominal central-cell surplus on its plugs?

In the track model the nominal central cell of every gate-passing tandem is over-ignited at the fixed T and phi_c = 4.4 T
(review/g_recompute.py, review/g_balance.py). The surplus is sent to the direct converter. A real parent with that surplus
would lower its confining potential: more end loss (which still reaches the converter) and a lower plug density, so less
plug power. The track model has no phi_c knob, so this script brackets the effect with the crudest rule: the parent's plug
power falls one-for-one with the nominal surplus it gives up (to_end = min(S0, P_ec), no wave, no wave loss). At the adverse
corner the parent gets nothing (S <= 0 there anyway). Compare with the hybrid (track case G_minP / G_robust).
This is an illustration of how much of G's edge the fixed-phi_c assumption can explain, not a plug model.
Usage: .envs/sys/bin/python research/novel/r3/hybrids/review/g_throttle.py  -> review/results/g_throttle.json
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'src'))
import hyb_g_tandem as G          # noqa: E402
import common as C                # noqa: E402


def make(mode):
    nom = dict(G.NOM, eps=1.0, w_loss=0.0)
    adv = dict(G.ADV, eps=0.0)
    def f(x):
        pn, pa = G.phys(x, nom), G.phys(x, adv)
        S0 = (1 - pn['fp']) * pn['Pa'] - (pn['Ptrap'] + pn['Pax'] + pn['Pbr'])        # nominal surplus before any channelling
        share = np.clip(np.minimum(S0, pn['Pec']), 0, None) / pn['Pa']                   # surplus used on the plugs
        xn = dict(x, eps=share)
        bn, held, e = G.plant(xn, pn, nom)
        ba, _, _ = G.plant(dict(x, eps=0 * share), pa, adv, held)
        ok = (pn['beta_p'] <= .5) & (e['nw'] <= 3.0) & (pn['Pf'] <= 5000.) & (x['Bch'] / x['Bc'] >= 3) & (pn['r_t'] <= .30)
        q = np.minimum(bn['Q_eng'] / 3, ba['Q_eng'])
        o = q if mode == 'robust' else np.where(q >= 1, 1 + 1000. / pn['Pf'], q)
        return np.where(ok, o, -np.inf), dict(Qn=bn['Q_eng'], netn=bn['P_net'], Qa=ba['Q_eng'], neta=ba['P_net'], Pf=pn['Pf'], Lt=pn['Lt'],
                                             S0=S0, Pec=pn['Pec'], used=share * pn['Pa'])
    return f


if __name__ == '__main__':
    out = {}
    for mode in ('minP', 'robust'):
        r = C.search(make(mode), G.SP)
        b = {q: float(np.asarray(v).ravel()[0]) for q, v in r['best_aux'].items()}
        out[f'parent_throttled_{mode}'] = dict(best=b, best_x={q: float(v) for q, v in r['best_x'].items()}, n_eval=r['n_eval'])
        print(f"parent_throttled_{mode:7s} Qn {b['Qn']:.2f} ({b['netn']:+.0f}) Qa {b['Qa']:.2f} ({b['neta']:+.0f}) Pf {b['Pf']:.0f} Lt {b['Lt']:.0f} "
              f"S0 {b['S0']:.0f} used {b['used']:.1f} Pec {b['Pec']:.1f}", flush=True)
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, 'results', 'g_throttle.json'), 'w'), indent=1)
