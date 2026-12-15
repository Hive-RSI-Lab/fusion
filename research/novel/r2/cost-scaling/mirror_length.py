#!/usr/bin/env python3
"""Mirror column length check (review issue 3): rerun MCTrans++ at several column lengths for the
r2 Pareto points and put each result through the sibling track's own Q_eng ledger.

Why: cost_model.py scales the sibling's 20 m MCTrans++ results linearly per metre. This script tests
that, and adds what is not linear in L:
  * the end-collector heat-flux limit (the end area does not grow with L, so at long L the exhaust
    needs more flux expansion x, and the parallel-loss drive grows as P_par * x),
  * insulator leakage (per end, fixed) and charge-exchange-ion-volume (CIV) loss.
MCTrans++ binary, driver (mct.py) and ledger (ledger.py, civ.py, insulator.py) are the sibling
centrifugal-mirror track's, imported read-only. Baseline physics bh_O (Bosch-Hale, oxygen Zeff 3),
eta_dc 0.6, 'qlim' exhaust, 'nom' parameters, as in the sibling's Pareto front.

Writes inputs/r2_mirror_length.csv (snapshot read by cost_model.py) and results/mirror_length.json.
Usage: mirror_length.py [--quick]   (--quick: decisive 5 MV point only, writes results/mirror_length_quick.json)
The ledger is evaluated at q_max 5, 10 (sibling nominal) and 20 MW/m^2, other ledger parameters nominal.
Scratch: $TMPDIR/a8917-r2-cost-scaling/mct (never inside the repo).
"""
import os, sys, csv, gzip, json, math, tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
SIB = os.path.join(HERE, '..', 'centrifugal-mirror')
sys.path.insert(0, os.path.join(SIB, 'code'))
import mct, ledger as SL, scan as SS          # noqa: E402  (sibling track, read-only)

mct.SCRATCH = os.path.join(os.environ.get('TMPDIR', tempfile.gettempdir()), 'a8917-r2-cost-scaling', 'mct')
PARETO = os.path.join(HERE, 'inputs', 'r2_mirror_pareto.csv')
OUT_CSV = os.path.join(HERE, 'inputs', 'r2_mirror_length.csv')
OUT_JSON = os.path.join(HERE, 'results', 'mirror_length.json')
LENGTHS = [2.0, 3.0, 4.0, 5.0, 6.0, 6.3, 7.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0,
           26.0, 28.0, 30.0, 34.0, 37.0, 40.0, 45.0, 50.0, 60.0, 70.0, 85.0, 100.0, 120.0]
QMAX = (5.0, 10.0, 20.0)   # end-collector heat-flux limit, MW/m^2: sibling's pess / nom / opt values
ETA_DC, MODE, PSET = 0.6, 'qlim', 'nom'
VAR = SS.VARIANTS['bh_O']
KEYS = ('V', 'Bmax', 'Rm', 'dens_scale', 'aux_level', 'width')


def scan_row(pt):
    """Sibling ledger row behind a Pareto point: same V, fusion and drive power per metre (20 m column).
    The row carries the scan inputs (V, Bmax, Rm, dens_scale, aux_level, width) needed to rerun it."""
    best = None
    for r in csv.DictReader(gzip.open(os.path.join(SIB, 'results', 'ledger_points_bh_O.csv.gz'), 'rt')):
        if abs(float(r['V']) / 1e6 - float(pt['V_MV'])) > 1e-6 or r['qlim_P_fus'] in ('', 'nan'):
            continue
        d = abs(float(r['qlim_P_fus']) / 20e6 - float(pt['p_f'])) + abs(float(r['qlim_P_drive']) / 20e6 - float(pt['P_in']))
        if best is None or d < best[0]:
            best = (d, r)
    return best[1] if best and best[0] < 2e-3 else None


