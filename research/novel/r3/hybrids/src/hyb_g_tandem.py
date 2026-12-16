"""Hybrid G: thermal-barrier tandem mirror whose end cells run on channelled alpha power (plus Be/FLiBe blanket option).
Plug physics and cost: round-2 tandem model (copied in src/tandem/, scaled from the MINIMARS design point), vectorised,
with free minor radius a, temperature T, beta and a held-house-load ledger on plant.py conventions.

Parent loss attacked: wall-plug power of the end cells (NBI/ECRH at 25-50 %) and the central-cell heat that pays for pumping
trapped ions out of the thermal barrier.
Channelling bookkeeping: eps = share of born alpha power moved by waves from alphas to end-cell ions/electrons.
  P_need_end = P_ec            (absorbed sloshing-ion + ECRH power)       supplied first by eps P_alpha, rest by wall plug
  P_trap     = central-cell heat carried off by the ions pumped from the barrier: NOT reduced (the waves still remove heat)
  surplus of channelled power over P_need_end goes back to central-cell ions.
  wave losses w_loss eps P_alpha are paid by RF at eta_h."""
import os
import sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'tandem')]
import common as C          # noqa: E402
import ledger as L          # noqa: E402
import r2_tandem as T2      # noqa: E402
from scipy.interpolate import RegularGridInterpolator   # noqa: E402
RC = sys.modules['r2_common']
from fus import sigv, keV, mu0, MeV                     # noqa: E402

MM = T2.MM
_tab = None


def alpha_table():
    """f_first_orbit and f_loss_cone*B_ch on a (B_c a) x (a) x beta grid at B_ch = 25 T."""
    global _tab
    if _tab is None:
        Bc, a, be = np.array([1., 1.5, 2, 2.67, 3.5, 5, 7]), np.array([.3, .5, .75, 1.0, 1.5]), np.array([.2, .4, .6])
        fo = np.zeros((len(Bc), len(a), len(be)))
        lc = fo.copy()
        for i, b in enumerate(Bc):
            for j, aa in enumerate(a):
                for k, bb in enumerate(be):
                    r = T2.alpha_losses(float(b), 25.0, float(bb), float(aa), N=4000)
                    fo[i, j, k], lc[i, j, k] = r['f_first_orbit'], r['f_loss_cone'] * 25.0
        _tab = [RegularGridInterpolator((np.log(Bc), np.log(a), be), x) for x in (fo, lc)]
    return _tab


def f_prompt(Bc, Bch, beta, a):
    fo, lc = alpha_table()
    p = np.stack([np.log(Bc), np.log(a), beta], -1)
    return np.clip(fo(p) + lc(p) / Bch, 0, 1)


