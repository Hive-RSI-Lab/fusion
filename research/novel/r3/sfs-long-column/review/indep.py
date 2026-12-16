"""Independent recompute (verifier, round 3) of the track's decisive numbers.

Written from the physics statements in the track README, not by copying src/model.py.
Differences on purpose: scalar code, Heun (RK2) stepping with its own step control,
own Bosch-Hale, own f_dep interpolation (scipy RegularGridInterpolator), own plant ledger.
Only data/stageB_fdep.json (round-2 alpha deposition table) is shared with the track.

Run: python3 review/indep.py   (from the track folder) -> review/indep.json
"""
import json, os, sys
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.join(HERE, '..')

mu0 = 4e-7 * np.pi
e = 1.602176634e-19
keV = 1e3 * e
amu = 1.66053907e-27
me = 9.1093837e-31
c0 = 2.99792458e8
m_i = 2.5 * 1.0072 * amu          # mean D-T ion mass (same convention as the track)
m_D = 2.0136 * amu
Efus = 17.589e3 * keV
Ealp = 3.52e3 * keV
m_alpha = 6.6446573e-27
v_alpha = np.sqrt(2 * Ealp / m_alpha)


def bosch_hale(T, BG, mrc2, C):
    T = min(max(T, 0.2), 100.0)
    C1, C2, C3, C4, C5, C6, C7 = C
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C1 * th * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6


def sv_dt(T):
    return bosch_hale(T, 34.3827, 1124656.0, (1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5))


def sv_ddn(T):
    return bosch_hale(T, 31.3970, 937814.0, (5.43360e-12, 5.85778e-3, 7.68222e-3, 0.0, -2.964e-6, 0.0, 0.0))


def lnL(n, T):
    return 24.0 - np.log(np.sqrt(n * 1e-6) / (T * 1e3))


def eta_sp(n, T, perp=False):
    eta = 5.2e-5 * lnL(n, T) / (T * 1e3) ** 1.5      # NRL parallel, Z = 1
    return eta * (1.96 if perp else 1.0)


def tau_slow(n, T):
    # Stix: 6.27e8 A Te^1.5 / (Z^2 ne lnL), A = 4, Z = 2, ne in cm^-3, Te in eV
    return 6.27e8 * 4 * (T * 1e3) ** 1.5 / (4 * n * 1e-6 * lnL(n, T))


def p_brem(n, T):
    t = T / 511.0
    return 5.35e-37 * n * n * np.sqrt(T) * (1 + 0.7936 * t + 1.874 * t * t)


d = json.load(open(os.path.join(TRACK, 'data', 'stageB_fdep.json')))
_fi = RegularGridInterpolator((np.log(d['I_grid']), np.array(d['T_grid'], float), np.log(d['X_grid'])),
                              np.array(d['fdep']), method='linear')


def fdep(I, T, X):
    li = np.clip(np.log(I), np.log(d['I_grid'][0]), np.log(d['I_grid'][-1]))
    tt = np.clip(T, d['T_grid'][0], d['T_grid'][-1])
    lx = np.clip(np.log(max(X, 1e-12)), np.log(d['X_grid'][0]), np.log(d['X_grid'][-1]))
    return float(_fi([[li, tt, lx]])[0])


I_AXIS_IN_MA = max(d['I_grid']) < 100   # False: the table's I axis is in A


K_FUZE = 1.0 * 3e-3 ** (4 / 3) / 6.2e18 ** (2 / 3)


def N_bennett(I, T):
    return mu0 * I * I / (16 * np.pi * T * keV)


K_ANCH = 32.0 * 120e-6 ** (4 / 3) / N_bennett(2e6, 32.0) ** (2 / 3)
K_MEAS = 1.5 * 6e-3 ** (4 / 3) / (5e22 * np.pi * 36e-6) ** (2 / 3)


