"""W6 deep, part (b): 2-D Darcy-Brinkman porous-MHD model of the capillary return in the front heat pipes.

Plane (s, x): s runs along the pipe from the mid-span symmetry plane (s = 0) through the evaporator
(0.65 m), the adiabatic wall crossing (0.10 m) and the condenser in the port gap (0.10 m); x is the
radial depth from the plasma-facing wall.  One pipe end is modelled; the other end is its mirror.

Liquid momentum, per unit wick (pore + matrix) area, Darcy velocity v = (u, w):
    M v = -grad p + mu_e lap v + rho g sin(tilt) e_s
    M   = (mu / K) * darcy_factor * I + sigma * (|B|^2 I - B B)          (porous-MHD drag tensor)
Continuity:  div(rho f_w(x) v) = -mdot'''(s, x)   (evaporation sink in the evaporator, condensation
source spread over the condenser), walls impermeable, free slip (or no slip for the check).
  - Darcy: Darcy (1856); Brinkman (1949) Appl. Sci. Res. A1, 27, effective viscosity mu_e = mu / porosity
    [extrapolated: Brinkman's mu_e for screens is uncertain by ~x2, irrelevant here because K/H^2 ~ 1e-8].
  - MHD drag sigma*(|B|^2 I - BB) v: local Ohm's law with the electric field shorted by a well-
    conducting matrix, i.e. the conducting-wall limit dp/dx = sigma u B_perp^2 of Mueller and Buehler,
    Magnetofluiddynamics in Channels and Containers (Springer 2001), ch. 6 [extrapolated to wicks; it
    is an upper bound on the drag, see sigma_factor].
Margin = capillary head 2 gamma / r_c over the liquid pressure span (max p - min p).  The vapour
pressure drop is neglected (Mach < 0.05, checked below) as in model.py.

Discretisation: MAC staggered grid, p at cells, u and w on faces, second order, one sparse direct
solve (scipy SuperLU) of the full velocity-pressure saddle system; the drag tensor's off-diagonal
term uses the 4-face average.  200 x 200 cells for every production case.

Checks (run `python wick2d.py check`): (1) Brinkman channel against the analytic cosh profile,
(2) manufactured solution with a full anisotropic tensor (2nd-order convergence), (3) uniform-
heating limit against the 1-D budget model.wick_return.

Run: python research/invent/w6-field-aligned-heatpipe/deep/wick2d.py [check|run]   -> results/wick2d.json
"""
import importlib.util
import json
import math
import os
import sys
import time

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

HERE = os.path.dirname(os.path.abspath(__file__))
W6 = os.path.dirname(HERE)
_spec = importlib.util.spec_from_file_location("w6refute", os.path.join(W6, "refute.py"))
r = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r)
m = r.m

N = 200                       # grid cells per direction for production cases
L_TOR = 2 * math.pi * (m.R0 + m.A_MIN + 0.05 + m.T_BZ / 2) / m.N_PORTS * (1 - m.F_PORT) / 2   # 0.65 m
L_S = L_TOR + m.L_ADIA + m.L_COND
R_EFF = m.A_MIN * math.sqrt((1 + m.KAPPA ** 2) / 2)
L_POL = math.pi * R_EFF       # poloidal width of one outboard bank, as in model.py / refute.py
H_PLATE = 0.05                # radial depth of one plate pipe [invented; README step 6 asks <= 1 cm Li layers,
                              # a 5 cm pipe holds wick + 1 cm films + vapour gap]
X_SURF = 0.01                 # surface heat enters the first 1 cm behind the TZM wall [invented]
EPS_WICK = 0.6                # screen-wick porosity, Faghri (1995) Heat Pipe Science and Technology, ch. 3
                              # table 3.1 range 0.6-0.7 [extrapolated]
PORE_DARCY = 1.35             # pore-scale MHD on the Darcy term, refute.py / critique C6 [invented]


