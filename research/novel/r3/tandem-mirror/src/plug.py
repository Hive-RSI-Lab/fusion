"""Thermal-barrier tandem-mirror model, 1-D along the field line. Units SI; energies and potentials in keV.

End cell:  choke (B_ch, phi 0) -> barrier b (B_b, -phi_b) -> plug a (B_a, +phi_c) -> outer mirror (B_o).
All powers are BOTH ends. Quantities with suffix 0 are on axis; the radial profile is n0 (1-(r/a)^4), flat T,
mapped along flux tubes.
"""
import json, math, os, sys
import numpy as np
from scipy.optimize import brentq
from scipy.special import k0e, k1e, erf
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "research/novel/r2/killed-second-look/src"))
from common import e, me, mp, amu, eps0, mu0, sigv, lnL, tau_ii, tau_e, tau_slow_e, brems, generic_ledger, E_DT  # noqa
RES = os.path.join(HERE, "..", "results")
KEV = 1e3 * e
MC2 = 511.0
P2 = 8.0 / 15.0          # <(1-x^2)^2> over flux, x=(r/a)^2 : 1 - 2/3 + 1/5
P1 = 2.0 / 3.0           # <1-x^2>


def save(name, obj):
    def conv(o):
        if isinstance(o, np.generic): return o.item()
        if isinstance(o, np.ndarray): return o.tolist()
        raise TypeError(type(o))
    with open(os.path.join(RES, name), "w") as f:
        json.dump(obj, f, indent=1, default=conv)


# ------------------------------------------------------------------ collisional end loss
def G_past(R):
    return 0.5 * (2 * R + 1) / (2 * R) * math.log(4 * R + 2)


def past_tau(tau, X, R):
    """Pastukhov-type confinement time; tau is the species' own 90-degree time. X = phi/T."""
    X = max(X, 1e-3)
    return math.sqrt(math.pi) / 2 * tau * G_past(R) * X * math.exp(min(X, 300.)) / (1 + 1 / (2 * X))


# ------------------------------------------------------------------ 1-D ion densities
def n_pass(psi, R):
    """n/n_c of ions passing from a Maxwellian cell, in a well of depth psi = phi/T_i at local mirror ratio R = B_ch/B."""
    t = np.linspace(0, 6, 601)                   # E = t^2 removes the sqrt end point
    E = t * t
    f = np.exp(-E) * (np.sqrt(E + psi) - np.sqrt(np.maximum(psi + E * (1 - 1 / R), 0))) * 2 * t
    return 2 / math.sqrt(math.pi) * np.trapezoid(f, t)


def slosh_shape(r, s0, ds):
    """Sloshing-ion density at B/B_b = r relative to the midplane; w(s) Gaussian in s = sin^2(pitch at midplane)."""
    s = np.linspace(max(1e-3, s0 - 4 * ds), min(0.999, s0 + 4 * ds), 4001)
    w = np.exp(-0.5 * ((s - s0) / ds) ** 2)
    ok = s * r < 1
    q = np.where(ok, w * r * np.sqrt(1 - s) / np.sqrt(np.maximum(1 - s * r, 1e-5)), 0.0)
    return np.trapezoid(q, s) / np.trapezoid(w, s)


_SL = {}
def slosh_fit(R_pb, ratio=2.0):
    """(s0, ds) that put the density peak at B/B_b = R_pb with peak/midplane = ratio."""
    key = (round(R_pb, 3), ratio)
    if key not in _SL:
        best = None
        rr = np.linspace(1, 1.8 * R_pb, 60)
        for s0 in np.linspace(0.75, 1.3, 23) / R_pb:
            for ds in np.geomspace(0.01, 0.3, 22) / R_pb * 2:
                y = np.array([slosh_shape(r, s0, ds) for r in rr])
                k = y.argmax()
                c = (rr[k] / R_pb - 1) ** 2 + (y[k] / ratio - 1) ** 2
                if best is None or c < best[0]: best = (c, s0, ds)
        _SL[key] = best[1:]
    return _SL[key]