def run(Ipk, ell, tau, Tpk, tsw, K, fend=0.51, vz_abs=None, perp=False, yfac=1.0, Lext=20e-9, Rext=0.2e-3,
        b=0.05, harm=10.0, dtmax=2e-9):
    N = N_bennett(Ipk, Tpk)
    Lam = mu0 * ell / (2 * np.pi)
    Li = mu0 * ell / (8 * np.pi)
    a_pk = (K * N ** (2 / 3) / Tpk) ** 0.75          # floor radius at peak current
    afl = lambda I: a_pk * (Ipk / I) ** 1.5
    # formation on the floor: start current where the floor radius is 0.4 b (at least 0.1 Ipk)
    I0 = min(max(0.1 * Ipk, Ipk * (a_pk / (0.4 * b)) ** (2 / 3)), 0.9 * Ipk)
    a0 = min(afl(I0), 0.4 * b)
    Lof = lambda a: Lext + Li + Lam * np.log(b / a)
    T0 = mu0 * I0 ** 2 / (16 * np.pi * N * keV)
    E = dict(form=3 * N * T0 * keV * ell + 0.5 * Lof(a0) * I0 ** 2, src=0., conv=0., fus=0., aesc=0., adep=0.,
             brem=0., sync=0., end=0., Rend=0., Rext=0., flow=0., make=0., ohm=0.)
    Vr = (Lof(a_pk) + 1.5 * Lam) * (Ipk - I0) / tsw
    Vrec = None
    st = dict(I=I0, a=a0, phi=1.0)
    t, ph, tph = 0.0, 0, 0.0
    amin, Vpk, gvmax, gvrise, burn = a0, 0.0, 0.0, 0.0, 0.0

    def rates(I, a, phi, ph):
        T = mu0 * I * I / (16 * np.pi * N * keV)
        n = N / (np.pi * a * a)
        vol = np.pi * a * a * ell
        Pf = yfac * (phi * n) ** 2 / 4 * sv_dt(T) * Efus * vol
        Pa = Pf * Ealp / Efus
        X = ell / (v_alpha * tau_slow(n, T))
        fd = fdep(I, T, X)   # table I axis is in A
        Pb = p_brem(n, T) * vol
        Ba = mu0 * I / (2 * np.pi * a)
        Ps = 6.2e-17 * n * (Ba * Ba / 2) * T * vol
        fce = e * Ba / (2 * np.pi * me)
        Ps_rj = 2 * np.pi * T * keV * (harm * fce) ** 3 / (3 * c0 ** 2) * 2 * np.pi * a * ell
        Ps = min(Ps, Ps_rj)
        vA = np.sqrt(4 * T * keV / m_i)
        vz = vz_abs if vz_abs is not None else fend * vA
        Pe = 5 * N * T * keV * vz
        Rp = eta_sp(n, T, perp) * ell / (np.pi * a * a)
        Re = mu0 * vz / (8 * np.pi)
        R = Rext + Rp + Re
        W = N * T * keV * ell
        Pn = I * I * Rp + fd * Pa - Pb - Ps - Pe
        L = Lof(a)
        V = Vr if ph == 0 else (R * I if ph == 1 else -Vrec)
        # unclamped: L Idot - Lam I g = V - R I ; 6 W Idot/I + 4 W g = Pn
        Id = (V - R * I + Lam * I * Pn / (4 * W)) / (L + 1.5 * Lam)
        g = (Pn - 6 * W * Id / I) / (4 * W)
        Pm = 0.0
        if a <= afl(I) * (1 + 1e-9) and Pn < 0:      # floor: move along the adiabat, heater pays -Pn
            Id = (V - R * I) / (L + 1.5 * Lam)
            g = -1.5 * Id / I
            Pm = -Pn
        dphi = -2 * (Pf / Efus) / (N * ell) + (1 - phi) * vz / ell
        return dict(T=T, n=n, Pf=Pf, Pa=Pa, fd=fd, Pb=Pb, Ps=Ps, Pe=Pe, Rp=Rp, Re=Re, V=V, Id=Id, g=g, Pm=Pm,
                    dphi=dphi, vz=vz, vA=vA, X=X)

    for step in range(2_000_000):
        I, a, phi = st['I'], st['a'], st['phi']
        r1 = rates(I, a, phi, ph)
        dt = min(dtmax, 0.005 / max(abs(r1['g']), 1e-30), 0.005 * I / max(abs(r1['Id']), 1e-30))
        if ph == 1:
            dt = min(dt, max(tau - (t - tph), 0) + 1e-15)
        dt = max(dt, 1e-14)
        # Heun predictor-corrector on (I, ln a, phi)
        I2 = I + r1['Id'] * dt; a2 = a * np.exp(r1['g'] * dt); p2 = min(max(phi + r1['dphi'] * dt, 0), 1)
        r2 = rates(I2, a2, p2, ph)
        av = lambda k: 0.5 * (r1[k] + r2[k])
        Inew = I + av('Id') * dt
        anew = a * np.exp(av('g') * dt)
        anew = max(anew, afl(Inew)) if (r1['Pm'] > 0 or r2['Pm'] > 0) else anew
        pnew = min(max(phi + av('dphi') * dt, 0), 1)
        Ivw = 0.5 * (r1['V'] * I + r2['V'] * I2)
        if ph < 2:
            E['src'] += Ivw * dt
        else:
            E['conv'] += -Ivw * dt
        E['fus'] += av('Pf') * dt
        E['aesc'] += 0.5 * ((1 - r1['fd']) * r1['Pa'] + (1 - r2['fd']) * r2['Pa']) * dt
        E['adep'] += 0.5 * (r1['fd'] * r1['Pa'] + r2['fd'] * r2['Pa']) * dt
        E['brem'] += av('Pb') * dt
        E['sync'] += av('Ps') * dt
        E['end'] += av('Pe') * dt
        E['Rend'] += 0.5 * (r1['Re'] * I * I + r2['Re'] * I2 * I2) * dt
        E['Rext'] += Rext * 0.5 * (I * I + I2 * I2) * dt
        E['ohm'] += 0.5 * (r1['Rp'] * I * I + r2['Rp'] * I2 * I2) * dt
        E['flow'] += 0.5 * m_i * N * 0.5 * (r1['vz'] ** 3 + r2['vz'] ** 3) * dt
        E['make'] += av('Pm') * dt
        burn += 0.5 * (r1['Pf'] + r2['Pf']) / Efus * dt
        Vpk = max(Vpk, abs(r1['V']))
        amin = min(amin, a)
        gv = abs(r1['g']) * a / r1['vA']
        if ph > 0:
            gvmax = max(gvmax, gv)
        else:
            gvrise = max(gvrise, gv)
        st = dict(I=Inew, a=anew, phi=pnew)
        t += dt
        if ph == 0 and Inew >= Ipk:
            ph, tph = 1, t
        elif ph == 0 and t > 5 * tsw:
            return dict(fail='rise')
        elif ph == 1 and t - tph >= tau * (1 - 1e-9):
            Vrec = (Lof(anew) + 1.5 * Lam) * Inew / tsw
            ph, tph = 2, t
        elif ph == 2 and (Inew <= 0.1 * Ipk or anew >= 0.5 * b):
            break
        if anew < 5e-6:
            return dict(fail='collapse')
    Iend, aend = st['I'], st['a']
    Tend = mu0 * Iend ** 2 / (16 * np.pi * N * keV)
    E['U_end'] = 3 * N * Tend * keV * ell
    E['Emag_end'] = 0.5 * Lof(aend) * Iend ** 2
    lhs = E['src'] - E['conv'] + E['make']
    rhs = E['Emag_end'] + E['U_end'] - E['form'] + E['Rext'] + E['Rend'] + E['brem'] + E['sync'] + E['end'] - E['adep']
    E['closure'] = (lhs - rhs) / E['src']
    E.update(Vpk=Vpk, a_min=amin, g_vA_max=gvmax, g_vA_rise=gvrise, a_pk_floor=a_pk, I0=I0, N=N,
             fdep_eff=E['adep'] / max(0.2 * E['fus'], 1e-30))
    vz_pk = vz_abs if vz_abs is not None else fend * np.sqrt(4 * Tpk * keV / m_i)
    E['burnup'] = 2 * burn / (N * (ell + vz_pk * (tau + 2 * tsw)))
    return E


