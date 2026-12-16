#!/usr/bin/env python3
"""Reviewer's independent recompute of the decisive number: Q_p of the central realistic mix at 3 MV
(W electrodes and wall, TMX light floor C/N/O 0.4% each, screened radial profile), claimed 3.87 < 4.

Part A  own MCTrans++ config writer and own output parser (not the track's mct.py); one pass of the r3 binary at
        the track's converged point, with f, Z_eff and the radiation multiplier recomputed here from the mix.
        The multi-species transport factors S_* are taken from the track record (hand-checked, not rederived).
        Q_p recomputed here from the raw code output: P_fus / (P_visc + max(P_par, Gamma m u_e^2) x + P_cx),
        x = throat (1/R_m) or the 10 MW/m^2 collector limit.
Part B  sensitivity of that Q_p to the edge neutral density (P_cx scales with n0 at fixed plasma).
Part C  does the track's 20-step local search hide Q_p >= 4?  Full Nelder-Mead (track's solver, 70 evaluations)
        from 4 starts (including the track's local point) for the central W mix.  RUN_C=0 skips it.
Writes review/results/recompute_qp.json.  Run:  python3 review/recompute_qp.py
"""
import os, sys, json, math, re, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(TRACK, '..', '..', '..', '..'))
BIN = os.path.join(REPO, '.envs', 'mctrans', 'MCTrans-r3', 'MCTrans++')
sys.path.insert(0, os.path.join(TRACK, 'code'))
import atomic as AT          # Mavrin/TORAX tables (Zbar, cooling): reused, spot-checked against C_BREMS by hand
SCR = os.path.join(os.environ.get('TMPDIR', tempfile.gettempdir()), 'a8917-r3-centrifugal-impurity-rev', 'review_runs')
os.makedirs(SCR, exist_ok=True)
OUT = os.path.join(HERE, 'results'); os.makedirs(OUT, exist_ok=True)
AMU, QE = 1.66053907e-27, 1.602176634e-19
MI = 2.5 * AMU

rec = [j for j in json.load(open(os.path.join(TRACK, 'results', 'realmix.json')))['jobs'] if j['job'] == '3.0|W|central|screened'][0]
row = rec['row']

# ---- own mix arithmetic ----
imp = dict(rec['imp']); imp['He'] = row['c_He']
Te = row['Te_keV']
Z = {s: AT.zbar(s, Te) for s in imp}
f = 1 - sum(c * Z[s] for s, c in imp.items())
ze = f + sum(c * Z[s] ** 2 for s, c in imp.items())
brems_ref = AT.C_BREMS * math.sqrt(Te)
rad = (f + sum(c * AT.cooling(s, Te) / brems_ref for s, c in imp.items())) / ze
share = (ze - f) / ze
env = {'MCT_REACTIVITY': 'BH', 'MCT_FUEL_FRACTION': f, 'MCT_PICKUP_HEATING': 1, 'MCT_ION_FRACTION': f,
       'MCT_RECOMB_EION_KEV': Te * (rad - 1) / share}
for k in ('S_VISC', 'S_KAPPA', 'S_PAR', 'S_EI', 'S_CLASS'):
    env['MCT_' + k] = row[k]

conf = f'''Mode = "SteadyState"
[algorithm]
UseAmbipolarPhi = true
IncludeChargeExchangeLosses = true
[configuration]
IonSpecies = "DT Fuel"
IonToElectronTemperatureRatio = 1.0
Zeff = {ze!r}
ElectronDensity = {row['n20']!r}
Voltage = 3000000.0
CentralCellField = {row['Bmid']!r}
ThroatField = 25.0
AxialGapDistance = 1.5
PlasmaColumnWidth = {row['width']!r}
WallRadius = {1.5 + row['width'] + 1.25!r}
PlasmaLength = 20.0
AuxiliaryHeating = 0.0
IncludeAlphaHeating = true
ReportNuclearDiagnostics = true
'''
path = os.path.join(SCR, 'central_W.conf'); open(path, 'w').write(conf)
e = {k: v for k, v in os.environ.items() if not k.startswith('MCT_')}; e.update({k: str(v) for k, v in env.items()})
txt = subprocess.run([BIN, path], capture_output=True, text=True, env=e, timeout=300).stdout
open(os.path.join(SCR, 'central_W.out'), 'w').write(txt)

