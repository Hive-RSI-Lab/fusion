"""Benchmark 1: neoclassical module against the published NTSS output (Lascas Neto et al., Zenodo 11302192).
Same equilibrium, DKES table and converged plasma profiles; compares thermal D11, the neoclassical
electron/ion heat fluxes and the ambipolar E_r. Usage: bench_ntss.py out.json"""
import json, sys
import numpy as np
import neo, dkes, physics as ph
E = ph.E
out = {}
B0 = {"onlyQI": 8.2461, "QI_Er_finiteb": 7.79, "QI_Er_Vacuum": None}
import os
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "..", "data")
for c in B0:
    t = np.genfromtxt(f"{D}/ntss_{c}.tsv", skip_header=1)
    r, ne, nD, nT, nHe, Te, TD, TT, Er = t[:, :9].T
    ne, nD, nT, nHe = [x * 1e20 for x in (ne, nD, nT, nHe)]
    B = B0[c] or float(open(f"{D}/ntss_{c}.B0").read())
    tab = dkes.D11Table(f"{D}/dkes_{c}.npz")
    p = neo.NeoParams(12.2, r[-1], B, 2.5, None, table=tab)
    ni = nD + nT; Ti = TD
    g = lambda x: np.gradient(x, r)
    ce = (ni + 4 * nHe) / ne; ci = 4 * nHe / ni
    D1e, D2e, D3e = neo.coefficients("e", Er * 1e3, r, ne, Te, ce, p, None)
    D1i, D2i, D3i = neo.coefficients("i", Er * 1e3, r, ni, Ti, ci, p, None)
    sel = [10, 20, 30, 40]
    R = {}
    R["r/a"] = (r[sel] / r[-1]).round(3).tolist()
    R["D11e_ours/ntss"] = (D1e / t[:, 15])[sel].round(3).tolist()
    ntDi = 0.5 * (t[:, 19] + t[:, 23])
    R["D11i_ours/ntss"] = (D1i / ntDi)[sel].round(3).tolist()
    d = lambda x: g(x) / x
    Ge, Qe, _ = neo.fluxes("e", Er * 1e3, r, ne, Te, d(ne), d(Te), ce, p, None)
    Gi, Qi, _ = neo.fluxes("i", Er * 1e3, r, ni, Ti, d(ni), d(Ti), ci, p, None)
    R["Qe_kW_m2 ours"] = (Qe / 1e3)[sel].round(2).tolist(); R["Qi_kW_m2 ours"] = (Qi / 1e3)[sel].round(2).tolist()
    R["FluxQeNeo ntss raw"] = t[sel, 49].tolist(); R["FluxQiNeo ntss raw"] = t[sel, 50].tolist()
    s = slice(3, -2)
    e1, nr, ei, ee = neo.ambipolar(r[s], ne[s], Te[s], ni[s], Ti[s], d(ne)[s], d(Te)[s], d(ni)[s], d(Ti)[s], ce[s], ci[s], p, None)
    pick = lambda x: np.interp(np.array(R["r/a"]) * r[-1], r[s], x).round(2).tolist()
    R["Er ntss kV/m"] = Er[sel].tolist(); R["Er ion root ours"] = pick(ei / 1e3); R["Er electron root ours"] = pick(ee / 1e3)
    R["n_roots"] = pick(nr)
    out[c] = R
json.dump(out, open(sys.argv[1], "w"), indent=1)
for c, R in out.items():
    print(c)
    for k, v in R.items(): print("  ", k, v)
