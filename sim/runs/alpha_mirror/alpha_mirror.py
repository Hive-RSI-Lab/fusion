#!/usr/bin/env python3
"""Collisionless 3.5 MeV alpha loss from a magnetic mirror, full orbits (no guiding-centre approximation).

Field: exact vacuum field of circular coils (elliptic integrals), tabulated on an (r, z) grid and read
  with C1 Catmull-Rom bicubic interpolation (bilinear psi has gradient kinks at cell edges, which made a
  slow secular energy drift of ~1e-2 in rotating runs; bicubic brings it to ~1e-4 over 300 transits).
  Two throat coils (radius --rc_end) at z = +-L and --n_mid central coils (radius --rc_mid)
  spread over |z| <= 0.8 L. Their two currents are solved so that B(0) = B0 and B(L) = R B0 on axis.
Wall: the flux surface through (r_wall, z = 0). Plasma: the flux tube through (a, 0).
Optional rigid rotation (centrifugal mirror): Phi(psi) = V0 (1 - psi/psi_a), field lines are
  equipotentials, E = (V0/psi_a) grad psi, edge E x B speed --v_rot at the midplane.
Births: uniform in |z| <= L/2, density^2 ~ (1 - psi/psi_a)^2 across the flux tube (per volume),
  isotropic 3.5 MeV in the rotating frame (the E x B velocity is added).
Push: non-relativistic drift-kick-drift Boris (alpha v/c = 0.043; gamma - 1 = 1e-3), each particle with its own
  dt = T_gyro(|B| here) / --spg. A particle is lost at |z| > L + rc_end/2 (past the throat peak:
  'end') or psi > psi_wall ('wall'). Tracking stops at --transits * L / v.
Adiabatic reference: per particle, lost if v_perp^2/v^2 < B_gc / B_max(psi_gc), evaluated at its
  guiding centre (x + m v x B / (q B^2)); B_max is the largest |B| along that flux surface.
  Geometry check: if the wall flux surface at the throat comes within 10 % of the throat coil radius the run
  warns and sets checks.wall_in_coil_bore (the tube then threads the winding; the case is invalid, raise --rc_end).
What it leaves out (so read results as a collisionless, vacuum-field lower bound on loss rate over
  the tracked time, not a slowing-down-averaged loss): Coulomb drag and pitch-angle scattering,
  plasma diamagnetism (beta), fluctuations, ambipolar end potential.
"""
import argparse, json, math, os, sys, time
import numpy as np
from scipy.special import ellipk, ellipe
import numba as nb

sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib")))
import simlab

M_ALPHA = 6.6446573357e-27          # alpha particle (nuclear) mass, kg
Q_ALPHA = 2 * simlab.QE
MU0 = simlab.MU0


def loop_field(a, zc, I, r, z):
    """Br, Bz, psi = r A_phi of a circular loop of radius a at z = zc carrying I (exact)."""
    r = np.maximum(r, 1e-9)
    dz = z - zc
    s = (a + r) ** 2 + dz ** 2
    m = np.clip(4 * a * r / s, 0, 1 - 1e-15)
    K, E = ellipk(m), ellipe(m)
    d = (a - r) ** 2 + dz ** 2
    pre = MU0 * I / (2 * math.pi * np.sqrt(s))
    Bz = pre * (K + (a * a - r * r - dz * dz) / d * E)
    Br = pre * dz / r * (-K + (a * a + r * r + dz * dz) / d * E)
    k = np.sqrt(m)
    Aphi = MU0 * I / (math.pi * np.maximum(k, 1e-12)) * np.sqrt(a / r) * ((1 - m / 2) * K - E)
    return Br, Bz, r * Aphi


def axis_bz(a, zc, I, z):
    return MU0 * I * a * a / (2 * (a * a + (z - zc) ** 2) ** 1.5)