# ----------------------------------------------------------------------------------------------------
# solver
# ----------------------------------------------------------------------------------------------------
def solve(Ls, H, Ns, Nx, Mss, Mxx, Msx, mu_e, fw, src, rho, gsin=0.0, wall="slip", fs=None, fx=None):
    """MAC solve.  Mss/Mxx/Msx/fw: arrays over the Nx cell rows (x-dependent drag and wick share).
    src: (Ns, Nx) liquid removed per unit volume [kg/m3/s], must sum to zero.  fs/fx: optional body-force
    arrays on u faces (Ns-1, Nx) and w faces (Ns, Nx-1) (for the manufactured-solution check)."""
    ds, dx = Ls / Ns, H / Nx
    Mss, Mxx, Msx, fw = (np.broadcast_to(np.asarray(a, float), (Nx,)) for a in (Mss, Mxx, Msx, fw))
    nu, nw, npc = (Ns - 1) * Nx, Ns * (Nx - 1), Ns * Nx
    U = lambda i, j: (i - 1) * Nx + j
    W = lambda i, j: nu + i * (Nx - 1) + (j - 1)
    P = lambda i, j: nu + nw + i * Nx + j
    rows, cols, vals = [], [], []
    b = np.zeros(nu + nw + npc)

    def add(rw, c, v):
        rows.append(rw); cols.append(c); vals.append(v)

    cx = 1.0 if wall == "slip" else 3.0      # ghost-node weight at the x walls (slip: du/dx=0, no slip: u=0)
    sc = 1.0 / max(float(Mss.max()), float(Mxx.max()))      # row scaling of the momentum equations
    for i in range(1, Ns):
        for j in range(Nx):
            k = U(i, j)
            diag = Mss[j]
            if mu_e:
                diag += mu_e * 2 / ds ** 2
                for ii in (i - 1, i + 1):
                    if 1 <= ii <= Ns - 1:
                        add(k, U(ii, j), -mu_e / ds ** 2 * sc)
                for jj in (j - 1, j + 1):
                    if 0 <= jj < Nx:
                        add(k, U(i, jj), -mu_e / dx ** 2 * sc)
                        diag += mu_e / dx ** 2
                    else:                               # ghost: slip u_g = u (adds 0), no slip u_g = -u (adds 2)
                        diag += mu_e / dx ** 2 * (cx - 1.0)
            add(k, k, diag * sc)
            if Msx[j]:
                for ii in (i - 1, i):
                    for jj in (j, j + 1):
                        if 1 <= jj <= Nx - 1:
                            add(k, W(ii, jj), 0.25 * Msx[j] * sc)
            add(k, P(i, j), sc / ds)
            add(k, P(i - 1, j), -sc / ds)
            b[k] = (rho * gsin + (fs[i - 1, j] if fs is not None else 0.0)) * sc
    for i in range(Ns):
        for j in range(1, Nx):
            k = W(i, j)
            Mf = 0.5 * (Mxx[j - 1] + Mxx[j])
            Mo = 0.5 * (Msx[j - 1] + Msx[j])
            diag = Mf
            if mu_e:
                diag += mu_e * 2 / dx ** 2
                for jj in (j - 1, j + 1):
                    if 1 <= jj <= Nx - 1:
                        add(k, W(i, jj), -mu_e / dx ** 2 * sc)
                for ii in (i - 1, i + 1):
                    if 0 <= ii < Ns:
                        add(k, W(ii, j), -mu_e / ds ** 2 * sc)
                        diag += mu_e / ds ** 2
            add(k, k, diag * sc)
            if Mo:
                for ii in (i, i + 1):
                    for jj in (j - 1, j):
                        if 1 <= ii <= Ns - 1:
                            add(k, U(ii, jj), 0.25 * Mo * sc)
            add(k, P(i, j), sc / dx)
            add(k, P(i, j - 1), -sc / dx)
            b[k] = (fx[i, j - 1] if fx is not None else 0.0) * sc
    fwf = np.concatenate([[fw[0]], 0.5 * (fw[1:] + fw[:-1]), [fw[-1]]])
    cs = 1.0 / (rho * float(fw.max()) / min(ds, dx))
    for i in range(Ns):
        for j in range(Nx):
            k = P(i, j)
            if i == 0 and j == 0:
                add(k, k, 1.0)
                continue
            if i + 1 <= Ns - 1:
                add(k, U(i + 1, j), rho * fw[j] / ds * cs)
            if i >= 1:
                add(k, U(i, j), -rho * fw[j] / ds * cs)
            if j + 1 <= Nx - 1:
                add(k, W(i, j + 1), rho * fwf[j + 1] / dx * cs)
            if j >= 1:
                add(k, W(i, j), -rho * fwf[j] / dx * cs)
            b[k] = -src[i, j] * cs
    A = sp.csc_matrix((vals, (rows, cols)), shape=(nu + nw + npc,) * 2)
    x = spla.spsolve(A, b)
    res = np.linalg.norm(A @ x - b) / max(np.linalg.norm(b), 1e-300)
    u = np.zeros((Ns + 1, Nx)); u[1:Ns] = x[:nu].reshape(Ns - 1, Nx)
    w = np.zeros((Ns, Nx + 1)); w[:, 1:Nx] = x[nu:nu + nw].reshape(Ns, Nx - 1)
    p = x[nu + nw:].reshape(Ns, Nx)
    return dict(u=u, w=w, p=p, res=res, ds=ds, dx=dx)


