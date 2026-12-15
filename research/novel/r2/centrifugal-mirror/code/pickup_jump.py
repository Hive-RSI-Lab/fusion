#!/usr/bin/env python3
"""Why does best Q_p with pickup heating drop between s = 0.1 and s = 0.2? (REVIEW.md section 4)

The review found best Q_p at 3 MV falling sharply between n_e scale s = 0.1 and 0.2 when pickup
heating is on (argon 4.21 -> 3.00) and asked whether it is a solver branch change. Two checks:
 1. Start-state test: each point is solved from three starting states (MCTrans default
    InitialMach 4; InitialMach 2; InitialTemp 100 keV with InitialMach off). If the converged
    T_i differs by more than 2% between starts, the code has more than one branch there.
 2. Fine scan s = 0.10 ... 0.20 (step 0.01), 3 MV, R_m 8, B_max 20 and 25 T, all 18 widths, for
    bh_Ar_pickup and clean_pickup. For each width it records Q_p (ledger nominal, qlim, eta_dc 0.6)
    and which limit removes it (rho*, beta, M_A, or no flux expansion meets the heat-flux limit),
    so a jump in the best Q_p can be traced to the width that stops being allowed.
Writes results/pickup_jump.csv (all widths) and results/pickup_jump.json (summary).
"""
import os, csv, json, math, itertools
from multiprocessing import Pool
import mct
import scan as S
import ledger as L

VARS = ['bh_Ar_pickup', 'clean_pickup']
S_FINE = [round(0.10 + 0.01 * i, 2) for i in range(11)]
BMAX = [20.0, 25.0]
STARTS = {'default': '', 'mach2': 'InitialMach = 2.0\n', 'hot100keV': 'InitialMach = -1.0\nInitialTemp = 100.0\n'}
V, RM = 3.0e6, 8.0


def why_out(row):
    bad = [k for k, v in L.VALID.items() if row[k] > v]
    if bad:
        return '+'.join(bad)
    if L.x_for(row, 'qlim', 0.6, L.PARAMS['nom']['q_max']) is None:
        return 'heat_flux'
    return ''


def solve(args):
    variant, s, Bmax = args
    var = S.VARIANTS[variant]
    Bmid = Bmax / RM
    n20 = s * 0.6 * (Bmid / 3.0) ** 2
    out = []
    for w in S.W_LIST:
        base = mct.config(V, Bmid, Bmax, n20, w, gap=S.GAP, length=S.LENGTH, zeff=var['zeff'])
        res = {}
        for name, extra in STARTS.items():
            r, _ = mct.run(base.replace('[algorithm]\n', '[algorithm]\n' + extra), env_extra=var['env'], tag='jump')
            res[name] = r
        r = res['default']
        if not r['_ok'] or r['Te_keV'] < S.TE_KEEP:
            continue
        tis = [x['Ti_keV'] for x in res.values() if x['_ok']]
        spread = (max(tis) - min(tis)) / max(tis) if tis else float('nan')
        row = dict(variant=variant, V=V, Bmax=Bmax, Rm=RM, Bmid=Bmid, dens_scale=s, n20=n20,
                   aux_level=0.0, P_aux=0.0, width=w, gap=S.GAP, length=S.LENGTH, zeff=var['zeff'])
        row.update({k: v for k, v in r.items() if not k.startswith('_')})
        row['R_mid'] = row['gap'] + row['width'] / 2
        row['Ti_spread_starts'] = spread
        row['n_starts_ok'] = len(tis)
        row['excluded_by'] = why_out(row)
        o = L.ledger(row, 0.6, 'qlim', 'nom')
        row['Q_p'] = o['Q_p'] if o else float('nan')
        row['P_fus_MW'] = (row['P_alpha_fus'] + row['P_neutron']) / 1e6
        out.append(row)
    return out


def main():
    tasks = list(itertools.product(VARS, S_FINE, BMAX))
    with Pool(int(os.environ.get('SCAN_PROCS', '4'))) as pool:
        rows = [r for rs in pool.map(solve, tasks, chunksize=1) for r in rs]
    keys = ['variant', 'dens_scale', 'Bmax', 'width', 'excluded_by', 'Q_p', 'Te_keV', 'Ti_keV', 'Mach',
            'rho_star', 'beta_pct', 'MachA', 'P_fus_MW', 'Ti_spread_starts', 'n_starts_ok']
    with open(os.path.join(L.OUT, 'pickup_jump.csv'), 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
        wr.writeheader()
        wr.writerows(rows)
    spreads = [r['Ti_spread_starts'] for r in rows if r['n_starts_ok'] == len(STARTS)]
    n_branch = sum(1 for x in spreads if x > 0.02)
    best = []
    for v, s, B in tasks:
        c = [r for r in rows if r['variant'] == v and r['dens_scale'] == s and r['Bmax'] == B]
        ok = [r for r in c if not r['excluded_by'] and not math.isnan(r['Q_p'])]
        if not ok:
            continue
        b = max(ok, key=lambda r: r['Q_p'])
        nar = [r for r in c if r['width'] < b['width']]
        nxt = max(nar, key=lambda r: r['width']) if nar else None
        best.append(dict(variant=v, dens_scale=s, Bmax=B, Q_p=round(b['Q_p'], 3), width=b['width'],
                         Te=b['Te_keV'], Ti=b['Ti_keV'], Mach=b['Mach'], P_fus_MW_per_20m=round(b['P_fus_MW'], 3),
                         next_narrower_width=nxt['width'] if nxt else None,
                         next_narrower_excluded_by=nxt['excluded_by'] if nxt else None,
                         next_narrower_Q_p=round(nxt['Q_p'], 3) if nxt and not math.isnan(nxt['Q_p']) else None))
    summary = dict(note=__doc__.strip().splitlines()[0], starts=list(STARTS), n_points=len(rows),
                   n_points_all_starts_ok=len(spreads), max_Ti_spread_between_starts=max(spreads) if spreads else None,
                   n_points_Ti_spread_over_2pct=n_branch, best=best)
    json.dump(summary, open(os.path.join(L.OUT, 'pickup_jump.json'), 'w'), indent=1)
    print(f'pickup_jump: {len(rows)} points; start-state test: {n_branch} of {len(spreads)} points differ in T_i by > 2% '
          f'(max spread {summary["max_Ti_spread_between_starts"]:.4f})')
    print('variant        s     Bmax  Q_p   width  Ti   Te    Mach  Pfus/20m | next narrower width: excluded by, Q_p')
    for b in best:
        print('{variant:13s} {dens_scale:.2f}  {Bmax:3.0f}  {Q_p:5.2f} {width:.3f} {Ti:4.0f} {Te:5.1f} {Mach:5.2f} {P_fus_MW_per_20m:7.3f} | '
              '{next_narrower_width} {next_narrower_excluded_by} {next_narrower_Q_p}'.format(**b))


if __name__ == '__main__':
    main()
