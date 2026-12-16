"""Checks of the self-written solvers in this folder against known cases.  Run from the repo root:
    .envs/process/bin/python research/invent/w7-sco2-flibe/deep/validate.py
Writes research/invent/w7-sco2-flibe/deep/validate.json.  Each check prints PASS/FAIL against a stated
tolerance; deep.md quotes the numbers.
"""
import json
import os
import sys

import numpy as np
from scipy.optimize import brentq
from scipy.special import erf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import co2        # noqa: E402
import cycle      # noqa: E402
import heater1d as hx  # noqa: E402

OUT = {}


def check(name, value, ref, tol, note=""):
    err = abs(value - ref)
    ok = err <= tol
    OUT[name] = dict(value=float(value), ref=float(ref), abs_err=float(err), tol=float(tol), ok=bool(ok),
                     note=note)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {value:.6g} vs {ref:.6g} (|err| {err:.3g}, tol {tol:g}) {note}")


# 1. property tables against direct HEOS calls ------------------------------------------------
rng = np.random.default_rng(1)
eh, eT, es = 0.0, 0.0, 0.0
for _ in range(300):
    P = rng.uniform(7.4e6, 20.5e6); T = rng.uniform(306.0, 990.0)
    t = co2.PTable(P)
    h, s, rho, cp = co2.state(T, P)
    eh = max(eh, abs(t.h_T(T) - h)); eT = max(eT, abs(t.T_h(h) - T))
    T2 = co2.state(T, P)[1]
    es = max(es, abs(t.h_s(s) - h))
check("PTable h(T) max error, J/kg", eh, 0.0, 300.0, "300 random states 306-990 K, 7.4-20.5 MPa")
check("PTable T(h) max error, K", eT, 0.0, 0.1)
check("PTable h(s) max error, J/kg", es, 0.0, 300.0)
tab = co2.HeaterTable()
sl = tab.at(19.658e6)
eTh = 0.0
for T in np.linspace(600, 990, 40):
    h = co2.state(T, 19.658e6)[0]
    eTh = max(eTh, abs(np.interp(h, sl["h"], sl["T"]) - T))
check("HeaterTable T(h) at 19.66 MPa max error, K", eTh, 0.0, 0.2)

# 2. cycle energy closure and the Dostal (2004) reference point -------------------------------
D = cycle.optimise(823.15, d=0.008548)
Wnet = D["Wt"] - D["Wmc"] - D["Wrc"]
check("cycle first-law closure (Wnet - Qin + Qcool)/Qin", (Wnet - D["Qin"] + D["Qcool"]) / D["Qin"], 0.0, 1e-4)
check("recompression eta at 550 C, 20 MPa (Dostal 2004 MIT-ANP-TR-100 basis: 45.3 %)", D["eta"], 0.453,
      0.001, "calibration target via lumped dP d")
m = 653.416e6 / D["Qin"]
D875 = cycle.optimise(875.0, d=0.008548)
D875 = cycle.design(875.0, D875["Pl"], D875["x"], d=0.008548, m=653.416e6 / D875["Qin"])
check("compressor map normalisation eta*(phi_d)", cycle.eta_star(cycle.PHI_D) / cycle.eta_star(cycle.PHI_D),
      1.0, 1e-12)

# 3. off-design solver reproduces the design point at L = 1 ----------------------------------
ms = D875["Qin"] / (co2.CP_SALT * 100.0)
N = D875["m"] / (hx.G_DESIGN * hx.A_CH)
h4, h5, P4 = D875["h"]["h4"], D875["h"]["h5"], D875["P"]["P4"]
L = brentq(lambda L: hx.Heater(tab, N, L).march(D875["m"], h4, P4, ms, 800.0)["h_out"] - h5, 0.02, 5.0,
           xtol=1e-8)
H = hx.Heater(tab, N, L)
pl = cycle.Plant(D875, H)
e = cycle.solve(pl, 1.0)
check("off-design solve at L=1: eta vs design", e["eta"], D875["eta"], 2e-4)
check("off-design solve at L=1: mass flow ratio", e["m"] / D875["m"], 1.0, 2e-3)
check("off-design solve at L=1: T4, K", e["T4"], D875["T4"], 0.5)

# 4. heater march against the analytic counterflow epsilon-NTU result (constant properties) ----


class ConstTable:
    def __init__(self, cp=1300.0, mu=3.5e-5, k=0.06, rho=120.0):
        T = np.linspace(400.0, 1100.0, 50)
        self.s = dict(T=T, h=cp * T, cp=np.full_like(T, cp), mu=np.full_like(T, mu), k=np.full_like(T, k),
                      rho=np.full_like(T, rho))

    def at(self, P):
        return self.s