# ----------------------------------------------------------------------------------------------------
# validation
# ----------------------------------------------------------------------------------------------------
def check_brinkman(Nx):
    """Fully developed Brinkman channel between no-slip walls: u = G/M (1 - cosh(y/l)/cosh(H/2l)),
    l = sqrt(mu_e/M) (Nield and Bejan, Convection in Porous Media, 5th ed. 2017, sec. 2.2 / eq. 2.15-type
    solution).  Flow injected over the first 15 % of s, removed over the last 15 %; compare the
    pressure gradient and profile at mid-length with the analytic solution for the same flow rate."""
    Ls, H, Ns = 1.0, 0.1, 60
    Mval, l = 1.0, 0.01
    mu_e = Mval * l ** 2
    rho, fw, Q = 1.0, 1.0, 1.0           # Q volume flow per unit width
    src = np.zeros((Ns, Nx))
    n15 = int(0.15 * Ns)
    ds, dx = Ls / Ns, H / Nx
    src[:n15] = -Q / (n15 * ds * H)       # injection (negative removal)
    src[-n15:] = Q / (n15 * ds * H)
    s = solve(Ls, H, Ns, Nx, Mval, Mval, 0.0, mu_e, fw, src, rho, wall="noslip")
    G_an = Q * Mval / (H - 2 * l * math.tanh(H / (2 * l)))
    im = Ns // 2
    G_num = -(s["p"][im, :].mean() - s["p"][im - 1, :].mean()) / ds
    y = (np.arange(Nx) + 0.5) * dx - H / 2
    u_an = G_an / Mval * (1 - np.cosh(y / l) / math.cosh(H / (2 * l)))
    err = np.abs(s["u"][im] - u_an).max() / u_an.max()
    # Darcy-only comparison: same channel, no Brinkman term -> G = Q M / H
    return dict(Nx=Nx, G_num=G_num, G_an=G_an, G_rel_err=G_num / G_an - 1, u_max_rel_err=float(err),
                G_darcy=Q * Mval / H, res=s["res"])


def check_mms(n):
    """Manufactured solution with a full (off-diagonal) drag tensor and Brinkman term, slip walls."""
    Ls, H = 1.0, 0.5
    Mss, Mxx, Msx, mu_e, rho, fw = 1.0, 27.0, -4.0, 0.01, 1.0, 1.0
    Ns, Nx = n, n
    ds, dx = Ls / Ns, H / Nx
    a, c = math.pi / Ls, math.pi / H
    k2 = a * a + c * c
    # u faces
    su = np.arange(1, Ns) * ds; xu = (np.arange(Nx) + 0.5) * dx
    Su, Xu = np.meshgrid(su, xu, indexing="ij")
    # w faces
    sw = (np.arange(Ns) + 0.5) * ds; xw = np.arange(1, Nx) * dx
    Sw, Xw = np.meshgrid(sw, xw, indexing="ij")
    ue = lambda S, X: np.sin(a * S) * np.cos(c * X)
    we = lambda S, X: 0.5 * np.cos(a * S) * np.sin(c * X)
    pe = lambda S, X: np.cos(a * S) * np.cos(c * X)
    fs = Mss * ue(Su, Xu) + Msx * we(Su, Xu) - a * np.sin(a * Su) * np.cos(c * Xu) + mu_e * k2 * ue(Su, Xu)
    fx = Mxx * we(Sw, Xw) + Msx * ue(Sw, Xw) - c * np.cos(a * Sw) * np.sin(c * Xw) + mu_e * k2 * we(Sw, Xw)
    sc_, xc_ = (np.arange(Ns) + 0.5) * ds, (np.arange(Nx) + 0.5) * dx
    Sc, Xc = np.meshgrid(sc_, xc_, indexing="ij")
    div = a * np.cos(a * Sc) * np.cos(c * Xc) + 0.5 * c * np.cos(a * Sc) * np.cos(c * Xc)
    src = -rho * fw * div
    src -= src.mean()
    s = solve(Ls, H, Ns, Nx, Mss, Mxx, Msx, mu_e, fw, src, rho, fs=fs, fx=fx)
    p = s["p"] - s["p"].mean()
    pex = pe(Sc, Xc) - pe(Sc, Xc).mean()
    return dict(n=n, err_p=float(np.abs(p - pex).max()), err_u=float(np.abs(s["u"][1:Ns] - ue(Su, Xu)).max()),
                err_w=float(np.abs(s["w"][:, 1:Nx] - we(Sw, Xw)).max()), res=s["res"])


