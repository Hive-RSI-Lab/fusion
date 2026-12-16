"""Build results/hot_K.json: the hot-electron power coefficient K(R, f_cold, W_h) from hot_mc.py (4 processes, ~10 min).
run.sh skips it when the table exists (REBUILD_K=1 forces it)."""
import json, os, sys, itertools
from multiprocessing import Pool
from hot_mc import solve_D, run
import numpy as np
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
RS, FC, WH = (2.5, 4.5, 8.0, 14.0), (0.03, 0.1, 0.3), (30., 100., 212., 400.)


def job(a):
    R, f, W = a
    r = solve_D(R, W, f_cold=f, W_cut=2.0 * W, W_src=min(20., W / 5), Wc_min=min(5., W / 20))
    return {k: float(v) for k, v in r.items()}


def decay_check():
    """Pitch scattering only: MC loss rate of a fixed-energy shell against the finite-difference eigenvalue."""
    out = []
    for R in (2.5, 4.5, 10.0):
        xb = np.sqrt(1 - 1 / R); n = 800
        x = np.linspace(0, xb, n + 1); h = x[1]
        A = np.zeros((n, n))                      # unknowns x_0..x_{n-1}; reflect at 0, zero at xb
        for i in range(n):
            ap = 1 - (x[i] + h / 2) ** 2; am = 1 - (x[i] - h / 2) ** 2
            A[i, i] += (ap + am) / h ** 2
            if i + 1 < n: A[i, i + 1] -= ap / h ** 2
            A[i, abs(i - 1)] -= am / h ** 2
        lam = np.sort(np.linalg.eigvals(A).real)[0]       # decay rate = lam * nuD/2
        rng = np.random.default_rng(3); N = 20000; xi = rng.uniform(0, xb * .7, N); dt = 0.002; alive = []; 
        for it in range(int(2.4 / lam / dt) * 2):
            a, b = rng.normal(size=(2, len(xi))) * np.sqrt(dt)
            s = np.sqrt(1 - xi ** 2); X = s + a * xi; Z = xi - a * s
            xi = np.abs(Z) / np.sqrt(X * X + b * b + Z * Z); xi = xi[xi < xb]; alive.append(len(xi))
        k = len(alive); i1 = k // 4; i2 = 3 * k // 4
        mc = np.log(alive[i1] / alive[i2]) / ((i2 - i1) * dt)
        out.append(dict(R=R, eigen_rate=lam / 2, mc_rate=float(mc), ratio=float(mc / (lam / 2))))
    return out


if __name__ == "__main__":
    with Pool(4) as p:
        rows = p.map(job, list(itertools.product(RS, FC, WH)), chunksize=1)
    json.dump(dict(R=RS, f_cold=FC, W_h=WH, rows=rows, decay_check=decay_check()),
              open(os.path.join(RES, "hot_K.json"), "w"), indent=0)
