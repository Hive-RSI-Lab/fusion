"""Hybrid G against its parent with a self-consistent confining potential (response to review, issues 1-2 and 4).

hyb_g_tandem.py pins the central-cell confining potential at phi_c = 4.4 T (MINIMARS 132 kV at 30 keV) and makes plug
power independent of phi_c. A central cell that is over-ignited at the design point then sends its surplus to the
direct converter, and only the hybrid can spend that surplus on its plugs. Here, for hybrid AND parent alike:

  * X = phi_c/T is a free operating variable at the nominal point and Xa at the adverse corner (range 1.5-7);
  * the plug density needed for a given X follows a plug law (default: Cohen thermal-barrier relation, below);
    plug power P_ec ~ n_p^2 (s factor of the round-2 scaling), plug beta ~ n_p, Pastukhov end loss uses X;
  * steady state is enforced: the central-cell surplus S = (1-fp) P_alpha - channelled share - (P_trap + P_ax + P_brem)
    must be <= 0 in both phases (a deficit is paid by central-cell heating at eta_h). No surplus is dumped.

Plug laws (n_p relative to the MINIMARS plug density at X0 = 4.4, at fixed central-to-barrier density ratio):
  cohen : phi_c = T_e { [(n_p/2n_c)(n_c/n_b)^(4/3)]^(2/3) - ln(n_c/n_b) }   (Cohen 1983 / Matsuda-Rognlien, quoted in
          Baldwin & TMX-U group, UCRL-89771 (1983), p. 11)  ->  n_p ~ (X + L_b)^(3/2), L_b = ln(n_c/n_b) = phi_b/T_e.
          MINIMARS barrier dip 126 kV at T_e 30 keV -> L_b = 4.2 [X] (scanned 2-6 [A]).
  boltz : conventional (no barrier) Boltzmann plug, phi_c = T_ep ln(n_p/n_c) -> n_p ~ exp(X / x_ep), x_ep = T_ep/T_c [A].
          Much steeper; the bracket in which lowering phi_c saves the parent the most plug power.
  fixed : phi_c pinned at 4.4 T (the track's original model; used for identity checks only).
P_trap (barrier pumping) is set by trapping of central-cell ions in the barrier, which at fixed n_c/n_b does not depend
on n_p: trap='fixed' (default) keeps it at the X0 value; trap='s' scales it with n_p^2 like P_ec (round-2 convention).
Temperature factors: te_trap / te_ec are the exponents of (T/30) applied to P_trap / P_ec. The track's original model
used -0.5 on both. Collisional trapping rate ~ nu_ii ~ T^-1.5 times energy per pumped ion ~ T gives -0.5 for P_trap [N];
the plug sloshing-ion and ECRH power is set by the plug ions (injection energy fixed), so te_ec = 0 by default [N].

Usage: python hyb_g_phic.py [case ...] -> results/hyb_G_phic_parts/<case>.json ; python hyb_g_phic.py merge -> results/hyb_G_phic.json
       python hyb_g_phic.py all  (every missing case, 4 worker processes)
"""
import json
import os
import sys
import time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hyb_g_tandem as G    # noqa: E402
import common as C          # noqa: E402

MM = G.MM
X0 = MM['phi_c'] / 30.0                       # 4.4
KE = (MM['phi_c'] + MM['phi_e']) / MM['phi_c']  # energy per lost ion = (2 + KE X) T  (phi_e/phi_c held at MINIMARS ratio)
PARTS = os.path.join(C.RES, 'hyb_G_phic_parts')


def gX(X):
    return X * np.exp(X) / (1 + 1 / (2 * X))


def plugfac(X, law, Lb=4.2, xep=2.0):
    """n_p(X)/n_p(X0) at fixed geometry and central density."""
    if law == 'cohen':
        return ((X + Lb) / (X0 + Lb)) ** 1.5
    if law == 'boltz':
        return np.exp((X - X0) / xep)
    return np.ones_like(X)


def phys(x, sc, X, o):
    """Track phys() at X0, then rescaled to operating potential X with plug law o['law']."""
    p = G.phys(x, sc)
    T = np.asarray(x['T'], float)
    X = np.asarray(X, float) + 0 * T
    f = plugfac(X, o['law'], o['Lb'], o['xep'])
    tf_tr = (T / 30.) ** (o['te_trap'] + 0.5)      # undo the -0.5 inside G.phys s, apply own exponent
    tf_ec = (T / 30.) ** (o['te_ec'] + 0.5)
    Pax = p['Pax'] * gX(X0) / gX(X) * (2 + KE * X) / (2 + KE * X0)
    Pec = p['Pec'] * f ** 2 * tf_ec
    Ptrap = p['Ptrap'] * tf_tr * (f ** 2 if o['trap'] == 's' else 1.0)
    return dict(p, Pax=Pax, Pec=Pec, Ptrap=Ptrap, beta_p=p['beta_p'] * f, X=X)


