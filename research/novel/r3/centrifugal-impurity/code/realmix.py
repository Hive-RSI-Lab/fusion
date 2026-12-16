#!/usr/bin/env python3
"""Q_p of the centrifugal mirror with the REALISTIC impurity mix (round-3 decisive run).
Mix = measured light floor (LIGHT in sources.py; central = TMX C, N, O 0.4 % each) + the metal/insulator contents that
sources.py computes from sputtering and radial transport (results/sources.json 'matrix': wall x source knobs x transport).
For each mix: MCTrans++ with self-consistent T_e, He ash, dilution, radiation and pickup heating (mixpoint.solve),
first at the fixed geometry of the TMX optimum, then a 20-step local Nelder-Mead over (s, w, R_m) from it.
    python3 realmix.py list | run NAME... | collect      -> results/realmix.jsonl, results/realmix.json
Limit: the metal content is computed at the TMX optimum's operating point (CX flux, tau_i, profiles) and held fixed while
the geometry moves; the local search (20 steps) is a lower bound on the best Q_p for that mix (the full multi-start
optimum of the TMX mix is 4.22; the local search from it reproduces that value when nothing is added)."""
import os, sys, json, math, time
import optimise as O, critgrid as CG, mixpoint as MP

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(os.path.dirname(HERE), 'results')
JL = os.path.join(OUTD, 'realmix.jsonl')
KEEP_NUM = None


def mixes():
    src = json.load(open(os.path.join(OUTD, 'sources.json')))
    out = {}
    for V in ('3.0', '5.0'):
        out[f'{V}|tmx_only'] = dict(V=V, light='central', metals={}, note='TMX light floor + own ash, no wall metal')
        out[f'{V}|psp2'] = dict(V=V, light='high', metals={}, note='Z_eff 2.4 as measured on PSP-2')
        for m in src['V' + V]['matrix']:
            if m['sources'] == 'high' and m['transport'] not in ('screened',):
                continue
            if V == '5.0' and m['sources'] != 'central':
                continue
            out[f"{V}|{m['wall']}|{m['sources']}|{m['transport']}"] = dict(
                V=V, light='low' if m['sources'] == 'low' else 'central', metals=m['c'], unbounded=m['unbounded'],
                note='metals from sources.json matrix (steady, or 1 day of pile-up if unbounded)')
        # optimistic corner: four times below TMX light floor, low source knobs, screened transport
        for m in src['V' + V]['matrix']:
            if m['sources'] == 'low' and m['transport'] == 'screened' and V == '3.0':
                out[f"{V}|{m['wall']}|low|screened|lightTMX"] = dict(V=V, light='central', metals=m['c'], unbounded=m['unbounded'],
                                                                     note='low source knobs but the TMX light floor')
    return out, src['light']


def total(light, metals):
    d = dict(light)
    for k, v in metals.items():
        if k in MP.MASS:
            d[k] = d.get(k, 0.0) + v
    return d


def job(name):
    t = time.time()
    M, LIGHT = mixes()
    m = M[name]
    V = float(m['V']) * 1e6
    o = CG.opt_point('tmx', V)
    imp = total(LIGHT[m['light']], m['metals'])
    f, ze, _, rad = MP.mix(imp, o['Te_keV'])
    out = dict(job=name, V=V, light=m['light'], metals=m['metals'], imp=imp, zeff_no_ash_at_Te_opt=ze, f_fuel_no_ash=f,
               unbounded=m.get('unbounded', []), note=m['note'])
    if f <= 0.05 or ze > 6:
        out.update(Q_p_fixed=0.0, Q_p=0.0, collapse=True, why='fuel fully diluted / Z_eff > 6: no burning solution', seconds=round(time.time() - t))
        return out
    qf, rf = CG.q_fixed(V, o, imp)
    q, info = CG.q_local(V, o, imp, n=20)
    best = max(qf, q)
    row = None
    if best > 0:
        s, w, Rm = (o['dens_scale'], o['width'], o['Rm']) if qf >= q else (info['dens_scale'], info['width'], info['Rm'])
        r, L = O.point(V, s, w, Rm, dict(imp=imp, pickup=True))
        if r is not None:
            row = {k: v for k, v in r.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    out.update(Q_p_fixed=qf, Q_p_local=q, Q_p=best, local=info, row=row, collapse=False, seconds=round(time.time() - t))
    return out


def main():
    what = sys.argv[1]
    M, _ = mixes()
    if what == 'list':
        print(' '.join(M))
    elif what == 'run':
        from multiprocessing import Pool
        names = sys.argv[2:]
        with Pool(min(4, len(names))) as p:
            for d in p.imap_unordered(job, names):
                print(d['job'], d['Q_p'], d['seconds'], flush=True)
                with open(JL, 'a') as fh:
                    fh.write(json.dumps(d, default=float) + '\n')
    elif what == 'collect':
        last = {}
        for ln in open(JL):
            d = json.loads(ln)
            last[d['job']] = d
        json.dump(dict(missing=[k for k in M if k not in last], jobs=[last[k] for k in M if k in last]),
                  open(os.path.join(OUTD, 'realmix.json'), 'w'), indent=1, default=float)
        for k in M:
            if k in last:
                d = last[k]
                print(k, 'Zeff %.2f' % d['zeff_no_ash_at_Te_opt'], 'Qp %.3f' % d['Q_p'])


if __name__ == '__main__':
    main()
