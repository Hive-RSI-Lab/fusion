"""Hybrid D: reactor-scale QI stellarator run in hot-ion mode by alpha channelling (waves move alpha energy to ions and
expel cooled alphas as ash).

Parent (round 2, recent-results): QI stellarator, Stellaris class, self-consistent ISS04 (P_loss = W/tau), Q_eng 0.99-1.13 at
f_ren 0.8 and 2.0-2.7 at f_ren 1.0. It dies of the confinement factor f_ren: tau_E falls as P^-0.61, so every MW of
alpha heating buys less confinement. Hybrid attack: at fixed pressure (beta limit) put the pressure in hot ions (more
sigma-v per pascal) and pump ash out faster (less dilution), so the same tau_E makes more fusion.
Costs charged:
  P_ie   = 1.5 n_e (T_i - T_e)/tau_eq V           ion -> electron equilibration (Spitzer), must be paid by ion heating
  ions   : (f_ch + (1-f_ch) f_i,cl) (1-f_aloss) P_alpha + P_h,i = W_i/tau_i + P_ie
  elec.  : (1-f_ch)(1-f_i,cl)(1-f_aloss) P_alpha + P_h,e = W_e/tau_e + P_br + P_syn - P_ie
  surplus on one species is thrown away (it cannot be moved except by P_ie); heaters at eta_h make up deficits.
  wave power w_loss f_ch P_alpha is lost (heat to wall).
  tau_i = tau_E (T_e/T_i)^k_i: k_i 0 nominal (one global tau), 1.5 adverse (gyro-Bohm-like ion channel).
  ash: f_He = n_DT^2 sigv rho tau_E / (4 n_e), rho = tau_He*/tau_E: parent 3, hybrid scanned 1-3 (channelling expels ash).
Density limit: Sudo n_e <= 0.25 sqrt(P B/(a^2 R)) 1e20 with P = W/tau. beta <= 5 %."""
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'tandem'), os.path.join(HERE, 'd_qi')]
import common as C      # noqa: E402
import ledger as L      # noqa: E402
import r2_common as RC  # noqa: E402
from iss04_r2 import tau_sc, iss04   # noqa: E402
from fus import sigv, keV, mu0, MeV   # noqa: E402
E_DT = 17.59 * MeV


def f_ion_classical(Te):
    """Classical share of alpha power to ions (Stix): (1/x) int_0^x du/(1+u^1.5), x = 3.52 MeV / E_c, E_c = 33 T_e (DT)."""
    Te = np.asarray(Te, float)
    x = 3520.0 / (33.0 * Te)
    u = np.linspace(0, 1, 401)[None, :] * x.reshape(-1, 1)
    g = 1 / (1 + u ** 1.5)
    return (np.trapezoid(g, u, axis=1) / x.ravel()).reshape(Te.shape)


def phys(x, sc):
    R, Asp, B, beta, Te, tr, fch, rho = (np.asarray(x[k], float) for k in ('R', 'A', 'B', 'beta', 'Te', 'tr', 'fch', 'rho'))
    if not sc.get('hybrid', True):
        tr, fch, rho = 1.0 + 0 * R, 0 * R, 3.0 + 0 * R
    a = R / Asp
    V = 2 * np.pi ** 2 * R * a ** 2
    Ti = tr * Te
    p = beta * B ** 2 / (2 * mu0)
    W = 1.5 * p * V
    sv = sigv(Ti)
    f = np.zeros_like(R)
    for _ in range(40):                                   # steady ash fraction (fixed point)
        ne = p / (keV * (Te + (1 - f) * Ti))              # n_i = n_DT + n_He = n_e (1 - 2f) + f n_e
        nDT = ne * (1 - 2 * f)
        n19 = ne / 1e19
        tau = sc.get('tau_cal', 1.0) * tau_sc(a, R, n19, B, W / 1e6, sc.get('iota', 0.9), sc['f_ren'])
        f = np.clip(0.25 * nDT ** 2 * sv * rho * tau / ne, 0, 0.3)
    ni = ne * (1 - f)
    Pf = 0.25 * nDT ** 2 * sv * E_DT * V / 1e6
    Pa = 0.2 * Pf
    Wi, We = 1.5 * ni * Ti * keV * V / 1e6, 1.5 * ne * Te * keV * V / 1e6
    taui = tau * np.minimum(Te / Ti, 1.0) ** sc.get('k_i', 0.0)   # no ion-confinement bonus when Ti < Te (check_d_split.py)
    Zeff = sc.get('Zeff', 1.3) + 2 * f
    Pbr = RC.brems(ne, Te, Zeff) * V / 1e6
    Psy0 = 6.2e-17 * ne * Te * B ** 2 * (1 + Te / 204.) * V / 1e6
    wpe = 5.64e4 * np.sqrt(ne * 1e-6)
    Lam = a * wpe / 3e8 * wpe / (1.76e11 * B)
    Psy = Psy0 * np.minimum(1, 60 * (Te / 511.) ** 1.5 * np.sqrt((1 - sc.get('r_w', .8)) / np.maximum(Lam, 1e-3)))
    teq = RC.tau_eq_ie(ne, Te)
    Pie = 1.5 * ne * (Ti - Te) * keV * V / teq / 1e6
    fic = f_ion_classical(Te)
    fal = sc.get('f_aloss', 0.05)
    Pa_i = (fch + (1 - fch) * fic) * (1 - fal) * Pa
    Pa_e = (1 - fch) * (1 - fic) * (1 - fal) * Pa
    Phi = np.maximum(0, Wi / taui + Pie - Pa_i)
    Phe = np.maximum(0, We / tau + Pbr + Psy - Pie - Pa_e)
    Pwave = sc.get('w_loss', 0.1) * fch * Pa
    nsudo = 0.25 * np.sqrt(np.maximum(W / 1e6 / tau, 1e-9) * B / (a ** 2 * R)) * 1e20
    return dict(a=a, V=V, ne=ne, Ti=Ti, f_He=f, tau=tau, Pf=Pf, Pa=Pa, Pie=Pie, teq=teq, fic=fic, Phi=Phi, Phe=Phe,
                Pwave=Pwave, Pbr=Pbr, Psy=Psy, nsudo=nsudo, W=W)


