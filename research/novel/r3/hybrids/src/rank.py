"""Ranking of the hybrids from results/*.json.  Writes results/ranking.json and results/ranking.csv.

Rules (coded here, not by hand):
  gate      : nominal Q_eng >= 3 AND adverse Q_eng > 1 (adverse = wall-plug 0.40, cryo x2, house loads held), headline case.
  headline  : the case run inside the constraint round 2 measured or accepted (3 MV for rotating mirrors, the r2 adiabats
              for the SFS pinch, the calibrated LH17 coupling for PJMIF), robust objective min(Q_n/3, Q_a).
  inherits  : a hybrid whose robust objective does not beat its parent's in the same box by more than MARGIN (3 %, the
              optimiser's run-to-run scatter seen in check_D_split) is killed (adds nothing or inherits both losses).
  D         : headline and parent are the check_D_split cases (Ti/Te free for both), because pinning the parent at
              Ti = Te (hyb_D.json) blocks electron-to-ion transfer and credits the hybrid with a saving the parent
              gets for free. The pinned cases are kept as extras.
  G         : headline and parent are the self-consistent-potential cases of hyb_G_phic.json (phi_c/T free for both,
              Cohen thermal-barrier plug law, no dumped central-cell surplus; response to review issues 1-2). The fixed-
              phi_c cases of hyb_G.json are kept as extras. Each of G and parent is the best over optimiser seeds 1-8 (robust:
              highest objective; minP: smallest gate-passing P_fus), since seed-to-seed scatter is 5-7 %. Because G's claim is a smaller plant, G must also pass the
              gate at a P_fus at least SIZE_MARGIN (10 %) below its parent's smallest gate-passing P_fus (minP cases).
  verdict   : killed if it fails the gate or does not beat its parent; otherwise survives.
  promoted  : at most two survivors, highest robust objective first.
"""
import csv
import json
import os
import common as C

R = C.RES


def load(name):
    p = os.path.join(R, name)
    return json.load(open(p)) if os.path.exists(p) else None


def part(fam, k):
    full = load(f'hyb_{fam}.json')
    if full is not None:
        c = full.get('cases', full)
        if isinstance(c, dict) and isinstance(c.get(k), dict):
            return c[k]
    return load(f'hyb_{fam}_parts/{k}.json')


def summ(d):
    if d is None:
        return None
    b = d.get('best_aux') or d.get('best') or {}
    if 'Qn' not in b:
        return None
    return dict(Qn=b['Qn'], netn=b['netn'], Qa=b['Qa'], neta=b['neta'],
                Pf=b.get('Pf', b.get('P_fus')), house=b.get('house'), obj=min(b['Qn'] / 3, b['Qa']), x=d.get('best_x'))


def gate(s):
    return s is not None and s['Qn'] >= 3 and s['Qa'] > 1


MARGIN = 0.03
rows = []
Ds = load('check_D_split.json') or {}
A, Cc, Dd, G = load('hyb_A.json'), load('hyb_C.json'), load('hyb_D.json'), load('hyb_G.json')
Gp = (load('hyb_G_phic.json') or {}).get('cases', {})
SIZE_MARGIN = 0.10


def gp(k):
    return summ(Gp.get(k))


SEEDS = [''] + [f'_seed{i}' for i in range(2, 9)]


def best_seed(who, mode, tag='cohen'):
    """Envelope over optimiser seeds 1-8 (smallest gate-passing P_fus scatters by up to ~20 % between seeds): robust -> highest objective;
    minP -> smallest P_fus among gate passes (highest objective if none passes). Adds the winning key."""
    c = [(k, gp(k)) for k in (f'{who}_{mode}_{tag}{s}' for s in SEEDS)]
    c = [(k, v) for k, v in c if v is not None]
    if not c:
        return None
    if mode == 'minP' and any(gate(v) for _, v in c):
        k, v = min(((k, v) for k, v in c if gate(v)), key=lambda kv: kv[1]['Pf'])
    else:
        k, v = max(c, key=lambda kv: kv[1]['obj'])
    return dict(v, case=k, n_seeds=len(c))


