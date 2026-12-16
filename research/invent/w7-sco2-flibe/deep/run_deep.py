"""W7 deep simulation: coupled real-gas recompression cycle + 200-cell FLiBe heater with a frozen layer.

Run from the repo root (CPU, ~10 min, < 300 MB):
    .envs/process/bin/python research/invent/w7-sco2-flibe/deep/run_deep.py
Writes research/invent/w7-sco2-flibe/deep/results.json.  validate.py holds the solver checks.

Assumption tags are in the module docstrings (co2.py, cycle.py, heater1d.py) and in the constants below.
"""
import json
import os
import sys
import time

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "common"))
import co2        # noqa: E402
import cycle      # noqa: E402
import heater1d as hx  # noqa: E402
import ledger as lg    # noqa: E402

TF = co2.T_FREEZE
T0 = time.time()

# ---------------------------------------------------------------- loss / plant constants
MECH = {  # bearings + windage (fraction of turbine power), seal leak (fraction of flow), generator eff.
    "opt": dict(f_bw=0.003, f_leak=0.001, eta_gen=0.990),
    "nom": dict(f_bw=0.005, f_leak=0.002, eta_gen=0.985),
    "pess": dict(f_bw=0.010, f_leak=0.005, eta_gen=0.980),
}
# [invented] values inside the [extrapolated] range of large turbine-generators (generator 98-99 %,
# bearing+windage a few tenths of a percent of turbine power, higher in dense CO2); seal leak is
# recompressed from 0.2 MPa to the cycle low pressure at 70 % isothermal efficiency [invented].
P_LEAK_IN, T_LEAK, ETA_LEAK = 0.2e6, 310.0, 0.70
R_CO2 = 188.92
BLOWER_ETA = 0.75          # hot recirculation blower efficiency [invented]
BLOWER_DUCT_DP = 30e3      # tee, valve, duct loss of the recirculation path, Pa [invented]
TAU_PUMP = 5.0             # salt pump flow coast-down e-folding time, s [invented; 2 and 20 s run]
TAU_CO2 = 3.0              # CO2 heater isolation / flow decay after trip, s [invented]
V_FLIBE = 241.0 + 241.0    # m3, blanket tank + HX loop, ARC cost basis in reactor/plant.py [extrapolated]
LOADS = np.round(np.arange(1.0, 0.299, -0.05), 2)
MARGINS = (25.0, 40.0)     # required cold-wall margin over 732 K; 40 K is the proposer's own [invented]


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def q_of(eta, extra=None):
    c = lg.arc_reference(); c.eta_th = eta
    if extra:
        c.extra_recirc = dict(extra)
    return lg.evaluate(c)


def net_eta(Wt, Wnet, Qin, m, P1, case="nom"):
    k = MECH[case]
    eta = (Wnet - k["f_bw"] * Wt) * k["eta_gen"] / Qin
    seal_MW = k["f_leak"] * m * R_CO2 * T_LEAK * np.log(P1 / P_LEAK_IN) / ETA_LEAK / 1e6
    return eta, seal_MW


