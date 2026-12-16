"""Benchmarks and floor check.

1. Reviewer's verdict point (r2 REVIEW.md table, legacy formation, r = 0.6): reproduce 0.62 / 1.26 / 1.88.
2. FuZE D-D yield (Levitt et al. PRL 132 155101, 2024): their thermal estimate 4e7 n/us vs measured ~3e7 n/us,
   recomputed with our Bosch-Hale D-D reactivity; then the same pinch put on each adiabat floor.
3. Entropy constant K = T a^(4/3) / N^(2/3) of every measured SFS state we could open, against the floor
   adiabats the model uses.
4. Radius trajectory of a FuZE-like shot (250 kA, 0.3 m, 1.5 keV) on the FuZE and measured adiabats, against
   the measured 3-10 mm pinch radius.
Writes results/bench.json and results/traj_fuze_like.csv.
"""
import csv
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
import phys as P  # noqa: E402

out = {}

# ---- 1. reviewer's verdict point ----
r2 = {'fuze': {'floorC': [0.63, 0.63, 0.62, 0.62], 'floorF': [1.14, 1.15, 1.19, 1.26]},
      'anchor': {'floorC': [1.84, 1.84, 1.86, 1.88], 'floorF': [3.11, 3.15, 3.28, 3.50]}}
tsw = [1e-6, 2e-6, 5e-6, 10e-6]
fd = M.FdepTable()
vp = {}
for adb in ('fuze', 'anchor'):
    acc = M.simulate(M.stack([M.one(K=M.K_BY_NAME[adb], t_sw=t, form=0.0) for t in tsw]), fd)
    vp[adb] = {'t_sw_us': [t * 1e6 for t in tsw],
               'floorC_r3': [round(float(x), 3) for x in M.ledger(acc, 0.6, True)],
               'floorF_r3': [round(float(x), 3) for x in M.ledger(acc, 0.6, False)],
               'valid_r3': [bool(x) for x in M.valid(acc)],
               'closure': [float(f'{x:.2g}') for x in acc['closure']],
               'r2_review_floorC': r2[adb]['floorC'], 'r2_review_floorF': r2[adb]['floorF']}
out['verdict_point'] = vp

# ---- 2. FuZE D-D thermal yield (Levitt 2024) ----
def dd_rate(n, T, a, ell):
    svn, _ = P.sigv_dd_total(T)
    return 0.5 * n ** 2 * svn * np.pi * a ** 2 * ell          # neutrons/s


lev = dict(I=250e3, a=6e-3, n=5e22, T=1.5, ell=0.30)
r_lev = dd_rate(lev['n'], lev['T'], lev['a'], lev['ell']) * 1e-6
NL = lev['n'] * np.pi * lev['a'] ** 2
floor = {}
for name, K in M.K_BY_NAME.items():
    # same N and T as measured, radius from the floor adiabat; D-D rate scales as N^2/a^2
    a_f = (K * NL ** (2 / 3) / lev['T']) ** 0.75
    n_f = NL / (np.pi * a_f ** 2)
    floor[name] = {'a_floor_mm': round(a_f * 1e3, 2), 'rate_n_per_us': float(f'{dd_rate(n_f, lev["T"], a_f, lev["ell"]) * 1e-6:.3g}'),
                   'ratio_to_measured_3e7': round(dd_rate(n_f, lev['T'], a_f, lev['ell']) * 1e-6 / 3e7, 2)}
out['levitt_dd'] = {'inputs': lev, 'paper_thermal_estimate_n_per_us': 4e7, 'paper_measured_n_per_us': 3e7,
                    'r3_thermal_n_per_us': float(f'{r_lev:.3g}'), 'ratio_r3_to_paper_estimate': round(r_lev / 4e7, 2),
                    'NL_measured': float(f'{NL:.3g}'), 'NL_bennett_at_1p5keV': float(f'{P.bennett_N(250e3, 1.5):.3g}'),
                    'floor_at_measured_N_T': floor}

