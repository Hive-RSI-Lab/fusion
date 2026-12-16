"""Brute force for hybrids A and B.  Usage: run_ab.py [--quick]"""
import itertools
import json
import os
import sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import model as M      # noqa: E402
import common as C     # noqa: E402
import ledger as L     # noqa: E402

QUICK = '--quick' in sys.argv
SP = lambda Vmax: C.Space([('V', 1e6, Vmax), ('Bt', 12, 25), ('Rm', 4, 12), ('s', 0.02, 4, 'log'), ('w', 0.05, 0.9, 'log'),
                           ('gap', 0.4, 3.0), ('aux', 0, 20), ('eps', 0, 0.8), ('L', 15, 150, 'log')])
G = {}


def _one(a):
    x, nom, adv, mode = a
    s, pn, pa, r, ra = M.evaluate(x, nom, adv if mode != 'nomonly' else None)
    if pn is None:
        return (-np.inf,) + (0.0,) * 9
    pa = pa or dict(Q=np.nan, net=np.nan)
    obj = {'robust': s, 'nomonly': pn['Q']}[mode]
    return obj, pn['Q'], pn['net'], pa['Q'], pa['net'], pn['Qp'], pn['P_fus'], pn['house'], r['Mach'], r['Ti_keV']


KEYS = ['Qn', 'netn', 'Qa', 'neta', 'Qp', 'P_fus', 'house', 'Mach', 'Ti']


def opt(pool, Vmax, nom, adv, mode, seed=1):
    sp = SP(Vmax)

    def f(d):
        n = len(d['V'])
        rows = pool.map(_one, [({k: float(d[k][i]) for k in d}, nom, adv, mode) for i in range(n)], chunksize=8)
        a = np.array(rows, float)
        return a[:, 0], {k: a[:, i + 1] for i, k in enumerate(KEYS)}
    kw = dict(n_lhs=300, top=4, gens=4, lam=10, polish=False) if QUICK else dict(n_lhs=2500, top=6, gens=14, lam=20, polish=False)
    r = C.search(f, sp, seed=seed, **kw)
    r['spearman'] = C.spearman(sp, r.pop('U'), r.pop('O'))
    r.pop('best_u')
    return r


