#!/usr/bin/env python3
"""Independent recheck of the decisive number: max Q_p = P_fus/(P_drive+P_aux) at V <= 3 MV.

Written by the round-2 reviewer. Uses only the MCTrans++ binaries (built by the track) and its
own config writer, parser and Q_p formula; it does not import the track's code.

Part A  recompute Q_p from the track's raw scan rows (scan_bh_O.csv.gz) with an upper-bound
        drive: exhaust at the throat (x = 1/Rm), P_par = max(code, Gamma m u^2), so this Q_p is
        >= the track's qlim Q_p. Also recompute P_fus from first principles (Bosch-Hale, f^2 n^2/4,
        17.59 MeV, MCTrans volume) at the best point.
Part B  fresh MCTrans runs at exactly 3 MV outside the track's grid: lower density (s 0.2-0.5),
        other inner gaps (0.5-3 m), B_max 17-25 T, Rm 8, finer widths. Same validity window.
Usage: recheck_qp.py SCAN_CSV_GZ OUT_DIR [--no-runs | --only-b | --only-c]
(results merge into OUT_DIR/recheck_qp.json, so the parts can run as separate jobs)
"""
import sys, os, gzip, csv, math, re, json, subprocess, tempfile, itertools
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, *(['..'] * 5)))
BIN = os.path.join(REPO, '.envs', 'mctrans', 'MCTrans-r2', 'MCTrans++')
SCR = os.path.join(os.environ.get('TMPDIR', '.'), 'a8917-r2-cmverify', 'runs')
AMU, E = 1.66053907e-27, 1.602176634e-19
M_I = 2.5 * AMU
F_O = 1 - 8 * (3 - 1) / (64 - 8)          # oxygen, Zeff 3 -> fuel fraction 0.714