# ----------------------------------------------------------------------------------------------------
# physics set-up
# ----------------------------------------------------------------------------------------------------
def field(x):
    """B_t and B_p at depth x [m] behind the 6 mm W/TZM wall of the outboard bank (as model.py)."""
    R = m.R0 + m.A_MIN + 0.05 + 0.006 + x
    Bt = m.B0 * m.R0 / R
    Bp = m.MU0 * m.IP / (2 * math.pi * R_EFF) * (m.A_MIN / (m.A_MIN + 0.05 + 0.006 + x))
    return Bt, Bp


def drag(x, T, K, routing, delta, darcy_factor=1.0, sigma_factor=1.0):
    """Drag tensor entries (Mss, Mxx, Msx) on cell rows x for a routing."""
    p = m.li_props(T)
    Bt, Bp = field(np.asarray(x, float))
    Bm = np.hypot(Bt, Bp)
    if routing == "toroidal":                 # pipe along e_phi: B_s = B_t, B_y = B_p (out of plane)
        Bs, Bx, By = Bt, 0 * Bt, Bp
    elif routing == "helix_in":               # along the field line, misaligned within the wall surface
        Bs, Bx, By = Bm * math.cos(delta), 0 * Bm, Bm * math.sin(delta)
    elif routing == "helix_out":              # misaligned out of the wall surface (field-line incidence)
        Bs, Bx, By = Bm * math.cos(delta), Bm * math.sin(delta), 0 * Bm
    elif routing == "nofield":
        Bs = Bx = By = 0 * Bt
    else:
        raise ValueError(routing)
    sig = p["sigma_e"] * sigma_factor
    d = p["mu_l"] / K * darcy_factor
    return d + sig * (Bx ** 2 + By ** 2), d + sig * (Bs ** 2 + By ** 2), -sig * Bs * Bx


def heat_inputs(f_cov, f_surf, case="li90_hp100_f50", lam=None, armour_frac=None):
    """Hot heat collected by the outboard heat-pipe banks [MW], split nuclear-in-depth vs surface.
    Ledger chain of refute.py (P_n from the ledger, M scaled to ARC's 1.2, P_SURF = surface heat)."""
    P_n = r.lg.evaluate(r.lg.arc_reference())["P_n"]
    hot_rel, _ = m.hot_split(r.HP[case])
    P_nuc = f_cov * 1.2 * hot_rel / r.M_REF * P_n
    h = r.HP[case]["heat_MeV_by_cell"]
    if armour_frac is None:
        armour_frac = (h["armour"] + h["fw"]) / (h["armour"] + h["fw"] + h["bz"])
    return dict(P_n=P_n, P_nuc=P_nuc, P_surf=f_surf * r.P_SURF, armour_frac=armour_frac,
                lam=m.LAMBDA_H if lam is None else lam)


