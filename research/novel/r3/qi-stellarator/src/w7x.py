"""W7-X: calibrate the anomalous coefficient on a turbulence-dominated gas-fuelled ECRH discharge, then
predict (no further fitting) the 2018 pellet discharges, the 2025 stored-energy record and the power degradation.

Machine and shots: Bozhenkov et al., Nucl. Fusion 60 (2020) 066011 [M]; 2025 record: Grulke et al., IAEA FEC 2025
overview [M] (W 1.8 MJ, Te = Ti = 2.8 keV, n Ti tau 1.12e20 keV s/m3; heating power and density not given there).
Density profiles are shapes read off the text of the papers (flat inside rho 0.8; peaked after pellets) [A].
Usage: w7x.py results/w7x.json
"""
import json, sys
import numpy as np
from scipy.optimize import brentq
from transport import Machine, Model, Plasma, solve

M = Machine("W7-X", R=5.5, a=0.5, B=2.52, V=30.0, iota0=0.86, iota1=0.12, eps_eff0=0.009, A_i=1.0)
IMP = [("O", 8, 16, 0.5 / 56)]                  # Zeff 1.5 with oxygen


def prof(shape, nbar, fe=0.15):
    """ne(rho) with line average nbar (1e20)."""
    sh = {"gas": lambda r: (1 - fe) * (1 - r ** 10) + fe,
          "pellet": lambda r: 0.95 * (1 - r ** 2) + 0.05,
          "pellet_steep": lambda r: 0.95 * (1 - r ** 2) ** 1.5 + 0.05}[shape]
    x = np.linspace(0, 1, 401)
    k = nbar * 1e20 / np.trapezoid(sh(x), x)
    return Plasma(ne=lambda r: k * sh(np.asarray(r, float)), imps=IMP)


C_PL = 1.0      # banana-plateau floor of the analytic neoclassical model, checked in neo_check()
# name -> (Model options, calibration shot, f_ren target). "gas": the steady, turbulence-dominated state.
# "pellet": the best transient state, taken as if it were steady: an upper bracket for the stellarator.
KINDS = {"gas-cal": (dict(), "gas", 0.70),
         "gas-cal f_red 8": (dict(f_red=8.0), "gas", 0.70),
         "gas-cal no switch": (dict(f_red=1.0), "gas", 0.70),
         "gas-cal h_edge 5": (dict(h_edge=5.0), "gas", 0.70),
         "gas-cal local gB": (dict(kind="gB"), "gas", 0.70),
         "gas-cal powerlaw": (dict(kind="powerlaw"), "gas", 0.70),
         "pellet-cal": (dict(), "pellet", 1.30)}


def neo_check():
    """Neoclassical share on the measured post-pellet profile (T 3 keV parabolic, n0 0.8-1e20)."""
    from transport import composition, neo_fluxes
    rf = np.array([0.3, 0.5, 0.65]); T = 0.1 + 2.9 * (1 - rf ** 2); dT = -5.8 * rf / M.a
    out = {"measured": "total neoclassical 40-50% of 2.6-4.9 MW ECRH inside r 0.3 m (Bozhenkov 2020)"}
    for c_pl in (0.0, 1.0, 2.0):
        for n0 in (0.8, 1.0):
            n = n0 * 1e20 * (0.95 * (1 - rf ** 2) + 0.05); dn = -n0 * 1.9e20 * rf / M.a
            ni, nz, z = composition(n, IMP); imp = sum(Z ** 2 * q for _, Z, _, q in nz) / ni
            o = neo_fluxes(M, Model(c_pl=c_pl), rf, n, T, T, ni, dn, dT, dT, dn * ni / n, z, imp)
            Q = (o["Qe"] + o["Qi"]) * 2 * M.V * rf / M.a / 1e6
            out[f"c_pl {c_pl} n0 {n0}"] = dict(rho=rf, P_neo_MW=Q.round(2), Er_kVm=(o["Er"] / 1e3).round(1))
    return out


def run(mod, shape, nbar, P, m=M):
    o = solve(m, mod, prof(shape, nbar), P)
    r = {k: o[k] for k in ("converged", "W_MJ", "ne0", "ne_line", "Te0", "Ti0", "beta", "P_abs", "P_rad", "tau_E_abs",
                           "f_ren_abs", "f_ren_net", "P_neo_frac_max")}
    rf = np.array(o["rho_f"])
    mid = (rf > 0.4) & (rf < 0.7)
    r["chi_an_mid"] = float(np.mean(np.array(o["chi_an_f"])[mid]))
    r["chi_neo_mid"] = float(np.mean(0.5 * (np.array(o["chi_neo_e_f"]) + np.array(o["chi_neo_i_f"]))[mid]))
    r["neo_share_mid"] = float(np.mean(np.array(o["neo_share"])[mid]))
    r["Er_mid"] = float(np.mean(np.array(o["Er_kVm"])[mid]))
    r["prof"] = {k: np.round(np.array(o[k]) / (1e20 if k == "ne" else 1), 3).tolist()[::4] for k in ("rho", "ne", "Te", "Ti")}
    return r