def phys(x, sc):
    Lc, Bc, Bch, Rp, a, beta, T = (np.asarray(x[k], float) for k in ('L', 'Bc', 'Bch', 'Rp', 'a', 'beta', 'T'))
    nu, f_phys = sc.get('nu', 1.0), sc['f_phys']
    n = beta * Bc ** 2 / (2 * mu0) / (2 * T * keV)
    V = np.pi * a ** 2 * Lc
    Pf = T2.C_CAL * n ** 2 / 4 * sigv(T) * 17.59 * MeV * V / 1e6
    Pa = 0.2 * Pf
    fp = f_prompt(Bc, Bch, beta, a)
    Bp = Bch / Rp
    npr = n / T2.n0 * (Rp / T2.R_P0) ** (-nu)
    s = npr ** 2 * (Bc / MM['B_c']) * (a / MM['a']) ** 2 * (MM['B_p'] / Bp) ** 2 * np.log(T2.R_P0) / np.log(Rp) * (T / 30.) ** -0.5
    bp = MM['beta_p'] * npr * (MM['B_p'] / Bp) ** 2
    X = MM['phi_c'] / 30.0
    R = Bch / Bc
    G = 0.5 * (2 * R + 1) / (2 * R) * np.log(4 * R + 2)
    tau = np.sqrt(np.pi) / 2 * RC.tau_ii(n, T) * G * X * np.exp(X) / (1 + 1 / (2 * X))
    Pax = n * V / tau * (2 * T + (MM['phi_c'] + MM['phi_e']) * T / 30.) * keV / 1e6
    Pbr = T2.C_CAL * RC.brems(n, T) * V / 1e6
    # synchrotron: Trubnikov vacuum emission x trapping factor, field inside the column reduced by beta, wall reflectivity r_w [A]
    Bi = Bc * np.sqrt(1 - beta)
    Psy0 = 6.2e-17 * n * T * Bi ** 2 * (1 + T / 204.) * V / 1e6
    wpwc = 5.6e4 * np.sqrt(n * 1e-6) / (1.76e11 * Bi)
    Lam = a * (5.6e4 * np.sqrt(n * 1e-6)) / 3e8 * wpwc                   # Trubnikov opacity  a w_p^2/(c w_c)
    Psy = Psy0 * np.minimum(1, 60 * (T / 511.) ** 1.5 * np.sqrt((1 - sc.get('r_w', .8)) / np.maximum(Lam, 1e-3)))
    Pbr = Pbr + Psy
    Ptrap, Pec = T2.P_trap0 * s * f_phys, T2.P_EC_abs0 * s * f_phys
    Lt = Lc + 2 * (MM['L_p'] * MM['B_p'] / Bp + 10.0)
    return dict(n=n, Pf=Pf, Pa=Pa, fp=fp, s=s, beta_p=bp, Pax=Pax, Pbr=Pbr, Ptrap=Ptrap, Pec=Pec, Lt=Lt, Psy=Psy, r_t=a * np.sqrt(Bc / Bch))


def plant(x, p, sc, held=None):
    fp = p['fp'] + sc.get('f_ax', 0.0) * (1 - p['fp'])                  # extra alpha transport loss
    p = dict(p, fp=fp)
    eps = np.minimum(x['eps'], np.minimum(sc['eps'], 1 - fp))
    ch = eps * p['Pa']
    to_end = np.minimum(ch, p['Pec'])
    Pec_ext = p['Pec'] - to_end
    Paheat = (1 - p['fp']) * p['Pa'] - to_end
    Pcc = np.maximum(0, p['Ptrap'] + p['Pax'] + p['Pbr'] - Paheat)
    Pheat = Pec_ext + Pcc + sc.get('w_loss', 0.05) * ch
    Pend = np.maximum(0, (1 - p['fp']) * p['Pa'] + Pec_ext + Pcc - p['Pbr'])
    edc = sc['eta_dc']
    r_coil = x['a'] + 0.2 + 1.25
    if held is None:
        foot = L.footprint_linear(p['Lt'], r_coil)
        size = L.cold_solenoid(r_coil, p['Lt'] - 20) / L.COLD_REF
        held = L.house(p['Pf'], L.thermal(p['Pf'], Pheat, sc['M_n']), foot, size)
    hl = held if not sc.get('adverse') else L.adverse_held(held)
    eec = sc.get('eta_ec', sc['eta_h'])                                 # plug (NBI + ECRH) wall-plug; rest at eta_h
    b = L.balance(p['Pf'], Pheat, sc['eta_h'], hl, M_n=sc['M_n'], P_dc_out=edc * Pend, P_extra_th=-edc * Pend,
                  P_drv_elec=Pec_ext * (1 / eec - 1 / sc['eta_h']))
    nw = L.F_N * p['Pf'] / (2 * np.pi * (x['a'] + 0.2) * x['L'])
    return b, held, dict(Pheat=Pheat, nw=nw, to_end=to_end, Pcc=Pcc)


SP = C.Space([('L', 15, 200, 'log'), ('Bc', 1, 7), ('Bch', 17, 25), ('Rp', 3, 14), ('a', .3, 1.5), ('beta', .2, .6), ('T', 15, 40), ('eps', 0, .65)])
NOM = dict(f_phys=1.0, eps=0.39, eta_h=L.ETA_H_NOM, M_n=1.2, eta_dc=0.6, nu=1.0)
ADV = dict(f_ax=0.2, f_phys=3.0, eps=0.20, eta_h=L.ETA_H_ADV, M_n=1.2, eta_dc=0.5, nu=1.0, adverse=True)   # adverse: cryo x2 held
# round-2 tandem plug efficiencies: NBI 0.25, ECRH 0.35 at the MINIMARS split (19.6 % NB) -> 0.325 effective; adverse x0.8
ETA_EC_R2 = 1 / (0.196 / 0.25 + 0.804 / 0.35)


