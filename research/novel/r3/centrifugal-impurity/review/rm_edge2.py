"""Reviewer check, second probe beyond the Rm = 12 box edge: wider columns at Rm 13 and 14 (follows review/rm_edge.py)."""
import os, sys, json, itertools
import multiprocessing as MPR
HERE = os.path.dirname(os.path.abspath(__file__)); TRACK = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TRACK, 'code'))
import optimise as OPT
rec = [j for j in json.load(open(os.path.join(TRACK, 'results', 'realmix.json')))['jobs'] if j['job'] == '3.0|W|central|screened'][0]
loc, mix = rec['local'], dict(rec['imp'])
grid = [(loc['dens_scale'] * a, loc['width'] * b, Rm) for a, b, Rm in itertools.product((1.4, 1.7), (1.4, 1.6), (13.0, 14.0))]
def one(g):
    r, L = OPT.point(3e6, g[0], g[1], g[2], dict(imp=mix, pickup=True))
    return dict(s=g[0], w=g[1], Rm=g[2], Q_p=(L['Q_p'] if L else None), why=(None if L else ('invalid' if r else 'no solution / Te<3')),
                P_fus_kW_per_m=(L['P_fus'] / 20e3 if L else None))
if __name__ == '__main__':
    with MPR.get_context('fork').Pool(4) as p:
        out = p.map(one, grid)
    json.dump(out, open(os.path.join(HERE, 'results', 'rm_edge2.json'), 'w'), indent=1, default=float)
    for o in out: print(o)
