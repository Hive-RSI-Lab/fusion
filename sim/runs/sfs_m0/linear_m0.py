#!/usr/bin/env python3
"""Linear ideal-MHD m=0 (sausage) growth rates of a Bennett Z-pinch with sheared axial flow.

Equilibrium (normalised: mu0 = 1, B(a) = 1, a = 1, peak mass density 1, x = r/a):
    rho = 1/(1+x^2)^2 + f_bg            (uniform T, so p/rho is uniform)
    p   = 2/(1+x^2)^2 + 2 f_bg          (Bennett: p0 = 2 B_a^2/mu0)
    B_theta = 2x/(1+x^2)
    V_z = Vs * v_A * min(x, x_s)        (linear shear out to x_s, flat beyond; the sfs-pinch Stage C profile)
with v_A = B_a / sqrt(rho(a)), t_A = a/v_A, the convention of sim/validation/bennett.py and the Stage C runs.
A conducting wall at x = R.

Perturbations exp(i k z) for m = 0 couple v_r, v_z, B_theta, p (rho1 does not feed back). A staggered
radial grid (v_r on faces, the rest at centres) turns them into dx/dt = L x; the eigenvalue with the
largest real part is the growth rate. Ideal MHD with one adiabatic index g for the whole plasma.

Tests built in (python3 linear_m0.py --selftest):
  - Galilean: a uniform flow (shear zero) shifts omega by k V and leaves gamma unchanged;
  - convergence: gamma changes by < 1 % from N to 2N cells;
  - Kadomtsev: with no flow, gamma > 0 only where -dlnp/dlnr > 4g/(2+beta g) somewhere
    (for a Bennett profile with no background it is violated for x > ~0.7-0.9, so the mode grows).
"""
import argparse, json, math, sys
import numpy as np


def equilibrium(x, fbg):
    s = 1 + x * x
    rho = 1 / s**2 + fbg
    p = 2 / s**2 + 2 * fbg
    dp = -8 * x / s**3
    B = 2 * x / s
    rBp = 4 * x / s**2           # d(rB)/dr
    return rho, p, dp, B, rBp


def operator(k, N, R, fbg, Vs, xs, g, V0=0.0):
    h = R / N
    rc = (np.arange(N) + 0.5) * h
    rf = np.arange(1, N) * h      # interior faces; v_r = 0 on axis and wall
    rho_c, p_c, dp_c, B_c, _ = equilibrium(rc, fbg)
    rho_f, p_f, dp_f, B_f, rBp_f = equilibrium(rf, fbg)
    vA = 1 / math.sqrt(1 / 4 + fbg)
    Vc = V0 + Vs * vA * np.minimum(rc, xs)
    Vf = V0 + Vs * vA * np.minimum(rf, xs)
    dVc = np.where(rc < xs, Vs * vA, 0.0)
    nf, nc = N - 1, N
    # unknown order: vr (faces), vz, B1, p1 (centres)
    iv, iz, ib, ip = 0, nf, nf + nc, nf + 2 * nc
    n = nf + 3 * nc
    L = np.zeros((n, n), complex)
    ik = 1j * k
    for j in range(nf):            # face j sits between centres j and j+1
        row = iv + j
        L[row, row] += -ik * Vf[j]
        # -dp1/dr
        L[row, ip + j + 1] += -1 / h / rho_f[j]
        L[row, ip + j] += 1 / h / rho_f[j]
        # -(B1/r) d(rB)/dr
        L[row, ib + j] += -0.5 * rBp_f[j] / rf[j] / rho_f[j]
        L[row, ib + j + 1] += -0.5 * rBp_f[j] / rf[j] / rho_f[j]
        # -(B/r) d(r B1)/dr
        L[row, ib + j + 1] += -B_f[j] / rf[j] * rc[j + 1] / h / rho_f[j]
        L[row, ib + j] += B_f[j] / rf[j] * rc[j] / h / rho_f[j]
    for j in range(nc):
        # face neighbours of centre j: face j-1 (left, r = j h) and face j (right, r = (j+1) h)
        lf, rf_ = j - 1, j
        rl, rr = j * h, (j + 1) * h
        Bl = equilibrium(np.array([rl]), fbg)[3][0] if rl > 0 else 0.0
        Br = equilibrium(np.array([rr]), fbg)[3][0]
        def add_vr(row, face, coef):
            if 0 <= face < nf:
                L[row, iv + face] += coef
        # v_z
        row = iz + j
        L[row, row] += -ik * Vc[j]
        add_vr(row, lf, -0.5 * dVc[j]); add_vr(row, rf_, -0.5 * dVc[j])
        L[row, ip + j] += -ik / rho_c[j]
        L[row, ib + j] += -ik * B_c[j] / rho_c[j]
        # B1: -ik(V B1 + B vz) - d(v_r B)/dr
        row = ib + j
        L[row, row] += -ik * Vc[j]
        L[row, iz + j] += -ik * B_c[j]
        add_vr(row, rf_, -Br / h); add_vr(row, lf, Bl / h)
        # p1: -ikV p1 - v_r p' - g p (div v)
        row = ip + j
        L[row, row] += -ik * Vc[j]
        add_vr(row, lf, -0.5 * dp_c[j]); add_vr(row, rf_, -0.5 * dp_c[j])
        # div v = (1/r) d(r v_r)/dr + ik vz
        add_vr(row, rf_, -g * p_c[j] * rr / (rc[j] * h)); add_vr(row, lf, g * p_c[j] * rl / (rc[j] * h))
        L[row, iz + j] += -g * p_c[j] * ik
    return L


