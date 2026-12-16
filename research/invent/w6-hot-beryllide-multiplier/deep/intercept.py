"""Deep simulation (W6 r1), part A2: uncollided interception of D-T source neutrons by the outboard bed.

Straight-line ray tracer from the same peaked source (rings, (1-rho^2)^2 x Jacobian x R; reactor/
neutronics/tokamak.py) to the first-wall surface of torus3d.py (revolved polygon).  Each first-wall hit
is classed: bed (R > R_CUT, |Z| < Z_CUT, not in a slot or ICRF port), slot, ICRF, inboard, divertor.
Also the first-wall AREA fractions of the same classes (the "f_cov" of the refuter's ledger is an area
or neutron-weighted coverage; both are reported).

Validation (run with --check): a point source at the centre of a sphere; fraction of rays hitting the
cap theta < theta0 must equal (1 - cos theta0)/2 (solid-angle law).
Run:  .envs/sys/bin/python research/invent/w6-hot-beryllide-multiplier/deep/intercept.py [--check]
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R0, A, KAPPA, DELTA, PEAK = 330.0, 113.0, 1.84, 0.33, 2.0
R_CUT, N_SLOT, W_SLOT = 330.0, 18, 10.0
ICRF_PHI, ICRF_W, ICRF_H = (45.0, 135.0, 225.0, 315.0), 100.0, 50.0


def fw_curve(n=181, n_keep=64):
    """Same construction as tokamak.layer_curves curve 0 (sol gap 2 in / 5 out / 15 top), decimated."""
    th = np.linspace(0.0, 2 * np.pi, n, endpoint=False)
    R = R0 + A * np.cos(th + np.arcsin(DELTA) * np.sin(th))
    Z = KAPPA * A * np.sin(th)
    dR = np.roll(R, -1) - np.roll(R, 1)
    dZ = np.roll(Z, -1) - np.roll(Z, 1)
    nR, nZ = dZ, -dR
    nn = np.hypot(nR, nZ)
    nR, nZ = nR / nn, nZ / nn
    phi = np.arctan2(nZ, nR)
    c, s2 = np.cos(phi), np.sin(phi) ** 2
    dist = c ** 2 * np.where(c >= 0, 5.0, 2.0) + s2 * 15.0
    R, Z = R + dist * nR, Z + dist * nZ
    idx = np.linspace(0, n, n_keep, endpoint=False).astype(int)
    return R[idx], Z[idx]


def inside(Rp, Zp, R, Z):
    """Vectorised even-odd point-in-polygon in (R, Z)."""
    ins = np.zeros(Rp.shape, bool)
    n = len(R)
    for i in range(n):
        r1, z1, r2, z2 = R[i], Z[i], R[(i + 1) % n], Z[(i + 1) % n]
        cond = (z1 > Zp) != (z2 > Zp)
        with np.errstate(divide="ignore", invalid="ignore"):
            xint = r1 + (Zp - z1) * (r2 - r1) / (z2 - z1)
        ins ^= cond & (Rp < xint)
    return ins


def trace(xyz, u, R, Z, smax=2000.0, step=2.0):
    """First exit point of rays xyz + s u from the revolved polygon (march, then bisection)."""
    n = len(xyz)
    s_lo = np.zeros(n)
    s_hi = np.full(n, np.nan)
    s = 0.0
    todo = np.ones(n, bool)
    while todo.any() and s < smax:
        s += step
        p = xyz[todo] + s * u[todo]
        out = ~inside(np.hypot(p[:, 0], p[:, 1]), p[:, 2], R, Z)
        ids = np.where(todo)[0]
        s_hi[ids[out]] = s
        s_lo[ids[~out]] = s
        todo[ids[out]] = False
    for _ in range(25):
        m = 0.5 * (s_lo + s_hi)
        p = xyz + m[:, None] * u
        out = ~inside(np.hypot(p[:, 0], p[:, 1]), p[:, 2], R, Z)
        s_hi = np.where(out, m, s_hi)
        s_lo = np.where(out, s_lo, m)
    return xyz + (0.5 * (s_lo + s_hi))[:, None] * u


def iso(n, rng):
    mu = rng.uniform(-1, 1, n)
    ph = rng.uniform(0, 2 * np.pi, n)
    st = np.sqrt(1 - mu ** 2)
    return np.column_stack([st * np.cos(ph), st * np.sin(ph), mu])


def source(n, rng, n_rho=16, n_theta=32):
    rho = (np.arange(n_rho) + 0.5) / n_rho
    th = (np.arange(n_theta) + 0.5) / n_theta * 2 * np.pi
    RHO, TH = np.meshgrid(rho, th, indexing="ij")
    dd = np.arcsin(DELTA)
    ang = TH + dd * np.sin(TH)
    R = R0 + A * RHO * np.cos(ang)
    Z = KAPPA * A * RHO * np.sin(TH)
    J = np.abs(A * np.cos(ang) * KAPPA * A * RHO * np.cos(TH)
               + A * RHO * np.sin(ang) * (1 + dd * np.cos(TH)) * KAPPA * A * np.sin(TH))
    w = ((1 - RHO ** 2) ** PEAK * J * R).ravel()
    k = rng.choice(w.size, n, p=w / w.sum())
    ph = rng.uniform(0, 2 * np.pi, n)
    return np.column_stack([R.ravel()[k] * np.cos(ph), R.ravel()[k] * np.sin(ph), Z.ravel()[k]])


def classify(p, z_cut):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    Rr = np.hypot(x, y)
    phi = np.degrees(np.arctan2(y, x)) % 360.0
    out = (Rr > R_CUT) & (np.abs(z) < z_cut)
    div = np.abs(z) >= z_cut
    icrf = np.zeros(len(p), bool)
    for pc in ICRF_PHI:
        a = np.radians(pc)
        icrf |= (np.abs(-np.sin(a) * x + np.cos(a) * y) < 0.5 * ICRF_W) & (np.cos(a) * x + np.sin(a) * y > 0) \
            & (np.abs(z) < ICRF_H)
    slot = np.zeros(len(p), bool)
    for k in range(N_SLOT):
        a = np.radians(10.0 + 20.0 * k)
        slot |= (np.abs(-np.sin(a) * x + np.cos(a) * y) < 0.5 * W_SLOT) & (np.cos(a) * x + np.sin(a) * y > 0)
    cls = np.full(len(p), "inboard", dtype=object)
    cls[div] = "divertor"
    cls[out & slot & ~icrf] = "slot"
    cls[out & icrf] = "icrf"
    cls[out & ~slot & ~icrf] = "bed"
    return cls


def area_fractions(R, Z, z_cut, n=400000, rng=None):
    """FW area by class: sample the revolved polygon surface uniformly (segment length x R weight)."""
    rng = rng or np.random.default_rng(2)
    R1, Z1 = np.roll(R, -1), np.roll(Z, -1)
    L = np.hypot(R1 - R, Z1 - Z)
    w = L * 0.5 * (R + R1)
    k = rng.choice(len(R), n, p=w / w.sum())
    t = rng.uniform(0, 1, n)
    # area element ~ R along the segment: accept-reject on R
    Rs = R[k] + t * (R1[k] - R[k])
    Zs = Z[k] + t * (Z1[k] - Z[k])
    keep = rng.uniform(0, 1, n) < Rs / np.maximum(R[k], R1[k])
    Rs, Zs = Rs[keep], Zs[keep]
    ph = rng.uniform(0, 2 * np.pi, len(Rs))
    p = np.column_stack([Rs * np.cos(ph), Rs * np.sin(ph), Zs])
    cls = classify(p, z_cut)
    area = 2 * np.pi * w.sum()
    return {c: float(np.mean(cls == c)) for c in ("bed", "slot", "icrf", "inboard", "divertor")}, area


def check():
    rng = np.random.default_rng(1)
    th = np.linspace(0, np.pi, 200)
    R, Z = 100 * np.sin(th), 100 * np.cos(th)           # half-circle: revolved = sphere r 100
    R = np.concatenate([R, [0.0]])[:-1]
    n = 200000
    xyz = np.zeros((n, 3))
    hit = trace(xyz, iso(n, rng), R, Z, step=5.0)
    rr = np.linalg.norm(hit, axis=1)
    res = []
    for t0 in (30.0, 60.0, 90.0, 120.0):
        f = np.mean(hit[:, 2] / rr > np.cos(np.radians(t0)))
        res.append((t0, float(f), (1 - np.cos(np.radians(t0))) / 2))
    print("sphere-cap check (theta0, MC, analytic):", [(a, round(b, 4), round(c, 4)) for a, b, c in res])
    print("radius of hits: mean %.3f (polygon chord-limited, expect ~99.98), max err %.3f" %
          (rr.mean(), np.abs(rr - 100).max()))
    return res


def main(z_cuts=(156.0, 140.0, 170.0, 185.0)):
    rng = np.random.default_rng(7)
    R, Z = fw_curve()
    n = 400000
    xyz = source(n, rng)
    hit = trace(xyz, iso(n, rng), R, Z)
    out = {}
    for zc in z_cuts:
        cls = classify(hit, zc)
        fr = {c: float(np.mean(cls == c)) for c in ("bed", "slot", "icrf", "inboard", "divertor")}
        af, area = area_fractions(R, Z, zc)
        out[str(zc)] = dict(neutron=fr, area=af, fw_area_m2=area / 1e4)
        print(f"Z_CUT {zc:5.0f}: uncollided neutron share {json.dumps({k: round(v, 4) for k, v in fr.items()})}")
        print(f"             FW area share         {json.dumps({k: round(v, 4) for k, v in af.items()})}"
              f"  (FW area {area / 1e4:.0f} m2)")
    out["sigma_bed"] = float(np.sqrt(out["156.0"]["neutron"]["bed"] * (1 - out["156.0"]["neutron"]["bed"]) / n))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", "intercept.json"), "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        main()