def surplus(x, p, sc):
    """Central-cell surplus after channelling, same bookkeeping as G.plant()."""
    fp = p['fp'] + sc.get('f_ax', 0.0) * (1 - p['fp'])
    eps = np.minimum(x['eps'], np.minimum(sc['eps'], 1 - fp))
    to_end = np.minimum(eps * p['Pa'], p['Pec'])
    return (1 - fp) * p['Pa'] - to_end - (p['Ptrap'] + p['Pax'] + p['Pbr']), to_end


SP = C.Space([('L', 15, 200, 'log'), ('Bc', 1, 7), ('Bch', 17, 25), ('Rp', 3, 14), ('a', .3, 1.5),
              ('beta', .2, .6), ('T', 15, 40), ('eps', 0, .65), ('X', 1.5, 7), ('Xa', 1.5, 7)])
SP60 = C.Space([('L', 15, 200, 'log'), ('Bc', 1, 7), ('Bch', 17, 25), ('Rp', 3, 14), ('a', .3, 1.5),
                ('beta', .2, .6), ('T', 15, 60), ('eps', 0, .65), ('X', 1.5, 7), ('Xa', 1.5, 7)])
DEF = dict(law='cohen', Lb=4.2, xep=2.0, trap='fixed', te_trap=-0.5, te_ec=0.0, closed=True)


def make(nom, adv, mode, o, Pmax=5000., eps0=False, rt=0.30, amax=9.):
    def f(x):
        if eps0:
            x = dict(x, eps=0 * x['eps'])
        Xn = x['X'] if o['law'] != 'fixed' else X0 + 0 * x['X']
        Xa = x['Xa'] if o['law'] != 'fixed' else X0 + 0 * x['Xa']
        pn, pa = phys(x, nom, Xn, o), phys(x, adv, Xa, o)
        bn, held, e = G.plant(x, pn, nom)
        ba, _, ea = G.plant(x, pa, adv, held)
        Sn, ten = surplus(x, pn, nom)
        Sa, tea = surplus(x, pa, adv)
        ok = (pn['beta_p'] <= .5) & (pa['beta_p'] <= .5) & (e['nw'] <= 3.0) & (pn['Pf'] <= Pmax) & (x['Bch'] / x['Bc'] >= 3) \
            & (pn['r_t'] <= rt) & (x['a'] <= amax)
        if o['closed']:
            ok &= (Sn <= 0) & (Sa <= 0)
        q = np.minimum(bn['Q_eng'] / 3, ba['Q_eng'])
        ob = q if mode == 'robust' else np.where(q >= 1, 1 + 1000. / pn['Pf'], q)
        return np.where(ok, ob, -np.inf), dict(Qn=bn['Q_eng'], netn=bn['P_net'], Qa=ba['Q_eng'], neta=ba['P_net'], Pf=pn['Pf'], Lt=pn['Lt'],
                                              Sn=Sn, Sa=Sa, to_end=ten, to_end_a=tea, Pec=pn['Pec'], Pec_a=pa['Pec'], Ptrap=pn['Ptrap'],
                                              Pax=pn['Pax'], Pax_a=pa['Pax'], Pbr=pn['Pbr'], Pheat=e['Pheat'], Pheat_a=ea['Pheat'],
                                              Pcc=e['Pcc'], Pcc_a=ea['Pcc'], beta_p=pn['beta_p'], beta_p_a=pa['beta_p'], Xn=pn['X'], Xa=pa['X'],
                                              house=sum(held.values()), nw=e['nw'])
    return f


N, A = G.NOM, G.ADV
e0 = lambda d, **k: dict(d, eps=0, **k)
R2N, R2A = dict(N, eta_ec=G.ETA_EC_R2), dict(A, eta_ec=0.8 * G.ETA_EC_R2)


def pair(tag, o, modes=('minP', 'robust'), nom=N, adv=A, sp='SP', **kw):
    out = {}
    for m in modes:
        out[f'G_{m}_{tag}'] = dict(nom=nom, adv=adv, mode=m, o=o, kw=dict(kw), sp=sp)
        out[f'parent_{m}_{tag}'] = dict(nom=e0(nom), adv=e0(adv), mode=m, o=o, kw=dict(kw, eps0=True), sp=sp)
    return out


O = lambda **k: dict(DEF, **k)
CASES = {}
CASES.update(pair('fixed_dump', O(law='fixed', closed=False, te_ec=-0.5), modes=('minP',)))     # identity: track hyb_G G_minP / parent_minP
CASES.update(pair('fixed_closed', O(law='fixed', te_ec=-0.5), modes=('minP',)))                 # identity: review g_balance *_balanced
CASES.update(pair('cohen', O()))                                                                # primary
for _s in range(2, 9):                                                                          # optimiser scatter: the verdict
    CASES.update(pair(f'cohen_seed{_s}', O(), seed=_s))                                         # uses the best of seeds 1-8
