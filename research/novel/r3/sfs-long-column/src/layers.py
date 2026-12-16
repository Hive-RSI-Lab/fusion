"""Layers on the scan's design points: electrode erosion -> carbon impurity, f_dep extrapolation, end-loss case,
yield factor, and the plant ledger with house loads (lab gate). Writes results/layers.json and
results/plant.csv.

Design point per adiabat: the best valid run (Vpk <= 3 MV) at r = 0.8 on the measured-flow end loss
(f_end 0.51), y = 1, adiabat formation, floor heat charged (scan_summary.json -> cases main|y1|<adb>|f0.51).
"""
import csv
import json
import os
import sys
import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M  # noqa: E402
import phys as P  # noqa: E402
from scan import ENDLOSS  # noqa: E402

S = json.load(open(os.path.join(M.RES, 'scan_summary.json')))
FD = {False: M.FdepTable(), True: M.FdepTable(extrap=True)}

# ---- electrode erosion (Khairi & Shumlak, ZaP-HD, graphite electrode, arXiv 2511.00354) [M] ----
EROSION_MG_PER_C = (0.01, 0.1)
ENTRAINED = (0.01, 0.1, 1.0)  # share of eroded carbon that ends up in the column [A]
M_C = 12.011 * P.AMU

# ---- plant layer (house-load conventions of reactor/plant.py and r2 cost-scaling) ----
ETA_TH = 0.40
ETA_HEAT = 0.5               # lab gate: heating wall-plug 0.5 (applies to the floor heater E_make)
F_PUMP, F_PUMP_HEAT = 0.01, 0.9
P_FUEL_PER_MWFUS, P_FUEL_MIN = 15.2 / 2000, 2.0
P_SITE_MIN, F_SITE_VAR = 5.0, 0.0435
P_CTRL = 2.0                 # pulsed-power controls, in place of magnet supplies [A]
P_CRYO = 1.0                 # cryo allowance, no superconducting coils (D-T pellet/fuel cryo, cold traps) [A]
F_MAX = 10.0                 # rep-rate cap, Hz [A]
P_NET_TARGET = 100.0         # MWe


def site_fixed(P_th):
    return max(P_SITE_MIN, 9.6 * (P_th / 708.0) ** (2 / 3))


def pulse(acc, j, r):
    """per-pulse energies, MJ"""
    En = acc['E_fus'][j] * (P.E_NEUT / P.E_FUS)
    E_heat = (M.MBLK * En + acc['E_alpha_esc'][j] + acc['E_brem'][j] + acc['E_sync'][j] + acc['E_end'][j]
              + acc['E_Rend'][j] + acc['U_end'][j])
    return dict(E_heat=E_heat / 1e6, E_fus=acc['E_fus'][j] / 1e6,
                E_drv=(acc['E_src'][j] + acc['E_form'][j] + acc['E_flow'][j]) / 1e6,
                E_conv=acc['E_conv'][j] / 1e6, E_make=acc['E_make'][j] / 1e6, r=r)


def plant(e, f, eta_wp, house=None, P_cryo=P_CRYO):
    """MW at rep rate f. house: dict of fixed house loads (held at design size) or None to size them here."""
    P_th = f * e['E_heat']
    P_fus = f * e['E_fus']
    if house is None:
        house = dict(pump=F_PUMP * P_th, fuel=max(P_FUEL_MIN, P_FUEL_PER_MWFUS * P_fus), ctrl=P_CTRL, cryo=P_cryo,
                     site_fixed=site_fixed(P_th), site_var=F_SITE_VAR * P_th)
    P_gross = ETA_TH * (P_th + F_PUMP_HEAT * house['pump'])
    P_drive = f * max(e['E_drv'] - e['r'] * e['E_conv'], 0.0) / eta_wp
    P_heat = f * e['E_make'] / ETA_HEAT
    P_recirc = P_drive + P_heat + sum(house.values())
    return dict(f_Hz=f, P_fus=P_fus, P_th=P_th, P_gross=P_gross, P_drive=P_drive, P_heater=P_heat,
                P_house=sum(house.values()), P_recirc=P_recirc, P_net=P_gross - P_recirc,
                Q_plant=P_gross / P_recirc, house=house)


def design(e, eta_wp, P_cryo=P_CRYO):
    """rep rate for 100 MWe net at nominal, capped at F_MAX"""
    g = lambda f: plant(e, f, eta_wp, P_cryo=P_cryo)['P_net'] - P_NET_TARGET
    if g(F_MAX) < 0:
        return plant(e, F_MAX, eta_wp, P_cryo=P_cryo)
    return plant(e, brentq(g, 1e-6, F_MAX, xtol=1e-6), eta_wp, P_cryo=P_cryo)


def params_of(b, adb, endloss='f0.51', **kw):
    f_end, vz = ENDLOSS[endloss]
    d = dict(I_pk=b['I_MA'] * 1e6, ell=b['ell_m'], tau=b['tau_us'] * 1e-6, T_pk=b['T_pk_keV'],
             t_sw=b['t_sw_us'] * 1e-6, K=M.K_BY_NAME[adb], f_end=f_end, vz_abs=vz)
    d.update(kw)
    return d


def run(points, extrap=False):
    acc = M.simulate(M.stack([M.one(**p) for p in points]), FD[extrap])
    return acc


def rnd(x, n=3):
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    if isinstance(x, (float, np.floating)):
        return float(f'{x:.{n + 1}g}')
    return x


