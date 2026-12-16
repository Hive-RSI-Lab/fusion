"""Table-driven monoenergetic neoclassical coefficients from the published DKES databases of
Lascas Neto et al. (Zenodo 11302192, CC-BY-4.0) for nfp=2 quasi-isodynamic reactor equilibria.

`build(dkfile, out.npz)` parses a NTSS-format .dk file (cmul = nu/v [1/m], efield = E_r/(v B0), D11 for
B0 = 1 T) into a compact npz. `D11Table` interpolates log D11 in (r, log cmul, log efield).
Physical coefficient: D11(v) = (v/2) (m v / (Z e B0))^2 D11*;  the factor 1/2 is checked against the
NTSS thermal coefficients in bench_ntss.py.
"""
import sys
import numpy as np

EMIN = 1e-7      # stands for efield = 0 on the log axis


def parse(path):
    radii, blocks = [], []
    for line in open(path):
        s = line.rstrip("\n")
        if s.startswith(" c") or s.strip().startswith(">") or s.strip() in ("", "e"):
            continue
        t = s.split()
        if "r,R,B" in s:
            radii.append([float(x) for x in t[:7]]); blocks.append([])
        elif len(t) >= 5 and blocks:
            blocks[-1].append([float(x) for x in t[:3]])
    return np.array(radii), [np.array(b) for b in blocks]


def build(path, out):
    head, blocks = parse(path)
    nu = np.logspace(-6, 1, 57); ef = np.concatenate([[EMIN], np.logspace(-6, 0, 49)])
    LT = np.zeros((len(blocks), len(nu), len(ef)))
    for k, b in enumerate(blocks):
        cm = np.unique(np.round(np.log10(b[:, 0]), 3))
        rows = []
        for c in cm:
            q = b[np.abs(np.log10(b[:, 0]) - c) < 2e-3]
            q = q[np.argsort(q[:, 1])]
            good = q[:, 2] < 0
            q = q[good]
            x = np.log10(np.maximum(q[:, 1], EMIN))
            rows.append(np.interp(np.log10(ef), x, np.log10(-q[:, 2])))
        rows = np.array(rows)
        for j in range(len(ef)):
            LT[k, :, j] = np.interp(np.log10(nu), cm, rows[:, j])
    np.savez_compressed(out, head=head, nu=np.log10(nu), ef=np.log10(ef), L=LT.astype("f4"))


class D11Table:
    def __init__(self, npz, r_scale=1.0):
        """r_scale: linear size of the machine relative to the DKES equilibrium. cmul and D11* carry a
        length: cmul* = nu R / v fixes the similarity, D11*(dimensional) scales as L (D ~ v rho^2 / L)."""
        d = np.load(npz)
        self.head, self.nu, self.ef, self.L = d["head"], d["nu"], d["ef"], d["L"].astype(float)
        self.r = self.head[:, 0] * r_scale
        self.s = r_scale

    def __call__(self, r, cmul, efield):
        r, cmul, efield = np.broadcast_arrays(r, cmul, efield)
        s = self.s
        lx = np.log10(np.maximum(cmul * s, 1e-12)); ly = np.log10(np.maximum(np.abs(efield), EMIN))
        def idx(g, v):
            i = np.clip(np.searchsorted(g, v) - 1, 0, len(g) - 2)
            return i, (v - g[i]) / (g[i + 1] - g[i])
        i, fi = idx(self.r, np.clip(r, self.r[0], self.r[-1]))
        j, fj = idx(self.nu, lx)                                  # linear extrapolation below 1e-6
        k, fk = idx(self.ef, np.clip(ly, self.ef[0], self.ef[-1]))
        out = 0.0
        for a, wa in ((0, 1 - fi), (1, fi)):
            for b, wb in ((0, 1 - fj), (1, fj)):
                for c, wc in ((0, 1 - fk), (1, fk)):
                    out = out + wa * wb * wc * self.L[i + a, j + b, k + c]
        # D has the form v rho^2 f(nu L / v) / L
        return 10 ** out / s


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