def make(nom, adv, mode, Pmax=5000., Lmax=1e9, eps0=False, rt=0.30, bmax=0.6, amax=9.):
    def f(x):
        if eps0:
            x = dict(x, eps=0 * x['eps'])
        pn, pa = phys(x, nom), phys(x, adv)
        bn, held, e = plant(x, pn, nom)
        ba, _, ea = plant(x, pa, adv, held)
        ok = (pn['beta_p'] <= .5) & (e['nw'] <= 3.0) & (pn['Pf'] <= Pmax) & (x['Bch'] / x['Bc'] >= 3) & (pn['Lt'] <= Lmax) & (pn['r_t'] <= rt) & (x['beta'] <= bmax) & (x['a'] <= amax)
        o = np.minimum(bn['Q_eng'] / 3, ba['Q_eng']) if mode == 'robust' else bn['Q_eng']
        if mode == 'minP':                                                # smallest machine that passes the gate
            q = np.minimum(bn['Q_eng'] / 3, ba['Q_eng'])
            o = np.where(q >= 1, 1 + 1000. / pn['Pf'], q)
        return np.where(ok, o, -np.inf), dict(r_t=pn['r_t'], Psy=pn['Psy'], Qn=bn['Q_eng'], netn=bn['P_net'], Qa=ba['Q_eng'], neta=ba['P_net'], Pf=pn['Pf'], Lt=pn['Lt'],
                                             Pec=pn['Pec'], Ptrap=pn['Ptrap'], Pax=pn['Pax'], Pbr=pn['Pbr'], fp=pn['fp'], Pheat=e['Pheat'],
                                             Pheat_a=ea['Pheat'], nw=e['nw'], beta_p=pn['beta_p'], house=sum(held.values()), n=pn['n'])
    return f


def bench():
    out = []
    for (Lc, Bc, Bch) in ((82, 2.67, 26.0), (60, 2.67, 25.0), (100, 3.5, 25.0)):
        r = T2.machine(Lc, Bc, Bch, T2.R_P0)
        x = {k: np.array([v], float) for k, v in dict(L=Lc, Bc=Bc, Bch=Bch, Rp=T2.R_P0, a=.5, beta=.6, T=30.).items()}
        p = phys(x, dict(f_phys=1.0))
        out.append(dict(L_c=Lc, B_c=Bc, B_ch=Bch, **{f'{k}_ours': float(p[a][0]) for k, a in (('P_fus', 'Pf'), ('P_trap', 'Ptrap'), ('P_ax', 'Pax'), ('P_brem', 'Pbr'), ('P_ec', 'Pec'))},
                        **{f'{k}_r2': float(r[q]) for k, q in (('P_fus', 'P_fus'), ('P_trap', 'P_trap'), ('P_ax', 'P_ax'), ('P_brem', 'P_brem'), ('P_ec', 'P_endcell_abs'))},
                        f_prompt_ours=float(p['fp'][0]), f_prompt_r2=r['f_alpha_lost']))
    # MINIMARS published: P_fus 1219 MW, net 600 MW, recirculating fraction 0.187 (with its own eta 0.6/0.6 heating, no lab site load)
    m = T2.benchmark()
    return dict(points=out, minimars_published_Q_eng=1 / MM['f_recirc'], r2_model_minimars_efficiencies=m['model_optimistic_efficiencies_0p6'],
                r2_model_lab_efficiencies=m['model_lab_efficiencies'])


