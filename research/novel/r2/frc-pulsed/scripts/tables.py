"""Render the README tables from results/ into results/tables.md."""
import csv, json, os
from _common import RES

L = []


def J(n):
    return json.load(open(os.path.join(RES, n)))


def C(n):
    return list(csv.DictReader(open(os.path.join(RES, n))))


def tab(head, rows):
    L.append('| ' + ' | '.join(head) + ' |')
    L.append('|' + '---|'*len(head))
    for r in rows:
        L.append('| ' + ' | '.join(str(x) for x in r) + ' |')
    L.append('')


g = lambda x, p=3: f'{float(x):.{p}g}'

# corners
d = J('corners.json')
L.append('### Corners (1 Hz; best Q_eng over n1, r_w, CR, t_r, t_d; tilt filter applied)\n')
rows = []
for c, v in d.items():
    for f in ('DT', 'DHe3', 'catDD'):
        s = v[f]['1Hz']; z = v[f]['max_fusion_part_1Hz']
        rows.append([c, f, g(v[f]['0.1Hz']['Q_eng']), g(s['Q_eng']), g(v[f]['10Hz']['Q_eng']),
                     g(s['Q_eng_nofus']), g(z['Q_eng']), g(z['Q_eng_nofus']), g(z['CR_eff']),
                     g(z['Ti_pk']), g(z['E_fus_MJ']), g(z['E_circ_MJ']), g(z['Q_plasma'])])
tab(['corner', 'fuel', 'Q_eng 0.1 Hz', 'Q_eng 1 Hz', 'Q_eng 10 Hz', 'same, fusion off',
     'fusion-best Q_eng', 'its fusion-off Q_eng', 'CR_eff', 'Ti_pk keV', 'E_fus MJ',
     'E_circ MJ', 'E_fus/W_plasma'], rows)

# grid
G = C('scan_grid.csv')
for f in ('DT', 'DHe3', 'catDD'):
    L.append(f'### Scan grid, {f}, nominal physics, 1 Hz: Q_eng vs CR (rows) and eta_rec (columns)\n')
    etas = sorted({r['eta_rec'] for r in G}, key=float)
    crs = sorted({r['CR'] for r in G}, key=float)
    rows = []
    for cr in crs:
        sub = {r['eta_rec']: r for r in G if r['fuel'] == f and r['CR'] == cr and float(r['f_rep']) == 1.0}
        r0 = sub[etas[-1]]
        rows.append([cr, g(r0['CR_eff']), g(r0['Ti_pk']), g(r0['E_fus_MJ']), g(r0['CR_lim_rot'])]
                    + [g(sub[e]['Q_eng']) for e in etas])
    tab(['CR', 'CR_eff', 'Ti_pk keV', 'E_fus MJ', 'tilt CR limit (rot.)'] + [f'eta={e}' for e in etas], rows)

L.append('### Rep rate, nominal physics, eta_rec 0.95: Q_eng vs CR (rows) and f_rep (columns)\n')
reps = sorted({r['f_rep'] for r in G}, key=float)
rows = []
for f in ('DT', 'DHe3', 'catDD'):
    for cr in sorted({r['CR'] for r in G}, key=float):
        sub = {r['f_rep']: r for r in G if r['fuel'] == f and r['CR'] == cr and float(r['eta_rec']) == 0.95}
        rows.append([f, cr] + [g(sub[x]['Q_eng']) for x in reps] + [g(sub[reps[0]]['Q_eng_nofus'])])
tab(['fuel', 'CR'] + [f'{x} Hz' for x in reps] + ['fusion-off Q_eng, 0.1 Hz'], rows)

