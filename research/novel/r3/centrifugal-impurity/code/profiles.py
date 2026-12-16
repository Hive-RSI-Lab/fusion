#!/usr/bin/env python3
"""Axial and radial impurity profiles in the rotating frame -> results/profiles.json

AXIAL  field-line equilibrium  n_s = n_s0 exp(-Z_s e dphi/T_i - m_s dPhi_c/T_i),  n_e = sum Z_s n_s (Boltzmann electrons),
       dPhi_c = u^2 (1 - B_mid/B)/2 on an isorotating flux tube (R^2 ~ 1/B).  Solved for dphi at each B.
       Benchmark: Kolmes, Ochs, Fisch arXiv 2504.18634, the limits after its eqs (5), (9), (12).
RADIAL zero classical flux of impurity z against fuel i (Kolmes, Ochs, Fisch arXiv 1801.06591, plus the standard classical
       thermal force for a heavy impurity):
       d ln n_z = Z [d ln n_i + dPhi_i/T] - dPhi_z/T - (Z/2 + 1) d ln T ,   dPhi_s = -m_s u^2 dr/r
       with n_i = n_e - sum Z n_z (so a non-trace impurity flattens the fuel), n_e and T given, parabolic in x.
       Equilibration: D_z = T m_z nu_zi/(Z e B)^2 (independent of Z), inward pinch V = D_z |d ln n_z/dr|_eq.
       Time-dependent 1-D transport with a held edge concentration gives the core content after one tau_i and later.
"""
import os, json, math
import numpy as np
import mixpoint as MP
from atomic import zbar

AMU, QE, EPS0 = 1.66053907e-27, 1.602176634e-19, 8.8541878128e-12
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')


# ---------------------------------------------------------------- axial
def axial(sp, x, tau):
    """sp [(n0, A, Z)], x = m_p dPhi_c/T_i, tau = T_e/T_i -> e dphi/T_i and list n_s/n_s0"""
    ne0 = sum(n * Z for n, A, Z in sp)
    def lse(y):   # log sum n Z exp(-Z y - A x), overflow-safe
        e = [math.log(n * Z) - Z * y - A * x for n, A, Z in sp]
        m = max(e)
        return m + math.log(sum(math.exp(v - m) for v in e))
    f = lambda y: math.log(ne0) + y / tau - lse(y)
    amax = max(A for n, A, Z in sp)
    lo, hi = -amax * abs(x) - 1, amax * abs(x) + 1
    for _ in range(200):
        m = 0.5 * (lo + hi)
        lo, hi = (lo, m) if f(m) > 0 else (m, hi)
    y = 0.5 * (lo + hi)
    return y, [math.exp(-Z * y - A * x) for n, A, Z in sp]


def bench_axial():
    e = 1e-9
    x = 0.5
    slope = lambda sp, i, t=1.0: -math.log(axial(sp, x, t)[1][i]) / x
    return [dict(case='pure protons, T_e = T_i: confining potential / dPhi_c', paper=0.5, ours=slope([(1, 1, 1)], 0)),
            dict(case='trace protons in lithium-7', paper=-0.75, ours=slope([(1, 7, 3), (e, 1, 1)], 1)),
            dict(case='trace protons in boron-11 (1 - 11/6)', paper=1 - 11 / 6, ours=slope([(1, 11, 5), (e, 1, 1)], 1))]


# ---------------------------------------------------------------- radial
def dln_eq(Z, A, dlnni, dlnT, g):
    """zero-flux d ln n_z/dr ; g = m_p u^2/(T r) (so dPhi_s/T = -A g dr), fuel A = 2.5"""
    return Z * (dlnni - 2.5 * g) + A * g - (Z / 2 + 1) * dlnT


def bench_radial():
    """isothermal hydrogen plasma: n_s ~ exp(-alpha_s Phi_s/T) -> thresholds quoted in arXiv 1801.06591"""
    def alpha(aH, A, Z, AH=1.0):
        g = 1.0
        dlnH = aH * AH * g
        return (Z * (dlnH - AH * g) + A * g) / (A * g) * A   # d ln n_s / g  ( = alpha_s * A_s )

    def root(f, a, b):
        for _ in range(100):
            m = 0.5 * (a + b)
            a, b = (a, m) if f(a) * f(m) <= 0 else (m, b)
        return 0.5 * (a + b)
    # alpha_s in the paper is per unit proton potential: d ln n_s = alpha_s g
    return [dict(case='4He as peaked as protons at alpha_H', paper=-2.0, ours=root(lambda a: alpha(a, 4, 2) - a, -5, 1)),
            dict(case='4He as peaked as 11B at alpha_H', paper=-4 / 3, ours=root(lambda a: alpha(a, 4, 2) - alpha(a, 11, 5), -5, 0.5)),
            dict(case='Fig. 1 inset, alpha_H = -1.6: 11B centre/edge over 4He centre/edge (paper: "twice", read qualitatively, tol 15%)',
                 paper=2.0, ours=math.exp(alpha(-1.6, 4, 2) - alpha(-1.6, 11, 5)), tol=0.15),
            dict(case='184W (Z 74) as peaked as protons, eq. (21) lower bound -110/73', paper=-110 / 73 + 0.0, ours=root(lambda a: alpha(a, 184, 74) - a, -5, 1),
                 note='alpha_W = alpha_H')]


