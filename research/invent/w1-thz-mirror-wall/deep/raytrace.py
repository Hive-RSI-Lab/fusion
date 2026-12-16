"""Backward Monte Carlo photon transport for electron-cyclotron (synchrotron) radiation in the ARC vessel.

Method (adjoint / backward ray tracing, as in RAYTEC: Albajar, Bornatici, Engelmann, NF 49 (2009) 115017):
  * a ray starts on the first wall, at a point sampled by area, with a direction sampled cos-weighted
    into the vessel and one polarisation state of the light arriving there (s or p, prob 1/2);
  * its weight starts at 2 x absorptance(point, direction, polarisation);
  * it is traced backwards: inside the plasma it collects emission  W B_w (1 - exp(-dtau))  and is
    attenuated by exp(-dtau) in its current mode (X or O);  at the wall it is reflected by the adjoint
    of the Fresnel Jones matrix of the metal (specular part) or scattered diffusely (roughness part,
    openings), and its weight is multiplied by the reflectance;
  * estimator: P_net = S_wall * pi * d_omega * < 2 A I >  (net power absorbed by walls and openings,
    equal by energy conservation to the plasma's net synchrotron loss).
Polarisation: the ray carries a complex adjoint Jones vector v in vacuum.  On entering the plasma it is
projected on the local linear X/O basis (O along the projection of B on the wave front) and a mode is
chosen with probability |v.e_mode|^2; the mode is kept along the chord [extrapolated: adiabatic mode
following; the X/O beat length 2 pi c / (omega dN) is 2-20 cm at 0.5-2.6 THz while B rotates over metres];
on leaving, v is the local mode vector.  X/O phases decorrelate inside the plasma, so modes add
incoherently [extrapolated].

Geometry: elliptic-section torus plasma (R0, a, kappa), no Shafranov shift and no triangularity
[invented simplification, the plasma volume is 153 m^3 against ARC's 141 m^3]; wall = elliptic torus with a
uniform gap g [invented].  B = B0 R0 / R, toroidal only (poloidal field ignored: B_p / B_t ~ 0.1, [extrapolated]).
Profiles n = n0 (1 - rho^2)^a_n, T = T0 (1 - rho^2)^a_T on elliptic flux surfaces (as in Albajar's fit inputs).
Refractive index N = 1 along the ray, straight rays (omega_pe^2/omega^2 <= 0.06 at 2 f_ce) [extrapolated].
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit, prange

E = 1.602176634e-19
ME = 9.1093837015e-31
EPS0 = 8.8541878128e-12
CL = 2.99792458e8
MU0 = 1.25663706212e-6

# geo:  0 R0, 1 a, 2 kappa, 3 aw, 4 bw, 5 ds_plasma, 6 ds_floor
# pl:   0 B0, 1 n0, 2 T0(keV), 3 a_n, 4 a_T, 5 test_mode, 6 alpha_test, 7 T_test(keV)
# wall: 0 kind (0 grey, 1 Fresnel metal), 1 R_grey, 2 rho_eff (ohm m), 3 sigma_rough (m),
#       4 D_override (<0: from roughness), 5 scramble_specular (0/1), 6 f_gap, 7 albedo_gap,
#       8 hammerstad (0/1), 9 D_struct (diffuse fraction from mm-cm scale structure, added to roughness)
# div:  0 n_div, 1 T_div (eV), 2 L_det (m), 3 N_bounce, 4 f_geom, 5 R_channel (<0: metal normal R)
# regions (K rows): phi0, phi1, th0, th1, kind (0 const albedo, 1 divertor model), albedo


@njit(cache=True)
def _rng_next(state):
    # splitmix64
    state = (state + np.uint64(0x9E3779B97F4A7C15))
    z = state
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    z = z ^ (z >> np.uint64(31))
    return state, (z >> np.uint64(11)) * (1.0 / 9007199254740992.0)


@njit(cache=True)
def _rho_p(x, y, z, R0, a, ka):
    R = math.sqrt(x * x + y * y)
    u = (R - R0) / a
    w = z / ka
    return math.sqrt(u * u + w * w)


@njit(cache=True)
def _fresnel(cos_i, eps):
    sin2 = 1.0 - cos_i * cos_i
    root = np.sqrt(eps - sin2 + 0j)
    rs = (cos_i - root) / (cos_i + root)
    rp = (eps * cos_i - root) / (eps * cos_i + root)
    return rs, rp


@njit(cache=True)
def _metal_coeffs(cos_i, kind, Rg, eps, K):
    if kind == 0:
        return -math.sqrt(Rg) + 0j, math.sqrt(Rg) + 0j
    rs, rp = _fresnel(cos_i, eps)
    if K != 1.0:
        a_s = abs(rs) ** 2
        a_p = abs(rp) ** 2
        ns = max(1.0 - K * (1.0 - a_s), 0.0)
        np_ = max(1.0 - K * (1.0 - a_p), 0.0)
        rs = rs * math.sqrt(ns / a_s)
        rp = rp * math.sqrt(np_ / a_p)
    return rs, rp


@njit(cache=True)
def _cross(a0, a1, a2, b0, b1, b2):
    return a1 * b2 - a2 * b1, a2 * b0 - a0 * b2, a0 * b1 - a1 * b0


@njit(cache=True)
def _unit_perp(n0, n1, n2):
    if abs(n0) < 0.9:
        t0, t1, t2 = _cross(n0, n1, n2, 1.0, 0.0, 0.0)
    else:
        t0, t1, t2 = _cross(n0, n1, n2, 0.0, 1.0, 0.0)
    m = math.sqrt(t0 * t0 + t1 * t1 + t2 * t2)
    return t0 / m, t1 / m, t2 / m


@njit(cache=True)
def _cos_dir(n0, n1, n2, r1, r2):
    t0, t1, t2 = _unit_perp(n0, n1, n2)
    b0, b1, b2 = _cross(n0, n1, n2, t0, t1, t2)
    ct = math.sqrt(r1)
    st = math.sqrt(max(1.0 - r1, 0.0))
    ps = 2.0 * math.pi * r2
    cp = math.cos(ps) * st
    sp = math.sin(ps) * st
    return (ct * n0 + cp * t0 + sp * b0, ct * n1 + cp * t1 + sp * b1, ct * n2 + cp * t2 + sp * b2)


@njit(cache=True)
def _rand_pol(d0, d1, d2, r):
    t0, t1, t2 = _unit_perp(d0, d1, d2)
    b0, b1, b2 = _cross(d0, d1, d2, t0, t1, t2)
    ps = 2.0 * math.pi * r
    c = math.cos(ps)
    s = math.sin(ps)
    return c * t0 + s * b0 + 0j, c * t1 + s * b1 + 0j, c * t2 + s * b2 + 0j


@njit(cache=True)
def _wall_frame(x, y, z, R0, aw, bw):
    R = math.sqrt(x * x + y * y)
    phi = math.atan2(y, x)
    if phi < 0:
        phi += 2 * math.pi
    th = math.atan2(z / bw, (R - R0) / aw)
    gR = (R - R0) / (aw * aw)
    gz = z / (bw * bw)
    n0 = -gR * x / R
    n1 = -gR * y / R
    n2 = -gz
    m = math.sqrt(n0 * n0 + n1 * n1 + n2 * n2)
    return phi, th, n0 / m, n1 / m, n2 / m


@njit(cache=True)
def _region(phi, th, regs):
    for k in range(regs.shape[0]):
        p0 = regs[k, 0]
        p1 = regs[k, 1]
        dp = (phi - p0) % (2 * math.pi)
        if dp <= (p1 - p0) and regs[k, 2] <= th <= regs[k, 3]:
            return k + 1
    return 0


@njit(cache=True)
def _albedo(kreg, regs, div, omega, R_metal_n):
    """Diffuse albedo of an opening.  Divertor model: f_geom * R_ch^N * exp(-2 alpha_ib L_det)."""
    if regs[kreg - 1, 4] == 1:
        ne = div[0]
        Te = div[1]
        lnL = 10.0
        nu = 2.91e-12 * ne * lnL * Te ** -1.5          # NRL formulary electron collision rate
        wpe2 = ne * E * E / (ME * EPS0)
        alpha = nu * wpe2 / (omega * omega) / CL        # inverse-bremsstrahlung power absorption, m^-1
        Rch = div[5] if div[5] >= 0 else R_metal_n
        return div[4] * Rch ** div[3] * math.exp(-2.0 * alpha * div[2])
    return regs[kreg - 1, 5]


@njit(cache=True)
def _lookup_C(C, mode, iT, fT, ith, fth, y, ylo, dy, ny):
    fy = (y - ylo) / dy
    if fy <= 0.0:
        iy = 0
        wy = 0.0
    elif fy >= ny:
        iy = ny - 1
        wy = 1.0
    else:
        iy = int(fy)
        wy = fy - iy
    v = 0.0
    for a in range(2):
        wa = (1.0 - fT) if a == 0 else fT
        for b in range(2):
            wb = (1.0 - fth) if b == 0 else fth
            row = C[mode, iT + a, ith + b]
            v += wa * wb * (row[iy] * (1.0 - wy) + row[iy + 1] * wy)
    return v


@njit(cache=True)
def _step_tau(xm0, xm1, xm2, d0, d1, d2, L, y1, y2, mode, omega, geo, pl, C, lnT0, dlnT, nT, th0, dth, nth, ylo, dy, ny):
    """Optical depth and Planck intensity for a plasma step of length L with midpoint xm."""
    R0 = geo[0]
    a = geo[1]
    ka = geo[1] * geo[2]
    R = math.sqrt(xm0 * xm0 + xm1 * xm1)
    u = (R - R0) / a
    w = xm2 / ka
    r2 = u * u + w * w
    if r2 >= 1.0:
        return 0.0, 0.0
    if pl[5] > 0:
        TJ = pl[7] * 1e3 * E
        return pl[6] * L, omega * omega * TJ / (8 * math.pi ** 3 * CL * CL)
    s = 1.0 - r2
    T = pl[2] * s ** pl[4]
    ne = pl[1] * s ** pl[3]
    fT = (math.log(T) - lnT0) / dlnT
    if fT < 0.0:
        return 0.0, 0.0
    if fT >= nT - 1:
        fT = nT - 1.000001
    iT = int(fT)
    fT -= iT
    c = abs((-xm1 * d0 + xm0 * d1) / R)
    if c > 1.0:
        c = 1.0
    th = math.acos(c)
    fth = (th - th0) / dth
    if fth < 0.0:
        fth = 0.0
    if fth >= nth - 1:
        fth = nth - 1.000001
    ith = int(fth)
    fth -= ith
    ya = min(y1, y2)
    yb = max(y1, y2)
    if yb - ya < dy:
        ym = 0.5 * (ya + yb)
        ya = ym - 0.5 * dy
        yb = ym + 0.5 * dy
    G = (_lookup_C(C, mode, iT, fT, ith, fth, yb, ylo, dy, ny) - _lookup_C(C, mode, iT, fT, ith, fth, ya, ylo, dy, ny)) / (yb - ya)
    TJ = T * 1e3 * E
    wc = E * pl[0] * R0 / (R * ME)
    alpha = math.pi * E * E * CL * ne * wc * G / (EPS0 * omega * omega * TJ)
    return alpha * L, omega * omega * TJ / (8 * math.pi ** 3 * CL * CL)


@njit(cache=True)
def _mode_basis(x0, x1, d0, d1, d2):
    R = math.sqrt(x0 * x0 + x1 * x1)
    f0 = -x1 / R
    f1 = x0 / R
    c = f0 * d0 + f1 * d1
    o0 = f0 - c * d0
    o1 = f1 - c * d1
    o2 = -c * d2
    m = math.sqrt(o0 * o0 + o1 * o1 + o2 * o2)
    if m < 1e-9:
        o0, o1, o2 = _unit_perp(d0, d1, d2)
    else:
        o0 /= m
        o1 /= m
        o2 /= m
    X0, X1, X2 = _cross(d0, d1, d2, o0, o1, o2)
    return X0, X1, X2, o0, o1, o2


@njit(cache=True)
def _trace_backward(seed, y0, geo, pl, wall, div, regs, C, tg, cdf_th, th_grid, out_bounce):
    """Trace one ray; returns (estimator 2 A I, phi0, th0, region0, X-fraction of collected I)."""
    st = np.uint64(seed)
    R0 = geo[0]
    a = geo[1]
    ka = geo[1] * geo[2]
    aw = geo[3]
    bw = geo[4]
    dsp = geo[5]
    dfl = geo[6]
    bmin_w = min(aw, bw)
    bmin_p = min(a, ka)
    lnT0, dlnT, nT, th0g, dth, nth, ylo, dy, ny = tg[0], tg[1], int(tg[2]), tg[3], tg[4], int(tg[5]), tg[6], tg[7], int(tg[8])
    wc0 = E * pl[0] / ME
    omega = y0 * wc0
    ykR = omega * ME / (E * pl[0] * R0)   # y = ykR * R
    kind = int(wall[0])
    Rg = wall[1]
    sig = 1.0 / wall[2]
    eps = 1.0 + 1j * sig / (EPS0 * omega)
    K = 1.0
    if wall[8] > 0:
        delta = math.sqrt(2.0 * wall[2] / (omega * MU0))
        K = 1.0 + (2.0 / math.pi) * math.atan(1.4 * (wall[3] / delta) ** 2)
    lam = 2 * math.pi * CL / omega
    if wall[4] >= 0:
        D = wall[4]
    else:
        D = 1.0 - (1.0 - wall[9]) * math.exp(-(4 * math.pi * wall[3] * (2.0 / 3.0) / lam) ** 2)
    # hemispherical (cos-weighted) mean reflectance for the diffuse lobe
    abar = 0.0
    for k in range(32):
        mu = math.sqrt((k + 0.5) / 32.0)
        rs, rp = _metal_coeffs(mu, kind, Rg, eps, K)
        abar += 0.5 * (abs(rs) ** 2 + abs(rp) ** 2) / 32.0
    rsn, rpn = _metal_coeffs(1.0, kind, Rg, eps, K)
    Rn = abs(rsn) ** 2
    # start point
    st, r = _rng_next(st)
    phi = 2 * math.pi * r
    st, r = _rng_next(st)
    th = np.interp(r, cdf_th, th_grid)
    Rm = R0 + aw * math.cos(th)
    x0 = Rm * math.cos(phi)
    x1 = Rm * math.sin(phi)
    x2 = bw * math.sin(th)
    phi, th, n0, n1, n2 = _wall_frame(x0, x1, x2, R0, aw, bw)
    reg = _region(phi, th, regs)
    nreg = regs.shape[0]
    if reg == 0:
        st, r = _rng_next(st)
        if r < wall[6]:
            reg = nreg + 1
    st, r1 = _rng_next(st)
    st, r2 = _rng_next(st)
    d0, d1, d2 = _cos_dir(n0, n1, n2, r1, r2)
    cos_i = d0 * n0 + d1 * n1 + d2 * n2
    k0, k1, k2 = -d0, -d1, -d2
    s0, s1, s2 = _cross(k0, k1, k2, n0, n1, n2)
    m = math.sqrt(s0 * s0 + s1 * s1 + s2 * s2)
    if m < 1e-9:
        s0, s1, s2 = _unit_perp(k0, k1, k2)
    else:
        s0 /= m
        s1 /= m
        s2 /= m
    p0, p1, p2 = _cross(k0, k1, k2, s0, s1, s2)
    st, r = _rng_next(st)
    if reg == 0:
        rs, rp = _metal_coeffs(cos_i, kind, Rg, eps, K)
        if r < 0.5:
            A = 1.0 - (1.0 - D) * abs(rs) ** 2 - D * abar
            v0, v1, v2 = s0 + 0j, s1 + 0j, s2 + 0j
        else:
            A = 1.0 - (1.0 - D) * abs(rp) ** 2 - D * abar
            v0, v1, v2 = p0 + 0j, p1 + 0j, p2 + 0j
    else:
        if reg == nreg + 1:
            alb = wall[7]
        else:
            alb = _albedo(reg, regs, div, omega, Rn)
        A = 1.0 - alb
        if r < 0.5:
            v0, v1, v2 = s0 + 0j, s1 + 0j, s2 + 0j
        else:
            v0, v1, v2 = p0 + 0j, p1 + 0j, p2 + 0j
    phi_start = phi
    th_start = th
    reg_start = reg
    W0 = 2.0 * A
    if W0 <= 0.0:
        return 0.0, phi_start, th_start, reg_start, 0.0
    # march
    W = 1.0
    I = 0.0
    IX = 0.0
    inpl = False
    mode = 0
    nb = 0
    x0 = x0 + 1e-6 * d0
    x1 = x1 + 1e-6 * d1
    x2 = x2 + 1e-6 * d2
    for _it in range(400000):
        rp_ = _rho_p(x0, x1, x2, R0, a, ka)
        if rp_ < 1.0:
            if not inpl:
                X0, X1, X2, O0, O1, O2 = _mode_basis(x0, x1, d0, d1, d2)
                pX = abs(v0.conjugate() * X0 + v1.conjugate() * X1 + v2.conjugate() * X2) ** 2
                st, r = _rng_next(st)
                mode = 0 if r < pX else 1
                inpl = True
            e0 = x0 + d0 * dsp
            e1 = x1 + d1 * dsp
            e2 = x2 + d2 * dsp
            leaving = False
            L = dsp
            if _rho_p(e0, e1, e2, R0, a, ka) >= 1.0:
                lo = 0.0
                hi = dsp
                for _b in range(40):
                    mid = 0.5 * (lo + hi)
                    if _rho_p(x0 + d0 * mid, x1 + d1 * mid, x2 + d2 * mid, R0, a, ka) < 1.0:
                        lo = mid
                    else:
                        hi = mid
                L = hi
                leaving = True
            y1 = ykR * math.sqrt(x0 * x0 + x1 * x1)
            e0 = x0 + d0 * L
            e1 = x1 + d1 * L
            e2 = x2 + d2 * L
            y2 = ykR * math.sqrt(e0 * e0 + e1 * e1)
            dtau, Bw = _step_tau(x0 + 0.5 * L * d0, x1 + 0.5 * L * d1, x2 + 0.5 * L * d2, d0, d1, d2, L, y1, y2,
                                 mode, omega, geo, pl, C, lnT0, dlnT, nT, th0g, dth, nth, ylo, dy, ny)
            if dtau > 0.0:
                tr = math.exp(-dtau)
                dI = W * Bw * (1.0 - tr)
                I += dI
                if mode == 0:
                    IX += dI
                W *= tr
            x0 = e0
            x1 = e1
            x2 = e2
            if leaving:
                X0, X1, X2, O0, O1, O2 = _mode_basis(x0, x1, d0, d1, d2)
                if mode == 0:
                    v0, v1, v2 = X0 + 0j, X1 + 0j, X2 + 0j
                else:
                    v0, v1, v2 = O0 + 0j, O1 + 0j, O2 + 0j
                inpl = False
                x0 += 1e-7 * d0
                x1 += 1e-7 * d1
                x2 += 1e-7 * d2
        else:
            Rr = math.sqrt(x0 * x0 + x1 * x1)
            uw = (Rr - R0) / aw
            ww = x2 / bw
            rw = math.sqrt(uw * uw + ww * ww)
            stp = min((1.0 - rw) * bmin_w, (rp_ - 1.0) * bmin_p) * 0.95
            if stp < dfl:
                stp = dfl
            e0 = x0 + d0 * stp
            e1 = x1 + d1 * stp
            e2 = x2 + d2 * stp
            Re = math.sqrt(e0 * e0 + e1 * e1)
            rwe = math.sqrt(((Re - R0) / aw) ** 2 + (e2 / bw) ** 2)
            if rwe >= 1.0:
                lo = 0.0
                hi = stp
                for _b in range(40):
                    mid = 0.5 * (lo + hi)
                    m0 = x0 + d0 * mid
                    m1 = x1 + d1 * mid
                    m2 = x2 + d2 * mid
                    Rq = math.sqrt(m0 * m0 + m1 * m1)
                    if ((Rq - R0) / aw) ** 2 + (m2 / bw) ** 2 < 1.0:
                        lo = mid
                    else:
                        hi = mid
                x0 = x0 + d0 * lo
                x1 = x1 + d1 * lo
                x2 = x2 + d2 * lo
                # ---- wall interaction
                nb += 1
                phi, th, n0, n1, n2 = _wall_frame(x0, x1, x2, R0, aw, bw)
                reg = _region(phi, th, regs)
                if reg == 0:
                    st, r = _rng_next(st)
                    if r < wall[6]:
                        reg = nreg + 1
                diffuse = True
                if reg == 0:
                    st, r = _rng_next(st)
                    if r >= D:
                        diffuse = False
                        # forward: k_out = -d ; k_in = k_out - 2 (k_out.n) n
                        ko0, ko1, ko2 = -d0, -d1, -d2
                        kn = ko0 * n0 + ko1 * n1 + ko2 * n2
                        ki0 = ko0 - 2 * kn * n0
                        ki1 = ko1 - 2 * kn * n1
                        ki2 = ko2 - 2 * kn * n2
                        s0, s1, s2 = _cross(ki0, ki1, ki2, n0, n1, n2)
                        m = math.sqrt(s0 * s0 + s1 * s1 + s2 * s2)
                        if m < 1e-9:
                            s0, s1, s2 = _unit_perp(ki0, ki1, ki2)
                        else:
                            s0 /= m
                            s1 /= m
                            s2 /= m
                        pi0, pi1, pi2 = _cross(ki0, ki1, ki2, s0, s1, s2)
                        po0, po1, po2 = _cross(ko0, ko1, ko2, s0, s1, s2)
                        rs, rp = _metal_coeffs(abs(kn), kind, Rg, eps, K)
                        aa = v0.conjugate() * s0 + v1.conjugate() * s1 + v2.conjugate() * s2
                        bb = v0.conjugate() * po0 + v1.conjugate() * po1 + v2.conjugate() * po2
                        ca = (rs * aa).conjugate()
                        cb = (rp * bb).conjugate()
                        w0 = ca * s0 + cb * pi0
                        w1 = ca * s1 + cb * pi1
                        w2 = ca * s2 + cb * pi2
                        wn = abs(w0) ** 2 + abs(w1) ** 2 + abs(w2) ** 2
                        W *= wn
                        d0, d1, d2 = -ki0, -ki1, -ki2
                        if wn > 0:
                            q = math.sqrt(wn)
                            v0, v1, v2 = w0 / q, w1 / q, w2 / q
                        if wall[5] > 0:
                            st, r = _rng_next(st)
                            v0, v1, v2 = _rand_pol(d0, d1, d2, r)
                    else:
                        W *= abar
                else:
                    if reg == nreg + 1:
                        W *= wall[7]
                    else:
                        W *= _albedo(reg, regs, div, omega, Rn)
                if diffuse:
                    st, r1 = _rng_next(st)
                    st, r2 = _rng_next(st)
                    d0, d1, d2 = _cos_dir(n0, n1, n2, r1, r2)
                    st, r = _rng_next(st)
                    v0, v1, v2 = _rand_pol(d0, d1, d2, r)
                if nb > 5000:
                    break
            else:
                rpe = _rho_p(e0, e1, e2, R0, a, ka)
                if rpe < 1.0:
                    lo = 0.0
                    hi = stp
                    for _b in range(40):
                        mid = 0.5 * (lo + hi)
                        if _rho_p(x0 + d0 * mid, x1 + d1 * mid, x2 + d2 * mid, R0, a, ka) >= 1.0:
                            lo = mid
                        else:
                            hi = mid
                    x0 = x0 + d0 * hi
                    x1 = x1 + d1 * hi
                    x2 = x2 + d2 * hi
                else:
                    x0 = e0
                    x1 = e1
                    x2 = e2
        if W < 0.02:
            st, r = _rng_next(st)
            if r < 0.25:
                W *= 4.0
            else:
                break
    out_bounce[0] = nb
    fx = IX / I if I > 0 else 0.0
    return W0 * I, phi_start, th_start, reg_start, fx


@njit(parallel=True, cache=True)
def run_backward(seeds, y0s, geo, pl, wall, div, regs, C, tg, cdf_th, th_grid):
    n = seeds.shape[0]
    est = np.zeros(n)
    phis = np.zeros(n)
    ths = np.zeros(n)
    regs_out = np.zeros(n, np.int32)
    fxs = np.zeros(n)
    nbs = np.zeros(n, np.int32)
    for i in prange(n):
        nb = np.zeros(1, np.int64)
        e, p, t, rg, fx = _trace_backward(seeds[i], y0s[i], geo, pl, wall, div, regs, C, tg, cdf_th, th_grid, nb)
        est[i] = e
        phis[i] = p
        ths[i] = t
        regs_out[i] = rg
        fxs[i] = fx
        nbs[i] = nb[0]
    return est, phis, ths, regs_out, fxs, nbs


@njit(cache=True)
def _trace_forward(seed, geo, pl, wall):
    """Analog forward photon for the uniform-plasma test: returns 1 if absorbed by the wall, 0 if by plasma.
    Grey wall (R = wall[1]), unpolarised; specular or diffuse by D_override."""
    st = np.uint64(seed)
    R0 = geo[0]
    a = geo[1]
    ka = geo[1] * geo[2]
    aw = geo[3]
    bw = geo[4]
    dsp = geo[5]
    dfl = geo[6]
    bmin_w = min(aw, bw)
    bmin_p = min(a, ka)
    alpha = pl[6]
    while True:
        st, r = _rng_next(st)
        Rm = R0 - a + 2 * a * r
        st, r = _rng_next(st)
        z = -ka + 2 * ka * r
        st, r = _rng_next(st)
        if ((Rm - R0) / a) ** 2 + (z / ka) ** 2 < 1.0 and r < Rm / (R0 + a):
            break
    st, r = _rng_next(st)
    ph = 2 * math.pi * r
    x0 = Rm * math.cos(ph)
    x1 = Rm * math.sin(ph)
    x2 = z
    st, r = _rng_next(st)
    cz = 2 * r - 1
    st, r = _rng_next(st)
    ps = 2 * math.pi * r
    sz = math.sqrt(1 - cz * cz)
    d0 = sz * math.cos(ps)
    d1 = sz * math.sin(ps)
    d2 = cz
    st, r = _rng_next(st)
    tau = -math.log(1.0 - r)
    for _it in range(2000000):
        rp_ = _rho_p(x0, x1, x2, R0, a, ka)
        if rp_ < 1.0:
            L = dsp
            e0 = x0 + d0 * L
            e1 = x1 + d1 * L
            e2 = x2 + d2 * L
            if _rho_p(e0, e1, e2, R0, a, ka) >= 1.0:
                lo = 0.0
                hi = dsp
                for _b in range(40):
                    mid = 0.5 * (lo + hi)
                    if _rho_p(x0 + d0 * mid, x1 + d1 * mid, x2 + d2 * mid, R0, a, ka) < 1.0:
                        lo = mid
                    else:
                        hi = mid
                L = hi
            if alpha * L >= tau:
                return 0
            tau -= alpha * L
            x0 += d0 * (L + 1e-7)
            x1 += d1 * (L + 1e-7)
            x2 += d2 * (L + 1e-7)
        else:
            Rr = math.sqrt(x0 * x0 + x1 * x1)
            rw = math.sqrt(((Rr - R0) / aw) ** 2 + (x2 / bw) ** 2)
            stp = min((1.0 - rw) * bmin_w, (rp_ - 1.0) * bmin_p) * 0.95
            if stp < dfl:
                stp = dfl
            e0 = x0 + d0 * stp
            e1 = x1 + d1 * stp
            e2 = x2 + d2 * stp
            Re = math.sqrt(e0 * e0 + e1 * e1)
            if ((Re - R0) / aw) ** 2 + (e2 / bw) ** 2 >= 1.0:
                lo = 0.0
                hi = stp
                for _b in range(40):
                    mid = 0.5 * (lo + hi)
                    m0 = x0 + d0 * mid
                    m1 = x1 + d1 * mid
                    m2 = x2 + d2 * mid
                    Rq = math.sqrt(m0 * m0 + m1 * m1)
                    if ((Rq - R0) / aw) ** 2 + (m2 / bw) ** 2 < 1.0:
                        lo = mid
                    else:
                        hi = mid
                x0 += d0 * lo
                x1 += d1 * lo
                x2 += d2 * lo
                st, r = _rng_next(st)
                if r >= wall[1]:
                    return 1
                phi, th, n0, n1, n2 = _wall_frame(x0, x1, x2, R0, aw, bw)
                st, r = _rng_next(st)
                if r < wall[4]:
                    st, r1 = _rng_next(st)
                    st, r2 = _rng_next(st)
                    d0, d1, d2 = _cos_dir(n0, n1, n2, r1, r2)
                else:
                    dn = d0 * n0 + d1 * n1 + d2 * n2
                    d0 -= 2 * dn * n0
                    d1 -= 2 * dn * n1
                    d2 -= 2 * dn * n2
            else:
                x0, x1, x2 = e0, e1, e2
    return 0


@njit(parallel=True, cache=True)
def run_forward(seeds, geo, pl, wall):
    n = seeds.shape[0]
    hit = np.zeros(n)
    for i in prange(n):
        hit[i] = _trace_forward(seeds[i], geo, pl, wall)
    return hit


# ---------------------------------------------------------------- python-side helpers

def wall_area_cdf(R0, aw, bw, n=20001):
    th = np.linspace(-np.pi, np.pi, n)
    w = (R0 + aw * np.cos(th)) * np.sqrt(aw ** 2 * np.sin(th) ** 2 + bw ** 2 * np.cos(th) ** 2)
    c = np.concatenate([[0.0], np.cumsum(0.5 * (w[1:] + w[:-1]) * np.diff(th))])
    S = 2 * np.pi * c[-1]
    return th, c / c[-1], S


def ellipse_perimeter(a, b, n=200001):
    t = np.linspace(0, 2 * np.pi, n)
    return np.trapezoid(np.sqrt(a ** 2 * np.sin(t) ** 2 + b ** 2 * np.cos(t) ** 2), t)


def table_grid(tab):
    T = tab["T"]
    th = tab["th"]
    C = tab["C"]
    tg = np.array([np.log(T[0]), np.log(T[1] / T[0]), len(T), th[0], th[1] - th[0], len(th),
                   float(tab["ylo"]), float(tab["dy"]), C.shape[-1] - 1])
    return np.ascontiguousarray(C), tg