if __name__ == '__main__':
    res = dict(benchmark=bench())
    for b in res['benchmark']['points']:
        print({k: round(v, 2) for k, v in b.items()})
    print(res['benchmark']['minimars_published_Q_eng'], res['benchmark']['r2_model_minimars_efficiencies'])
    e0 = lambda d, **k: dict(d, eps=0, **k)
    cases = dict(
        G_robust=(NOM, ADV, 'robust', {}), G_nominal=(NOM, ADV, 'nomonly', {}),
        parent_robust=(e0(NOM), e0(ADV), 'robust', dict(eps0=True)), parent_nominal=(e0(NOM), e0(ADV), 'nomonly', dict(eps0=True)),
        parent_r2_radius_0p5=(e0(NOM), e0(ADV), 'robust', dict(eps0=True, amax=.5)),
        G_minP=(NOM, ADV, 'minP', {}), parent_minP=(e0(NOM), e0(ADV), 'minP', dict(eps0=True)),
        G_minP_M159=(dict(NOM, M_n=1.59), dict(ADV, M_n=1.4), 'minP', {}), parent_minP_M159=(e0(NOM, ) | dict(M_n=1.59), e0(ADV) | dict(M_n=1.4), 'minP', dict(eps0=True)),
        G_minP_adv_fphys2=(NOM, dict(ADV, f_phys=2.), 'minP', {}), G_minP_adv_fphys10=(NOM, dict(ADV, f_phys=10.), 'minP', {}),
        G_minP_adv_eps0=(NOM, e0(ADV), 'minP', {}), G_minP_beta0p3=(NOM, ADV, 'minP', dict(bmax=.3)), G_minP_throat0p16=(NOM, ADV, 'minP', dict(rt=.16)),
        G_minP_rw0p5=(dict(NOM, r_w=.5), dict(ADV, r_w=.0), 'minP', {}),
        G_1000MW=(NOM, ADV, 'robust', dict(Pmax=1000.)), parent_1000MW=(e0(NOM), e0(ADV), 'robust', dict(Pmax=1000., eps0=True)),
        G_300MW=(NOM, ADV, 'robust', dict(Pmax=300.)),
        G_robust_r2eff=(dict(NOM, eta_ec=ETA_EC_R2), dict(ADV, eta_ec=0.8 * ETA_EC_R2), 'robust', {}),
        G_minP_r2eff=(dict(NOM, eta_ec=ETA_EC_R2), dict(ADV, eta_ec=0.8 * ETA_EC_R2), 'minP', {}),
        parent_robust_r2eff=(e0(NOM, eta_ec=ETA_EC_R2), e0(ADV, eta_ec=0.8 * ETA_EC_R2), 'robust', dict(eps0=True)),
        parent_minP_r2eff=(e0(NOM, eta_ec=ETA_EC_R2), e0(ADV, eta_ec=0.8 * ETA_EC_R2), 'minP', dict(eps0=True)),
        G_r2box=(dict(NOM, eta_ec=ETA_EC_R2), dict(ADV, eta_ec=0.8 * ETA_EC_R2), 'robust', dict(amax=.5, Pmax=1500.)),
        parent_r2box=(e0(NOM, eta_ec=ETA_EC_R2), e0(ADV, eta_ec=0.8 * ETA_EC_R2), 'robust', dict(eps0=True, amax=.5, Pmax=1500.)))
    for k, (n, a, mode, kw) in cases.items():
        r = C.search(make(n, a, mode, **kw), SP)
        r['spearman'] = C.spearman(SP, r.pop('U'), r.pop('O'))
        r.pop('best_u')
        res[k] = dict(nominal=n, adverse=a, mode=mode, **r)
        b = r['best_aux']
        print(f"{k:24s} Qn {b['Qn']:.2f} net {b['netn']:.0f} | Qa {b['Qa']:.2f} net {b['neta']:.0f} | Pf {b['Pf']:.0f} Lt {b['Lt']:.0f} Ptrap {b['Ptrap']:.0f} Pec {b['Pec']:.0f} Ph {b['Pheat']:.0f}/{b['Pheat_a']:.0f} house {b['house']:.0f} Psy {b['Psy']:.0f} rt {b['r_t']:.2f}|",
              {q: round(v, 2) for q, v in r['best_x'].items()}, r['n_eval'], r['n_feasible_lhs'])
    C.dump('hyb_G.json', res)