def grid(N=200):
    return np.linspace(-1, 1, N + 1)


def plasma(pt, fn, fT, N=200):
    """x in [-1, 1] across the annulus; n_e and T parabolic with edge/centre ratios fn, fT; u parabolic, zero at the edges,
    peak 1.5 x the mean (the code's u is the mean, V/(w B)). Volume-mean density and temperature match the 0-D point."""
    x = grid(N)
    p = 1 - x ** 2
    m = lambda f: f + (1 - f) * 2 / 3
    ne = pt['n20'] * 1e20 * (fn + (1 - fn) * p) / m(fn)
    T = pt['Ti_keV'] * (fT + (1 - fT) * p) / m(fT)
    u = 1.5 * pt['u_ms'] * p
    r = 0.5 * (pt['R_inner'] + pt['R_outer']) + x * 0.5 * pt['width']
    return x, r, ne, T, u


def equilibrium(pt, imp, fn, fT, screen=True, rot=True):
    """imp {sp: c at both edges}. Integrate inward from each edge. -> x, concentration arrays c_z = n_z/n_e"""
    x, r, ne, T, u = plasma(pt, fn, fT, 4000)
    Zs = {s: zbar(s, pt['Te_keV']) for s in imp}
    out = {s: np.zeros_like(x) for s in imp}
    n = len(x); mid = n // 2
    for idx in (range(0, mid + 1), range(n - 1, mid - 1, -1)):
        idx = list(idx)
        y = {s: math.log(imp[s] * ne[idx[0]]) for s in imp}
        for s in imp:
            out[s][idx[0]] = imp[s]
        for a, b in zip(idx[:-1], idx[1:]):
            dr = r[b] - r[a]
            g = (AMU * (0.5 * (u[a] + u[b])) ** 2 / (0.5 * (T[a] + T[b]) * 1e3 * QE) / r[a] * dr) if rot else 0.0
            dT = math.log(T[b] / T[a]) if screen else 0.0
            nz = {s: math.exp(y[s]) for s in imp}
            ni = max(ne[a] - sum(Zs[s] * nz[s] for s in imp), 1e-6 * ne[a])
            # d n_i = d n_e - sum Z n_z dy ; dy = Z dni/ni + k  -> solve for dni
            k = {s: -Zs[s] * 2.5 * g + MP.MASS[s] * g - ((Zs[s] / 2 + 1) * dT if screen else 0.0) for s in imp}
            dni = (ne[b] - ne[a] - sum(Zs[s] * nz[s] * k[s] for s in imp)) / (1 + sum(Zs[s] ** 2 * nz[s] for s in imp) / ni)
            for s in imp:
                y[s] += Zs[s] * dni / ni + k[s]
                out[s][b] = math.exp(y[s]) / ne[b]
    return x, r, ne, T, out


def D_class(ni, T, B, A, lnL=20.0):
    mu = 2.5 * A / (2.5 + A) * AMU
    return 4 * math.sqrt(2 * math.pi) / 3 * ni * QE ** 2 * lnL * math.sqrt(mu) / ((4 * math.pi * EPS0) ** 2 * np.sqrt(T * 1e3 * QE) * B ** 2) * QE ** 0 * 1.0


