"""Electron-cyclotron emissivity table for a Maxwell-Juettner plasma, X and O mode, vacuum dispersion.

Physics (all [measured] textbook physics unless tagged):
  single-electron emission per unit solid angle and angular frequency, harmonic n
  (Bekefi, Radiation Processes in Plasmas, Wiley 1966, ch. 6; Bornatici et al., NF 23 (1983) 1153):
      eta = e^2 w^2 / (8 pi^2 eps0 c) * K_mode * delta(w (1 - beta_par cos th) - n w_c / gamma)
      K_O = ((cos th - beta_par) / sin th)^2 J_n(x)^2 ,  K_X = beta_perp^2 J_n'(x)^2 ,  x = y u_perp sin th
  with y = w / w_c, w_c = eB/m (non-relativistic), u = gamma beta.  The O / X split is the vacuum
  (N = 1) linear-polarisation split along / across the projection of B [extrapolated: true modes are
  elliptic, and N differs from 1 by omega_pe^2/omega^2 < 0.06 at 2 f_ce for n 1.8e20].

  Plasma emissivity j = n_e * e^2 w_c / (8 pi^2 eps0 c) * G(y, cos th, T, mode)   [W m^-3 sr^-1 (rad/s)^-1]
  Absorption from Kirchhoff per mode (exact for a thermal distribution, Rayleigh-Jeans):
      B_w = w^2 T / (8 pi^3 c^2),  alpha = j / B_w = pi n e^2 c G / (eps0 w_c y^2 T_J)

The table stores the *bin-integrated* G over y-bins (not point values) so that the optical depth
of a narrow low-temperature resonance line is conserved when a ray steps across it.  It is built by
depositing, for every electron momentum node and harmonic, the weight
      W = d^3u f(u) y_n^2 K(y_n) gamma / (gamma - u_par cos th),  y_n = n / (gamma - u_par cos th)
into the y-bins with a top-hat as wide as the local node spacing (area-conserving).

Self-check (run this file): sum over modes, integral over y and cos th of G must equal
(2/3) <u_perp^2> of the Maxwell-Juettner distribution (relativistic Larmor power
P = e^2 w_c^2 u_perp^2 / (6 pi eps0 c) per electron, valid for any beta_par).
"""
from __future__ import annotations

import os
import time

import numpy as np
from numba import njit, prange
from scipy.special import kve

HERE = os.path.dirname(os.path.abspath(__file__))
ME_C2_KEV = 510.99895

# table grid
Y_LO, Y_HI, DY = 0.4, 40.0, 0.01
NTH = 31                          # angle nodes, uniform in theta from TH_MIN to 90 deg
TH_MIN = np.deg2rad(1.0)
T_LO, T_HI, NT = 0.1, 50.0, 30    # keV, log-uniform


@njit(cache=True)
def bessel_jn_jnm1(n, x):
    """J_n(x) and J_{n-1}(x), n >= 1, x >= 0, by Miller backward recurrence (stable for all x)."""
    if x < 1e-300:
        return 0.0, (1.0 if n == 1 else 0.0)
    m = max(n, int(x)) + 20 + int(np.sqrt(40.0 * max(n, x)))
    if m % 2 == 1:
        m += 1
    bjp = 0.0
    bj = 1e-30
    s = 0.0
    jn = 0.0
    jnm1 = 0.0
    for k in range(m, 0, -1):
        bjm = 2.0 * k / x * bj - bjp
        bjp = bj
        bj = bjm
        # now bj = J_{k-1}, bjp = J_k (unnormalised)
        if abs(bj) > 1e200:
            bj *= 1e-200
            bjp *= 1e-200
            jn *= 1e-200
            jnm1 *= 1e-200
            s *= 1e-200
        if k - 1 == n:
            jn = bj
        if k - 1 == n - 1:
            jnm1 = bj
        if (k - 1) % 2 == 0 and k - 1 > 0:
            s += 2.0 * bj
    s += bj  # J_0
    return jn / s, jnm1 / s


@njit(cache=True)
def _deposit(acc, ylo, dy, ny, yc, width, w):
    """Area-conserving top-hat deposit of weight w centred at yc with full width `width`."""
    if width < 0.5 * dy:
        width = 0.5 * dy
    a = yc - 0.5 * width
    b = yc + 0.5 * width
    ia = int(np.floor((a - ylo) / dy))
    ib = int(np.floor((b - ylo) / dy))
    if ib < 0 or ia >= ny:
        return
    dens = w / width
    for i in range(max(ia, 0), min(ib, ny - 1) + 1):
        lo = max(a, ylo + i * dy)
        hi = min(b, ylo + (i + 1) * dy)
        if hi > lo:
            acc[i] += dens * (hi - lo)


