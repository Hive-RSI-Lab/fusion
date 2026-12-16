#!/usr/bin/env python3
"""Round-3 verdict numbers for the centrifugal mirror on impurities -> results/report.json (+ printed tables).
Reads: results/critical.json (critgrid), results/realmix.json (realmix), results/sources.json, results/optimum.json,
results/scan_*.csv.gz.  No MCTrans++ runs here: every Q_p comes from those files.

Plant ledger (per operating point; MCTrans is linear in column length L, insulator leakage is per end):
  gross(L) = a L + b,  recirc(L) = c L + d   ->  Q_eng(L) = gross / recirc,  P_net(L) = gross - recirc
  'ledger' convention (round 2): recirc = (P_drive + P_CIV + P_ins)/0.9 + P_aux/eta_aux + 0.05 gross + P_fix
  'plant'  convention (reactor/plant.py loads): the 0.05 gross is replaced by plant.py's proportional loads
           tritium/fuelling/vacuum 0.0076 P_fus + coolant pumping 0.01 P_th + cooling water/BOP 0.0435 P_th,
           plus a cryogenic + vacuum load per metre of central cell p_L (scanned 0, 0.5, 2 kW/m [A]) and P_fix.
  P_fix = 3 MW (task: house load, held at design size in the adverse corner).
  nominal: ledger PARAMS 'nom', eta_dc 0.6.   adverse: PARAMS 'pess' (eta_th 0.33, M_n 1.08, q_max 5 MW/m^2, eta_aux 0.3,
  insulator leakage high, CIV low), eta_dc 0.48, same P_fix and same p_L.
  Heating wall-plug 0.5 (lab gate) applies to auxiliary heating; every optimum here has P_aux = 0 (the drive is DC, eta 0.9)."""
import os, sys, json, math
import ledger as LG

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'results')
P_FIX = 3.0e6
F_FUEL_CYCLE = 15.2 / 2000     # plant.py p_fuel_cycle (MW per MW fusion)
F_PUMP = 0.01                  # plant.py f_pump (of thermal)
F_SITE = 0.0435                # plant.py f_site (of thermal)
P_L = [0.0, 500.0, 2000.0]     # [A] cryo + vacuum electric load per metre of central cell, W/m (0 = optimistic bound)
CORNERS = {'nominal': ('nom', 0.6), 'adverse': ('pess', 0.48)}
L_PROMOTE = 200.0
QP_MIN = 4.0


def lin(r, corner, conv='ledger', pL=0.0, P_fix=P_FIX):
    """(a, b, c, d, extras) so that gross = a L + b and recirc = c L + d, or None if the exhaust heat flux cannot be met"""
    p, eta = CORNERS[corner]
    P = LG.PARAMS[p]
    L0 = LG.ledger(r, eta, 'qlim', p, 0.0)
    if not L0:
        return None
    Lc = r['length']
    Pins = L0['P_ins']
    a = (L0['gross'] - P['eta_th'] * Pins) / Lc
    b = P['eta_th'] * Pins
    core = (L0['recirc'] - LG.F_AUXLOAD * L0['gross'] - Pins / LG.ETA_EL) / Lc     # drive, CIV, aux per metre
    if conv == 'ledger':
        c = core + LG.F_AUXLOAD * a
        d = Pins / LG.ETA_EL + LG.F_AUXLOAD * b + P_fix
    else:
        # thermal power per metre; the insulator-leakage heat is a per-end term and sits in d (round-3 fix: it was double counted)
        Pth = (L0['gross'] - eta * L0['P_DEC'] - P['eta_th'] * Pins) / P['eta_th'] / Lc
        c = core + F_FUEL_CYCLE * L0['P_fus'] / Lc + (F_PUMP + F_SITE) * Pth + pL
        d = Pins / LG.ETA_EL + (F_PUMP + F_SITE) * b / P['eta_th'] + P_fix
    return a, b, c, d, dict(Q_p=L0['Q_p'], P_fus_per_m=L0['P_fus'] / Lc, x=L0['x'])


def at(r, L, corner, conv='ledger', pL=0.0):
    t = lin(r, corner, conv, pL)
    if t is None:
        return None
    a, b, c, d, e = t
    g, rc = a * L + b, c * L + d
    return dict(L_m=L, Q_eng=g / rc, P_net_MWe=(g - rc) / 1e6, gross_MWe=g / 1e6, recirc_MWe=rc / 1e6, P_fus_MW=e['P_fus_per_m'] * L / 1e6, Q_p=e['Q_p'])


