"""Hybrid C: diamagnetic-bubble (beta -> 1) central cell of a gas-dynamic trap + helical-mirror plugs + multiplier blanket.

Parent loss attacked: axial gas-dynamic end loss of a GDT, tau_par = R L/(2 v_m), which needs L > 5 km for a reactor.
Bubble model = Beklemishev, Phys. Plasmas 23 (2016) 082506, arXiv:1606.05454, Eqs. (37)-(41) [X], in SI:
  boundary layer   lam = sqrt(k_eta eta_perp L R_m / (4 mu0 v_m))         (classical Spitzer eta_perp for k_eta = 1)
                   kinetic floor lam >= k_lam rho_i(B_v)                   (his item 4: layer ~ rho_i; scanned)
  particle time    tau_n = S (sqrt15/4) (a/lam) tau_GDT,  tau_GDT = L R_m/(2 v_m),  v_m = sqrt(k_v T/M_i)
                   (v_m = sqrt(T/M_i) reproduces his tau_GDT 5e-5 s; k_v = 2 is the p/(n M_i) reading, adverse)
  energy           8 T lost per escaping ion-electron pair (GDT scaling, tau_E = 3 tau_n / 8)
  density          beta = 1 inside: n = B_v^2/(2 mu0)/(2 T)
  helical plugs    S = particle-loss suppression of the helical mirror. SMOLA measured R_eff > 10 behind an R ~ 3 mirror
                   with 4 eV ions [M]; S = 3.3 nominal, 1 adverse (multiple-mirror action needs scattering, mfp >> L at 10 keV).
  alphas           absolutely confined fraction in a field-free cylinder (canonical momentum), rest leak through a layer
                   of width rho_alpha; heating fraction f_a = f_abs + (1 - f_abs) tau_l/(tau_l + tau_s/3).
Parent (bulk GDT): n = beta B_c^2/(2 mu0)/(2T), tau_n = S R_m/sqrt(1-beta) L/(2 v_m), beta <= 0.6.
"""
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'tandem')]
import common as C      # noqa: E402
import ledger as L      # noqa: E402
import r2_common as RC  # noqa: E402
from fus import sigv, keV, mu0, MeV   # noqa: E402
MI, MA, QE = 2.5 * 1.66053907e-27, 6.6446573e-27, 1.602176634e-19


def eta_perp(T):
    """Spitzer perpendicular resistivity, ohm m (NRL formulary: 1.03e-4 Z lnL T_eV^-1.5), lnL 17."""
    return 1.03e-4 * 17.0 * (T * 1e3) ** -1.5


def vm(T, k_v=1.0):
    return np.sqrt(k_v * T * keV / MI)


def f_abs(a, Bm, N=200000, seed=3):
    """Absolutely confined alpha fraction in a field-free cylinder: E < |P| Omega_m, P = r v_theta of the confined sign."""
    rng = np.random.default_rng(seed)
    r = a * np.sqrt(rng.random(N))
    mu, ph = rng.uniform(-1, 1, N), rng.uniform(0, 2 * np.pi, N)
    v = np.sqrt(2 * 3.52 * MeV / MA)
    return float(np.mean(-r * np.sqrt(1 - mu ** 2) * np.cos(ph) * (2 * QE * Bm / MA) > v / 2))


_ga = np.geomspace(0.1, 3, 25)
_fa = np.array([f_abs(a, 20.0) for a in _ga])


def layer(Lc, a, Bv, Bm, T, sc):
    R = Bm / Bv
    v = vm(T, sc.get('k_v', 1.0))
    tg = R * Lc / (2 * v)
    lam_mhd = np.sqrt(sc.get('k_eta', 1.0) * eta_perp(T) * Lc * R / (4 * mu0 * v))
    rho = np.sqrt(2 * MI * T * keV) / (QE * Bv)
    lam = np.minimum(np.maximum(lam_mhd, sc.get('k_lam', 0.0) * rho), a / 2)
    return dict(R=R, tg=tg, lam=lam, lam_mhd=lam_mhd, rho=rho, taun=sc.get('S', 1.0) * np.sqrt(15) / 4 * a / lam * tg)


