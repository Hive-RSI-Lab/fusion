"""Adiabat sweep: how Q_eng depends on the floor entropy K = T a^(4/3) / N^(2/3), the input the floor check
found least certain. K is swept from below the anchor (0.1 K_FUZE) to the top of the FuZE 2024 radius range
(8 K_FUZE). Reduced grid: the main-scan optima all sit at tau 10 us (3 us also kept), T_pk 48 keV, t_sw 10 us,
so ell and I_pk are scanned at T_pk 48 keV, t_sw 10 and 20 us, tau 3, 10 and 15 us (15 us is the longest
measured stable SFS duration, FuZE-Q). Measured-flow end loss (f_end 0.51), y = 1, c = 0, floor heat charged.
For each K: best pulse-level QC at r = 0.8 (the kill-rule ledger), and the best plant Q_eng (lab-gate
convention, driver and heater wall-plug 0.5, eta_th 0.40, 100 MWe target) with its adverse corner (same
machine and rep rate, house loads held, r 0.5, y 0.3, c 0.01). Writes results/kscan.json and kscan.csv.
"""
import csv
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
import layers as Lay  # noqa: E402
from scan import ENDLOSS  # noqa: E402

K_REL = [0.1, 0.15, 0.204, 0.3, 0.5, 0.7, 1.0, 1.25, 1.5, 2.0, 3.0, 4.019, 6.0, 7.94]
ELL = [1.0, 2.0, 3.0, 4.0, 5.0, 7.0, 10.0]
IPK = [1e6, 2e6, 3e6, 4e6, 6e6, 8e6]
TAU = [3e-6, 10e-6, 15e-6]


def main():
    f_end, vz = ENDLOSS['f0.51']
    pts = []
    for kr in K_REL:
        for ell in ELL:
            for I in IPK:
                for tau in TAU:
                  for tsw in (10e-6, 20e-6):
                    base = dict(I_pk=I, ell=ell, tau=tau, T_pk=48.0, t_sw=tsw, K=kr * M.K_FUZE, f_end=f_end,
                                vz_abs=vz)
                    pts.append((kr, base))
    # each point twice: nominal physics and adverse physics (y 0.3, c 0.01)
    plist = [b for _, b in pts] + [dict(b, yfac=0.3, c_imp=0.01) for _, b in pts]
    acc = M.simulate(M.stack([M.one(**p) for p in plist]), M.FdepTable())
    n = len(pts)
    ok = M.valid(acc) & (acc['Vpk'] <= 3e6)
    q8 = M.ledger(acc, 0.8)
    rows = []
    for kr in K_REL:
        idx = [j for j, (k, _) in enumerate(pts) if k == kr and ok[j]]
        row = {'K_over_K_FUZE': kr, 'n_valid': len(idx)}
        if idx:
            jq = max(idx, key=lambda j: q8[j])
            b = pts[jq][1]
            row.update(QC_r08=round(float(q8[jq]), 3), QC_ell_m=b['ell'], QC_I_MA=b['I_pk'] / 1e6,
                       QC_tau_us=round(b['tau'] * 1e6, 1))
            best = None
            for j in idx:
                nom = Lay.design(Lay.pulse(acc, j, 0.8), 0.5)
                if best is None or nom['Q_plant'] > best[1]['Q_plant']:
                    best = (j, nom)
            j, nom = best
            adv = Lay.plant(Lay.pulse(acc, n + j, 0.5), nom['f_Hz'], 0.5, house=nom['house'])
            b = pts[j][1]
            row.update(Qeng_nom=round(nom['Q_plant'], 3), Pnet_nom_MWe=round(nom['P_net'], 1),
                       f_Hz=round(nom['f_Hz'], 3), Qeng_adv=round(adv['Q_plant'], 3),
                       Pnet_adv_MWe=round(adv['P_net'], 1), adv_valid=bool(ok[n + j]), plant_ell_m=b['ell'],
                       plant_I_MA=b['I_pk'] / 1e6, plant_tau_us=round(b['tau'] * 1e6, 1))
        rows.append(row)
        print(row, flush=True)
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    json.dump({'grid': {'ell_m': ELL, 'I_MA': [x / 1e6 for x in IPK], 'tau_us': [x * 1e6 for x in TAU],
                        'T_pk_keV': 48.0, 't_sw_us': [10.0, 20.0], 'endloss': 'f0.51'}, 'rows': rows},
              open(os.path.join(M.RES, 'kscan.json'), 'w'), indent=1)
    with open(os.path.join(M.RES, 'kscan.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