@njit(cache=True)
def _table_one(theta_e, c, ylo, dy, ny, ntau, nmu, tau_max, fnorm, out_x, out_o):
    """Accumulate bin integrals of G_X, G_O for one (T, cos th).  theta_e = T / m c^2."""
    s_th = np.sqrt(max(1.0 - c * c, 0.0))
    htau = tau_max / ntau
    hmu = 2.0 / nmu
    yhi = ylo + ny * dy
    for it in range(ntau):
        tau = (it + 0.5) * htau
        g = 1.0 + theta_e * tau * tau
        u = np.sqrt(g * g - 1.0)
        # d^3u = 2 pi u^2 du dmu = 2 pi u g dg dmu,  dg = 2 theta tau dtau
        fw = fnorm * np.exp(-tau * tau) * 2.0 * np.pi * u * g * 2.0 * theta_e * tau * htau * hmu
        dg_dtau = 2.0 * theta_e * tau
        for im in range(nmu):
            mu = -1.0 + (im + 0.5) * hmu
            upar = u * mu
            uperp = u * np.sqrt(max(1.0 - mu * mu, 0.0))
            bpar = upar / g
            bperp = uperp / g
            den = g - upar * c
            # derivatives of D wrt tau and mu for the deposit width
            dD_dtau = dg_dtau * (1.0 - g / u * mu * c) if u > 0 else 0.0
            dD_dmu = -u * c
            wprev = 0.0
            for n in range(1, 400):
                yn = n / den
                if yn >= yhi:
                    break
                x = yn * uperp * s_th
                jn, jnm1 = bessel_jn_jnm1(n, x)
                if x > 0:
                    jnp = jnm1 - n / x * jn
                else:
                    jnp = jnm1
                kx = bperp * bperp * jnp * jnp
                ko = ((c - bpar) / s_th) ** 2 * jn * jn
                base = fw * yn * yn * g / den
                wx = base * kx
                wo = base * ko
                width = n / (den * den) * (abs(dD_dtau) * htau + abs(dD_dmu) * hmu)
                if width > 2.0:
                    width = 2.0
                if yn + 0.5 * width > ylo:
                    _deposit(out_x, ylo, dy, ny, yn, width, wx)
                    _deposit(out_o, ylo, dy, ny, yn, width, wo)
                wt = wx + wo
                if n > 2 and wt < 1e-22 and wt <= wprev:
                    break
                wprev = wt


@njit(parallel=True, cache=True)
def _build(thetas, cs, ylo, dy, ny, ntau, nmu, tau_max, fnorms, out):
    nT = thetas.shape[0]
    nc = cs.shape[0]
    for k in prange(nT * nc):
        i = k // nc
        j = k % nc
        _table_one(thetas[i], cs[j], ylo, dy, ny, ntau, nmu, tau_max, fnorms[i], out[0, i, j], out[1, i, j])


def mj_norm(theta_e):
    """1 / (4 pi Theta K2(1/Theta)) times exp(1/Theta): f(u) = fnorm * exp(-(gamma-1)/Theta)."""
    return 1.0 / (4 * np.pi * theta_e * kve(2, 1.0 / theta_e))


def build_table(T_keV, cos_th, ylo=Y_LO, yhi=Y_HI, dy=DY, ntau=320, nmu=160, tau_max=6.0):
    """Return Gbin[mode(0=X,1=O), iT, ic, iy] = bin-integral of G over y-bin iy divided by dy."""
    ny = int(round((yhi - ylo) / dy))
    thetas = np.asarray(T_keV, float) / ME_C2_KEV
    fnorms = mj_norm(thetas)
    out = np.zeros((2, len(thetas), len(cos_th), ny))
    _build(thetas, np.asarray(cos_th, float), ylo, dy, ny, ntau, nmu, tau_max, fnorms, out)
    return out / dy


def grids():
    T = np.exp(np.linspace(np.log(T_LO), np.log(T_HI), NT))
    th = np.linspace(TH_MIN, np.pi / 2, NTH)
    return T, th, np.cos(th)


def get_table(path=None, rebuild=False):
    """Cached table: deep/_cache/ec_table.npz (regenerated if missing, ~1-3 min on 8 cores)."""
    path = path or os.path.join(HERE, "_cache", "ec_table.npz")
    if os.path.exists(path) and not rebuild:
        z = np.load(path)
        return {k: z[k] for k in z.files}
    T, th, c = grids()
    t0 = time.time()
    G = build_table(T, c)
    ny = G.shape[-1]
    C = np.zeros(G.shape[:-1] + (ny + 1,))
    C[..., 1:] = np.cumsum(G, axis=-1) * DY          # cumulative integral of G over y from Y_LO
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = dict(T=T, th=th, C=C.astype(np.float64), ylo=np.array(Y_LO), dy=np.array(DY), build_s=np.array(time.time() - t0))
    np.savez_compressed(path, **d)
    return d