def field(L, B_ch, B_b, B_o, f_b=0.5, q=2.0, n=241):
    """B(z) of the end cell: ln B parabolic (q=2) from the choke to b (z = f_b L) and from b to the outer mirror."""
    z = np.linspace(0, L, n)
    zb = f_b * L
    h1 = np.clip((zb - z) / zb, 0, 1) ** q
    h2 = np.clip((z - zb) / (L - zb), 0, 1) ** q
    return z, B_b * np.exp(np.log(B_ch / B_b) * h1 + np.log(B_o / B_b) * h2)


def flux(B_c, a, beta):
    """central-cell flux with beta0 = 1.5 <beta>, quartic pressure profile"""
    x = np.linspace(0, 1, 401)
    b0 = min(1.5 * beta, 0.999)
    return math.pi * a * a * B_c * np.trapezoid(np.sqrt(1 - b0 * (1 - x * x)), x), math.sqrt(1 - beta)


# ------------------------------------------------------------------ trapping of passing ions in the barrier
def nuD_i(W, n, mu=2.5):
    """Lorentz deflection rate (1/s) of an ion of energy W on ions of density n: n e^4 lnL/(4 pi eps0^2 m^2 v^3)."""
    m = mu * amu
    v = np.sqrt(2 * W * KEV / m)
    return n * e ** 4 * 20.0 / (4 * math.pi * eps0 ** 2 * m * m * v ** 3)


def trapping(z, B, phi, n_field, nc, Ti, flx, B_ch, ib, g, mu=2.5, nE=24, nm=140):
    """Bounce-averaged trapping of passing ions in the well between the choke and the plug (one end).
    At fixed total energy E (zero at the central cell) an ion passes iff M = mu_mag B_ch / E < 1. Pitch scattering gives
        d/dM [H df/dM] = nu_p tau_b f ,  H = M int dz (2 nuD W /(v B)) xi ,  tau_b = int dz/(v xi),
    f = f_Maxwell at M = 1 (mu in units E/B_ch), f -> 0 deep in the trapped region. The pump rate nu_p (uniform sink) is set so
    that n_trapped(b) = (g-1) n_pass(b). phi(z) = depth of the well in keV (>0). Returns I (1/s, one end, on-axis n), nu_p."""
    from scipy.linalg import solve_banded
    m = mu * amu
    t = np.linspace(0.06, 2.4, nE); E = t * t * Ti; dE = 2 * t * Ti * (t[1] - t[0])
    use = phi > -50 * Ti
    zz = z
    dz = np.gradient(zz)
    nuD = None
    data = []
    for k in range(nE):
        W = E[k] + phi                                              # local kinetic energy, keV
        Wb = W[ib]; mub = E[k] / B_ch; mumax = Wb / B[ib]
        x = np.concatenate([[0.0], np.geomspace(1e-5, 1 - 1e-6, nm)])
        M = mub + (mumax - mub) * x
        pos = W > 0.0
        Wp = np.where(pos, W, 1.0)
        v = np.sqrt(2 * Wp * KEV / m)
        nu = np.where(pos, nuD_i(Wp, n_field, mu), 0.0)
        Mh = 0.5 * (M[1:] + M[:-1])
        xi2 = 1 - Mh[:, None] * B[None, :] / Wp[None, :]
        H = Mh * np.sum(np.where(pos & (xi2 > 0), dz * 2 * nu * Wp / (v * B) * np.sqrt(np.maximum(xi2, 0)), 0), axis=1)
        xi2 = 1 - M[:, None] * B[None, :] / Wp[None, :]
        taub = np.sum(np.where(pos & (xi2 > 0), dz / (v * np.sqrt(np.maximum(xi2, 2e-3))), 0), axis=1)
        xib = np.sqrt(np.maximum(1 - M * B[ib] / Wb, 2e-3)); vb = v[ib]
        data.append((M, H, taub, B[ib] / (xib * vb)))
    fm = np.exp(-E / Ti)

    def solve(nup):
        I = 0.0; nt = 0.0
        for k in range(nE):
            M, H, taub, wb = data[k]
            dM = np.diff(M)
            c = H / dM                                              # flux coefficients at half points
            n = len(M) - 1                                          # unknowns 1..n (reflecting at the deep end)
            vol = np.empty(n); vol[:-1] = 0.5 * (dM[:-1] + dM[1:]); vol[-1] = 0.5 * dM[-1]
            ab = np.zeros((3, n)); rhs = np.zeros(n)
            ab[1] = c + np.append(c[1:], 0) + nup * taub[1:] * vol + 1e-300
            ab[0, 1:] = -c[1:]; ab[2, :-1] = -c[1:]
            rhs[0] = c[0]
            f = solve_banded((1, 1), ab, rhs)
            I += c[0] * (1 - f[0]) * fm[k] * dE[k]
            nt += np.trapezoid(wb * np.concatenate([[1.0], f]), M) * fm[k] * dE[k]
        return I, nt
    # d3v = 4 pi B dmu dE /(m^2 v_par) (both signs), f_M = nc (m/2 pi T)^1.5 e^-E/T ; E, mu in keV units
    pref = nc * (m / (2 * math.pi * Ti * KEV)) ** 1.5 * 4 * math.pi / m ** 2 * KEV ** 2
    npb = nc * n_pass(phi[ib] / Ti, B_ch / B[ib])
    lo, hi = -2.0, 6.0
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if solve(10 ** mid)[1] * pref > (g - 1) * npb: lo = mid
        else: hi = mid
    I, nt = solve(10 ** mid)
    # N = int A dz n ; A B = flux
    return I * pref * flx, 10 ** mid, nt * pref / npb


