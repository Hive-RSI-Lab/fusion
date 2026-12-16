"""Reviewer's check of what G's advantage over its parent rests on.

The track's tandem model fixes the central-cell temperature T and confining potential (phi_c = 4.4 T) and sends any
alpha heat the central cell does not need (surplus S = (1-fp) P_alpha - eps-share sent to the plugs - P_trap - P_ax - P_brem)
to the end loss, where 60 % is recovered by the direct converter. Channelled power is taken out of that surplus first.
At S <= 0 every MW sent to the plugs must be replaced by central-cell heating at the same wall-plug efficiency, so channelling
cannot help. This script reruns the track's own search (track code imported, unchanged) for hybrid and parent:
  base        : the track's case, as published (sanity: must reproduce results/hyb_G.json)
  balanced    : extra constraint S_nominal <= 0 (central cell at or below marginal ignition at the design point, as MINIMARS is)
  T0          : plug cost without the new (T/30)^-0.5 factor (round-2 scaling)
Usage: .envs/sys/bin/python research/novel/r3/hybrids/review/g_balance.py [case ...]   -> review/results/g_balance.json
"""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'src'))
import hyb_g_tandem as G          # noqa: E402
import common as C                # noqa: E402


def make(nom, adv, mode, Pmax=5000., eps0=False, balanced=False, T_exp=None, rt=0.30, amax=9.):
    def phys(x, sc):
        p = G.phys(x, sc)
        if T_exp is not None:                                   # replace (T/30)^-0.5 by (T/30)^T_exp
            k = (np.asarray(x['T'], float) / 30.) ** (T_exp + 0.5)
            p = dict(p, Ptrap=p['Ptrap'] * k, Pec=p['Pec'] * k)
        return p

    def f(x):
        if eps0:
            x = dict(x, eps=0 * x['eps'])
        pn, pa = phys(x, nom), phys(x, adv)
        bn, held, e = G.plant(x, pn, nom)
        ba, _, ea = G.plant(x, pa, adv, held)
        fp = pn['fp']
        eps = np.minimum(x['eps'], np.minimum(nom['eps'], 1 - fp))
        to_end = np.minimum(eps * pn['Pa'], pn['Pec'])
        S = (1 - fp) * pn['Pa'] - to_end - (pn['Ptrap'] + pn['Pax'] + pn['Pbr'])
        ok = (pn['beta_p'] <= .5) & (e['nw'] <= 3.0) & (pn['Pf'] <= Pmax) & (x['Bch'] / x['Bc'] >= 3) & (pn['r_t'] <= rt) & (x['a'] <= amax)
        if balanced:
            ok &= S <= 0
        q = np.minimum(bn['Q_eng'] / 3, ba['Q_eng'])
        o = q if mode == 'robust' else np.where(q >= 1, 1 + 1000. / pn['Pf'], q)
        return np.where(ok, o, -np.inf), dict(Qn=bn['Q_eng'], netn=bn['P_net'], Qa=ba['Q_eng'], neta=ba['P_net'], Pf=pn['Pf'], Lt=pn['Lt'],
                                             S=S, Pec=pn['Pec'], to_end=to_end, T=np.asarray(x['T'], float) + 0 * S)
    return f


e0 = lambda d: dict(d, eps=0)
N, A = G.NOM, G.ADV
CASES = dict(
    G_minP_base=(N, A, 'minP', {}), parent_minP_base=(e0(N), e0(A), 'minP', dict(eps0=True)),
    G_minP_balanced=(N, A, 'minP', dict(balanced=True)), parent_minP_balanced=(e0(N), e0(A), 'minP', dict(eps0=True, balanced=True)),
    G_robust_balanced=(N, A, 'robust', dict(balanced=True)), parent_robust_balanced=(e0(N), e0(A), 'robust', dict(eps0=True, balanced=True)),
    G_minP_T0=(N, A, 'minP', dict(T_exp=0.0)), parent_minP_T0=(e0(N), e0(A), 'minP', dict(eps0=True, T_exp=0.0)),
    G_robust_T0=(N, A, 'robust', dict(T_exp=0.0)), parent_robust_T0=(e0(N), e0(A), 'robust', dict(eps0=True, T_exp=0.0)),
)

if __name__ == '__main__':
    names = sys.argv[1:] or list(CASES)
    path = os.path.join(HERE, 'results', 'g_balance.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out = json.load(open(path)) if os.path.exists(path) else {}
    for k in names:
        n, a, mode, kw = CASES[k]
        t = time.time()
        r = C.search(make(n, a, mode, **kw), G.SP)
        b = {q: float(np.asarray(v).ravel()[0]) for q, v in r['best_aux'].items()}
        out[k] = dict(mode=mode, kw=kw, best_x={q: float(v) for q, v in r['best_x'].items()}, best=b, n_eval=r['n_eval'])
        print(f"{k:24s} Qn {b['Qn']:.2f} ({b['netn']:+.0f}) Qa {b['Qa']:.2f} ({b['neta']:+.0f}) Pf {b['Pf']:.0f} Lt {b['Lt']:.0f} "
              f"S {b['S']:.0f} to_end {b['to_end']:.1f} Pec {b['Pec']:.1f} T {b['T']:.1f} eps {r['best_x']['eps']:.2f}  {time.time()-t:.0f}s", flush=True)
        json.dump(out, open(path, 'w'), indent=1)