def L_for(t, X):
    a, b, c, d, _ = t
    return (X * d - b) / (a - X * c) if a > X * c else None


def plant_summary(rows, vmax, conv='ledger', pL=0.0, qp_min=None):
    """Shortest column with nominal Q_eng = 1 (and = 3, the lab gate); Q_eng and net MWe at 200 m (best row at that
    length), nominal and adverse (same row and length); long-column limit (best row)."""
    best = dict(L1=None, L3=None, at200=None, long=None)
    for r in rows:
        if r['V'] > vmax + 1 or not LG.is_valid(r):
            continue
        t = lin(r, 'nominal', conv, pL)
        if t is None or (qp_min is not None and t[4]['Q_p'] < qp_min):
            continue
        a, b, c, d, e = t
        L1, L3 = L_for(t, 1.0), L_for(t, 3.0)
        if L1 is not None and (best['L1'] is None or L1 < best['L1'][0]):
            best['L1'] = (L1, r)
        if L3 is not None and (best['L3'] is None or L3 < best['L3'][0]):
            best['L3'] = (L3, r)
        q200 = (a * L_PROMOTE + b) / (c * L_PROMOTE + d)
        if best['at200'] is None or q200 > best['at200'][0]:
            best['at200'] = (q200, r)
        if best['long'] is None or a / c > best['long'][0]:
            best['long'] = (a / c, r)
    out = {}
    if best['L1']:
        L1, r = best['L1']
        out['min_plant'] = dict(nominal=at(r, L1, 'nominal', conv, pL), adverse_same_plant=at(r, L1, 'adverse', conv, pL),
                                point=pt(r))
        out['plant_2Lstar'] = dict(nominal=at(r, 2 * L1, 'nominal', conv, pL), adverse=at(r, 2 * L1, 'adverse', conv, pL))
    else:
        out['min_plant'] = None
    if best['L3']:
        L3, r = best['L3']
        out['gate_plant_Qeng3'] = dict(nominal=at(r, L3, 'nominal', conv, pL), adverse=at(r, L3, 'adverse', conv, pL), point=pt(r))
    else:
        out['gate_plant_Qeng3'] = None
    if best['at200']:
        q, r = best['at200']
        out['at_200m'] = dict(nominal=at(r, L_PROMOTE, 'nominal', conv, pL), adverse=at(r, L_PROMOTE, 'adverse', conv, pL), point=pt(r))
    if best['long']:
        q, r = best['long']
        ta = lin(r, 'adverse', conv, pL)
        out['long_column'] = dict(Q_eng_nominal=q, Q_eng_adverse=(ta[0] / ta[2]) if ta else None, point=pt(r))
    return out


def pt(r):
    k = ('V', 'Rm', 'Bmid', 'n20', 'dens_scale', 'width', 'Te_keV', 'Ti_keV', 'Mach', 'zeff', 'c_He', 'f_fuel')
    return {x: r.get(x) for x in k}


