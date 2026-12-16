"""Cross-check against the round-2 track's own floor-enforced revision (r2/sfs-pinch src/stage_a_edge.py,
results/stageA_edge.json): FuZE floor, f_end 0.2, ideal reactivity (y = 1), r = 0.6, Vpk <= 3 MV.
  r2 reports Q 1.215 at 6 MA, 4 m, tau 10 us, 48 keV, t_sw 10 us, and 1.83 at 6 MA, 7 m, tau 20 us, t_sw 20 us.
Each point is run three ways:
  (a) the round-2 code itself (verbatim snapshot stage_a_qmap_r2_snapshot.py), r2 settings;
  (b) this track's model.py, r2 settings (same physics; shows the copy is faithful at these points);
  (c) this track's verdict settings, one change at a time: r 0.8, f_end 0.51 (measured flow over v_A at 1 keV),
      the reviewer's validity cuts, then the plant ledger (wall-plug 0.5, house loads, 100 MWe target).
Writes results/crosscheck.json."""
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import model as M  # noqa: E402
import layers as Lay  # noqa: E402
import stage_a_qmap_r2_snapshot as A  # noqa: E402

PTS = {'6 MA, 4 m, tau 10 us, t_sw 10 us': dict(I_pk=6e6, ell=4.0, tau=10e-6, T_pk=48.0, t_sw=10e-6, r2_Q=1.215),
       '6 MA, 7 m, tau 20 us, t_sw 20 us': dict(I_pk=6e6, ell=7.0, tau=20e-6, T_pk=48.0, t_sw=20e-6, r2_Q=1.83)}
FD = M.FdepTable()
out = {'source': 'r2/sfs-pinch results/stageA_edge.json (second revision, uncommitted at the time of reading)',
       'points': {}}
for lab, p in PTS.items():
    q = {k: v for k, v in p.items() if k != 'r2_Q'}
    # (a) round-2 code
    pa = {k: np.array([v]) for k, v in q.items()}
    pa.update(f_end=np.array([0.2]), yfac=np.array([1.0]), K=np.array([A.K_FUZE]),
              sync_rj=np.ones(1, bool), clamp=np.ones(1, bool))
    accA = A.simulate(pa, A.FdepTable(os.path.join(M.DATA, 'stageB_fdep.json')))
    QA = float(np.ravel(A.ledger(accA, 0.6)[0])[0])
    # (b), (c) this model
    runs = {'r2 settings (f_end 0.2, r 0.6)': (dict(q, f_end=0.2), 0.6),
            'r 0.8': (dict(q, f_end=0.2), 0.8),
            'r 0.8, f_end 0.51': (dict(q, f_end=0.51), 0.8),
            'r 0.6, f_end 0.51': (dict(q, f_end=0.51), 0.6)}
    acc = M.simulate(M.stack([M.one(**d) for d, _ in runs.values()]), FD)
    QB = {}
    for i, (k, (d, r)) in enumerate(runs.items()):
        e = Lay.pulse(acc, i, r)
        nom = Lay.design(e, 0.5)
        QB[k] = dict(Q_pulse=round(float(M.ledger(acc, r)[i]), 3),
                     Q_pulse_free_heater=round(float(M.ledger(acc, r, charge=False)[i]), 3),
                     valid_reviewer_cuts=bool(M.valid(acc)[i]), Vpk_MV=round(float(acc['Vpk'][i]) / 1e6, 2),
                     g_vA_max=round(float(acc['g_vA_max'][i]), 3),
                     a_min_um=round(float(acc['a_min'][i]) * 1e6, 1),
                     E_make_MJ=round(float(acc['E_make'][i]) / 1e6, 2), E_fus_MJ=round(float(acc['E_fus'][i]) / 1e6, 1),
                     E_end_MJ=round(float(acc['E_end'][i]) / 1e6, 2), E_conv_MJ=round(float(acc['E_conv'][i]) / 1e6, 1),
                     E_drv_MJ=round(e['E_drv'], 1),
                     plant_Qeng_nom=round(float(nom['Q_plant']), 3), plant_Pnet_MWe=round(float(nom['P_net']), 1),
                     plant_f_Hz=round(float(nom['f_Hz']), 3))
    out['points'][lab] = dict(r2_reported_Q=p['r2_Q'], r2_code_rerun_Q=round(QA, 3),
                              r2_code_valid_fail0=bool(accA['fail'][0] == 0),
                              r2_code_g_vA_max=round(float(np.ravel(accA['g_vA_max'])[0]), 3), this_model=QB)
json.dump(out, open(os.path.join(M.RES, 'crosscheck.json'), 'w'), indent=1)
if __name__ == '__main__':
    print(json.dumps(out, indent=1))