def E_heat(E):
    return 1.15 * E['fus'] * (Efus - Ealp) / Efus + E['aesc'] + E['brem'] + E['sync'] + E['end'] + E['Rend'] + E['U_end']


def Q_pulse(E, r, charge=True):
    Eh = E_heat(E)
    Ed = E['src'] + E['form'] + E['flow'] + (E['make'] if charge else 0)
    return (0.4 * Eh + r * E['conv']) / (Ed / 0.9 + 0.05 * 0.4 * Eh)


def plant(E, r, f, eta_drv, eta_heat, house=None, cryo=1.0):
    Pth = f * E_heat(E) / 1e6
    Pfus = f * E['fus'] / 1e6
    if house is None:
        house = dict(pump=0.01 * Pth, fuel=max(2.0, 15.2 / 2000 * Pfus), ctrl=2.0, cryo=cryo,
                     site=max(5.0, 9.6 * (Pth / 708) ** (2 / 3)), sitev=0.0435 * Pth)
    gross = 0.4 * (Pth + 0.9 * house['pump'])
    drive = f * max(E['src'] + E['form'] + E['flow'] - r * E['conv'], 0) / 1e6 / eta_drv
    heat = f * E['make'] / 1e6 / eta_heat
    rec = drive + heat + sum(house.values())
    return dict(Q=gross / rec, Pnet=gross - rec, f=f, house=house, P_drive=drive, P_heat=heat,
                P_house=sum(house.values()), gross=gross)


