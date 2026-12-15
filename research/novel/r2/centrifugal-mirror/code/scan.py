#!/usr/bin/env python3
"""Scan V, B_max, R_m, Mach and density with MCTrans++ (patched copy, see patch_mctrans.py).

Grid over voltage, B_max, mirror ratio, density, auxiliary heating and plasma width; Mach is
an output (see the note above solve_point). Writes results/scan_<variant>.csv.gz (hot branch
only). Usage: scan.py [--quick] [--part=i/n] [--merge] [variant[_low] ...]
"""
import os, sys, csv, gzip, math, itertools, json
from multiprocessing import Pool
import mct

AMU = 1.66053907e-27
E = 1.602176634e-19
M_DT = 2.5 * AMU          # MCTrans 'DT Fuel' mass (2.5 amu)

# Physics variants. f = fuel fraction n_D+n_T over n_i, from a single impurity:
# f = (Z_imp - Z_eff) / (Z_imp - 1) at n_i = n_e (quasineutral, MCTrans keeps n_i = n_e).
def ffrac(z_imp, zeff):
    return (z_imp - zeff) / (z_imp - 1.0)

def EION(z):
    """Hydrogenic ionization energy (keV) of the H-like ion of charge z-1: the state a fully
    stripped impurity recombines into (NRL Formulary eq. 33 uses E_inf of charge state Z-1)."""
    return round(13.6057e-3 * z * z, 4)


VARIANTS = {
    'paper':        dict(env={}, zeff=3.0, note='upstream MCTrans: NRL DT fit, no dilution, Zeff=3'),
    'bh':           dict(env={'MCT_REACTIVITY': 'BH'}, zeff=3.0, note='Bosch-Hale, no dilution'),
    'bh_C':         dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(6, 3)}, zeff=3.0, note='Bosch-Hale, carbon Zeff=3 (f=0.60)'),
    'bh_O':         dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(8, 3)}, zeff=3.0, note='BASELINE: Bosch-Hale, oxygen Zeff=3 (f=0.714)'),
    'bh_Ar':        dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(18, 3)}, zeff=3.0, note='Bosch-Hale, argon Zeff=3 (f=0.882)'),
    'bh_O_pickup':  dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(8, 3), 'MCT_PICKUP_HEATING': '1'}, zeff=3.0, note='baseline + pickup heating of replacement ions'),
    'clean':        dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(8, 1.5)}, zeff=1.5, note='optimistic: Bosch-Hale, oxygen Zeff=1.5 (f=0.929)'),
    'bh_O_Rmext':   dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(8, 3)}, zeff=3.0, note='baseline physics, mirror ratio beyond the task range (10-16) at 2-3 MV'),
    'clean_pickup': dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(8, 1.5), 'MCT_PICKUP_HEATING': '1'}, zeff=1.5, note='optimistic + pickup heating'),
    # Added after the review: argon with pickup heating, and impurity recombination radiation
    # (MCT_RECOMB_EION_KEV = hydrogenic ionization energy 13.6 eV Z^2 of the recombined state).
    'bh_Ar_pickup':     dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(18, 3), 'MCT_PICKUP_HEATING': '1'}, zeff=3.0, note='argon Zeff=3 + pickup heating'),
    'bh_Ar_rec':        dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(18, 3), 'MCT_RECOMB_EION_KEV': EION(18)}, zeff=3.0, note='argon Zeff=3 + argon recombination radiation (no line radiation)'),
    'bh_Ar_rec_pickup': dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(18, 3), 'MCT_RECOMB_EION_KEV': EION(18), 'MCT_PICKUP_HEATING': '1'}, zeff=3.0, note='argon Zeff=3 + recombination radiation + pickup heating'),
    'bh_O_rec':         dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(8, 3), 'MCT_RECOMB_EION_KEV': EION(8)}, zeff=3.0, note='baseline + oxygen recombination radiation'),
    'clean_rec':        dict(env={'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': ffrac(8, 1.5), 'MCT_RECOMB_EION_KEV': EION(8)}, zeff=1.5, note='clean (oxygen Zeff=1.5) + oxygen recombination radiation'),
}

V_LIST = [1.0e6, 1.5e6, 2.0e6, 2.5e6, 3.0e6, 4.0e6, 5.0e6]
BMAX_LIST = [17.0, 20.0, 25.0]
RM_LIST = [4.0, 5.0, 6.0, 7.0, 8.0]
DENS_LIST = [0.5, 1.0, 1.5]      # n_e = s * 6e19 * (B_mid/3T)^2  (holds beta roughly at the reference value)
AUX_LIST = [0.0, 5.0, 20.0, 50.0]  # auxiliary electron heating, MW at n20=0.6 and L=20 m, scaled with n^2 L
W_LIST = [round(x, 4) for x in (0.04 * (0.8 / 0.04) ** (i / 17) for i in range(18))]  # plasma width, m
GAP, LENGTH = 1.5, 20.0
TE_KEEP = 5.0                     # rows colder than this (keV) are the cold branch and are dropped