def main():
    R = {}
    base = lg.evaluate(lg.arc_reference())
    Pth = base["P_th"]
    R["P_th_MW"] = Pth
    # ------------------------------------------------------------ 1. calibration with HEOS
    eta_823_refd = cycle.optimise(823.15, d=0.0065)["eta"]
    d = brentq(lambda dd: cycle.optimise(823.15, d=dd)["eta"] - 0.453, 0.007, 0.011, xtol=2e-5)
    R["calib"] = dict(eta_823_at_refuter_d=eta_823_refd, d=d)
    log(f"calibration: HEOS eta(823 K, d=0.0065) {eta_823_refd:.4f}; d for 45.3 % = {d:.5f}")
    # ------------------------------------------------------------ 2. design at TIT 875 K
    Do = cycle.optimise(875.0, d=d)
    m = Pth * 1e6 / Do["Qin"]
    D = cycle.design(875.0, Do["Pl"], Do["x"], d=d, m=m)
    D845 = cycle.optimise(845.0, d=d)
    R["design"] = dict(eta=D["eta"], T4=D["T4"], T6=D["T6"], Pl=D["Pl"], x=D["x"], m=m,
                       Wt_MW=D["Wt"] / 1e6, Wnet_MW=(D["Wt"] - D["Wmc"] - D["Wrc"]) / 1e6,
                       UAL=D["UAL"], UAH=D["UAH"], eta_845=D845["eta"], T4_845=D845["T4"])
    log(f"design 875 K: eta {D['eta']:.4f}  T4 {D['T4']:.1f} K  Pl {D['Pl']/1e6:.2f} MPa x {D['x']:.3f}"
        f"  m {m:.0f} kg/s;  TIT 845 K: eta {D845['eta']:.4f}")
    tab = co2.HeaterTable()
    h4, h5, P4 = D["h"]["h4"], D["h"]["h5"], D["P"]["P4"]
    ms = D["Qin"] / (co2.CP_SALT * 100.0)

    def size(m_heat, h_in, G=hx.G_DESIGN, **kw):
        N = m_heat / (G * hx.A_CH)
        L = brentq(lambda L: hx.Heater(tab, N, L, **kw).march(m_heat, h_in, P4, ms, 800.0)["h_out"]
                   - h5, 0.02, 40.0, xtol=1e-7)
        return hx.Heater(tab, N, L, **kw)

    H = size(m, h4)
    r0 = H.march(m, h4, P4, ms, 800.0, profiles=True)
    R["heater"] = dict(N_pairs=H.N, L=H.L, dP_co2=r0["dP_co2"], dP_salt=H.salt_dP(ms),
                       h_salt=H.h_s, Tws_min=float(r0["Tws"].min()), margin=float(r0["Tws"].min() - TF),
                       q_cold=float(r0["q"][0] / hx.P_CH))
    log(f"heater: {H.N:.3g} channel pairs, L {H.L:.3f} m, dP CO2 {r0['dP_co2']/1e3:.1f} kPa, salt "
        f"{H.salt_dP(ms)/1e3:.1f} kPa; cold-end salt-side wall {r0['Tws'].min():.1f} K "
        f"(margin {r0['Tws'].min()-TF:.1f} K)")
    # sensitivities (each re-sized to reach TIT)
    sens = {}
    for name, kw in [("Nu_salt_T_2.92", dict(nu_salt=2.92)), ("co2_film_x1.2", dict(fc=1.2)),
                     ("co2_film_x0.8", dict(fc=0.8)), ("wall_1.0mm", dict(t_wall=1.0e-3)),
                     ("G_1000", dict(G=1000.0)),
                     ("NuT_and_film_x1.2", dict(nu_salt=2.92, fc=1.2))]:
        Hs = size(m, h4, **kw)
        rs = Hs.march(m, h4, P4, ms, 800.0, profiles=True)
        sens[name] = dict(L=Hs.L, Tws_min=float(rs["Tws"].min()), margin=float(rs["Tws"].min() - TF))
        log(f"  sensitivity {name}: L {Hs.L:.3f} m, margin {rs['Tws'].min()-TF:.1f} K")
    R["sensitivity"] = sens
    # ------------------------------------------------------------ 3. steady off-design sweeps
    plant = cycle.Plant(D, H)

    def sweep(mode, salt, recirc=None, loads=LOADS):
        rows, g = [], None
        Hh = H if recirc is None else recirc[1]
        for L in loads:
            e = cycle.solve(plant, float(L), mode=mode, salt=salt, guess=g, recirc=recirc)
            if not e["ok"]:
                rows.append(dict(L=float(L), ok=False))
                log(f"  {mode}/{salt} L={L:.2f}: no solution (map limit)")
                break
            g = e["u"]
            rw = Hh.march(e["m_heater"], e["h_heater_in"], e["P_heat"], e["m_s"], e["Ts_cold"],
                          profiles=True)
            eta_n, _ = net_eta(e["Wt"], e["Wt"] - e["Wmc"] - e["Wrc"], e["Qin"], e["m"], e["P1"])
            rows.append(dict(L=float(L), ok=True, m=e["m"] / plant.m_d, x=e["x"], P1=e["P1"] / 1e6,
                             P2=e["P2"] / 1e6, T5=e["T5"], T4=e["T4"], T_heater_in=e["T_heater_in"],
                             Ts_cold=e["Ts_cold"], m_s=e["m_s"] / ms, eta=e["eta"], eta_net=eta_n,
                             phi_mc=e["phi_mc"], phi_rc=e["phi_rc"], surge=e["surge"],
                             throttle_MPa=e["throttle"] / 1e6, Tws_min=float(rw["Tws"].min()),
                             margin=float(rw["Tws"].min() - TF), h4=e["h4"],
                             m_heater=e["m_heater"]))
            log(f"  {mode}/{salt} L={L:.2f}: eta {e['eta']:.4f} T4 {e['T4']:.1f} heater-in "
                f"{e['T_heater_in']:.1f} T5 {e['T5']:.1f} wall margin {rw['Tws'].min()-TF:.1f} K "
                f"phi {e['phi_mc']:.4f}/{e['phi_rc']:.4f}{' SURGE' if e['surge'] else ''}")
        return rows

    R["sweep"] = {}
    for mode, salt in [("inventory", "const_dT"), ("inventory", "const_flow"),
                       ("throttle", "const_dT")]:
        log(f"sweep {mode} / {salt}")
        R["sweep"][f"{mode}/{salt}"] = sweep(mode, salt)
    # ------------------------------------------------------------ 4. recirculation sizing
    def recirc_design(r):
        mh = (1 + r) * m
        hin = (h4 + r * h5) / (1 + r)
        Hr = size(mh, hin)
        rr = Hr.march(mh, hin, P4, ms, 800.0, profiles=True)
        return Hr, rr, hin

    rec = {}
    for tgt in MARGINS:
        for label, kw in [("nominal", {}), ("NuT_and_film_x1.2", dict(nu_salt=2.92, fc=1.2))]:
            def mr(r, kw=kw):
                mh = (1 + r) * m; hin = (h4 + r * h5) / (1 + r)
                Hr = size(mh, hin, **kw)
                return Hr.march(mh, hin, P4, ms, 800.0, profiles=True)["Tws"].min() - TF
            m0 = mr(0.0)
            # the mixed inlet must stay below the 800 K salt return; search r up to a 796 K mix
            h796 = co2.state(796.0, P4)[0]
            r_hi = (h796 - h4) / (h5 - h796)
            if m0 >= tgt:
                r_need = 0.0
            elif mr(r_hi) < tgt:
                rec[f"{label}/margin{tgt:.0f}"] = dict(margin_r0=m0, r=None, r_hi=r_hi,
                                                      margin_at_r_hi=mr(r_hi), feasible=False)
                log(f"recirc {label} margin {tgt:.0f} K: not reachable (r {r_hi:.2f} gives "
                    f"{mr(r_hi):.1f} K)")
                continue
            else:
                r_need = brentq(lambda r: mr(r) - tgt, 0.0, r_hi, xtol=1e-4)
            mh = (1 + r_need) * m; hin = (h4 + r_need * h5) / (1 + r_need)
            Hr = size(mh, hin, **kw)
            rr = Hr.march(mh, hin, P4, ms, 800.0)
            rho_hot = co2.state(875.0, P4)[2]
            dp_bl = rr["dP_co2"] + (BLOWER_DUCT_DP if r_need > 0 else 0.0)
            W_bl = r_need * m * dp_bl / (rho_hot * BLOWER_ETA) / 1e6
            Hb = size(m, h4, **kw)
            dP_extra = max(rr["dP_co2"] - Hb.march(m, h4, P4, ms, 800.0)["dP_co2"], 0.0)
            De = cycle.design(875.0, D["Pl"], D["x"], d=d, m=m, dP_heater=d * cycle.PH + dP_extra)
            T_in = np.interp(hin, tab.at(P4)["h"], tab.at(P4)["T"])
            rec[f"{label}/margin{tgt:.0f}"] = dict(feasible=True, margin_r0=m0, r=r_need, T_heater_in=float(T_in),
                                                  L=Hr.L, dP_heater=rr["dP_co2"], W_blower_MW=W_bl,
                                                  area_ratio=(1 + r_need) * Hr.L / Hb.L,
                                                  eta=De["eta"], d_eta=De["eta"] - D["eta"])
            log(f"recirc {label} margin {tgt:.0f} K: base margin {m0:.1f}, r {r_need:.3f}, heater-in "
                f"{T_in:.1f} K, blower {W_bl:.2f} MW, area x{(1+r_need)*Hr.L/Hb.L:.2f}, "
                f"d_eta {De['eta']-D['eta']:+.5f}")
    R["recirc"] = rec
    # ------------------------------------------------------------ 5. other fixes
    # (a) re-optimise the cycle for a hotter heater inlet T4; (b) raise the salt return temperature
    # (more salt flow, smaller salt range).  Each option is re-sized and the margin re-checked.
    def margin_design(Dx, ms_x, Ts_cold_x):
        mx = Pth * 1e6 / Dx["Qin"] * Dx["m"]
        Dm = cycle.design(875.0, Dx["Pl"], Dx["x"], d=d, m=mx, eps_h=Dx.get("eps_h"))
        h4x, h5x, P4x = Dm["h"]["h4"], Dm["h"]["h5"], Dm["P"]["P4"]
        N = mx / (hx.G_DESIGN * hx.A_CH)
        Lx = brentq(lambda L: hx.Heater(tab, N, L).march(mx, h4x, P4x, ms_x, Ts_cold_x)["h_out"] - h5x,
                    0.02, 20.0, xtol=1e-7)
        Hx = hx.Heater(tab, N, Lx)
        rr = Hx.march(mx, h4x, P4x, ms_x, Ts_cold_x, profiles=True)
        return float(rr["Tws"].min() - TF), Lx, Hx.salt_dP(ms_x)

    def reopt(T4min):
        # a hotter T4 comes from a higher low-side pressure and/or a less effective HTR
        best = None
        for eh in (0.95, 0.92, 0.88, 0.84, 0.80, 0.75):
            r = cycle.optimise(875.0, d=d, T4_min=T4min, Pl_grid=np.arange(7.2e6, 11.01e6, 0.2e6),
                               eps_h=eh)
            if r is not None and (best is None or r["eta"] > best["eta"]):
                best = r; best["eps_h"] = eh
        return best
    fixes = {}
    for tgt in MARGINS:
        T4s, mgs, Drs = [], [], []
        T4m = D["T4"]
        while True:
            Dx = reopt(T4m)
            if Dx is None:
                break
            mg = margin_design(Dx, ms, 800.0)[0]
            T4s.append(T4m); mgs.append(mg); Drs.append(Dx)
            log(f"  re-opt T4 >= {T4m:.1f} K: eta {Dx['eta']:.4f} (Pl {Dx['Pl']/1e6:.2f}, x {Dx['x']:.3f}, "
                f"eps_HTR {Dx['eps_h']}), margin {mg:.1f} K")
            if mg >= tgt or T4m > D["T4"] + 80:
                break
            T4m += 4.0
        if mgs and mgs[-1] >= tgt:
            if len(mgs) == 1:
                T4_need, Dr = T4s[0], Drs[0]
            else:
                T4_need = np.interp(tgt, mgs[-2:], T4s[-2:])
                Dr = reopt(T4_need)
                if margin_design(Dr, ms, 800.0)[0] < tgt:
                    T4_need, Dr = T4s[-1], Drs[-1]
        else:
            T4_need, Dr = None, None

        def f_ret(Tsc):
            return margin_design(D, D["Qin"] / (co2.CP_SALT * (900.0 - Tsc)), Tsc)[0] - tgt
        Ts_need = brentq(f_ret, 800.0, 840.0, xtol=0.01) if r0["Tws"].min() - TF < tgt else 800.0
        ms_new = D["Qin"] / (co2.CP_SALT * (900.0 - Ts_need))
        mg, Lr, dps = margin_design(D, ms_new, Ts_need)
        fixes[f"margin{tgt:.0f}"] = dict(T4_need=T4_need, eta_reopt=Dr and Dr["eta"],
                                         Pl_reopt=Dr and Dr["Pl"], x_reopt=Dr and Dr["x"],
                                         eps_HTR_reopt=Dr and Dr["eps_h"], Ts_return_need=Ts_need,
                                         salt_flow_ratio=ms_new / ms, L_saltreturn=Lr,
                                         salt_dP_ratio=dps / H.salt_dP(ms))
        log(f"margin {tgt:.0f} K: cycle re-opt T4 {T4_need} -> eta {Dr and Dr['eta']}; "
            f"or salt return {Ts_need:.1f} K "
            f"(salt flow x{ms_new/ms:.3f}, heater L {Lr:.3f} m, salt dP x{dps/H.salt_dP(ms):.2f})")
    R["fixes"] = fixes
    R["checkpoint_s"] = time.time() - T0
    json.dump(R, open(os.path.join(HERE, "results_steady.json"), "w"), indent=1, default=float)
    # ------------------------------------------------------------ 6. transients
    TR = {}
    y_ss = H.steady_state_y(m, h4, P4, ms, 900.0)
    nz = H.nz

    def run(drive, t_end, y0, loop=None, recirc=0.0, Hh=H):
        te = np.linspace(0.0, t_end, int(t_end / 0.25) + 1)
        sol = Hh.transient(t_end, drive, y0=y0, P=P4, t_eval=te, loop=loop, recirc=recirc)
        dmax = sol.y[3 * nz:4 * nz].max(axis=0)
        on = np.nonzero(dmax > 1e-6)[0]
        Tws = np.array([sol.fluxes(t, sol.y[:, k])["Tws"].min() for k, t in enumerate(sol.t)])
        pre = Tws if on.size == 0 else Tws[:on[0] + 1]
        return dict(t_crust=None if on.size == 0 else float(sol.t[on[0]]),
                    t_plug=None if sol.status != 1 else float(sol.t_events[0][0]),
                    delta_max_mm=float(dmax.max() * 1e3), Tws_min_before_crust=float(pre.min()),
                    t_end=float(sol.t[-1]))
    # 6a load ramp 100 -> 30 -> 100 % at 5 %/min, inventory control, salt dT held
    sw = [r for r in R["sweep"]["inventory/const_dT"] if r["ok"]]
    Ls = np.array([r["L"] for r in sw])[::-1]
    mm = np.array([r["m"] * m for r in sw])[::-1]
    hh4 = np.array([r["h4"] for r in sw])[::-1]
    mss = np.array([r["m_s"] * ms for r in sw])[::-1]
    t_ramp = (1.0 - Ls.min()) / 0.05 * 60.0

    def load_t(t):
        return 1.0 - 0.05 / 60.0 * t if t < t_ramp else min(1.0, Ls.min() + 0.05 / 60.0 * (t - t_ramp))

    def drive_ramp(t):
        L = load_t(t)
        return np.interp(L, Ls, mm), np.interp(L, Ls, hh4), np.interp(L, Ls, mss), 900.0
    TR["ramp_5pct_per_min"] = run(drive_ramp, 2 * t_ramp + 120.0, y_ss)
    log(f"ramp: {TR['ramp_5pct_per_min']}")
    # 6b salt pump trip, CO2 isolation after a delay
    los = {}
    for tau_p in (2.0, TAU_PUMP, 20.0):
        for t_trip in ([1.0, 2.0, 3.0, 5.0, 10.0, None] if tau_p == TAU_PUMP else [2.0, 5.0, None]):
            def drv(t, tau_p=tau_p, t_trip=t_trip):
                mc = m if (t_trip is None or t < t_trip) else m * np.exp(-(t - t_trip) / TAU_CO2)
                return mc, h4, ms * np.exp(-t / tau_p), 900.0
            res = run(drv, 300.0, y_ss)
            los[f"tau_pump{tau_p:g}/trip{t_trip}"] = res
            log(f"salt pump trip tau {tau_p:g} s, CO2 isolated at {t_trip}: {res}")
    TR["salt_pump_trip"] = los
    # 6c plasma loss: blanket heat to zero, salt and CO2 flows held, salt loop well mixed
    Mcp = V_FLIBE * co2.rho_salt(850.0) * co2.CP_SALT
    pl = {}
    for t_trip in (30.0, 60.0, 120.0, 300.0, None):
        def drv(t, t_trip=t_trip):
            mc = m if (t_trip is None or t < t_trip) else m * np.exp(-(t - t_trip) / TAU_CO2)
            return mc, h4, ms, 900.0
        res = run(drv, 1500.0, np.append(y_ss, 900.0), loop=(Mcp, lambda t: 0.0))
        pl[f"trip{t_trip}"] = res
        log(f"plasma loss, CO2 isolated at {t_trip}: {res}")
    TR["plasma_loss"] = dict(Mcp=Mcp, cases=pl)
    # 6d the same salt pump trip with recirculation sized for a 40 K steady margin
    r40 = rec["nominal/margin40"]["r"]
    if r40:
        Hr, _, hin = recirc_design(r40)
        y_r = Hr.steady_state_y(m, h4, P4, ms, 900.0, recirc=r40)
        rcs = {}
        for t_trip in (2.0, 5.0, None):
            def drv(t, t_trip=t_trip):
                mc = m if (t_trip is None or t < t_trip) else m * np.exp(-(t - t_trip) / TAU_CO2)
                return mc, h4, ms * np.exp(-t / TAU_PUMP), 900.0
            res = run(drv, 300.0, y_r, recirc=r40, Hh=Hr)
            rcs[f"trip{t_trip}"] = res
            log(f"recirc r={r40:.3f} salt pump trip, CO2 isolated at {t_trip}: {res}")
        TR["salt_pump_trip_recirc40"] = rcs
    R["transient"] = TR
    # ------------------------------------------------------------ 7. ledger
    Wnet = D["Wt"] - D["Wmc"] - D["Wrc"]
    led = {}
    P_pump0 = base["loads"]["coolant pumps"]
    R["P_pump_MW"] = P_pump0
    for case in ("opt", "nom", "pess"):
        eta_n, seal = net_eta(D["Wt"], Wnet, D["Qin"], m, D["P"]["P1"], case)
        k = MECH[case]
        q0 = q_of(eta_n, {"sCO2 seal make-up": seal})["Q_eng"]
        out = dict(eta_net=eta_n, seal_MW=seal, Q_no_fix=q0)
        for tgt in MARGINS:
            rc = rec[f"nominal/margin{tgt:.0f}"]
            if rc["feasible"]:
                eta_r = (rc["eta"] * D["Qin"] - k["f_bw"] * D["Wt"]) * k["eta_gen"] / D["Qin"]
                out[f"Q_recirc{tgt:.0f}"] = q_of(eta_r, {"sCO2 seal make-up": seal,
                                                         "hot CO2 blower": rc["W_blower_MW"]})["Q_eng"]
            fx = fixes[f"margin{tgt:.0f}"]
            if fx["eta_reopt"]:
                eta_o = (fx["eta_reopt"] - k["f_bw"] * D["Wt"] / D["Qin"]) * k["eta_gen"]
                out[f"Q_reopt{tgt:.0f}"] = q_of(eta_o, {"sCO2 seal make-up": seal})["Q_eng"]
            ratio = fx["salt_flow_ratio"]
            # pump power at fixed loop geometry ~ flow^3 [extrapolated, turbulent loop]; the
            # whole ledger coolant-pump load is scaled (heater is laminar, so this is an upper bound)
            out[f"Q_saltreturn{tgt:.0f}"] = q_of(eta_n, {"sCO2 seal make-up": seal,
                                                          "extra salt pumping": P_pump0
                                                          * (ratio ** 3 - 1)})["Q_eng"]
        eta_l = (D845["eta"] - k["f_bw"] * D["Wt"] / D["Qin"]) * k["eta_gen"]
        out["Q_loop"] = q_of(eta_l, {"sCO2 seal make-up": seal, "intermediate loop pump": 0.01 * Pth}
                             )["Q_eng"]
        out["Q_cycle_only"] = q_of(D["eta"])["Q_eng"]
        led[case] = out
        log(f"ledger {case}: {out}")
    R["ledger"] = led
    R["runtime_s"] = time.time() - T0
    json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    log("done")


if __name__ == "__main__":
    main()
