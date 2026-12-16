"""Shared search driver: Latin hypercube + batched (1+lambda) local search + Powell polish, Spearman sensitivity.
All objective functions are vectorised: f(X_unit[N,d]) -> (objective[N], aux dict of arrays[N]).
Infeasible points return -inf. Objective = Q_eng (maximised)."""
import json
import os
import numpy as np
np.seterr(divide='ignore', over='ignore', invalid='ignore')   # both branches of np.where are evaluated
from scipy.stats import qmc, spearmanr
from scipy.optimize import minimize

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.abspath(os.path.join(HERE, '..', 'results'))
os.makedirs(RES, exist_ok=True)


class Space:
    """Named box; 'log' variables are sampled uniformly in log."""
    def __init__(self, spec):
        self.names = [s[0] for s in spec]
        self.lo = np.array([s[1] for s in spec], float)
        self.hi = np.array([s[2] for s in spec], float)
        self.log = np.array([len(s) > 3 and s[3] == 'log' for s in spec])
        self.d = len(spec)

    def x(self, U):
        U = np.clip(np.atleast_2d(U), 0, 1)
        lo = np.where(self.log, np.log(self.lo), self.lo)
        hi = np.where(self.log, np.log(self.hi), self.hi)
        v = lo + U * (hi - lo)
        return np.where(self.log, np.exp(v), v)

    def u(self, X):
        X = np.atleast_2d(X)
        lo = np.where(self.log, np.log(self.lo), self.lo)
        hi = np.where(self.log, np.log(self.hi), self.hi)
        v = np.where(self.log, np.log(X), X)
        return (v - lo) / (hi - lo)

    def dict(self, X):
        X = np.atleast_2d(X)
        return {n: X[:, i] for i, n in enumerate(self.names)}


def search(f, space, n_lhs=4000, top=16, gens=40, lam=64, sigma0=0.08, seed=1, polish=True, batch=None):
    """f takes dict of arrays (physical units) -> (obj[N], aux). Returns dict with best, history arrays."""
    rng = np.random.default_rng(seed)
    U0 = qmc.LatinHypercube(d=space.d, seed=seed).random(n_lhs)

    def ev(U):
        if batch is None or len(U) <= batch:
            o, aux = f(space.dict(space.x(U)))
            return np.where(np.isfinite(o), o, -np.inf), aux
        outs, auxs = [], []
        for i in range(0, len(U), batch):
            o, a = f(space.dict(space.x(U[i:i + batch])))
            outs.append(o)
            auxs.append(a)
        o = np.concatenate(outs)
        aux = {k: np.concatenate([a[k] for a in auxs]) for k in auxs[0]}
        return np.where(np.isfinite(o), o, -np.inf), aux

    o0, _ = ev(U0)
    allU, allO = [U0], [o0]
    n_feas_lhs = int(np.isfinite(o0).sum())
    order = np.argsort(-o0)[:top]
    P, Po = U0[order].copy(), o0[order].copy()
    sig = np.full(top, sigma0)
    for g in range(gens):
        C = P[:, None, :] + sig[:, None, None] * rng.standard_normal((top, lam, space.d))
        C = np.clip(C, 0, 1).reshape(-1, space.d)
        oc, _ = ev(C)
        allU.append(C)
        allO.append(oc)
        oc = oc.reshape(top, lam)
        j = np.argmax(oc, axis=1)
        best = oc[np.arange(top), j]
        imp = best > Po
        P[imp] = C.reshape(top, lam, space.d)[imp, j[imp]]
        Po[imp] = best[imp]
        sig = np.where(imp, sig * 1.2, sig * 0.7)
        sig = np.clip(sig, 1e-4, 0.3)
    k = int(np.argmax(Po))
    ub, ob = P[k].copy(), Po[k]
    if polish and np.isfinite(ob):
        def neg(u):
            o, _ = ev(np.clip(u, 0, 1)[None, :])
            return -o[0] if np.isfinite(o[0]) else 1e9
        r = minimize(neg, ub, method='Powell', bounds=[(0, 1)] * space.d,
                     options=dict(xtol=1e-4, ftol=1e-7, maxfev=3000))
        if -r.fun > ob:
            ub, ob = np.clip(r.x, 0, 1), -r.fun
    U = np.vstack(allU)
    O = np.concatenate(allO)
    _, auxb = ev(ub[None, :])
    xb = space.x(ub)[0]
    return dict(best_u=ub, best_x=dict(zip(space.names, map(float, xb))), best_obj=float(ob),
                best_aux={k: float(np.asarray(v)[0]) for k, v in auxb.items()},
                n_eval=int(len(O)), n_lhs=n_lhs, n_feasible_lhs=n_feas_lhs, n_feasible=int(np.isfinite(O).sum()),
                U=U, O=O)


def spearman(space, U, O, top_frac=None):
    """Spearman rank correlation of each scanned input with Q_eng over feasible points."""
    m = np.isfinite(O)
    out = {}
    for i, n in enumerate(space.names):
        if m.sum() > 10 and np.ptp(U[m, i]) > 0:
            out[n] = float(spearmanr(U[m, i], O[m]).statistic)
        else:
            out[n] = float('nan')
    return out


def dump(name, obj):
    def conv(o):
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (np.bool_,)):
            return bool(o)
        raise TypeError(type(o))
    with open(os.path.join(RES, name), 'w') as fh:
        json.dump(obj, fh, indent=1, default=conv)


def scratch():
    d = os.path.join(os.environ.get('TMPDIR', os.path.join(HERE, '..', '.scratch')), 'a8917-r3-hybrids')
    os.makedirs(d, exist_ok=True)
    return d
