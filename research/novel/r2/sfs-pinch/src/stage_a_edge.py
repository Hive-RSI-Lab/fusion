"""Edge check for Stage A (added with the second revision, 2026-12-15).
The main grid stops at tau = 10 us, t_sw = 10 us and ell = 5 m, and the floor-enforced FuZE optimum
sits on those edges. This reruns the same model (floor enforced, r = 0.6) out to 20 us and 10 m, to
show how much of the main grid's answer is a scan limit. Long pulses are studied properly, with the
plant ledger, in ../../r3/sfs-long-column. Writes results/stageA_edge.json; about 3 min of compute."""
import itertools, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import stage_a_qmap as A

RES = os.path.join(HERE, '..', 'results')
fdep = A.FdepTable(os.path.join(RES, 'stageB_fdep.json'))
AX = dict(I_pk=[4e6, 6e6, 8e6, 10e6], ell=[3., 4., 5., 7., 10.], tau=[3e-6, 10e-6, 20e-6],
          T_pk=[32., 48., 70.], t_sw=[3e-6, 10e-6, 20e-6])
g = np.array(list(itertools.product(*AX.values()))); n = len(g)
out = {}
for (lab, K), f, y in itertools.product((('fuze', A.K_FUZE), ('anchor', A.K_ANCH)), (0.2, 0.5), (1.0, 0.3, 0.15)):
    p = dict(I_pk=g[:, 0], ell=g[:, 1], tau=g[:, 2], T_pk=g[:, 3], t_sw=g[:, 4], f_end=np.full(n, f),
             yfac=np.full(n, y), K=np.full(n, K), sync_rj=np.ones(n, bool), clamp=np.ones(n, bool))
    acc = A.simulate(p, fdep)
    Q = np.ravel(A.ledger(acc, 0.6)[0])
    nA = g[:, 2] * np.sqrt(4 * g[:, 3] * A.P.KEV / (2.5 * 1.66053907e-27)) / acc['a_pk_ad']
    ok = (acc['fail'] == 0) & np.isfinite(Q) & (acc['Vpk'] <= 3e6)
    b = {}
    for tag, m in (('main_grid_edges', ok & (g[:, 0] <= 6e6) & (g[:, 1] <= 5) & (g[:, 2] <= 1.01e-5) & (g[:, 4] <= 1.01e-5) & (g[:, 3] <= 48)),
                   ('extended', ok)):
        if m.any():
            i = np.where(m)[0][np.argmax(Q[m])]
            b[tag] = dict(Q_r06=round(float(Q[i]), 3), I_MA=g[i, 0] / 1e6, ell_m=g[i, 1], tau_us=round(g[i, 2] * 1e6, 3),
                          T_keV=g[i, 3], t_sw_us=round(g[i, 4] * 1e6, 3), Vpk_MV=round(float(acc['Vpk'][i] / 1e6), 2),
                          flat_top_alfven_times=float(f'{nA[i]:.3g}'))
    out[f'{lab}_fend{f:g}_y{y:g}'] = b
    print(f'{lab}_fend{f:g}_y{y:g}', {k: (v['Q_r06'], v['ell_m'], v['tau_us']) for k, v in b.items()}, flush=True)
json.dump(dict(axes=AX, limit='Vpk <= 3 MV, r = 0.6, floor enforced', best=out), open(os.path.join(RES, 'stageA_edge.json'), 'w'), indent=1)
