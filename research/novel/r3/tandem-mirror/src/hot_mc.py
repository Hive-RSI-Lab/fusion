"""Test-particle Monte Carlo of ECRH-sustained, mirror-trapped hot electrons at the thermal barrier [N].

Square magnetic well, mirror ratio R, optional electron-expelling potential dphi (the barrier is a potential
minimum, so electrons leaving it are accelerated along B): an electron with kinetic energy W and
sin^2(theta) = s is trapped iff  s > (1 + dphi/W)/R.  Relativistic momentum u = gamma*beta.
Operators: pitch scattering on all electrons and ions, drag on the cold electrons only (hot-hot energy
exchange conserves the hot-electron energy), synchrotron left to plug.py, ECRH = perpendicular random walk with a constant
diffusion coefficient D (in units of nu0) below a cut-off energy W_cut.
Output: K such that absorbed power density = K n_h W_h nuD(W_h), nuD = Lorentz deflection rate at the mean
energy with all scatterers. K depends only on R, f_cold, dphi/W_h, W_cut/W_h and the relativistic factor.
"""
import math, json, os, sys
import numpy as np
MC2 = 511.0


def nu_shape(u):
    """Lorentz deflection rate / [nu0 (n_e+n_i)], nu0 = n e^4 lnL/(4 pi eps0^2 m^2 c^3)."""
    g = np.sqrt(1 + u * u)
    return g / u ** 3


def run(R, D, f_cold=0.1, dphi=0.0, W_src=20.0, W_cut=1e9, N=6000, steps=12000, seed=1, zeff_sc=2.0, Wc_min=5.0):
    """f_cold = n_cold / n_e. zeff_sc = (n_e + sum n_i Z^2)/n_e. Returns mean energy (keV) and K."""
    rng = np.random.default_rng(seed)

    def born(k):
        W = np.maximum(rng.gamma(1.5, W_src, k), Wc_min)
        s0 = np.minimum((1 + dphi / W) / R, 0.98)
        s = s0 + (1 - s0) * 0.02                       # trapped just inside the loss boundary
        g = 1 + W / MC2
        u = np.sqrt(g * g - 1)
        return u * np.sqrt(s), u * np.sqrt(1 - s), W
    up, ul, W = born(N)
    T = E = P_drag = P_esc = n_esc = 0.0
    nuW = 0.0
    for it in range(steps):
        u2 = up * up + ul * ul
        u = np.sqrt(u2)
        g = np.sqrt(1 + u2)
        W = (g - 1) * MC2
        nuD = zeff_sc * g / u ** 3                      # nu_D in units of nu0
        drf = D * (W < W_cut)
        dt = 0.01 / (nuD + 4 * drf / u2 + f_cold * 2 * g * g / u ** 3)
        if it > steps // 3:
            T += dt.sum(); E += (W * dt).sum()
            nuW += (nuD * W * dt).sum()
        # drag on cold electrons: du/dt = -nu0 f_cold /beta^2 = -f_cold g^2/u^2
        du = -f_cold * g * g / u2 * dt
        un = np.maximum(u + du, 0.05)
        if it > steps // 3:
            P_drag += ((g - np.sqrt(1 + un * un)) * MC2).sum()
        up *= un / u; ul *= un / u; u = un
        # pitch scattering: isotropic random deflection, <dtheta^2> = 2 nuD dt over two directions
        sig = np.sqrt(nuD * dt)
        a, b = rng.normal(size=(2, N)) * sig
        xi = ul / u; sn = up / u
        # deflect the unit vector (sn,0,xi) by (a,b) along e_theta, e_phi
        x = sn + a * xi; y = b; z = xi - a * sn
        nrm = np.sqrt(x * x + y * y + z * z)
        ul = u * np.abs(z) / nrm
        up = u * np.sqrt(x * x + y * y) / nrm
        # ECRH: isotropic 2-D random walk of u_perp
        k1, k2 = rng.normal(size=(2, N)) * np.sqrt(2 * drf * dt)
        up = np.hypot(up + k1, k2)
        u2 = up * up + ul * ul
        W = (np.sqrt(1 + u2) - 1) * MC2
        lost = up * up / u2 < (1 + dphi / np.maximum(W, 1e-3)) / R
        k = int(lost.sum())
        if k:
            p, l, w0 = born(k)
            if it > steps // 3:
                P_esc += (W[lost] - w0).sum(); n_esc += k
            up[lost] = p; ul[lost] = l
    Wm = E / T
    gm = 1 + Wm / MC2
    um = math.sqrt(gm * gm - 1)
    nuDm = zeff_sc * gm / um ** 3
    P = (P_drag + P_esc) / T                            # keV * nu0 per hot electron
    return dict(R=R, D=D, f_cold=f_cold, dphi=dphi, W_cut=W_cut, W_mean=Wm, K=P / (Wm * nuDm),
                frac_drag=P_drag / (P_drag + P_esc), K_particle=n_esc / T / nuDm)


def solve_D(R, Wh, **kw):
    """find D giving mean energy Wh (keV)."""
    lo, hi = -5.0, 4.0
    for _ in range(11):
        m = 0.5 * (lo + hi)
        r = run(R, 10 ** m, N=1500, steps=5000, **kw)
        if r["W_mean"] > Wh: hi = m
        else: lo = m
    r = run(R, 10 ** (0.5 * (lo + hi)), N=4000, steps=12000, **kw)
    return r


if __name__ == "__main__":
    import time
    t = time.time()
    for R in (2.5, 4.6, 10):
        for cut in (1e9, 400.):
            r = solve_D(R, 212., f_cold=0.1, W_cut=cut)
            print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}, round(time.time() - t))