def bh(T):
    BG, mrc2 = 34.3827, 1124656.0
    C = [1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5]
    th = T / (1 - T * (C[1] + T * (C[3] + T * C[5])) / (1 + T * (C[2] + T * (C[4] + T * C[6]))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C[0] * th * math.sqrt(xi / (mrc2 * T ** 3)) * math.exp(-3 * xi) * 1e-6   # m^3/s


def valid(r):
    return r['rho_star'] <= 0.2 and r['beta_pct'] <= 60 and r['MachA'] <= 2 and r['Te_keV'] >= 5


def qp_throat(r):
    floor = r['fuel_rate'] * M_I * r['u_ms'] ** 2
    ppar = max(r['P_drive_par_code'], floor)
    pd = r['P_drive_visc'] + ppar / r['Rm'] + r['P_drive_cx']
    return (r['P_alpha_fus'] + r['P_neutron']) / (pd + r.get('P_aux', 0.0)), pd


def part_a(fn):
    rows = []
    with gzip.open(fn, 'rt') as f:
        for d in csv.DictReader(f):
            r = {k: (float(v) if k != 'variant' else v) for k, v in d.items() if v != ''}
            rows.append(r)
    ok = [r for r in rows if valid(r) and r['V'] <= 3.0e6 + 1]
    best = max(ok, key=lambda r: qp_throat(r)[0])
    qp, pd = qp_throat(best)
    n = best['n20'] * 1e20
    sv = bh(best['Ti_keV'])
    pfus_fp = (F_O * n) ** 2 / 4 * sv * 17.59e6 * E * best['volume_m3']
    vol_geom = math.pi * ((best['R_inner'] + best['width']) ** 2 - best['R_inner'] ** 2) * best['length']
    byV = {}
    for r in rows:
        if valid(r):
            byV[r['V']] = max(byV.get(r['V'], 0), qp_throat(r)[0])
    return dict(n_rows=len(rows), n_valid_le3MV=len(ok), qp_max_le3MV_throat_bound=qp,
                best=dict((k, best[k]) for k in ('V', 'Bmax', 'Rm', 'dens_scale', 'n20', 'width', 'aux_level',
                                                  'Te_keV', 'Ti_keV', 'Mach', 'rho_star', 'beta_pct', 'MachA')),
                best_P_fus_MW=(best['P_alpha_fus'] + best['P_neutron']) / 1e6, best_P_drive_MW=pd / 1e6,
                first_principles_P_fus_MW=pfus_fp / 1e6, volume_code=best['volume_m3'], volume_annulus=vol_geom,
                qp_max_by_V_throat_bound={str(k / 1e6): round(v, 3) for k, v in sorted(byV.items())})


PAT = {k: v for k, v in [
    ('Te_keV', r'Electron Temperature is ([-+.0-9e]+) ([kM]?)eV'),
    ('Ti_keV', r'Ion Temperature is ([-+.0-9e]+) ([kM]?)eV'),
    ('rho_star', r'ρ\* = ([-+.0-9e]+)()'),
    ('beta_pct', r'β\s+=\s+([-+.0-9e]+)()%'),
    ('MachA', r'Alfven Mach number is ([-+.0-9e]+)()'),
    ('Mach', r'Operating Mach number is ([-+.0-9e]+)()'),
    ('u_ms', r'Velocity is ([-+.0-9e]+)() m/s'),
    ('fuel_rate', r'Plasma must be provided at a rate of ([-+.0-9e]+)()'),
    ('P_drive_visc', r'Power Loss from viscous torque\s+([-+.0-9e]+) ([kMG]?)W'),
    ('P_drive_par_code', r'Power Loss from parallel loss\s+([-+.0-9e]+) ([kMG]?)W'),
    ('P_drive_cx', r'Power Loss from charge exchange\s+([-+.0-9e]+) ([kMG]?)W'),
    ('P_alpha_fus', r'Fusion Power Output as Alphas:\s+([-+.0-9e]+) ([kMG]?)W'),
    ('P_neutron', r'as Neutrons: ([-+.0-9e]+) ([kMG]?)W'),
]}
SI = {'': 1.0, 'k': 1e3, 'M': 1e6, 'G': 1e9}


def run_point(args):
    V, Bmax, Rm, s, gap, w = args[:6]
    zeff, ffuel, pickup = args[6:9] if len(args) > 6 else (3.0, F_O, False)
    Bmid = Bmax / Rm
    n20 = s * 0.6 * (Bmid / 3.0) ** 2
    conf = (f'Mode = "SteadyState"\n[algorithm]\nUseAmbipolarPhi = true\nIncludeChargeExchangeLosses = true\n'
            f'[configuration]\nIonSpecies = "DT Fuel"\nIonToElectronTemperatureRatio = 1.0\nZeff = {float(zeff)!r}\n'
            f'ElectronDensity = {n20!r}\nVoltage = {V!r}\nCentralCellField = {Bmid!r}\nThroatField = {Bmax!r}\n'
            f'AxialGapDistance = {gap!r}\nPlasmaColumnWidth = {w!r}\nWallRadius = {gap + w + 1.25!r}\n'
            f'PlasmaLength = 20.0\nAuxiliaryHeating = 0.0\nIncludeAlphaHeating = true\nReportNuclearDiagnostics = true\n')
    os.makedirs(SCR, exist_ok=True)
    fd, path = tempfile.mkstemp(suffix='.conf', dir=SCR)
    with os.fdopen(fd, 'w') as f:
        f.write(conf)
    env = {k: v for k, v in os.environ.items() if not k.startswith('MCT_')}
    env.update(MCT_REACTIVITY='BH', MCT_FUEL_FRACTION=repr(ffuel))
    if pickup:
        env['MCT_PICKUP_HEATING'] = '1'
    try:
        txt = subprocess.run([BIN, path], capture_output=True, text=True, env=env, timeout=120).stdout
    except subprocess.TimeoutExpired:
        txt = ''
    os.remove(path)
    r = dict(V=V, Bmax=Bmax, Rm=Rm, dens_scale=s, gap=gap, width=w, n20=n20, P_aux=0.0, zeff=zeff, f_fuel=ffuel,
             pickup=float(pickup))
    for k, p in PAT.items():
        m = re.search(p, txt)
        if not m:
            return None
        v = float(m.group(1))
        if k.endswith('_keV'):
            v *= {'k': 1.0, 'M': 1e3, '': 1e-3}[m.group(2)]
        elif m.group(2):
            v *= SI[m.group(2)]
        r[k] = v
    if not all(math.isfinite(v) for v in r.values()):
        return None
    r['valid'] = valid(r)
    r['Q_p_throat'] = qp_throat(r)[0] if r['Te_keV'] >= 5 else float('nan')
    return r


def part_b(out):
    widths = [round(0.10 * (0.6 / 0.10) ** (i / 13), 4) for i in range(14)]
    grid = list(itertools.product([3.0e6], [17.0, 20.0, 25.0], [8.0], [0.2, 0.3, 0.4, 0.5, 0.7],
                                  [0.5, 1.0, 1.5, 2.5], widths))
    with Pool(int(os.environ.get('REVIEW_PROCS', '4'))) as p:
        res = [r for r in p.map(run_point, grid, chunksize=4) if r]
    keys = list(res[0])
    with gzip.open(os.path.join(out, 'extended_3MV.csv.gz'), 'wt', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(res)
    ok = [r for r in res if r['valid']]
    best = max(ok, key=lambda r: r['Q_p_throat'])
    by = {}
    for r in ok:
        for key in (('s', r['dens_scale']), ('gap', r['gap']), ('Bmax', r['Bmax'])):
            k = f'{key[0]}={key[1]}'
            by[k] = max(by.get(k, 0), r['Q_p_throat'])
    return dict(n_grid=len(grid), n_converged=len(res), n_valid=len(ok), qp_max=best['Q_p_throat'], best=best,
                qp_max_by_axis={k: round(v, 3) for k, v in sorted(by.items())})


def part_c(out):
    """Below the part-B density floor, and the impurity / pickup variants at low density, all at 3 MV."""
    widths = [round(0.06 * (0.6 / 0.06) ** (i / 15), 4) for i in range(16)]
    f_ar = 1 - 18 * 2 / (324 - 18)
    f_clean = 1 - 8 * 0.5 / 56
    phys = {'bh_O': (3.0, F_O, False), 'bh_O_pickup': (3.0, F_O, True), 'bh_Ar': (3.0, f_ar, False),
            'bh_Ar_pickup': (3.0, f_ar, True), 'clean': (1.5, f_clean, False), 'clean_pickup': (1.5, f_clean, True)}
    grid = []
    for name, ph in phys.items():
        dens = [0.02, 0.05, 0.1, 0.15, 0.2, 0.5, 1.0] if name == 'bh_O' else [0.1, 0.2, 0.5, 1.0]
        grid += [(3.0e6, B, 8.0, s, 1.5, w) + ph for B in (20.0, 25.0) for s in dens for w in widths]
    with Pool(int(os.environ.get('REVIEW_PROCS', '4'))) as p:
        res = [r for r in p.map(run_point, grid, chunksize=4) if r]
    keys = list(res[0])
    with gzip.open(os.path.join(out, 'lowdens_variants_3MV.csv.gz'), 'wt', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(res)
    table = {}
    for name, ph in phys.items():
        for s in sorted({r['dens_scale'] for r in res}):
            ok = [r for r in res if r['valid'] and r['dens_scale'] == s and
                  (r['zeff'], r['f_fuel'], bool(r['pickup'])) == ph]
            if ok:
                b = max(ok, key=lambda r: r['Q_p_throat'])
                table[f'{name} s={s}'] = dict(Q_p=round(b['Q_p_throat'], 3), n_valid=len(ok), Bmax=b['Bmax'],
                                              width=b['width'], Te=b['Te_keV'], Ti=b['Ti_keV'], Mach=b['Mach'],
                                              P_fus_MW=round((b['P_alpha_fus'] + b['P_neutron']) / 1e6, 4))
    return dict(n_grid=len(grid), n_converged=len(res), best_by_variant_and_density=table)


if __name__ == '__main__':
    fn, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    jf = os.path.join(out, 'recheck_qp.json')
    res = json.load(open(jf)) if os.path.exists(jf) else {}
    if '--only-c' in sys.argv:
        parts = 'C'
    elif '--only-b' in sys.argv:
        parts = 'B'
    elif '--no-runs' in sys.argv:
        parts = 'A'
    else:
        parts = 'ABC'
    if 'A' in parts:
        res['part_a'] = part_a(fn)
        print(json.dumps(res['part_a'], indent=1))
    if 'B' in parts:
        res['part_b'] = part_b(out)
        print(json.dumps(res['part_b'], indent=1))
    if 'C' in parts:
        res['part_c'] = part_c(out)
        print(json.dumps(res['part_c'], indent=1))
    json.dump(res, open(jf, 'w'), indent=1)
