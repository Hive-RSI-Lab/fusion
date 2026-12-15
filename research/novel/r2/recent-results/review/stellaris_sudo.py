"""Reviewer check: the track's Stellaris-scale ledger picks T = 7-8 keV (low edge of its T grid).
At fixed <beta> 2.76%, 9 T, that means <n_e> ~ 3.5-4e20, above Stellaris point A's 3.17e20, which the
paper puts at the Sudo limit (n/n_Sudo = 1.00). Recompute Q_eng with T restricted so <n_e> <= 3.17e20.
Same ledger as the track (round-1 constants, rho = 3 ash, house = fixed + frac*gross), SC ISS04 iota 0.9."""
import math, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recompute import sv_dt, iss04_coef, KEV, MU0, EDT, bisect  # noqa: E402  (prints recompute output first)

V, B, beta, a = 425.0, 9.0, 0.0276, 1.3; R = 12.74; iota = 0.9; rho = 3.0
p = beta * B**2 / (2 * MU0)
print('\n== Stellaris scale, density capped at 3.17e20 (Sudo at point A)')
for fr in (0.8, 1.0, 1.15):
    for frac, fixed in ((0.05, 20e6), (0.15, 50e6)):
        best = None
        for T in [x / 2 for x in range(12, 41)]:
            sv = sv_dt(T)
            def state(f):
                ne = p / (T * KEV * (2 - f)); nDT = ne * (1 - 2 * f)
                return ne, nDT, 0.25 * nDT**2 * sv * EDT * V, 1.5 * p * V, 5.35e-37 * ne**2 * (1 + 2 * f) * math.sqrt(T) * V
            ne0, _, _, W, _ = state(0.0)
            tau = (iss04_coef(a, R, ne0 / 1e19, B, iota, fr) * (W / 1e6) ** -0.61) ** (1 / 0.39)
            def g(f):
                ne, nDT, Pf, W, Pbr = state(f)
                tE = W / (W / tau + Pbr + 5e6 + 3e6)
                return f - 0.25 * nDT**2 * sv * rho * tE / ne
            f = bisect(g, 0.0, 0.4999)
            ne, nDT, Pf, W, Pbr = state(f)
            Ph = max(W / tau + Pbr + 8e6 - 0.2 * 0.95 * Pf, 0.0)
            gross = 0.42 * (Pf + Ph); Q = gross / (Ph / 0.6 + fixed + frac * gross)
            ok = ne <= 3.17e20
            if ok and (best is None or Q > best[0]):
                best = (Q, T, ne, tau, Pf)
        print(f'   f_ren {fr}, house {frac:.2f}*gross + {fixed/1e6:.0f} MW: best Q_eng {best[0]:.2f} at T {best[1]} keV, '
              f'ne {best[2]:.2e}, tau {best[3]:.2f} s, Pf {best[4]/1e6:.0f} MW')
