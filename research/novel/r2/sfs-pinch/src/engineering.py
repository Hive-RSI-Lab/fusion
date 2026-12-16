"""Engineering checks on the Stage A best points: electrode erosion and lifetime, end-electrode
heat load, first-wall neutron load, recovery-circuit voltage and switch count, rep rate for a
100 MWe plant.

Inputs: results/stageA_summary.json (best points per physics case) and results/stageA_runs.csv
(full energy ledger per run). Output: results/engineering.json and results/engineering.csv.

Every constant below is tagged [M] measured (cited in README), [X] modelled by a source, or
[A] assumption with the range scanned.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import phys as P  # noqa: E402
from stage_a_qmap import ETA_TH, MBLK, ETA_CH, F_AUX  # noqa: E402

RES = os.environ.get('SFS_RES', os.path.join(HERE, '..', 'results'))

R_RECOV = 0.6                 # recovery fraction used for the verdict point
P_NET_TARGET = 100e6          # W electric, net [A]
YEAR = 3.156e7                # s, one full-power year
# electrode erosion per coulomb, kg/C
EROSION = {
    'zaphd_low_0.01mg_per_C': 0.01e-6,     # [M] ZaP-HD graphite, arXiv 2511.00354
    'zaphd_high_0.1mg_per_C': 0.1e-6,      # [M] ZaP-HD graphite, arXiv 2511.00354
    'carbon_arc_0.25mg_per_C': 0.25e-6,    # [X] 80 kA carbon arc furnace, cited inside 2511.00354
    'tungsten_hp_8mg_per_C': 8e-6,         # [X] W, 120 kA high-pressure discharge, cited inside 2511.00354
}
H_SUB_C = 59.7e6              # J/kg, graphite sublimation (715 kJ/mol / 12 g) [A, handbook value]
H_VAP_BI = 0.92e6             # J/kg, Bi: heat 300->1564 C (~0.19 MJ/kg) + vaporisation (~0.73 MJ/kg) [A]
RHO_C = 1800.0                # kg/m3 graphite [A]
RECESSION_ALLOWED = 0.01      # m of electrode face that may be eroded before replacement [A, 0.3-3 cm]
R_EL = [0.01, 0.03, 0.05, 0.10]   # end-electrode radius, m [A]
F_MELT_W = 50e6               # J m^-2 s^-1/2, tungsten melt heat-flux factor [A, ~40-60]
F_SUB_C = 70e6                # J m^-2 s^-1/2, graphite sublimation onset factor [A, ~60-80]
R_WALL = [0.5, 1.0, 2.0]      # first-wall radius, m [A]
V_DEV = 2.2e3                 # V per series SiC device (3.3 kV part at 2/3 derating) [A]
I_DEV = [0.3e3, 3e3]          # A per parallel string, pulsed (MOSFET ~0.3 kA, SGTO/thyristor ~3 kA) [A]
SW_LIFE = [1e8, 1e10]         # device switching-cycle life [A]
CENTURY = dict(rep_hz=0.2, I_A=500e3, bi_kg=1100.0)   # [M] Zap Century platform press page

KEYS = ['I_pk', 'ell', 'tau', 'T_pk', 'f_end', 't_sw', 'adiabat', 'sync', 'clamp', 'yfac']
CASES_USED = ['floor_nominal', 'floor_anchor', 'floor_optimistic', 'floor_y0.3', 'floor_anchor_y0.3',
              'floor_anchor_y0.15', 'floor_measured_flow', 'collapse_nominal']


def find_row(df, pt):
    m = np.ones(len(df), bool)
    for k in KEYS:
        if k in ('adiabat', 'sync'):
            m &= (df[k].astype(str) == str(pt[k])).values
        else:
            m &= np.isclose(df[k].astype(float).values, float(pt[k]), rtol=1e-6)
    sub = df[m]
    if len(sub) == 0:
        return None
    return sub.iloc[0]


def assess(row):
    E_n = row.E_fus * P.E_NEUT / P.E_FUS
    E_heat = (MBLK * E_n + row.E_alpha_esc + row.E_brem + row.E_sync + row.E_end + row.E_Rend
              + row.U_end)
    E_drv = row.E_src + row.E_form + row.E_flow + row.E_make   # floor heater charged (revised after review)
    Q = (ETA_TH * E_heat + R_RECOV * row.E_conv) / (E_drv / ETA_CH + F_AUX * ETA_TH * E_heat)
    E_net = ETA_TH * E_heat + R_RECOV * row.E_conv - E_drv / ETA_CH - F_AUX * ETA_TH * E_heat
    rep = P_NET_TARGET / E_net if E_net > 0 else float('inf')
    out = dict(I_pk=row.I_pk, ell=row.ell, tau=row.tau, T_pk=row.T_pk, f_end=row.f_end,
               clamp=int(row.clamp), yfac=row.yfac, adiabat=row.adiabat,
               Q_r06=Q, E_fus_MJ=row.E_fus / 1e6, E_heat_MJ=E_heat / 1e6, E_drv_MJ=E_drv / 1e6,
               E_net_e_MJ=E_net / 1e6, rep_Hz_100MWe=rep, E_make_MJ=row.E_make / 1e6)
    # --- stricter ledgers (review issue 6): end-electrode energy (end flow, escaped alphas,
    # electrode ohmic) not recovered as heat; and wall-only (also drop the end magnetic energy U_end)
    E_el_ = row.E_end + row.E_alpha_esc + row.E_Rend
    for tag, Eh in (('Q_r06_no_el_heat', E_heat - E_el_), ('Q_r06_wall_only', E_heat - E_el_ - row.U_end)):
        out[tag] = (ETA_TH * Eh + R_RECOV * row.E_conv) / (E_drv / ETA_CH + F_AUX * ETA_TH * Eh)
    # --- charge per shot: linear-ish rise (mean I/2), flat top, ramp-down (mean 0.55 I) [N]
    Qc = row.I_pk * (0.5 * row.t_rise + row.tau + 0.55 * row.t_ramp)
    out['charge_C'] = Qc
    # --- erosion
    vol_allowed = {R: np.pi * R ** 2 * RECESSION_ALLOWED for R in R_EL}
    er = {}
    for k, rate in EROSION.items():
        m_shot = Qc * rate
        d = dict(mg_per_shot=m_shot * 1e6)
        if np.isfinite(rep):
            d['kg_per_fpy'] = m_shot * rep * YEAR
            d['lifetime_h_R5cm'] = RHO_C * vol_allowed[0.05] / (m_shot * rep) / 3600.0
            d['lifetime_shots_R5cm'] = RHO_C * vol_allowed[0.05] / m_shot
        er[k] = d
    out['erosion'] = er
    # --- end-electrode energy and heat-flux factor
    t_dep = row.tau + row.t_ramp
    E_el = row.E_end + row.E_alpha_esc + row.E_Rend
    out['E_end_electrode_MJ'] = E_el / 1e6
    out['E_el_parts_MJ'] = dict(end_flow=row.E_end / 1e6, alpha_escape=row.E_alpha_esc / 1e6,
                                electrode_ohmic=row.E_Rend / 1e6)
    out['sublimation_bound_C_kg_per_shot'] = E_el / H_SUB_C
    out['vaporisation_bound_Bi_kg_per_shot'] = E_el / H_VAP_BI
    hf = {}
    for R in R_EL:
        F = E_el / (np.pi * R ** 2 * np.sqrt(t_dep))
        hf['R%gcm' % (R * 100)] = dict(F_MJ_m2_s05=F / 1e6, over_W_melt=F / F_MELT_W,
                                       over_C_sub=F / F_SUB_C)
    out['heat_flux_factor'] = hf
    out['R_el_needed_for_W_melt_m'] = float(np.sqrt(E_el / (np.pi * F_MELT_W * np.sqrt(t_dep))))
    out['mean_power_end_electrode_MW'] = E_el * rep / 1e6 if np.isfinite(rep) else None
    # --- first wall: neutrons (14.1 MeV) and radiation, time-averaged at the 100 MWe rep rate
    fw = {}
    if np.isfinite(rep):
        Pn = E_n * rep
        Prad = (row.E_brem + row.E_sync) * rep
        for Rw in R_WALL:
            Acyl = 2 * np.pi * Rw * row.ell
            Asph = 4 * np.pi * Rw ** 2
            fw['Rw%gm' % Rw] = dict(neutron_MW_m2_cylinder=Pn / Acyl / 1e6,
                                    neutron_MW_m2_sphere=Pn / Asph / 1e6,
                                    radiation_MW_m2_cylinder=Prad / Acyl / 1e6,
                                    neutron_J_m2_per_shot_cyl=E_n / Acyl)
        out['P_neutron_MW'] = Pn / 1e6
    out['first_wall'] = fw
    # --- recovery circuit: voltage and solid-state switch count
    sw = dict(V_rec_MV=row.V_rec / 1e6, V_drive_pk_MV=row.Vpk / 1e6,
              n_series=int(np.ceil(row.V_rec / V_DEV)))
    for Id in I_DEV:
        npar = int(np.ceil(row.I_pk / Id))
        sw['n_parallel_I%gkA' % (Id / 1e3)] = npar
        sw['n_devices_I%gkA' % (Id / 1e3)] = sw['n_series'] * npar
    if np.isfinite(rep):
        sw['cycles_per_fpy'] = rep * YEAR
        sw['device_life_fpy'] = [L / (rep * YEAR) for L in SW_LIFE]
    out['recovery_switches'] = sw
    # --- comparison to Zap Century [M]: shots per second and current
    out['rep_over_century'] = rep / CENTURY['rep_hz'] if np.isfinite(rep) else None
    out['I_over_century'] = row.I_pk / CENTURY['I_A']
    return out


def main():
    summ = json.load(open(os.path.join(RES, 'stageA_summary.json')))
    df = pd.read_csv(os.path.join(RES, 'stageA_runs.csv'))
    res = dict(assumptions=dict(R_RECOV=R_RECOV, P_NET_TARGET=P_NET_TARGET, EROSION_kg_per_C=EROSION,
                                H_SUB_C=H_SUB_C, H_VAP_BI=H_VAP_BI, RHO_C=RHO_C,
                                RECESSION_ALLOWED=RECESSION_ALLOWED, R_EL=R_EL, F_MELT_W=F_MELT_W,
                                F_SUB_C=F_SUB_C, R_WALL=R_WALL, V_DEV=V_DEV, I_DEV=I_DEV,
                                SW_LIFE=SW_LIFE, CENTURY=CENTURY),
               points={})
    rows = []
    for cname in CASES_USED:
        c = summ['cases'].get(cname)
        if not c or not c.get('best_r0.6_3MV'):
            res['points'][cname] = None
            continue
        row = find_row(df, c['best_r0.6_3MV'])
        if row is None:
            res['points'][cname] = None
            continue
        a = assess(row)
        res['points'][cname] = a
        rows.append(dict(case=cname, I_MA=a['I_pk'] / 1e6, ell=a['ell'], tau_us=a['tau'] * 1e6,
                         Q_r06=a['Q_r06'], Q_no_el_heat=a['Q_r06_no_el_heat'],
                         Q_wall_only=a['Q_r06_wall_only'], E_net_MJe=a['E_net_e_MJ'], rep_Hz=a['rep_Hz_100MWe'],
                         charge_C=a['charge_C'],
                         erosion_mg_shot_lo=a['erosion']['zaphd_low_0.01mg_per_C']['mg_per_shot'],
                         erosion_mg_shot_hi=a['erosion']['zaphd_high_0.1mg_per_C']['mg_per_shot'],
                         erosion_kg_fpy_hi=a['erosion']['zaphd_high_0.1mg_per_C'].get('kg_per_fpy'),
                         life_h_R5cm_hi=a['erosion']['zaphd_high_0.1mg_per_C'].get('lifetime_h_R5cm'),
                         life_h_R5cm_lo=a['erosion']['zaphd_low_0.01mg_per_C'].get('lifetime_h_R5cm'),
                         E_el_MJ=a['E_end_electrode_MJ'],
                         F_R5cm_MJ=a['heat_flux_factor']['R5cm']['F_MJ_m2_s05'],
                         R_el_W_m=a['R_el_needed_for_W_melt_m'],
                         Bi_vap_bound_kg=a['vaporisation_bound_Bi_kg_per_shot'],
                         Pn_MW_m2_cyl_R1m=a['first_wall'].get('Rw1m', {}).get('neutron_MW_m2_cylinder'),
                         V_rec_MV=a['recovery_switches']['V_rec_MV'],
                         n_dev_lo=a['recovery_switches']['n_devices_I3kA'],
                         n_dev_hi=a['recovery_switches']['n_devices_I0.3kA']))
    with open(os.path.join(RES, 'engineering.json'), 'w') as f:
        json.dump(res, f, indent=1, default=float)
    pd.DataFrame(rows).to_csv(os.path.join(RES, 'engineering.csv'), index=False, float_format='%.4g')
    with pd.option_context('display.width', 250, 'display.max_columns', 40):
        print(pd.DataFrame(rows).to_string(float_format=lambda v: '%.3g' % v))


if __name__ == '__main__':
    main()
