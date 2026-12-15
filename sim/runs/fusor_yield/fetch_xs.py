#!/usr/bin/env python3
"""Build xs_h2.csv: hydrogen-ion / atom collision cross sections on H2 gas, from the numerical data tables of
T. Tabata and T. Shirai, "Analytic cross sections for collisions of H+, H2+, H3+, H, H2 and H- with hydrogen
molecules", At. Data Nucl. Data Tables 76, 1 (2000), as published by QST (www.qst.go.jp, JT-60 atomic data pages).

The tables hold measured points from several experiments. We bin them in log E (8 bins per decade), average log sigma
in each bin and interpolate log-log onto a fixed grid; outside a table's range the end value is held (flagged in the
'extrapolated' column of the printout). The authors' own analytic fits agree with the data to about 20 % RMS; take the
table here as good to about 30 %. Energies are LAB energies of the hydrogen projectile (eV); for deuterium use the
same velocity, i.e. sigma_D(K) = sigma_H(K/2) (isotope effect beyond that neglected).

Usage: fetch_xs.py [--out xs_h2.csv]   (needs network; the CSV is committed, so runs do not.)
"""
import argparse, re, sys, urllib.request
import numpy as np

BASE = "https://www.qst.go.jp/uploaded/attachment/{}.dat"
# column name: (QST attachment id, process as in Tabata & Shirai 2000)
PROC = {
    "p_cx":      (7698, "H+ + H2 -> fast H (charge transfer)"),
    "p_ion":     (7707, "H+ + H2 -> e (total ionisation: a slow ion is made)"),
    "h2p_cx":    (7734, "H2+ + H2 -> fast H2 (charge transfer)"),
    "h2p_hp":    (7722, "H2+ + H2 -> fast H+ (dissociation)"),
    "h2p_ion":   (7731, "H2+ + H2 -> e (total)"),
    "h3p_dest":  (7761, "H3+ + H2 -> H3+ destruction (total)"),
    "h3p_hp":    (7737, "H3+ + H2 -> fast H+"),
    "h3p_h2p":   (7740, "H3+ + H2 -> fast H2+"),
    "h3p_ion":   (7755, "H3+ + H2 -> e (total)"),
    "h_strip":   (7788, "H + H2 -> fast H+ (stripping)"),
    "h_ion":     (7800, "H + H2 -> e (total)"),
    "h2_dest":   (7806, "H2 + H2 -> fast H2 destruction"),
    "h2_ion":    (7809, "H2 + H2 -> fast H2+ (projectile ionisation)"),
}
GRID = np.logspace(2, 5, 31)   # 100 eV - 100 keV


def parse(txt):
    xs, ys = [], []
    for i in range(1, 20):
        mx, my = re.search(rf"XDATA{i}=(.*)", txt), re.search(rf"YDATA{i}=(.*)", txt)
        if not mx:
            break
        x = [float(v) for v in mx.group(1).replace(" ", "").split(",") if v]
        y = [float(v) for v in my.group(1).replace(" ", "").split(",") if v]
        xs += x[:len(y)]; ys += y[:len(x)]
    xs, ys = np.array(xs), np.array(ys)
    ok = (xs > 0) & (ys > 0)
    return xs[ok], ys[ok]


def table(xs, ys):
    lx, ly = np.log10(xs), np.log10(ys)
    edges = np.arange(np.floor(lx.min() * 8) / 8, lx.max() + 0.126, 0.125)
    cx, cy = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (lx >= lo) & (lx < hi)
        if m.any():
            cx.append(lx[m].mean()); cy.append(ly[m].mean())
    cx, cy = np.array(cx), np.array(cy)
    g = np.log10(GRID)
    out = 10 ** np.interp(g, cx, cy)            # np.interp holds the end values outside the range
    return out * 1e-4, (g < cx[0]) | (g > cx[-1])   # cm^2 -> m^2


ap = argparse.ArgumentParser(); ap.add_argument("--out", default="xs_h2.csv"); a = ap.parse_args()
cols, flags = {}, {}
for k, (aid, desc) in PROC.items():
    req = urllib.request.Request(BASE.format(aid), headers={"User-Agent": "Mozilla/5.0"})
    txt = urllib.request.urlopen(req, timeout=30).read().decode("latin-1")
    xs, ys = parse(txt)
    cols[k], flags[k] = table(xs, ys)
    print(f"{k:9s} {desc:48s} data {xs.min():.3g}-{xs.max():.3g} eV, held outside: "
          f"{', '.join(f'{e:.0f}' for e in GRID[flags[k]]) or 'none'}", file=sys.stderr)
with open(a.out, "w") as f:
    f.write("# Tabata & Shirai, ADNDT 76, 1 (2000), QST data tables; sigma in m^2 on H2 targets; E = H-projectile "
            "lab energy (eV); log-binned average, end values held outside the data. Built by fetch_xs.py\n")
    f.write("E_eV," + ",".join(cols) + "\n")
    for i, E in enumerate(GRID):
        f.write(f"{E:.4g}," + ",".join(f"{cols[k][i]:.4e}" for k in cols) + "\n")
print("wrote", a.out)