def design(E, r, eta_drv=0.5, eta_heat=0.5):
    g = lambda f: plant(E, r, f, eta_drv, eta_heat)['Pnet'] - 100
    f = 10.0 if g(10.0) < 0 else brentq(g, 1e-6, 10.0, xtol=1e-7)
    return plant(E, r, f, eta_drv, eta_heat)


def rnd(x):
    if isinstance(x, dict):
        return {k: rnd(v) for k, v in x.items()}
    if isinstance(x, float):
        return float(f'{x:.4g}')
    return x


if __name__ == '__main__':
    out = {'K': {'fuze': K_FUZE, 'anchor': K_ANCH, 'meas': K_MEAS, 'anchor_over_fuze': K_ANCH / K_FUZE,
                 'meas_over_fuze': K_MEAS / K_FUZE}, 'fdep_I_axis_in_MA': I_AXIS_IN_MA}
    cases = {
        'K1_10m_2MA_10us_T48_tsw10 (track QC 1.138, QF 1.552)': dict(Ipk=2e6, ell=10, tau=10e-6, Tpk=48, tsw=10e-6, K=K_FUZE),
        'K1_10m_4MA_30us_T48_tsw20 (track QC 1.567, plant 0.96/-143)': dict(Ipk=4e6, ell=10, tau=30e-6, Tpk=48, tsw=20e-6, K=K_FUZE),
        'K1_10m_4MA_10us_T48_tsw20 (track plant 0.872/-251, QC 1.339)': dict(Ipk=4e6, ell=10, tau=10e-6, Tpk=48, tsw=20e-6, K=K_FUZE),
        'anchor_2m_6MA_10us_T48_tsw10 (track QC 3.426)': dict(Ipk=6e6, ell=2, tau=10e-6, Tpk=48, tsw=10e-6, K=K_ANCH),
        'anchor_4m_3MA_10us_T48_tsw20 (track plant 2.212/+100, adv 0.67/-54.9, QC 3.724)': dict(Ipk=3e6, ell=4, tau=10e-6, Tpk=48, tsw=20e-6, K=K_ANCH),
        'meas_10m_1MA_10us_T48_tsw10 (track QC 0.649)': dict(Ipk=1e6, ell=10, tau=10e-6, Tpk=48, tsw=10e-6, K=K_MEAS),
    }
    res = {}
    for name, p in cases.items():
        E = run(**p)
        if 'fail' in E:
            res[name] = E; continue
        row = {'QC_r0.8': Q_pulse(E, 0.8), 'QF_r0.8': Q_pulse(E, 0.8, False), 'QC_r0.5': Q_pulse(E, 0.5),
               'E_MJ': {k: E[k] / 1e6 for k in ('src', 'form', 'flow', 'make', 'conv', 'fus', 'end', 'brem', 'sync', 'ohm', 'adep')},
               'E_heat_MJ': E_heat(E) / 1e6, 'Vpk_MV': E['Vpk'] / 1e6, 'a_min_um': E['a_min'] * 1e6,
               'a_pk_floor_um': E['a_pk_floor'] * 1e6, 'fdep_eff': E['fdep_eff'], 'burnup': E['burnup'],
               'g_vA_max_flat': E['g_vA_max'], 'g_vA_max_rise': E['g_vA_rise'], 'closure': E['closure']}
        nom = design(E, 0.8)
        Ea = run(**p, yfac=0.3)   # adverse physics without carbon (carbon not modelled here)
        adv_track = plant(Ea, 0.5, nom['f'], 0.5, 0.5, house=nom['house'])
        hl = dict(nom['house']); hl['cryo'] = 2 * hl['cryo']
        adv_lab = plant(Ea, 0.5, nom['f'], 0.40, 0.40, house=hl)
        row['plant_nominal'] = {k: nom[k] for k in ('Q', 'Pnet', 'f', 'P_drive', 'P_heat', 'P_house')}
        row['plant_adverse_trackconv_y0.3_r0.5_noC'] = {k: adv_track[k] for k in ('Q', 'Pnet')}
        row['plant_adverse_labr2corner_heat0.40_cryo2x_y0.3_r0.5_noC'] = {k: adv_lab[k] for k in ('Q', 'Pnet')}
        Ep = run(**p, perp=True)
        row['QC_r0.8_perp_spitzer'] = Q_pulse(Ep, 0.8)
        res[name] = row
        print(name, rnd({k: row[k] for k in ('QC_r0.8', 'QF_r0.8', 'closure', 'g_vA_max_rise')}), rnd(row['plant_nominal']),
              rnd(row['plant_adverse_trackconv_y0.3_r0.5_noC']), rnd(row['plant_adverse_labr2corner_heat0.40_cryo2x_y0.3_r0.5_noC']), flush=True)
    out['cases'] = res
    # Levitt 2024 benchmark: thermal D-D neutron rate, 1.5 keV, 5e16 cm^-3, a 6 mm, 30 cm
    n, T, a, l = 5e22, 1.5, 6e-3, 0.30
    rate = 0.5 * n * n * sv_ddn(T) * np.pi * a * a * l
    out['levitt_DD_n_per_us'] = {'1.5keV_5e22_6mm_30cm': rate * 1e-6,
                                 'paper_estimate': 4e7, 'paper_measured': 3e7,
                                 '1.5keV_1e23_6mm_30cm': 0.5 * 1e23 ** 2 * sv_ddn(T) * np.pi * a * a * l * 1e-6}
    json.dump(rnd(out), open(os.path.join(HERE, 'indep.json'), 'w'), indent=1)
    print(json.dumps(rnd({k: out[k] for k in ('K', 'levitt_DD_n_per_us')}), indent=1))
