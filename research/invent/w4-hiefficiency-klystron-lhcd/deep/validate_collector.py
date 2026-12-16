"""Validation of collector2d.py on cases with known answers.

  C1 coaxial Laplace field: phi(r) = V1 ln(R/r)/ln(R/r1)  (any electrostatics text).
  C2 uniform space charge filling a grounded pipe: phi(r) = rho (R^2 - r^2)/(4 eps0).
  C3 Larmor orbit in a uniform B: radius gamma m v_perp/(e B), period 2 pi gamma m/(e B); energy kept.
  C4 Busch's theorem: a beam entering with v_theta = r e B/(2 gamma m) (zero cathode flux) leaves a decaying
     solenoid field with v_theta -> 0.
  C5 energy conservation of rays in a collector field (KE - phi constant along each ray, Boris push) and the
     recovery accounting for a mono-energetic beam: E = 0.5 V0 into one stage at D = 0.45 recovers
     0.45/0.5 = 0.90 of the spent power; at D = 0.55 nothing lands on the stage.
  C6 self-consistent space charge: a laminar unmagnetised beam (0.25 A, 20 keV, radius 2 mm) spreading in a
     grounded pipe; the edge ray follows the universal beam-spread equation R'' = K/R with the electrostatic
     perveance K = e I/(2 pi eps0 gamma m v^3) (e.g. Reiser, "Theory and Design of Charged Particle Beams",
     2nd ed. 2008, sec. 4.2; the solver has no self magnetic field, so the 1/gamma^2 pinch term is left out of
     both sides).
Run: .envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/validate_collector.py
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collector2d as CL  # noqa: E402


def c1():
    R, r1, V1 = 0.02, 0.004, 1000.0
    g = CL.Grid(R, 0.02, 101, 21)
    RR = np.repeat(g.r[:, None], g.nz, 1)
    g.set_electrode(RR <= r1 + 1e-12, V1, 1)
    g.set_electrode(RR >= R - 1e-12, 0.0, 2)
    phi = g.solve()[:, 10]
    m = (g.r > r1) & (g.r < R)
    ex = V1 * np.log(R / g.r[m]) / np.log(R / r1)
    err = np.max(np.abs(phi[m] - ex)) / V1
    print(f"C1 coax Laplace: max |phi - analytic| = {err*100:.3f} % of V1")
    return err < 0.005


def c2():
    R, rho0 = 0.01, 1e-6
    g = CL.Grid(R, 0.01, 81, 11)
    RR = np.repeat(g.r[:, None], g.nz, 1)
    g.set_electrode(RR >= R - 1e-12, 0.0, 1)
    phi = g.solve(np.full((g.nr, g.nz), rho0))[:, 5]
    ex = rho0 * (R ** 2 - g.r ** 2) / (4 * CL.EPS0)
    err = np.max(np.abs(phi - ex)) / ex[0]
    print(f"C2 uniform charge in a pipe: phi(0) {phi[0]:.4f} V vs {ex[0]:.4f} V; max error {err*100:.3f} %")
    return err < 0.005


def c3():
    g = CL.Grid(0.05, 0.05, 11, 11)
    g.solve()
    B, KE = 0.1, 20e3
    gam = 1 + KE / CL.MC2
    v = CL.C * math.sqrt(1 - 1 / gam ** 2)
    rL = gam * CL.ME * v / (CL.QE * B)
    T = 2 * math.pi * gam * CL.ME / (CL.QE * B)
    dt = T / 400
    x, y, z = np.array([0.025]), np.array([0.025 - 0.0]), np.array([0.025])
    ux, uy, uz = np.array([gam * v]), np.array([0.0]), np.array([0.0])
    xs, ys = [], []
    for _ in range(4000):
        x, y, z, ux, uy, uz = CL.push(g, x, y, z, ux, uy, uz, dt, lambda zz: B + 0 * zz, lambda zz: 0 * zz)
        xs.append(x[0]); ys.append(y[0])
    xs, ys = np.array(xs), np.array(ys)
    rad = 0.5 * (xs.max() - xs.min())
    # period from the x-crossings of the orbit centre
    xc = 0.5 * (xs.max() + xs.min())
    s = np.sign(xs - xc)
    cr = np.nonzero((s[1:] > 0) & (s[:-1] <= 0))[0]
    Tn = (cr[-1] - cr[0]) / (len(cr) - 1) * dt
    dE = abs(math.sqrt(1 + (ux[0] ** 2 + uy[0] ** 2 + uz[0] ** 2) / CL.C ** 2) - gam) / (gam - 1)
    print(f"C3 Larmor: radius {rad*1e3:.4f} mm vs {rL*1e3:.4f} mm, period {Tn*1e9:.5f} ns vs {T*1e9:.5f} ns,"
          f" energy drift {dE:.1e} after 10 turns")
    return abs(rad / rL - 1) < 2e-3 and abs(Tn / T - 1) < 2e-3 and dE < 1e-10


def c4():
    g = CL.Grid(0.05, 0.3, 11, 31)
    g.solve()
    B0, Lb, KE = 0.3, 0.01, 50e3
    gam = 1 + KE / CL.MC2
    v = CL.C * math.sqrt(1 - 1 / gam ** 2)
    r0 = np.array([0.5e-3, 1.0e-3, 1.5e-3])
    wL = CL.QE * B0 / (2 * gam * CL.ME)
    Bz = lambda z: 0.5 * B0 * (1 - np.tanh((z - 0.03) / Lb))
    dBz = lambda z: -0.5 * B0 / Lb / np.cosh((z - 0.03) / Lb) ** 2
    vth = r0 * wL
    x, y, z = r0.copy(), np.zeros(3), np.zeros(3)
    ux, uy, uz = np.zeros(3), gam * vth, gam * np.sqrt(v ** 2 - vth ** 2)
    dt = 0.0005 / v
    while z.min() < 0.15:
        x, y, z, ux, uy, uz = CL.push(g, x, y, z, ux, uy, uz, dt, Bz, dBz)
    r = np.hypot(x, y)
    uth = (x * uy - y * ux) / r
    res = np.max(np.abs(uth) / (gam * v))
    print(f"C4 Busch: entering v_theta/v = {vth.max()/v:.4f}; after the field has decayed v_theta/v = {res:.2e}")
    return res < 0.02 * vth.max() / v


def c5():
    V0 = 80e3
    out = True
    for D, expect in ((0.45, 0.90), (0.55, 0.0)):
        col = CL.Collector(V0, [D], a_t=2e-3, R=0.03, L=0.12, nr=61, nz=241)
        n = 24
        KE = np.full(n, 0.5 * V0)
        r0 = np.sqrt((np.arange(n) + 0.5) / n) * 1.3e-3
        I = np.full(n, 1e-3 / n)          # tiny current: space charge negligible
        res = col.run(KE, I, r0, space_charge=False)
        frac = res["P_rec"] / (I * KE).sum()
        print(f"C5 mono-energetic E = 0.5 V0, one stage at D = {D}: recovered {frac:.4f} of spent power "
              f"(expect {expect:.2f}); on stage {res['stage_I_frac'][1]:.3f}, back-streaming {res['f_back']:.3f},"
              f" max |d(KE - phi)|/KE along rays {res['dW_rel_max']:.1e}")
        out &= abs(frac - expect) < 0.01 and res["dW_rel_max"] < 0.02
    return out


def c6(nr=161, nz=601):
    from scipy.integrate import solve_ivp
    I, KE, b = 0.25, 20e3, 2.0e-3
    col = CL.Collector(KE, [0.0], a_t=2.5e-3, R=0.025, L=0.3, nr=nr, nz=nz)
    n = 16
    r0 = b * np.sqrt((np.arange(n) + 0.5) / n)
    col.run(np.full(n, KE), np.full(n, I / n), r0, npass=12)
    g = col.g
    KEl = KE + g.interp(g.phi, r0, np.zeros(n))
    gl = 1 + KEl / CL.MC2
    vl = CL.C * np.sqrt(1 - 1 / gl ** 2)
    x, y, z = r0.copy(), np.zeros(n), np.full(n, 1e-9)
    ux, uy, uz = np.zeros(n), np.zeros(n), gl * vl
    dt = 0.3 * min(g.hr, g.hz) / vl.max()
    zs, rs = [], []
    while z.max() < 0.17:
        x, y, z, ux, uy, uz = CL.push(g, x, y, z, ux, uy, uz, dt)
        zs.append(z[-1]); rs.append(math.hypot(x[-1], y[-1]))
    gam = 1 + KE / CL.MC2
    v = CL.C * math.sqrt(1 - 1 / gam ** 2)
    Kp = CL.QE * I * ((n - 0.5) / n) / (2 * math.pi * CL.EPS0 * gam * CL.ME * v ** 3)
    sol = solve_ivp(lambda s, y: [y[1], Kp / y[0]], [0, 0.2], [r0[-1], 0.0], dense_output=True, rtol=1e-9)
    err = 0.0
    txt = []
    for zz in (0.04, 0.08, 0.12, 0.16):
        rs_, rt = np.interp(zz, zs, rs), sol.sol(zz)[0]
        err = max(err, abs(rs_ / rt - 1))
        txt.append(f"z={zz:.2f} m: {rs_*1e3:.2f} vs {rt*1e3:.2f} mm")
    print(f"C6 universal beam spread (grid {nr}x{nz}): edge ray " + "; ".join(txt) + f"; max error {err*100:.1f} %")
    return err < 0.02


if __name__ == "__main__":
    res = dict(C1=c1(), C2=c2(), C3=c3(), C4=c4(), C5=c5(), C6=c6())
    print("PASS" if all(res.values()) else "FAIL", res)