def solve(args):
    i, row, L = args
    V, Bmax, Rm, s, a, w = (float(row[k]) for k in KEYS)
    Bmid = Bmax / Rm
    n20 = s * 0.6 * (Bmid / 3.0) ** 2
    aux = a * (n20 / 0.6) ** 2 * (L / 20.0)
    conf = mct.config(V, Bmid, Bmax, n20, w, gap=SS.GAP, length=L, zeff=VAR['zeff'], aux=aux)
    r, _ = mct.run(conf, env_extra=VAR['env'], tag='len')
    if not r['_ok']:
        return dict(i=i, L=L, ok=False)
    st = dict(V=V, Bmax=Bmax, Rm=Rm, Bmid=Bmid, dens_scale=s, n20=n20, aux_level=a, P_aux=aux * 1e6,
              width=w, gap=SS.GAP, length=L, zeff=VAR['zeff'])
    st.update({k: v for k, v in r.items() if not k.startswith('_')})
    st['R_mid'] = st['gap'] + st['width'] / 2
    out = dict(i=i, L=L, ok=True, Te_keV=st['Te_keV'], Mach=st['Mach'], P_fus=st['P_alpha_fus'] + st['P_neutron'])
    for q in QMAX:     # nominal ledger parameters, only q_max changed
        led = SL.ledger(st, ETA_DC, MODE, dict(SL.PARAMS[PSET], q_max=q * 1e6))
        t = f'_q{q:.0f}'
        if led is None:     # heat-flux limit cannot be met with x <= X_MAX
            out['qlim_ok' + t] = False
            continue
        out.update({'qlim_ok' + t: True, 'x' + t: led['x'], 'q_end_MWm2' + t: led['q_end_MWm2'],
                    'P_drive' + t: led['P_drive'], 'P_DEC' + t: led['P_DEC'], 'P_civ_ins' + t: led['P_civ'] + led['P_ins'],
                    'Q_eng_sib' + t: led['Q_eng'], 'Q_p' + t: led['Q_p']})
    return out


def main():
    quick = '--quick' in sys.argv
    pts = list(csv.DictReader(open(PARETO)))
    if quick:
        pts = [p for p in pts if abs(float(p['p_f']) - 7.315) < 1e-6]
    rows = [scan_row(p) for p in pts]
    tasks = [(i, rows[i], L) for i in range(len(pts)) if rows[i] for L in LENGTHS]
    with Pool(int(os.environ.get('SCAN_PROCS', '4'))) as pool:
        res = pool.map(solve, tasks)
    out, bench = [], []
    for r in res:
        pt, sr = pts[r['i']], rows[r['i']]
        rec = dict(Vmax_MV=pt['Vmax_MV'], p_f_20m=pt['p_f'], P_in_20m=pt['P_in'], L_m=r['L'], ok=r['ok'])
        if r['ok']:
            rec.update(p_f=r['P_fus'] / r['L'] / 1e6, Te_keV=r['Te_keV'], Mach=r['Mach'])
            for q in QMAX:
                t = f'_q{q:.0f}'
                rec['qlim_ok' + t] = r['qlim_ok' + t]
                if r['qlim_ok' + t]:
                    rec.update({'P_in' + t: r['P_drive' + t] / r['L'] / 1e6, 'x' + t: r['x' + t],
                                'q_end' + t: r['q_end_MWm2' + t], 'P_civ_ins_MW' + t: r['P_civ_ins' + t] / 1e6,
                                'Q_eng_sib' + t: r['Q_eng_sib' + t], 'Q_p' + t: r['Q_p' + t]})
            if abs(r['L'] - 20.0) < 1e-9:   # benchmark: the rerun must reproduce the sibling scan row
                bench.append(dict(p_f_20m=pt['p_f'], P_in_20m=pt['P_in'], p_f_rerun=rec['p_f'],
                                  P_in_rerun=rec.get('P_in_q10'), Q_p_snapshot=pt['Q_p'], Q_p_rerun=rec.get('Q_p_q10'),
                                  scan_Te_keV=float(sr['Te_keV']), rerun_Te_keV=r['Te_keV']))
        out.append(rec)
    cols = ['Vmax_MV', 'p_f_20m', 'P_in_20m', 'L_m', 'ok', 'p_f', 'Te_keV', 'Mach'] + [
        c + f'_q{q:.0f}' for q in QMAX for c in ('qlim_ok', 'P_in', 'x', 'q_end', 'P_civ_ins_MW', 'Q_eng_sib', 'Q_p')]
    if not quick:
        with open(OUT_CSV, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
            w.writeheader()
            for rec in out:
                w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in rec.items()})
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump(dict(lengths=LENGTHS, q_max_MWm2=QMAX, eta_dc=ETA_DC, mode=MODE, params=PSET, benchmark_20m=bench, rows=out),
              open(OUT_JSON if not quick else OUT_JSON.replace('.json', '_quick.json'), 'w'), indent=1)
    for b in bench:
        print('20 m rerun vs sibling scan:', b)
    # longest column that meets each heat-flux limit, per point (the module length used by cost_model.py)
    for pt in pts:
        rr = [r for r in out if r['p_f_20m'] == pt['p_f'] and r['Vmax_MV'] == pt['Vmax_MV'] and r['ok']]
        lm = {q: max([r['L_m'] for r in rr if r[f'qlim_ok_q{q:.0f}']], default=None) for q in QMAX}
        print(f"  {pt['Vmax_MV']} MV  p_f(20 m) {pt['p_f']}  longest column meeting q_max 5/10/20 MW/m2: "
              f"{lm[5.0]} / {lm[10.0]} / {lm[20.0]} m")

if __name__ == '__main__':
    main()
