#!/usr/bin/env python3
"""Q_eng ledger, kill/promote test, Mach-bin tables and minimum plant from the MCTrans++ scans.

Energy flow per operating point (MCTrans state, SI). x = B_mid / B_exhaust is the flux
expansion at the plane where the exhaust leaves the rotating column (x = 1/R_m at the throat,
x = 1 at the mid-plane radius, x > 1 in an expander beyond R_mid). Isorotation gives
u_e^2 = u^2 x, so the parallel-loss part of the drive is P_par(x) = P_par_mid * x.

  P_drive(x) = P_visc + P_par_mid x + P_cx                       (drive at the electrodes)
  P_par_mid  = max(MCTrans parallel drive, Gamma m_i u_e^2)        (each lost ion leaves with
               angular momentum m u R; the drive must at least resupply it)
  P_DEC(x)   = Q_par,i + Q_par,e + P_alpha,prompt - 1/2 P_par_mid (1 - x)
               escaping ions climb the centrifugal barrier on the way to radius R_e and hand that
               energy back to the drive circuit (it is why P_par falls with x); what reaches the
               converter is ~ Gamma (T_i + T_e) per ion-electron pair plus prompt alphas
  rotation   = 1/2 P_par_mid x  arrives as azimuthal kinetic energy -> end-wall heat (not DEC)
  heat       = P_alpha + P_drive + P_aux - eta_dc P_DEC  (+ blanket gain on neutrons)
  Gross      = eta_dc P_DEC + eta_th (M_n P_n + heat + P_CIV + P_ins)
  Recirc     = (P_drive + P_CIV + P_ins) / eta_el + P_aux / eta_aux + 0.05 Gross + P_fix
  Q_eng      = Gross / Recirc,  Q_p = P_fus / (P_drive + P_aux)

Heat flux on the end collectors (both ends, area 2 A_mid x normal to B):
  q(x) = [(1 - eta_dc) P_DEC(x) + 1/2 P_par_mid x] / (2 A_mid x)
'qlim' exhaust picks the smallest x >= 1/R_m with q <= q_max ('throat' ignores q, as the
reference paper does; 'mid' is the MCTrans default exhaust radius).
"""
import os, sys, csv, gzip, json, math
import insulator as INS
import civ as CIV

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(HERE)
OUT = os.path.join(TRACK, 'results')

BASELINE = 'bh_O'
VARIANT_ORDER = ['bh_O', 'paper', 'bh', 'bh_C', 'bh_Ar', 'bh_O_pickup', 'clean', 'clean_pickup', 'bh_O_Rmext',
                 'bh_Ar_pickup', 'bh_Ar_rec', 'bh_Ar_rec_pickup', 'bh_O_rec', 'clean_rec']
ETA_DC = [0.34, 0.48, 0.6, 0.7, 0.8]
ETA_EL = 0.9            # electrode / DC supply efficiency (task)
F_AUXLOAD = 0.05        # station auxiliary load fraction of gross (task)
VALID = dict(rho_star=0.2, beta_pct=60.0, MachA=2.0)   # [A] 0-D model validity window
X_MAX = 10.0            # largest expander/flux-expansion ratio considered [A]

PARAMS = {   # [A] ranges; see README
    'pess': dict(eta_th=0.33, M_n=1.08, q_max=5e6,  eta_aux=0.3, ins='hi',  civ='lo'),
    'nom':  dict(eta_th=0.40, M_n=1.15, q_max=10e6, eta_aux=0.4, ins='nom', civ='nom'),
    'opt':  dict(eta_th=0.45, M_n=1.34, q_max=20e6, eta_aux=0.6, ins='lo',  civ='hi'),
}
MACH_BINS = [(3.0, 2.75, 3.25), (3.5, 3.25, 3.75), (4.0, 3.75, 4.25), (4.5, 4.25, 4.75), (5.0, 4.75, 5.25), ('>5.25', 5.25, 1e9)]