def build_coils(B0, R, L, rc_end, rc_mid, n_mid):
    zm = np.linspace(-0.8 * L, 0.8 * L, n_mid)
    ends = [(rc_end, -L), (rc_end, L)]
    mids = [(rc_mid, z) for z in zm]
    A = np.array([[sum(axis_bz(a, zc, 1.0, zz) for a, zc in ends), sum(axis_bz(a, zc, 1.0, zz) for a, zc in mids)]
                  for zz in (0.0, L)])
    I_end, I_mid = np.linalg.solve(A, [B0, R * B0])
    return [(a, zc, I_end) for a, zc in ends] + [(a, zc, I_mid) for a, zc in mids], I_end, I_mid


@nb.njit(cache=True, inline="always")
def cr_w(t):
    """Catmull-Rom weights (C1 cubic) for nodes -1, 0, 1, 2 and their t-derivatives."""
    t2 = t * t; t3 = t2 * t
    return ((-t3 + 2 * t2 - t) * 0.5, (3 * t3 - 5 * t2 + 2) * 0.5, (-3 * t3 + 4 * t2 + t) * 0.5, (t3 - t2) * 0.5,
            (-3 * t2 + 4 * t - 1) * 0.5, (9 * t2 - 10 * t) * 0.5, (-9 * t2 + 8 * t + 1) * 0.5, (3 * t2 - 2 * t) * 0.5)


@nb.njit(cache=True, inline="always")
def cr2(G, ir, iz, a0, a1, a2, a3, b0, b1, b2, b3):
    s = 0.0
    for i, wa in ((ir - 1, a0), (ir, a1), (ir + 1, a2), (ir + 2, a3)):
        s += wa * (b0 * G[i, iz - 1] + b1 * G[i, iz] + b2 * G[i, iz + 1] + b3 * G[i, iz + 2])
    return s


@nb.njit(cache=True, inline="always")
def fields(x, y, z, BR, BZ, PSI, r0, z0, dr, dz, nr, nz, kE):
    """B, E and psi at (x, y, z) from the table (C1 Catmull-Rom bicubic). ok = False outside the table.
    E = kE grad(psi) uses the derivative of the same bilinear psi used for Phi, so E is exactly -grad Phi
    of the tabulated potential and total energy is conserved to time-step accuracy."""
    r = math.sqrt(x * x + y * y)
    fr_ = (r - r0) / dr; fz_ = (z - z0) / dz
    ir = int(fr_); iz = int(fz_)
    if ir < 1 or ir >= nr - 2 or iz < 1 or iz >= nz - 2:
        return False, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    a0, a1, a2, a3, da0, da1, da2, da3 = cr_w(fr_ - ir)
    b0, b1, b2, b3, db0, db1, db2, db3 = cr_w(fz_ - iz)
    br = cr2(BR, ir, iz, a0, a1, a2, a3, b0, b1, b2, b3)
    bz = cr2(BZ, ir, iz, a0, a1, a2, a3, b0, b1, b2, b3)
    ps = cr2(PSI, ir, iz, a0, a1, a2, a3, b0, b1, b2, b3)
    if r > 1e-12:
        cx, cy = x / r, y / r
    else:
        cx, cy = 1.0, 0.0
    dpr = 0.0; dpz = 0.0
    if kE != 0.0:
        dpr = cr2(PSI, ir, iz, da0, da1, da2, da3, b0, b1, b2, b3) / dr
        dpz = cr2(PSI, ir, iz, a0, a1, a2, a3, db0, db1, db2, db3) / dz
    return True, br * cx, br * cy, bz, kE * dpr * cx, kE * dpr * cy, kE * dpz, ps


