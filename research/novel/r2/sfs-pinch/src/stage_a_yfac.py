"""Stage A add-on: how far can the reactivity fall below the thermal Bennett value before the
kill / promote tests flip?  The FuZE benchmark (stage_a_bench.py) shows the 0-D model over-predicts
measured D-D yield by 7-300x at 200 kA and 60-10000x at 370 kA, so the reactivity multiplier
y (= yfac) is the least-known input.  Reduced grid around the floor (verdict) physics case:
radius floor = formation adiabat in every phase, floor heater charged; both adiabats (revised after review).
Writes results/stageA_yfac_scan.csv and results/stageA_yfac_threshold.json.  All numbers [N]."""
import json
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import stage_a_qmap as A  # noqa: E402
import stage_a_analysis as S  # noqa: E402

YF = [0.001, 0.003, 0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.3, 1.0]
AX = dict(A.AXES, tau=[3e-6, 10e-6], f_end=[0.1, 0.2, 0.5], t_sw=[5e-6, 10e-6], adiabat=['fuze', 'anchor'],
          sync=['rj'], clamp=[1], yfac=YF)


def crossing(x, y, level):
    """smallest x (log-interpolated) at which y >= level, y increasing in x."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    for i in range(1, len(x)):
        if y[i - 1] < level <= y[i]:
            f = (level - y[i - 1]) / (y[i] - y[i - 1])
            return float(np.exp(np.log(x[i - 1]) + f * (np.log(x[i]) - np.log(x[i - 1]))))
    return None if y[-1] < level else float(x[0])


PARTS = os.environ.get('SFS_PARTS', os.path.join(A.RES, 'parts'))
OUTK = ('Vpk', 'a_min', 'n_max', 'g_vA_max', 'burnup', 'fail', 'E_fus', 'fdep_eff', 'E_make', 'closure')


def scan(idx=None):
    """simulate the yfac grid (or the runs idx of it); return a DataFrame with a run-index column."""
    fd = A.FdepTable(os.path.join(A.RES, 'stageB_fdep.json'))
    p, cols = A.build_grid(AX)
    n = len(p['I_pk'])
    idx = np.arange(n) if idx is None else idx
    sub = {k: v[idx] for k, v in p.items()}
    acc = A.simulate(sub, fd)
    d = pd.DataFrame({k: np.asarray(cols[k], dtype=object)[idx] for k in AX})
    d.insert(0, 'run', idx)
    for k in OUTK:
        d[k] = acc[k]
    for r in (0.6, 0.8):
        d[f'Q_r{r:g}'] = A.ledger(acc, r)[0]
    d['Qfree_r0.6'] = A.ledger(acc, 0.6, charge=False)[0]
    return d, n


def main():
    """python stage_a_yfac.py              whole scan in one process
       python stage_a_yfac.py --part k/N   runs k, k+N, ... -> $SFS_PARTS/yfac_part<k>of<N>.csv
       python stage_a_yfac.py --merge N    join the parts, then the threshold analysis"""
    if len(sys.argv) > 2 and sys.argv[1] == '--part':
        k, N = (int(x) for x in sys.argv[2].split('/'))
        n = len(A.build_grid(AX)[0]['I_pk'])
        d, _ = scan(np.arange(n)[k::N])
        os.makedirs(PARTS, exist_ok=True)
        fn = os.path.join(PARTS, f'yfac_part{k}of{N}.csv')
        d.to_csv(fn + '.tmp', index=False, float_format='%.6g')
        os.replace(fn + '.tmp', fn)
        print(f'yfac part {k}/{N}: {len(d)} runs; fails {np.bincount(d.fail.astype(int), minlength=4).tolist()}')
        return
    if len(sys.argv) > 2 and sys.argv[1] == '--merge':
        N = int(sys.argv[2])
        n = len(A.build_grid(AX)[0]['I_pk'])
        d = pd.concat([pd.read_csv(os.path.join(PARTS, f'yfac_part{k}of{N}.csv')) for k in range(N)])
        d = d.sort_values('run').reset_index(drop=True)
        assert len(d) == n and (d.run.values == np.arange(n)).all(), 'missing or duplicate yfac runs'
    else:
        d, n = scan()
    d = d.drop(columns='run').infer_objects()
    d['valid'] = S.valid_mask(d)
    print('fails', d.fail.value_counts().to_dict(), 'max |closure| valid', float(d.loc[d.valid, 'closure'].abs().max()))
    d.to_csv(os.path.join(A.RES, 'stageA_yfac_scan.csv'), index=False, float_format='%.4g')
    v = d[d.valid]
    rows = []
    for (ad, fe, y), g in v.groupby(['adiabat', 'f_end', 'yfac']):
        p3 = g[g.Vpk <= 3e6]
        k = g[(g.tau <= 3.01e-6) & (g.Vpk <= 5e6)]
        l5 = p3[(p3.ell == 5.0) & (p3.tau <= 3.01e-6)]
        s075 = p3[p3.ell == 0.75]
        rows.append(dict(adiabat=ad, f_end=fe, yfac=y,
                         best_Q_r06_3MV_ell075=float(s075['Q_r0.6'].max()) if len(s075) else np.nan,
                         best_Q_r06_3MV=float(p3['Q_r0.6'].max()) if len(p3) else np.nan,
                         best_Qfree_r06_3MV=float(p3['Qfree_r0.6'].max()) if len(p3) else np.nan,
                         best_Q_r08_tau3_5MV=float(k['Q_r0.8'].max()) if len(k) else np.nan,
                         best_Q_r06_3MV_ell5=float(l5['Q_r0.6'].max()) if len(l5) else np.nan))
    t = pd.DataFrame(rows)
    out = {'grid': {k: [str(x) for x in vv] for k, vv in AX.items()}, 'n_runs': int(len(d)),
           'n_valid': int(d.valid.sum()), 'table': t.to_dict(orient='records'), 'thresholds': {}}
    for (ad, fe), g in t.groupby(['adiabat', 'f_end']):
        g = g.sort_values('yfac')
        out['thresholds'][f'{ad},f_end={fe:g}'] = dict(
            yfac_for_Q1_at_ell075=crossing(g.yfac, g.best_Q_r06_3MV_ell075, 1.0),
            yfac_for_kill_test_Q1_r08_tau3=crossing(g.yfac, g.best_Q_r08_tau3_5MV, 1.0),
            yfac_for_Q1_r06_3MV=crossing(g.yfac, g.best_Q_r06_3MV, 1.0),
            yfac_for_promote_Q1p5_r06_3MV=crossing(g.yfac, g.best_Q_r06_3MV, 1.5),
            yfac_for_Q1_at_ell5_tau3=crossing(g.yfac, g.best_Q_r06_3MV_ell5, 1.0))
    json.dump(out, open(os.path.join(A.RES, 'stageA_yfac_threshold.json'), 'w'), indent=1, default=float)
    print(t.round(3).to_string())
    print(json.dumps(out['thresholds'], indent=1))


if __name__ == '__main__':
    main()
