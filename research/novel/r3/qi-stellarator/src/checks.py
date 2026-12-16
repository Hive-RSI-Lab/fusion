"""Unit checks of the kernels against published or independently coded values. Writes results/checks.json."""
import json, os, sys
import numpy as np
import physics as ph
import neo
out = sys.argv[1]
res = {}
def chk(name, got, ref, tol, src):
    ok = abs(got / ref - 1) < tol
    res[name] = dict(got=float(got), ref=ref, rel=float(got / ref - 1), tol=tol, ok=bool(ok), ref_source=src)
    print(("ok  " if ok else "FAIL"), name, f"{got:.4g} vs {ref:.4g}")
# Reference values: UWFDM-1268 Table 6 tabulates the Bosch-Hale D-T rate to 3 digits; its Appendix code lists the same
# C1..C7, BG, mrc2 as physics.py digit for digit (checked by eye in round-3 attempt 8).
chk("sigmav_10keV", ph.sigmav_dt(10.), 1.14e-22, 0.005, "Heltemes, Moses, Santarius, UWFDM-1268 (2005) Table 6, Bosch-Hale D-T rate, 3 digits [X]; https://fti.neep.wisc.edu/fti.neep.wisc.edu/pdf/fdm1268.pdf")
chk("sigmav_20keV", ph.sigmav_dt(20.), 4.33e-22, 0.005, "Heltemes, Moses, Santarius, UWFDM-1268 (2005) Table 6, Bosch-Hale D-T rate, 3 digits [X]; https://fti.neep.wisc.edu/fti.neep.wisc.edu/pdf/fdm1268.pdf")
# e-i exchange against the NRL thermal equilibration rate: nu = 1.8e-19 sqrt(m1 m2) Z^2 n lnL/(m1 T2+m2 T1)^1.5 (cgs, eV)
ne, Te, Ti, A = 1e20, 10., 9., 2.5
lnL = ph.coulomb_log_e(ne, Te)
m1, m2 = ph.ME * 1e3, A * ph.MP * 1e3
nu = 1.8e-19 * np.sqrt(m1 * m2) * ne * 1e-6 * lnL / (m1 * Ti * 1e3 + m2 * Te * 1e3) ** 1.5
chk("p_ei_vs_NRL", ph.p_ei(ne, Te, Ti, [(ne, 1, A)]), 1.5 * ne * nu * (Te - Ti) * 1e3 * ph.E, 0.05, "NRL formulary equilibration rate")
# Stix split: closed form against numerical quadrature of int dy/(1+y^1.5)
ions = [(ne, 1, 2.5)]
Ec = 14.8 * 15 * 4 * (1 / 2.5) ** (2 / 3)
y = np.linspace(0, 3520 / Ec, 200001)
num = np.trapezoid(1 / (1 + y ** 1.5), y) / y[-1]
chk("stix_15keV", ph.stix_ion_fraction(15., ions, ne), num, 1e-3, "numerical quadrature")
# 1/nu limit of the thermal coefficient against its analytic scaling D ~ eps^1.5 T^3.5 (halve eps, double T: x4).
# Deep in 1/nu (n 1e21, T 0.5 keV) this must hold to 2 %; at 3 keV the plateau cap bends it (reported, loose tol).
p = neo.NeoParams(5.5, 0.5, 2.5, 1.0, lambda r: 0.9 + 0 * r)
r = np.array([0.25]); o = np.ones(1)
for tag, n_, T_, tol_ in (("one_over_nu_scaling_deep", 1e21, 0.5, 0.02), ("one_over_nu_scaling_3keV_plateau_bent", 1e20, 3.0, 0.15)):
    D_a = neo.coefficients("e", np.zeros(1), r, n_ * o, T_ * o, 1 * o, p, 0.009 * o)[0][0]
    D_b = neo.coefficients("e", np.zeros(1), r, n_ * o, 2 * T_ * o, 1 * o, p, 0.0045 * o)[0][0]
    chk(tag, D_b / D_a, 2 ** 3.5 / 2 ** 1.5, tol_, "analytic 1/nu scaling eps^1.5 T^3.5")

# Global steady-state power balance of transport.solve: heat conducted out through the edge face (electrons + ions)
# must equal the net volume sources P_aux + P_alpha - P_rad, and with ions unheated the ion edge flux must equal the
# e-i exchange. (Added after the round-3 review: the earlier solver added +P_ei to the electrons as well.)
import transport as T
import w7x
o = T.solve(w7x.M, T.Model(C_an=2.5, c_pl=1.0), w7x.prof("gas", 0.6), 5.0)
chk("power_balance_w7x_gas_cond_vs_sources", o["P_cond_e"] + o["P_cond_i"], o["P_aux"] + o["P_alpha"] - o["P_rad"], 0.01,
    "steady-state energy conservation (edge conducted = P_aux + P_alpha - P_rad)")
chk("power_balance_w7x_gas_ion_flux_vs_exchange", o["P_cond_i"], o["P_exch"], 0.01,
    "ions have no source on an ECRH-only shot: ion edge flux = integral of p_ei")
res["power_balance_w7x_gas_cond_vs_sources"].update(Te0=o["Te0"], Ti0=o["Ti0"], P_exch=o["P_exch"])
import reactor
mR = reactor.machine()
f = reactor.shape_fn("peaked"); x = np.linspace(0, 1, 2001); kn = 2.2e20 / (np.sum(f(x) * 2 * x) / np.sum(2 * x))
plR = T.Plasma(lambda rr: kn * f(np.asarray(rr, float)), [("He", 2, 4, 0.10), ("W", 40, 184, 1e-5)])
rc, _ = T.grid(32); seed = 15.0 * (1 - rc ** 2) + 0.2
o = T.solve(mR, T.Model(C_an=2.5, T_edge=0.2), plR, 100.0, N=32, Te0=seed, Ti0=seed.copy(), max_steps=3000, tol=5e-5)
chk("power_balance_reactor_cond_vs_sources", o["P_cond_e"] + o["P_cond_i"], o["P_aux"] + o["P_alpha"] - o["P_rad"], 0.01,
    "steady-state energy conservation, Stellaris machine, peaked n 2.2e20, P_aux 100 MW, alpha heating")
res["power_balance_reactor_cond_vs_sources"].update(Te0=o["Te0"], Ti0=o["Ti0"], P_alpha=o["P_alpha"], P_exch=o["P_exch"],
                                                    converged=o["converged"])
json.dump(res, open(out, "w"), indent=1)
sys.exit(0 if all(v["ok"] for v in res.values()) else 1)
