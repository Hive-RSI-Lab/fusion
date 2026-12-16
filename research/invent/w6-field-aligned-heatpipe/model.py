"""W6 multiplier on the ARC bar: toroidal (field-aligned) lithium heat-pipe outboard blanket.

Idea.  The outboard blanket of ARC is replaced by sealed lithium heat pipes that run TOROIDALLY,
i.e. along the dominant field B_t, between condensers in the 18 port gaps.  Neutrons and photons
heat the lithium films and the TZM plates volumetrically; lithium evaporates at ~1400 K; the vapour
(neutral, no MHD) flows toroidally to the port-gap condensers that heat a helium Brayton; the
condensate returns by capillarity in screen wicks.  The only liquid-metal flow is the slow wick
return, and it is parallel to B_t, so the Lorentz drag sees only the poloidal field B_p (or, for
helically laid pipes, only the misalignment angle).  No pump, no MHD pressure drop of a pumped
loop, and a 1400 K hot leg over about half of the plant heat.

Steps
 1. Field at the blanket (ARC geometry), heat per pipe-end, lithium properties at T_sat.
 2. Wick return: Darcy + MHD (conducting-duct limit dp/dx = sigma u B_perp^2) + gravity, against
    the capillary head 2 gamma / r_c.  Three orientations: toroidal, field-aligned helix, and the
    classical radial/poloidal heat pipe (B_perp = B_t) for contrast.
 3. Vapour side: sonic and entrainment limits, vapour Mach number.
 4. Neutronics (neutronics.py, OpenMC sphere, r2 builders): M and hot share of the heat-pipe stack
    relative to the r2 FLiBe-90 reference; TBR of the mixed blanket.
 5. Hot cycle: helium Brayton from w7-sco2-flibe (same function, eps 0.87 fit to ARC's quoted
    points), turbine inlet = T_sat - approach.  Cold remainder stays at ARC's 0.40.
 6. Ledger at pessimistic / nominal / optimistic points.
Run from the repo root:  .envs/sys/bin/python research/invent/w6-field-aligned-heatpipe/model.py
"""
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import ledger as lg      # noqa: E402
import physics as ph     # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "w7sco2", os.path.join(HERE, "..", "w7-sco2-flibe", "model.py"))
_w7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_w7)
helium_brayton = _w7.helium_brayton          # same cycle model as W7 (not copied)

MU0 = 4e-7 * math.pi
G = 9.81
R_GAS = 8.314
M_LI = 6.94e-3

# ---- ARC geometry, Sorbom et al. FED 100 (2015) 378, Table 1 [measured: design values] ----
R0, A_MIN, KAPPA, B0, IP = 3.3, 1.13, 1.84, 9.2, 7.8e6
N_PORTS = 18
ETA_COLD = 0.40                  # ARC FLiBe/He cycle, Sorbom 2015 sec. 4

# ---- lithium properties, fits to Davison 1968 (NASA TN D-4650) and Ohse 1985 (handbook) -----
def li_props(T):
    """Liquid/vapour lithium at T [K].  All [extrapolated] above ~1000 K."""
    p_sat = 101325.0 * 10 ** (5.055 - 8023.0 / T)      # Alcock, Itkin, Horrigan 1984, Can. Metall. Q. 23, 309
    rho_v = p_sat * M_LI / (R_GAS * T)                  # monomer ideal gas (dimers ignored, ~few %)
    rho_l = 562.0 - 0.100 * T                          # kg/m3, Davison 1968 linear fit
    h_fg = 22.6e6 - 1.6e3 * T                          # J/kg, Ohse 1985 (20.4 MJ/kg at 1400 K)
    mu_l = 1.556e-4 * math.exp(622.0 / T)              # Pa s, Arrhenius fit 5.4e-4 (500 K), 2.9e-4 (1000 K)
    sigma_e = 1.0 / (2.46e-7 + 3.45e-10 * (T - 453.0))  # S/m, resistivity 24.6 uOhm cm at mp, +0.0345/K
    gamma = 0.398 - 0.147e-3 * (T - 453.0)             # N/m surface tension
    c_v = math.sqrt(5.0 / 3.0 * R_GAS * T / M_LI)      # vapour sound speed
    return dict(p_sat=p_sat, rho_v=rho_v, rho_l=rho_l, h_fg=h_fg, mu_l=mu_l,
                sigma_e=sigma_e, gamma=gamma, c_v=c_v)


