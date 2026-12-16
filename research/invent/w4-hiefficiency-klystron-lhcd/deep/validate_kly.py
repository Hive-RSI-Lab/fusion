"""Validation of kly1d.py on cases with known answers.

  V1 ballistic two-cavity bunching (space charge off): |I1|/I0 = 2 J1(X), peak 1.1638 at X = 1.841
     (Webster 1939; any klystron text, e.g. Gilmour, "Klystrons, TWTs, ...", Artech 2011, ch. 4).
  V2 small-signal space-charge wave (space charge on): |I1(z)| ~ |sin(beta_q z)|; the half period of the
     simulated current must match pi/beta_q from the analytic reduced plasma frequency of the same
     geometry (w_q = R w_p / g^1.5, R from the disk-in-tube field).  Also R is compared with the
     Branch-Mihran-type closed form for a solid beam in a tube.
  V3 energy balance: beam power lost = sum of gap powers (exact without space charge; with space charge
     the residual is the field energy left in the bunch).
Run:  .envs/sys/bin/python research/invent/w4-hiefficiency-klystron-lhcd/deep/validate_kly.py
"""
import math
import os
import sys

import numpy as np
from scipy.special import j1, i0, i1, k0, k1
from scipy.optimize import brentq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kly1d as K  # noqa: E402


def harmonic(tube, t):
    return 2 * abs(np.exp(-1j * tube.w * t).mean())


def modulate(tube, V, N):
    zG, G = tube.gap_profile(1)
    t = np.arange(N) * tube.T / N
    g = np.full(N, tube.g0)
    t, g, acc, _ = tube.gap(t, g, V, 1, zG, G)
    return t, g


def v1():
    tube = K.Tube(K_uP=0.4, N=512)
    tube.Ksc = 0.0
    V = 0.02 * tube.V0
    t, g = modulate(tube, V, 512)
    M = tube.coupling(1, tube.w / tube.v0)
    dg = V * M / K.MC2
    v, g0 = tube.v0, tube.g0
    Xper_m = tube.w * K.C ** 2 * dg / (g0 ** 3 * v ** 3)
    zs, I1 = [], []
    z = tube.gap_profile(1)[0][-1]       # distances are measured from the gap centre
    step = 0.05 / Xper_m
    for _ in range(60):
        t, g, _ = tube.drift(t, g, step, step / 4)
        z += step
        zs.append(z)
        I1.append(harmonic(tube, t))
    zs, I1 = np.array(zs), np.array(I1)
    i = I1.argmax()
    X = zs * Xper_m
    err = np.max(np.abs(I1 - 2 * j1(X)))
    print(f"V1 ballistic: peak |I1|/I0 = {I1[i]:.4f} at X = {X[i]:.3f}  (theory 1.1638 at 1.841);"
          f" max |sim - 2 J1(X)| over X in 0..3 = {err:.4f}")
    return abs(I1[i] - 1.1638) < 0.01 and err < 0.02


def v2():
    out = True
    for KuP in (0.2, 0.6):
        tube = K.Tube(K_uP=KuP, N=128)
        V = 0.003 * tube.V0
        t, g = modulate(tube, V, 128)
        step = tube.lam_q / 200
        zs, I1 = [], []
        z = tube.gap_profile(1)[0][-1]   # distances are measured from the gap centre
        for _ in range(260):
            t, g, _ = tube.drift(t, g, step, step)
            z += step
            zs.append(z)
            I1.append(harmonic(tube, t))
        zs, I1 = np.array(zs), np.array(I1)
        # first maximum of |I1| -> quarter plasma wavelength (z = lam_q/4 for a pure velocity modulation)
        i = np.argmax(I1[: 150])
        zq_sim = zs[i] * 4
        # Branch-Mihran-type reduction factor for a solid beam in a tube (k0 = beta_e/g... rest-frame)
        ke = tube.w / tube.v0 / tube.g0          # rest-frame wave number
        b, a = tube.b, tube.a
        x, y = ke * b, ke * a
        # exact solid-beam-in-tube reduction (Branch & Mihran 1955, IRE Trans ED-2, 3, eq. for p = 1):
        # R^2 = 1 - 2 I1(x) [K1(x) + I1(x) K0(y)/I0(y)]
        R2_bm = 1 - 2 * i1(x) * (k1(x) + i1(x) * k0(y) / i0(y))
        print(f"V2 space-charge wave K={KuP} uP: lam_q sim {zq_sim*100:.2f} cm vs analytic {tube.lam_q*100:.2f} cm"
              f" ({(zq_sim/tube.lam_q-1)*100:+.1f} %); R(disk kernel) {tube.Rred:.4f} vs R(Branch-Mihran) {math.sqrt(R2_bm):.4f}")
        out &= abs(zq_sim / tube.lam_q - 1) < 0.03 and abs(tube.Rred / math.sqrt(R2_bm) - 1) < 0.02
    return out


def v3():
    from designs import default_design
    ok = True
    for sc in (False, True):
        tube = K.Tube(K_uP=0.4, N=64)
        if not sc:
            tube.Ksc = 0.0
        cavs, drifts, Pin = default_design(tube, 6)
        r = K.simulate(tube, cavs, drifts, Pin)
        if not r["ok"]:
            print("V3 run failed", r)
            return False
        print(f"V3 energy balance (space charge {'on' if sc else 'off'}): eta_e {r['eta_e']:.4f},"
              f" residual {r['dE_balance']*100:+.3f} % of beam power")
        ok &= abs(r["dE_balance"]) < (0.002 if not sc else 0.02)
    return ok


if __name__ == "__main__":
    res = dict(V1=v1(), V2=v2(), V3=v3())
    print("PASS" if all(res.values()) else "FAIL", res)
