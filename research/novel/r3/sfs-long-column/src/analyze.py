"""Summarise the merged scan: best Q_eng (r2 ledger, floor charged) per column length, adiabat and end-loss
case; kill / promote test; reviewer-grid benchmark. Writes results/scan_summary.json and results/*.csv."""
import csv
import gzip
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
from scan import SCR  # noqa: E402

V_MAX = 3e6
STR = ['set', 'adiabat', 'endloss']


def load():
    with gzip.open(os.path.join(SCR, 'scan_all.csv.gz'), 'rt') as f:
        rd = csv.reader(f)
        hdr = next(rd)
        rows = list(rd)
    d = {}
    for j, h in enumerate(hdr):
        col = [r[j] for r in rows]
        d[h] = np.array(col) if h in STR else np.array(col, float)
    d['ok'] = (d['valid'] > 0.5) & (d['Vpk'] <= V_MAX)
    return d


def best(d, m, q):
    """index of the best valid run inside mask m for column q (None if no valid run)."""
    mm = m & d['ok']
    if not mm.any():
        return None
    idx = np.where(mm)[0]
    return int(idx[np.argmax(d[q][idx])])


def desc(d, i, extra=()):
    if i is None:
        return None
    o = {'I_MA': d['I_pk'][i] / 1e6, 'ell_m': d['ell'][i], 'tau_us': round(d['tau'][i] * 1e6, 3),
         'T_pk_keV': d['T_pk'][i], 't_sw_us': round(d['t_sw'][i] * 1e6, 3), 'Vpk_MV': round(d['Vpk'][i] / 1e6, 3),
         'a_min_um': round(d['a_min'][i] * 1e6, 1), 'fdep_eff': round(d['fdep_eff'][i], 3),
         'X_max': round(d['X_max'][i], 2), 'burnup': round(d['burnup'][i], 4), 'E_fus_MJ': round(d['E_fus'][i] / 1e6, 3),
         'E_src_MJ': round(d['E_src'][i] / 1e6, 3), 'E_conv_MJ': round(d['E_conv'][i] / 1e6, 3),
         'E_make_MJ': round(d['E_make'][i] / 1e6, 3), 'E_end_MJ': round(d['E_end'][i] / 1e6, 3),
         'charge_C': round(d['charge_C'][i], 2), 'run': int(d['run'][i])}
    for q in extra:
        o[q] = round(float(d[q][i]), 3)
    return o


def main():
    d = load()
    S = {}
    QS = ['QC_r0.5', 'QC_r0.6', 'QC_r0.7', 'QC_r0.8', 'QC_r0.9', 'QF_r0.8']
    ells = sorted(set(d['ell'][d['set'] == 'main']))
    short = d['tau'] <= 3e-6 * (1 + 1e-9)

    # ---- reviewer-grid benchmark (r2 REVIEW.md: l = 5 m, tau <= 3 us: 0.97 FuZE, 2.03 anchor; l = 0.75 m any
    #      tau: 0.76 / 3.0; r = 0.6, floor charged, y = 1, f_end 0.2, Vpk <= 3 MV, valid) ----
    g = d['set'] == 'r2grid'
    bm = {}
    for adb, ref5, ref075 in (('fuze', 0.97, 0.76), ('anchor', 2.03, 3.0)):
        m = g & (d['adiabat'] == adb)
        i5 = best(d, m & (d['ell'] == 5.0) & short, 'QC_r0.6')
        i0 = best(d, m & (d['ell'] == 0.75), 'QC_r0.6')
        bm[adb] = {'ell5_tau_le3us_r3': round(d['QC_r0.6'][i5], 3), 'ell5_tau_le3us_r2_review': ref5,
                   'ell0.75_r3': round(d['QC_r0.6'][i0], 3), 'ell0.75_r2_review': ref075,
                   'point_ell5': desc(d, i5), 'point_ell0.75': desc(d, i0)}
    S['bench_r2grid'] = bm

    # ---- best per ell ----
    rows = []
    sets = [('main', 1.0, 'clip'), ('legacy', 1.0, 'clip'), ('yscan', 0.3, 'clip'), ('yscan', 0.1, 'clip'),
            ('extrap', 1.0, 'extrap')]
    for st, y, fdm in sets:
        ms = (d['set'] == st) & (d['yfac'] == y)
        for adb in ('fuze', 'anchor', 'meas'):
            for el in ('f0.2', 'f0.51', 'v220'):
                m0 = ms & (d['adiabat'] == adb) & (d['endloss'] == el)
                if not m0.any():
                    continue
                for ell in ells:
                    m1 = m0 & (d['ell'] == ell)
                    rec = {'set': st, 'yfac': y, 'fdep': fdm, 'adiabat': adb, 'endloss': el, 'ell': ell,
                           'n_runs': int(m1.sum()), 'n_valid': int((m1 & d['ok']).sum())}
                    for q in QS:
                        i = best(d, m1, q)
                        rec[q] = None if i is None else round(d[q][i], 3)
                        i = best(d, m1 & short, q)
                        rec[q + '_tau3'] = None if i is None else round(d[q][i], 3)
                    rows.append(rec)
    with open(os.path.join(M.RES, 'best_by_ell.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # ---- overall best per case and the kill / promote tests at r = 0.8 ----
    cases = {}
    for st, y, fdm in sets:
        ms = (d['set'] == st) & (d['yfac'] == y)
        for adb in ('fuze', 'anchor', 'meas'):
            for el in ('f0.2', 'f0.51', 'v220'):
                m0 = ms & (d['adiabat'] == adb) & (d['endloss'] == el)
                if not m0.any():
                    continue
                key = f'{st}|y{y:g}|{adb}|{el}'
                c = {}
                for q in QS:
                    i = best(d, m0, q)
                    c[q] = None if i is None else round(d[q][i], 3)
                    i3 = best(d, m0 & short, q)
                    c[q + '_tau3'] = None if i3 is None else round(d[q][i3], 3)
                c['best_r0.8'] = desc(d, best(d, m0, 'QC_r0.8'), extra=QS)
                c['best_r0.8_tau3'] = desc(d, best(d, m0 & short, 'QC_r0.8'), extra=QS)
                cases[key] = c
    S['cases'] = cases

    def q8(adb, el, st='main', y=1.0):
        return cases.get(f'{st}|y{y:g}|{adb}|{el}', {}).get('QC_r0.8')

    kill = {}
    for el in ('f0.2', 'f0.51', 'v220'):
        kill[el] = {'fuze': q8('fuze', el), 'anchor': q8('anchor', el), 'meas': q8('meas', el),
                    'killed_both_below_1': bool((q8('fuze', el) or 0) < 1 and (q8('anchor', el) or 0) < 1),
                    'promote_fuze_ge_1.5': bool((q8('fuze', el) or 0) >= 1.5)}
    S['kill_test_r0.8_all_ell_le_10m'] = kill

    # ---- the Q at which ell is best, r-dependence ----
    S['ells'] = ells
    json.dump(S, open(os.path.join(M.RES, 'scan_summary.json'), 'w'), indent=1, default=lambda o: o.item())
    print(json.dumps({'bench_r2grid': {k: {kk: v for kk, v in bm[k].items() if not kk.startswith('point')}
                                       for k in bm}, 'kill': kill}, indent=1))
    for k, c in cases.items():
        print(k, {q: c[q] for q in ('QC_r0.6', 'QC_r0.8', 'QC_r0.8_tau3', 'QF_r0.8', 'QC_r0.9')},
              (c['best_r0.8'] or {}).get('ell_m'), (c['best_r0.8'] or {}).get('I_MA'))


if __name__ == '__main__':
    main()