if __name__ == '__main__':
    out = {}
    with Pool(4) as pool:
        cases = {
            # name: (Vmax, nominal, adverse, mode)
            'A_robust_3MV': (3e6, M.NOM, M.ADV, 'robust'),
            'A_nominal_3MV': (3e6, M.NOM, M.ADV, 'nomonly'),
            'A_robust_3MV_M1.59': (3e6, dict(M.NOM, M_n=1.59), M.ADV, 'robust'),
            'A_robust_5MV': (5e6, M.NOM, M.ADV, 'robust'),
            'parent_3MV_eps0_clean': (3e6, dict(M.NOM, eps_cap=0.0), dict(M.ADV, eps_cap=0.0), 'nomonly'),
            'A_nominal_3MV_O3': (3e6, dict(M.NOM, imp='O3'), M.ADV, 'nomonly'),
            'A_nominal_3MV_Ar3': (3e6, dict(M.NOM, imp='Ar3'), M.ADV, 'nomonly'),
            'A_nominal_3MV_clean_pickup': (3e6, dict(M.NOM, pickup=1), M.ADV, 'nomonly'),
        }
        for e in (0.2, 0.5, 0.65, 0.8):
            cases[f'A_nominal_3MV_eps{e}'] = (3e6, dict(M.NOM, eps_cap=e), M.ADV, 'nomonly')
        for name, (Vm, nom, adv, mode) in cases.items():
            r = opt(pool, Vm, nom, adv, mode)
            if mode == 'nomonly' and np.isfinite(r['best_obj']):      # adverse corner of the nominal-best machine
                s, pn, pa, a, b = M.evaluate(r['best_x'], nom, adv)
                r['best_aux'].update(Qa=pa['Q'], neta=pa['net'])
            out[name] = dict(Vmax=Vm, nominal=nom, adverse=adv, mode=mode, **r)
            b = r['best_aux']
            print(f"{name:30s} Qn {b['Qn']:.2f} net {b['netn']:.0f} | Qa {b['Qa']:.2f} net {b['neta']:.0f} | Qp {b['Qp']:.2f} Pf {b['P_fus']:.0f} house {b['house']:.0f} "
                  f"| {({k: round(v, 3) if v < 1e4 else round(v / 1e6, 2) for k, v in r['best_x'].items()})} n={r['n_eval']}", flush=True)
            C.dump('hyb_A.json', out)
        # Hybrid B on the parent's best states and on an LHS of states
        sp = SP(3e6)
        from scipy.stats import qmc
        n = 400 if QUICK else 4000
        X = sp.dict(sp.x(qmc.LatinHypercube(d=sp.d, seed=5).random(n)))
        args = [({k: float(X[k][i]) for k in X}) for i in range(n)]
        st = pool.starmap(M.point, [(x['V'], x['Bt'], x['Rm'], x['s'], x['w'], x['gap'], x['aux'], 0.0, 'O15') for x in args], chunksize=8)
    bx = out['parent_3MV_eps0_clean']['best_x']
    args.append(bx)
    st.append(M.point(bx['V'], bx['Bt'], bx['Rm'], bx['s'], bx['w'], bx['gap'], bx['aux'], 0.0, 'O15'))
    best = None
    ngain = nval = nev = nbeat = 0
    for x, r in zip(args, st):
        if r is None or not r['valid']:
            continue
        nval += 1
        base = M.rotating_endcell(r, 1.0, 0.0, 10.0)
        q0 = base['P_fus'] / (base['P_drive'] + base['P_aux'])
        gain = False
        qe = {}
        for F, Lc in itertools.product((1.0, 1.05, 1.1, 1.2, 1.35, 1.5, 2, 3), (0, 20, 50, 100, 150)):
            nev += 1
            s = M.rotating_endcell(r, F, Lc, 10.0)
            q = s['P_fus'] / (s['P_drive'] + s['P_aux'])
            rc = x['gap'] + x['w'] + 1.25
            Pth = L.thermal(s['P_fus'], s['P_aux'], 1.2, s['P_drive'])
            h = L.house(s['P_fus'], Pth, L.footprint_linear(Lc + 20, rc), L.cold_solenoid(rc, Lc + 14) / L.COLD_REF)
            b = L.balance(s['P_fus'], s['P_aux'], 0.5, h, P_drv_elec=s['P_drive'] / 0.9, P_extra_th=s['P_drive'])
            qe[F, Lc] = float(b['Q_eng'])
            if F > 1 and q > 1.02 * q0:
                gain = True
            if best is None or b['Q_eng'] > best['Q_eng']:
                best = dict(Q_eng=float(b['Q_eng']), net=float(b['P_net']), F=F, Lc=Lc, Qp=q, Qp_endcell_alone=q0, P_fus=s['P_fus'],
                            n_ratio=s['n_ratio'], W_over_T=s['W_over_T'], x=x)
            if F > 1 and Lc > 0 and (best.get('F>1') is None or b['Q_eng'] > best['F>1']['Q_eng']):
                best['F>1'] = dict(Q_eng=float(b['Q_eng']), net=float(b['P_net']), F=F, Lc=Lc, Qp=q, Qp0=q0, n_ratio=s['n_ratio'], x=x)
        ngain += gain
        nbeat += any(qe[F, Lc] > 1.001 * qe[1.0, Lc] for F, Lc in qe if F > 1 and Lc > 0)
    f1 = best.get('F>1')
    C.dump('hyb_B.json', dict(n_states_valid=nval, n_evaluations=nev, states_where_F_above_1_raises_Qp_over_endcell_alone=ngain,
                             states_where_F_above_1_beats_plain_rotating_mirror_same_length=nbeat, best=best))
    print('B', json.dumps(best)[:700], 'gain', ngain, 'beats plain', nbeat, '/', nval)
