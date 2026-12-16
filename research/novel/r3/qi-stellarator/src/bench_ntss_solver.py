"""Benchmark 2: the full 1-D heat solver against the published NTSS burning-plasma runs.
Same DKES table, density and helium profile, edge temperature and anomalous law chi = 0.0065 P^0.75/n20.
The solver runs on the ion, electron and Maxwell-construction roots of E_r. NTSS's own root is read from its E_r
profile (onlyQI: E_r < 0 everywhere, ion root; QI_Er: E_r > 0 in the core, core electron root) and the summary
"matched_root" compares each NTSS case with the solver run on the same root (round-3 review fix: the first write-up
paired them the other way round).
Usage: bench_ntss_solver.py out.json"""
import json, sys, os, time
import numpy as np
import transport as T, dkes
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
CASES = {"onlyQI": (8.2461, 340.21, 12.04, 302, 1.68, 2.32), "QI_Er_finiteb": (7.79233, 342.60, 12.18, 314, 1.45, 1.79),
         "QI_Er_Vacuum": (8.72903, 331.02, 11.97, 305, 1.38, 1.50)}
out = {}
for c, (B, V, R, Pn, tau, fr) in CASES.items():
    t = np.genfromtxt(f"{D}/ntss_{c}.tsv", skip_header=1)
    rho = t[:, 0] / t[-1, 0]; a = t[-1, 0]
    N = 40; rc, _ = T.grid(N)
    fHe = np.interp(rc, rho, t[:, 4] / t[:, 1])
    iota = np.abs(t[:, 70])
    for fneo, root in ((1.0, "electron"), (1.2, "electron"), (1.0, "ion"), (1.0, "maxwell")):
        m = T.Machine(c, R, a, B, V=V, iota0=float(np.interp(2/3, rho, iota)), iota1=0.0, A_i=2.5, fusion=True, f_alpha=1.0,
                      table=dkes.D11Table(f"{D}/dkes_{c}.npz"))
        mod = T.Model(C_an=0.0065, kind="ntss", T_edge=float(t[-1, 5]), f_neo=fneo, root=root)
        pl = T.Plasma(lambda x: np.interp(x, rho, t[:, 1] * 1e20), [("He", 2, 4, fHe)])
        t0 = time.time()
        o = T.solve(m, mod, pl, 0.0, Te0=np.interp(rc, rho, t[:, 5]), Ti0=np.interp(rc, rho, t[:, 6]), N=N, max_steps=1500)
        w = lambda y: float(np.trapezoid(y * t[:, 71], t[:, 0]))
        e = 1.602e-16
        nion = t[:, 2] + t[:, 3] + t[:, 4]
        WN = 1.5 * w((t[:, 1] * t[:, 5] + nion * t[:, 6]) * 1e20 * e) / 1e6
        PaN = w(t[:, 14])
        out[f"{c} f_neo={fneo} root={root}"] = dict(
            converged=o["converged"], rel=o["rel"], seconds=round(time.time() - t0, 1),
            Te0=[o["Te0"], t[0, 5]], Ti0=[o["Ti0"], t[0, 6]],
            Te_half=[float(np.interp(.5, o["rho"], o["Te"])), float(np.interp(.5, rho, t[:, 5]))],
            W_MJ=[o["W_MJ"], WN], P_alpha=[o["P_alpha"], PaN], P_net=[o["P_net_heat"], Pn],
            tau_E_net=[o["tau_E_net"], tau], f_ren_net=[o["f_ren_net"], fr],
            Er_max_kVm=[max(o["Er_kVm"]), float(t[:, 8].max())], P_brems=o["P_brems"], P_line=o["P_line"], P_sync=o["P_sync"],
            tau_E_brems_only=[o["W_MJ"] / (o["P_alpha"] - o["P_brems"] - o["P_line"]), tau], beta=o["beta"],
            balance_rel=o["balance_rel"], Er_kVm_r03=[float(np.interp(0.3, o["rho"], o["Er_kVm"])), float(np.interp(0.3, rho, t[:, 8]))])
    Er_core = float(np.max(t[rho < 0.45, 8]))
    ntss_root = "electron" if Er_core > 1.0 else "ion"
    for root in ("ion", "electron", "maxwell"):
        r = out[f"{c} f_neo=1.0 root={root}"]
        out.setdefault("matched_root", {})[f"{c} solver {root}" + (" (= NTSS root)" if root == ntss_root else "")] = dict(
            ntss_root=ntss_root, ntss_Er_core_max_kVm=Er_core, W_ours=r["W_MJ"][0], W_ntss=r["W_MJ"][1],
            W_rel=r["W_MJ"][0] / r["W_MJ"][1] - 1, P_alpha_ours=r["P_alpha"][0], P_alpha_ntss=r["P_alpha"][1],
            Te0_ours=r["Te0"][0], Te0_ntss=r["Te0"][1])
json.dump(out, open(sys.argv[1], "w"), indent=1, default=float)
for k, v in out.items():
    if k == "matched_root":
        for kk, vv in v.items():
            print(kk, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in vv.items()})
        continue
    print(k, {a: ([round(float(x), 2) for x in b] if isinstance(b, list) else (round(float(b),4) if not isinstance(b,bool) else b)) for a, b in v.items()})