@nb.njit(parallel=True, cache=True)
def push_all(X, V, BR, BZ, PSI, r0, z0, dr, dz, nr, nz, psi_wall, z_loss, kE, qm, spg, t_end, max_steps):
    """Advance every particle to t_end or loss with drift-kick-drift Boris (x and v at the same time
    level, second order even though each step picks its own dt from |B| at the step start).
    kE = V0/psi_a (E = kE grad psi). Returns fate (0 kept, 1 end, 2 wall), t_loss, steps,
    max abs(total energy change) / birth kinetic energy."""
    n = X.shape[0]
    fate = np.zeros(n, np.int8)
    tl = np.full(n, np.nan)
    nst = np.zeros(n, np.int64)
    dW = np.zeros(n)
    for p in nb.prange(n):
        x, y, z = X[p, 0], X[p, 1], X[p, 2]
        vx, vy, vz = V[p, 0], V[p, 1], V[p, 2]
        t = 0.0
        W0 = 0.0; K0 = 1.0
        first = True
        for s in range(max_steps):
            if abs(z) > z_loss:
                fate[p] = 1; tl[p] = t; break
            ok, bx, by, bz, ex, ey, ez, ps = fields(x, y, z, BR, BZ, PSI, r0, z0, dr, dz, nr, nz, kE)
            if not ok or ps > psi_wall:
                fate[p] = 2; tl[p] = t; break
            # total energy per unit mass: v^2/2 + (q/m) Phi, Phi = -kE psi + const
            W = 0.5 * (vx * vx + vy * vy + vz * vz) - qm * kE * ps
            if first:
                W0 = W; K0 = 0.5 * (vx * vx + vy * vy + vz * vz); first = False
            else:
                d = abs(W - W0) / K0
                if d > dW[p]: dW[p] = d
            if t >= t_end:
                break
            B = math.sqrt(bx * bx + by * by + bz * bz)
            dt = 2 * math.pi / (qm * B) / spg
            xm = x + 0.5 * dt * vx; ym = y + 0.5 * dt * vy; zm = z + 0.5 * dt * vz
            ok, bx, by, bz, ex, ey, ez, ps = fields(xm, ym, zm, BR, BZ, PSI, r0, z0, dr, dz, nr, nz, kE)
            if not ok:
                fate[p] = 2; tl[p] = t + 0.5 * dt; break
            h = 0.5 * qm * dt
            vx += h * ex; vy += h * ey; vz += h * ez
            tx, ty, tz = h * bx, h * by, h * bz
            ss = 2.0 / (1.0 + tx * tx + ty * ty + tz * tz)
            px = vx + (vy * tz - vz * ty); py = vy + (vz * tx - vx * tz); pz = vz + (vx * ty - vy * tx)
            vx += ss * (py * tz - pz * ty); vy += ss * (pz * tx - px * tz); vz += ss * (px * ty - py * tx)
            vx += h * ex; vy += h * ey; vz += h * ez
            x = xm + 0.5 * dt * vx; y = ym + 0.5 * dt * vy; z = zm + 0.5 * dt * vz
            t += dt
            nst[p] = s + 1
    return fate, tl, nst, dW


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--B0", type=float, default=3.0, help="midplane field on axis, T")
    ap.add_argument("--R", type=float, default=10.0, help="mirror ratio on axis, B(L)/B(0)")
    ap.add_argument("--L", type=float, default=5.0, help="midplane-to-throat length, m")
    ap.add_argument("--a", type=float, default=0.5, help="plasma radius at the midplane, m")
    ap.add_argument("--r_wall", type=float, default=0.8, help="wall radius at the midplane, m (flux-conforming wall)")
    ap.add_argument("--rc_end", type=float, default=0.4, help="throat coil radius, m")
    ap.add_argument("--rc_mid", type=float, default=1.4, help="central coil radius, m")
    ap.add_argument("--n_mid", type=int, default=11)
    ap.add_argument("--E_MeV", type=float, default=3.5, help="birth kinetic energy in the rotating frame")
    ap.add_argument("--v_rot", type=float, default=0.0, help="E x B speed at the plasma edge, midplane, m/s (signed)")
    ap.add_argument("--N", type=int, default=20000)
    ap.add_argument("--spg", type=float, default=40, help="steps per local gyro-period")
    ap.add_argument("--transits", type=float, default=300, help="track time in units of L / v")
    ap.add_argument("--dr", type=float, default=0.004, help="field-table spacing, m")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="result.json")
    ap.add_argument("--dump", default="", help="also save per-particle arrays to this .npz")
    a = ap.parse_args()
    t0 = time.time()
    qm = Q_ALPHA / M_ALPHA
    v = math.sqrt(2 * a.E_MeV * 1e6 * simlab.QE / M_ALPHA)

    coils, I_end, I_mid = build_coils(a.B0, a.R, a.L, a.rc_end, a.rc_mid, a.n_mid)
    z_loss = a.L + 0.5 * a.rc_end
    rmax = 1.15 * max(a.r_wall, a.rc_end)
    r_g = np.arange(0, rmax + a.dr, a.dr)
    z_g = np.arange(-z_loss - 2 * a.dr, z_loss + 3 * a.dr, a.dr)
    RR, ZZ = np.meshgrid(r_g, z_g, indexing="ij")
    BR = np.zeros_like(RR); BZ = np.zeros_like(RR); PSI = np.zeros_like(RR)
    for ac, zc, I in coils:
        br, bz, ps = loop_field(ac, zc, I, RR, ZZ)
        BR += br; BZ += bz; PSI += ps
    BR[0, :] = 0.0
    Bmag = np.hypot(BR, BZ)
    iz0 = np.argmin(abs(z_g))
    psi_a = float(np.interp(a.a, r_g, PSI[:, iz0]))
    psi_wall = float(np.interp(a.r_wall, r_g, PSI[:, iz0]))
    # self-checks of the table: d psi/dr = r Bz, axis field, actual on-axis mirror ratio
    j = np.argmin(abs(r_g - 0.5 * a.a))
    dpsi = np.gradient(PSI[:, iz0], a.dr)[j] / (r_g[j] * BZ[j, iz0])
    ax = BZ[0]; in_ = abs(z_g) <= z_loss
    R_axis = float(ax[in_].max() / ax[iz0])
    # flux-surface maximum of |B| (for the adiabatic reference), on a psi grid
    psi_s = np.linspace(0, psi_wall, 200)
    Bmax_s = np.zeros_like(psi_s)
    rwall_throat = 0.0
    for k in range(len(z_g)):
        if abs(z_g[k]) > z_loss: continue
        col = PSI[:, k]
        if col[-1] < psi_wall: continue                    # table too narrow here (should not happen)
        rr = np.interp(psi_s, col, r_g)
        Bmax_s = np.maximum(Bmax_s, np.interp(rr, r_g, Bmag[:, k]))
    rwall_throat = float(np.interp(psi_wall, PSI[:, np.argmin(abs(z_g - a.L))], r_g))
    if rwall_throat > 0.9 * a.rc_end:
        print(f"WARNING: wall flux surface at the throat (r={rwall_throat:.3f} m) runs into the coil bore", file=sys.stderr)

    # rotation: E = kE grad psi; at midplane edge E_r = kE a B0, v_E = E_r / B0 = kE a
    kE = a.v_rot / a.a
    V0 = kE * psi_a

    # births
    rng = np.random.default_rng(a.seed)
    Bmin_birth = float(Bmag[:, abs(z_g) <= a.L / 2].min())
    X = np.zeros((a.N, 3)); Vv = np.zeros((a.N, 3))
    k = 0
    while k < a.N:
        m = 4 * (a.N - k) + 100
        zb = rng.uniform(-a.L / 2, a.L / 2, m)
        xf = 1 - (1 - rng.uniform(0, 1, m)) ** (1 / 3)          # pdf (1-x)^2 in x = psi/psi_a
        psb = xf * psi_a
        izb = np.clip(np.round((zb - z_g[0]) / a.dr).astype(int), 0, len(z_g) - 1)
        rb = np.array([np.interp(p_, PSI[:, i], r_g) for p_, i in zip(psb, izb)])
        Bb = np.array([np.interp(r_, r_g, Bmag[:, i]) for r_, i in zip(rb, izb)])
        keep = rng.uniform(0, 1, m) < Bmin_birth / Bb             # per-volume weight 1/B for uniform-in-psi draws
        zb, rb = zb[keep], rb[keep]
        take = min(len(zb), a.N - k)
        ph = rng.uniform(0, 2 * math.pi, take)
        X[k:k + take, 0] = rb[:take] * np.cos(ph); X[k:k + take, 1] = rb[:take] * np.sin(ph); X[k:k + take, 2] = zb[:take]
        k += take
    mu = rng.uniform(-1, 1, a.N); ph = rng.uniform(0, 2 * math.pi, a.N); st = np.sqrt(1 - mu ** 2)
    Vv[:, 0] = v * st * np.cos(ph); Vv[:, 1] = v * st * np.sin(ph); Vv[:, 2] = v * mu

    def fields_at(P):
        r = np.hypot(P[:, 0], P[:, 1]); z = P[:, 2]
        fr = r / a.dr; fz = (z - z_g[0]) / a.dr
        ir = np.clip(fr.astype(int), 0, len(r_g) - 2); iz = np.clip(fz.astype(int), 0, len(z_g) - 2)
        fr -= ir; fz -= iz
        def I(G):
            return ((1 - fr) * (1 - fz) * G[ir, iz] + fr * (1 - fz) * G[ir + 1, iz] + (1 - fr) * fz * G[ir, iz + 1] + fr * fz * G[ir + 1, iz + 1])
        br, bz, ps = I(BR), I(BZ), I(PSI)
        c = np.where(r > 0, P[:, 0] / np.maximum(r, 1e-12), 1.0); s_ = np.where(r > 0, P[:, 1] / np.maximum(r, 1e-12), 0.0)
        return np.stack([br * c, br * s_, bz], 1), ps, r

    Bv, psb, rb = fields_at(X)
    if kE != 0.0:
        Ev = np.stack([kE * Bv[:, 2] * X[:, 0], kE * Bv[:, 2] * X[:, 1],
                       -kE * (Bv[:, 0] * X[:, 0] + Bv[:, 1] * X[:, 1])], 1)   # kE grad psi: (r Bz rhat, -r Br zhat)
        B2 = (Bv ** 2).sum(1)[:, None]
        Vv += np.cross(Ev, Bv) / B2
    # guiding centre and adiabatic reference (rotating frame velocity)
    Vrot = Vv - (np.cross(Ev, Bv) / (Bv ** 2).sum(1)[:, None] if kE != 0.0 else 0.0)
    B2 = (Bv ** 2).sum(1)
    Xgc = X + np.cross(Vrot, Bv) / (qm * B2[:, None])
    Bgc, psgc, _ = fields_at(Xgc)
    Bgcm = np.sqrt((Bgc ** 2).sum(1))
    vpar = (Vrot * Bgc).sum(1) / Bgcm
    sin2 = 1 - vpar ** 2 / v ** 2
    Bmax_p = np.interp(np.clip(psgc, 0, psi_wall), psi_s, Bmax_s)
    adiab_end = sin2 < Bgcm / Bmax_p
    born_outside = psb > psi_wall

    t_transit = a.L / v
    t_end = a.transits * t_transit
    Bmax_tab = float(Bmag[:, in_][PSI[:, in_] <= psi_wall].max())        # inside the wall only (the coil windings sit in the table)
    max_steps = int(1.5 * t_end * qm * Bmax_tab / (2 * math.pi) * a.spg) + 100
    tp = time.time()
    # ghost row at r = -dr (Br odd, Bz and psi even) so the bicubic stencil is valid on the axis
    BRp = np.vstack([-BR[1:2], BR]); BZp = np.vstack([BZ[1:2], BZ]); PSIp = np.vstack([PSI[1:2], PSI])
    fate, tl, nst, dW = push_all(X, Vv, BRp, BZp, PSIp, -a.dr, float(z_g[0]), a.dr, a.dr, len(r_g) + 1, len(z_g),
                                 psi_wall, z_loss, kE, qm, a.spg, t_end, max_steps)
    tpush = time.time() - tp
    if a.dump:
        np.savez(a.dump, X=X, V=Vv, fate=fate, tl=tl, nst=nst, dW=dW, adiab_end=adiab_end, psb=psb, psgc=psgc)
    hit_cap = int(((fate == 0) & (nst >= max_steps)).sum())

    N = a.N
    f_end = float((fate == 1).mean()); f_wall = float((fate == 2).mean())
    se = lambda f: math.sqrt(max(f * (1 - f), 1.0 / N) / N)
    tt = tl / t_transit
    marks = [1, 2, 5, 10, 20, 50, 100, 200, 300, 500, 1000]
    curve = [(mk, float(((fate > 0) & (tt <= mk)).mean())) for mk in marks if mk <= a.transits]
    prompt = float(((fate > 0) & (tt <= 2)).mean())
    nonad = float(((fate == 1) & ~adiab_end).mean())          # end losses the adiabatic picture says stay
    adiab_stay_lost = float((adiab_end & (fate == 0)).mean())  # predicted end loss that stayed (should be ~0)
    rho0 = M_ALPHA * v / (Q_ALPHA * a.B0)
    res = dict(
        case=dict(B0=a.B0, R=a.R, L=a.L, a=a.a, r_wall=a.r_wall, rc_end=a.rc_end, rc_mid=a.rc_mid, n_mid=a.n_mid,
                  E_MeV=a.E_MeV, v_rot=a.v_rot, N=N, spg=a.spg, transits=a.transits, dr=a.dr, seed=a.seed),
        derived=dict(v_alpha=v, rho_alpha_midplane_m=rho0, rho_over_a=rho0 / a.a, R_axis_actual=R_axis,
                     I_end_MA=I_end / 1e6, I_mid_MA=I_mid / 1e6, psi_a=psi_a, psi_wall=psi_wall,
                     r_wall_throat_m=rwall_throat, V0_MV=V0 / 1e6, t_transit_s=t_transit, t_end_s=t_end,
                     loss_cone_isotropic_axis=1 - math.sqrt(1 - 1 / R_axis)),
        checks=dict(dpsi_dr_over_rBz=float(dpsi), max_rel_energy_error=float(np.nanmax(dW)),
                    hit_step_cap=hit_cap, born_outside_wall=int(born_outside.sum()),
                    wall_in_coil_bore=bool(rwall_throat > 0.9 * a.rc_end)),
        loss=dict(total=f_end + f_wall, end=f_end, wall=f_wall, se_total=se(f_end + f_wall),
                  prompt_le_2_transits=prompt, end_loss_nonadiabatic=nonad,
                  adiabatic_prediction_end=float(adiab_end.mean()), adiabatic_predicted_but_confined=adiab_stay_lost,
                  vs_transits=curve),
        runtime=dict(wall_s=time.time() - t0, push_s=tpush, steps_total=int(nst.sum()), threads=nb.get_num_threads()),
        honesty=("collisionless, vacuum field, tracked %.0f transits (%.2e s) - far shorter than alpha slowing-down "
                 "(order 0.1-1 s), so slow stochastic or collisional losses are not in these numbers" % (a.transits, t_end)),
    )
    simlab.write_result(a.out, res)
    L = res["loss"]
    print(f"B0={a.B0} R={R_axis:.2f} rho/a={rho0/a.a:.3f} v_rot={a.v_rot:g} V0={V0/1e6:.3f} MV: "
          f"lost {L['total']:.4f}+-{L['se_total']:.4f} (end {f_end:.4f}, wall {f_wall:.4f}); "
          f"adiabatic end {L['adiabatic_prediction_end']:.4f}; non-adiabatic end {nonad:.4f}; "
          f"dW/W {res['checks']['max_rel_energy_error']:.1e}; push {tpush:.0f}s")


if __name__ == "__main__":
    main()
