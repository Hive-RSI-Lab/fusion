"""Total current-on duration check. The plasma has to stay stable for the whole current pulse, the rise and
fall (about t_sw each) as well as the flat-top tau, so the length to hold against the measured SFS stable
durations (FuZE 5-16 us of quiescence; FuZE-Q > 15 us) is D = tau + 2 t_sw, not tau alone.
This sweeps tau 1-30 us and t_sw 2-20 us on ell 1-10 m, I_pk 1-8 MA, T_pk 48 keV, f_end 0.51 (measured flow)
for the three adiabats, plus v220 on the FuZE adiabat, and reports per cap D <= 15, 25, 35, 50, 70 us:
best kill-rule QC at r 0.8 and best plant Q_eng (lab-gate convention, as taus.py) with net MWe and the adverse
corner (house loads held, r 0.5, y 0.3, c 0.01). Writes results/durations.json and results/durations.csv.
"""
import csv
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
import layers as Lay  # noqa: E402
from scan import ENDLOSS  # noqa: E402

TAU = [1e-6, 3e-6, 5e-6, 10e-6, 15e-6, 20e-6, 30e-6]
TSW = [2e-6, 5e-6, 10e-6, 20e-6]
ELL = [1.0, 2.0, 3.0, 5.0, 7.0, 10.0]
IPK = [1e6, 2e6, 3e6, 4e6, 6e6, 8e6]
CASES = [('f0.51', 'fuze'), ('f0.51', 'anchor'), ('f0.51', 'meas'), ('v220', 'fuze')]
CAPS = [15.0, 25.0, 35.0, 50.0, 70.0]


def main():
    pts = []
    for (el, adb), tau, tsw, ell, I in itertools.product(CASES, TAU, TSW, ELL, IPK):
        f_end, vz = ENDLOSS[el]
        pts.append(((el, adb), (tau + 2 * tsw) * 1e6,
                    dict(I_pk=I, ell=ell, tau=tau, T_pk=48.0, t_sw=tsw, K=M.K_BY_NAME[adb], f_end=f_end, vz_abs=vz)))
    n = len(pts)
    plist = [b for _, _, b in pts] + [dict(b, yfac=0.3, c_imp=0.01) for _, _, b in pts]
    acc = M.simulate(M.stack([M.one(**p) for p in plist]), M.FdepTable())
    ok = M.valid(acc) & (acc['Vpk'] <= 3e6)
    q8 = M.ledger(acc, 0.8)
    nomQ = {}
    rows = []
    for case, cap in itertools.product(CASES, CAPS):
        idx = [j for j, (c, D, _) in enumerate(pts) if c == case and D <= cap + 1e-9 and ok[j]]
        row = dict(endloss=case[0], adiabat=case[1], D_cap_us=cap, n_valid=len(idx))
        if idx:
            jq = max(idx, key=lambda j: q8[j])
            b = pts[jq][2]
            row.update(QC_r08=round(float(q8[jq]), 3), QC_ell_m=b['ell'], QC_I_MA=b['I_pk'] / 1e6,
                       QC_tau_us=round(b['tau'] * 1e6, 1), QC_tsw_us=round(b['t_sw'] * 1e6, 1))
            for j in idx:
                if j not in nomQ:
                    nomQ[j] = Lay.design(Lay.pulse(acc, j, 0.8), 0.5)
            j = max(idx, key=lambda j: nomQ[j]['Q_plant'])
            nom = nomQ[j]
            adv = Lay.plant(Lay.pulse(acc, n + j, 0.5), nom['f_Hz'], 0.5, house=nom['house'])
            b = pts[j][2]
            row.update(Qeng_nom=round(nom['Q_plant'], 3), Pnet_nom_MWe=round(nom['P_net'], 1),
                       f_Hz=round(nom['f_Hz'], 3), Qeng_adv=round(adv['Q_plant'], 3),
                       Pnet_adv_MWe=round(adv['P_net'], 1), adv_valid=bool(ok[n + j]),
                       plant_ell_m=b['ell'], plant_I_MA=b['I_pk'] / 1e6, plant_tau_us=round(b['tau'] * 1e6, 1),
                       plant_tsw_us=round(b['t_sw'] * 1e6, 1))
        rows.append(row)
        print(row, flush=True)
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    json.dump({'grid': {'tau_us': [x * 1e6 for x in TAU], 't_sw_us': [x * 1e6 for x in TSW], 'ell_m': ELL,
                        'I_MA': [x / 1e6 for x in IPK], 'T_pk_keV': 48.0, 'D_caps_us': CAPS,
                        'D': 'tau + 2 t_sw'}, 'rows': rows},
              open(os.path.join(M.RES, 'durations.json'), 'w'), indent=1)
    with open(os.path.join(M.RES, 'durations.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