def main():
    out = {}
    plant_rows = []
    for adb in ('fuze', 'anchor', 'meas'):
        for tag in ('best_r0.8', 'best_r0.8_tau3'):
            b = S['cases'][f'main|y1|{adb}|f0.51'][tag]
            if b is None:
                continue
            key = f'{adb}|{tag}'
            base = params_of(b, adb)
            # ---- variants on the same machine ----
            var = {'nominal': base,
                   'f_end 0.2 (r2)': params_of(b, adb, 'f0.2'),
                   'v_z 220 km/s (absolute measured)': params_of(b, adb, 'v220'),
                   'y 0.3': dict(base, yfac=0.3), 'y 0.15': dict(base, yfac=0.15),
                   'c 0.003': dict(base, c_imp=0.003), 'c 0.01': dict(base, c_imp=0.01),
                   'c 0.03': dict(base, c_imp=0.03), 'c 0.1': dict(base, c_imp=0.1),
                   'c 0.3': dict(base, c_imp=0.3),
                   'adverse physics (y 0.3, c 0.01)': dict(base, yfac=0.3, c_imp=0.01)}
            names = list(var)
            acc = run([var[k] for k in names])
            ok = M.valid(acc) & (acc['Vpk'] <= 3e6)
            accx = run([base], extrap=True)
            res = {'point': b, 'variants': {}}
            for j, k in enumerate(names):
                res['variants'][k] = {'QC_r0.8': round(float(M.ledger(acc, 0.8)[j]), 3),
                                      'QC_r0.5': round(float(M.ledger(acc, 0.5)[j]), 3),
                                      'QF_r0.8': round(float(M.ledger(acc, 0.8, False)[j]), 3),
                                      'valid': bool(ok[j]), 'fdep_eff': round(float(acc['fdep_eff'][j]), 3)}
            res['variants']['f_dep extrapolated beyond table'] = {
                'QC_r0.8': round(float(M.ledger(accx, 0.8)[0]), 3), 'fdep_eff': round(float(accx['fdep_eff'][0]), 3),
                'X_max': round(float(accx['X_max'][0]), 2)}
            # ---- erosion -> carbon per fuel ion ----
            Q_C = float(acc['charge_C'][0])
            N_col = float(P.bennett_N(base['I_pk'], base['T_pk']) * base['ell'])
            er = {}
            for mgc in EROSION_MG_PER_C:
                for fe in ENTRAINED:
                    nC = mgc * 1e-6 * Q_C * fe / M_C
                    er[f'{mgc} mg/C, entrained {fe}'] = round(nC / N_col, 4)
            m_pulse_g = [mgc * 1e-3 * Q_C for mgc in EROSION_MG_PER_C]
            res['erosion'] = {'charge_C_per_pulse': round(Q_C, 2), 'fuel_ions_in_column': float(f'{N_col:.3g}'),
                              'carbon_per_fuel_ion': er, 'eroded_mg_per_pulse': [round(1e3 * x, 3) for x in m_pulse_g]}
            # ---- plant ledger ----
            e_nom = pulse(acc, 0, 0.8)
            pl = {}
            for eta_wp in (0.9, 0.5):
                nom = design(e_nom, eta_wp)
                f = nom['f_Hz']
                # adverse corner: same machine and rep rate, house loads held at design size
                e_adv = pulse(acc, names.index('adverse physics (y 0.3, c 0.01)'), 0.5)
                adv = plant(e_adv, f, 0.5, house=nom['house'])
                e_adv_r = pulse(acc, 0, 0.5)
                adv_r = plant(e_adv_r, f, 0.5, house=nom['house'])
                pl[f'eta_wp {eta_wp}'] = {'nominal': rnd(nom), 'adverse r0.5 y0.3 c0.01 eta_wp0.5': rnd(adv),
                                          'adverse r0.5 only, eta_wp0.5': rnd(adv_r)}
                for case, d in (('nominal', nom), ('adverse', adv), ('adverse_r_only', adv_r)):
                    plant_rows.append({'adiabat': adb, 'point': tag, 'eta_wp_driver': eta_wp, 'case': case,
                                       **{k: round(v, 3) for k, v in d.items() if k != 'house'}})
            # cryo sensitivity 0-3 MWe at the lab-gate setting
            pl['cryo_scan_eta_wp0.5_Q_plant'] = {c: round(design(e_nom, 0.5, P_cryo=c)['Q_plant'], 3)
                                                 for c in (0.0, 1.0, 3.0)}
            pl['per_pulse_MJ'] = rnd(e_nom)
            res['plant'] = pl
            out[key] = res
    json.dump(out, open(os.path.join(M.RES, 'layers.json'), 'w'), indent=1)
    with open(os.path.join(M.RES, 'plant.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(plant_rows[0]))
        w.writeheader()
        w.writerows(plant_rows)
    for k, v in out.items():
        print(k, v['point']['ell_m'], v['point']['I_MA'], v['point']['tau_us'], v['point']['T_pk_keV'])
        print('  ', {kk: vv['QC_r0.8'] for kk, vv in v['variants'].items()})
        print('  erosion', v['erosion'])
        for kk, vv in v['plant'].items():
            if kk.startswith('eta'):
                print('  ', kk, {c: (vv[c]['f_Hz'], vv[c]['Q_plant'], vv[c]['P_net']) for c in vv})
        print('  cryo', v['plant']['cryo_scan_eta_wp0.5_Q_plant'])


if __name__ == '__main__':
    main()
