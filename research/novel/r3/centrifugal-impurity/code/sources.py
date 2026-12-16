#!/usr/bin/env python3
"""Impurity sources and the steady core content they give -> results/sources.json

For each wall material and each source channel:
  S_z  [atoms/s per 20 m column] = Gamma_proj * Y(proj -> target, E) * f_reach
  c_z  = N_z / N_e = S_z * tau_z / N_e ,  tau_z = steady content per unit source from a radial solve
Channels (all numbers per the 20 m MCTrans column of the operating point):
  cx_wall   fast charge-exchange neutrals on the outer wall.  Gamma_cx = P_drive_cx / (m_i u^2) (every CX event takes
            m_i u^2 of drive [MCTrans]); energy = f_E * m_i u^2 / 2 + 3/2 T_edge.  Deposited near the outer edge with an
            exponential ionisation depth lambda.
  cx_inner  the same on the inner electrode / central conductor (share f_in of the CX flux), deposited at the inner edge.
  end       end-loss fuel ions on the end collectors (DEC lowers the impact energy E_end).  The sputtered atoms reach the
            central cell only as neutrals through the mirror throat (ions born in the expander cannot climb the centrifugal
            hill at the throat: profiles.json axial).  f_reach = throat solid angle A_throat / (2 pi d^2).
            Deposited across the column (ionised inside the plasma), shape ~ n_e.
  insulator end-insulator (hBN or Al2O3) hit by a share f_ins of the end-loss flux; same f_reach and deposition.
Radial transport (trace impurity, steady state): classical drift-diffusion of profiles.py (pinch from the fuel density,
temperature and rotation gradients; D classical, Z-independent) plus an anomalous diffusion D_an without pinch;
both walls are perfect sinks (n_z = 0).  Parallel loss of impurities is left out: the throat holds them back by
exp(-A/2.5...) factors below 1e-8 (profiles.json axial), so it is not a sink.
"""
import os, json, math, itertools
import numpy as np
import sputter as SP
import mixpoint as MP
from atomic import zbar
from profiles import plasma, dln_eq, D_class, AMU, QE

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')
M_I = 2.5 * AMU
LENGTH = 20.0
T_CAP = 1e9          # [s] tau_z above this is reported as unbounded
T_OP = 86400.0       # [A] run time over which an unbounded impurity piles up (1 day; 1 h also reported)

# [A] assumptions with the ranges scanned (low, central, high impurity content)
KNOBS = {
    'shape':  [(0.3, 0.1), (0.3, 0.3), (0.1, 0.1)],   # (edge/centre n_e, edge/centre T): eta_i = 1.9 (T screening), 1, 1
    'D_an':   [1.0, 0.0, 0.0],                         # anomalous D (no pinch) in units of the classical D
    'lam':    [0.005, 0.02, 0.05],                     # ionisation depth of sputtered wall atoms [m]
    'f_E':    [1.0, 0.5, 0.2],                         # CX neutral energy / (m u^2 / 2): high energy sputters less
    'f_in':   [0.05, 0.1, 0.3],                        # share of CX neutrals that hit the inner electrode
    'n0_mult': [1.0, 1.0, 10.0],                       # neutral density / MCTrans value (CMFX-like gas: up to 100 scanned)
    'E_end':  [2e3, 20e3, 160e3],                      # end-loss ion impact energy on the collectors [eV]
    'd_end':  [10.0, 5.0, 3.0],                        # end collector to throat distance [m] (sets f_reach)
    'f_ins':  [1e-3, 1e-2, 3e-2],                      # share of end-loss flux that lands on the end insulator
}
CASES = ['low', 'central', 'high']
WALLS = {   # name: (outer wall, inner electrode, end collector, insulator)
    'W': ('W', 'W', 'W', 'hBN'),
    'steel': ('Fe', 'Fe', 'Fe', 'Al2O3'),
    'graphite': ('C', 'W', 'C', 'hBN'),
}
LIGHT = {   # measured light-impurity floors (n_z/n_e each)
    'low': {'C': 0.001, 'N': 0.001, 'O': 0.001},       # four times below the TMX bound
    'central': {'C': 0.004, 'N': 0.004, 'O': 0.004},   # TMX central cell bound (Strand 1982) [M]
    'high': {'C': 0.0083, 'N': 0.0083, 'O': 0.0083, 'Fe': 0.0005},   # Z_eff 2.4 as reported for PSP-2 [M]
}


