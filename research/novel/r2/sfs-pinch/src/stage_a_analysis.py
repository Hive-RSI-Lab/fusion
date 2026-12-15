"""Stage A analysis: validity filter, kill/promote tests, Q_eng maps, sensitivity reruns.
Reads results/stageA_runs.csv (from stage_a_qmap.py); writes results/stageA_*.{json,csv}."""
import json
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import stage_a_qmap as A  # noqa: E402

RES = A.RES
R_LIST = A.R_LIST

# validity of the 0-D quasi-static Bennett model [N]
VALID = dict(a_min_m=10e-6, n_max=1e28, g_vA_flat=0.3, burnup=0.5)

CASES = {
    # collapse fork (round-1 model, NOT the verdict model after review): losses at fixed N may contract
    # the column below its formation adiabat (Pease-Braginskii-like), up to ~9x in radius
    'collapse_optimistic': dict(f_end=0.1, sync='rj', adiabat='anchor', clamp=0, yfac=1.0),
    'collapse_nominal': dict(f_end=0.2, sync='rj', adiabat='fuze', clamp=0, yfac=1.0),
    'collapse_nominal_anchor': dict(f_end=0.2, sync='rj', adiabat='anchor', clamp=0, yfac=1.0),
    'collapse_measured_flow': dict(f_end=0.5, sync='rj', adiabat='fuze', clamp=0, yfac=1.0),
    'collapse_pessimistic': dict(f_end=0.5, sync='thin', adiabat='fuze', clamp=0, yfac=1.0),
    # floor (verdict model): a >= formation adiabat a_ad(I) in every phase, floor heater charged to the driver
    'floor_nominal': dict(f_end=0.2, sync='rj', adiabat='fuze', clamp=1, yfac=1.0),
    'floor_anchor': dict(f_end=0.2, sync='rj', adiabat='anchor', clamp=1, yfac=1.0),
    'floor_optimistic': dict(f_end=0.1, sync='rj', adiabat='anchor', clamp=1, yfac=1.0),
    'floor_low_flow': dict(f_end=0.1, sync='rj', adiabat='fuze', clamp=1, yfac=1.0),
    'floor_measured_flow': dict(f_end=0.5, sync='rj', adiabat='fuze', clamp=1, yfac=1.0),
    # floor + reactivity scaled by y (FuZE yield benchmark: y ~ 0.003-0.15 at 200 kA, < 0.001 at 370 kA)
    'floor_y0.3': dict(f_end=0.2, sync='rj', adiabat='fuze', clamp=1, yfac=0.3),
    'floor_y0.15': dict(f_end=0.2, sync='rj', adiabat='fuze', clamp=1, yfac=0.15),
    'floor_y0.03': dict(f_end=0.2, sync='rj', adiabat='fuze', clamp=1, yfac=0.03),
    'floor_anchor_y0.3': dict(f_end=0.2, sync='rj', adiabat='anchor', clamp=1, yfac=0.3),
    'floor_anchor_y0.15': dict(f_end=0.2, sync='rj', adiabat='anchor', clamp=1, yfac=0.15),
    'floor_anchor_y0.03': dict(f_end=0.2, sync='rj', adiabat='anchor', clamp=1, yfac=0.03),
}
# verdict case: floor enforced, heater charged, FuZE-derived adiabat, Bennett-ideal reactivity (y = 1).
# y = 1 is an upper end: the verdicts are stated over y (and the adiabat) in the README.
VERDICT_CASE = 'floor_nominal'


def case_sel(d, c):
    m = d.valid.copy()
    for k, v in c.items():
        m &= (d[k] == v) if isinstance(v, str) else np.isclose(d[k].astype(float), v)
    return d[m]


def valid_mask(d):
    return ((d.fail == 0) & (d.a_min >= VALID['a_min_m']) & (d.n_max <= VALID['n_max'])
            & (d.g_vA_max <= VALID['g_vA_flat']) & (d.burnup <= VALID['burnup']))


def best(df, col):
    if len(df) == 0:
        return None
    k = df[col].idxmax()
    return df.loc[k]


def row_summary(r, qcol):
    if r is None:
        return None
    keys = ['I_pk', 'ell', 'tau', 'T_pk', 'f_end', 't_sw', 'adiabat', 'sync', 'Vpk', 'E_src', 'E_conv', 'E_fus',
            'fdep_eff', 'a_min', 'n_max', 'burnup', 'g_vA_max', 'closure', 'clamp', 'yfac', 'E_end', 'E_alpha_esc',
            'E_Rend', 'V_rec', 't_ramp', 'E_make', 'a_pk_ad', 'E_fus_flat']
    out = {k: (r[k] if isinstance(r[k], str) else float(r[k])) for k in keys}
    out['Q'] = float(r[qcol])
    fcol = qcol.replace('Qnet', 'Qfree') if qcol.startswith('Qnet') else qcol.replace('Q_', 'Qfree_')
    if fcol in r.index:
        out['Q_free_heater'] = float(r[fcol])
    return out


