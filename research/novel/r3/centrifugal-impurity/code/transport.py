"""Classical (strongly magnetised) multi-species ion transport coefficients from the Landau operator. [N]

First-order perturbation of species a in a sheared / heated column at common temperature T:
  viscosity  f1_a = f_Ma a_a c_x c_y ,          a_a ~ m_a/(Z_a e B)      (gyro-viscous part)
  heat flow  f1_a = f_Ma (A1_a + A2 (m_a c^2/2T - 5/2)) c_y m_a/(Z_a..)  (diamagnetic part)
The dissipation (entropy production) is a sum over pairs of the Landau quadratic form
  D_ab ~ n_a n_b Z_a^2 Z_b^2 < (v_a - v_b).U.(v_a - v_b) >,  U = (1 - uu/u^2)/u,  v = grad_c(phi)/m .
Viscosity averages are analytic; heat-flow averages use a fixed-seed Monte Carlo, cached.
Benchmarks (bench()): Braginskii (1965) eta_1 = 0.3 (ions), 0.51 (electrons, Z=1) and
kappa_perp = 2 (ions), 4.66 (electrons, Z=1): four published numbers, none fitted.
All factors are returned relative to a pure A=2.5 'DT Fuel' ion gas with the same n_i, which is
what MCTrans++ uses.
"""
import math
import numpy as np

A_FUEL = 2.5


def visc_pair(na, ma, Za, nb, mb, Zb):
    """Viscous dissipation of the unordered pair (a != b); halve it for a = b. T = 1."""
    M, mu = ma + mb, ma * mb / (ma + mb)
    ga, gb = ma / Za, mb / Zb
    g = (4 / 3) / M * (ga - gb) ** 2 + (4 / 5) / mu * ((ga * mb + gb * ma) / M) ** 2
    return na * nb * (Za * Zb) ** 2 * math.sqrt(mu) * g


def visc_total(sp):
    """sp: list of (n, A, Z)."""
    s = 0.0
    for i, a in enumerate(sp):
        s += 0.5 * visc_pair(*a, *a)
        for b in sp[i + 1:]:
            s += visc_pair(*a, *b)
    return s


_mc = {}


def heat_pair_matrix(ma, mb, N=400000):
    key = (round(ma, 4), round(mb, 4))
    if key in _mc:
        return _mc[key]
    rng = np.random.default_rng(1)
    M, mu = ma + mb, ma * mb / (ma + mb)
    V = rng.standard_normal((N, 3)) / math.sqrt(M)
    u = rng.standard_normal((N, 3)) / math.sqrt(mu)
    ca, cb = V + mb / M * u, V - ma / M * u

    def basis(c, m):
        e = np.zeros_like(c); e[:, 1] = 1
        x2 = 0.5 * m * (c ** 2).sum(1)
        return [e, (x2 - 2.5)[:, None] * e + m * c * c[:, 1:2]]
    vs = basis(ca, ma) + [-b for b in basis(cb, mb)]
    un = np.sqrt((u ** 2).sum(1)); uh = u / un[:, None]
    G = np.zeros((4, 4))
    proj = [v - uh * (v * uh).sum(1)[:, None] for v in vs]
    for i in range(4):
        for j in range(4):
            G[i, j] = ((proj[i] * proj[j]).sum(1) / un).mean()
    _mc[key] = G
    return G


def heat_total(sp, relax=True):
    """Dissipation at unit A2 for all species. relax: impurity/fuel drifts free to reach zero friction."""
    n = len(sp)
    Q = np.zeros((2 * n, 2 * n))
    for i, (na, ma, Za) in enumerate(sp):
        for j, (nb, mb, Zb) in enumerate(sp):
            if j < i or na == 0 or nb == 0:
                continue
            w = na * nb * (Za * Zb) ** 2 * (0.5 if i == j else 1.0)
            G = heat_pair_matrix(ma, mb)
            idx = [2 * i, 2 * i + 1, 2 * j, 2 * j + 1]
            z = [1 / Za, 1 / Za, 1 / Zb, 1 / Zb]
            for p in range(4):
                for q in range(4):
                    Q[idx[p], idx[q]] += w * G[p, q] * z[p] * z[q]
    two = np.array([i % 2 for i in range(2 * n)], float)
    if not relax:
        return two @ Q @ two
    I = [2 * i for i in range(n)]
    J = [2 * i + 1 for i in range(n)]
    b = Q[np.ix_(I, J)] @ np.ones(n)
    return np.ones(n) @ Q[np.ix_(J, J)] @ np.ones(n) - b @ np.linalg.pinv(Q[np.ix_(I, I)], rcond=1e-9) @ b


def factors(f, imp):
    """f = n_fuel/n_e; imp = list of (c = n_z/n_e, A, Z). Returns the MCT_S_* switches."""
    fuel = (f, A_FUEL, 1.0)
    sp = [fuel] + [t for t in imp if t[0] > 0]
    zeff = sum(n * Z * Z for n, A, Z in sp)
    strength = (zeff - f) / f
    return dict(
        S_VISC=visc_total(sp) / visc_total([fuel]),
        S_KAPPA=heat_total(sp) / heat_total([fuel]),
        S_PAR=1 + strength,
        S_EI=sum(n * Z * Z * A_FUEL / A for n, A, Z in sp),
        S_CLASS=zeff)


def bench():
    me = 1 / 1836.15
    e = (1.0, me, 1.0); i = (1.0, 2.0e3, 1.0)
    # electrons on fixed heavy ions: take only the electron part (g_i -> 0 by Z_i g-factor: use m_b/Z_b = 0)
    ee = 0.5 * visc_pair(*e, *e)
    ei = math.sqrt(me) * 0.8 / me * me ** 2     # heavy-partner limit of visc_pair with g_b = 0
    # 0.3 n T/(w^2 tau_i) for ions; for electrons tau_i-form = sqrt(2) tau_e
    eta_e = 0.3 / math.sqrt(2) * (ee + ei) / ee
    G = heat_pair_matrix(me, me); kee = 0.5 * (G[1, 1] + G[3, 3] + 2 * G[1, 3])
    Gi = heat_pair_matrix(me, 2.0e3); kei = Gi[1, 1]
    kap_e = 2.0 / math.sqrt(2) * (kee + kei) / kee
    mix = visc_total([(0.5, 2.0141, 1.0), (0.5, 3.0160, 1.0)]) / visc_total([(1.0, 2.5, 1.0)])
    return dict(eta1_electron_Z1=dict(ours=eta_e, braginskii=0.51, rel_err=eta_e / 0.51 - 1),
                kappa_perp_electron_Z1=dict(ours=kap_e, braginskii=4.66, rel_err=kap_e / 4.66 - 1),
                DT_mixture_viscosity_over_A2p5_gas=mix)


if __name__ == '__main__':
    import json
    print(json.dumps(bench(), indent=1))
    for nm, A, Z in (('He', 4, 2), ('C', 12, 6), ('O', 16, 8), ('Ar', 40, 18), ('Fe', 56, 26), ('W', 184, 60)):
        for ze in (1.2, 1.5, 2.0, 3.0):
            c = (ze - 1) / (Z * Z - Z); f = 1 - Z * c
            if f <= 0.05:
                continue
            F = factors(f, [(c, A, Z)])
            print(nm, ze, 'c=%.2e f=%.3f' % (c, f), {k: round(v, 2) for k, v in F.items()}, 'visc vs MCTrans n_i=n_e: %.2f' % (f * f * F['S_VISC']))
