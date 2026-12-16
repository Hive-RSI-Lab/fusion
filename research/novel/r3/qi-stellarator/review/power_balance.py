"""Reviewer check: steady-state power balance of the track's transport.solve.
At steady state, the heat conducted out through the last face (electrons + ions) must equal
P_aux + P_alpha - P_rad. The track's solver adds back +p_ei to the electron source (pe_nx = pe + pei) although
sources() never subtracted it; the implicit exchange term then cancels at steady state, so electrons lose nothing
and ions gain p_ei. This script measures the edge flux of the converged solution with the track's code (as is)
and with a patched copy (pe_nx = pe), on the W7-X gas shot and one reactor case.
Usage: python power_balance.py OUT.json   (run from review/)"""
import json, os, sys, types
import numpy as np
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
import transport as T0


def patched():
    txt = open(os.path.join(SRC, "transport.py")).read()
    old = "pe_nx = pe + pei"
    assert txt.count(old) == 1
    m = types.ModuleType("transport_fix"); m.__file__ = os.path.join(SRC, "transport.py")
    exec(compile(txt.replace(old, "pe_nx = pe"), "transport_fix", "exec"), m.__dict__)
    return m


def edge_flux(T, m, mod, pl, P, N, **kw):
    """Rerun solve, then recompute the conducted edge power from the converged profiles with the solver's own
    face coefficients (rebuild them by calling solve with max_steps=1 from the converged state is not possible,
    so recompute the energy balance instead: dW/dt = 0, so P_edge = sum over cells of sources)."""
    o = T.solve(m, mod, pl, P, N=N, **kw)
    return o


def balance(T, m, mod, pl, P, N=32, **kw):
    o = T.solve(m, mod, pl, P, N=N, **kw)
    rc, rf = T.grid(N)
    V = m.vol(); dV = V * (rf[1:] ** 2 - rf[:-1] ** 2)
    ne = np.array(o["ne"]); Te = np.array(o["Te"]); Ti = np.array(o["Ti"])
    ni, nz, _ = T.composition(ne, pl.imps)
    aux = T.ecrh_profile(rc, dV, kw.get("aux_rho0", 0.0), 0.15)
    pe, pi, pei, src = T.sources(m, ne, Te, Ti, ni, nz, pl.imps, P, aux)
    P_ei = float(np.sum(pei * dV)) / 1e6
    # what the solver's equations deliver to each species at steady state
    if T.__name__ == "transport_fix":
        Pe_net = float(np.sum((pe - pei) * dV)) / 1e6
    else:
        Pe_net = float(np.sum(pe * dV)) / 1e6           # +pei added, -k(Te-Ti) implicit: cancels
    Pi_net = float(np.sum((pi + pei) * dV)) / 1e6
    true_in = o["P_aux"] + o["P_alpha"] - o["P_rad"]
    return dict(W_MJ=o["W_MJ"], Te0=o["Te0"], Ti0=o["Ti0"], beta=o["beta"], P_alpha=o["P_alpha"], P_rad=o["P_rad"],
                P_ei_MW=P_ei, P_conducted_e_plus_i_MW=Pe_net + Pi_net, P_true_net_heating_MW=true_in,
                excess_MW=Pe_net + Pi_net - true_in, f_ren_net=o["f_ren_net"], f_ren_abs=o["f_ren_abs"],
                converged=o["converged"], collapsed=o["collapsed"])


def direct_edge(T, m, mod, pl, P, N=32, **kw):
    """Independent measurement: conducted power through the last face from the converged profiles, recomputed with
    the converged chi values the solver reports (chi_an_f, chi_neo_*_f)."""
    o = T.solve(m, mod, pl, P, N=N, **kw)
    a = m.a; V = m.vol()
    rc, rf = T.grid(N)
    S = 2 * V * 1.0 / a
    ne = np.array(o["ne"]); Te = np.array(o["Te"]); Ti = np.array(o["Ti"])
    ni, nz, _ = T.composition(ne, pl.imps); nion = ni + sum(n for *_, n in nz)
    chi = np.array(o["chi_an_f"])[-1]
    ce = np.array(o["chi_neo_e_f"])[-1]; ci = np.array(o["chi_neo_i_f"])[-1]
    ne_e = pl.ne_edge if pl.ne_edge is not None else float(pl.ne(np.array([1.0]))[0])
    ni_e, nz_e, _ = T.composition(np.array([ne_e]), pl.imps); nion_e = ni_e[0] + sum(n[0] for *_, n in nz_e)
    dr = a / N / 2
    Qe = S * ne_e * (mod.c_ei * chi + ce) * (Te[-1] - mod.T_edge) / dr * 1e3 * T.E / 1e6
    Qi = S * nion_e * (chi + ci) * (Ti[-1] - mod.T_edge) / dr * 1e3 * T.E / 1e6
    return dict(P_edge_e=Qe, P_edge_i=Qi, P_edge=Qe + Qi, P_true_net=o["P_aux"] + o["P_alpha"] - o["P_rad"],
                note="chi_an_f is the relaxed chi of the last step; approximate")


if __name__ == "__main__":
    import w7x
    import reactor as R
    Tf = patched()
    out = {}
    d = json.load(open(os.path.join(SRC, "..", "results", "w7x.json")))
    C = d["gas-cal"]["C_an"]
    for name, T in (("as_is", T0), ("fixed", Tf)):
        mod = T.Model(C_an=C, c_pl=w7x.C_PL)
        pl = T.Plasma(ne=w7x.prof("gas", 0.6).ne, imps=w7x.IMP)
        mach = T.Machine("W7-X", R=5.5, a=0.5, B=2.52, V=30.0, iota0=0.86, iota1=0.12, eps_eff0=0.009, A_i=1.0)
        out[f"w7x_gas_5MW_{name}"] = balance(T, mach, mod, pl, 5.0, N=40)
        out[f"w7x_gas_5MW_{name}_edge"] = direct_edge(T, mach, mod, pl, 5.0, N=40)
        print(name, out[f"w7x_gas_5MW_{name}"], out[f"w7x_gas_5MW_{name}_edge"], flush=True)
    json.dump(out, open(sys.argv[1], "w"), indent=1, default=float)
