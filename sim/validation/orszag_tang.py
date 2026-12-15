#!/usr/bin/env python3
"""AthenaK Orszag-Tang vortex (2-D ideal MHD, shocks and current sheets by t = 0.5).

There is no analytic solution, so this is a consistency validation, not a comparison with published
numbers. Thresholds below were set before the first run.
  1. Conservation over the run (periodic box): total mass and total energy, |change| / initial < 1e-11;
     net momentum (zero at t = 0) / total mass < 1e-11.
  2. Constrained transport: max |div B| * dx / max |B| < 1e-5 at t = 0.5 (output is float32).
  3. Point symmetry: the set-up is symmetric under (x, y) -> (-x, -y) (rho even, v and B odd), so
     max |rho(x,y) - rho(-x,-y)| / max rho < 1e-4 at t = 0.5.
  4. Self-convergence of density at t = 0.5: L1 |rho_N - rho_ref| (rho_ref = the finest grid,
     block-averaged to N) must fall with N, and the order from the two coarsest grids must be >= 0.7
     (shocks make L1 convergence first order at best).
"""
import argparse, glob, math, os, re, shutil, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("SIMLAB_LIB", os.path.join(HERE, "..", "lib")))
import simlab

ap = argparse.ArgumentParser()
ap.add_argument("--nx", default="128,256,512,1024", help="grids; the last is the reference")
ap.add_argument("--tlim", type=float, default=0.5)
ap.add_argument("--recon", default="plm")
ap.add_argument("--rsolver", default="hlld")
ap.add_argument("--out", default="result.json")
a = ap.parse_args()


def read_vtk(path):
    """Legacy binary STRUCTURED_POINTS from AthenaK: returns ({name: array[ny, nx]}, time)."""
    raw = open(path, "rb").read()
    t = float(re.search(rb"time= *([0-9.eE+-]+)", raw).group(1))
    dims = [int(x) for x in re.search(rb"DIMENSIONS (\d+) (\d+) (\d+)", raw).groups()]
    nx, ny = [d - 1 if d > 1 else 1 for d in dims[:2]]
    out, pos = {}, 0
    for m in re.finditer(rb"SCALARS (\S+) float\nLOOKUP_TABLE default\n", raw):
        start = m.end()
        arr = np.frombuffer(raw, dtype=">f4", count=nx * ny, offset=start).astype(np.float64)
        out[m.group(1).decode()] = arr.reshape(ny, nx)
    return out, t


deck = os.path.join(HERE, "athenak", "orszag_tang.athinput")
work = os.path.abspath(os.path.dirname(a.out) or ".")
nxs = [int(x) for x in a.nx.split(",")]
runs, checks, wall = {}, [], {}
for n in nxs:
    d = os.path.join(work, f"ot_{n}")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    ov = {"mesh/nx1": n, "mesh/nx2": n, "meshblock/nx1": n, "meshblock/nx2": n,
          "time/tlim": a.tlim, "mhd/reconstruct": a.recon, "mhd/rsolver": a.rsolver,
          "output2/dt": a.tlim, "output3/dt": a.tlim, "output4/dt": a.tlim}
    if a.recon != "plm":
        ov["mesh/nghost"] = 3
    wall[n] = simlab.run_athena(deck, ov, d, log=os.path.join(d, "athena.log"))
    fields = {}
    for f in sorted(glob.glob(os.path.join(d, "vtk", "*.vtk"))):
        if not f.endswith(".00001.vtk"):
            continue
        v, t = read_vtk(f)
        fields.update(v)
    hst = np.loadtxt(os.path.join(d, "OT.mhd.hst"))
    runs[n] = dict(fields=fields, t=t, hst=hst)
    print(f"N={n}: t={t:.4f}, fields {sorted(fields)}, wall {wall[n]:.1f} s", flush=True)

rows = {}
for n in nxs:
    r = runs[n]; h = r["hst"]; f = r["fields"]
    # hst columns: time dt mass 1-mom 2-mom 3-mom tot-E 1-KE 2-KE 3-KE 1-ME 2-ME 3-ME
    dm = abs(h[-1, 2] - h[0, 2]) / h[0, 2]
    de = abs(h[-1, 6] - h[0, 6]) / h[0, 6]
    dp = max(abs(h[:, 3]).max(), abs(h[:, 4]).max()) / h[0, 2]
    dx = 1.0 / n
    bmag = np.sqrt(f["bcc1"] ** 2 + f["bcc2"] ** 2 + f["bcc3"] ** 2)
    divb = float(abs(f["divb"]).max() * dx / bmag.max())
    rho = f["dens"]
    sym = float(abs(rho - rho[::-1, ::-1]).max() / rho.max())
    rows[n] = dict(t=r["t"], mass_change=dm, energy_change=de, net_momentum=dp, divb_rel=divb,
                   sym_rel=sym, rho_max=float(rho.max()), rho_min=float(rho.min()),
                   KE=float(h[-1, 7] + h[-1, 8] + h[-1, 9]), ME=float(h[-1, 10] + h[-1, 11] + h[-1, 12]),
                   wall_s=wall[n])
    tag = f"N={n}"
    for name, val, tol in [("mass change", dm, 1e-11), ("total-energy change", de, 1e-11),
                           ("net momentum / mass", dp, 1e-11), ("max|divB| dx/max|B|", divb, 1e-5),
                           ("rho point-symmetry error", sym, 1e-4)]:
        c = simlab.check(f"{tag}: {name}", val, 0.0, abs_tol=tol)
        checks.append(c)

ref_n = nxs[-1]; ref = runs[ref_n]["fields"]["dens"]
l1 = {}
for n in nxs[:-1]:
    k = ref_n // n
    coarse = ref.reshape(n, k, n, k).mean(axis=(1, 3))
    l1[n] = float(abs(runs[n]["fields"]["dens"] - coarse).mean())
ns = nxs[:-1]
orders = [math.log(l1[ns[i]] / l1[ns[i + 1]]) / math.log(ns[i + 1] / ns[i]) for i in range(len(ns) - 1)]
mono = all(l1[ns[i + 1]] < l1[ns[i]] for i in range(len(ns) - 1))
c = simlab.check(f"density L1 vs N={ref_n} falls with N", float(mono), 1.0, abs_tol=0.0); checks.append(c)
if orders:
    c = simlab.check(f"density convergence order N={ns[0]}->{ns[1]} >= 0.7", orders[0], 1.0, abs_tol=0.3)
    c["passed"] = bool(orders[0] >= 0.7); checks.append(c)
for n in ns:
    print(f"N={n}: L1(rho - ref) = {l1[n]:.3e}")
print("orders", ["%.2f" % o for o in orders])

simlab.write_result(a.out, dict(test="orszag_tang", code="AthenaK", recon=a.recon, rsolver=a.rsolver,
                                tlim=a.tlim, runs={str(k): v for k, v in rows.items()},
                                l1_vs_ref={str(k): v for k, v in l1.items()}, orders=orders, checks=checks,
                                passed=all(c["passed"] for c in checks),
                                note="no analytic solution: conservation, CT div B, symmetry and self-convergence only"))
for c in checks:
    print(("PASS " if c["passed"] else "FAIL ") + c["name"], "%.3g" % c["measured"])
sys.exit(0 if all(c["passed"] for c in checks) else 1)