# requirement map
R = C('requirement_map.csv')
L.append('### Requirement map: Q_eng (optimistic engineering, eta_rec 0.98, 1 Hz) vs post-merge Tt1 and f_tau, CR 5.3\n')
fts = sorted({r['f_tau'] for r in R}, key=float)
rows = []
for f in ('DT', 'DHe3', 'catDD'):
    for Tt in sorted({r['Tt1'] for r in R}, key=float):
        sub = {r['f_tau']: r for r in R if r['fuel'] == f and r['eng'] == 'optimistic'
               and r['Tt1'] == Tt and float(r['CR']) == 5.3}
        rows.append([f, Tt] + [g(sub[x]['Q_eng']) for x in fts])
tab(['fuel', 'Tt1 keV'] + [f'f_tau={x}' for x in fts], rows)
for e in ('nominal', 'optimistic'):
    n_ok = {f: sum(1 for r in R if r['fuel'] == f and r['eng'] == e and float(r['Q_eng']) >= 1) for f in ('DT', 'DHe3', 'catDD')}
    mx = {f: round(max(float(r['Q_eng']) for r in R if r['fuel'] == f and r['eng'] == e), 3) for f in ('DT', 'DHe3', 'catDD')}
    L.append(f'{e} engineering: points with Q_eng >= 1 by fuel {n_ok}; max Q_eng {mx}\n')

# global D-T requirement map (review issues 2-3)
if os.path.exists(os.path.join(RES, 'requirement_map_global.csv')):
    RG = C('requirement_map_global.csv')
    fts = sorted({r['f_tau'] for r in RG}, key=float)
    tts = sorted({r['Tt1'] for r in RG}, key=float)
    for B in sorted({r['B2max'] for r in RG}, key=float):
        for dc in ('sqrt(eta_rec)', '0'):
            L.append(f'### Global D-T map: best Q_eng over n1 (5e21, 1e22, 3e22), CR (3.6, 5.3), '
                     f't_r (5, 20 us), r_w (0.4, 0.6), t_d; Ma 2025 tilt limit (rotation) applied; '
                     f'B2max {B} T, eta_dc {dc}, optimistic engineering, eta_rec 0.98, 1 Hz\n')
            rows = []
            for Tt in tts:
                sub = {r['f_tau']: r for r in RG if r['B2max'] == B and r['eta_dc'] == dc
                       and r['n1'] == 'best' and r['Tt1'] == Tt}
                rows.append([Tt] + [g(sub[x]['Q_eng']) + f" ({float(sub[x]['n1_best']):.0e})"
                                    if x in sub else '-' for x in fts])
            tab(['Tt1 keV'] + [f'f_tau={x}' for x in fts], rows)
    L.append('### Global D-T map: lowest Tt1 (keV) on the grid with Q_eng >= 1, by n1 and f_tau\n')
    rows = []
    for B in sorted({r['B2max'] for r in RG}, key=float):
        for dc in ('sqrt(eta_rec)', '0'):
            for n1 in ('5e+21', '1e+22', '3e+22', 'best'):
                row = [B, dc, n1]
                for ft in fts:
                    ok = [float(r['Tt1']) for r in RG if r['B2max'] == B and r['eta_dc'] == dc
                          and r['n1'] == n1 and r['f_tau'] == ft and float(r['Q_eng']) >= 1]
                    row.append(g(min(ok)) if ok else '>20')
                rows.append(row)
    tab(['B2max T', 'eta_dc', 'n1 m^-3'] + [f'f_tau={x}' for x in fts], rows)

# field cap x direct conversion (review issue 1)
if os.path.exists(os.path.join(RES, 'field_cap_dc.json')):
    F = J('field_cap_dc.json')['rows']
    L.append('### Coil field cap x length cap x direct conversion at the D-T threshold point (Tt1 5 keV, f_tau 10, n1 1e22)\n')
    tab(['B2max T', 'l_s cap (x L_c)', 'eta_dc', 'Q_eng', 't_d ms', 'Ti_pk keV', 'E_fus MJ',
         'E_circ MJ', 'W_out MJ', 'E_dc MJ', 'end loss MJ', 'recirc MJ'],
        [[g(x['B2max']), x['ls_cap'] if x['ls_cap'] else 'none', x['eta_dc'], g(x['Q_eng']),
          g(x['t_d']*1e3), g(x['Ti_pk']), g(x['E_fus_MJ']), g(x['E_circ_MJ']), g(x['W_out_MJ']),
          g(x['E_dc_MJ']), g(x['E_end_trans_MJ']), g(x['recirc_MJ'])] for x in F])