CASES.update(pair('cohen_trapS', O(trap='s')))
CASES.update(pair('cohen_Lb2', O(Lb=2.0)))
CASES.update(pair('cohen_Lb6', O(Lb=6.0)))
CASES.update(pair('cohen_Tboth05', O(te_ec=-0.5)))                                              # track's original T factors
CASES.update(pair('cohen_T0', O(te_trap=0.0)))                                                  # no T factor at all
CASES.update(pair('cohen_T60', O(), sp='SP60'))                                                 # T box to 60 keV
CASES.update(pair('boltz2', O(law='boltz', xep=2.0)))
CASES.update(pair('boltz1', O(law='boltz', xep=1.0)))
for _s in (2, 3):
    CASES.update(pair(f'boltz2_seed{_s}', O(law='boltz', xep=2.0), seed=_s))
CASES.update(pair('cohen_r2eff', O(), nom=R2N, adv=R2A))                                        # round-2 plug efficiency 0.325
for _s in range(2, 5):
    CASES.update(pair(f'cohen_r2eff_seed{_s}', O(), nom=R2N, adv=R2A, seed=_s))           # seed scatter on the r2eff size gap
CASES.update(pair('cohen_r2box', O(), modes=('robust',), nom=R2N, adv=R2A, amax=.5, Pmax=1500.))
CASES.update(pair('cohen_a05', O(), amax=.5))                                                   # MINIMARS radius cap, lab efficiencies
CASES.update(pair('cohen_1GW', O(), modes=('robust',), Pmax=1000.))
CASES.update(pair('cohen_M159', O(), nom=dict(N, M_n=1.59), adv=dict(A, M_n=1.4)))
CASES['G_minP_cohen_adv_eps0'] = dict(nom=N, adv=e0(A), mode='minP', o=O(), kw={}, sp='SP')
CASES['G_minP_cohen_adv_fphys10'] = dict(nom=N, adv=dict(A, f_phys=10.), mode='minP', o=O(), kw={}, sp='SP')
CASES['parent_minP_cohen_adv_fphys10'] = dict(nom=e0(N), adv=e0(A, f_phys=10.), mode='minP', o=O(), kw=dict(eps0=True), sp='SP')


def run(k):
    c = CASES[k]
    kw = dict(c['kw'])
    seed = kw.pop('seed', 1)
    sp = SP60 if c['sp'] == 'SP60' else SP
    t = time.time()
    r = C.search(make(c['nom'], c['adv'], c['mode'], c['o'], **kw), sp, seed=seed)
    r['spearman'] = C.spearman(sp, r.pop('U'), r.pop('O'))
    r.pop('best_u')
    out = dict(nominal=c['nom'], adverse=c['adv'], mode=c['mode'], options=c['o'], kw=c['kw'], space=c['sp'], **r)
    os.makedirs(PARTS, exist_ok=True)
    C.dump(os.path.join('hyb_G_phic_parts', k + '.json'), out)
    b = r['best_aux']
    print(f"{k:34s} Qn {b['Qn']:.2f} ({b['netn']:+.0f}) Qa {b['Qa']:.2f} ({b['neta']:+.0f}) Pf {b['Pf']:.0f} Lt {b['Lt']:.0f} "
          f"Sn {b['Sn']:.0f} Sa {b['Sa']:.0f} X {b['Xn']:.2f}/{b['Xa']:.2f} Pec {b['Pec']:.0f} to_end {b['to_end']:.0f} "
          f"T {r['best_x']['T']:.1f} a {r['best_x']['a']:.2f} eps {r['best_x']['eps']:.2f} {time.time() - t:.0f}s", flush=True)
    return k


def merge():
    res = dict(doc=__doc__, cases={})
    for k in CASES:
        p = os.path.join(PARTS, k + '.json')
        if os.path.exists(p):
            res['cases'][k] = json.load(open(p))
    C.dump('hyb_G_phic.json', res)
    print('merged', len(res['cases']), 'of', len(CASES))


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['merge']:
        merge()
    elif args == ['all'] or args[:1] == ['missing']:
        todo = [k for k in CASES if not os.path.exists(os.path.join(PARTS, k + '.json'))]
        print(len(todo), 'cases to run', flush=True)
        from multiprocessing import Pool
        with Pool(int(os.environ.get('NPROC', '4'))) as pool:
            for _ in pool.imap_unordered(run, todo):
                pass
        merge()
    elif args == ['list']:
        print('\n'.join(CASES))
    else:
        for k in args:
            run(k)