def size_check(g, p):
    """None when the parent has no gate-passing minP case; else True if G's smallest pass is >= 10 % smaller."""
    if g is None or not gate(g):
        return False
    if p is None or not gate(p):
        return True
    return g['Pf'] < (1 - SIZE_MARGIN) * p['Pf']
Bb = load('hyb_B.json')

spec = [
    ('A', 'Centrifugal mirror + alpha channelling into the rotation drive', lambda: summ(A['A_robust_3MV']),
     lambda: summ(A['parent_3MV_eps0_clean']), dict(at_5MV=summ(A['A_robust_5MV']), M_n_1p59=summ(A['A_robust_3MV_M1.59'])),
     '3 MV drive (r2 accepted ceiling); decisive: voltage, eps_cap'),
    ('B', 'Tandem mirror with rotating (centrifugal) end plugs', lambda: (dict(Qn=Bb['best']['Q_eng'], netn=Bb['best']['net'], Qa=None, neta=None,
                                                                               Pf=Bb['best']['P_fus'], obj=Bb['best']['Q_eng'] / 3) if Bb else None),
     lambda: None, dict(F_gt_1_beats_plain=Bb and Bb.get('states_where_F_above_1_beats_plain_rotating_mirror_same_length'),
                        n_states=Bb and Bb.get('n_states_valid')), 'nominal only: best design already below 3'),
    ('C', 'Diamagnetic-bubble gas-dynamic trap + helical (SMOLA-type) plugs', lambda: summ(Cc['C_robust']), lambda: summ(Cc['parent_bulk_GDT']),
     dict(nominal_only=summ(Cc['C_nominal'])), 'plug factor S 3.3 nominal / 1 adverse, kinetic bubble edge'),
    ('D', 'QI stellarator + alpha channelling to ions (and ash pumping), at <= 2 GW', lambda: summ(Ds.get('D_split_2000MW')),
     lambda: summ(Ds.get('parent_split_2000MW')), dict(pinned_hybrid_2GW=summ(Dd['D_robust_2000MW']), pinned_parent_2GW=summ(Dd['parent_QI_2000MW']),
     at_5GW=summ(Dd['D_robust']), parent_5GW=summ(Dd['parent_QI']), parent_split_5GW=summ(Ds.get('parent_split_5000MW'))),
     'Ti/Te free for both; f_ren 1.0 nominal / 0.8 adverse'),
    ('E', 'Long-column SFS pinch + end-loss direct converter, anchor adiabat', lambda: summ(part('E', 'E_robust_anchor')),
     lambda: summ(part('E', 'parent_robust_anchor')),
     dict(fuze=summ(part('E', 'E_robust_fuze')), meas=summ(part('E', 'E_robust_meas')), parent_fuze=summ(part('E', 'parent_robust_fuze')),
          parent_meas=summ(part('E', 'parent_robust_meas')), nominal_only=summ(part('E', 'E_nominal_anchor')),
          no_wallcap=summ(part('E', 'E_robust_anchor_no_wallcap'))), 'adiabat; DEC efficiency on end flow'),
    ('F', 'Plasma-jet liner on a mirror-held magnetised target', lambda: summ(part('F', 'F_robust')), lambda: summ(part('F', 'parent_noB_robust')),
     dict(nominal_only=summ(part('F', 'F_nominal')), closed_ends=summ(part('F', 'F_closed_ends_nominal')),
          no_wallcap=summ(part('F', 'F_robust_no_wallcap'))), 'liner coupling eta_c 0.44 (LH17 calibrated)'),
    ('G', 'Thermal-barrier tandem mirror + alpha channelling into the end cells', lambda: best_seed('G', 'robust'), lambda: best_seed('parent', 'robust'),
     dict(minP=best_seed('G', 'minP'), parent_minP=best_seed('parent', 'minP'),
          minP_seed1=gp('G_minP_cohen'), parent_minP_seed1=gp('parent_minP_cohen'),
          robust_seed1=gp('G_robust_cohen'), parent_robust_seed1=gp('parent_robust_cohen'),
          boltz1_minP=gp('G_minP_boltz1'), parent_boltz1_minP=gp('parent_minP_boltz1'),
          r2eff_minP=best_seed('G', 'minP', 'cohen_r2eff'), parent_r2eff_minP=best_seed('parent', 'minP', 'cohen_r2eff'),
          r2eff_robust=best_seed('G', 'robust', 'cohen_r2eff'), parent_r2eff_robust=best_seed('parent', 'robust', 'cohen_r2eff'),
          fixed_phic_track_robust=summ(G['G_robust']), fixed_phic_parent_robust=summ(G['parent_robust']),
          fixed_phic_track_minP=summ(G['G_minP']), fixed_phic_parent_minP=summ(G['parent_minP'])),
     'phi_c/T free for both (Cohen plug law), no dumped surplus; MINIMARS plug physics x f_phys (3 adverse)'),
]
for key, name, h, p, extra, note in spec:
    try:
        hs, ps = h(), p()
    except (TypeError, KeyError):
        hs, ps = None, None
    ok = gate(hs) if (hs and hs.get('Qa') is not None) else False
    beats = ps is None or (hs is not None and hs['obj'] > (1 + MARGIN) * ps['obj'])
    obj_beats = beats
    if key == 'G':
        sz = size_check(extra.get('minP'), extra.get('parent_minP'))
        extra['size_rule_passed'] = sz
        if extra.get('minP') and extra.get('parent_minP'):
            extra['size_gain'] = 1 - extra['minP']['Pf'] / extra['parent_minP']['Pf']
        beats = beats and sz
    verdict = 'survives' if (ok and beats) else 'killed'
    why = ('passes gate and beats parent' if verdict == 'survives' else
           'no result' if hs is None else 'fails gate' if not ok else
           (f"beats parent objective by {hs['obj'] / ps['obj'] - 1:.1%} but only {extra.get('size_gain', 0):.1%} smaller (size rule 10 %)"
            if obj_beats else 'does not beat parent (inherits both losses)'))
    rows.append(dict(key=key, concept=name, headline=hs, parent=ps, gate=ok, beats_parent=beats, verdict=verdict, why=why,
                     extra=extra, note=note))