def phys(x, sc):
    Lc, a, Bv, Bm, beta, T = (np.asarray(x[k], float) for k in ('L', 'a', 'Bc', 'Bm', 'beta', 'T'))
    V = np.pi * a ** 2 * Lc
    if sc['bubble']:
        n = Bv ** 2 / (2 * mu0) / (2 * T * keV)
        ly = layer(Lc, a, Bv, Bm, T, sc)
        tau, lam = ly['taun'], ly['lam']
    else:
        n = beta * Bv ** 2 / (2 * mu0) / (2 * T * keV)
        lam = a / 2
        tau = sc.get('S', 1.0) * Bm / Bv / np.sqrt(1 - beta) * Lc / (2 * vm(T, sc.get('k_v', 1.0)))
    Pf = n ** 2 / 4 * sigv(T) * 17.59 * MeV * V / 1e6
    R = Bm / Bv
    va = np.sqrt(2 * 3.52 * MeV / MA)
    rha = MA * va / (2 * QE * Bv)
    tl = np.maximum(a / (2 * np.minimum(np.maximum(lam, rha), a / 2)) * R, 1) * Lc / va
    ts = RC.tau_slow_e(n, T, 4.0) / 4
    fab = np.interp(np.log(a * Bm / 20), np.log(_ga), _fa)
    if not sc['bubble']:                                              # adiabatic alphas, plain loss cone
        fab = np.sqrt(np.maximum(0, 1 - np.sqrt(1 - beta) / R)); tl = 0 * tl
    fa = fab + (1 - fab) * tl / (tl + ts / 3)
    Pax = n * V / tau * 8.0 * T * keV / 1e6
    Pbr = RC.brems(n, T) * sc.get('Zbr', 1.2) * V / 1e6
    return dict(n=n, Pf=Pf, Pa=0.2 * Pf, fa=fa, tau=tau, tauE=3 * tau / 8, lam=lam, Pax=Pax, Pbr=Pbr, ts=ts, V=V)


def plant(x, p, sc, held=None):
    Ph = np.maximum(0, p['Pax'] + p['Pbr'] - p['fa'] * p['Pa'])
    rc = x['a'] + 0.2 + 1.25
    Lt = x['L'] + 2 * sc.get('L_plug', 10.0) + 20.0
    if held is None:
        held = L.house(p['Pf'], L.thermal(p['Pf'], Ph, sc['M_n']), L.footprint_linear(Lt, rc), L.cold_solenoid(rc, Lt - 20) / L.COLD_REF)
    else:
        held = L.adverse_held(held)
    edc = sc.get('eta_dc', 0.0)
    Pend = p['Pax'] + (1 - p['fa']) * p['Pa']
    b = L.balance(p['Pf'], Ph, sc['eta_h'], held, M_n=sc['M_n'], P_dc_out=edc * Pend, P_extra_th=-edc * Pend)
    return b, held, dict(Ph=Ph, Lt=Lt, nw=L.F_N * p['Pf'] / (2 * np.pi * (x['a'] + .2) * x['L']))


SP = C.Space([('L', 5, 300, 'log'), ('a', .1, 3.0, 'log'), ('Bc', .2, 10, 'log'), ('Bm', 12, 25), ('beta', .3, .98), ('T', 5, 40)])
NOM = dict(bubble=True, k_eta=1.0, k_lam=0.0, k_v=1.0, S=3.3, eta_h=L.ETA_H_NOM, M_n=1.2)       # Beklemishev MHD layer, SMOLA plug
ADV = dict(bubble=True, k_eta=10.0, k_lam=1.0, k_v=2.0, S=1.0, eta_h=L.ETA_H_ADV, M_n=1.2)     # x10 resistivity, rho_i floor, no plug


def make(nom, adv, mode, Pmax=5000.):
    def f(x):
        pn, pa = phys(x, nom), phys(x, adv)
        bn, held, e = plant(x, pn, nom)
        ba, _, ea = plant(x, pa, adv, held)
        ok = (e['nw'] <= 3) & (pn['Pf'] <= Pmax) & (x['Bm'] / x['Bc'] >= 2)
        if nom['bubble']:
            ok &= pn['lam'] <= x['a'] / 10                               # thin-layer model valid
        else:
            ok &= x['beta'] <= 0.6
        o = np.minimum(bn['Q_eng'] / 3, ba['Q_eng']) if mode == 'robust' else bn['Q_eng']
        return np.where(ok, o, -np.inf), dict(Qn=bn['Q_eng'], netn=bn['P_net'], Qa=ba['Q_eng'], neta=ba['P_net'], Pf=pn['Pf'], Pf_a=pa['Pf'], Lt=e['Lt'],
                                             n=pn['n'], tau=pn['tau'], tauE=pn['tauE'], lam=pn['lam'], lam_a=pa['lam'], fa=pn['fa'], fa_a=pa['fa'],
                                             Pax=pn['Pax'], Pax_a=pa['Pax'], Pbr=pn['Pbr'], Ph=e['Ph'], Ph_a=ea['Ph'], nw=e['nw'], house=sum(held.values()))
    return f


