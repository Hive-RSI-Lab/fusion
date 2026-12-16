"""Where measured SFS states sit on the adiabat axis, what the measured flow means for the end loss, and what a
small D-D shot could measure. Writes results/states.json and states.csv.

1. K from LOCAL density and temperature. K = T a^(4/3)/N^(2/3) with N = pi a^2 n gives K = T/(pi n)^(2/3):
   the radius drops out, so one Thomson-scattering (n, T) pair places a shot on the floor axis.
2. Measured flow over the Alfven speed at each state (basis of f_end 0.51), and the verdict re-optimised for
   f_end 0.2 to 1.0.
3. Blanket energy multiplier 1.0 to 1.41 (r2 blanket-gain range), re-optimised.
4. The FuZE-3 adiabat held only as long as measured (flat top 1 us, total current-on time listed).
5. Garage-scale D-D shot: current from a < 50 kJ bank, temperature, radius and D-D yield on each adiabat.
"""
import csv
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
import phys as P  # noqa: E402
import layers as Lay  # noqa: E402

out = {}
FD = M.FdepTable()


def K_local(T, n):
    return T / (np.pi * n) ** (2 / 3) / M.K_FUZE


# ---- 1. K table (T keV, n 1/m^3) ----
PE = 830e6                                                  # FuZE-3 best electron pressure, Pa [M]
ST = [('FuZE 2019, density peak 1.1e23, T 1 keV', 1.0, 1.1e23, '[M]'),
      ('FuZE 2019, density peak 1.1e23, T 2 keV', 2.0, 1.1e23, '[M]'),
      ('FuZE 2024 Levitt, 5e22, 1.5 keV (paper yield state)', 1.5, 5e22, '[M]'),
      ('FuZE 2024 Levitt, 1e23, 1.5 keV', 1.5, 1e23, '[M]'),
      ('FuZE 2024 Goyon, peak 4.9e23 with peak 2.25 keV', 2.25, 4.9e23, '[M], peaks may not coincide'),
      ('FuZE-Q 2026, 8e22, 20 eV', 0.020, 8e22, '[M], cold'),
      ('FuZE-3 2025, 3e24, T = p_e/n', PE / (3e24 * P.KEV), 3e24, '[M] n and p_e'),
      ('FuZE-3 2025, 5e24, T = p_e/n', PE / (5e24 * P.KEV), 5e24, '[M] n and p_e'),
      ('r2 FuZE floor (Bennett N at 200 kA, 1 keV, 3 mm)', 1.0, 6.2e18 / (np.pi * 9e-6), '[N] construction'),
      ('r2 anchor (Shumlak 2 MA, 32 keV, 120 um)', 32.0, M.N_ANCH / (np.pi * 120e-6 ** 2), '[X]')]
rows = [dict(state=s, T_keV=round(T, 3), n_m3=float(f'{n:.3g}'), K_over_K_FUZE=round(float(K_local(T, n)), 3), tag=g)
        for s, T, n, g in ST]