SI = {'': 1, 'k': 1e3, 'M': 1e6, 'G': 1e9}
def grab(pat, unit=True):
    m = re.search(pat + r'\s*([-+]?[0-9.]+(?:e[-+]?[0-9]+)?)\s*' + (r'([kMG]?)W' if unit else ''), txt)
    return float(m.group(1)) * (SI[m.group(2)] if unit else 1.0)
o = dict(P_alpha=grab(r'Fusion Power Output as Alphas:'), P_n=grab(r'as Neutrons:'),
         P_visc=grab(r'Power Loss from viscous torque'), P_par=grab(r'Power Loss from parallel loss'),
         P_cx=grab(r'Power Loss from charge exchange'), u=grab(r'Velocity is', False),
         rate=grab(r'Plasma must be provided at a rate of', False), Rex=grab(r'Exhaust radius is', False),
         Te=grab(r'Electron Temperature is', False), Ti=grab(r'Ion Temperature is', False),
         n0=grab(r'steady-state neutral density of', False))
Rmid = 1.5 + row['width'] / 2
gmu2 = o['rate'] * MI * (o['u'] * o['Rex'] / Rmid) ** 2
pp = max(o['P_par'], gmu2)
Pf = o['P_alpha'] + o['P_n']
Rm = row['Rm']
qp = lambda x, kcx=1.0: Pf / (o['P_visc'] + pp * x + kcx * o['P_cx'])
A = dict(own_mix=dict(f=f, zeff=ze, rad_ratio=rad, Zbar=Z), track_mix=dict(f=row['f_fuel'], zeff=row['zeff'], rad_ratio=row['rad_ratio']),
         code=o, gmu2_W=gmu2, floor_binds=gmu2 > o['P_par'], P_fus_W_per_20m=Pf, P_fus_kW_per_m=Pf / 20e3,
         Qp_throat=qp(1 / Rm), Qp_no_floor_throat=Pf / (o['P_visc'] + o['P_par'] / Rm + o['P_cx']),
         Qp_track=rec['Q_p'],
         note='heat-flux limit is irrelevant at ~kW/m, so the qlim x equals the throat x here')
# Part B: n0 sensitivity (P_cx proportional to n0 at fixed plasma; upper bound on Q_p since CX also cools)
A['Qp_vs_n0_multiplier'] = {str(k): qp(1 / Rm, k) for k in (0.5, 1.0, 1.17, 2.0, 10.0, 100.0, 2000.0)}
A['n0_over_ne'] = o['n0'] / (row['n20'] * 1e20)
res = dict(partA=A)
print(json.dumps(A, indent=1, default=float))

if os.environ.get('RUN_C', '1') == '1':
    # Part C: does a wider search find Q_p >= 4 for the same central W mix?  One Nelder-Mead per start,
    # 4 starts in parallel (fork context: Python 3.14 defaults to forkserver, which re-imports this script).
    import multiprocessing as MPR
    import optimise as OPT
    loc = rec['local']
    starts = [(loc['dens_scale'], loc['width'], loc['Rm']), (0.05, 0.15, 8), (0.1, 0.32, 8), (0.25, 0.15, 8)]
    mix = dict(rec['imp'])
    def job(st):
        b = OPT.best_qp(3e6, dict(imp=mix, pickup=True), starts=[st])
        if b is None:
            return dict(start=st, result=None)
        r, L = b
        return dict(start=st, Q_p=L['Q_p'], dens_scale=r['dens_scale'], width=r['width'], Rm=r['Rm'], zeff=r['zeff'],
                    Te=r['Te_keV'], Ti=r['Ti_keV'], P_fus_kW_per_m=L['P_fus'] / 20e3, x=L['x'])
    with MPR.get_context('fork').Pool(4) as p:
        out = p.map(job, starts)
    ok = [o for o in out if o.get('Q_p') is not None]
    res['partC'] = dict(mix='3.0|W|central|screened', per_start=out,
                        best_Q_p=max((o['Q_p'] for o in ok), default=None),
                        track_local_Q_p=rec['Q_p_local'], tmx_only_optimum_track=4.2205)
    print(json.dumps(res['partC'], indent=1, default=float))
json.dump(res, open(os.path.join(OUT, 'recompute_qp.json'), 'w'), indent=1, default=float)