def plant(x, p, sc, held=None):
    Ph = p['Phi'] + p['Phe']
    a, R = p['a'], np.asarray(x['R'], float)
    if held is None:
        held = L.house(p['Pf'], L.thermal(p['Pf'], Ph, sc['M_n']), L.footprint_torus(R, a + 1.5),
                       L.cold_torus(R, a, sc.get('coil_cplx', 1.5)) / L.COLD_REF)
    else:
        held = L.adverse_held(held)
    b = L.balance(p['Pf'], Ph, sc['eta_h'], held, M_n=sc['M_n'], P_drv_elec=p['Pwave'] / sc['eta_h'])
    return b, held, dict(Ph=Ph, nw=L.F_N * p['Pf'] / (4 * np.pi ** 2 * R * (a + 0.2)))


SPEC = [('R', 8, 30, 'log'), ('A', 6, 12), ('B', 5, 10), ('beta', .01, .05), ('Te', 5, 25), ('tr', 1, 1.8),
        ('fch', 0, .7), ('rho', 1, 3)]
SP = C.Space(SPEC)
NOM = dict(hybrid=True, f_ren=1.0, k_i=0.0, w_loss=0.1, f_aloss=0.05, Zeff=1.3, eta_h=L.ETA_H_NOM, M_n=1.2)
ADV = dict(hybrid=True, f_ren=0.8, k_i=1.5, w_loss=0.2, f_aloss=0.10, Zeff=1.3, eta_h=L.ETA_H_ADV, M_n=1.2)


def make(nom, adv, mode, Pmax=5000.):
    def f(x):
        pn, pa = phys(x, nom), phys(x, adv)
        bn, held, e = plant(x, pn, nom)
        ba, _, ea = plant(x, pa, adv, held)
        ok = (pn['ne'] <= pn['nsudo']) & (pn['Pf'] <= Pmax) & (e['nw'] <= 3) & (pn['f_He'] < 0.3)
        o = np.minimum(bn['Q_eng'] / 3, ba['Q_eng']) if mode == 'robust' else bn['Q_eng']
        return np.where(ok, o, -np.inf), dict(Qn=bn['Q_eng'], netn=bn['P_net'], Qa=ba['Q_eng'], neta=ba['P_net'], Pf=pn['Pf'], Pf_a=pa['Pf'],
                                             ne=pn['ne'], nsudo=pn['nsudo'], tau=pn['tau'], tau_a=pa['tau'], f_He=pn['f_He'], Pie=pn['Pie'],
                                             teq=pn['teq'], fic=pn['fic'], Phi=pn['Phi'], Phe=pn['Phe'], Phi_a=pa['Phi'], Phe_a=pa['Phe'],
                                             Psy=pn['Psy'], Pbr=pn['Pbr'], a=pn['a'], nw=e['nw'], house=sum(held.values()))
    return f


