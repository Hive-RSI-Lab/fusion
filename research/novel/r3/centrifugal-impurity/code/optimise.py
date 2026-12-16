#!/usr/bin/env python3
"""Best Q_p over (s, w, R_m, B_max <= 25 T) by Nelder-Mead from several starts, and the critical impurity
concentration at which that best value falls to 4. -> results/optimum.json, results/critical.json
Q_p = P_fus/(P_drive + P_aux), nominal ledger, exhaust at the radius where the collectors see 10 MW/m^2.
Every optimum is an upper bound on what a plant of that voltage can do: fusion power is not asked for here."""
import os, sys, json, math, time
from multiprocessing import Pool
import mixpoint as MP, ledger as LG

BMAX = 25.0
LIM = dict(s=(0.02, 2.0), w=(0.05, 1.2), Rm=(4.0, 12.0))     # s >= 0.02 : n_e >= ~1e18 m^-3


def point(V, s, w, Rm, kw):
    Bm = BMAX / Rm
    r = MP.solve(V, Bm, BMAX, s * 0.6 * (Bm / 3) ** 2, w, **kw)
    if not r.get('_ok') or r['Te_keV'] < 3:
        return None, None
    r.update(V=V, Bmax=BMAX, Rm=Rm, Bmid=Bm, width=w, gap=1.5, length=20.0, P_aux=0.0, R_mid=1.5 + w / 2, dens_scale=s,
             n20=s * 0.6 * (Bm / 3) ** 2, aux_level=0.0)
    if not LG.is_valid(r):
        return r, None
    return r, LG.ledger(r, 0.6, 'qlim', 'nom')


def nm(f, x0, step, n=70, ftol=3e-3):
    d = len(x0)
    P = [list(x0)] + [[x0[j] + (step[j] if j == i else 0) for j in range(d)] for i in range(d)]
    F = [f(p) for p in P]
    k = d + 1
    while k < n:
        o = sorted(range(d + 1), key=lambda i: F[i]); P = [P[i] for i in o]; F = [F[i] for i in o]
        if abs(F[-1] - F[0]) < ftol and k > 15:
            break
        c = [sum(p[j] for p in P[:-1]) / d for j in range(d)]
        mv = lambda t: [c[j] + t * (c[j] - P[-1][j]) for j in range(d)]
        x = mv(1); fx = f(x); k += 1
        if fx < F[0]:
            y = mv(2); fy = f(y); k += 1
            P[-1], F[-1] = (y, fy) if fy < fx else (x, fx)
        elif fx < F[-2]:
            P[-1], F[-1] = x, fx
        else:
            y = mv(-0.5); fy = f(y); k += 1
            if fy < F[-1]:
                P[-1], F[-1] = y, fy
            else:
                P = [P[0]] + [[(a + b) / 2 for a, b in zip(p, P[0])] for p in P[1:]]
                F = [F[0]] + [f(p) for p in P[1:]]; k += d
    i = min(range(d + 1), key=lambda i: F[i])
    return P[i], F[i]


def best_qp(V, kw, starts=None):
    sc = V / 3e6
    starts = starts or [(0.05, 0.15 * sc, 8), (0.05, 0.22 * sc, 8), (0.25, 0.15 * sc, 8), (0.1, 0.32 * sc, 8)]
    memo = {}

    def f(x):
        s, w, Rm = math.exp(x[0]), math.exp(x[1]), x[2]
        pen = 0
        for v, (a, b) in ((s, LIM['s']), (w, LIM['w']), (Rm, LIM['Rm'])):
            if v < a or v > b:
                pen += 5 + abs(math.log(v / (a if v < a else b)) if v > 0 else 9)
        if pen:
            return pen
        r, L = point(V, s, w, Rm, kw)
        if L is None:
            return 2.0
        memo[tuple(x)] = (r, L)
        return -L['Q_p']
    bb = (1e9, None)
    for st in starts:
        x0 = [math.log(st[0]), math.log(st[1]), st[2]]
        x, v = nm(f, x0, (0.5, 0.15, -1.0))
        if v < bb[0] and tuple(x) in memo:
            bb = (v, memo[tuple(x)])
    return bb[1]


KEEP = ['V', 'Bmid', 'Rm', 'dens_scale', 'n20', 'width', 'Te_keV', 'Ti_keV', 'Mach', 'MachA', 'rho_star', 'beta_pct', 'f_fuel', 'zeff',
        'c_He', 'burnup', 'tau_i', 'S_VISC', 'chi_i', 'W_keV', 'phi_keV', 'u_ms', 'R_inner', 'R_outer', 'n_neutral', 'fuel_rate', 'volume_m3',
        'Q_cx', 'P_drive_cx', 'P_drive_visc', 'P_drive_par_code', 'Q_par_i', 'P_alpha_fus', 'rad_ratio', 'E_kin']