def growth(k, N=200, R=6.0, fbg=0.01, Vs=0.0, xs=2.0, g=5 / 3, V0=0.0):
    """Largest growth rate gamma*t_A and its frequency omega*t_A."""
    lam = np.linalg.eigvals(operator(k, N, R, fbg, Vs, xs, g, V0))
    tA = math.sqrt(1 / 4 + fbg)          # t_A in code time units (a = 1, v_A = 1/sqrt(rho(a)))
    i = int(np.argmax(lam.real))
    return float(lam[i].real * tA), float(-lam[i].imag * tA)


def kadomtsev(fbg, g):
    x = np.linspace(0.01, 6, 2000)
    rho, p, dp, B, _ = equilibrium(x, fbg)
    beta = 2 * p / B**2
    lhs = -x * dp / p
    rhs = 4 * g / (2 + beta * g)
    bad = x[lhs > rhs]
    return (float(bad.min()), float(bad.max())) if bad.size else None


def selftest():
    ok = True
    for fbg, g in ((0.0, 5 / 3), (0.01, 5 / 3), (0.1, 5 / 3), (0.01, 1.0)):
        g1, _ = growth(5.0, N=160, fbg=fbg, g=g)
        g2, _ = growth(5.0, N=320, fbg=fbg, g=g)
        kd = kadomtsev(fbg, g)
        conv = abs(g1 - g2) <= 0.01 * max(abs(g2), 1e-3) + 2e-3
        kad = (g2 > 0.01) == (kd is not None)
        print(f"fbg={fbg} g={g:.3f}: gamma tA N=160 {g1:.4f}, N=320 {g2:.4f}; Kadomtsev-unstable band {kd}"
              f"  conv {'ok' if conv else 'FAIL'}  kad {'ok' if kad else 'FAIL'}")
        ok &= conv and kad
    a, w0 = growth(3.0, N=160, fbg=0.01)
    b, w1 = growth(3.0, N=160, fbg=0.01, V0=0.5)
    gal = abs(a - b) < 1e-6 and abs((w1 - w0) - 3.0 * 0.5 * math.sqrt(0.26)) < 1e-6
    print(f"Galilean: gamma {a:.6f} vs {b:.6f}, d omega tA {w1 - w0:.6f} (expect {3*0.5*math.sqrt(0.26):.6f})"
          f"  {'ok' if gal else 'FAIL'}")
    return ok and gal


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--fbg", type=float, nargs="+", default=[0.01, 0.1])
    ap.add_argument("--g", type=float, nargs="+", default=[5 / 3, 1.0])
    ap.add_argument("--ka", type=float, nargs="+", default=[0.785, 1.57, 3.14, 6.28, 12.6])
    ap.add_argument("--Vs", type=float, nargs="+", default=[0, 0.1, 0.2, 0.4, 0.8, 1.6])
    ap.add_argument("--N", type=int, default=240)
    ap.add_argument("--R", type=float, default=6.0)
    ap.add_argument("--out")
    A = ap.parse_args()
    if A.selftest:
        sys.exit(0 if selftest() else 1)
    rows = []
    for fbg in A.fbg:
        for g in A.g:
            for ka in A.ka:
                for Vs in A.Vs:
                    gm, om = growth(ka, N=A.N, R=A.R, fbg=fbg, Vs=Vs, g=g)
                    rows.append(dict(fbg=fbg, g=g, ka=ka, Vs=Vs, S=Vs / ka, gamma_tA=gm, omega_tA=om))
                    print(f"fbg={fbg} g={g:.3f} ka={ka:6.3f} Vs={Vs:4.2f} S={Vs/ka:6.3f}  gamma tA={gm:8.4f} omega tA={om:8.4f}",
                          flush=True)
    if A.out:
        json.dump(dict(rows=rows, N=A.N, R=A.R, kadomtsev={f"{f}/{g:.3f}": kadomtsev(f, g) for f in A.fbg for g in A.g}),
                  open(A.out, "w"), indent=1)