# ------------------------------------------------------------------ hot electrons
_K = None
def K_hot(R, f_cold, W):
    global _K
    if _K is None:
        d = json.load(open(os.path.join(RES, "hot_K.json")))
        from scipy.interpolate import RegularGridInterpolator
        a = np.array([r["K"] for r in d["rows"]]).reshape(len(d["R"]), len(d["f_cold"]), len(d["W_h"]))
        _K = (RegularGridInterpolator((np.log(d["R"]), np.log(d["f_cold"]), np.log(d["W_h"])), np.log(a)),
              (min(d["R"]), max(d["R"])), (min(d["f_cold"]), max(d["f_cold"])), (min(d["W_h"]), max(d["W_h"])))
    f, a, b, c = _K
    return float(np.exp(f([[math.log(np.clip(R, *a)), math.log(np.clip(f_cold, *b)), math.log(np.clip(W, *c))]]))[0])


def nuD_e(W, n_sc):
    g = 1 + W / MC2; u = math.sqrt(g * g - 1)
    return n_sc * e ** 4 * 20.0 / (4 * math.pi * eps0 ** 2 * me ** 2 * 2.99792458e8 ** 3) * g / u ** 3


def sync_e(W, B):
    """W per electron, mostly perpendicular, no reabsorption."""
    g = 1 + W / MC2
    return 1.59e-14 * B * B * (g * g - 1)


def press_e(W):
    """pressure per hot electron (J): p = n W (g+1)/(3 g); perpendicular value 1.5x/2 handled in beta by 1.0"""
    g = 1 + W / MC2
    return W * KEV * (g + 1) / (3 * g)


# ------------------------------------------------------------------ the end cell
def cohen_phic(Tec, phi_b, np_nb, nc_nb, R_pb, R_mb):
    """Cohen strong-ECRH relation."""
    y = 3 * math.sqrt(math.pi) / 4 * (R_pb - 1) / R_pb * np_nb * math.exp(min(phi_b / (Tec * (R_mb - 1)), 50))
    return Tec * (y ** (2 / 3) - math.log(nc_nb))