surv = sorted([r for r in rows if r['verdict'] == 'survives'], key=lambda r: -r['headline']['obj'])
for r in surv[:2]:
    r['verdict'] = 'promoted'
order = sorted(rows, key=lambda r: -(r['headline']['obj'] if r['headline'] else -9))
for i, r in enumerate(order):
    r['rank'] = i + 1
C.dump('ranking.json', dict(rules=__doc__, rows=order))
f2 = lambda v: '' if v is None else f'{v:.2f}'
f0 = lambda v: '' if v is None else f'{v:+.0f}'
with open(os.path.join(R, 'ranking.csv'), 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['rank', 'key', 'concept', 'verdict', 'Qn', 'net_n_MWe', 'Qa', 'net_a_MWe', 'Pf_MW', 'parent_Qn', 'parent_Qa', 'why', 'note'])
    for r in order:
        h, p = r['headline'] or {}, r['parent'] or {}
        w.writerow([r['rank'], r['key'], r['concept'], r['verdict'], f2(h.get('Qn')), f0(h.get('netn')), f2(h.get('Qa')), f0(h.get('neta')),
                    f0(h.get('Pf')), f2(p.get('Qn')), f2(p.get('Qa')), r['why'], r['note']])
for r in order:
    h, p = r['headline'] or {}, r['parent'] or {}
    print(r['rank'], r['key'], r['verdict'], 'Qn', f2(h.get('Qn')), f0(h.get('netn')), 'Qa', f2(h.get('Qa')), f0(h.get('neta')),
          '| parent', f2(p.get('Qn')), f2(p.get('Qa')), '|', r['why'])
