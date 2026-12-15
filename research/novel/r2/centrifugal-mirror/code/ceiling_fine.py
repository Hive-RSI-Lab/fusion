#!/usr/bin/env python3
"""Is the baseline Q_p ceiling (3.45 at s = 0.05) a grid artefact? (REVIEW.md bottom line, section 4)

The ledger's best baseline (bh_O) Q_p at <= 3 MV peaks at n_e scale s = 0.05, between grid points
0.02 and 0.1, and the best width sits next to the rho* <= 0.2 cut, which the 18-width grid samples at
a ratio of 1.19. This script refines both: 3 MV, R_m 7 and 8, B_max 17/20/25 T, s = 0.02 ... 0.12 in
steps of 0.01, 36 widths (twice as fine, same span), no auxiliary heating, baseline physics.
Q_p is the ledger's nominal qlim value at eta_dc 0.6 inside the validity window.
Writes results/ceiling_fine.json (best per s and overall).
"""
import os, json, math, itertools
from multiprocessing import Pool
import mct
import scan as S
import ledger as L

VARIANT = 'bh_O'
S_FINE = [round(0.02 + 0.01 * i, 2) for i in range(11)]
BMAX, RMS = [17.0, 20.0, 25.0], [7.0, 8.0]
W_FINE = [round(x, 4) for x in (0.04 * (0.8 / 0.04) ** (i / 35) for i in range(36))]
V = 3.0e6


def solve(args):
    s, Bmax, Rm = args
    var = S.VARIANTS[VARIANT]
    Bmid = Bmax / Rm
    n20 = s * 0.6 * (Bmid / 3.0) ** 2
    out = []
    for w in W_FINE:
        conf = mct.config(V, Bmid, Bmax, n20, w, gap=S.GAP, length=S.LENGTH, zeff=var['zeff'])
        r, _ = mct.run(conf, env_extra=var['env'], tag='ceil')
        if not r['_ok'] or r['Te_keV'] < S.TE_KEEP:
            continue
        row = dict(variant=VARIANT, V=V, Bmax=Bmax, Rm=Rm, Bmid=Bmid, dens_scale=s, n20=n20,
                   aux_level=0.0, P_aux=0.0, width=w, gap=S.GAP, length=S.LENGTH, zeff=var['zeff'])
        row.update({k: v for k, v in r.items() if not k.startswith('_')})
        row['R_mid'] = row['gap'] + row['width'] / 2
        if any(row[k] > v for k, v in L.VALID.items()):
            continue
        o = L.ledger(row, 0.6, 'qlim', 'nom')
        if not o:
            continue
        row['Q_p'] = o['Q_p']
        row['Q_eng'] = o['Q_eng']
        row['P_fus_MW'] = (row['P_alpha_fus'] + row['P_neutron']) / 1e6
        out.append(row)
    return out


def main():
    tasks = list(itertools.product(S_FINE, BMAX, RMS))
    with Pool(int(os.environ.get('SCAN_PROCS', '4'))) as pool:
        rows = [r for rs in pool.map(solve, tasks, chunksize=1) for r in rs]
    keep = ['dens_scale', 'Bmax', 'Rm', 'width', 'Q_p', 'Q_eng', 'Te_keV', 'Ti_keV', 'Mach', 'rho_star', 'beta_pct', 'P_fus_MW']
    pick = lambda r: {k: (round(r[k], 4) if isinstance(r[k], float) else r[k]) for k in keep}
    per_s = []
    for s in S_FINE:
        c = [r for r in rows if r['dens_scale'] == s]
        if c:
            per_s.append(pick(max(c, key=lambda r: r['Q_p'])))
    best = max(rows, key=lambda r: r['Q_p'])
    summary = dict(note=__doc__.strip().splitlines()[0], n_runs=len(tasks) * len(W_FINE), n_valid=len(rows),
                   widths=W_FINE, Q_p_max=round(best['Q_p'], 3), best=pick(best),
                   Q_eng_nom_max=round(max(r['Q_eng'] for r in rows), 3), best_per_s=per_s)
    json.dump(summary, open(os.path.join(L.OUT, 'ceiling_fine.json'), 'w'), indent=1)
    print(f'ceiling_fine: {summary["n_runs"]} runs, {len(rows)} valid; Q_p max {summary["Q_p_max"]}, '
          f'Q_eng nom max {summary["Q_eng_nom_max"]}')
    for p in per_s:
        print('s {dens_scale:.2f} Bmax {Bmax:4.0f} Rm {Rm:.0f} w {width:.4f} Q_p {Q_p:.3f} Q_eng {Q_eng:.3f} '
              'Ti {Ti_keV:5.1f} Te {Te_keV:5.1f} M {Mach:.2f} rho* {rho_star:.3f} Pfus/20m {P_fus_MW:.4f} MW'.format(**p))


if __name__ == '__main__':
    main()