QUICK = dict(V=[1.0e6, 3.0e6, 5.0e6], B=[17.0, 25.0], R=[4.0, 6.0, 8.0], S=[1.0], A=[0.0, 20.0])
# Sensitivity variants (everything but the baseline) use a lighter grid: one density, two aux levels.
LITE = dict(V=V_LIST, B=BMAX_LIST, R=RM_LIST, S=[1.0], A=[0.0, 20.0])
BASELINE = 'bh_O'
# Out-of-range check: does a mirror ratio above 8 lift Q_p past 4 at <= 3 MV?
CUSTOM = {'bh_O_Rmext': dict(V=[2.0e6, 3.0e6], B=[20.0, 25.0], R=[10.0, 12.0, 16.0], S=[0.5, 1.0], A=[0.0])}
# Low-density extension (added after the review, which found Q_p rising below s = 0.5).
# A scan named '<variant>_low' uses that variant's physics on one of these grids.
LOW_BASE = dict(V=[1.0e6, 1.5e6, 2.0e6, 2.5e6, 3.0e6], B=BMAX_LIST, R=RM_LIST, S=[0.02, 0.05, 0.1, 0.2, 0.3], A=[0.0, 5.0])
LOW_VAR = dict(V=[2.5e6, 3.0e6], B=BMAX_LIST, R=[7.0, 8.0], S=[0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0], A=[0.0])
LOW_SUFFIX = '_low'


def physics(name):
    return name[:-len(LOW_SUFFIX)] if name.endswith(LOW_SUFFIX) else name

# Why a width grid and not a Mach target: MCTrans fixes M = V / (w B c_s(T_e)) and solves T_e.
# M(w) is non-monotonic (T_e collapses as w grows, which raises M), and with alpha heating
# only the hot branch self-selects M ~ 5-6. Mach 3-5 is reached by adding auxiliary heating
# (raises T_e at fixed u). So the scan is over (V, B_max, R_m, n, P_aux, w), and Mach is an
# output that ledger.py bins into 3, 3.5, ... 5 (and > 5).


def solve_point(args):
    variant, V, Bmax, Rm, s, a = args
    variant = physics(variant)
    var = VARIANTS[variant]
    Bmid = Bmax / Rm
    n20 = s * 0.6 * (Bmid / 3.0) ** 2
    aux = a * (n20 / 0.6) ** 2 * (LENGTH / 20.0)
    rows = []
    for w in W_LIST:
        conf = mct.config(V, Bmid, Bmax, n20, w, gap=GAP, length=LENGTH, zeff=var['zeff'], aux=aux)
        r, _ = mct.run(conf, env_extra=var['env'], tag=variant)
        if not r['_ok'] or r['Te_keV'] < TE_KEEP:
            continue
        row = dict(variant=variant, V=V, Bmax=Bmax, Rm=Rm, Bmid=Bmid, dens_scale=s, n20=n20,
                   aux_level=a, P_aux=aux * 1e6, width=w, gap=GAP, length=LENGTH, zeff=var['zeff'])
        row.update({k: v for k, v in r.items() if not k.startswith('_')})
        rows.append(row)
    return rows


def grid(quick, name):
    if name.endswith(LOW_SUFFIX) and not quick:
        g = LOW_BASE if physics(name) == BASELINE else LOW_VAR
    else:
        g = QUICK if quick else CUSTOM.get(name, None if name == BASELINE else LITE)
    if g:
        return list(itertools.product(g['V'], g['B'], g['R'], g['S'], g['A']))
    return list(itertools.product(V_LIST, BMAX_LIST, RM_LIST, DENS_LIST, AUX_LIST))


def write(fn, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with gzip.open(fn, 'wt', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)


def merge(name, out_dir):
    """Join scan_<name>.part*.csv.gz into scan_<name>.csv.gz and remove the parts."""
    parts = sorted(f for f in os.listdir(out_dir) if f.startswith(f'scan_{name}.part') and f.endswith('.csv.gz'))
    rows = []
    for p in parts:
        rows += list(csv.DictReader(gzip.open(os.path.join(out_dir, p), 'rt')))
    write(os.path.join(out_dir, f'scan_{name}.csv.gz'), rows)
    for p in parts:
        os.remove(os.path.join(out_dir, p))
    print(f'{name}: merged {len(parts)} parts -> {len(rows)} rows', flush=True)


def main():
    quick = '--quick' in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or list(VARIANTS)
    out_dir = os.path.join(mct.TRACK, 'results')
    os.makedirs(out_dir, exist_ok=True)
    nproc = int(os.environ.get('SCAN_PROCS', '4'))
    # --part i/n runs every n-th setting starting at i (so each call fits the 5-min quick lane);
    # --merge joins the parts.
    part = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--part=')), None)
    if '--merge' in sys.argv:
        for name in names:
            merge(name, out_dir)
        return
    for name in names:
        tasks = [(name,) + g for g in grid(quick, name)]
        tag = ''
        if part:
            i, n = map(int, part.split('/'))
            tasks = tasks[i::n]
            tag = f'.part{i}of{n}'
        with Pool(nproc) as pool:
            rows = [r for rs in pool.map(solve_point, tasks, chunksize=2) for r in rs]
        fn = os.path.join(out_dir, f'scan_{name}{tag}.csv.gz')
        write(fn, rows)
        print(f'{name}{tag}: {len(tasks)} settings x {len(W_LIST)} widths -> {len(rows)} hot solutions -> {os.path.relpath(fn, mct.TRACK)}', flush=True)
    with open(os.path.join(out_dir, 'variants.json'), 'w') as f:
        json.dump(dict(variants={k: dict(env={a: str(b) for a, b in v['env'].items()}, zeff=v['zeff'], note=v['note']) for k, v in VARIANTS.items()},
                       lite_grid_for_non_baseline=LITE, low_density_grid_baseline=LOW_BASE, low_density_grid_variants=LOW_VAR,
                       baseline=BASELINE, grid=dict(V=V_LIST, Bmax=BMAX_LIST, Rm=RM_LIST, dens_scale=DENS_LIST, aux_level_MW=AUX_LIST, width_m=W_LIST,
                                 gap=GAP, length=LENGTH, Te_keep_keV=TE_KEEP)), f, indent=1)


if __name__ == '__main__':
    main()