def plug(nc, Ti, Tec, phi_c, phi_b, np_nc, flx, B_ch, B_b, B_o, L, beta_p=0.3, R_pb=2.0, g=2.0, W_h=212., E_nb=340.,
         f_trap=None, f_b=0.5, mu=2.5, n_pump_A=0.0, full=False, sl_ratio=2.0, R_turn=1.1):
    """flx: central flux (Wb) at the limiter. nc on axis. Returns absorbed powers for both ends (W)."""
    dia = math.sqrt(1 - beta_p)
    z, Bv = field(L, B_ch, B_b, B_o, f_b)
    # diamagnetic depression follows the plug pressure: full at b, zero at the mirrors
    w = np.clip((np.log(B_ch / Bv)) / np.log(B_ch / B_b), 0, 1)
    B = Bv * (1 - (1 - dia) * w ** 4)
    A = flx / B
    ib = int(np.argmin(B)); Bb = B[ib]
    R_mb, R_ob = B_ch / Bb, B_o / Bb
    n_p = np_nc * nc
    s0, ds = slosh_fit(R_pb, sl_ratio)
    sl = np.array([slosh_shape(b / Bb, s0, ds) for b in B])
    nsb = n_p / sl_ratio
    ns = nsb * sl
    ns[(z < z[ib]) & (B / Bb > 1.5 * R_pb)] = 0.0
    # barrier midplane
    nb_star = nc * math.exp(-phi_b / Tec)
    npb = nc * n_pass(phi_b / Ti, R_mb)
    nib = g * npb + nsb
    nhb = nib - nb_star
    if nhb <= 0:
        return dict(ok=False, why="no hot electrons needed (phi_b too small)")
    R_h = min(R_mb, R_ob)
    R_t = R_turn * R_pb                                   # hot electrons are heated at b and turn near the plug point
    hs = np.sqrt(np.maximum(1 - B / Bb / R_t, 0)) / math.sqrt(1 - 1 / R_t)
    # potential and passing/trapped ions from the choke to b (quasi-neutral), mirrored towards the plug side
    phi = np.zeros_like(z); npz = np.zeros_like(z)
    idx = np.arange(0, ib + 1, 4)
    if idx[-1] != ib: idx = np.append(idx, ib)
    for i in idx:
        R = B_ch / B[i]
        def q(ph):
            return g * nc * n_pass(ph / Ti, R) + ns[i] - nc * math.exp(-ph / Tec) - nhb * hs[i]
        try:
            if R < 1.2: raise ValueError
            phi[i] = brentq(q, 0.0, 1.5 * phi_b)
        except ValueError:
            # near the choke the trapped population vanishes: interpolate the well with ln B
            phi[i] = phi_b * (math.log(max(R, 1.0)) / math.log(R_mb)) ** 2
        npz[i] = nc * n_pass(phi[i] / Ti, R)
    for arr in (phi, npz):
        arr[:ib + 1] = np.interp(z[:ib + 1], z[idx], arr[idx])
    for i in range(ib + 1, len(z)):                        # beyond b: climb to +phi_c at B = R_pb B_b
        x = min((B[i] / Bb - 1) / (R_pb - 1), 1.0)
        phi[i] = phi_b - (phi_b + phi_c) * math.sin(0.5 * math.pi * x)
        if phi[i] > 0:
            npz[i] = nc * n_pass(phi[i] / Ti, B_ch / B[i])
    I1, nup, _ = trapping(z, B, phi, np.maximum(g * npz, 0) + ns, nc, Ti, flx, B_ch, ib, g, mu)
    I_trap = 2 * P2 * I1                                   # particles/s, both ends
    ne = g * npz + ns
    # hot electrons
    nh = nhb * hs
    nh = np.minimum(nh, ne)
    fcold = max((ne[ib] - nhb) / ne[ib], 0.01)
    K = K_hot(R_h, fcold, W_h)
    Nh2 = 2 * np.trapezoid(nh * (2 * ne) * A, z) * P2
    P_hcol = K * W_h * KEV * nuD_e(W_h, 1.0) * Nh2
    Nh = 2 * np.trapezoid(nh * A, z) * P1
    P_sync = 2 * np.trapezoid(nh * sync_e(W_h, B) * A, z) * P1
    # plug (warm) electrons: Maxwellian in the well phi_b + phi_c
    Phi = phi_b + phi_c
    y = n_p / nb_star * math.sqrt(Tec)
    f = lambda T: T * math.log(y / math.sqrt(T)) - Phi
    Tm = y * y / math.e
    Tw = Pa = None
    if Tm > Tec and f(Tm) > 0:
        Tw = brentq(f, 1e-6 * Tm if f(1e-6 * Tm) < 0 else 1e-9 * Tm, Tm)
    if Tw is not None:
        Tw = max(Tw, Tec)
        sel = (z > z[ib]) & (B / Bb > 0.6 * R_pb + 0.4) & (ns > 0.5 * n_p)
        Va = np.trapezoid(np.where(sel, A, 0), z)
        tau = past_tau(float(tau_e(n_p, Tw)), Phi / Tw, R_pb)
        Pa = 2 * P2 * Va * n_p * (Phi + 1.5 * Tw - 1.5 * Tec) * KEV / tau
    # sloshing ions
    Nsz = ns * A
    Vn = 2 * P2 * np.trapezoid(ns * ne * A, z)
    Vs = 2 * P1 * np.trapezoid(Nsz, z)
    Rsl = max(B_o / (Bb * R_pb), 1.05) * R_pb
    ntau_sc = 2.4e10 * 1e6 * E_nb ** 1.5 * math.log10(Rsl) * math.sqrt(mu / 2.0)     # m^-3 s
    Te_eff = Tec if Tw is None else Tw
    # electron drag: cold electrons at b, warm ones at a, hot ones negligible
    tse_c = float(tau_slow_e(1.0, Tec, mu) if False else 6.27e14 * mu * (Tec * 1e3) ** 1.5 / 20.0)        # n tau
    tse_w = 6.27e14 * mu * (Te_eff * 1e3) ** 1.5 / 20.0
    P_nb = E_nb * KEV * Vn * (1 / ntau_sc + 1 / tse_w) + E_nb * KEV * nsb * nb_star * 2 * P2 * np.trapezoid(sl * A, z) / tse_c
    beta_calc = P1 * (nhb * press_e(W_h) * 1.3 + nsb * 0.6 * E_nb * KEV + g * npb * Ti * KEV) / (B_b ** 2 / (2 * mu0))
    c = cohen_phic(Tec, phi_b, n_p / nb_star, nc / nb_star, R_pb, R_mb)
    out = dict(ok=Pa is not None, R_mb=R_mb, R_ob=R_ob, n_p=n_p, nb_star=nb_star, npass_b=npb, n_hot_b=nhb, n_i_b=nib,
               I_trap_A=I_trap * e, nu_pump=nup, K=K, P_hot=P_hcol + P_sync, P_hot_coll=P_hcol, P_hot_sync=P_sync,
               T_warm=Tw, P_warm=Pa, P_nb_abs=P_nb, beta_p_calc=beta_calc, phi_c_cohen=c,
               N_hot=Nh, E_hot_J=Nh * W_h * KEV, A_b=A[ib], V_end=np.trapezoid(A, z), N_slosh=Vs)
    if Pa is not None:
        out["P_abs"] = P_hcol + P_sync + Pa + P_nb
    if full:
        out["profile"] = dict(z=z, B=B, phi=-phi, n_pass=npz, n_slosh=ns, n_hot=nh, n_i=ne)
    return out