def mj_uperp2(theta_e, n=4000):
    """<u_perp^2> = (2/3) <u^2> of the Maxwell-Juettner distribution, by quadrature."""
    tau = (np.arange(n) + 0.5) * (8.0 / n)
    g = 1 + theta_e * tau ** 2
    u = np.sqrt(g * g - 1)
    w = mj_norm(theta_e) * np.exp(-tau ** 2) * 4 * np.pi * u * g * 2 * theta_e * tau * (8.0 / n)
    return w.sum(), (2.0 / 3.0) * (w * u * u).sum()


def larmor_check(T_list=(1.0, 10.0, 27.0), yhi=80.0, nc=48):
    """Integral over y in [0, yhi] and cos th in [-1, 1] of (G_X + G_O) vs (2/3) <u_perp^2>."""
    xg, wg = np.polynomial.legendre.leggauss(nc)
    c = 0.5 * (xg + 1) * 0.9999          # [0, 1), G is even in cos th
    wc = 0.5 * wg * 0.9999
    rows = []
    for T in T_list:
        G = build_table([T], c, ylo=0.0, yhi=yhi, dy=0.02)
        tot = (G.sum(axis=-1) * 0.02)          # [mode, 1, nc]
        integral = 2 * (tot[:, 0, :] * wc).sum(axis=-1)   # both signs of cos th
        norm, up2 = mj_uperp2(T / ME_C2_KEV)
        rows.append(dict(T_keV=T, fnorm=norm, X=integral[0], O=integral[1], sum=integral.sum(),
                         larmor=(2 / 3) * up2, ratio=integral.sum() / ((2 / 3) * up2)))
    return rows


def kirchhoff_ecrh_check():
    """2nd-harmonic X-mode perpendicular optical depth of a resonance layer (B = B0 R0 / R) against the
    analytic small-Larmor-radius limit of the same emission formula: J_2'(x) ~ x/4 gives
    int G_X dy = <u_perp^4> = 8 Theta^2 (non-relativistic), hence
        tau_2X = pi (w_pe^2 / w_c^2) (w_c R / c) Theta     (N_perp = 1, low density)
    which is the textbook vacuum-dispersion second-harmonic result (Bornatici et al., NF 23 (1983) 1153;
    Hutchinson, Principles of Plasma Diagnostics, 2nd ed., sec. 5.2) [measured].  Finite-T relativistic
    corrections are O(Theta), so the ratio should approach 1 as T falls."""
    e, me, eps0, c = 1.602176634e-19, 9.1093837e-31, 8.8541878128e-12, 2.99792458e8
    out = []
    for T in (0.3, 1.0, 3.0):
        G = build_table([T], [0.0], ylo=1.5, yhi=2.5, dy=0.002, ntau=600, nmu=320)
        intG = G[0, 0, 0].sum() * 0.002          # X mode, perpendicular, integral over y
        # tau = int alpha ds, alpha = pi n e^2 c G / (eps0 w_c y^2 T_J), y = w/w_c(R) = y0 R/R0
        # ds = dR = R0 dy / y0 ; at the layer y ~ 2, R = 2 R0 / y0 -> take w_c at layer = w / 2
        B = 9.2
        R = 3.3
        n = 1e19
        wc = e * B / me
        TJ = T * 1e3 * e
        # along R: y = w / wc(R), wc = wc0 R0/R, so y = (w R / (wc0 R0)); dy/dR = y/R
        tau_tab = np.pi * n * e * e * c / (eps0 * wc * 4.0 * TJ) * intG * R / 2.0
        wpe2 = n * e * e / (eps0 * me)
        theta = T / ME_C2_KEV
        tau_formula = np.pi * (wpe2 / wc ** 2) * theta * (wc / c) * R
        out.append(dict(T_keV=T, tau_table=tau_tab, tau_formula=tau_formula, ratio=tau_tab / tau_formula))
    return out


if __name__ == "__main__":
    t0 = time.time()
    for r in larmor_check():
        print("Larmor check T {T_keV:5.1f} keV: int f d3u {fnorm:.5f}; int G_X {X:.4e} G_O {O:.4e} sum {sum:.4e}"
              " vs (2/3)<u_perp^2> {larmor:.4e}; ratio {ratio:.4f}".format(**r))
    for r in kirchhoff_ecrh_check():
        print("2nd-harmonic X optical depth T {T_keV} keV: table {tau_table:.3f}, formula {tau_formula:.3f}, "
              "ratio {ratio:.3f}".format(**r))
    print(f"checks {time.time() - t0:.1f} s")
    d = get_table(rebuild=True)
    print(f"table built in {float(d['build_s']):.1f} s, C shape {d['C'].shape}")