def load(name):
    fn = os.path.join(OUT, f'scan_{name}.csv.gz')
    if not os.path.exists(fn):
        return None
    rows = []
    for r in csv.DictReader(gzip.open(fn, 'rt')):
        d = {}
        for k, v in r.items():
            try:
                d[k] = float(v)
            except ValueError:
                d[k] = v if v else float('nan')
        d['R_mid'] = d['gap'] + d['width'] / 2
        rows.append(d)
    return rows


def load_all(name):
    """Rows of scan_<name> plus its low-density extension scan_<name>_low (added after the review)."""
    rows = []
    for nm in (name, name + '_low'):
        d = load(nm)
        if d is not None:
            rows += d
    return rows or None


def is_valid(r):
    return all(r[k] <= v for k, v in VALID.items())


M_I = 2.5 * 1.66053907e-27   # MCTrans 'DT Fuel' ion mass


def gmu2(r):
    """Gamma m_i u_e^2 at the code's exhaust radius: the minimum power to spin up lost ions."""
    ue = r['u_ms'] * r['R_exhaust'] / r['R_mid'] if r['R_mid'] > 0 else r['u_ms']
    return r['fuel_rate'] * M_I * ue ** 2


def p_par(r):
    """Parallel-loss drive at x = 1, floored at Gamma m u_e^2 (task: drive >= Gamma m u^2)."""
    return max(r['P_drive_par_code'], gmu2(r))


def x_for(r, mode, eta, q_max):
    """Flux expansion at the exhaust plane; None if no x meets the heat-flux limit."""
    xt = 1.0 / r['Rm']
    if mode == 'throat':
        return xt
    if mode == 'mid':
        return 1.0
    A2 = 2 * 2 * math.pi * r['R_mid'] * r['width']
    Pp = p_par(r)
    c0 = (1 - eta) * (r['Q_par_i'] + r['Q_par_e'] + r['P_alpha_prompt'] - 0.5 * Pp)
    c1 = ((1 - eta) * 0.5 + 0.5) * Pp
    if c1 >= A2 * q_max:
        return None
    if c0 <= 0:
        return xt
    x = max(xt, c0 / (A2 * q_max - c1))
    return x if x <= X_MAX else None


def ledger(r, eta, mode, p, P_fix=0.0, drive_heat=True):
    P = PARAMS[p] if isinstance(p, str) else p
    x = x_for(r, mode, eta, P['q_max'])
    if x is None:
        return None
    Pp = p_par(r)
    P_drive = r['P_drive_visc'] + Pp * x + r['P_drive_cx']
    P_DEC = max(0.0, r['Q_par_i'] + r['Q_par_e'] + r['P_alpha_prompt'] - 0.5 * Pp * (1 - x))
    A2 = 2 * 2 * math.pi * r['R_mid'] * r['width']
    q = ((1 - eta) * P_DEC + 0.5 * Pp * x) / (A2 * x)
    P_aux = r['P_aux']
    P_fus = r['P_alpha_fus'] + r['P_neutron']
    R_ins = r['R_mid'] * math.sqrt(x) + 0.3
    P_ins = 2 * INS.insulator(r['V'], r['P_neutron'], r['length'], R_ins, case=P['ins'])['P_leak_W_per_end']
    P_civ = CIV.civ_point(r, x, P['civ'])['P_CIV_W']
    heat = r['P_alpha_fus'] + P_drive + P_aux - eta * P_DEC + P_civ + P_ins
    if not drive_heat:   # check only: electrical input (drive, aux, CIV, insulator) not recovered as heat
        heat = max(0.0, r['P_alpha_fus'] - eta * P_DEC)
    gross = eta * P_DEC + P['eta_th'] * (P['M_n'] * r['P_neutron'] + heat)
    recirc = (P_drive + P_civ + P_ins) / ETA_EL + P_aux / P['eta_aux'] + F_AUXLOAD * gross + P_fix
    return dict(x=x, q_end_MWm2=q / 1e6, P_drive=P_drive, P_DEC=P_DEC, P_fus=P_fus, P_ins=P_ins, P_civ=P_civ,
                gross=gross, recirc=recirc, Q_eng=gross / recirc, Q_p=P_fus / (P_drive + P_aux),
                P_net=gross - recirc)


