"""Reviewer's independent recompute of hybrid G (tandem mirror with alpha-channelled plugs).

Part 1: own implementation of the G point model (Bosch-Hale, NRL collision time, Pastukhov, brems, plug scaling,
        plant.py-convention house loads and balance) evaluated at the track's reported optimum points.
        Only the prompt-alpha fraction fp is taken from the track's results (it is 3-4 % and enters linearly).
Part 2: central-cell power surplus at each point: S = alpha heat kept in the central cell - (P_trap + P_ax + P_brem).
Writes review/results/g_recompute.json.  Run: .envs/sys/bin/python research/novel/r3/hybrids/review/g_recompute.py
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(HERE)
res = json.load(open(os.path.join(TRACK, 'results', 'hyb_G.json')))

keV, MeV, mu0 = 1.602176634e-16, 1.602176634e-13, 4e-7 * np.pi


def sigv_dt(T):                                   # Bosch & Hale 1992, m^3/s, T in keV
    BG, mrc2 = 34.3827, 1124656.0
    C1, C2, C3, C4, C5, C6, C7 = 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5
    th = T / (1 - T * (C2 + T * (C4 + T * C6)) / (1 + T * (C3 + T * (C5 + T * C7))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C1 * th * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6


def lnL(n, T):                                    # same Coulomb log as the track (electron form)
    return 24 - np.log(np.sqrt(n * 1e-6) / (T * 1e3))


def tau_ii(n, T, mu=2.5):
    return 2.09e7 * (T * 1e3) ** 1.5 * np.sqrt(mu) / (n * 1e-6 * lnL(n, T))


# MINIMARS design point (UCRL-92631 Table 1 as transcribed by round 2)
MM = dict(P_fus=1219.0, L_c=82.0, a=0.5, B_c=2.67, beta=0.6, B_ch=26.0, B_p=1.98, beta_p=0.17, P_NB=7.76, P_EC=31.8,
          phi_c=132.0, phi_e=146.0, L_p=8.0)
T0 = 30.0
FP0 = 0.03845                                      # round-2 prompt loss at the MINIMARS point


def core(Lc, Bc, a, beta, T, C=1.0):
    n = beta * Bc ** 2 / (2 * mu0) / (2 * T * keV)
    V = np.pi * a ** 2 * Lc
    return n, V, C * n ** 2 / 4 * sigv_dt(T) * 17.59 * MeV * V / 1e6


n0, V0, pf = core(MM['L_c'], MM['B_c'], MM['a'], MM['beta'], T0)
C_CAL = MM['P_fus'] / pf
X = MM['phi_c'] / T0


def pax(n, V, T, R):
    G = 0.5 * (2 * R + 1) / (2 * R) * np.log(4 * R + 2)
    tau = np.sqrt(np.pi) / 2 * tau_ii(n, T) * G * X * np.exp(X) / (1 + 1 / (2 * X))
    return n * V / tau * (2 * T + (MM['phi_c'] + MM['phi_e']) * T / T0) * keV / 1e6


def brem(n, V, T):
    return C_CAL * 5.35e-37 * n ** 2 * np.sqrt(T) * V / 1e6


P_trap0 = 0.2 * MM['P_fus'] * (1 - FP0) - pax(n0, V0, T0, MM['B_ch'] / MM['B_c']) - brem(n0, V0, T0)
P_EC0 = MM['P_NB'] + MM['P_EC']
R_P0 = MM['B_ch'] / MM['B_p']


def point(x, fp, f_phys=1.0, f_ax=0.0, eps_cap=0.39, eta_h=0.5, eta_dc=0.6, M_n=1.2, r_w=0.8, held=None, cryo_mult=1.0,
          T_exp=-0.5, eta_ec=None):
    Lc, Bc, Bch, Rp, a, beta, T, eps = (x[k] for k in ('L', 'Bc', 'Bch', 'Rp', 'a', 'beta', 'T', 'eps'))
    n, V, Pf = core(Lc, Bc, a, beta, T, C_CAL)
    Pa = 0.2 * Pf
    Bp = Bch / Rp
    npr = n / n0 * (Rp / R_P0) ** -1
    s = npr ** 2 * (Bc / MM['B_c']) * (a / MM['a']) ** 2 * (MM['B_p'] / Bp) ** 2 * np.log(R_P0) / np.log(Rp) * (T / 30.) ** T_exp
    Pax = pax(n, V, T, Bch / Bc)
    Bi = Bc * np.sqrt(1 - beta)
    Psy0 = 6.2e-17 * n * T * Bi ** 2 * (1 + T / 204.) * V / 1e6
    wp = 5.6e4 * np.sqrt(n * 1e-6)
    Lam = a * wp / 3e8 * wp / (1.76e11 * Bi)
    Psy = Psy0 * min(1, 60 * (T / 511.) ** 1.5 * np.sqrt((1 - r_w) / max(Lam, 1e-3)))
    Pbr = brem(n, V, T) + Psy
    Ptrap, Pec = P_trap0 * s * f_phys, P_EC0 * s * f_phys
    Lt = Lc + 2 * (MM['L_p'] * MM['B_p'] / Bp + 10.0)
    fp = fp + f_ax * (1 - fp)
    e = min(eps, eps_cap, 1 - fp)
    ch = e * Pa
    to_end = min(ch, Pec)
    Paheat = (1 - fp) * Pa - to_end
    surplus = Paheat - (Ptrap + Pax + Pbr)
    Pcc = max(0.0, -surplus)
    Pec_ext = Pec - to_end
    Pheat = Pec_ext + Pcc + 0.05 * ch
    Pend = max(0.0, (1 - fp) * Pa + Pec_ext + Pcc - Pbr)
    Pn = 14.07 / 17.59 * Pf
    th = M_n * Pn + (Pf - Pn) + Pheat - eta_dc * Pend
    if held is None:                               # plant.py house rules on a linear machine, sized at this point
        rc = a + 1.45
        w, wsh = (300 - 20) / 20 / 0.20, (300 - 80) / 80 / 0.29
        size = 2 * np.pi * rc * (Lt - 20) / (4 * np.pi ** 2 * 3.3 * 2.63)
        foot = (Lt + 6) * (2 * rc + 6)
        thd = M_n * Pn + (Pf - Pn) + Pheat
        held = dict(cryo=(3.3e-5 * Pn + 10.7e-3 * size) * w + 160e-3 * size * wsh, pump=0.01 * thd, fuel=15.2 / 2000 * Pf,
                    magnet_ps=2.0, site_fixed=max(5.0, 70.6 * foot / (np.pi * (1.75 * 8.94) ** 2)), site_var=0.0435 * thd)
    hl = dict(held, cryo=held['cryo'] * cryo_mult)
    eec = eta_h if eta_ec is None else eta_ec
    gross = 0.40 * (th + 0.9 * hl['pump']) + eta_dc * Pend
    recirc = Pheat / eta_h + Pec_ext * (1 / eec - 1 / eta_h) + sum(hl.values())
    return dict(Q=gross / recirc, net=gross - recirc, Pf=Pf, Lt=Lt, Pa=Pa, Ptrap=Ptrap, Pec=Pec, Pax=Pax, Pbr=Pbr, Pheat=Pheat,
                to_end=to_end, surplus=surplus, house=sum(held.values()), wallplug_plug=Pec_ext / eec), held


def both(x, fp, **kw):
    n, held = point(x, fp, **{k: v for k, v in kw.items() if k in ('T_exp', 'eta_ec')})
    adv_kw = dict(f_phys=3.0, f_ax=0.2, eps_cap=0.20, eta_h=0.40, eta_dc=0.5, held=held, cryo_mult=2.0,
                  T_exp=kw.get('T_exp', -0.5))
    if kw.get('eta_ec'):
        adv_kw['eta_ec'] = 0.8 * kw['eta_ec']
    a, _ = point(x, fp, **adv_kw)
    return n, a


out = {}
print(f'C_CAL {C_CAL:.4f}  n0 {n0:.3e}  P_trap0 {P_trap0:.2f}  (track 1.28296 1.7704e20 206.357)')
for k in ('G_robust', 'parent_robust', 'G_minP', 'parent_minP', 'G_1000MW', 'parent_1000MW', 'G_r2box', 'parent_r2box'):
    r = res[k]
    x = dict(r['best_x'])
    if k.startswith('parent'):
        x['eps'] = 0.0
    fp = r['best_aux']['fp']
    eta_ec = 1 / (0.196 / 0.25 + 0.804 / 0.35) if 'r2box' in k else None
    n, a = both(x, fp, eta_ec=eta_ec)
    b = r['best_aux']
    out[k] = dict(track=dict(Qn=b['Qn'], netn=b['netn'], Qa=b['Qa'], neta=b['neta'], Pf=b['Pf']),
                  reviewer=dict(Qn=n['Q'], netn=n['net'], Qa=a['Q'], neta=a['net'], Pf=n['Pf']),
                  nominal_surplus_MW=n['surplus'], nominal_alpha_heat_MW=n['Pa'], nominal_to_end_MW=n['to_end'],
                  nominal_Pec_MW=n['Pec'], nominal_Ptrap_Pax_Pbr_MW=n['Ptrap'] + n['Pax'] + n['Pbr'],
                  adverse_surplus_MW=a['surplus'], adverse_to_end_MW=a['to_end'], adverse_Pec_MW=a['Pec'])
    print(f"{k:15s} track {b['Qn']:.3f}/{b['Qa']:.3f} Pf {b['Pf']:.0f} | reviewer {n['Q']:.3f} ({n['net']:+.0f}) / {a['Q']:.3f} ({a['net']:+.0f})"
          f" | nominal surplus {n['surplus']:.0f} MW (alpha {n['Pa']:.0f}, to_end {n['to_end']:.1f}, Pec {n['Pec']:.1f}); adverse surplus {a['surplus']:.0f}")
os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
json.dump(dict(C_CAL=C_CAL, n0=n0, P_trap0=P_trap0, points=out), open(os.path.join(HERE, 'results', 'g_recompute.json'), 'w'), indent=1)
