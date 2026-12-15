"""W4 mechanism: ARC plasma run inductively and (nearly) ignited, with no steady LHCD and little or no ICRF.

Physics chain (all numbers printed):
  1. ARC 2015 plasma: what current must the coils carry inductively once LHCD is off? I_ind = Ip (1 - f_bs).
  2. Neoclassical plasma resistance from Spitzer x Sauter trapped-particle correction over the
     temperature profile -> flat-top loop voltage V = R_p I_ind and flux use per hour.
  3. Ramp-up flux (internal + external inductance + Ejima resistive term) vs flux from the CS
     (uniform-current-density solenoid, +B -> -B swing) plus the PF vertical-field flux.
     -> flat-top length. Scan the CS outer radius: every extra metre of CS adds a metre to R0,
     which costs site and cryo load (ledger scales them as R0^2).
  4. Confinement price of dropping the heating: H98 needed at fixed stored energy (IPB98 P^-0.69).
  5. Cycle ledger: ramps, dwell, thermal store loss, CS recharge, AC loss, pumps/BOP/fuel plant
     sized for flat-top and running all cycle, ramp heating energy. Scored with common/ledger.py and
     cross-checked against reactor/plant.py power_ledger().
Run from the repo root:  .envs/sys/bin/python research/invent/w4-inductive-ignited-arc/model.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import physics as ph  # noqa: E402
import ledger as lg   # noqa: E402
from plant import Assumptions, OperatingPoint, power_ledger  # noqa: E402  (ledger put reactor/ on the path)

MU0 = 4e-7 * np.pi
EV = 1.602176634e-19

# ---------------------------------------------------------------- ARC 2015 / ARC V0 plasma
ARC = dict(
    R0=3.3, a=1.13, kappa_a=1.636, B0=9.2, Ip=7.8,     # [measured design values] Sorbom 2015 Table 1; areal kappa from reactor/cases/ARC/input.yaml
    n_avg=1.3e20, T_avg=14.0,                         # [measured design values] Sorbom 2015 Table 1
    P_fus=525.0, P_aux=38.6,                          # ARC V0 ledger point (ledger.arc_reference)
    P_LH=25.0, P_IC=13.6,                             # absorbed, ARC V0 [ARC1 in plant.py]
)


def profiles(T_avg, alpha_T=1.0, N=400):
    rho = (np.arange(N) + 0.5) / N
    T0 = T_avg * (1 + alpha_T)                         # volume average of (1-rho^2)^alpha is 1/(1+alpha)
    return rho, T0 * (1 - rho ** 2) ** alpha_T


def ft_fit(eps):
    """Trapped fraction, standard large-aspect fit (used with Sauter 1999 in TORAX/ASTRA) [extrapolated]."""
    return 1 - (1 - eps) ** 2 / (np.sqrt(1 - eps ** 2) * (1 + 1.46 * np.sqrt(eps)))


def plasma_resistance(R0, a, kappa, n, T_avg, Zeff, alpha_T=1.0):
    """R_p = 2 pi R0 / integral(sigma_neo dA). Sauter, Angioni, Lin-Liu, Phys. Plasmas 6, 2834 (1999)
    Eqs. 13a-b and 18a, collisionless limit (nu*e << 1 in the ARC core)."""
    rho, T = profiles(T_avg, alpha_T)
    Te_eV = np.maximum(T, 0.05) * 1e3
    lnL = ph.lnlambda_e(n, np.maximum(T, 0.05))
    NZ = 0.58 + 0.74 / (0.76 + Zeff)
    sig_sp = 1.9012e4 * Te_eV ** 1.5 / (Zeff * NZ * lnL)
    X = ft_fit(rho * a / R0)
    ratio = 1 - (1 + 0.36 / Zeff) * X + 0.59 / Zeff * X ** 2 - 0.23 / Zeff * X ** 3
    dA = 2 * np.pi * rho * a ** 2 * kappa / len(rho)
    G = np.sum(sig_sp * ratio * dA)
    G_sp = np.sum(sig_sp * dA)
    return 2 * np.pi * R0 / G, (2 * np.pi * R0 / G) / (2 * np.pi * R0 / G_sp)


def inductances(R0, a, kappa, li):
    L_ext = MU0 * R0 * (np.log(8 * R0 / (a * np.sqrt(kappa))) - 2.0)   # large-aspect formula [extrapolated]
    L_int = MU0 * R0 * li / 2
    return L_int, L_ext


def cs_flux_energy(r_o, r_i, B, h):
    """Uniform-current-density solenoid, B(r)=B in bore, linear to 0 at r_o; swing +B -> -B."""
    phi = 2 * np.pi * B * (r_o ** 2 + r_o * r_i + r_i ** 2) / 3
    r = np.linspace(r_i, r_o, 400)
    Bw = B * (r_o - r) / (r_o - r_i)
    W = (B ** 2 / (2 * MU0) * np.pi * r_i ** 2 + np.trapezoid(Bw ** 2 / (2 * MU0) * 2 * np.pi * r, r)) * h
    return phi, W


def stored_energy(n, T_avg, V, f_dil=0.85):
    return 1.5 * (1 + f_dil) * n * T_avg * 1e3 * EV * V    # J, flat density, T peaked: <nT> = n <T>


def run(case, verbose=True):
    p = dict(ARC)
    p.update(case)
    R0_arc = p["R0"]
    a, kap, Ip = p["a"], p["kappa_a"], p["Ip"]
    f_n = 14.07 / 17.59
    P_alpha = (1 - f_n) * p["P_fus"]
    V_arc = 2 * np.pi ** 2 * R0_arc * a ** 2 * kap

    # --- 4. confinement price, at the ARC point (fixed W, fixed P_fus)
    W = stored_energy(p["n_avg"], p["T_avg"], V_arc)
    P_brem = ph.brems_stott(p["n_avg"], p["T_avg"], p["Zeff"]) * V_arc / 1e6
    P_loss_arc = P_alpha + p["P_aux"] - P_brem
    P_loss_new = P_alpha + p["P_ctrl"] - P_brem
    tau98_arc = ph.tau_ipb98(Ip, p["B0"], P_loss_arc, p["n_avg"] / 1e19, 2.5, R0_arc, a, kap)
    tau98_new = ph.tau_ipb98(Ip, p["B0"], P_loss_new, p["n_avg"] / 1e19, 2.5, R0_arc, a, kap)
    H_arc = W / 1e6 / P_loss_arc / tau98_arc
    H_new = W / 1e6 / P_loss_new / tau98_new

    # --- scan CS outer radius
    best = None
    rows = []
    for dR in np.arange(0.0, 1.81, 0.05):
        r_o = p["r_o_arc"] + dR
        r_i = p["ri_over_ro"] * r_o
        R0 = R0_arc + dR
        # 2. resistance, loop voltage
        Rp, neo = plasma_resistance(R0, a, kap, p["n_avg"], p["T_avg"], p["Zeff"])
        I_ind = Ip * 1e6 * (1 - p["f_bs"])
        V_loop = Rp * I_ind
        # 3. flux
        L_int, L_ext = inductances(R0, a, kap, p["li"])
        phi_ramp = (L_int + L_ext) * Ip * 1e6 + p["C_ejima"] * MU0 * R0 * Ip * 1e6
        p_avg = W / (1.5 * V_arc)
        perim = 2 * np.pi * a * np.sqrt((1 + kap ** 2) / 2)
        Bp = MU0 * Ip * 1e6 / perim
        beta_p = 2 * MU0 * p_avg / Bp ** 2
        Bv = MU0 * Ip * 1e6 / (4 * np.pi * R0) * (np.log(8 * R0 / (a * np.sqrt(kap))) + beta_p + p["li"] / 2 - 1.5)
        phi_PF = Bv * np.pi * (R0 ** 2 - r_o ** 2)
        h_cs = 2 * 1.3 * p["kappa_sep"] * a
        phi_CS, W_cs = cs_flux_energy(r_o, r_i, p["B_cs"], h_cs)
        phi_flat = (1 - p["reserve"]) * phi_CS + phi_PF - phi_ramp
        t_flat = max(phi_flat, 0.0) / V_loop
        # 5. cycle
        t_up = Ip / p["dIdt"] + p["t_burn_access"]
        t_down = p["t_down"]
        t_dw = p["t_dwell"]
        tc = t_up + t_flat + t_down + t_dw
        t_burn_eq = t_flat + 0.5 * (t_up + t_down)
        if t_flat <= 0:
            rows.append((dR, R0, r_o, phi_CS, phi_PF, phi_ramp, V_loop, 0.0, 0.0, 0.0))
            continue
        E_heat_abs = p["P_IC_ramp"] * t_up + p["P_ctrl"] * (t_flat + t_down)       # MJ absorbed in plasma
        E_heat_el = E_heat_abs / p["eta_IC"]
        asm = Assumptions()
        P_n = f_n * p["P_fus"]
        P_wall_burn = asm.M_n * P_n + P_alpha + p["P_ctrl"]
        E_th = (asm.M_n * P_n + P_alpha) * t_burn_eq + E_heat_abs                    # MJ
        P_turb = E_th / (tc + (1 - asm.eta_store) / asm.eta_store * t_dw)             # plant.py storage rule
        store_loss = E_th / tc - P_turb
        P_fus_avg = p["P_fus"] * t_burn_eq / tc
        P_heat_avg = E_heat_abs / tc
        P_wall_avg = asm.M_n * f_n * P_fus_avg + (1 - f_n) * P_fus_avg + P_heat_avg - store_loss
        size = (R0 / 3.3) ** 2
        extra = {
            "heating (ramp + burn control)": E_heat_el / tc,
            "CS/PF recharge": 2 * W_cs / 1e6 / asm.eta_ps / tc,          # both half-swings drawn, nothing returned
            "cryo, CS AC loss": p["ac_frac"] * 2 * W_cs / 1e6 / tc * 70.0,   # 20 K heat x 70 W/W (ledger cryo rule)
            "pumps/BOP/fuel sized for flat-top": (asm.f_pump + asm.f_site) * (P_wall_burn - P_wall_avg)
            + asm.p_fuel_cycle * (p["P_fus"] - P_fus_avg),
        }
        c = lg.Concept(P_fus=P_fus_avg, P_heat=0.0, R_eq=R0, cryo_size=size, extra_thermal=P_heat_avg - store_loss,
                       extra_recirc=extra, name=f"{p['name']} dR={dR:.2f}")
        r = lg.evaluate(c)
        rows.append((dR, R0, r_o, phi_CS, phi_PF, phi_ramp, V_loop, t_flat, t_burn_eq / tc, r["Q_eng"]))
        if best is None or r["Q_eng"] > best[1]["Q_eng"]:
            best = (dict(dR=dR, R0=R0, r_o=r_o, r_i=r_i, Rp=Rp, neo=neo, V_loop=V_loop, I_ind=I_ind,
                         L=L_int + L_ext, phi_ramp=phi_ramp, phi_PF=phi_PF, phi_CS=phi_CS, beta_p=beta_p, Bv=Bv,
                         t_flat=t_flat, tc=tc, duty=t_burn_eq / tc, W_cs=W_cs, E_th=E_th, t_up=t_up,
                         E_heat_abs=E_heat_abs, cycles_30y=30 * 3.156e7 / tc, h_cs=h_cs), r, c)
    # cross-check the best point against reactor/plant.py's pulsed ledger
    b = best[0]
    t_heat = b["t_up"] + b["t_flat"] + p["t_down"]
    op = OperatingPoint(P_fus=p["P_fus"], P_heat=b["E_heat_abs"] / t_heat, R0=b["R0"], heating={"ICRF": 1.0},
                        t_flat=b["t_flat"], t_dwell=p["t_dwell"], t_ramp_up=b["t_up"], t_ramp_down=p["t_down"],
                        E_CS_GJ=2 * b["W_cs"] / 1e9)
    pl = power_ledger(op)
    if verbose:
        print(f"\n===== {p['name']} =====")
        print(f"  ARC point: W {W/1e6:.0f} MJ, V {V_arc:.0f} m3, P_brem {P_brem:.1f} MW, P_alpha {P_alpha:.0f} MW")
        print(f"  H98 needed: ARC V0 with {p['P_aux']:.1f} MW aux {H_arc:.2f};  with {p['P_ctrl']:.1f} MW burn-control "
              f"heating {H_new:.2f}  (x{H_new/H_arc:.3f}), flat-top Q_plasma {p['P_fus']/p['P_ctrl'] if p['P_ctrl'] else float('inf'):.0f}")
        print(f"  f_bs {p['f_bs']:.2f} -> inductive current {b['I_ind']/1e6:.2f} MA; neoclassical/Spitzer resistance x{b['neo']:.2f}")
        print("  CS scan: dR  R0   r_o  phi_CS phi_PF phi_ramp  V_loop(mV)  t_flat(s)  duty  Q_eng")
        for row in rows[::4]:
            print("        {:4.2f} {:4.2f} {:4.2f} {:6.1f} {:6.1f} {:7.1f}   {:7.2f}   {:8.0f}   {:4.2f}  {:5.2f}".format(
                row[0], row[1], row[2], row[3], row[4], row[5], row[6] * 1e3, row[7], row[8], row[9]))
        print(f"  best: CS r_o {b['r_o']:.2f} m (+{b['dR']:.2f}), R0 {b['R0']:.2f} m, R_p {b['Rp']*1e9:.2f} nOhm, "
              f"V_loop {b['V_loop']*1e3:.1f} mV, P_ohm {b['V_loop']*b['I_ind']/1e6:.3f} MW, L_p {b['L']*1e6:.2f} uH")
        print(f"        flux: CS {b['phi_CS']:.0f} Wb + PF {b['phi_PF']:.0f} Wb (B_v {b['Bv']:.2f} T, beta_p {b['beta_p']:.2f}) "
              f"- ramp {b['phi_ramp']:.0f} Wb -> flat-top {b['t_flat']/3600:.2f} h, cycle {b['tc']/3600:.2f} h, "
              f"burn duty {b['duty']:.3f}, {b['cycles_30y']:.0f} cycles in 30 y")
        print(f"        CS stored energy {b['W_cs']/1e9:.2f} GJ at full field (h {b['h_cs']:.1f} m)")
        print("  " + lg.report(best[1]).replace("\n", "\n  "))
        print(f"  cross-check reactor/plant.py power_ledger: Q_eng {pl['Q_eng']:.2f}, P_net {pl['P_net']:.0f} MW, "
              f"duty {pl['duty']:.3f}")
    return best, H_new / H_arc, pl


BASE = dict(
    name="nominal",
    f_bs=0.63,            # [measured design value] ARC 2015 (Sorbom 2015 Table 1); an inductive q-profile may differ
    Zeff=1.5,             # [extrapolated] typical H-mode reactor value
    li=0.8,               # [extrapolated] li(3) of an inductive H-mode (ITER baseline ~0.8)
    C_ejima=0.45,         # [measured] Ejima et al. NF 22 (1982) 1313, ITER uses 0.45 for an ohmic ramp
    B_cs=12.5,            # [extrapolated] HTS CS peak field, +B -> -B; ARC-class CS
    r_o_arc=0.85,         # [extrapolated] ARC CS outer radius fitting inside the TF inner leg (plant.py radial build)
    ri_over_ro=0.53,      # [invented] CS bore / outer radius, keeps hoop stress near ARC CS
    kappa_sep=1.84,
    reserve=0.10,         # [invented] CS flux kept for ramp-down, shape and vertical control
    dIdt=0.1,             # MA/s [extrapolated] ITER-class ramp rate
    t_burn_access=60.0,   # s, heating to burn after current flat [invented]
    t_down=100.0,         # s [extrapolated]
    t_dwell=600.0,        # s [extrapolated] EU-DEMO 10 min dwell (pump-down, CS reset)
    P_IC_ramp=13.6,       # MW absorbed ICRF during ramp and burn access: the ARC ICRF system kept [measured, ARC V0]
    P_ctrl=5.0,           # MW absorbed ICRF kept on in flat-top as burn-control actuator [invented]
    eta_IC=0.70,          # [measured, ARC V0] ICRF wall-plug
    ac_frac=1e-3,         # [invented] CS AC loss into 20 K per unit swing energy (plant.py: 1 MJ per pulse, no source)
)
PESS = dict(BASE, name="pessimistic", f_bs=0.50, Zeff=2.0, li=1.0, B_cs=12.0, t_dwell=1200.0, P_ctrl=13.6, dIdt=0.05,
            ac_frac=1e-2)
OPT = dict(BASE, name="optimistic", f_bs=0.70, Zeff=1.3, li=0.7, B_cs=18.0, C_ejima=0.30, t_dwell=300.0, P_ctrl=0.0)

if __name__ == "__main__":
    print("Bar:", lg.report(lg.evaluate(lg.arc_reference())))
    out = {}
    for case in (BASE, PESS, OPT):
        best, Hratio, pl = run(case)
        out[case["name"]] = best[1]["Q_eng"]
    # single-assumption sensitivities on the nominal point
    print("\nSensitivity (one input changed from nominal, best CS radius re-found):")
    for k, v in [("f_bs", 0.5), ("f_bs", 0.3), ("Zeff", 2.0), ("B_cs", 10.0), ("t_dwell", 1800.0), ("P_ctrl", 13.6),
                 ("P_ctrl", 38.6), ("dIdt", 0.03), ("T_avg", 10.0)]:
        b, Hr, _ = run(dict(BASE, **{k: v}, name=f"{k}={v}"), verbose=False)
        print(f"  {k:8s} = {v:7.2f}: Q_eng {b[1]['Q_eng']:.2f}, t_flat {b[0]['t_flat']/3600:.2f} h, R0 {b[0]['R0']:.2f} m, H98 x{Hr:.3f}")
    # threshold: how much flat-top heating (absorbed, ICRF) drops the nominal plant to the bar
    lo, hi = 0.0, 80.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        q = run(dict(BASE, P_ctrl=mid, name="t"), verbose=False)[0][1]["Q_eng"]
        lo, hi = (mid, hi) if q > lg.BAR_Q_ENG else (lo, mid)
    print(f"  flat-top heating that drops nominal to Q_eng {lg.BAR_Q_ENG}: {lo:.1f} MW absorbed ({lo/0.7:.0f} MW electric)")
    # threshold on dwell
    lo, hi = 600.0, 20000.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        q = run(dict(BASE, t_dwell=mid, name="t"), verbose=False)[0][1]["Q_eng"]
        lo, hi = (mid, hi) if q > lg.BAR_Q_ENG else (lo, mid)
    print(f"  dwell that drops nominal to the bar: {lo:.0f} s")
    print("\nSummary Q_eng:", {k: round(v, 2) for k, v in out.items()})
