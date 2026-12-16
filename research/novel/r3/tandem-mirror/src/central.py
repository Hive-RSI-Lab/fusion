"""Central-cell particle and energy balance. T_i given; solves T_e, phi_e and the phi_c needed for ignition
(or the auxiliary power at a given phi_c)."""
from plug import *
import tandem as r2t          # r2 killed-second-look: exact prompt alpha losses (read only)


def state(B_c, a, beta, Ti, Te, f_alpha=0.0386, mu=2.5):
    """on-axis densities from beta0 = 1.5 <beta>, including the fast-alpha pressure."""
    p0 = 1.5 * beta * B_c ** 2 / (2 * mu0)
    n = p0 / ((Ti + Te) * KEV)
    for _ in range(30):
        ne_i = n * (1 + 2 * f_alpha)
        S = n * n / 4 * float(sigv(Ti))
        tau = float(tau_slow_e(ne_i, Te, 4.0)) / 4 / 2 * 0.8      # Z^2 = 4; energy-weighted slowing time of alphas
        # alpha pressure = 2/3 * S * E_alpha * tau, capped at 30% of the total
        pa = min(2 / 3 * S * 3.52e3 * KEV * tau / 1.5, 0.3 * p0)
        n = 0.5 * n + 0.5 * (p0 - pa) / ((Ti + (1 + 2 * f_alpha) * Te) * KEV)
    return n, n * (1 + 2 * f_alpha), pa / p0


def central(L, B_c, a, beta, Ti, B_ch, I_trap_fn, P_pl_e=0.0, P_pl_i=0.0, tau_perp=None, phi_c=None, f_alpha=0.0386, mu=2.5,
            use_prompt=True, C_ax=1.0, x_al=0.0, k_perp=0.0):
    """I_trap_fn(n, Ti, Te, phi_c) -> (trapping current A, plug power to electrons W, plug power to ions W).
    k_perp: radial ambipolar (ion-electron pair) particle loss as a multiple of the axial ion loss,
    each pair carrying 2.5 (T_i + T_e) to the wall [scanned; GAMMA-10 0.25-0.5, TMX-U ~10 before end-wall fix]."""
    al = r2t.alpha_losses(round(B_c, 3), B_ch, beta, a, N=20000)["f_prompt"] if use_prompt else 0.0
    V = math.pi * a * a * L
    R = B_ch / (B_c * math.sqrt(1 - beta))

    def bal(Te, full=False):
        n, ne, fpa = state(B_c, a, beta, Ti, Te, f_alpha, mu)
        S = n * n / 4 * float(sigv(Ti)) * V * P2
        Pa = S * 3.52e3 * KEV * (1 - al)
        # alpha energy split to ions: Stix integral with E_crit
        Ec = 14.8 * 4.0 / mu ** (2 / 3) * Te * (n / ne) ** (2 / 3)
        x = 3520. / Ec
        xs = np.linspace(1e-4, x, 400)
        fi = np.trapezoid(1 / (1 + xs ** 1.5), xs) / x
        Pei = 1.5 * ne * (Te - Ti) * KEV / float(tau_eq(ne, Te, mu)) * V * P2      # electrons -> ions
        Pbr = float(brems(ne, Te, 1 + 2 * f_alpha)) * V * P2
        Jrad = (n * V * P1 / tau_perp) if tau_perp else 0.0
        It, Pe, Pi = I_trap_fn(n, Ti, Te)
        Jt = It / e

        def parts(pc):
            taup = past_tau(float(tau_ii(n, Ti, mu)), pc / Ti, R) / C_ax
            Jax = n * V * P2 / taup
            Je = Jax + Jt                                # electrons leave along B to balance end loss and pumped ions
            fX = lambda X: ne * V * P2 / past_tau(float(tau_e(ne, Te)), X, R) - Je
            X = brentq(fX, 1e-3, 60)
            return Jax, X * Te, taup
        # electron balance gives phi_c (loss falls with phi_c)
        def res_e(pc):
            Jax, pe, _ = parts(pc)
            return (Pa * (1 - fi) - x_al * Pa + Pe - Pei - Pbr - (Jax + Jt) * (pe + Te) * KEV - Jrad * 1.5 * Te * KEV
                    - k_perp * Jax * 2.5 * Te * KEV)
        def res_i(pc):
            Jax, pe, _ = parts(pc)
            return (Pa * fi + Pi + Pei - Jax * (pc + Ti) * KEV - Jt * 1.5 * Ti * KEV - Jrad * 1.5 * Ti * KEV
                    - k_perp * Jax * 2.5 * Ti * KEV)
        return dict(n=n, ne=ne, V=V, S=S, P_fus=S * E_DT, P_alpha=Pa * (1 - x_al), f_prompt=al, P_br=Pbr, P_ei=Pei, fi=fi, I_trap=It, Jrad=Jrad,
                    P_pl=Pe + Pi, f_palpha=fpa, parts=parts, res_e=res_e, res_i=res_i, R=R)
    return bal


def tau_eq(ne, Te, mu):
    return mu * amu / (2 * me) * float(tau_e(ne, Te))


def solve_ignited(bal, Te_rng, pc_max=600.):
    """Te and phi_c such that both species balance with no auxiliary power. Returns None if never ignited."""
    def pc_of(Te, which):
        b = bal(Te); f = b["res_" + which]
        lo, hi = 1.0, pc_max
        if f(hi) < 0: return None
        if f(lo) > 0: return lo
        return brentq(f, lo, hi, xtol=0.05)
    def total(Te):
        b = bal(Te)
        f = lambda pc: b["res_e"](pc) + b["res_i"](pc)
        if f(pc_max) < 0: return None
        pc = 1.0 if f(1.0) > 0 else brentq(f, 1.0, pc_max, xtol=0.05)
        return b, pc, b["res_e"](pc)
    Ts = np.linspace(*Te_rng, 14); prev = None
    for T in Ts:
        r = total(T)
        if r is None: prev = None; continue
        if prev and prev[1] * r[2] <= 0:
            Te = brentq(lambda t: total(t)[2], prev[0], T, xtol=0.02)
            b, pc, _ = total(Te)
            Jax, pe, taup = b["parts"](pc)
            return dict({k: v for k, v in b.items() if not callable(v)}, Te=Te, Ti=None, phi_c=pc, phi_e=pe, I_ax=Jax * e, tau_par=taup,
                        J_ax=Jax)
        prev = (T, r[2])
    return None