def main():
    rep = dict(conventions=__doc__, P_fix_W=P_FIX, p_L_scanned_W_per_m=P_L, corners=CORNERS, L_promote_m=L_PROMOTE, Q_p_min=QP_MIN)
    opt = json.load(open(os.path.join(OUT, 'optimum.json')))
    src = json.load(open(os.path.join(OUT, 'sources.json')))
    crit = json.load(open(os.path.join(OUT, 'critical.json')))
    cc = {j['job']: j for j in crit['jobs']}
    rm = json.load(open(os.path.join(OUT, 'realmix.json'))) if os.path.exists(os.path.join(OUT, 'realmix.json')) else dict(jobs=[], missing=['all'])
    R = {j['job']: j for j in rm['jobs']}

    # 1. optima per measured light mix (multi-start Nelder-Mead, optimise.py)
    rep['optimum_Q_p'] = {k: {V: opt[k][V]['Q_p'] for V in opt[k]} for k in opt}

    # 2. critical concentrations
    rep['c_crit'] = {k: dict(c_crit=v['c_crit'], kind=v.get('c_crit_kind'), c_fixed=v.get('c_fixed'), Q_p_base=v['Q_p_base_fixed'])
                     for k, v in cc.items()}
    rep['c_crit_missing'] = crit['missing']

    # 3. realistic mixes: Q_p from MCTrans++ (realmix) + budget sum c/c_crit on the TMX floor
    real = []
    for name, j in R.items():
        V = name.split('|')[0]
        budget = 0.0
        for sp, c in j['metals'].items():
            key = f'tmx|{V[0]}|{sp}'
            if key in cc and cc[key]['c_crit'] > 0:
                budget += c / cc[key]['c_crit']
        real.append(dict(mix=name, Q_p=j['Q_p'], Q_p_fixed_geometry=j.get('Q_p_fixed'), zeff_no_ash=j['zeff_no_ash_at_Te_opt'],
                         metals=j['metals'], unbounded=j.get('unbounded', []), collapse=j.get('collapse'),
                         metal_budget_W_Fe=budget, local=j.get('local')))
    rep['realistic'] = real
    rep['realmix_missing'] = rm.get('missing')

    # 4. plant: scans (upper bounds for a mix that only adds impurity to them) and the realistic-mix points
    plants = {}
    for nm in ('floor', 'trace', 'tmx', 'psp2', 'O3', 'Ar3'):
        rows = LG.load(nm)
        if not rows:
            continue
        for vmax in (3.0e6, 5.0e6):
            for conv, pL in (('ledger', 0.0), ('plant', 0.0), ('plant', 500.0), ('plant', 2000.0)):
                key = f'{nm}|{vmax / 1e6:.0f}MV|{conv}|pL{pL:.0f}'
                plants[key] = plant_summary(rows, vmax, conv, pL)
            plants[f'{nm}|{vmax / 1e6:.0f}MV|ledger|pL0|Qp>=4'] = plant_summary(rows, vmax, 'ledger', 0.0, QP_MIN)
            plants[f'{nm}|{vmax / 1e6:.0f}MV|plant|pL500|Qp>=4'] = plant_summary(rows, vmax, 'plant', 500.0, QP_MIN)
    rep['plants_scan'] = plants
    pr = {}
    for name, j in R.items():
        if j.get('row'):
            r = j['row']
            r.setdefault('length', 20.0)
            for conv, pL in (('ledger', 0.0), ('plant', 0.0), ('plant', 500.0)):
                t = lin(r, 'nominal', conv, pL)
                ta = lin(r, 'adverse', conv, pL)
                if t is None:
                    continue
                L1 = L_for(t, 1.0)
                pr[f'{name}|{conv}|pL{pL:.0f}'] = dict(Q_p=t[4]['Q_p'], L_star_m=L1, P_fus_at_Lstar_MW=(t[4]['P_fus_per_m'] * L1 / 1e6) if L1 else None,
                                                     Q_eng_long_nominal=t[0] / t[2], Q_eng_long_adverse=(ta[0] / ta[2]) if ta else None,
                                                     at_200m_nominal=at(r, L_PROMOTE, 'nominal', conv, pL),
                                                     at_200m_adverse=at(r, L_PROMOTE, 'adverse', conv, pL),
                                                     at_2Lstar_nominal=at(r, 2 * L1, 'nominal', conv, pL) if L1 else None,
                                                     at_2Lstar_adverse=at(r, 2 * L1, 'adverse', conv, pL) if L1 else None)
    rep['plants_realistic'] = pr

    # 5. impurity pumping: removal time tau_p such that c <= c_crit:  1/tau_eff = 1/tau_z + 1/tau_p, c = S tau_eff / N_e
    pump = []
    for V in ('3.0', '5.0'):
        blk = src['V' + V]
        tau_i = blk['point']['tau_i']
        for m in blk['matrix']:
            for sp in ('W', 'Fe'):
                if sp not in m['c'] or m['S_per_s'].get(sp, 0) <= 0:
                    continue
                key = f'tmx|{V[0]}|{sp}'
                if key not in cc:
                    continue
                ccrit = cc[key]['c_crit']
                S, Ne, c = m['S_per_s'][sp], m['N_e'], m['c'][sp]
                tau_z = math.inf if sp in m['unbounded'] else c * Ne / S
                tau_eff = ccrit * Ne / S
                tau_p = None if tau_eff >= tau_z else (1 / (1 / tau_eff - (0 if math.isinf(tau_z) else 1 / tau_z)))
                pump.append(dict(V=V, wall=m['wall'], sources=m['sources'], transport=m['transport'], species=sp, S_per_s=S, c=c,
                                 c_crit=ccrit, c_over_c_crit=c / ccrit, tau_z_s=tau_z, tau_eff_max_s=tau_eff,
                                 tau_pump_needed_s=tau_p, tau_pump_over_tau_i=(tau_p / tau_i) if tau_p else None,
                                 pumping_needed=tau_p is not None,
                                 source_reduction_needed=max(1.0, c / ccrit)))
    rep['pumping'] = pump

    # 6. argon: the most a seeding scheme may let into the core, as an influx (atoms/s per 20 m column) and as an expander puff
    ar = []
    for V in ('3.0', '5.0'):
        blk = src['V' + V]
        key = f'tmx|{V[0]}|Ar' if f'tmx|{V[0]}|Ar' in cc else None
        mix = blk['mixes']['W|central']
        Ne = blk['matrix'][0]['N_e']
        f_reach = mix['meta']['f_reach']
        for t in blk['tau_z']:
            if t['species'] != 'Ar' or t['dep'] != 'vol':
                continue
            if key is None:
                continue
            ccrit = cc[key]['c_crit']
            tz = t['tau_z_s']
            Smax = ccrit * Ne / tz if tz and tz < 1e9 else 0.0
            ar.append(dict(V=V, edge_n=t['edge_n'], edge_T=t['edge_T'], D_an_rel=t['D_an_rel'], tau_z_s=tz, c_crit_Ar=ccrit,
                           S_core_max_per_s=Smax, expander_puff_max_per_s=Smax / f_reach if f_reach > 0 else None,
                           puff_max_Pa_m3_per_s=Smax / f_reach * 1.380649e-23 * 293 if f_reach > 0 else None))
    rep['argon'] = dict(rows=ar, f_reach=src['V3.0']['mixes']['W|central']['meta']['f_reach'],
                        r3_Ar_Zeff3_optimum=opt.get('Ar3', {}), r2_claim=dict(Q_p_Ar_Zeff3=5.31, Q_p_O_Zeff3_max=3.54))

    # 7. neutral density: CX drag alone, MCTrans n0 vs CMFX-inferred edge gas
    ns = src['V3.0']['neutral_scan']
    pt3 = src['V3.0']['point']
    m4 = None
    for a, b in zip(ns, ns[1:]):
        if a['Q_p_cx_drag_only'] >= QP_MIN > b['Q_p_cx_drag_only']:
            m4 = a['n0_mult'] * (b['n0_mult'] / a['n0_mult']) ** ((a['Q_p_cx_drag_only'] - QP_MIN) / (a['Q_p_cx_drag_only'] - b['Q_p_cx_drag_only']))
    cmfx_n0, cmfx_ne = 2.4e14, 3e18     # CMFX (arXiv 2505.23047): POPCON neutral density, middle of the inferred range; n_i,avg 3e18
    rep['neutrals'] = dict(scan=ns, n0_mult_at_Qp4=m4, n0_MCTrans_m3=pt3['n_neutral'], n_e_m3=pt3['n20'] * 1e20,
                           n0_over_ne_reactor=pt3['n_neutral'] / (pt3['n20'] * 1e20), n0_over_ne_CMFX=cmfx_n0 / cmfx_ne,
                           CMFX_over_reactor_ratio=(cmfx_n0 / cmfx_ne) / (pt3['n_neutral'] / (pt3['n20'] * 1e20)))

    json.dump(rep, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=lambda o: None if o is None else float(o))
    # printed digest
    print('optimum Q_p:', {k: rep['optimum_Q_p'][k] for k in ('floor', 'trace', 'tmx', 'psp2', 'O3', 'Ar3') if k in rep['optimum_Q_p']})
    print('c_crit:', {k: '%.3g %s' % (v['c_crit'], v['kind']) for k, v in rep['c_crit'].items()})
    for x in real:
        print('real %-40s Qp %.3f  Zeff %.2f  budget %.2f' % (x['mix'], x['Q_p'], x['zeff_no_ash'], x['metal_budget_W_Fe']))
    for k, v in plants.items():
        mp = v.get('min_plant')
        print('plant %-36s L*=%s  long Qeng nom %.2f adv %s  at200 nom %.3f (%.2f MWe) adv %.3f' % (
            k, '%.0f' % mp['nominal']['L_m'] if mp else '-', v['long_column']['Q_eng_nominal'] if v.get('long_column') else float('nan'),
            ('%.2f' % v['long_column']['Q_eng_adverse']) if v.get('long_column') and v['long_column']['Q_eng_adverse'] else '-',
            v['at_200m']['nominal']['Q_eng'] if v.get('at_200m') else float('nan'),
            v['at_200m']['nominal']['P_net_MWe'] if v.get('at_200m') else float('nan'),
            v['at_200m']['adverse']['Q_eng'] if v.get('at_200m') and v['at_200m']['adverse'] else float('nan')))
    print('neutrals n0 mult at Qp 4: %s; CMFX/reactor n0/ne %.3g' % (m4, rep['neutrals']['CMFX_over_reactor_ratio']))


if __name__ == '__main__':
    main()
