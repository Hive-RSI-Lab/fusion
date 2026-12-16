"""Grid-edge probe. The main-scan optima sit on the edges of the grid (T_pk 48 keV, tau 10 us, t_sw 10 us,
and ell 10 m or I 6 MA). This pushes those axes past the edge for the measured-flow end loss (f0.51) to check
the verdict does not hinge on where the grid stopped. Same model, ledger and validity (+ Vpk <= 3 MV).
Writes results/edge_probe.json.
"""
import itertools
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
import scan as S  # noqa: E402

AX = dict(ell=[4.0, 6.0, 8.0, 10.0, 12.0], I_pk=[1e6, 2e6, 3e6, 4e6, 6e6, 8e6], tau=[10e-6, 20e-6, 30e-6],
          T_pk=[48.0, 64.0, 96.0], t_sw=[10e-6, 20e-6])


def main():
    rows = []
    for adb in ('fuze', 'anchor', 'meas'):
        for combo in itertools.product(*AX.values()):
            d = dict(sync='rj', clamp=1, form=1, yfac=1.0, c_imp=0.0, adiabat=adb, endloss='f0.51')
            d.update(dict(zip(AX, combo)))
            rows.append(d)
    acc = M.simulate(S.to_p(rows), M.FdepTable())
    ok = M.valid(acc) & (acc['Vpk'] <= 3e6)
    q8 = M.ledger(acc, 0.8)
    out = {'axes': {k: [float(x) for x in v] for k, v in AX.items()}, 'by_adiabat': {}}
    for adb in ('fuze', 'anchor', 'meas'):
        sel = np.array([r['adiabat'] == adb for r in rows]) & ok
        inside = sel & np.array([r['ell'] <= 10 and r['I_pk'] <= 6e6 and r['tau'] <= 10e-6 and r['T_pk'] <= 48
                                 and r['t_sw'] <= 10e-6 for r in rows])
        res = {}
        for name, m in (('inside_main_grid', inside), ('all_ell_le_10m', sel & np.array([r['ell'] <= 10 for r in rows])),
                        ('all_incl_ell_12m', sel)):
            if not m.any():
                res[name] = None
                continue
            j = int(np.argmax(np.where(m, q8, -1)))
            r = rows[j]
            res[name] = dict(QC_r0_8=round(float(q8[j]), 3), ell_m=r['ell'], I_MA=r['I_pk'] / 1e6,
                             tau_us=round(r['tau'] * 1e6, 1), T_pk_keV=r['T_pk'], t_sw_us=round(r['t_sw'] * 1e6, 1),
                             Vpk_MV=round(float(acc['Vpk'][j]) / 1e6, 3), burnup=round(float(acc['burnup'][j]), 3),
                             n_valid=int(m.sum()))
        out['by_adiabat'][adb] = res
        print(adb, res)
    json.dump(out, open(os.path.join(M.RES, 'edge_probe.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
