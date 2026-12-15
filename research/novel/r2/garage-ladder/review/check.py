"""Independent reviewer check for the garage-ladder track (written by the round-2 verifier, not the track).

Recomputes, without importing the track's code:
 1. R_max for recovered energy E_ret >= 0.6 at C = 195 uF, L = 100 nH, two ways:
    (a) closed-form series-RLC reversal ratio, solved by bisection;
    (b) direct RK4 integration of L dI/dt = Vc - R I, C dVc/dt = -I, reading Vc at the first
        current zero (no use of the closed form).
 2. R2 bits from the stated priors (3-25 mOhm, 2 % per shot, 1 % systematic, 50 shots).
 3. Peak switch current in R2/R3b/R4 against the Hofstra FLASH gap rating (5-50 kV, 100 kA).
 4. FuZE anchor sensitivity: paper body gives a mean of 336 kA, abstract 370 kA; and the
    exponent implied by the paper's earlier 200 kA / 1e5 n point at 20 % D.
Run: python3 review/check.py  (numpy only, < 1 s)
"""
import math
import numpy as np

C, L = 195e-6, 100e-9
Z0 = math.sqrt(L / C)


def k_closed(R, L=L, C=C):
    z = R / (2 * math.sqrt(L / C))
    return math.exp(-math.pi * z / math.sqrt(1 - z * z))


def k_ode(R, L=L, C=C, V0=1.0):
    """Integrate the circuit until the current first returns to zero; return -Vc/V0 and I_peak."""
    w0 = 1 / math.sqrt(L * C)
    dt = (2 * math.pi / w0) / 20000
    I, V, t, Ipk = 0.0, V0, 0.0, 0.0

    def f(I, V):
        return (V - R * I) / L, -I / C
    while True:
        a1, b1 = f(I, V)
        a2, b2 = f(I + dt / 2 * a1, V + dt / 2 * b1)
        a3, b3 = f(I + dt / 2 * a2, V + dt / 2 * b2)
        a4, b4 = f(I + dt * a3, V + dt * b3)
        In = I + dt / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
        Vn = V + dt / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
        t += dt
        Ipk = max(Ipk, In)
        if t > 1e-7 and In <= 0:
            # linear interpolate V at the zero crossing
            fr = I / (I - In)
            return -(V + fr * (Vn - V)) / V0, Ipk
        I, V = In, Vn


def bisect(fn, target, lo, hi):
    for _ in range(80):
        m = 0.5 * (lo + hi)
        if fn(m) > target:
            lo = m
        else:
            hi = m
    return 0.5 * (lo + hi)


print(f"Z0 at 195 uF / 100 nH = {Z0*1e3:.3f} mOhm (track: 22.6)")
kt = math.sqrt(0.6)
R_cf = bisect(k_closed, kt, 1e-5, 0.04)
R_ode = bisect(lambda R: k_ode(R)[0], kt, 1e-5, 0.04)
print(f"R_max for E_ret>=0.6: closed form {R_cf*1e3:.3f} mOhm, ODE {R_ode*1e3:.3f} mOhm (track: 3.67)")
for R in (5e-3, 10e-3):
    print(f"  R={R*1e3:.0f} mOhm: k closed {k_closed(R):.4f}, k ODE {k_ode(R)[0]:.4f}, E_ret {k_closed(R)**2:.3f}")

# 2. R2 bits
Z90 = 1.2815515655446004
k_hi, k_lo = k_closed(3e-3), k_closed(25e-3)
sk = math.sqrt(0.02 ** 2 / 50 + 0.01 ** 2)
print(f"R2 k prior {k_lo:.3f}-{k_hi:.3f} (E_ret {k_lo**2:.3f}-{k_hi**2:.3f}); bits = {math.log2((k_hi-k_lo)/(2*Z90*sk)):.2f} (track: 4.69)")
for ks in (0.005, 0.03):
    s = math.sqrt(0.02 ** 2 / 50 + ks ** 2)
    print(f"  with k systematic {ks}: {math.log2((k_hi-k_lo)/(2*Z90*s)):.2f} bits")

# 3. switch current vs FLASH rating
GAP_IMAX, GAP_VMIN = 100e3, 5e3
print("\nPeak current through the switch (FLASH gap: 100 kA max, 5 kV min):")
for Lx in (80e-9, 100e-9, 200e-9):
    for R in (3e-3, 25e-3):
        k, ipk1 = k_ode(R, L=Lx)          # I_peak per volt of charge
        Vmax = GAP_IMAX / ipk1
        print(f"  R2  L={Lx*1e9:.0f} nH R={R*1e3:.0f} mOhm: I_peak at 5 kV = {ipk1*5e3/1e3:.0f} kA; "
              f"charge for 100 kA = {Vmax/1e3:.2f} kV")
for V in (6e3, 8e3):
    for Lx in (80e-9, 120e-9):
        print(f"  R3b V={V/1e3:.0f} kV L0={Lx*1e9:.0f} nH: short-circuit I_peak = {k_ode(8e-3, L=Lx)[1]*V/1e3:.0f} kA")
for Ip in (100e3, 150e3):
    for fr in (0.5, 0.8):
        print(f"  R4  pinch {Ip/1e3:.0f} kA at pinch fraction {fr}: bank/switch current {Ip/fr/1e3:.0f} kA")

# 4. FuZE anchor
Y0 = 4e7
for n in (4.1, 4.9):
    a = Y0 * (100 / 370) ** n
    b = Y0 * (100 / 336) ** n
    print(f"FuZE n={n}: Y(100 kA) anchored at 370 kA {a:.3g}, at 336 kA {b:.3g} (x{b/a:.2f})")
n_impl = math.log(4e7 / (1e5 / 0.2 ** 2)) / math.log(370 / 200)
print(f"Exponent implied by 1e5 n at 200 kA, 20 % D (scaled x25 to 100 % D) and 4e7 at 370 kA: n = {n_impl:.2f}")

# 5. Cost sensitivity [A]: switch upgrade to carry 125-300 kA, costed as 1-3 extra FLASH-gap equivalents
#    (CAD 2421 each = USD 1678 at the track's FX). Ranking metric copied from the track: weight*bits/geomean(cost).
GAP_CAD = 2421.0184
bits = {"R4": 4.790749560976106, "R0": 2.5822854087678904, "R1": 3.242010223901873, "R3b": 2.8993907561950323,
        "R2": 4.688376205677351}
w = {"R4": 1.0, "R2": 1.0, "R0": 0.3, "R1": 0.3, "R3b": 0.3}
marg = {"R4": (1681.15984, 4617.633824), "R0": (400, 900), "R1": (1160.3046, 2252.2558), "R3b": (830, 2650),
        "R2": (9327.461792, 14527.461792)}
print("\nSwitch-cost sensitivity, ladder-marginal basis (weighted bits per kCAD):")
for who in ("R2 pays", "R4 pays"):
    for extra in (1, 3):
        m = dict(marg)
        add = extra * GAP_CAD
        if who == "R2 pays":
            m["R2"] = (m["R2"][0] + add, m["R2"][1] + add)
        else:
            m["R4"] = (m["R4"][0] + add, m["R4"][1] + add)
        v = {r: w[r] * bits[r] / (math.sqrt(m[r][0] * m[r][1]) / 1000) for r in m}
        order = sorted(v, key=lambda r: -v[r])
        print(f"  {who}, +{extra} gap(s): " + ", ".join(f"{r} {v[r]:.2f}" for r in order))
