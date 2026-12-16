"""Reviewer check: is the track's local point for 3.0|W|central|screened a Q_p maximum at fixed impurity mix?
75-point grid around it (dens_scale x0.7-1.4, width x0.8-1.25, Rm 9/10.5/12), 4 processes, track solver (optimise.point).
Run: python3 review/local_grid.py   -> review/results/local_grid.json   (~3-6 min)"""
import os, sys, json, itertools
import multiprocessing as MPR
HERE = os.path.dirname(os.path.abspath(__file__)); TRACK = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TRACK, 'code'))
import optimise as OPT
rec = [j for j in json.load(open(os.path.join(TRACK, 'results', 'realmix.json')))['jobs'] if j['job'] == '3.0|W|central|screened'][0]
loc, mix = rec['local'], dict(rec['imp'])
grid = [(loc['dens_scale'] * a, loc['width'] * b, Rm) for a, b, Rm in
        itertools.product((0.7, 0.85, 1.0, 1.2, 1.4), (0.8, 0.9, 1.0, 1.1, 1.25), (9.0, loc['Rm'], 12.0))]
def one(g):
    r, L = OPT.point(3e6, g[0], g[1], g[2], dict(imp=mix, pickup=True))
    return dict(s=g[0], w=g[1], Rm=g[2], Q_p=(L['Q_p'] if L else None), valid=L is not None,
                P_fus_kW_per_m=(L['P_fus'] / 20e3 if L else None))
if __name__ == '__main__':
    with MPR.get_context('fork').Pool(4) as p:
        out = p.map(one, grid)
    ok = [o for o in out if o['Q_p'] is not None]
    best = max(ok, key=lambda o: o['Q_p']) if ok else None
    res = dict(local=loc, track_Q_p=rec['Q_p'], n=len(out), n_valid=len(ok), best=best,
               n_Qp_ge_4=sum(o['Q_p'] >= 4 for o in ok), points=out)
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, 'results', 'local_grid.json'), 'w'), indent=1, default=float)
    print('valid', len(ok), 'of', len(out), 'best', best, 'n>=4', res['n_Qp_ge_4'])