def evolve(pt, s, fn, fT, t_end, f_fuel, N=160, screen=True, c0=0.0, snaps=()):
    """trace impurity, edge concentration held at 1 (n_z/n_e), start from c0: volume-mean c/c_edge at the snapshot times"""
    x, r, ne, T, u = plasma(pt, fn, fT, N)
    Z, A = zbar(s, pt['Te_keV']), MP.MASS[s]
    D = D_class(f_fuel * ne, T, pt['Bmid'], A)
    dr = r[1] - r[0]
    rm = 0.5 * (r[1:] + r[:-1])
    g = AMU * (0.5 * (u[1:] + u[:-1])) ** 2 / (0.5 * (T[1:] + T[:-1]) * 1e3 * QE) / rm * dr
    S = Z * (np.diff(np.log(ne)) - 2.5 * g) + A * g - (Z / 2 + 1) * np.diff(np.log(T)) * (1 if screen else 0)
    Dm = 0.5 * (D[1:] + D[:-1]) / dr
    # Scharfetter-Gummel flux: G = -Dm [B(-S) n_{j+1}... ] exact for the equilibrium
    Be = lambda z: np.where(np.abs(z) < 1e-9, 1 - z / 2, z / np.expm1(np.where(np.abs(z) < 1e-9, 1.0, z)))
    up, dn = Dm * Be(-S), Dm * Be(S)          # G_{j+1/2} = up n_j - dn n_{j+1}, zero when n_{j+1}/n_j = e^S
    n = len(x)
    M = np.zeros((n, n))
    for j in range(1, n - 1):
        M[j, j - 1] += up[j - 1] * rm[j - 1]; M[j, j] -= dn[j - 1] * rm[j - 1]
        M[j, j] -= up[j] * rm[j]; M[j, j + 1] += dn[j] * rm[j]
        M[j] /= r[j] * dr
    n_z = c0 * ne; n_z[0], n_z[-1] = ne[0], ne[-1]
    res, t, dt = [], 0.0, None
    mean = lambda q: float((q * r).sum() / (ne * r).sum())
    ts = list(snaps) + [t_end]
    prev = 0.0
    for tt in ts:
        st = 120
        I = np.linalg.inv(np.eye(n) - (tt - prev) / st * M)
        for _ in range(st):
            n_z = I @ n_z
        prev = tt
        res.append(mean(n_z))
    return res, float(np.mean(D))


def main():
    res = dict(benchmark_axial=bench_axial(), benchmark_radial=bench_radial())
    for b in res['benchmark_axial'] + res['benchmark_radial']:
        print(b)
        assert abs(b['ours'] - b['paper']) < b.get('tol', 1e-3) * max(1, abs(b['paper']))
    opt = json.load(open(os.path.join(OUT, 'optimum.json')))
    for V in ('3.0', '5.0'):
        pt = opt['tmx'][V]
        Te, Ti = pt['Te_keV'], pt['Ti_keV']
        # axial
        tr = {s: c for s, c in (('C', .004), ('N', .004), ('O', .004), ('He', pt['c_He']), ('Ar', 1e-9), ('Fe', 1e-9), ('W', 1e-9), ('B', 1e-9), ('Al', 1e-9))}
        sp = [(pt['f_fuel'], 2.5, 1.0)] + [(c, MP.MASS[s], zbar(s, Te)) for s, c in tr.items()]
        ax = []
        for b in (1.0, 1.05, 1.2, 1.5, 2.0, 4.0, pt['Rm']):
            xx = 0.5 * AMU * pt['u_ms'] ** 2 * (1 - 1 / b) / (Ti * 1e3 * QE)
            y, nn = axial(sp, xx, Te / Ti)
            ax.append(dict(B_over_Bmid=b, e_dphi_over_Ti=y, **{('fuel' if i == 0 else list(tr)[i - 1]): nn[i] for i in range(len(sp))}))
        rad = []
        for fn, fT in ((0.1, 0.1), (0.3, 0.1), (0.3, 0.3), (0.5, 0.2)):
            for s in ('He', 'C', 'O', 'Ar', 'Fe', 'W'):
                row = dict(sp=s, edge_n=fn, edge_T=fT, Z=zbar(s, Te))
                for lab, kw in (('screened', {}), ('unscreened', dict(screen=False)), ('screened_no_rotation', dict(rot=False))):
                    for ce in (1e-9, 1e-4, 1e-3):
                        x, r, ne, T, c = equilibrium(pt, {s: ce}, fn, fT, **kw)
                        cm = float((c[s] * ne * r).sum() / (ne * r).sum())
                        row[f'{lab}_mean_over_edge_at_{ce:g}'] = cm / ce
                        if ce == 1e-9:
                            row[f'{lab}_centre_over_edge_trace'] = float(c[s][len(x) // 2] / ce)
                tau = pt['tau_i']
                (a, b, c10, inf), D = evolve(pt, s, fn, fT, 1000 * tau, pt['f_fuel'], snaps=(0.1 * tau, tau, 10 * tau))
                row.update(D_m2_s=D, mean_over_edge_after_0p1_tau=a, after_1_tau=b, after_10_tau=c10, after_1000_tau=inf, tau_i_s=tau)
                rad.append(row)
        res['V%s' % V] = dict(point=pt, axial=ax, radial=rad)
        print('V', V, 'D', rad[0]['D_m2_s'], 'tau_i', pt['tau_i'])
        for a in ax:
            print({k: '%.2e' % v for k, v in a.items()})
        for q in rad:
            print(q['sp'], q['edge_n'], q['edge_T'], *('%s=%.3g' % (k[:34], v) for k, v in q.items() if k not in ('sp', 'edge_n', 'edge_T', 'Z')))
    json.dump(res, open(os.path.join(OUT, 'profiles.json'), 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