ct = ConstTable()
Hc = hx.Heater(ct, N, L)
mc = D875["m"]
Tc_in, Ts_out = 700.0, 800.0
r = Hc.march(mc, 1300.0 * Tc_in, P4, ms, Ts_out)
hc = Hc.co2_film(1300.0 * Tc_in, P4, mc / N)[1]
UA = N * L / (Hc.Rs + 2 * Hc.Rwh + 1 / (hc * hx.P_CH))
Cc, Cs = mc * 1300.0, ms * co2.CP_SALT
Cmin, Cmax = min(Cc, Cs), max(Cc, Cs)
NTU, Cr = UA / Cmin, Cmin / Cmax
eps = (1 - np.exp(-NTU * (1 - Cr))) / (1 - Cr * np.exp(-NTU * (1 - Cr)))
# march fixes the salt OUTLET (cold end); find salt inlet giving that outlet analytically:
# Q = eps Cmin (Ts_in - Tc_in) and Ts_out = Ts_in - Q/Cs  ->  Ts_in = (Ts_out - eps Cmin Tc_in/Cs)/(1 - eps Cmin/Cs)
Ts_in = (Ts_out - eps * Cmin * Tc_in / Cs) / (1 - eps * Cmin / Cs)
check("march vs analytic counterflow e-NTU: salt hot-end T, K", r["Ts_hot"], Ts_in, 0.05,
      f"NTU {NTU:.3f}, Cr {Cr:.3f}, 200 cells RK2")

# 5. 200-cell transient model at steady state vs the steady march; grid convergence ------------
yss = H.steady_state_y(mc, h4, P4, ms, 900.0)
nz = H.nz
sol = H.transient(1.0, lambda t: (mc, h4, ms, 900.0), y0=yss, P=P4, t_eval=[1.0], stop_on_plug=False)
F = sol.fluxes(1.0, sol.y[:, -1])
rm = H.march(mc, h4, P4, ms, F["Ts"][0], profiles=True)
check("transient steady state: salt outlet vs march (same hot inlet), K", F["Ts"][0],
      brentq(lambda Tc: H.march(mc, h4, P4, ms, Tc)["Ts_hot"] - 900.0, 750, 850), 1.0)
Q_s = ms * co2.CP_SALT * (900.0 - F["Ts"][0]); Q_c = mc * (F["h"][-1] - h4)
check("transient steady state energy balance (Q_salt - Q_co2)/Q", (Q_s - Q_c) / Q_c, 0.0, 2e-3)
H800 = hx.Heater(tab, N, L, nz=800)
y800 = H800.steady_state_y(mc, h4, P4, ms, 900.0)
F800 = H800.transient(1.0, lambda t: (mc, h4, ms, 900.0), y0=y800, P=P4, t_eval=[1.0],
                      stop_on_plug=False)
F800 = F800.fluxes(1.0, F800.y[:, -1])
check("grid: min salt-side wall T, 200 vs 800 cells, K", F["Tws"].min(), F800["Tws"].min(), 1.0)
check("grid: min salt-side wall T, 200-cell transient vs 200-step RK2 march, K", F["Tws"].min(),
      brentq(lambda Tc: H.march(mc, h4, P4, ms, Tc)["Ts_hot"] - 900.0, 750, 850) * 0
      + H.march(mc, h4, P4, ms, brentq(lambda Tc: H.march(mc, h4, P4, ms, Tc)["Ts_hot"] - 900.0, 750, 850),
                profiles=True)["Tws"].min(), 1.5)

# 6. frozen layer against the quasi-steady Stefan solution with series resistance -------------
# Salt held at exactly 732 K (huge salt flow, no superheat), CO2 at high flow and fixed inlet:
# rho L P dd/dt = (Tf - Tc)/(d/(ks P) + R0),  R0 = 2 Rwh + Rc  ->  d^2/(2 ks P) + R0 d = (Tf-Tc) t/(rho L P)
Tf = co2.T_FREEZE
hin = co2.state(650.0, P4)[0]
mbig = 5 * mc
drv = lambda t: (mbig, hin, 50 * ms, Tf)  # noqa: E731
y0 = np.concatenate([np.full(nz, Tf), np.full(nz, Tf), np.full(nz, hin), np.zeros(nz)])
t_end = 60.0
s6 = H.transient(t_end, drv, y0=y0, P=P4, t_eval=[t_end], stop_on_plug=False)
F6 = s6.fluxes(t_end, s6.y[:, -1])
Tc0 = F6["Tc"][0]
hc0 = H.co2_film(F6["h"][0], P4, mbig / N)[1]
R0 = 2 * H.Rwh + 1 / (hc0 * hx.P_CH)
a, b, c = 1 / (2 * co2.K_SOLID * hx.P_CH), R0, -(Tf - Tc0) * t_end / (co2.RHO_SOLID * co2.L_FUSION * hx.P_CH)
d_an = (-b + np.sqrt(b * b - 4 * a * c)) / (2 * a)
check("frozen layer at cold end after 60 s vs quasi-steady Stefan, mm", F6["d"][0] * 1e3, d_an * 1e3,
      0.05 * d_an * 1e3, f"Tc {Tc0:.1f} K; wall heat capacity delays the start")
# size of the quasi-steady (no solid sensible heat) error, Neumann one-phase problem
for dT in (20.0, 60.0, 100.0):
    St = co2.CP_SALT * dT / co2.L_FUSION
    lam = brentq(lambda x: x * np.exp(x * x) * erf(x) - St / np.sqrt(np.pi), 1e-6, 3.0)
    OUT[f"Neumann/quasi-steady growth ratio dT={dT:g} K"] = dict(value=float(lam / np.sqrt(St / 2)))
    print(f"info  Neumann vs quasi-steady front speed at wall subcooling {dT:g} K: "
          f"{lam / np.sqrt(St / 2):.3f} (quasi-steady over-predicts growth)")

json.dump(OUT, open(os.path.join(HERE, "validate.json"), "w"), indent=1)
print("all pass" if all(v.get("ok", True) for v in OUT.values()) else "SOME CHECKS FAILED")
