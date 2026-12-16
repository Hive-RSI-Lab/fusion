"""Is the adverse corner limited by the design choice? The verdict tables take the plant-best NOMINAL design and
then evaluate its adverse corner (r 0.5, yield x0.3, 1 % carbon, rep rate and house loads held). Here every valid
design is evaluated at lab conventions (driver and heater wall-plug 0.5, r 0.8 nominal) and we report
  - the nominal-best design and its adverse corner (what the verdict tables use),
  - the adverse-best design and its nominal value,
  - the best adverse value among designs with nominal >= 3 (the lab gate needs both).
The same is repeated with a 0.9 driver and r 0.9 nominal (adverse keeps driver 0.5, r 0.5).
Writes results/advbest.json and advbest.csv.
"""
import csv
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
import layers as Lay  # noqa: E402
import phys as P  # noqa: E402

FD = M.FdepTable()
ELL = [1., 2., 3., 4., 5., 6., 7., 8., 10.]; IPK = [1e6, 2e6, 3e6, 4e6, 6e6, 8e6]
def K_f3(n, pe=830e6):                                  # FuZE-3 830 MPa electron pressure, T = p_e/n [M] (states.py)
    T = pe / (n * P.KEV)
    return float(T / (np.pi * n) ** (2 / 3) / M.K_FUZE)


KS = {'fuze K=1': 1.0, 'anchor': M.K_ANCH / M.K_FUZE, 'FuZE-3 n=3e24': K_f3(3e24), 'FuZE-3 n=5e24': K_f3(5e24),
      '2024 measured': M.K_MEAS / M.K_FUZE}
ENDS = {'f0.51': (0.51, np.nan), 'v220': (0.0, 2.2e5)}


def at(p):
    return f"{p['ell']:g} m, {p['I_pk'] / 1e6:g} MA, tau {p['tau'] * 1e6:g}, t_sw {p['t_sw'] * 1e6:g} us, {p['T_pk']:g} keV"


out = {'conventions': 'driver and heater wall-plug 0.5, eta_th 0.40, r 0.8 nominal; adverse r 0.5, yield x0.3, '
                      '1 % carbon, f and house loads held at the nominal design; V_pk <= 3 MV', 'rows': []}
for end, (fe, vz) in ENDS.items():
    for name, K in KS.items():
        if end == 'v220' and name not in ('fuze K=1', 'anchor'):
            continue
        for tau in (10e-6, 30e-6):
            pts = [dict(I_pk=I, ell=l, tau=tau, T_pk=T, t_sw=s, K=K * M.K_FUZE, f_end=fe, vz_abs=vz)
                   for l in ELL for I in IPK for s in (10e-6, 20e-6) for T in (32.0, 48.0)]
            n = len(pts)
            acc = M.simulate(M.stack([M.one(**p) for p in pts + [dict(p, yfac=.3, c_imp=.01) for p in pts]]), FD)
            okv = M.valid(acc) & (acc['Vpk'] <= 3e6)
            ok = np.flatnonzero(okv[:n])
            row = dict(endloss=end, adiabat=name, K_over_K_FUZE=round(K, 3), tau_us=tau * 1e6, n_valid=len(ok))
            for tag, eta, rn in (('', 0.5, 0.8), ('drv09_r09_', 0.9, 0.9)):
                res = []
                for i in ok:
                    nom = Lay.design(Lay.pulse(acc, i, rn), eta)
                    adv = Lay.plant(Lay.pulse(acc, n + i, 0.5), nom['f_Hz'], 0.5, house=nom['house'])
                    res.append((i, nom['Q_plant'], nom['P_net'], adv['Q_plant'], adv['P_net'], nom['f_Hz'],
                                bool(okv[n + i])))
                if not res:
                    continue
                a = max(res, key=lambda x: x[1])
                resv = [x for x in res if x[6]] or res        # adverse-best among designs whose adverse run is valid
                b = max(resv, key=lambda x: x[3])
                row.update({tag + 'nombest_Qnom': round(a[1], 3), tag + 'nombest_Pnom': round(a[2], 1),
                            tag + 'nombest_Qadv': round(a[3], 3), tag + 'nombest_Padv': round(a[4], 1),
                            tag + 'nombest_at': at(pts[a[0]]),
                            tag + 'advbest_Qnom': round(b[1], 3), tag + 'advbest_Pnom': round(b[2], 1),
                            tag + 'advbest_Qadv': round(b[3], 3), tag + 'advbest_Padv': round(b[4], 1),
                            tag + 'advbest_f_Hz': round(b[5], 3), tag + 'advbest_adv_valid': b[6],
                            tag + 'advbest_at': at(pts[b[0]]),
                            tag + 'n_nom_ge_3': sum(x[1] >= 3.0 for x in res),
                            tag + 'n_adv_gt_1': sum(x[3] > 1 and x[6] for x in res),
                            tag + 'n_pass_gate': sum(x[1] >= 3 and x[3] > 1 and x[6] for x in res)})
                g = [x for x in res if x[1] >= 3 and x[3] > 1 and x[6]]
                if g:
                    c = max(g, key=lambda x: x[3])
                    row.update({tag + 'gate_Qnom': round(c[1], 3), tag + 'gate_Qadv': round(c[3], 3),
                                tag + 'gate_Padv': round(c[4], 1), tag + 'gate_at': at(pts[c[0]])})
            out['rows'].append({k: (float(v) if isinstance(v, np.floating) else int(v) if isinstance(v, np.integer)
                                    else v) for k, v in row.items()})
            print(out['rows'][-1], flush=True)
json.dump(out, open(os.path.join(M.RES, 'advbest.json'), 'w'), indent=1)
keys = []
for r in out['rows']:
    keys += [k for k in r if k not in keys]
with open(os.path.join(M.RES, 'advbest.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(out['rows'])