def opt_job(a):
    name, V, kw = a
    b = best_qp(V, kw)
    if b is None:
        return name, V, None
    r, L = b
    return name, V, dict(Q_p=L['Q_p'], Q_eng_no_house_load=L['Q_eng'], P_fus_MW_per_m=L['P_fus'] / 20e6, **{k: float(r[k]) for k in KEEP if k in r})


def crit_job(a):
    sp, V, extra, qmin, pickup = a
    """largest concentration of `sp` (with the plasma's own ash and the mix `extra`) with best Q_p >= qmin"""
    add = (lambda c: {'C': c, 'N': c, 'O': c}) if sp == 'CNO' else (lambda c: {sp: c})   # CNO: C, N, O at c each
    q = lambda c: (lambda b: (b[1]['Q_p'], b[0]) if b else (0.0, None))(best_qp(V, dict(imp=dict(extra, **add(c)), pickup=pickup),
                                                                       starts=[(0.05, 0.16 * V / 3e6, 8), (0.05, 0.24 * V / 3e6, 8)]))
    q0 = q(1e-9)
    if q0[0] < qmin:
        return dict(species=sp, V=V, pickup=pickup, Q_min=qmin, extra=extra, Q_p_without=q0[0], c_crit=0.0)
    lo, hi = 1e-6, 0.05
    for _ in range(9):
        m = math.sqrt(lo * hi)
        v, r = q(m)
        if v >= qmin:
            lo, keep = m, r
        else:
            hi = m
        if hi / lo < 1.06:
            break
    qv, r = q(lo)
    return dict(species=sp, V=V, pickup=pickup, Q_min=qmin, extra=extra, Q_p_without=q0[0], c_crit=lo, Q_p_at_c_crit=qv,
                bracket_hi=hi, below_scan_floor=bool(qv < qmin), zeff=r and float(r['zeff']), c_He=r and float(r['c_He']))


def main():
    from scan import VARIANTS
    t = time.time()
    what = sys.argv[1]
    with Pool(int(os.environ.get('SCAN_PROCS', 4))) as p:
        if what == 'optimum':
            J = [(n, V, VARIANTS[n][0]) for n in VARIANTS for V in VARIANTS[n][1]]
            J += [('tmx_noclass', 3e6, dict(imp=VARIANTS['tmx'][0]['imp'], ash_cl=False)),
                  ('tmx_half_visc', 3e6, dict(imp=VARIANTS['tmx'][0]['imp'], perp_fudge=0.5)),
                  ('floor_half_visc', 3e6, dict(perp_fudge=0.5)), ('floor_double_visc', 3e6, dict(perp_fudge=2.0))]
            out = {}
            for n, V, d in p.imap_unordered(opt_job, J):
                out.setdefault(n, {})['%.1f' % (V / 1e6)] = d
                print(n, V / 1e6, d and {k: round(d[k], 3) for k in ('Q_p', 'zeff', 'c_He', 'Ti_keV', 'Te_keV', 'dens_scale', 'width', 'Rm', 'P_fus_MW_per_m')}, round(time.time() - t), flush=True)
            json.dump({k: dict(sorted(out[k].items())) for k in VARIANTS.keys() | out.keys() if k in out}, open(os.path.join(LG.OUT, 'optimum.json'), 'w'), indent=1, sort_keys=True)
        else:
            # decisive set: each species alone on the clean plasma (+ own ash), metals on top of the TMX light floor,
            # and the C/N/O level (each) that leaves Q_p = 4
            from scan import TMX
            J = [(sp, 3e6, {}, 4.0, True) for sp in ('CNO', 'W', 'Fe', 'O', 'Ar')]
            J += [(sp, 3e6, dict(TMX), 4.0, True) for sp in ('W', 'Fe')]
            J += [(sp, 5e6, {}, 4.0, True) for sp in ('CNO', 'W')]
            J += [('W', 5e6, dict(TMX), 4.0, True)]
            if os.environ.get('CRIT_FULL'):
                J += [(sp, 3e6, {}, 4.0, True) for sp in ('C', 'Al', 'B', 'N')]
                J += [(sp, 3e6, {}, 4.0, False) for sp in ('CNO', 'W')]
            out = []
            part = os.path.join(LG.OUT, 'critical_partial.jsonl')
            open(part, 'w').close()
            for d in p.imap_unordered(crit_job, J):
                out.append(d); print(d, round(time.time() - t), flush=True)
                with open(part, 'a') as fh:
                    fh.write(json.dumps(d) + '\n')
            out.sort(key=lambda d: (not d['pickup'], d['V'], d['species']))
            json.dump(out, open(os.path.join(LG.OUT, 'critical.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
