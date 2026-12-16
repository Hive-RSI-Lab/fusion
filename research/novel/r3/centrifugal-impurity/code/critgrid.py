#!/usr/bin/env python3
"""Critical impurity concentration c_crit (best Q_p falls to 4) in small jobs that fit a 5-minute slot.
    python3 critgrid.py list            -> job names
    python3 critgrid.py run NAME ...    -> appends one JSON line per job to results/critgrid.jsonl
    python3 critgrid.py collect         -> results/critical.json (last line per job wins)
Method per job (species sp on top of a base mix, voltage V):
  1. bisection in log c at the FIXED geometry (s, w, R_m) of the base-mix optimum (optimum.json): c_fixed.
     Re-optimising the geometry can only raise Q_p, so c_fixed is a lower bound on c_crit.
  2. local Nelder-Mead re-optimisation (from that optimum, 20 evaluations) at c_fixed and at 3 c_fixed:
     Q_p_reopt(c). c_crit is the log-linear interpolation of Q_p_reopt to 4 (clipped to [c_fixed, 3 c_fixed];
     if Q_p_reopt(3 c_fixed) >= 4 the job reports c_crit > 3 c_fixed as a lower bound).
The full multi-start version of this (optimise.py critical) needs ~10 h of one slot; this one ~3 min per job."""
import os, sys, json, math, time
import optimise as O

HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(os.path.dirname(HERE), 'results')
JL = os.path.join(OUTD, 'critgrid.jsonl')
QMIN = 4.0
TMX = {'C': 0.004, 'N': 0.004, 'O': 0.004}
BASES = {'floor': {}, 'tmx': TMX}
JOBS = {}
for sp in ('CNO', 'O', 'C', 'Ar', 'Fe', 'W', 'B', 'Al'):
    JOBS[f'floor|3|{sp}'] = ('floor', 3e6, sp)
for sp in ('W', 'Fe', 'Ar'):
    JOBS[f'tmx|3|{sp}'] = ('tmx', 3e6, sp)
for sp in ('CNO', 'W', 'Fe', 'Ar'):
    JOBS[f'floor|5|{sp}'] = ('floor', 5e6, sp)
for sp in ('W', 'Fe'):
    JOBS[f'tmx|5|{sp}'] = ('tmx', 5e6, sp)


def add(sp, c):
    return {'C': c, 'N': c, 'O': c} if sp == 'CNO' else {sp: c}


def mixd(base, sp, c):
    d = dict(BASES[base])
    for k, v in add(sp, c).items():
        d[k] = d.get(k, 0.0) + v
    return d


def opt_point(base, V):
    o = json.load(open(os.path.join(OUTD, 'optimum.json')))[base]['%.1f' % (V / 1e6)]
    return o


def q_fixed(V, o, imp):
    r, L = O.point(V, o['dens_scale'], o['width'], o['Rm'], dict(imp=imp, pickup=True))
    return (L['Q_p'] if L else 0.0), r


def q_local(V, o, imp, n=20):
    memo = {}

    def f(x):
        s, w, Rm = math.exp(x[0]), math.exp(x[1]), x[2]
        for v, (a, b) in ((s, O.LIM['s']), (w, O.LIM['w']), (Rm, O.LIM['Rm'])):
            if v < a or v > b:
                return 5.0
        r, L = O.point(V, s, w, Rm, dict(imp=imp, pickup=True))
        if L is None:
            return 2.0
        memo[tuple(x)] = (r, L)
        return -L['Q_p']
    x0 = [math.log(o['dens_scale']), math.log(o['width']), o['Rm']]
    x, v = O.nm(f, x0, (0.25, 0.1, -0.5), n=n)
    if tuple(x) not in memo:
        return 0.0, None
    r, L = memo[tuple(x)]
    return L['Q_p'], dict(dens_scale=r['dens_scale'], width=r['width'], Rm=r['Rm'], zeff=float(r['zeff']), Te_keV=r['Te_keV'],
                          Ti_keV=r['Ti_keV'], c_He=float(r['c_He']))


def job(name):
    base, V, sp = JOBS[name]
    t = time.time()
    o = opt_point(base, V)
    q0, _ = q_fixed(V, o, dict(BASES[base]))
    out = dict(job=name, base=base, V=V, species=sp, Q_min=QMIN, Q_p_base_fixed=q0, Q_p_base_opt=o['Q_p'])
    if q0 < QMIN:
        out.update(c_crit=0.0, note='base mix already below Q_min')
        return out
    lo, hi = 1e-7, 0.1
    grid = []
    for _ in range(14):
        m = math.sqrt(lo * hi)
        v, r = q_fixed(V, o, mixd(base, sp, m))
        grid.append((m, v))
        if v >= QMIN:
            lo = m
        else:
            hi = m
        if hi / lo < 1.15:
            break
    cf = lo
    qa, ra = q_local(V, o, mixd(base, sp, cf))
    qb, rb = q_local(V, o, mixd(base, sp, 3 * cf))
    if qb >= QMIN:
        cc, bound = 3 * cf, 'lower'
    elif qa <= QMIN or qa <= qb:
        cc, bound = cf, 'fixed-geometry'
    else:
        cc = cf * 3 ** ((qa - QMIN) / (qa - qb))
        bound = 'interpolated'
    out.update(c_fixed=cf, c_fixed_hi=hi, fixed_grid=grid, Q_p_reopt_at_c_fixed=qa, Q_p_reopt_at_3c_fixed=qb, reopt_at_c_fixed=ra,
               reopt_at_3c_fixed=rb, c_crit=cc, c_crit_kind=bound, seconds=round(time.time() - t))
    return out


def main():
    what = sys.argv[1]
    if what == 'list':
        print(' '.join(JOBS))
    elif what == 'run':
        from multiprocessing import Pool
        names = sys.argv[2:]
        with Pool(min(4, len(names))) as p:
            for d in p.imap_unordered(job, names):
                print(json.dumps(d), flush=True)
                with open(JL, 'a') as fh:
                    fh.write(json.dumps(d) + '\n')
    elif what == 'collect':
        last = {}
        for ln in open(JL):
            d = json.loads(ln)
            last[d['job']] = d
        out = [last[k] for k in JOBS if k in last]
        json.dump(dict(missing=[k for k in JOBS if k not in last], jobs=out), open(os.path.join(OUTD, 'critical.json'), 'w'), indent=1)
        for d in out:
            print(d['job'], '%.3g' % d['c_crit'], d.get('c_crit_kind'), d.get('Q_p_reopt_at_c_fixed'), d.get('Q_p_reopt_at_3c_fixed'))


if __name__ == '__main__':
    main()