def neutronics():
    with open(os.path.join(HERE, "neutronics.json")) as fh:
        hp = json.load(fh)
    ref_path = os.path.join(HERE, "..", "..", "novel", "r2", "blanket-gain", "results", "sphere_scan.json")
    with open(ref_path) as fh:
        sc = json.load(fh)
    ref = sc["flibe90_bz100"]
    return hp, ref


def hot_split(case):
    h = case["heat_MeV_by_cell"]
    hot = h.get("armour", 0) + h.get("fw", 0) + h.get("bz", 0)
    cold = h.get("back", 0) + h.get("shield", 0)
    return hot / 14.06, cold / 14.06


def wick_return(Q_end, A_x, L_eff, T, B_perp, f_wick, r_c, K, tilt):
    """Pressure budget of the capillary return for one pipe-bank end carrying Q_end [W]."""
    p = li_props(T)
    mdot = Q_end / p["h_fg"]
    u = mdot / (p["rho_l"] * f_wick * A_x)                      # superficial (Darcy) velocity
    dp_darcy = p["mu_l"] * u * L_eff / K                         # Darcy's law
    dp_mhd = p["sigma_e"] * u * B_perp ** 2 * L_eff              # Mueller & Buehler 2001, conducting-wall limit
    dp_grav = p["rho_l"] * G * L_eff * 2 * math.sin(tilt)         # rise over the pipe length
    dp_cap = 2 * p["gamma"] / r_c                                # wetting angle 0 (Li on clean Mo)
    dp_tot = dp_darcy + dp_mhd + dp_grav
    return dict(mdot=mdot, u=u, dp_darcy=dp_darcy, dp_mhd=dp_mhd, dp_grav=dp_grav,
                dp_cap=dp_cap, margin=dp_cap / dp_tot)


def vapour_limits(Q_end, A_v, T, r_hw):
    p = li_props(T)
    q = Q_end / A_v
    q_sonic = 0.474 * p["h_fg"] * math.sqrt(p["rho_v"] * p["p_sat"])     # Busse 1973 / Faghri 1995 eq. 4.40
    q_ent = p["h_fg"] * math.sqrt(p["gamma"] * p["rho_v"] / (2 * r_hw))  # Faghri 1995 eq. 4.53
    mach = q / (p["h_fg"] * p["rho_v"] * p["c_v"])
    return dict(q=q, q_sonic=q_sonic, q_ent=q_ent, mach=mach)


POINTS = {
    #               T_sat, approach, f_cov (share of blanket neutron heat on heat pipes), surface share,
    #               B misalignment for helix, Brayton dp, wick r_c, K, Li-6 case, extra recirc
    "pessimistic": dict(T=1300.0, appr=60.0, f_cov=0.45, f_surf=0.15, delta=0.08, dp=0.05,
                        r_c=80e-6, K=0.6e-10, case="li90_hp100_f30", tbr_case="li90_hp100_f30", extra=4.0),
    "nominal":     dict(T=1400.0, appr=50.0, f_cov=0.52, f_surf=0.25, delta=0.03, dp=0.04,
                        r_c=60e-6, K=1.0e-10, case="li90_hp100_f50", tbr_case="li90_hp100_f50", extra=2.0),
    "optimistic":  dict(T=1500.0, appr=40.0, f_cov=0.58, f_surf=0.30, delta=0.01, dp=0.03,
                        r_c=50e-6, K=1.5e-10, case="li90_hp130_f50", tbr_case="li90_hp130_f50", extra=1.0),
}
T_BZ = 1.0          # heat-pipe zone depth [m] (the neutronics cases use 1.0 / 1.3 m)
F_WICK = 0.10       # wick share of the zone cross-section [invented]
F_VAP = 0.40        # vapour-channel share [invented; consistent with f_li 0.5 + TZM 0.08]
L_COND = 0.10       # condenser length in the port gap [m] [invented]
L_ADIA = 0.10       # adiabatic length through the port-gap wall [m] [invented]
F_PORT = 0.25       # toroidal share of the outboard taken by port gaps/condensers [invented]
A_FW = 4 * math.pi ** 2 * R0 * A_MIN * math.sqrt((1 + KAPPA ** 2) / 2)   # ARC first-wall area, m2
LAMBDA_H = 0.20     # e-folding depth of nuclear heating in the Li/TZM zone, m [invented; FLiBe-like]
DELTA_LI = 0.01     # thickest liquid Li layer (flooded wick / film), m [invented]
K_LI = 55.0         # liquid Li thermal conductivity near 1400 K, W/m/K (Ohse 1985) [extrapolated]