def source(H, x0, Ns, Nx, Q_end_per_width, nuc_share, lam, T, uniform=False):
    """Evaporation/condensation field for a pipe spanning depth [x0, x0+H] (per unit poloidal width).
    Q_end_per_width: dict(nuc=W/m of bank-depth nuclear heat (whole 1 m bank), surf=W/m surface+armour).
    Nuclear heat ~ exp(-x/lam) over the bank depth T_BZ; surface heat uniform over the first X_SURF."""
    p = m.li_props(T)
    ds, dx = L_S / Ns, H / Nx
    xc = x0 + (np.arange(Nx) + 0.5) * dx
    norm = lam * (1 - math.exp(-m.T_BZ / lam))
    if uniform:
        qx = np.full(Nx, (Q_end_per_width["nuc"] + Q_end_per_width["surf"]) / m.T_BZ)
    else:
        lo, hi = xc - dx / 2, xc + dx / 2
        qx = Q_end_per_width["nuc"] * lam * (np.exp(-lo / lam) - np.exp(-hi / lam)) / norm / dx
        surf = np.clip(np.minimum(hi, X_SURF) - np.maximum(lo, 0.0), 0, None) / X_SURF
        qx = qx + Q_end_per_width["surf"] * surf / dx                         # W/m^2 per unit width... per depth
    sc_ = (np.arange(Ns) + 0.5) * ds
    evap = (sc_ < L_TOR).astype(float)
    cond = (sc_ >= L_TOR + m.L_ADIA).astype(float)
    S = np.outer(evap / L_TOR, qx / p["h_fg"])           # kg/m3/s
    total = S.sum() * ds * dx
    # condensate returns over the whole wick depth at the condenser (condenser wall spans the pipe)
    C = np.outer(cond, np.ones(Nx))
    C *= total / (C.sum() * ds * dx)
    return S - C, float(total * p["h_fg"])


def run_case(H, x0, Q_w, T, K, r_c, routing, delta, fw, Ns=N, Nx=N, darcy_factor=1.0, sigma_factor=1.0,
             tilt=0.0, uniform=False, lam=m.LAMBDA_H, mu_e=True):
    p = m.li_props(T)
    xc = x0 + (np.arange(Nx) + 0.5) * H / Nx
    Mss, Mxx, Msx = drag(xc, T, K, routing, delta, darcy_factor, sigma_factor)
    src, Qin = source(H, x0, Ns, Nx, Q_w, None, lam, T, uniform)
    mue = p["mu_l"] / EPS_WICK if mu_e else 0.0
    t0 = time.time()
    s = solve(L_S, H, Ns, Nx, Mss, Mxx, Msx, mue, fw, src, p["rho_l"], gsin=G * math.sin(tilt))
    cap = 2 * p["gamma"] / r_c
    span = float(s["p"].max() - s["p"].min())
    # where the deepest suction sits, and how much liquid crosses depth
    i0, j0 = np.unravel_index(np.argmin(s["p"]), s["p"].shape)
    cross = float(np.abs(s["w"]).max() * p["rho_l"])
    return dict(margin=cap / span, span=span, cap=cap, Q_in_W_per_m=Qin, x_min_p=float(xc[j0]),
                s_min_p=float((i0 + 0.5) * L_S / Ns), w_max_kg_m2s=cross,
                u_max_kg_m2s=float(np.abs(s["u"]).max() * p["rho_l"]), res=float(s["res"]),
                wall_s=time.time() - t0, p=s["p"])


G = m.G


def per_width(hi):
    """Per pipe end, per unit poloidal width [W/m]: nuclear (whole bank depth) and surface parts."""
    k = 2 * m.N_PORTS * L_POL
    return dict(nuc=hi["P_nuc"] * (1 - hi["armour_frac"]) * 1e6 / k,
                surf=(hi["P_surf"] + hi["P_nuc"] * hi["armour_frac"]) * 1e6 / k)


def vapour(Q_w_plate, H, f_vap, T, r_c):
    v = m.vapour_limits(Q_w_plate, f_vap * H, T, r_c)       # per unit width: area = f_vap * H
    return dict(q=v["q"], q_sonic=v["q_sonic"], q_ent=v["q_ent"], mach=v["mach"])


def plate_heat(Q_w, x0, H, lam):
    norm = lam * (1 - math.exp(-m.T_BZ / lam))
    nuc = Q_w["nuc"] * lam * (math.exp(-x0 / lam) - math.exp(-(x0 + H) / lam)) / norm
    surf = Q_w["surf"] * max(0.0, min(x0 + H, X_SURF) - max(x0, 0.0)) / X_SURF
    return nuc + surf


