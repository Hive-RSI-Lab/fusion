#!/usr/bin/env python3
"""Reviewer check of the Part C optimum (central W mix, 3 MV, Q_p 4.01 found by the track's own Nelder-Mead started
from the track's local point).  (1) Re-evaluate the track's optimise.point at that point and at +-2% neighbours in
s, w and R_m (is it a smooth maximum or solver noise?).  (2) Recompute Q_p there with the reviewer's own config
writer, own parser and own Q_p formula (same method as recompute_qp.py Part A), using the self-consistent mix row.
Run: python3 review/nm_point_check.py  -> review/results/nm_point_check.json"""
import os, sys, json, math, re, subprocess
import multiprocessing as MPR
HERE = os.path.dirname(os.path.abspath(__file__)); TRACK = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(TRACK, '..', '..', '..', '..'))
BIN = os.path.join(REPO, '.envs', 'mctrans', 'MCTrans-r3', 'MCTrans++')
sys.path.insert(0, os.path.join(TRACK, 'code'))
import optimise as OPT, atomic as AT
SCR = os.path.join(os.environ['TMPDIR'], 'a8917-r3-centrifugal-impurity-rev', 'review_runs'); os.makedirs(SCR, exist_ok=True)
AMU = 1.66053907e-27; MI = 2.5 * AMU
rec = [j for j in json.load(open(os.path.join(TRACK, 'results', 'realmix.json')))['jobs'] if j['job'] == '3.0|W|central|screened'][0]
MIX = dict(rec['imp'])
pc = json.load(open(os.path.join(HERE, 'results', 'recompute_qp.json')))['partC']
b = max((p for p in pc['per_start'] if p.get('Q_p')), key=lambda p: p['Q_p'])
S0, W0, R0 = b['dens_scale'], b['width'], b['Rm']
PTS = [('best', S0, W0, R0)] + [(f'{n}{"+" if k > 1 else "-"}', S0 * (k if n == 's' else 1), W0 * (k if n == 'w' else 1),
                                  min(12.0, R0 * (k if n == 'Rm' else 1))) for n in ('s', 'w', 'Rm') for k in (0.98, 1.02)]

def ev(p):
    lab, s, w, Rm = p
    r, L = OPT.point(3e6, s, w, Rm, dict(imp=MIX, pickup=True))
    if L is None:
        return dict(label=lab, s=s, w=w, Rm=Rm, Q_p=None, valid=r is not None and False)
    keep = {k: r.get(k) for k in ('Te_keV', 'Ti_keV', 'zeff', 'f_fuel', 'rad_ratio', 'c_He', 'n20', 'Bmid', 'width', 'Rm',
                                   'rho_star', 'beta_pct', 'MachA', 'S_VISC', 'S_KAPPA', 'S_PAR', 'S_EI', 'S_CLASS')}
    return dict(label=lab, s=s, w=w, Rm=Rm, Q_p=L['Q_p'], P_fus_kW_per_m=L['P_fus'] / 20e3, x=L['x'], row=keep)

def own(row, Rm):
    imp = dict(MIX); imp['He'] = row['c_He']; Te = row['Te_keV']
    Z = {s: AT.zbar(s, Te) for s in imp}
    f = 1 - sum(c * Z[s] for s, c in imp.items()); ze = f + sum(c * Z[s] ** 2 for s, c in imp.items())
    rad = (f + sum(c * AT.cooling(s, Te) / (AT.C_BREMS * math.sqrt(Te)) for s, c in imp.items())) / ze
    env = {'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': f, 'MCT_PICKUP_HEATING': 1, 'MCT_ION_FRACTION': f,
           'MCT_RECOMB_EION_KEV': Te * (rad - 1) / ((ze - f) / ze)}
    for k in ('S_VISC', 'S_KAPPA', 'S_PAR', 'S_EI', 'S_CLASS'):
        env['MCT_' + k] = row[k]
    conf = (f'Mode = "SteadyState"\n[algorithm]\nUseAmbipolarPhi = true\nIncludeChargeExchangeLosses = true\n[configuration]\n'
            f'IonSpecies = "DT Fuel"\nIonToElectronTemperatureRatio = 1.0\nZeff = {ze!r}\nElectronDensity = {row["n20"]!r}\n'
            f'Voltage = 3000000.0\nCentralCellField = {row["Bmid"]!r}\nThroatField = 25.0\nAxialGapDistance = 1.5\n'
            f'PlasmaColumnWidth = {row["width"]!r}\nWallRadius = {1.5 + row["width"] + 1.25!r}\nPlasmaLength = 20.0\n'
            f'AuxiliaryHeating = 0.0\nIncludeAlphaHeating = true\nReportNuclearDiagnostics = true\n')
    path = os.path.join(SCR, 'nm_best.conf'); open(path, 'w').write(conf)
    e = {k: v for k, v in os.environ.items() if not k.startswith('MCT_')}; e.update({k: str(v) for k, v in env.items()})
    txt = subprocess.run([BIN, path], capture_output=True, text=True, env=e, timeout=300).stdout
    SI = {'': 1, 'k': 1e3, 'M': 1e6, 'G': 1e9}
    def g(pat, unit=True):
        m = re.search(pat + r'\s*([-+]?[0-9.]+(?:e[-+]?[0-9]+)?)\s*' + (r'([kMG]?)W' if unit else ''), txt)
        return float(m.group(1)) * (SI[m.group(2)] if unit else 1.0)
    o = dict(Pa=g(r'Fusion Power Output as Alphas:'), Pn=g(r'as Neutrons:'), Pv=g(r'Power Loss from viscous torque'),
             Pp=g(r'Power Loss from parallel loss'), Pcx=g(r'Power Loss from charge exchange'), u=g(r'Velocity is', False),
             rate=g(r'Plasma must be provided at a rate of', False), Rex=g(r'Exhaust radius is', False),
             Te=g(r'Electron Temperature is', False), Ti=g(r'Ion Temperature is', False))
    gmu2 = o['rate'] * MI * (o['u'] * o['Rex'] / (1.5 + row['width'] / 2)) ** 2
    Pf = o['Pa'] + o['Pn']
    return dict(own_f=f, own_zeff=ze, code=o, gmu2=gmu2, floor_binds=gmu2 > o['Pp'],
                Q_p_own=Pf / (o['Pv'] + max(o['Pp'], gmu2) / Rm + o['Pcx']), P_fus_kW_per_m=Pf / 20e3)

if __name__ == '__main__':
    with MPR.get_context('fork').Pool(4) as p:
        out = p.map(ev, PTS)
    best = out[0]
    res = dict(point=dict(s=S0, w=W0, Rm=R0), track_point=out, own=own(best['row'], R0) if best.get('row') else None)
    json.dump(res, open(os.path.join(HERE, 'results', 'nm_point_check.json'), 'w'), indent=1, default=float)
    for o in out:
        print(o['label'], o['Q_p'] and round(o['Q_p'], 4), o.get('P_fus_kW_per_m'))
    print('own Q_p at best:', res['own'] and round(res['own']['Q_p_own'], 4), 'zeff', res['own'] and round(res['own']['own_zeff'], 3))