out['K_local'] = rows
with open(os.path.join(M.RES, 'states.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# ---- 2. flow ----
MPH = 0.44704
v = {'FuZE-Q release, approaching 500,000 mph': 5e5 * MPH, 'FuZE-Q Kube, edge, nearly 200 km/s': 2e5,
     'FuZE-Q Kube, axis, about 50 km/s': 5e4}


def v_alfven(T, m):
    return float(P.v_alfven_bennett(T, m))


out['flow'] = {'v_km_s': {k: round(x / 1e3, 1) for k, x in v.items()},
               'f_end_if_1keV_D': {k: round(x / v_alfven(1.0, P.M_D), 3) for k, x in v.items()},
               'f_end_at_FuZE-Q_20eV_D': {k: round(x / v_alfven(0.02, P.M_D), 2) for k, x in v.items()},
               'v_A_DT_48keV_km_s': round(v_alfven(48.0, P.M_DT) / 1e3),
               'v_at_f0.51_48keV_km_s': round(0.51 * v_alfven(48.0, P.M_DT) / 1e3)}

# ---- re-optimisation grid (the main-scan optima sit at T_pk 48 keV) ----
ELL = [1., 2., 3., 4., 5., 6., 7., 8., 10.]; IPK = [1e6, 2e6, 3e6, 4e6, 6e6, 8e6]


def best(K, f_end, tau, tsw, vz=np.nan):
    """best pulse QC at r 0.8, and best plant Q with its own adverse corner; grid over ell, I, tau, t_sw, T"""
    pts = [dict(I_pk=I, ell=l, tau=t, T_pk=T, t_sw=s, K=K * M.K_FUZE, f_end=f_end, vz_abs=vz)
           for l in ELL for I in IPK for t in tau for s in tsw for T in (32.0, 48.0)]
    n = len(pts)
    acc = M.simulate(M.stack([M.one(**p) for p in pts + [dict(p, yfac=.3, c_imp=.01) for p in pts]]), FD)
    ok = np.flatnonzero((M.valid(acc) & (acc['Vpk'] <= 3e6))[:n])
    return pts, n, acc, ok


def report(pts, n, acc, ok, eta=0.5, r_rec=0.8):
    if not len(ok):
        return {'n_valid': 0}
    q = M.ledger(acc, 0.8)
    j = max(ok, key=lambda i: q[i])
    nom = {i: Lay.design(Lay.pulse(acc, i, r_rec), eta) for i in ok}
    k = max(ok, key=lambda i: nom[i]['Q_plant'])
    adv = Lay.plant(Lay.pulse(acc, n + k, 0.5), nom[k]['f_Hz'], 0.5, house=nom[k]['house'])
    at = lambda i: f"{pts[i]['ell']:g} m, {pts[i]['I_pk'] / 1e6:g} MA, tau {pts[i]['tau'] * 1e6:g}, " \
                   f"t_sw {pts[i]['t_sw'] * 1e6:g} us, {pts[i]['T_pk']:g} keV"
    r = {'n_valid': len(ok), 'QC_r0.8': round(float(q[j]), 3), 'QC_at': at(j),
            'Qeng_nom': round(nom[k]['Q_plant'], 3), 'Pnet_nom_MWe': round(nom[k]['P_net'], 1),
            'f_Hz': round(nom[k]['f_Hz'], 3), 'Qeng_adv': round(adv['Q_plant'], 3),
            'Pnet_adv_MWe': round(adv['P_net'], 1), 'plant_at': at(k)}
    return {a: float(b) if isinstance(b, np.floating) else b for a, b in r.items()}


KS = {'fuze': 1.0, 'anchor': M.K_ANCH / M.K_FUZE, 'meas': M.K_MEAS / M.K_FUZE}
out['f_end_scan'] = {}; out['MBLK_scan'] = {}
for adb, K in KS.items():
    for fe in (0.2, 0.51, 0.75, 1.0):
        b = best(K, fe, (3e-6, 10e-6), (2e-6, 5e-6, 10e-6))
        out['f_end_scan'][f'{adb}|f{fe}'] = report(*b)
        if fe == 0.51:
            m0 = M.MBLK
            for m in (1.0, 1.15, 1.41):
                M.MBLK = m
                out['MBLK_scan'][f'{adb}|M{m}'] = report(*b)
            M.MBLK = m0

# ---- 4. FuZE-3 adiabat for the measured time ----
KF3 = [r['K_over_K_FUZE'] for r in rows if r['state'].startswith('FuZE-3')]
out['fuze3_hold'] = {}
for K in KF3:
    for tau in (1e-6, 10e-6):
        for tsw in (2e-6, 10e-6):
            out['fuze3_hold'][f'K {K}|tau {tau * 1e6:g} us|t_sw {tsw * 1e6:g} us'] = report(*best(K, .51, (tau,), (tsw,)))

# ---- 4b. most favourable corner: driver wall-plug 0.9 (heater stays 0.5), r to 0.9, flat top to 100 us ----
out['favourable'] = {}
for K in (KS['fuze'], KS['anchor'], KF3[-1]):
    for tau in (10e-6, 30e-6, 100e-6):
        b = best(K, .51, (tau,), (10e-6, 20e-6))
        for eta, rr in ((0.5, 0.8), (0.9, 0.8), (0.9, 0.9)):
            out['favourable'][f'K {K:.3g}|tau {tau * 1e6:g} us|driver {eta}|r {rr}'] = report(*b, eta, rr)

# ---- 4c. absolute 220 km/s end flow, and whether that flow still shears the column enough ----
out['v220_by_K'] = {}
for K in (KS['fuze'], rows[0]['K_over_K_FUZE'], rows[3]['K_over_K_FUZE'], rows[1]['K_over_K_FUZE'], KS['meas']):
    b = best(K, 0.0, (3e-6, 10e-6), (2e-6, 5e-6, 10e-6), vz=2.2e5)
    out['v220_by_K'][f'K {K:.3g}'] = report(*b)
MPH = 0.44704
out['flow_shear'] = []
for T in (1.5, 12.0, 32.0, 48.0):
    vA = float(P.v_alfven_bennett(T))
    out['flow_shear'].append(dict(T_keV=T, vA_kms=round(vA / 1e3), v220_over_vA=round(2.2e5 / vA, 3),
                                  edge_minus_centre_200000mph_over_vA=round(2e5 * MPH / vA, 3),
                                  needed_at_ka1_over_vA=0.1))

# ---- 5. garage-scale D-D shot ----
# pinch current per sqrt(bank energy) from the one FuZE pair found: 180 kJ bank, 200 kA pinch (arXiv 2408.05171) [M]
I_PER_SQRT = 200e3 / np.sqrt(180e3)
g = []
for E in (10e3, 25e3, 50e3):
    for lab, I in (('FuZE bank scaling', I_PER_SQRT * np.sqrt(E)),
                   ('all bank energy in 150 nH [A]', np.sqrt(2 * E / 150e-9))):
        for T in (0.2, 0.5, 1.0):
            N = P.bennett_N(I, T)
            for adb, K in KS.items():
                a = (K * M.K_FUZE * N ** (2 / 3) / T) ** .75
                n = N / (np.pi * a * a); sv, _ = P.sigv_dd_total(T)
                g.append(dict(E_kJ=E / 1e3, current_rule=lab, I_kA=round(I / 1e3), T_keV=T, adiabat=adb,
                              a_mm=round(a * 1e3, 2), n_m3=float(f'{n:.3g}'),
                              DD_n_per_us_0p3m=float(f'{.5 * n * n * sv * np.pi * a * a * .3 * 1e-6:.3g}')))
out['garage'] = {'rows': g}
# D-D yield exponents: at fixed N and T the rate goes as K^-1.5; at fixed current and K, d ln(rate)/d ln T
ex = {}
for T in (0.2, 0.5, 1.0):
    def rate(Tt):
        N = P.bennett_N(1e5, Tt); a = (M.K_FUZE * N ** (2 / 3) / Tt) ** .75
        return N * N * P.sigv_dd_total(Tt)[0] / (a * a)
    ex[f'{T} keV'] = round(float(np.log(rate(1.02 * T) / rate(T)) / np.log(1.02)), 2)
out['garage']['dlnY_dlnT_at_fixed_I_K'] = ex
out['garage']['dlnY_dlnK'] = -1.5
# break-even K of the adiabat sweep
ks = json.load(open(os.path.join(M.RES, 'kscan.json')))['rows']
kk = np.log([r['K_over_K_FUZE'] for r in ks if 'Qeng_nom' in r]); qq = np.array([r['Qeng_nom'] for r in ks if 'Qeng_nom' in r])
Kbe = float(np.exp(np.interp(-1.0, -qq, kk)))
qcr = [(r['K_over_K_FUZE'], r['QC_r08']) for r in ks if 'QC_r08' in r]
Kp = float(np.exp(np.interp(-1.0, [-q for _, q in qcr], np.log([k for k, _ in qcr]))))
out['K_thresholds'] = {'plant_Qeng_nominal_1': round(Kbe, 3), 'pulse_QC_r0.8_1': round(Kp, 3),
                       'best_plant_Qeng_any_K': float(qq.max())}
json.dump(out, open(os.path.join(M.RES, 'states.json'), 'w'), indent=1)
if __name__ == '__main__':
    for k, v_ in out.items():
        if k == 'garage':
            for r in g:
                print(*r.values())
            print(ex)
        elif isinstance(v_, list):
            [print(r) for r in v_]
        else:
            print(k); [print('  ', a, b) for a, b in v_.items()]