def steady(pt, sp, shape, D_an_rel, src, lam=0.02, N=400, screen=True):
    """content per unit source: tau_z = N_z / S [s] and the content profile; src 'outer' | 'inner' | 'vol'"""
    fn, fT = shape
    x, r, ne, T, u = plasma(pt, fn, fT, N)
    Z, A = zbar(sp, pt['Te_keV']), MP.MASS[sp]
    Dc = D_class(pt['f_fuel'] * ne, T, pt['Bmid'], A)
    dr = r[1] - r[0]
    rm = 0.5 * (r[1:] + r[:-1])
    g = AMU * (0.5 * (u[1:] + u[:-1])) ** 2 / (0.5 * (T[1:] + T[:-1]) * 1e3 * QE) / rm * dr
    S = Z * (np.diff(np.log(ne)) - 2.5 * g) + A * g - (Z / 2 + 1) * np.diff(np.log(T)) * (1 if screen else 0)
    Dcm = 0.5 * (Dc[1:] + Dc[:-1])
    Dtot = Dcm * (1 + D_an_rel)
    Se = S / (1 + D_an_rel)                      # pinch acts only through the classical part
    Dm = Dtot / dr
    Be = lambda z: np.where(np.abs(z) < 1e-9, 1 - z / 2, z / np.expm1(np.where(np.abs(z) < 1e-9, 1.0, z)))
    up, dn = Dm * Be(-Se), Dm * Be(Se)
    n = len(x)
    M = np.zeros((n, n))
    for j in range(1, n - 1):
        M[j, j - 1] += up[j - 1] * rm[j - 1]; M[j, j] -= dn[j - 1] * rm[j - 1]
        M[j, j] -= up[j] * rm[j]; M[j, j + 1] += dn[j] * rm[j]
        M[j] /= r[j] * dr
    M[0, 0] = M[-1, -1] = 1.0
    if src == 'vol':
        s = ne.copy()
    else:
        d = (r[-1] - r) if src == 'outer' else (r - r[0])
        s = np.exp(-d / lam)
    s[0] = s[-1] = 0.0
    vol = 2 * math.pi * r * dr * LENGTH
    s = s / (s * vol).sum()                      # 1 atom/s in the column
    nz = np.linalg.solve(M, -s)
    nz[0] = nz[-1] = 0.0
    Nz = float((nz * vol).sum())
    Ne = float((ne * vol).sum())
    # check: flux out through both walls equals the source
    G0 = -(up[0] * nz[0] - dn[0] * nz[1]) * rm[0] * 2 * math.pi * LENGTH
    G1 = (up[-1] * nz[-2] - dn[-1] * nz[-1]) * rm[-1] * 2 * math.pi * LENGTH
    ok = abs(G0 + G1 - 1) < 0.01 and Nz > 0 and Nz < T_CAP
    # a well deeper than ~exp(30) is beyond double precision here and beyond any run time: content then grows as S t
    return dict(tau_z=Nz if ok else float('inf'), N_e=Ne, D_class=float(Dcm.mean()), Z=Z, balance=float(G0 + G1), solved=ok,
                peak_over_mean=float(nz.max() / (Nz / (vol[1:-1].sum()))), x_peak=float(x[int(np.argmax(nz))]))


def bench_diffusion():
    """analytic check of the solver alone: flat profiles, no pinch, source ~ 1 -> tau = w^2 / (12 D)"""
    pt = dict(n20=0.1, Ti_keV=10.0, u_ms=0.0, R_inner=100.0, R_outer=100.3, width=0.3, Te_keV=10.0, f_fuel=1.0, Bmid=2.0)
    r = steady(pt, 'C', (1.0, 1.0), 0.0, 'vol', N=400, screen=False)
    return dict(case='flat slab, uniform source', analytic=0.3 ** 2 / (12 * r['D_class']), ours=r['tau_z'], balance=r['balance'])


