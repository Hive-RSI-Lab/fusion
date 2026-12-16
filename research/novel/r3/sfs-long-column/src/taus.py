"""Pulse-length sweep. The grid-edge probe (edge.py) found the main-scan optima pinned at the tau = 10 us edge:
QC keeps rising with the flat-top length tau. This sweeps tau 3-100 us on ell <= 10 m, I_pk 1-8 MA,
T_pk 48 keV (64 and 96 keV were never better in the probe), t_sw 10 and 20 us, for each adiabat and the
measured-flow end loss (f_end 0.51) plus the absolute-speed case (v220).
For each (end loss, adiabat, tau): best pulse-level QC at r = 0.8 (kill-rule ledger) and the best plant
Q_eng at the lab-gate convention (wall-plug 0.5 for driver and heater, eta_th 0.40, rep rate for 100 MWe net,
cap 10 Hz) with net MWe, and its adverse corner (same machine and rep rate, house loads held at design size,
r 0.5, y 0.3, c 0.01). Validity as the main scan plus Vpk <= 3 MV.
Writes results/taus.json and results/taus.csv.
"""
import csv
import itertools
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
import layers as Lay  # noqa: E402
from scan import ENDLOSS  # noqa: E402

TAU = [3e-6, 5e-6, 10e-6, 15e-6, 20e-6, 30e-6, 50e-6, 100e-6]
ELL = [1.0, 2.0, 3.0, 4.0, 5.0, 7.0, 10.0]
IPK = [1e6, 2e6, 3e6, 4e6, 6e6, 8e6]
TSW = [10e-6, 20e-6]
CASES = [('f0.51', 'fuze'), ('f0.51', 'anchor'), ('f0.51', 'meas'), ('v220', 'fuze'), ('v220', 'anchor')]


def main():
    pts = []
    for (el, adb), tau, ell, I, tsw in itertools.product(CASES, TAU, ELL, IPK, TSW):
        f_end, vz = ENDLOSS[el]
        pts.append(((el, adb, tau), dict(I_pk=I, ell=ell, tau=tau, T_pk=48.0, t_sw=tsw, K=M.K_BY_NAME[adb],
                                          f_end=f_end, vz_abs=vz)))
    n = len(pts)
    plist = [b for _, b in pts] + [dict(b, yfac=0.3, c_imp=0.01) for _, b in pts]
    acc = M.simulate(M.stack([M.one(**p) for p in plist]), M.FdepTable())
    ok = M.valid(acc) & (acc['Vpk'] <= 3e6)
    q8 = M.ledger(acc, 0.8)
    rows = []
    for (el, adb), tau in itertools.product(CASES, TAU):
        idx = [j for j, (key, _) in enumerate(pts) if key == (el, adb, tau) and ok[j]]
        row = dict(endloss=el, adiabat=adb, tau_us=round(tau * 1e6, 1), n_valid=len(idx))
        if idx:
            jq = max(idx, key=lambda j: q8[j])
            b = pts[jq][1]
            row.update(QC_r08=round(float(q8[jq]), 3), QC_ell_m=b['ell'], QC_I_MA=b['I_pk'] / 1e6,
                       QC_tsw_us=round(b['t_sw'] * 1e6, 1), QC_burnup=round(float(acc['burnup'][jq]), 3))
            best = None
            for j in idx:
                nom = Lay.design(Lay.pulse(acc, j, 0.8), 0.5)
                if best is None or nom['Q_plant'] > best[1]['Q_plant']:
                    best = (j, nom)
            j, nom = best
            nom9 = Lay.design(Lay.pulse(acc, j, 0.8), 0.9)
            adv = Lay.plant(Lay.pulse(acc, n + j, 0.5), nom['f_Hz'], 0.5, house=nom['house'])
            b = pts[j][1]
            row.update(Qeng_nom=round(nom['Q_plant'], 3), Pnet_nom_MWe=round(nom['P_net'], 1),
                       f_Hz=round(nom['f_Hz'], 3), Qeng_adv=round(adv['Q_plant'], 3),
                       Pnet_adv_MWe=round(adv['P_net'], 1), adv_valid=bool(ok[n + j]),
                       Qeng_nom_drv09=round(nom9['Q_plant'], 3), Pnet_nom_drv09_MWe=round(nom9['P_net'], 1),
                       plant_ell_m=b['ell'], plant_I_MA=b['I_pk'] / 1e6, plant_tsw_us=round(b['t_sw'] * 1e6, 1),
                       plant_QC_r08=round(float(q8[j]), 3), plant_E_fus_MJ=round(float(acc['E_fus'][j]) / 1e6, 2),
                       plant_charge_C=round(float(acc['charge_C'][j]), 1))
        rows.append(row)
        print(row, flush=True)
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    json.dump({'grid': {'tau_us': [x * 1e6 for x in TAU], 'ell_m': ELL, 'I_MA': [x / 1e6 for x in IPK],
                        't_sw_us': [x * 1e6 for x in TSW], 'T_pk_keV': 48.0}, 'rows': rows},
              open(os.path.join(M.RES, 'taus.json'), 'w'), indent=1)
    with open(os.path.join(M.RES, 'taus.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