def main():
    d = pd.read_csv(os.path.join(RES, 'stageA_runs.csv'))
    d['valid'] = valid_mask(d)
    summ = {'n_runs': int(len(d)), 'n_valid': int(d.valid.sum()), 'validity': VALID,
            'fail_counts': d.fail.value_counts().to_dict(),
            'max_abs_closure_valid': float(d.loc[d.valid, 'closure'].abs().max()),
            'cases': {}}
    summ['fail_counts'] = {str(k): int(v) for k, v in summ['fail_counts'].items()}
    maps = []
    for cname, c in CASES.items():
        sel = case_sel(d, c)
        cs = {}
        # kill test: any Q>=1 with ell<=5, r<=0.8, tau<=3us ?
        k = sel[(sel.ell <= 5.0) & (sel.tau <= 3.01e-6)]
        q08 = k['Q_r0.8']
        cs['kill_A_any_Q_ge_1_r0.8_tau3'] = bool((q08 >= 1).any())
        cs['kill_B_any_Q_ge_1_below_5MV'] = bool(((q08 >= 1) & (k.Vpk <= 5e6)).any())
        cs['best_r0.8_tau3'] = row_summary(best(k, 'Q_r0.8'), 'Q_r0.8')
        p = sel[(sel.Vpk <= 3e6)]
        cs['promote_Q_ge_1.5_r0.6_3MV'] = bool((p['Q_r0.6'] >= 1.5).any())
        cs['best_r0.6_3MV'] = row_summary(best(p, 'Q_r0.6'), 'Q_r0.6')
        p3 = p[p.tau <= 3.01e-6]
        cs['best_r0.6_3MV_tau3'] = row_summary(best(p3, 'Q_r0.6'), 'Q_r0.6')
        cs['best_r0_3MV'] = row_summary(best(p, 'Q_r0'), 'Q_r0')
        cs['best_net_r0.6_3MV'] = row_summary(best(p, 'Qnet_r0.6'), 'Qnet_r0.6')
        # the two concepts in the verdict table
        cs['best_short_ell0.75_r0.6_3MV'] = row_summary(best(p[p.ell == 0.75], 'Q_r0.6'), 'Q_r0.6')
        cs['short_1.5MA_ell0.75_r0.6_3MV'] = row_summary(
            best(p[(p.ell == 0.75) & np.isclose(p.I_pk, 1.5e6)], 'Q_r0.6'), 'Q_r0.6')
        cs['best_long_ell5_tau3_r0.6_3MV'] = row_summary(best(p3[p3.ell == 5.0], 'Q_r0.6'), 'Q_r0.6')
        cs['best_long_ell3to5_r0.6_3MV'] = row_summary(best(p[p.ell >= 3.0], 'Q_r0.6'), 'Q_r0.6')
        cs['best_free_heater_r0.6_3MV'] = row_summary(best(p, 'Qfree_r0.6'), 'Qfree_r0.6')
        cs['n_points'] = int(len(sel))
        cs['n_Q_ge_1.5_r0.6_3MV'] = int((p['Q_r0.6'] >= 1.5).sum())
        summ['cases'][cname] = cs
        # map: Q_eng(I, ell, tau, r) maximised over T_pk, t_sw at Vpk<=3MV and <=5MV
        for vmax in (3e6, 5e6):
            s2 = sel[sel.Vpk <= vmax]
            for r in R_LIST:
                g = s2.groupby(['I_pk', 'ell', 'tau'])[f'Q_r{r:g}'].max().reset_index()
                g = g.rename(columns={f'Q_r{r:g}': 'Q_eng'})
                g['r'] = r; g['Vmax_MV'] = vmax / 1e6; g['case'] = cname
                maps.append(g)
    m = pd.concat(maps)
    m.to_csv(os.path.join(RES, 'stageA_qmap.csv'), index=False, float_format='%.4g')
    # compact pivot for the README: nominal, r=0.6, <=3MV, best over tau<=3us
    piv = {}
    for cname in CASES:
        mm = m[(m.case == cname) & (m.r == 0.6) & (m.Vmax_MV == 3) & (m.tau <= 3.01e-6)]
        pv = mm.groupby(['I_pk', 'ell']).Q_eng.max().unstack('ell')
        piv[cname] = {f'{int(i / 1e3)}kA': {f'{l:g}m': (None if np.isnan(v) else round(float(v), 3))
                                             for l, v in pv.loc[i].items()} for i in pv.index}
        mm = m[(m.case == cname) & (m.Vmax_MV == 3) & (m.tau <= 3.01e-6)]
        pr = mm.groupby(['r']).Q_eng.max()
        piv[cname + '_vs_r'] = {f'{r:g}': round(float(v), 3) for r, v in pr.items()}
        mm = m[(m.case == cname) & (m.Vmax_MV == 3) & (m.r == 0.6)]
        pt = mm.groupby(['tau']).Q_eng.max()
        piv[cname + '_vs_tau'] = {f'{t * 1e6:g}us': round(float(v), 3) for t, v in pt.items()}
    summ['pivots'] = piv
    # f_end sweep at nominal sync/adiabat, best over everything else at <=3MV, r=0.6
    fe = {}
    for (fend, sync, ad, cl, yf), g in d[d.valid & (d.Vpk <= 3e6)].groupby(['f_end', 'sync', 'adiabat', 'clamp', 'yfac']):
        fe[f'f_end={fend:g},{sync},{ad},clamp={cl},yfac={yf:g}'] = round(float(g['Q_r0.6'].max()), 3)
    summ['best_Q_r0.6_3MV_by_physics'] = fe
    # how much do the validity cuts matter
    d3 = d[(d.Vpk <= 3e6)]
    summ['best_Q_r0.6_3MV_including_invalid'] = float(d3['Q_r0.6'].max())
    summ['verdict_case'] = VERDICT_CASE
    json.dump(summ, open(os.path.join(RES, 'stageA_summary.json'), 'w'), indent=1, default=float)
    # ---------------- sensitivity reruns around the nominal best point ----------------
    nb = summ['cases'][VERDICT_CASE]['best_r0.6_3MV']
    sens = []
    if nb is not None:
        base = dict(I_pk=nb['I_pk'], ell=nb['ell'], tau=nb['tau'], T_pk=nb['T_pk'], f_end=nb['f_end'],
                    t_sw=nb['t_sw'])
        fd = A.FdepTable(os.path.join(RES, 'stageB_fdep.json'))

        def run(label, fdep_override=np.nan, **glob):
            yf = glob.pop('yfac', None)
            fe = glob.pop('f_end', None)
            old = {k: getattr(A, k) for k in glob}
            for k, v in glob.items():
                setattr(A, k, v)
            p = {k: np.array([v], float) for k, v in base.items()}
            if fe is not None:
                p['f_end'] = np.array([fe], float)
            vc = CASES[VERDICT_CASE]
            p['K'] = np.array([A.K_FUZE if vc['adiabat'] == 'fuze' else A.K_ANCH]); p['sync_rj'] = np.array([True])
            p['clamp'] = np.array([bool(vc['clamp'])]); p['yfac'] = np.array([float(vc['yfac'] if yf is None else yf)])
            p['fdep_override'] = np.array([fdep_override])
            acc = A.simulate(p, fd)
            out = {'case': label, 'Vpk_MV': float(acc['Vpk'][0] / 1e6), 'a_min_um': float(acc['a_min'][0] * 1e6),
                   'a_pk_ad_um': float(acc['a_pk_ad'][0] * 1e6), 'E_make_MJ': float(acc['E_make'][0] / 1e6),
                   'E_src_MJ': float(acc['E_src'][0] / 1e6), 'g_vA_max': float(acc['g_vA_max'][0]),
                   'n_max': float(acc['n_max'][0]), 'E_fus_MJ': float(acc['E_fus'][0] / 1e6),
                   'fdep_eff': float(acc['fdep_eff'][0]), 'fail': int(acc['fail'][0])}
            for r in (0.0, 0.6, 0.8):
                out[f'Q_r{r:g}'] = float(A.ledger(acc, r)[0][0])
            out['Qfree_r0.6'] = float(A.ledger(acc, 0.6, charge=False)[0][0])
            for k, v in old.items():
                setattr(A, k, v)
            sens.append(out)
        run('baseline')
        run('L_ext=10nH', L_EXT=10e-9); run('L_ext=50nH', L_EXT=50e-9)
        run('b=2cm', B_WALL=0.02); run('b=10cm', B_WALL=0.10)
        run('R_ext=1mOhm', R_EXT=1e-3)
        run('eta_th=0.33', ETA_TH=0.33); run('eta_th=0.45', ETA_TH=0.45)
        run('eta_ch=0.8', ETA_CH=0.8)
        run('f_aux=0.10', F_AUX=0.10)
        run('I0=0.05Ipk', I0_FRAC=0.05); run('I0=0.2Ipk', I0_FRAC=0.2)
        run('f_dep=0 (all alphas escape)', fdep_override=0.0)
        run('f_dep=1 (all deposited)', fdep_override=1.0)
        run('f_dep=0.5', fdep_override=0.5)
        run('yield x0.15 (FuZE calibration)', yfac=0.15)
        run('yield x0.03 (FuZE calibration)', yfac=0.03)
        run('f_end=0.1', f_end=0.1); run('f_end=0.5', f_end=0.5)
    pd.DataFrame(sens).to_csv(os.path.join(RES, 'stageA_sensitivity.csv'), index=False, float_format='%.4g')
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if not kk.startswith('best')} for k, v in summ['cases'].items()}, indent=1))
    for k, v in summ['cases'].items():
        print(k, 'best r0.6 3MV:', v['best_r0.6_3MV'])
    print(pd.DataFrame(sens).to_string())


if __name__ == '__main__':
    main()