def main():
    hp, ref = neutronics()
    M_ref = ref["M_bb"][0]   # shield heat counted lost, as in r2 verdicts (M_bb)
    print("== W6 toroidal lithium heat-pipe outboard blanket ==")
    print(f"f_n check: physics.neutron_fraction('DT') = {ph.neutron_fraction('DT'):.4f}")
    print("\n-- neutronics (OpenMC sphere, neutronics.json; reference r2 flibe90_bz100) --")
    print(f"  reference FLiBe-90: M_all {ref['M_all'][0]:.4f}, M_bb {M_ref:.4f}, TBR {ref['TBR'][0]:.3f}")
    for k, v in hp.items():
        hot, cold = hot_split(v)
        print(f"  {k:18s} M_all {v['M_all'][0]:.4f}  M_bb {v['M_bb'][0]:.4f}  hot (armour+fw+zone) {hot:.4f}  "
              f"back+shield {cold:.4f}  TBR {v['TBR'][0]:.3f}")

    out = {}
    for name, pt in POINTS.items():
        T = pt["T"]
        p = li_props(T)
        R_b = R0 + A_MIN + 0.05 + T_BZ / 2
        B_t = B0 * R0 / R_b
        r_eff = A_MIN * math.sqrt((1 + KAPPA ** 2) / 2)
        B_p = MU0 * IP / (2 * math.pi * r_eff) * (A_MIN / (A_MIN + 0.05 + T_BZ / 2))
        L_pol = math.pi * r_eff                       # outboard half of the poloidal perimeter
        A_x = L_pol * T_BZ                            # toroidal cross-section of one bank
        L_tor = 2 * math.pi * R_b / N_PORTS * (1 - F_PORT) / 2   # evaporator length per end
        L_eff = L_ADIA + (L_tor + L_COND) / 2

        # heat collected by the heat pipes, MW (ARC ledger plant, M_n = 1.2 default)
        base = lg.evaluate(lg.arc_reference())
        P_n = base["P_n"]
        P_surf = (1 - 14.07 / 17.59) * 525 + 38.6
        c = hp[pt["case"]]
        hot_rel, cold_rel = hot_split(c)
        M_cov = 1.2 * c["M_bb"][0] / M_ref                  # covered region, scaled to the ARC 1.2
        M_hot = 1.2 * hot_rel / M_ref
        M_n = 1.2 * (1 - pt["f_cov"]) + pt["f_cov"] * M_cov
        P_hot = pt["f_cov"] * M_hot * P_n + pt["f_surf"] * P_surf
        Q_end = P_hot * 1e6 / (2 * N_PORTS)

        print(f"\n-- {name}: T_sat {T:.0f} K --")
        print(f"  Li at T_sat: p_sat {p['p_sat'] / 1e3:.1f} kPa, rho_v {p['rho_v']:.4f} kg/m3, rho_l {p['rho_l']:.0f}, "
              f"h_fg {p['h_fg'] / 1e6:.2f} MJ/kg, mu {p['mu_l'] * 1e4:.2f}e-4 Pa s, sigma {p['sigma_e'] / 1e6:.2f} MS/m, "
              f"gamma {p['gamma']:.3f} N/m")
        print(f"  field at blanket mid (R {R_b:.2f} m): B_t {B_t:.2f} T, B_p {B_p:.2f} T")
        print(f"  bank: A_x {A_x:.2f} m2, toroidal evaporator {L_tor:.2f} m/end, L_eff {L_eff:.2f} m, "
              f"heat {P_hot:.0f} MW -> {Q_end / 1e6:.2f} MW per bank end, axial flux {Q_end / A_x / 1e6:.2f} MW/m2")
        orient = {
            "toroidal (B_perp = B_p)": (B_p, math.atan(B_p / B_t) * 0, L_eff),
            f"field-aligned helix (delta {pt['delta']:.2f})": (pt["delta"] * math.hypot(B_t, B_p),
                                                                 math.atan(B_p / B_t), L_eff),
            "radial to rear condenser (B_perp = B_t)": (B_t, 0.0, L_ADIA + (T_BZ + L_COND) / 2),
            "poloidal to top/bottom (B_perp = B_t)": (B_t, 0.0, L_ADIA + (L_pol / 2 + L_COND) / 2),
        }
        res_or = {}
        for lab, (Bperp, tilt, Leff) in orient.items():
            if lab.startswith("radial"):
                Ax = 2 * math.pi * R_b * L_pol * (1 - F_PORT) / (2 * N_PORTS)   # same heat per bank, FW area
            elif lab.startswith("poloidal"):
                Ax = 2 * math.pi * R_b / (2 * N_PORTS) * T_BZ * 2
            else:
                Ax = A_x
            w = wick_return(Q_end, Ax, Leff, T, Bperp, F_WICK, pt["r_c"], pt["K"], tilt)
            res_or[lab] = w
            print(f"  {lab:44s} B_perp {Bperp:5.2f} T  u {w['u'] * 1e3:6.2f} mm/s  Darcy {w['dp_darcy']:8.0f} Pa  "
                  f"MHD {w['dp_mhd']:9.0f} Pa  grav {w['dp_grav']:5.0f} Pa  capillary {w['dp_cap']:6.0f} Pa  "
                  f"margin {w['margin']:6.2f}")
        v = vapour_limits(Q_end, F_VAP * A_x, T, pt["r_c"])
        print(f"  vapour: q {v['q'] / 1e6:.2f} MW/m2, sonic limit {v['q_sonic'] / 1e6:.1f}, entrainment limit "
              f"{v['q_ent'] / 1e6:.1f}, Mach {v['mach']:.4f}")

        # volumetric nuclear heating inside the liquid: conduction superheat across a Li layer of
        # thickness DELTA_LI must stay below the incipient-boiling superheat, or the wick boils.
        A_cov = pt["f_cov"] * A_FW
        q3_front = P_hot * 1e6 / (A_cov * LAMBDA_H)            # front-face power density (exp. profile)
        dT_layer = q3_front * DELTA_LI ** 2 / (2 * K_LI)
        # non-condensable helium (and tritium) from Li-6(n,alpha)t, swept to the condenser ends
        n_rate = P_n * 1e6 / (14.06 * 1.602e-13)                 # source neutrons/s
        tbr_hp = hp[pt["tbr_case"]]["TBR"][0]
        mol_he = pt["f_cov"] * n_rate * tbr_hp / 6.022e23
        V_he = mol_he * R_GAS * T / p["p_sat"]
        print(f"  volumetric heating: front power density {q3_front / 1e6:.1f} MW/m3 over {A_cov:.0f} m2 "
              f"(e-fold {LAMBDA_H} m); superheat across a {DELTA_LI * 100:.0f} cm Li layer {dT_layer:.0f} K")
        print(f"  He + T from Li-6 captures: {mol_he * 1e3:.3f} mmol/s each ({V_he * 1e3:.2f} l/s at T_sat, p_sat), "
              f"vented at {2 * N_PORTS} condenser ends")

        TIT = T - pt["appr"]
        eta_hot, PR = helium_brayton(TIT, eps=0.87, dp=pt["dp"])
        c_try = lg.arc_reference()
        c_try.M_n = M_n
        r0 = lg.evaluate(c_try)
        g = P_hot / r0["P_th"]
        eta = g * eta_hot + (1 - g) * ETA_COLD
        tbr = pt["f_cov"] * hp[pt["tbr_case"]]["TBR"][0] + (1 - pt["f_cov"]) * ref["TBR"][0]
        print(f"  neutronics: M_cov {M_cov:.3f} (hot part {M_hot:.3f}), plant M_n {M_n:.3f}, "
              f"mixed 1-D TBR {tbr:.3f} (x0.92 3-D: {0.92 * tbr:.3f})")
        print(f"  hot cycle: TIT {TIT:.0f} K, He Brayton eta {eta_hot:.4f} (PR {PR:.2f}); hot share g {g:.3f}; "
              f"plant eta_th {eta:.4f}")
        conc = lg.arc_reference()
        conc.M_n = M_n
        conc.eta_th = eta
        conc.extra_recirc = {"Li purification, T/He draw-off": pt["extra"]}
        conc.name = f"w6 toroidal Li heat-pipe ({name})"
        r = lg.evaluate(conc)
        print(lg.report(r))
        out[name] = dict(Q_eng=r["Q_eng"], eta=eta, g=g, M_n=M_n, margin_tor=res_or["toroidal (B_perp = B_p)"]["margin"])

    # single-assumption sensitivity on the nominal point
    print("\n-- sensitivity (nominal, one input at a time) --")
    nom = POINTS["nominal"]

    def q_of(f_cov=nom["f_cov"], T=nom["T"], case=nom["case"], f_surf=nom["f_surf"], eta_cold=ETA_COLD):
        c = hp[case]
        hot_rel, _ = hot_split(c)
        M_n = 1.2 * (1 - f_cov) + f_cov * 1.2 * c["M_bb"][0] / M_ref
        P_n = lg.evaluate(lg.arc_reference())["P_n"]
        P_surf = (1 - 14.07 / 17.59) * 525 + 38.6
        P_hot = f_cov * 1.2 * hot_rel / M_ref * P_n + f_surf * P_surf
        cc = lg.arc_reference()
        cc.M_n = M_n
        g = P_hot / lg.evaluate(cc)["P_th"]
        eta_hot = helium_brayton(T - nom["appr"], eps=0.87, dp=nom["dp"])[0]
        cc.eta_th = g * eta_hot + (1 - g) * eta_cold
        cc.extra_recirc = {"x": nom["extra"]}
        return lg.evaluate(cc)["Q_eng"]

    for f in (0.30, 0.40, 0.45, 0.52, 0.60):
        print(f"  coverage f_cov {f:.2f}: Q_eng {q_of(f_cov=f):.3f}")
    for T in (1200.0, 1250.0, 1300.0, 1400.0, 1500.0):
        print(f"  T_sat {T:.0f} K: Q_eng {q_of(T=T):.3f}")
    for case in hp:
        print(f"  neutronics case {case}: Q_eng {q_of(case=case):.3f}")
    print(f"  no surface heat on heat pipes: Q_eng {q_of(f_surf=0.0):.3f}")
    eta_sco2 = _w7.sco2_eta(900.0 - 25.0, 305.15, 0.985)     # W7 sCO2 on the cold FLiBe part, w7-sco2-flibe nominal
    print(f"  stacked with W7 sCO2 on the cold (FLiBe) part, eta_cold {eta_sco2:.4f}: Q_eng "
          f"{q_of(eta_cold=eta_sco2):.3f} (W7 sCO2 alone on all of ARC: eta 0.4677)")
    # coverage at which nominal crosses the bar
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if q_of(f_cov=mid) < lg.BAR_Q_ENG else (lo, mid)
    print(f"  coverage needed for Q_eng = {lg.BAR_Q_ENG}: f_cov {hi:.3f}")
    lo, hi = 900.0, 1500.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if q_of(T=mid) < lg.BAR_Q_ENG else (lo, mid)
    print(f"  T_sat needed for Q_eng = {lg.BAR_Q_ENG}: {hi:.0f} K")
    print("\nsummary:", {k: round(float(v["Q_eng"]), 3) for k, v in out.items()})


if __name__ == "__main__":
    main()