def bench():
    """(1) Beklemishev 2016 Sec. IV estimate: L 30 m, a 1 m, B_v 10 T, R_m 2, T 9 keV (n_B 1.4e22 at 10 T):
           published lam ~ 2e-4 m, tau_GDT ~ 5e-5 s, tau_E = 3a/(8 lam) tau_GDT ~ 0.1 s, n tau_E ~ 1.4e21 m^-3 s.
       (2) plain GDT at the same density: length for n tau_E = 1e20 (paper: a GDT reactor needs L > 5 km).
       (3) what the same 30 m x 1 m bubble gives as a plant, and the fusion power density / wall load it implies."""
    x = dict(L=np.array([30.]), a=np.array([1.]), Bc=np.array([10.]), Bm=np.array([20.]), beta=np.array([.6]), T=np.array([9.]))
    ly = layer(x['L'], x['a'], x['Bc'], x['Bm'], x['T'], dict(k_eta=1.0, k_lam=0.0, k_v=1.0, S=1.0))
    p = phys(x, dict(bubble=True, k_eta=1.0, k_lam=0.0, S=1.0))
    out = dict(published=dict(lam_m=2e-4, tau_GDT_s=5e-5, tau_E_s=0.1, n_B=1.4e22, ntauE=1.4e21),
               ours=dict(lam_m=float(ly['lam'][0]), tau_GDT_s=float(ly['tg'][0]), tau_E_s=float(p['tauE'][0]),
                         tau_E_3a8lam_s=float(3 * 1.0 / (8 * ly['lam'][0]) * ly['tg'][0]), n_B=float(p['n'][0]),
                         ntauE=float(p['n'][0] * p['tauE'][0]), rho_i_m=float(ly['rho'][0])))
    out['ratio_ours_over_published'] = {k: out['ours'][k] / out['published'][k] for k in out['published']}
    # plain GDT at 10 T, R 2, n_B: tau_E = 3/8 R L/(2 v_m); length for n tau_E = 1e20
    n = out['ours']['n_B']
    out['plain_GDT_length_km_for_ntauE_1e20'] = float(1e20 / n / (3 / 8) * 2 * vm(9.0) / 2.0 / 1e3)
    out['bubble_30m_Pfus_MW'] = float(p['Pf'][0])
    out['bubble_30m_Pfus_density_MW_m3'] = float(p['Pf'][0] / p['V'][0])
    out['bubble_30m_neutron_wall_load_MW_m2'] = float(L.F_N * p['Pf'][0] / (2 * np.pi * 1.2 * 30))
    # the field at which the neutron wall load is 3 MW/m2 (a 1 m, 30 m, 9 keV): Pf ~ B^4
    out['B_v_for_3MWm2_T'] = float(10 * (3 / out['bubble_30m_neutron_wall_load_MW_m2']) ** 0.25)
    out['ntauE_at_that_B'] = float(out['ours']['ntauE'] * (out['B_v_for_3MWm2_T'] / 10) ** 2)
    return out


if __name__ == '__main__':
    res = dict(benchmark=bench())
    print(res['benchmark'])
    blk = dict(bubble=False, eta_h=L.ETA_H_NOM, M_n=1.2, S=1.0, k_v=1.0)
    blk_a = dict(blk, eta_h=L.ETA_H_ADV, k_v=2.0)
    cases = dict(
        C_robust=(NOM, ADV, 'robust', {}), C_nominal=(NOM, ADV, 'nomonly', {}),
        C_robust_1000MW=(NOM, ADV, 'robust', dict(Pmax=1000.)),
        C_nom_kinetic_floor=(dict(NOM, k_lam=1.0), ADV, 'robust', {}),
        C_adv_x100_resistivity=(NOM, dict(ADV, k_eta=100.0), 'robust', {}),
        C_adv_plug_works=(NOM, dict(ADV, S=3.3), 'robust', {}),
        C_no_plug=(dict(NOM, S=1.0), ADV, 'robust', {}),
        parent_bulk_GDT=(blk, blk_a, 'nomonly', {}), parent_bulk_GDT_helical_S3p3=(dict(blk, S=3.3), blk_a, 'nomonly', {}))
    for k, (n, a, mode, kw) in cases.items():
        r = C.search(make(n, a, mode, **kw), SP)
        r['spearman'] = C.spearman(SP, r.pop('U'), r.pop('O')); r.pop('best_u')
        res[k] = dict(nominal=n, adverse=a, mode=mode, **r)
        b = r['best_aux']
        print(f"{k:28s} Qn {b['Qn']:.2f} net {b['netn']:.0f} | Qa {b['Qa']:.2f} net {b['neta']:.0f} | Pf {b['Pf']:.0f} Lt {b['Lt']:.0f} n {b['n']:.2g} tauE {b['tauE']:.3f} lam {b['lam']*1e3:.2f}/{b['lam_a']*1e3:.2f}mm fa {b['fa']:.2f}/{b['fa_a']:.2f} Ph {b['Ph']:.0f}/{b['Ph_a']:.0f} nw {b['nw']:.2f} house {b['house']:.0f}|",
              {q: round(v, 2) for q, v in r['best_x'].items()}, r['n_eval'], r['n_feasible_lhs'], flush=True)
    C.dump('hyb_C.json', res)
