"""Round-3 long-column scan on the floor-enforced model.

Sets (all: floor on in every phase, heater charged in the verdict ledger, RJ-limited synchrotron):
  main    ell 1-10 m x I_pk x tau x T_pk x t_sw x adiabat {fuze, anchor, meas} x end loss {f0.2, f0.51, v220}
          (formation on the adiabat, y = 1)
  yscan   adiabat {fuze, anchor} x y {0.3, 0.1}, end loss f0.51
  legacy  adiabat {fuze, anchor}, legacy formation (reviewer's runs), end loss f0.2 and f0.51
  extrap  adiabat {fuze, anchor}, end loss f0.51, f_dep extrapolated beyond the Stage B table (X > 5)
  r2grid  the reviewer's AXES_CAL grid at f_end 0.2, y 1, legacy formation (benchmark: l = 5 m, tau <= 3 us)

Usage: python scan.py --part k/N     -> $SCRATCH/scan_part<k>of<N>.csv   (runs k, k+N, ...)
       python scan.py --merge N      -> $SCRATCH/scan_all.csv.gz  and results/scan_summary.json, csv tables
"""
import csv
import gzip
import itertools
import json
import os
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402

SCR = os.environ.get('SFS_SCRATCH', os.path.join(M.ROOT, 'scratch'))

ELL = [1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0]
IPK = [0.5e6, 1e6, 1.5e6, 2e6, 3e6, 4e6, 6e6]
TAU = [1e-6, 2e-6, 3e-6, 5e-6, 10e-6]
TPK = [12.0, 16.0, 24.0, 32.0, 48.0]
TSW = [1e-6, 2e-6, 5e-6, 10e-6]
V_MEAS = 2.2e5          # FuZE-Q measured axial flow, ~500,000 mph ~ 220 km/s [M]
ENDLOSS = {'f0.2': (0.2, np.nan), 'f0.51': (0.51, np.nan), 'v220': (0.0, V_MEAS)}
R_LIST = [0.5, 0.6, 0.7, 0.8, 0.9]


def grid_rows():
    """list of (set, dict of scalar params)"""
    rows = []
    base = dict(sync='rj', clamp=1, form=1, yfac=1.0, c_imp=0.0)

    def prod(setname, **axes):
        keys = list(axes)
        for combo in itertools.product(*[axes[k] for k in keys]):
            d = dict(base)
            d.update(dict(zip(keys, combo)))
            d['set'] = setname
            rows.append(d)
    prod('main', ell=ELL, I_pk=IPK, tau=TAU, T_pk=TPK, t_sw=TSW, adiabat=['fuze', 'anchor', 'meas'],
         endloss=list(ENDLOSS))
    prod('yscan', ell=ELL, I_pk=IPK, tau=TAU, T_pk=TPK, t_sw=TSW, adiabat=['fuze', 'anchor'],
         endloss=['f0.51'], yfac=[0.3, 0.1])
    prod('legacy', ell=ELL, I_pk=IPK, tau=TAU, T_pk=TPK, t_sw=TSW, adiabat=['fuze', 'anchor'],
         endloss=['f0.2', 'f0.51'], form=[0])
    prod('extrap', ell=ELL, I_pk=IPK, tau=TAU, T_pk=TPK, t_sw=TSW, adiabat=['fuze', 'anchor'],
         endloss=['f0.51'])
    prod('r2grid', ell=[0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0], I_pk=[0.5e6, 0.75e6, 1e6, 1.5e6, 2e6, 3e6, 4e6, 6e6],
         tau=TAU, T_pk=TPK, t_sw=TSW, adiabat=['fuze', 'anchor'], endloss=['f0.2'], form=[0])
    return rows


def to_p(rows):
    p = {k: np.array([r[k] for r in rows], float) for k in ('I_pk', 'ell', 'tau', 'T_pk', 't_sw', 'yfac', 'form',
                                                          'c_imp')}
    p['f_end'] = np.array([ENDLOSS[r['endloss']][0] for r in rows])
    p['vz_abs'] = np.array([ENDLOSS[r['endloss']][1] for r in rows])
    p['K'] = np.array([M.K_BY_NAME[r['adiabat']] for r in rows])
    p['sync_rj'] = np.array([r['sync'] == 'rj' for r in rows])
    p['clamp'] = np.array([r['clamp'] == 1 for r in rows])
    return p


PARAMS = ['set', 'ell', 'I_pk', 'tau', 'T_pk', 't_sw', 'adiabat', 'endloss', 'yfac', 'form']
KEYS = ['E_src', 'E_conv', 'E_form', 'E_flow', 'E_make', 'E_fus', 'E_alpha_esc', 'E_brem', 'E_sync', 'E_end',
        'E_Rend', 'U_end', 'Vpk', 'a_min', 'a_pk_ad', 'a0', 'I0', 'n_max', 'g_vA_max', 'burnup', 'fdep_eff',
        'X_max', 'charge_C', 'closure', 'fail', 't_rise', 't_ramp']


def run_part(k, N):
    rows = grid_rows()
    idx = np.arange(len(rows))[k::N]
    out = []
    t0 = time.time()
    for extrap in (False, True):
        sel = [i for i in idx if (rows[i]['set'] == 'extrap') == extrap]
        if not sel:
            continue
        fd = M.FdepTable(extrap=extrap)
        p = to_p([rows[i] for i in sel])
        acc = M.simulate(p, fd)
        ok = M.valid(acc)
        QC = {r: M.ledger(acc, r, True) for r in R_LIST}
        QF = {r: M.ledger(acc, r, False) for r in R_LIST}
        for j, i in enumerate(sel):
            rec = [i] + [rows[i][x] for x in PARAMS] + [f'{acc[x][j]:.5g}' for x in KEYS] + [int(ok[j])]
            rec += [f'{QC[r][j]:.4g}' for r in R_LIST] + [f'{QF[r][j]:.4g}' for r in R_LIST]
            out.append(rec)
    out.sort(key=lambda x: x[0])
    os.makedirs(SCR, exist_ok=True)
    fn = os.path.join(SCR, f'scan_part{k}of{N}.csv')
    with open(fn + '.tmp', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header())
        w.writerows(out)
    os.replace(fn + '.tmp', fn)
    print(f'part {k}/{N}: {len(out)} runs in {time.time() - t0:.0f} s')


def header():
    return (['run'] + PARAMS + KEYS + ['valid'] + [f'QC_r{r:g}' for r in R_LIST] + [f'QF_r{r:g}' for r in R_LIST])


def merge(N):
    allrows = []
    for k in range(N):
        with open(os.path.join(SCR, f'scan_part{k}of{N}.csv')) as f:
            rd = csv.reader(f)
            next(rd)
            allrows += list(rd)
    allrows.sort(key=lambda x: int(x[0]))
    assert [int(r[0]) for r in allrows] == list(range(len(grid_rows()))), 'parts incomplete'
    with gzip.open(os.path.join(SCR, 'scan_all.csv.gz'), 'wt', newline='') as f:
        w = csv.writer(f)
        w.writerow(header())
        w.writerows(allrows)
    print('merged', len(allrows), 'runs ->', os.path.join(SCR, 'scan_all.csv.gz'))


if __name__ == '__main__':
    if '--part' in sys.argv:
        k, N = (int(x) for x in sys.argv[sys.argv.index('--part') + 1].split('/'))
        run_part(k, N)
    elif '--merge' in sys.argv:
        merge(int(sys.argv[sys.argv.index('--merge') + 1]))
    else:
        print(len(grid_rows()), 'runs in the grid')