# hydrogen t_A check (review issue 5)
d = J('corners.json')
rows = [[c, f, v[f].get('n_tilt_ok'), g(v[f]['1Hz']['Q_eng']), v[f].get('n_tilt_ok_H'),
         g(v[f].get('Q_eng_1Hz_tilt_H', float('nan')))]
        for c, v in d.items() if v['tilt'] for f in ('DT', 'DHe3', 'catDD')]
L.append('### Tilt filter with t_A of a hydrogen Ma set-up (1.09 us) instead of deuterium (1.54 us)\n')
tab(['corner', 'fuel', 'runs passing (D)', 'Q_eng 1 Hz (D)', 'runs passing (H)', 'Q_eng 1 Hz (H)'], rows)

# tornados
for name, title in (('tornado.json', 'Tornado at the nominal D-T point (CR 5.3, eta_rec 0.95, 1 Hz)'),
                    ('tornado_threshold.json', 'Tornado at the D-T threshold point (Tt1 5 keV, f_tau 10, optimistic engineering)')):
    if not os.path.exists(os.path.join(RES, name)):
        continue
    t = J(name)
    L.append(f'### {title}; base Q_eng = {t["base"]:.3f}\n')
    it = sorted(t['items'].items(), key=lambda kv: -abs(kv[1]['Q_hi']-kv[1]['Q_lo']))
    tab(['input', 'low', 'high', 'Q_eng at low', 'Q_eng at high'],
        [[k, g(v['lo']), g(v['hi']), g(v['Q_lo']), g(v['Q_hi'])] for k, v in it])

# tilt
t = J('tilt.json')
L.append('### Tilt: heating-stop CR vs rise time, nominal machine (t_A1 = %.2f us)\n' % t['by_rise_time'][0]['tA1_us'])
tab(['t_r us', 'ramp (B_w0 per t_A)', 'CR limit, no rotation', 'CR limit, rotation',
     'no rotation, H t_A', 'rotation, H t_A'],
    [[g(x['t_r_us']), g(x['ramp_per_tA']), g(x['CR_lim_norot']), g(x['CR_lim_rot']),
      g(x.get('CR_lim_norot_H', float('nan'))), g(x.get('CR_lim_rot_H', float('nan')))]
     for x in t['by_rise_time']])

# garage
q = J('garage.json')
L.append('### Garage bench ring-back\n')
tab(['R mOhm', 'Q', 'eta analytic', 'eta ODE', 'I_peak kA', 't_1/2 us'],
    [[g(v['R_mohm']), g(v['Q']), g(v['eta_analytic'], 4),
      g(v['eta_ode'], 4), g(v['I_peak_kA']), g(v['t_half_us'])] for v in q['vacuum_ringback']])
tab(['plasma energy returned', 'sink J', 'eta', 'drop vs vacuum'],
    [[k, g(v['E_sink_J']), g(v['eta'], 4), g(v['delta_eta_vs_vac'], 3)] for k, v in q['loaded_ringback'].items()])
c = q['cost_CAD']
tab(['item', 'CAD low', 'CAD high'], [[x['item'], x['lo'], x['hi']] for x in c['items']]
    + [['**total**', c['total_lo'], c['total_hi']], ['total without neutron monitor', c['total_no_neutron_lo'], c['total_no_neutron_hi']]])

open(os.path.join(RES, 'tables.md'), 'w').write('\n'.join(L))
print('wrote results/tables.md')