def channel_sources(pt, k, wall):
    """atoms/s per column for each (channel, species), knobs index k"""
    outer, inner, endm, ins = WALLS[wall]
    u = pt['u_ms']
    Tedge_eV = KNOBS['shape'][k][1] * pt['Ti_keV'] * 1e3
    E_cx = KNOBS['f_E'][k] * 0.5 * M_I * u ** 2 / QE + 1.5 * Tedge_eV
    G_cx = KNOBS['n0_mult'][k] * pt['P_drive_cx'] / (M_I * u ** 2)
    A_throat = 2 * math.pi * (pt['R_inner'] + pt['R_outer']) / 2 * pt['width'] / pt['Rm']
    f_reach = min(1.0, A_throat / (2 * math.pi * KNOBS['d_end'][k] ** 2))
    G_end = pt['fuel_rate']
    E_end = KNOBS['E_end'][k]
    out = []
    def add(ch, tgt, G, E, dep, extra=1.0):
        Y = SP.yield_any('DT', tgt, E)
        for el, nst in SP.constituents(tgt).items():
            frac = nst / sum(SP.constituents(tgt).values())
            out.append(dict(channel=ch, target=tgt, species=el, flux=G, E_eV=E, Y=Y * frac, f_reach=extra,
                            S=G * Y * frac * extra, dep=dep))
    add('cx_wall', outer, G_cx * (1 - KNOBS['f_in'][k]), E_cx, 'outer')
    add('cx_inner', inner, G_cx * KNOBS['f_in'][k], E_cx, 'inner')
    add('end', endm, G_end, E_end, 'vol', f_reach)
    add('insulator', ins, G_end * KNOBS['f_ins'][k], E_end, 'vol', f_reach)
    return out, dict(E_cx_eV=E_cx, Gamma_cx=G_cx, Gamma_end=G_end, f_reach=f_reach, A_throat=A_throat)


TRANSPORT = {   # radial transport cases for the source x transport matrix: (shape, D_an / D_classical)
    'screened': ((0.3, 0.1), 0.0),          # T more peaked than n (eta_i 1.9): temperature screening, classical D
    'screened_Dan1': ((0.3, 0.1), 1.0),
    'unscreened': ((0.3, 0.3), 0.0),        # T as peaked as n (eta_i 1): MCTrans-like flat ratio, classical D
    'unscreened_Dan10': ((0.3, 0.3), 10.0), # turbulence 10 x classical, no pinch on that part
}


def realistic(pt, k, wall, cache, shape=None, dan=None):
    shape = shape or KNOBS['shape'][k]
    dan = KNOBS['D_an'][k] if dan is None else dan
    rows, meta = channel_sources(pt, k, wall)
    c = {}
    for q in rows:
        sp = q['species']
        if sp not in MP.MASS:
            continue
        key = (sp, q['dep'], shape, dan, KNOBS['lam'][k] if q['dep'] != 'vol' else None)
        if key not in cache:
            cache[key] = steady(pt, sp, shape, dan, q['dep'], lam=KNOBS['lam'][k])
        st = cache[key]
        q['tau_z'] = st['tau_z']; q['c'] = q['S'] * min(st['tau_z'], T_OP) / st['N_e']
        q['c_after_1h'] = q['S'] * min(st['tau_z'], 3600.0) / st['N_e']
        q['tau_z_over_tau_i'] = st['tau_z'] / pt['tau_i']
        q['N_e'] = st['N_e']
        c[sp] = c.get(sp, 0.0) + q['c']
    return rows, meta, c