def bench():
    """(1) Stellaris point A (FED 2025 Table 5): a 1.3, R 12.74, B 9, <beta> 2.76 %, W 504.65 MJ, <n_e> 3.17e20, tau 1.46 s,
           P_fus 2.7 GW. Parent mode, f_ren 1, rho 3, scan T. (2) classical alpha ion share vs Stix closed form at 10 keV.
       (3) Spitzer tau_eq at n 1e20, 10 keV vs NRL formulary (tau_eq = (m_i/2m_e) tau_e)."""
    out = {}
    rows = []
    for T in np.arange(8, 20.1, 1.0):
        x = dict(R=np.array([12.74]), A=np.array([12.74 / 1.3]), B=np.array([9.0]), beta=np.array([0.0276]), Te=np.array([T]),
                 tr=np.array([1.0]), fch=np.array([0.0]), rho=np.array([3.0]))
        p = phys(x, dict(NOM, hybrid=False, f_ren=1.0))
        p0 = phys(dict(x, rho=np.array([1e-9])), dict(NOM, f_ren=1.0))
        rows.append(dict(T=float(T), Pf_noash=float(p0['Pf'][0]), ne_noash=float(p0['ne'][0]), tau_noash=float(p0['tau'][0]),
                         W_MJ=float(p0['W'][0] / 1e6), Pf_rho3=float(p['Pf'][0]), f_He_rho3=float(p['f_He'][0])))
    out['stellaris_A_scan'] = rows
    out['stellaris_A_published'] = dict(W_MJ=504.65, ne=3.17e20, tau_s=1.46, Pf_MW=2700)
    out['tau_sc_at_published_W_n'] = float(tau_sc(1.3, 12.74, 31.7, 9.0, 504.65, 0.9, 1.0))
    out['f_ion_classical_10keV'] = float(f_ion_classical(np.array([10.0]))[0])
    out['tau_eq_1e20_10keV_s'] = float(RC.tau_eq_ie(1e20, 10.0))
    return out


def cases():
    par = dict(NOM, hybrid=False)
    par_a = dict(ADV, hybrid=False, k_i=0.0)
    return dict(
        D_robust=(NOM, ADV, 'robust', {}), D_nominal=(NOM, ADV, 'nomonly', {}),
        D_robust_ash_only=(dict(NOM, hybrid=True), ADV, 'robust', dict(fix=dict(tr=1.0))),
        D_robust_hotion_only=(NOM, ADV, 'robust', dict(fix=dict(rho=3.0))),
        D_robust_fren09=(NOM, dict(ADV, f_ren=0.9), 'robust', {}),
        D_robust_adv_global_tau=(NOM, dict(ADV, k_i=0.0), 'robust', {}),
        D_robust_2000MW=(NOM, ADV, 'robust', dict(Pmax=2000.)),
        parent_QI=(par, par_a, 'robust', {}), parent_QI_nominal=(par, par_a, 'nomonly', {}),
        parent_QI_fren115=(dict(par, f_ren=1.15), par_a, 'nomonly', {}),
        parent_QI_2000MW=(par, par_a, 'robust', dict(Pmax=2000.)))


PARTS = os.path.join(C.RES, 'hyb_D_parts')


def run_case(k, **skw):
    n, a, mode, kw = cases()[k]
    kw = dict(kw)
    fix = kw.pop('fix', {})
    sp = C.Space([s if s[0] not in fix else (s[0], fix[s[0]] * 0.9999, fix[s[0]] * 1.0001) for s in SPEC]) if fix else SP
    r = C.search(make(n, a, mode, **kw), sp, **skw)
    r['spearman'] = C.spearman(sp, r.pop('U'), r.pop('O')); r.pop('best_u')
    out = dict(nominal=n, adverse=a, mode=mode, fixed=fix, **r)
    b = r['best_aux']
    print(f"{k:26s} Qn {b['Qn']:.2f} net {b['netn']:.0f} | Qa {b['Qa']:.2f} net {b['neta']:.0f} | Pf {b['Pf']:.0f}/{b['Pf_a']:.0f} ne {b['ne']:.3g}/{b['nsudo']:.3g} tau {b['tau']:.2f}/{b['tau_a']:.2f} fHe {b['f_He']:.3f} Pie {b['Pie']:.0f} Ph {b['Phi']:.0f}+{b['Phe']:.0f} / {b['Phi_a']:.0f}+{b['Phe_a']:.0f} a {b['a']:.2f} nw {b['nw']:.2f} house {b['house']:.0f}|",
          {q: round(v, 3) for q, v in r['best_x'].items()}, r['n_eval'], r['n_feasible_lhs'], flush=True)
    return out


if __name__ == '__main__':
    import json
    arg = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if arg in ('bench', 'all', 'merge'):
        b0 = bench()
        print('tau_sc at Stellaris A:', b0['tau_sc_at_published_W_n'], 'f_i,cl(10 keV)', b0['f_ion_classical_10keV'], 'tau_eq', b0['tau_eq_1e20_10keV_s'])
        for r in b0['stellaris_A_scan']:
            print({k: round(v, 3) if v < 100 else round(v) for k, v in r.items()})
    if arg == 'smoke':
        run_case('D_robust', n_lhs=300, gens=2)
    elif arg in cases():
        os.makedirs(PARTS, exist_ok=True)
        r = run_case(arg)
        C.dump(os.path.join('hyb_D_parts', arg + '.json'), r)
    elif arg in ('all', 'merge'):
        res = dict(benchmark=b0)
        for k in cases():
            fp = os.path.join(PARTS, k + '.json')
            if arg == 'all' and not os.path.exists(fp):
                os.makedirs(PARTS, exist_ok=True)
                C.dump(os.path.join('hyb_D_parts', k + '.json'), run_case(k))
            if os.path.exists(fp):
                res[k] = json.load(open(fp))
            else:
                res[k] = dict(missing=True)
        C.dump('hyb_D.json', res)
