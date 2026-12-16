#!/usr/bin/env python3
"""Grid of self-consistent MCTrans++ points (mixpoint.solve) per impurity variant -> results/scan_<name>.csv.gz
usage: scan.py <variant> [...]   |  scan.py --list        env SCAN_PROCS (default 4)
Electron density n_e = s 6e19 (B_mid/3 T)^2 m^-3, as in round 2. No auxiliary heating (round 2: none helps Q_p)."""
import sys, os, csv, gzip, time
from multiprocessing import Pool
import mixpoint as MP

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'results')
GAP, LENGTH = 1.5, 20.0
VS = [3.0e6, 3.5e6, 4.0e6, 4.5e6, 5.0e6]
BS = [20.0, 25.0]
RS = [6.0, 8.0, 10.0]
SS = [0.02, 0.05, 0.1, 0.2, 0.4, 0.7, 1.0]
WS = [round(0.10 * (0.80 / 0.10) ** (i / 13), 4) for i in range(14)]
TMX = {'C': 0.004, 'N': 0.004, 'O': 0.004}
VARIANTS = {
    # name: (solve kwargs, voltages, note)
    'floor': (dict(), VS, 'no wall impurity at all; only the plasma\'s own helium ash'),
    'floor_nopick': (dict(pickup=False), [3.0e6], 'same, pickup heating off'),
    'floor_noash': (dict(ash='none'), [3.0e6], 'pure DT, no ash (unreachable bound)'),
    'trace': (dict(imp={k: v / 4 for k, v in TMX.items()}), VS, 'C, N, O 0.1 % each: four times cleaner than the TMX bound'),
    'tmx': (dict(imp=TMX), VS, 'C, N, O 0.4 % each (TMX central-cell bound, Ti left out) + ash'),
    'tmx_nopick': (dict(imp=TMX, pickup=False), [3.0e6, 5.0e6], 'same, pickup heating off'),
    'psp2': (dict(imp={'C': 0.0083, 'N': 0.0083, 'O': 0.0083, 'Fe': 0.0005}), VS, 'Z_eff near the 2.4 reported for PSP-2 + ash'),
    'O3': (dict(imp={'O': 0.0357}, ash='none'), VS, 'round-2 baseline (oxygen, Z_eff 3) with the missing impurity physics'),
    'Ar3': (dict(imp={'Ar': 0.00654}, ash='none'), VS, 'round-2 best case (argon, Z_eff 3) with the missing impurity physics'),
    'O3_r2phys': (dict(imp={'O': 0.0357}, ash='none', phys='r2'), [3.0e6], 'round-2 physics, round-2 baseline (check)'),
    'Ar3_r2phys': (dict(imp={'Ar': 0.00654}, ash='none', phys='r2'), [3.0e6], 'round-2 physics, argon (check)'),
    'tmx_r2phys': (dict(imp=TMX, phys='r2'), [3.0e6], 'C/N/O 0.4 % + ash but round-2 physics (no impurity viscosity)'),
}


def solve_point(a):
    name, V, Bmax, Rm, s, w = a
    kw = VARIANTS[name][0]
    Bm = Bmax / Rm
    n20 = s * 0.6 * (Bm / 3) ** 2
    try:
        r = MP.solve(V, Bm, Bmax, n20, w, **kw)
    except Exception as e:   # numerical failure: recorded as no solution
        return None
    if not r.get('_ok') or r['Te_keV'] < 3:
        return None
    row = dict(variant=name, V=V, Bmax=Bmax, Rm=Rm, Bmid=Bm, dens_scale=s, n20=n20, aux_level=0.0, P_aux=0.0, width=w, gap=GAP, length=LENGTH)
    row.update({k: v for k, v in r.items() if k != '_ok' and not isinstance(v, str)})
    return row


def main():
    if sys.argv[1:] == ['--list']:
        for k, v in VARIANTS.items():
            print(k, v[2])
        return
    os.makedirs(OUT, exist_ok=True)
    # fill the transport cache before forking
    import transport as TR
    for m in (2.5,):
        pass
    for name in sys.argv[1:]:
        t = time.time()
        vs = VARIANTS[name][1]
        pts = [(name, V, B, R, s, w) for V in vs for B in BS for R in RS for s in SS for w in WS]
        warm = MP.solve(3e6, 3.125, 25.0, 0.04, 0.19, **VARIANTS[name][0])
        with Pool(int(os.environ.get('SCAN_PROCS', 4))) as p:
            rows = [r for r in p.imap_unordered(solve_point, pts, chunksize=4) if r]
        rows.sort(key=lambda r: (r['V'], r['Bmax'], r['Rm'], r['dens_scale'], r['width']))
        keys = list(dict.fromkeys(k for r in rows for k in r))
        with gzip.open(os.path.join(OUT, f'scan_{name}.csv.gz'), 'wt', newline='') as f:
            w = csv.DictWriter(f, keys); w.writeheader()
            for r in rows:
                w.writerow({k: (float('%.6g' % v) if isinstance(v, float) else v) for k, v in r.items()})
        print(name, len(pts), 'points', len(rows), 'converged', round(time.time() - t), 's', flush=True)


if __name__ == '__main__':
    main()