def main():
    opt = json.load(open(os.path.join(OUT, 'optimum.json')))
    res = dict(knobs=KNOBS, walls=WALLS, light=LIGHT, transport=TRANSPORT, bench=bench_diffusion())
    print('bench', res['bench'])
    b = res['bench']
    assert abs(b['ours'] / b['analytic'] - 1) < 0.01 and abs(b['balance'] - 1) < 1e-6
    # sputtering yields used (DT at the energies of the channels)
    res['yields'] = [dict(target=t, E_keV=E, Y=SP.yield_any('DT', t, E * 1e3)) for t in ('W', 'Fe', 'C', 'hBN', 'Al2O3')
                     for E in (2, 20, 60, 130, 160, 250, 330)]
    for V in ('3.0', '5.0'):
        pt = opt['tmx'][V]
        cache = {}
        blk = dict(point={k: pt[k] for k in ('Q_p', 'n20', 'Te_keV', 'Ti_keV', 'u_ms', 'width', 'Rm', 'tau_i', 'P_drive_cx', 'fuel_rate',
                                            'n_neutral', 'P_fus_MW_per_m', 'f_fuel', 'zeff')})
        # tau_z table: species x deposition x shape x D_an
        tt = []
        for sp in ('C', 'O', 'Ar', 'Fe', 'W', 'B', 'Al'):
            for dep in ('outer', 'inner', 'vol'):
                for shape in KNOBS['shape']:
                    for dan in (0.0, 1.0, 10.0):
                        st = steady(pt, sp, shape, dan, dep, lam=0.02)
                        tt.append(dict(species=sp, dep=dep, edge_n=shape[0], edge_T=shape[1], D_an_rel=dan,
                                       tau_z_s=st['tau_z'], tau_z_over_tau_i=st['tau_z'] / pt['tau_i'], Z=st['Z'],
                                       D_class=st['D_class'], peak_over_mean=st['peak_over_mean'], x_peak=st['x_peak'],
                                       balance=st['balance']))
        blk['tau_z'] = tt
        mixes = {}
        for wall in WALLS:
            for k, case in enumerate(CASES):
                rows, meta, c = realistic(pt, k, wall, cache)
                mix = dict(LIGHT[case])
                for sp, v in c.items():
                    mix[sp] = mix.get(sp, 0.0) + v
                f, zeff, _, _ = MP.mix(mix, pt['Te_keV'])
                mixes[f'{wall}|{case}'] = dict(wall=wall, case=case, metals=c, mix=mix, zeff_without_ash=zeff, meta=meta, channels=rows)
                print(V, wall, case, 'Zeff %.3f' % zeff, {s: '%.2e' % v for s, v in c.items()})
        blk['mixes'] = mixes
        # source case x transport case: metal contents (steady, or S x 1 day when unbounded) and the source rates
        mat = []
        for wall in WALLS:
            for k, case in enumerate(CASES):
                for tn, (shape, dan) in TRANSPORT.items():
                    rows, meta, c = realistic(pt, k, wall, cache, shape, dan)
                    S = {}
                    for q in rows:
                        S[q['species']] = S.get(q['species'], 0.0) + q['S']
                    c1h = {}
                    for q in rows:
                        if 'c_after_1h' in q:
                            c1h[q['species']] = c1h.get(q['species'], 0.0) + q['c_after_1h']
                    mat.append(dict(wall=wall, sources=case, transport=tn, c=c, c_after_1h=c1h, S_per_s=S,
                                    unbounded=sorted({q['species'] for q in rows if q.get('tau_z') == float('inf')}),
                                    N_e=rows[0]['N_e']))
        blk['matrix'] = mat
        # neutral-density scan (CX channel on W walls, central knobs otherwise) with the CX-drag Q_p penalty
        ns = []
        Pdrive = pt['P_fus_MW_per_m'] * LENGTH * 1e6 / pt['Q_p']
        for mult in (1, 3, 10, 30, 100):
            G = mult * pt['P_drive_cx'] / (M_I * pt['u_ms'] ** 2)
            E = KNOBS['f_E'][1] * 0.5 * M_I * pt['u_ms'] ** 2 / QE + 1.5 * KNOBS['shape'][1][1] * pt['Ti_keV'] * 1e3
            st = steady(pt, 'W', KNOBS['shape'][1], 0.0, 'outer', lam=0.02)
            cW = G * 0.9 * SP.yield_any('DT', 'W', E) * min(st['tau_z'], T_OP) / st['N_e']
            ns.append(dict(n0_mult=mult, n0=mult * pt['n_neutral'], c_W=cW,
                           Q_p_cx_drag_only=pt['Q_p'] / (1 + (mult - 1) * pt['P_drive_cx'] / Pdrive)))
        blk['neutral_scan'] = ns
        res['V' + V] = blk
    json.dump(res, open(os.path.join(OUT, 'sources.json'), 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