def calibrate(kw, target=0.70, nbar=0.6, P=5.0, shape="gas"):
    """C_an that gives f_ren (absorbed power) = target."""
    kw = dict(c_pl=C_PL, **kw)
    f = lambda lc: solve(M, Model(C_an=np.exp(lc), **kw), prof(shape, nbar), P)["f_ren_abs"] - target
    return float(np.exp(brentq(f, np.log(1e-2), np.log(3e2), xtol=0.01)))


def slope(mod, shape, nbar, Ps=(2.5, 5.0, 10.0)):
    W = [solve(M, mod, prof(shape, nbar), P)["W_MJ"] / P for P in Ps]
    return float(np.polyfit(np.log(Ps), np.log(W), 1)[0])


if __name__ == "__main__":
    out = {"measured": {
        "gas 20180920.017": "P 5 MW, line n 0.6, Ti <= 1.6 keV, f_ren 0.70, loss/neoclassical ~10",
        "pellet 20171207.006 / 20181016.037": "P 2.6-4.9 MW, W 1.1-1.15 MJ, T ~3 keV, f_ren ~1.3 (short plateau), neoclassical ~50% to 30 cm",
        "record 2025": "W 1.8 MJ, Te=Ti=2.8 keV, n Ti tau 1.12 (1e20 keV s/m3), ~2 s"}}
    out["neoclassical check"] = neo_check()
    for name, (kw, shot, tgt) in KINDS.items():
        C = calibrate(kw, tgt, 0.6 if shot == "gas" else 0.65, shape=shot)
        mod = Model(C_an=C, c_pl=C_PL, **kw)
        d = out[name] = {"C_an": C, "options": kw, "calibrated on": f"{shot}, f_ren {tgt}"}
        d["gas 5 MW"] = run(mod, "gas", 0.6, 5.0)
        for P in (3.5, 5.0):
            for nb in (0.6, 0.7):
                d[f"pellet {P} MW nbar {nb}"] = run(mod, "pellet", nb, P)
        rec = {}
        for P in (5.0, 7.0, 9.0, 12.0):      # record: density set so that W = 1.8 MJ
            f = lambda nb: solve(M, mod, prof("pellet", nb), P)["W_MJ"] - 1.8
            try:
                nb = brentq(f, 0.5, 2.5, xtol=0.01)
            except ValueError:
                continue
            r = run(mod, "pellet", nb, P)
            r["nTtau"] = r["ne0"] / 1e20 * r["Ti0"] * r["tau_E_abs"]
            rec[f"P {P} MW, W=1.8 by density"] = r
        d["record 2025"] = rec
        d["tau_E ~ P^x, gas"] = slope(mod, "gas", 0.6)
        d["tau_E ~ P^x, pellet"] = slope(mod, "pellet", 0.7)
        print(f"== {name}: C_an {C:.3f}  tau~P^{d['tau_E ~ P^x, gas']:.2f} (gas) P^{d['tau_E ~ P^x, pellet']:.2f} (pellet)")
        for k, r in [(k, v) for k, v in d.items() if isinstance(v, dict) and "W_MJ" in v] + list(rec.items()):
            print(f"  {k:28s} W {r['W_MJ']:.2f} n0 {r['ne0']/1e20:.2f} Te {r['Te0']:.2f} Ti {r['Ti0']:.2f} f_ren {r['f_ren_abs']:.2f}"
                  f" neo {r['neo_share_mid']:.2f} chi {r['chi_an_mid']:.2f}/{r['chi_neo_mid']:.2f} conv {r['converged']}"
                  + (f" nTtau {r['nTtau']:.2f}" if "nTtau" in r else ""))
    # calibration targets over the measured spread and density / edge assumptions
    sens = {}
    for tgt in (0.6, 0.7, 0.8, 0.9, 1.0, 1.1):
        sens[f"f_ren target {tgt}"] = calibrate({}, target=tgt)
    for Te in (0.05, 0.2):
        sens[f"T_edge {Te}"] = calibrate({"T_edge": Te})
    for nb in (0.4, 0.8):
        sens[f"nbar {nb}"] = calibrate({}, nbar=nb)
    out["C_an sensitivity (gBg)"] = sens
    print(sens)
    json.dump(out, open(sys.argv[1], "w"), indent=1, default=lambda x: x.tolist())