# ----------------------------------------------------------------------------------------------------
def main_check():
    out = {}
    print("== check 1: Brinkman channel (no-slip walls) vs analytic ==")
    out["brinkman"] = [check_brinkman(n) for n in (20, 40, 80, 160)]
    for c in out["brinkman"]:
        print(f"  Nx {c['Nx']:4d}  G_num/G_an - 1 = {c['G_rel_err']:+.2e}   max|u-u_an|/u_max = {c['u_max_rel_err']:.2e}"
              f"   (Darcy-only G would be {c['G_darcy'] / c['G_an'] - 1:+.2%} off)   res {c['res']:.1e}")
    print("== check 2: manufactured solution, full tensor (Mss 1, Mxx 27, Msx -4) + Brinkman ==")
    out["mms"] = [check_mms(n) for n in (25, 50, 100, 200)]
    for a, c in zip([None] + out["mms"][:-1], out["mms"]):
        rate = "" if a is None else f"  order p {math.log2(a['err_p'] / c['err_p']):.2f} u {math.log2(a['err_u'] / c['err_u']):.2f}"
        print(f"  n {c['n']:4d}  err p {c['err_p']:.2e}  u {c['err_u']:.2e}  w {c['err_w']:.2e}{rate}")
    print("== check 3: uniform heating, 1-D limit vs model.wick_return ==")
    pt = m.POINTS["nominal"]
    hi = heat_inputs(pt["f_cov"], pt["f_surf"])
    Q_w = per_width(hi)
    Q_end = (hi["P_nuc"] + hi["P_surf"]) * 1e6 / (2 * m.N_PORTS)
    _, Bp_mid = field(m.T_BZ / 2 - 0.006)
    L_eff = m.L_ADIA + (L_TOR + m.L_COND) / 2
    w1 = m.wick_return(Q_end, L_POL * m.T_BZ, L_eff, pt["T"], Bp_mid, m.F_WICK, pt["r_c"], pt["K"], 0.0)
    # same physics in 2-D: uniform heat, B fixed at bank middle -> use a 'toroidal' run on a 1 m bank
    res = {}
    for n in (50, 100, 200):
        p = m.li_props(pt["T"])
        Ns = Nx = n
        src, Qin = source(m.T_BZ, 0.0, Ns, Nx, Q_w, None, m.LAMBDA_H, pt["T"], uniform=True)
        Mss, Mxx, Msx = drag(np.full(Nx, m.T_BZ / 2 - 0.006), pt["T"], pt["K"], "toroidal", 0.0)
        s = solve(L_S, m.T_BZ, Ns, Nx, Mss, Mxx, Msx, 0.0, m.F_WICK, src, p["rho_l"])
        span = s["p"].max() - s["p"].min()
        res[n] = dict(margin=w1["dp_cap"] / span, span=float(span))
        print(f"  n {n:4d}: 2-D span {span:8.1f} Pa, margin {w1['dp_cap'] / span:.4f}   1-D model: "
              f"{w1['dp_darcy'] + w1['dp_mhd']:8.1f} Pa, margin {w1['margin']:.4f}")
    out["uniform_1d"] = dict(model_margin=w1["margin"], model_dp=w1["dp_darcy"] + w1["dp_mhd"],
                             grid={str(k): v for k, v in res.items()})
    return out


SECTOR_CASE = "hp100_gapFLiBe"     # claim layout: 1.0 m bank, port gap with FLiBe behind 40 cm


def lam_from_sector(case=SECTOR_CASE):
    """e-fold depth of the bank heating from the OpenMC sector sub-layer tallies, if the run exists."""
    f = os.path.join(HERE, "results", case + ".json")
    if not os.path.exists(f):
        return None
    d = json.load(open(f))
    xs, qs = [], []
    for name, c in d["cells"].items():
        if "bz_" in name and not name.startswith("gap"):
            a, bb = name.split("bz_")[1].split("_")[:2]
            a, bb = int(a) / 100, int(bb) / 100
            xs.append((a, bb)); qs.append(c["heating"][0] / (bb - a))
    order = np.argsort([a for a, _ in xs])
    xm = np.array([0.5 * (xs[k][0] + xs[k][1]) for k in order]); qd = np.array([qs[k] for k in order])
    sl = np.polyfit(xm, np.log(qd), 1)
    # ledger-scaled hot heat of the whole sector bank (same normalisation as ledger_rerun.py):
    # ARC sector total (coil excluded) <-> ledger M_n 1.2
    ref = os.path.join(HERE, "results", "arc_ref.json")
    hot = None
    if os.path.exists(ref):
        a_ = json.load(open(ref))
        E_ref = sum(v["heat_MeV"] for k, v in a_["groups"].items() if k != "coil")
        g = d["groups"]
        e_fw = g.get("hp_fw", {}).get("heat_MeV", 0.0)
        e_bz = g.get("hp_front", {}).get("heat_MeV", 0.0) + g.get("hp_rest", {}).get("heat_MeV", 0.0)
        hot = dict(scale=1.2 / E_ref, E_ref=E_ref, e_fw=e_fw, e_bz=e_bz)
    return dict(lam=-1 / sl[0], x=xm.tolist(), q_per_m=qd.tolist(), case=case, hot=hot)