def mach_bin(M):
    for lab, lo, hi in MACH_BINS:
        if lo <= M < hi:
            return lab
    return None


def best(rows, key, eta, mode, p, vmax=3.0e6, P_fix=0.0, extra=None):
    """Point with the largest `key` among valid rows with V <= vmax. Returns (row, ledger)."""
    bb = (None, None)
    for r in rows:
        if r['V'] > vmax + 1 or not is_valid(r) or (extra and not extra(r)):
            continue
        L = ledger(r, eta, mode, p, P_fix)
        if L and (bb[1] is None or L[key] > bb[1][key]):
            bb = (r, L)
    return bb


def describe(r, L):
    if r is None:
        return None
    keep = ['V', 'Bmax', 'Rm', 'Bmid', 'n20', 'dens_scale', 'aux_level', 'P_aux', 'width', 'Te_keV', 'Ti_keV', 'Mach', 'MachA',
            'rho_star', 'beta_pct', 'P_alpha_fus', 'P_neutron', 'P_drive_visc', 'P_drive_par_code', 'P_drive_cx',
            'Q_par_i', 'Q_par_e', 'E_kin', 'capacitance']
    d = {k: r[k] for k in keep}
    d.update({k: (round(v, 4) if isinstance(v, float) else v) for k, v in L.items()})
    return d


def min_plant(rows, eta, p, P_fix, vmax=3.0e6, mode='qlim', qp_min=None, pick='P_fus', L_min=None):
    """Smallest fusion power with Q_eng = 1 when fixed loads P_fix (+ insulator leakage) do not scale
    with the column length L (MCTrans is linear in L: verified in benchmark.py).
    qp_min: only points whose Q_p (L-independent) is at least qp_min.
    L_min: only plants whose Q_eng = 1 length is at least L_min (0-D needs a column long next to its radius).
    pick='P_fus': smallest fusion power at Q_eng = 1; pick='L': shortest column at Q_eng = 1; pick='L15': shortest column that reaches Q_eng = 1.5."""
    P = PARAMS[p]
    bestp = None
    for r in rows:
        if r['V'] > vmax + 1 or not is_valid(r):
            continue
        L0 = ledger(r, eta, mode, p, 0.0)
        if not L0 or (qp_min is not None and L0['Q_p'] < qp_min):
            continue
        Lc = r['length']
        P_ins_term = L0['P_ins'] * (1 / ETA_EL - (1 - F_AUXLOAD) * P['eta_th'])   # leakage is per end, not per metre
        g = (L0['gross'] - P['eta_th'] * L0['P_ins']) / Lc
        rr = (L0['recirc'] - F_AUXLOAD * L0['gross'] - L0['P_ins'] / ETA_EL) / Lc
        denom = (1 - F_AUXLOAD) * g - rr
        if denom <= 0:
            continue
        Lstar = (P_fix + P_ins_term) / denom
        Pf = L0['P_fus'] / Lc * Lstar
        if L_min is not None and Lstar < L_min:
            continue
        L15 = (1.5 * (P_fix + P_ins_term) / ((1 - 1.5 * F_AUXLOAD) * g - 1.5 * rr)
               if (1 - 1.5 * F_AUXLOAD) * g > 1.5 * rr else None)
        if pick == 'L15':
            if L15 is None or (bestp is not None and L15 >= bestp['L_for_Qeng_1p5_m']):
                continue
        elif pick == 'L':
            if bestp is not None and Lstar >= bestp['L_star_m']:
                continue
        elif bestp is not None and Pf / 1e6 >= bestp['P_fus_at_Qeng1_MW']:
            continue
        if True:
            bestp = dict(P_fus_at_Qeng1p5_MW=(L0['P_fus'] / Lc * L15 / 1e6) if L15 else None,
                         point=describe(r, L0), L_star_m=Lstar, P_fus_at_Qeng1_MW=Pf / 1e6,
                         Q_eng_long_column=g * (1 - F_AUXLOAD) / rr if rr > 0 else float('inf'),
                         L_for_Qeng_1p5_m=(1.5 * (P_fix + P_ins_term) / ((1 - 1.5 * F_AUXLOAD) * g - 1.5 * rr)
                                           if (1 - 1.5 * F_AUXLOAD) * g > 1.5 * rr else None),
                         P_net_MW_at_2Lstar=(2 * Lstar * ((1 - F_AUXLOAD) * g - rr) - (P_fix + P_ins_term)) / 1e6)
    return bestp