# ---- 3. K of measured states ----
def K_of(T, a, N):
    return T * a ** (4 / 3) / N ** (2 / 3)


states = [
    ('FuZE 2019 (Zhang PRL 122 135001), 200 kA, 1 keV, a 3 mm [M]; r2 FuZE adiabat', 200e3, 1.0, 3e-3, 6.2e18),
    ('FuZE 2024 (Levitt PRL 132 155101), 250 kA, 1.5 keV, a 3 mm (low end of 3-10 mm) [M]', 250e3, 1.5, 3e-3, NL),
    ('FuZE 2024 (Levitt), 250 kA, 1.5 keV, a 6 mm (Gaussian fit) [M]; r3 measured adiabat', 250e3, 1.5, 6e-3, NL),
    ('FuZE 2024 (Levitt), 250 kA, 1.5 keV, a 10 mm (high end) [M]', 250e3, 1.5, 10e-3, NL),
    ('FuZE-Q (Kube 2026 abstract), Te 20 eV, a 1 cm, n 8e22 [M]; current 40 kA unverified, K does not use it', 40e3, 0.020, 1e-2, 8e22 * np.pi * 1e-4),
    ('Shumlak 2 MA, 32 keV, a 120 um reactor point [X]; r2 anchor adiabat', 2e6, 32.0, 120e-6, M.N_ANCH),
]
kt = []
for lab, I, T, a, N in states:
    kt.append({'state': lab, 'I_kA': I / 1e3, 'T_keV': T, 'a_mm': a * 1e3, 'N_per_m': float(f'{N:.3g}'),
               'N_bennett_per_m': float(f'{P.bennett_N(I, T):.3g}'),
               'K_over_K_FUZE': round(K_of(T, a, N) / M.K_FUZE, 3)})
out['K_table'] = kt
out['K_over_K_FUZE'] = {k: round(v / M.K_FUZE, 4) for k, v in M.K_BY_NAME.items()}

# ---- 4. FuZE-like trajectory ----
rows = []
def rec(step, ii, t, I, a, T, V, Pfus, fdv, ph, nf):
    if step % 20 == 0:
        for j in range(len(ii)):
            rows.append([int(ii[j]), t[j] * 1e6, I[j] / 1e3, a[j] * 1e3, T[j], int(ph[j])])

names = ['fuze', 'meas', 'anchor']
p = M.stack([M.one(I_pk=250e3, ell=0.3, T_pk=1.5, tau=2e-6, t_sw=1e-6, f_end=0.2, K=M.K_BY_NAME[k]) for k in names])
acc = M.simulate(p, fd, record=rec)
traj = {}
for j, k in enumerate(names):
    rr = [r for r in rows if r[0] == j and r[5] == 1]
    a_flat = [r[3] for r in rr]
    traj[k] = {'a_flat_min_mm': round(min(a_flat), 2), 'a_flat_max_mm': round(max(a_flat), 2),
               'a_pk_ad_mm': round(float(acc['a_pk_ad'][j]) * 1e3, 2), 'E_make_J': round(float(acc['E_make'][j]), 1)}
out['traj_fuze_like'] = {'inputs': 'I_pk 250 kA, ell 0.3 m, T_pk 1.5 keV, tau 2 us, t_sw 1 us, f_end 0.2 (D-T model)',
                         'measured_radius_mm': [3, 10], 'measured_fit_mm': 6, 'by_adiabat': traj}
os.makedirs(M.RES, exist_ok=True)
with open(os.path.join(M.RES, 'traj_fuze_like.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['adiabat', 't_us', 'I_kA', 'a_mm', 'T_keV', 'phase'])
    for r in rows:
        w.writerow([names[r[0]], f'{r[1]:.4g}', f'{r[2]:.4g}', f'{r[3]:.4g}', f'{r[4]:.4g}', r[5]])
json.dump(out, open(os.path.join(M.RES, 'bench.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