def main_run():
    out = dict(check=main_check())
    sect = lam_from_sector()
    lam = sect["lam"] if sect else m.LAMBDA_H
    out["lambda_source"] = f"OpenMC sector {SECTOR_CASE} fit" if sect else "LAMBDA_H 0.20 m [invented]"
    out["lambda_m"] = lam
    out["sector_profile"] = sect
    pts = {"claim (f_cov 0.50, f_surf 0.15)": dict(m.POINTS["nominal"], f_cov=0.50, f_surf=0.15),
           "proposer nominal (0.52, 0.25)": dict(m.POINTS["nominal"])}
    if sect and sect["hot"]:
        pts["sector " + sect["case"] + " (f_surf 0.15)"] = dict(m.POINTS["nominal"], f_surf=0.15, sector=sect["hot"])
    out["points"] = {}
    for lab, pt in pts.items():
        T, K, r_c = pt["T"], pt["K"], pt["r_c"]
        hi = heat_inputs(pt["f_cov"], pt["f_surf"], lam=lam)
        if "sector" in pt:     # nuclear heat on the bank straight from the 3-D sector tallies
            h = pt["sector"]
            hi["P_nuc"] = h["scale"] * (h["e_fw"] + h["e_bz"]) * hi["P_n"]
            hi["armour_frac"] = h["e_fw"] / (h["e_fw"] + h["e_bz"])
        Q_w = per_width(hi)
        tilt = math.atan(field(0.0)[1] / field(0.0)[0])
        P = dict(heat=hi, Q_w=Q_w, cases={})
        print(f"\n== {lab}: P_nuc {hi['P_nuc']:.0f} MW, P_surf {hi['P_surf']:.0f} MW, lambda {lam:.3f} m;"
              f" per end per m of poloidal width: nuclear {Q_w['nuc'] / 1e3:.1f} kW/m, surface {Q_w['surf'] / 1e3:.1f} kW/m")
        runs = [
            ("bank 1 m, uniform heat (1-D model check)", dict(H=m.T_BZ, x0=0, routing="toroidal", uniform=True)),
            ("bank 1 m connected wick, exp heat, toroidal", dict(H=m.T_BZ, x0=0, routing="toroidal")),
            ("bank 1 m connected wick, exp heat, no field", dict(H=m.T_BZ, x0=0, routing="nofield")),
            ("bank 1 m connected wick, exp heat, toroidal, sigma x0.5", dict(H=m.T_BZ, x0=0, routing="toroidal",
                                                                              sigma_factor=0.5)),
            ("front plate 5 cm, toroidal", dict(H=H_PLATE, x0=0, routing="toroidal")),
            ("front plate 5 cm, toroidal, pore MHD Darcy x1.35", dict(H=H_PLATE, x0=0, routing="toroidal",
                                                                       darcy_factor=PORE_DARCY)),
            ("front plate 5 cm, helix in-surface delta", dict(H=H_PLATE, x0=0, routing="helix_in", tilt=tilt)),
            ("front plate 5 cm, helix out-of-surface delta", dict(H=H_PLATE, x0=0, routing="helix_out", tilt=tilt)),
            ("front plate 5 cm, helix out-of-surface delta, pore x1.35", dict(H=H_PLATE, x0=0, routing="helix_out",
                                                                               tilt=tilt, darcy_factor=PORE_DARCY)),
            ("front plate 5 cm, helix out-of-surface delta 0.08", dict(H=H_PLATE, x0=0, routing="helix_out",
                                                                        tilt=tilt, delta=0.08)),
            ("front plate 2 cm, toroidal", dict(H=0.02, x0=0, routing="toroidal")),
            ("front plate 10 cm, toroidal", dict(H=0.10, x0=0, routing="toroidal")),
            ("front plate 20 cm, toroidal", dict(H=0.20, x0=0, routing="toroidal")),
        ]
        for name, kw in runs:
            kw = dict(kw)
            kw.setdefault("delta", pt["delta"])
            res = run_case(Q_w=Q_w, T=T, K=K, r_c=r_c, fw=m.F_WICK, lam=lam, **kw)
            res.pop("p")
            P["cases"][name] = res
            print(f"  {name:58s} margin {res['margin']:6.3f}  span {res['span']:8.0f} Pa  heat {res['Q_in_W_per_m'] / 1e3:6.1f} kW/m"
                  f"  min p at x {res['x_min_p'] * 100:5.1f} cm  cross-depth flux {res['w_max_kg_m2s']:.3f} kg/m2/s"
                  f"  ({res['wall_s']:.0f} s, res {res['res']:.0e})")
        # layer-by-layer grading: plates of H_PLATE, wick share needed for margin >= 1.5 with pore MHD x1.35
        # and helix out-of-surface delta (the governing case).  Gravity does not scale with f_w.
        target = 1.5
        grad = []
        p_ = m.li_props(T)
        for k in range(int(round(m.T_BZ / H_PLATE))):
            x0 = k * H_PLATE
            base = run_case(H=H_PLATE, x0=x0, Q_w=Q_w, T=T, K=K, r_c=r_c, routing="helix_out", delta=pt["delta"],
                            fw=m.F_WICK, tilt=tilt, darcy_factor=PORE_DARCY, lam=lam, Ns=100, Nx=50)
            nograv = run_case(H=H_PLATE, x0=x0, Q_w=Q_w, T=T, K=K, r_c=r_c, routing="helix_out", delta=pt["delta"],
                              fw=m.F_WICK, tilt=0.0, darcy_factor=PORE_DARCY, lam=lam, Ns=100, Nx=50)
            dp_grav = base["span"] - nograv["span"]
            flow = nograv["span"]
            avail = base["cap"] / target - dp_grav
            fw_req = max(m.F_WICK, m.F_WICK * flow / avail) if avail > 0 else float("inf")
            grad.append(dict(x0=x0, heat_W_per_m=plate_heat(Q_w, x0, H_PLATE, lam), margin_fw010=base["margin"],
                             fw_req=fw_req))
        P["grading"] = grad
        fw_front = [g["fw_req"] for g in grad if g["x0"] < 0.2 - 1e-9]
        extra = float(np.mean([(f - m.F_WICK) * (1 - EPS_WICK) for f in fw_front]))
        P["front20_tzm_extra"] = extra
        # verify the graded front plate in full 2-D at 200 x 200
        fw0 = grad[0]["fw_req"]
        ver = run_case(H=H_PLATE, x0=0, Q_w=Q_w, T=T, K=K, r_c=r_c, routing="helix_out", delta=pt["delta"],
                       fw=fw0, tilt=tilt, darcy_factor=PORE_DARCY, lam=lam)
        ver.pop("p")
        P["graded_front_verify"] = dict(fw=fw0, **ver)
        fvap = m.F_VAP - (fw0 - m.F_WICK) * (1 - EPS_WICK)
        P["front_vapour"] = vapour(plate_heat(Q_w, 0, H_PLATE, lam), H_PLATE, fvap, T, r_c)
        print("  grading (plates of 5 cm, helix out-of-surface, pore x1.35, target margin 1.5):")
        print("   " + "  ".join(f"{g['x0'] * 100:.0f}cm:{g['fw_req']:.3f}" for g in grad[:8]) + " ...")
        print(f"  front plate graded f_w {fw0:.3f}: 2-D margin {ver['margin']:.3f}; front 20 cm extra TZM solid "
              f"{extra:.4f}; vapour share {fvap:.3f}, q {P['front_vapour']['q'] / 1e6:.1f} MW/m2 vs sonic "
              f"{P['front_vapour']['q_sonic'] / 1e6:.0f}, entrainment {P['front_vapour']['q_ent'] / 1e6:.0f}, "
              f"Mach {P['front_vapour']['mach']:.3f}")
        out["points"][lab] = P
    # the graded OpenMC check (sector.py *_graded) takes the largest extra wick solid of all points (bound)
    worst = max(out["points"], key=lambda k: out["points"][k]["front20_tzm_extra"])
    out["front_tzm_extra"] = out["points"][worst]["front20_tzm_extra"]
    out["front_tzm_extra_from"] = worst
    out["fw_front_required"] = {k: v["grading"][0]["fw_req"] for k, v in out["points"].items()}
    with open(os.path.join(HERE, "results", "wick2d.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    print("\nwrote results/wick2d.json")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        main_check()
    else:
        main_run()