def fmt_table(rows, cols):
    out = ['| ' + ' | '.join(cols) + ' |', '|' + '---|' * len(cols)]
    for r in rows:
        out.append('| ' + ' | '.join(str(r.get(c, '')) for c in cols) + ' |')
    return '\n'.join(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    data = {}
    for name in VARIANT_ORDER:
        d = load_all(name)
        if d is not None:
            data[name] = d
    base = data[BASELINE]
    nvalid = sum(is_valid(r) for r in base)
    nvalid3 = sum(1 for r in base if is_valid(r) and r['V'] <= 3e6 + 1)
    nvalid3_main = sum(1 for r in (load(BASELINE) or []) if is_valid(r) and r['V'] <= 3e6 + 1)
    print(f'{BASELINE}: {len(base)} hot rows, {nvalid} inside validity window, {nvalid3} of them at V <= 3 MV '
          f'({nvalid3_main} from the main grid, {nvalid3 - nvalid3_main} from the low-density extension)', flush=True)

    # ---- kill / promote test (baseline, V <= 3 MV) ----
    test = {}
    for p in PARAMS:
        for mode in ('qlim', 'throat', 'mid'):
            for eta in ETA_DC:
                r, L = best(base, 'Q_eng', eta, mode, p)
                rq, Lq = best(base, 'Q_p', eta, mode, p)
                test[f'{p}|{mode}|{eta}'] = dict(Q_eng_max=L and round(L['Q_eng'], 3), Q_p_max=Lq and round(Lq['Q_p'], 3),
                                                 at=describe(r, L), at_qp=describe(rq, Lq))
    k = lambda p, mode='qlim', eta=0.6: test[f'{p}|{mode}|{eta}']
    qe_nom, qe_opt = k('nom')['Q_eng_max'] or 0, k('opt')['Q_eng_max'] or 0
    qp_nom, qp_opt = k('nom')['Q_p_max'] or 0, k('opt')['Q_p_max'] or 0
    kill_eng = qe_nom < 1 and qe_opt < 1
    kill_qp = qp_nom < 4 and qp_opt < 4
    promote = qe_nom >= 1.5
    if kill_eng or kill_qp:
        verdict = 'killed'
    elif promote:
        verdict = 'promoted'
    else:
        verdict = 'survives'

    # ---- per-voltage table (baseline, nominal, eta 0.6 and 0.8) ----
    vt = []
    for V in sorted({r['V'] for r in base}):
        row = dict(V_MV=V / 1e6)
        for mode in ('throat', 'mid', 'qlim'):
            for eta in (0.6, 0.8):
                r, L = best(base, 'Q_eng', eta, mode, 'nom', vmax=V, extra=lambda rr, V=V: abs(rr['V'] - V) < 1)
                row[f'Qeng_{mode}_{eta}'] = L and round(L['Q_eng'], 2)
            r, L = best(base, 'Q_p', 0.6, mode, 'nom', vmax=V, extra=lambda rr, V=V: abs(rr['V'] - V) < 1)
            row[f'Qp_{mode}'] = L and round(L['Q_p'], 2)
        r, L = best(base, 'Q_eng', 0.6, 'qlim', 'opt', vmax=V, extra=lambda rr, V=V: abs(rr['V'] - V) < 1)
        row['Qeng_qlim_0.6_opt'] = L and round(L['Q_eng'], 2)
        if L:
            row.update(dict(Mach=r['Mach'], Bmax=r['Bmax'], Rm=r['Rm'], w=r['width'], aux=r['aux_level'], x=round(L['x'], 3),
                            q=round(L['q_end_MWm2'], 1), Pfus_MW=round(L['P_fus'] / 1e6, 1)))
        vt.append(row)

    # ---- Mach-bin table (baseline, V <= 3 MV and all V, nominal, eta 0.6 qlim and throat) ----
    mt = []
    for lab, lo, hi in MACH_BINS:
        row = dict(Mach=lab)
        for vmax, tag in ((3.0e6, 'le3MV'), (5.0e6, 'all')):
            for mode in ('qlim', 'throat'):
                r, L = best(base, 'Q_eng', 0.6, mode, 'nom', vmax=vmax, extra=lambda rr, lo=lo, hi=hi: lo <= rr['Mach'] < hi)
                row[f'Qeng_{mode}_{tag}'] = L and round(L['Q_eng'], 2)
                r, L = best(base, 'Q_p', 0.6, mode, 'nom', vmax=vmax, extra=lambda rr, lo=lo, hi=hi: lo <= rr['Mach'] < hi)
                row[f'Qp_{mode}_{tag}'] = L and round(L['Q_p'], 2)
        row['n_valid_le3MV'] = sum(1 for rr in base if is_valid(rr) and rr['V'] <= 3e6 + 1 and lo <= rr['Mach'] < hi)
        mt.append(row)

    # ---- eta_dc sweep at V <= 3 MV ----
    et = []
    for eta in ETA_DC:
        row = dict(eta_dc=eta)
        for p in PARAMS:
            for mode in ('qlim', 'throat'):
                row[f'{p}_{mode}'] = test[f'{p}|{mode}|{eta}']['Q_eng_max']
        et.append(row)

    # ---- variants (sensitivity), V <= 3 MV ----
    vs = []
    for name, rows in data.items():
        row = dict(variant=name, n_rows=len(rows), n_valid=sum(is_valid(r) for r in rows))
        for p in ('nom', 'opt'):
            for mode in ('qlim', 'throat'):
                r, L = best(rows, 'Q_eng', 0.6, mode, p)
                row[f'Qeng_{p}_{mode}_0.6'] = L and round(L['Q_eng'], 2)
                r, L = best(rows, 'Q_eng', 0.8, mode, p)
                row[f'Qeng_{p}_{mode}_0.8'] = L and round(L['Q_eng'], 2)
            r, L = best(rows, 'Q_p', 0.6, 'qlim', p)
            row[f'Qp_{p}_qlim'] = L and round(L['Q_p'], 2)
        r, L = best(rows, 'Q_p', 0.6, 'throat', 'nom')
        row['Qp_throat'] = L and round(L['Q_p'], 2)
        r, L = best(rows, 'Q_p', 0.6, 'qlim', 'nom')
        if L:
            row.update(Qp_nom_at_s=r['dens_scale'], Qp_nom_at_V_MV=r['V'] / 1e6, Qp_nom_Pfus_MW_per_20m=round(L['P_fus'] / 1e6 * 20 / r['length'], 3))
        qps = [row.get('Qp_nom_qlim') or 0, row.get('Qp_opt_qlim') or 0]
        row['passes_Qp4'] = max(qps) >= 4
        row['dens_scales'] = ' '.join(f'{x:g}' for x in sorted({rr['dens_scale'] for rr in rows}))
        vs.append(row)

    # ---- by density (added after the review): best Q_p and Q_eng per density scale, V <= 3 MV, eta 0.6, qlim ----
    dt = []
    for name, rows in data.items():
        if name == 'bh_O_Rmext':
            continue
        for sc in sorted({rr['dens_scale'] for rr in rows}):
            ex = lambda rr, sc=sc: abs(rr['dens_scale'] - sc) < 1e-9
            row = dict(variant=name, dens_scale=sc,
                       n_valid_le3MV=sum(1 for rr in rows if ex(rr) and is_valid(rr) and rr['V'] <= 3e6 + 1))
            for p in ('nom', 'opt'):
                r, L = best(rows, 'Q_p', 0.6, 'qlim', p, extra=ex)
                row[f'Qp_{p}'] = L and round(L['Q_p'], 2)
                if p == 'nom' and L:
                    row.update(Qp_nom_V_MV=r['V'] / 1e6, Qp_nom_Bmax=r['Bmax'], Qp_nom_Rm=r['Rm'], Qp_nom_aux=r['aux_level'],
                               Qp_nom_n20=round(r['n20'], 4), Qp_nom_Te=round(r['Te_keV'], 1), Qp_nom_Ti=round(r['Ti_keV'], 1),
                               Qp_nom_Mach=round(r['Mach'], 2), Qp_nom_beta_pct=round(r['beta_pct'], 1),
                               Qp_nom_Pfus_MW_per_20m=round(L['P_fus'] / 1e6 * 20 / r['length'], 4),
                               Qp_nom_Qeng=round(L['Q_eng'], 2))
                r, L = best(rows, 'Q_eng', 0.6, 'qlim', p, extra=ex)
                row[f'Qeng_{p}'] = L and round(L['Q_eng'], 2)
            dt.append(row)

    # ---- where the converter energy goes: reference-like point decomposition ----
    ref = json.load(open(os.path.join(OUT, 'reference.json')))['pristine_mid_exhaust']
    rr = dict(ref); rr.update(V=5e6, Rm=6.0, gap=1.5, width=0.25, length=20.0, R_mid=1.625, P_aux=0.0)
    decomp = {}
    for mode in ('throat', 'mid', 'qlim'):
        L = ledger(rr, 0.6, mode, 'nom')
        decomp[mode] = L and {kk: round(v / 1e6, 3) if kk not in ('x', 'Q_eng', 'Q_p', 'q_end_MWm2') else round(v, 3)
                              for kk, v in L.items()}
    Gamma_T = rr['fuel_rate'] * (rr['Ti_keV'] + rr['Te_keV']) * 1.602176634e-16
    decomp['Gamma_Ti_plus_Te_MW'] = round(Gamma_T / 1e6, 3)
    decomp['Q_par_i_plus_Q_par_e_MW'] = round((rr['Q_par_i'] + rr['Q_par_e']) / 1e6, 3)

    # ---- drive check: parallel-loss drive vs Gamma m u_e^2 (angular momentum carried out) ----
    decomp['Gamma_m_ue2_MW'] = round(gmu2(rr) / 1e6, 3)
    decomp['P_drive_par_code_MW'] = round(rr['P_drive_par_code'] / 1e6, 3)
    rat = sorted(r['P_drive_par_code'] / gmu2(r) for r in base if is_valid(r) and gmu2(r) > 0)
    drive_check = dict(note='P_drive_par (MCTrans, mid exhaust) / (Gamma m_i u_e^2), valid baseline rows; the ledger uses max(code, Gamma m u_e^2)',
                       n=len(rat), min=round(rat[0], 3), median=round(rat[len(rat) // 2], 3), max=round(rat[-1], 3)) if rat else {}

    # ---- drive-heat recovery check (review): same best points, drive/aux/CIV/insulator heat not recovered ----
    dh = {}
    for p in ('nom', 'opt'):
        for key in ('at', 'at_qp'):
            pt = k(p)[key]
            if not pt:
                continue
            r0 = next(rr for rr in base if all(abs(rr[c] - pt[c]) < 1e-9 for c in ('V', 'Bmax', 'Rm', 'dens_scale', 'aux_level', 'width')))
            L1, L0 = ledger(r0, 0.6, 'qlim', p), ledger(r0, 0.6, 'qlim', p, drive_heat=False)
            dh[f'{p}|best_{"Qeng" if key == "at" else "Qp"}_point'] = dict(Q_eng_with_drive_heat=round(L1['Q_eng'], 3),
                                                                           Q_eng_without_drive_heat=round(L0['Q_eng'], 3),
                                                                           V=r0['V'], dens_scale=r0['dens_scale'])
    # best point when drive heat is not recovered (re-optimised)
    for p in ('nom', 'opt'):
        bb = None
        for rr in base:
            if rr['V'] > 3e6 + 1 or not is_valid(rr):
                continue
            L0 = ledger(rr, 0.6, 'qlim', p, drive_heat=False)
            if L0 and (bb is None or L0['Q_eng'] > bb):
                bb = L0['Q_eng']
        dh[f'{p}|best_without_drive_heat'] = bb and round(bb, 3)

    # ---- minimum plant ----
    mp = {}
    mps = {}
    mp20 = {}
    for P_fix in (3e6, 5e6, 10e6):
        for eta in (0.6, 0.8):
            for p in ('nom', 'opt'):
                for vmax in (3e6, 5e6):
                    mp[f'Pfix{P_fix/1e6:g}MW|eta{eta}|{p}|Vmax{vmax/1e6:g}MV'] = min_plant(base, eta, p, P_fix, vmax)
                    # review round: the smallest-P_fus plant sits at very low density (km-long column); also report the shortest column
                    mps[f'Pfix{P_fix/1e6:g}MW|eta{eta}|{p}|Vmax{vmax/1e6:g}MV'] = min_plant(base, eta, p, P_fix, vmax, pick='L')
                    # smallest fusion power among plants at least 20 m long (the paper's length, about 11x the 1.8 m outer radius) [A]
                    mp20[f'Pfix{P_fix/1e6:g}MW|eta{eta}|{p}|Vmax{vmax/1e6:g}MV'] = min_plant(base, eta, p, P_fix, vmax, L_min=20.0)

    # ---- plants that pass Q_p >= 4 (review): per variant, smallest plant among points with Q_p >= 4 ----
    pp = []
    for name, rows in data.items():
        for P_fix in (3e6, 5e6):
            for p in ('nom', 'opt'):
                v = min_plant(rows, 0.6, p, P_fix, 3e6, qp_min=4.0, pick='L15')
                row = dict(variant=name, P_fix_MW=P_fix / 1e6, ledger=p, passes_Qp4=v is not None)
                if v:
                    pt = v['point']
                    row.update(L_star_m=round(v['L_star_m'], 1), P_fus_at_Qeng1_MW=round(v['P_fus_at_Qeng1_MW'], 2),
                               Q_eng_long_column=round(v['Q_eng_long_column'], 3),
                               L_for_Qeng_1p5_m=v['L_for_Qeng_1p5_m'] and round(v['L_for_Qeng_1p5_m'], 1),
                               P_fus_at_Qeng1p5_MW=v['P_fus_at_Qeng1p5_MW'] and round(v['P_fus_at_Qeng1p5_MW'], 1),
                               P_fus_MW_per_m=round(pt['P_fus'] / 1e6 / 20.0, 4), Q_p=round(pt['Q_p'], 2),
                               V_MV=pt['V'] / 1e6, Bmax=pt['Bmax'], Rm=pt['Rm'], dens_scale=pt['dens_scale'], width=pt['width'],
                               Te=pt['Te_keV'], Ti=pt['Ti_keV'], Mach=pt['Mach'])
                pp.append(row)

    # ---- per-point CSV (baseline, valid, nominal, eta 0.6, qlim and throat) ----
    cols = ['V', 'Bmax', 'Rm', 'dens_scale', 'aux_level', 'width', 'Mach', 'MachA', 'rho_star', 'beta_pct', 'Te_keV', 'Ti_keV']
    with gzip.open(os.path.join(OUT, 'ledger_points_bh_O.csv.gz'), 'wt', newline='') as f:
        w = csv.writer(f)
        lk = ['x', 'q_end_MWm2', 'P_fus', 'P_drive', 'P_DEC', 'gross', 'recirc', 'Q_eng', 'Q_p']
        w.writerow(cols + [f'{m}_{c}' for m in ('qlim', 'throat') for c in lk])
        for r in base:
            if not is_valid(r):
                continue
            line = [r[c] for c in cols]
            for mode in ('qlim', 'throat'):
                L = ledger(r, 0.6, mode, 'nom')
                line += [('%.4g' % L[c]) if L else '' for c in lk]
            w.writerow(line)
    for fn, tab in (('ledger_by_voltage.csv', vt), ('ledger_by_mach.csv', mt), ('ledger_eta_dc.csv', et), ('ledger_variants.csv', vs), ('ledger_by_density.csv', dt), ('ledger_qp4_plants.csv', pp)):
        keys = list(dict.fromkeys(kk for t in tab for kk in t))
        with open(os.path.join(OUT, fn), 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(tab)

    out = dict(
        concept='centrifugal mirror (DT, 0-D MCTrans++) with end-loss direct converter',
        verdict=verdict,
        rules=dict(kill='Q_eng < 1 at every valid point with V <= 3 MV and eta_dc <= 0.6 (nominal AND optimistic ledger), '
                        'or max Q_p < 4 at V <= 3 MV (nominal AND optimistic)',
                   promote='Q_eng >= 1.5 at V <= 3 MV with eta_dc <= 0.6, nominal ledger',
                   exhaust='qlim: smallest flux expansion that keeps end-collector heat flux <= q_max'),
        kill_test=dict(Q_eng_max_nom=qe_nom, Q_eng_max_opt=qe_opt, Q_p_max_nom=qp_nom, Q_p_max_opt=qp_opt,
                       kill_on_Q_eng=kill_eng, kill_on_Q_p=kill_qp, promote=promote,
                       note='kill takes precedence over promote; promote is reported for information',
                       best_qp_nom=k('nom')['at_qp'], best_qp_opt=k('opt')['at_qp'],
                       best_nom=k('nom')['at'], best_opt=k('opt')['at'],
                       throat_exhaust_paper_assumption=dict(Q_eng_max_nom=k('nom', 'throat')['Q_eng_max'], Q_p_max=k('nom', 'throat')['Q_p_max'],
                                                            at=k('nom', 'throat')['at'])),
        params=PARAMS, eta_el=ETA_EL, aux_load=F_AUXLOAD, validity=VALID,
        n_rows=len(base), n_valid=nvalid, n_valid_le3MV=nvalid3, n_valid_le3MV_main_grid=nvalid3_main,
        reference_point_decomposition_MW=decomp,
        drive_check=drive_check, drive_heat_check=dh,
        by_voltage=vt, by_mach=mt, eta_dc_sweep=et, variants=vs, by_density=dt, minimum_plant=mp, minimum_plant_shortest=mps, minimum_plant_L20=mp20, qp4_plants=pp, all_tests=test)
    json.dump(out, open(os.path.join(OUT, 'verdict.json'), 'w'), indent=1, default=str)
    print('VERDICT', verdict, json.dumps(out['kill_test'], default=str)[:600])
    print(fmt_table(vt, list(vt[0])))
    print(fmt_table(mt, list(mt[0])))
    print(fmt_table(et, list(et[0])))
    print(fmt_table(vs, list(dict.fromkeys(kk for t in vs for kk in t))))
    print(fmt_table(dt, list(dict.fromkeys(kk for t in dt for kk in t))))
    print(json.dumps(decomp, indent=0))
    print('drive heat check', json.dumps(dh))
    print(fmt_table(pp, list(dict.fromkeys(kk for t in pp for kk in t))))
    for kk, v in list(mp.items()) + [('shortest|' + a, b) for a, b in mps.items()] + [('L>=20m|' + a, b) for a, b in mp20.items()]:
        print(kk, v and dict(L=round(v['L_star_m'], 1), Pfus=round(v['P_fus_at_Qeng1_MW'], 1), V=v['point']['V'], M=v['point']['Mach'],
                             Qlong=round(v['Q_eng_long_column'], 3), s=v['point']['dens_scale'],
                             L15=v['L_for_Qeng_1p5_m'] and round(v['L_for_Qeng_1p5_m'], 1)))


if __name__ == '__main__':
    main()
