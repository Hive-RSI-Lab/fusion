"""Reviewer sensitivity: the track's own compress() (imported, unmodified) on the
track's grid, but with beta_flux extended past the measured 0.53, to test
whether the CT 'killed at measured transport' result depends on the grid cap.
Run from the track folder: python -I review/fjct_fluxloss_scan.py
"""
import sys, os, itertools, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import numpy as np
from ct_compress import compress, GRID
from common import q_eng

out = {}
keys = ["E_L", "a0", "n0", "T0_eV", "beta0", "v0"]
mesh = np.meshgrid(*[np.array(GRID[k]) for k in keys], indexing="ij")
f = {k: m.ravel() for k, m in zip(keys, mesh)}
for law in ("LM26_const4", "PCS_enhanced_0p52"):
    for bf in (0.53, 0.7, 0.9):
        for fohm in (0.0, 1.0):
            r = compress(f["E_L"], f["a0"], f["n0"], f["T0_eV"], f["beta0"], f["v0"], law,
                         beta_flux=bf, p=2.1, f_ohm=fohm, du=0.004)
            Q = np.where(r["reached"], 2.0 * r["Q_sci_in"], 0.0)
            j = int(np.nanargmax(Q))
            qe = q_eng(f["E_L"][j] / 0.7, f["E_L"][j], Q[j] * f["E_L"][j], 0.8)
            out[f"{law}_bflux{bf}_fohm{int(fohm)}"] = dict(Q_sci_max=float(Q[j]), Q_eng_eta0p7=float(qe),
                C=float(r["C_stag"][j]), at={k: float(f[k][j]) for k in keys})
print(json.dumps(out, indent=1))

# E_L beyond the 1 GJ grid edge, measured beta_flux 0.53, LM26 chi = 4
out2 = {}
g2 = dict(GRID); g2["a0"] = [1.0, 1.5, 2.0, 3.0]
for EL in (1e9, 3e9, 1e10):
    for fohm in (0.0, 1.0):
        keys2 = ["a0", "n0", "T0_eV", "beta0", "v0"]
        mesh = np.meshgrid(*[np.array(g2[k]) for k in keys2], indexing="ij")
        f2 = {k: m.ravel() for k, m in zip(keys2, mesh)}
        r = compress(EL, f2["a0"], f2["n0"], f2["T0_eV"], f2["beta0"], f2["v0"], "LM26_const4",
                     beta_flux=0.53, p=2.1, f_ohm=fohm, du=0.004)
        Q = np.where(r["reached"], 2.0 * r["Q_sci_in"], 0.0)
        j = int(np.nanargmax(Q))
        out2[f"LM26_EL{EL:.0e}_fohm{int(fohm)}"] = dict(Q_sci_max=float(Q[j]),
            Q_eng_eta0p7=float(q_eng(EL / 0.7, EL, Q[j] * EL, 0.8)), at={k: float(f2[k][j]) for k in keys2})
print(json.dumps(out2, indent=1))
