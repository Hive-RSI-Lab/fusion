"""Peak column pressure and radius needed by the Q_eng >= 1.5 points (r = 0.6, Vpk <= 3 MV).

Reads results/stageA_runs.csv, writes results/stageA_pressure.json.
P = 2 n_max k T_max (Bennett, T_i = T_e). Compared with the FuZE-3 measured peak 2.4 GPa [M].
"""
import json
import os

import pandas as pd

import stage_a_analysis as sa

KEV = 1.602176634e-16
P_FUZE3 = 2.4e9  # Pa, FuZE-3 peak pressure [M] (Zap Energy 2026 update, see README)


def main():
    d = pd.read_csv(os.path.join(sa.RES, 'stageA_runs.csv'))
    d['valid'] = sa.valid_mask(d)
    out = {'P_fuze3_Pa': P_FUZE3, 'cases': {}}
    for cname, c in sa.CASES.items():
        sel = sa.case_sel(d, c)
        p = sel[(sel.Vpk <= 3e6) & (sel['Q_r0.6'] >= 1.5)]
        if len(sel[sel.Vpk <= 3e6]) == 0:
            out['cases'][cname] = {'n_points': 0}
            continue
        if len(p) == 0:
            p = sel[sel.Vpk <= 3e6].nlargest(1, 'Q_r0.6')   # no Q >= 1.5 point: report the best point only
        P = 2 * p.n_max * KEV * p.T_max
        b = sa.best(sel[sel.Vpk <= 3e6], 'Q_r0.6')
        Pb = 2 * b.n_max * KEV * b.T_max
        out['cases'][cname] = {
            'n_points': int((p['Q_r0.6'] >= 1.5).sum()),
            'a_min_um': [float(p.a_min.min() * 1e6), float(p.a_min.max() * 1e6)],
            'P_peak_Pa': [float(P.min()), float(P.max())],
            'P_over_fuze3': [float(P.min() / P_FUZE3), float(P.max() / P_FUZE3)],
            'best_point': {'Q_r0.6': float(b['Q_r0.6']), 'a_min_um': float(b.a_min * 1e6),
                           'n_max': float(b.n_max), 'T_max_keV': float(b.T_max),
                           'P_peak_Pa': float(Pb), 'P_over_fuze3': float(Pb / P_FUZE3)},
        }
    with open(os.path.join(sa.RES, 'stageA_pressure.json'), 'w') as f:
        json.dump(out, f, indent=1)
    v = out['cases'][sa.VERDICT_CASE]
    print(sa.VERDICT_CASE, json.dumps(v))


if __name__ == '__main__':
    main()
