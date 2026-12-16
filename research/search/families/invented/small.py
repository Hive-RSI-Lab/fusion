"""Small and cheap: hybrids aimed at the lowest overnight cost per net MW, not the highest gain.

Both families drop the superconducting magnet, its cryoplant and the ~1 m inboard shield that
a superconductor needs, and pay for that with resistive copper power. Both are 0-D like the
parent tokamak family; fusion power always comes from physics.fuel_power over parabolic
profiles, never from recovered driver heat.

  inv_small_cu_st   steady spherical tokamak with an unshielded, water-cooled copper centre
                    post that is a replaceable part (cut out and recast with the vacuum vessel),
                    outboard-only FLiBe blanket, no cryoplant. Plasma = tokamak.plasma (IPB98).
  inv_small_cu_rfp  pulsed ohmically heated reversed-field pinch: the confining field is mostly
                    the plasma's own poloidal field, so the copper coils (small TF, vertical
                    field, air-core OH) carry little current and sit outside a full FLiBe
                    blanket. Optional thick flowing FLiBe first wall for >4 MW/m^2.

New scalings are prefixed inv_small_; every one has a source and a trust level.
"""
from __future__ import annotations

import math

from ... import physics as ph
from ...ledger import Design, Geometry, CostAssumptions, MU0, heat_wallplug
from ...scaling import scaling
from ...sources import SOURCES
from ..base import Family, Param
from .. import tokamak as tk
from .. import pulsed as pu
from .. import mirror as mi

CA = CostAssumptions()

SOURCES.setdefault("STPP", "G.M. Voss, S. Allfrey, A. Bond, Q. Huang, P.J. Knight, V. Riccardo, H.R. Wilson, "
                   "Conceptual design of a spherical tokamak power plant, Fusion Eng. Des. 51-52 (2000): "
                   "steady ST plant with an unshielded water-cooled copper centre rod and copper return "
                   "limbs, replaced periodically (page number and lifetime figures citation unverified)")
SOURCES.setdefault("CRC_CU", "CRC Handbook of Chemistry and Physics, Electrical resistivity of pure metals: "
                   "Cu 1.68e-8 Ohm m at 20 C, temperature coefficient ~0.0039 /K")
SOURCES.setdefault("TITAN", "F. Najmabadi et al., The TITAN reversed-field-pinch fusion reactor study, final "
                   "report UCLA-PPG-1200 (1990): ~18 MA, ~18 MW/m^2 neutron wall load, copper-alloy OH "
                   "coils, ohmic ignition, compact high-power-density RFP")
SOURCES.setdefault("YUSHMANOV1990", "P.N. Yushmanov et al., Scalings for tokamak energy confinement, Nucl. "
                   "Fusion 30 (1990) 1999: ITER89-P L-mode scaling 0.048 M^.5 Ip^.85 R^1.2 a^.3 kappa^.5 "
                   "n20^.1 B^.2 P^-.5")
SOURCES.setdefault("CHAPMAN2001", "B.E. Chapman et al., Improved-confinement plasmas at high temperature and "
                   "high beta in the MST reversed-field pinch, PRL 87 (2001) 205001 (citation unverified): "
                   "PPCD plasmas with confinement comparable to tokamak L-mode scaling at the same current")
SOURCES.setdefault("APEX", "M.A. Abdou et al., On the exploration of innovative concepts for fusion chamber "
                   "technology (APEX), Fusion Eng. Des. 54 (2001) 181 (citation unverified): thick flowing "
                   "FLiBe/liquid-metal walls for magnetic fusion")

# ---------------------------------------------------------------- shared copper scaling
RHO_CU = 1.68e-8 * (1 + 0.0039 * 40) * 1.15 * 1.10     # 60 C, CuCrZr alloy, transmutation rise over 1 FPY
J_REF = 10e6                                          # A/m^2 at which the ledger's copper c_kAm is taken
S_CU = scaling("inv_small_cu_joule", "Joule power of a water-cooled copper conductor, rho = 2.4e-8 Ohm m: pure "
               "Cu 1.68e-8 at 20 C, +0.39 %/K to 60 C, x1.15 for a CuCrZr-type alloy, x1.10 for the mean "
               "transmutation rise over one full-power year (the last two are lab allowances)",
               "CRC_CU,LAB", {"J_MA_m2": (0.5, 30.0)}, "E", 1.25,
               "above 30 MA/m^2 steady water cooling of bulk copper is unproven")

# ================================================================ inv_small_cu_st
S_CP_RET = scaling("inv_small_cp_return_limbs", "Return limbs, sliding joints and busbars add 30 % to the centre-"
                   "post Joule power (STPP-class copper TF design)", "STPP,LAB", {}, "S", 1.5,
                   "citation unverified for the 30 % figure")
S_TBR_OUT = scaling("inv_small_outboard_tbr", "Outboard-only enriched FLiBe (+Be multiplier) blanket: TBR = 1.25 "
                    "x (1 - share of first wall taken by the centre post); need >= 1.05", "STPP,ARC1,LAB",
                    {"f_cp": (0.0, 0.25)}, "S", 1.15,
                    "ARC's full-coverage FLiBe gives ~1.08; 1.25 needs enrichment and a multiplier; citation "
                    "unverified")
S_CP_RECAST = scaling("inv_small_cp_recast", "Recast-and-machine price of a replaceable copper centre post, "
                      "0.05 M$/t (copper ~10 $/kg, ~5x for casting, cooling-channel machining and remote "
                      "swap; the activated post is remelted, not stored)", "STPP,LAB", {}, "S", 2.0,
                      "lab allowance; STPP's replacement cost citation unverified")


def cu_st_model(p, ctx):
    pp = dict(p)
    pp["mode"] = "steady"
    pl = tk.plasma(pp, ctx)
    R0, A, kappa, B0 = p["R0"], p["A"], p["kappa"], p["B0"]
    a = pl["a"]
    fuel = p.get("fuel", "DT")
    geom = Geometry("torus", R0=R0, a=a, kappa=kappa)
    r_cp = R0 - a - p["g_in"]
    if r_cp <= 0.05:
        raise ValueError("geometry: no room for a centre post (R0 - a - g_in <= 0.05)")
    # centre post: copper share 0.8 (cooling channels, insulation)
    I_TF = 2 * math.pi * R0 * B0 / MU0                    # A
    A_cu = 0.8 * math.pi * r_cp ** 2
    J_cp = I_TF / A_cu
    h_pl = 2 * 0.9 * kappa * a                            # first-wall height on the inboard side
    h_cp = 1.1 * 2 * kappa * a + 1.0
    P_cp = ctx.use(S_CU, RHO_CU * I_TF ** 2 * h_cp / A_cu / 1e6, J_MA_m2=J_cp / 1e6)
    P_cu = P_cp * (1 + 0.3 * ctx.use(S_CP_RET, 1.0))
    mi._coil_limit(ctx, "copper", B0 * R0 / r_cp)
    # neutrons: the post takes its share of the first wall area, unshielded
    S_fw = geom.surface(0.0)
    A_in = 2 * math.pi * (R0 - a) * h_pl
    f_cp = min(A_in / S_fw, 0.5)
    P_n = pl["P_n"]
    wl_cp = f_cp * P_n / (2 * math.pi * r_cp * h_pl)
    wl_out = (1 - f_cp) * P_n / max(S_fw - A_in, 1e-3)
    ctx.margin("neutron_wall_load", wl_out / ctx.use(tk.S_WALL, 4.0))
    ctx.margin("cp_neutron_load", wl_cp / ctx.use(tk.S_WALL, 4.0))
    tbr = ctx.use(S_TBR_OUT, 1.25, f_cp=f_cp) * (1 - f_cp)
    ctx.margin("tritium_breeding", 1.05 / tbr)
    # the post is replaced on the vessel's schedule (ARC's vv_life_fpy): recast copper, capitalised
    # like the pulsed families' consumables
    m_cp_t = 8.9 * A_cu * h_cp
    C_swap = m_cp_t * ctx.use(S_CP_RECAST, 0.05)          # M$
    annual = C_swap * CA.capacity_factor / CA.vv_life_fpy
    C_cp_repl = annual * pu._CAP_PER_ANNUAL
    l_turn = 2 * h_cp + 2 * (R0 + a + CA.d_out - r_cp / 2)
    kAm = I_TF / 1e3 * l_turn * J_REF / max(J_cp, 1.0) * (1 / 0.8)
    f_n = pl["P_n"] / pl["P_fus"]
    if pl["P_cd"] > 0 and pl["P_aux"] > 0:
        share = min(pl["P_cd"] / pl["P_aux"], 1.0)
        heating = {"LHCD": share, "ICRF": 1 - share} if share < 1 else {"LHCD": 1.0}
    else:
        heating = {"ICRF": 1.0}
    d = Design(name=p.get("name", "cu-centrepost ST"), geom=geom, P_fus=pl["P_fus"], P_heat=pl["P_aux"],
               f_n=f_n, heating=heating, blanket="flibe", M_n=1.2 * (1 - f_cp), magnet="copper", B0=B0,
               coil_kAm=kAm, P_coil_el=P_cu / 0.95, C_driver=C_cp_repl, fuel=fuel)
    pl.update(r_cp=r_cp, I_TF_MA=I_TF / 1e6, J_cp_MA_m2=J_cp / 1e6, h_cp=h_cp, P_cp_joule=P_cu,
              f_cp=f_cp, wall_load=wl_out, wall_load_cp=wl_cp, TBR=tbr, m_cp_t=m_cp_t,
              C_cp_swap=C_swap, C_cp_replacement_capital=C_cp_repl, B_cp=B0 * R0 / r_cp)
    return d, pl


CU_ST_PARAMS = {
    "R0": Param(1.5, 6.0, log=True, doc="major radius, m"),
    "A": Param(1.4, 2.2, doc="aspect ratio"),
    "kappa": Param(2.0, 3.0, doc="separatrix elongation"),
    "B0": Param(1.0, 4.0, doc="vacuum field on axis, T"),
    "q95": Param(4.0, 14.0),
    "fGW": Param(0.4, 1.0, doc="Greenwald fraction"),
    "T": Param(5.0, 25.0, doc="volume-average electron temperature, keV"),
    "paux_frac": Param(0.01, 0.2, log=True, doc="heating floor as a share of P_fus"),
    "g_in": Param(0.05, 0.3, doc="plasma edge to copper post (armour + gap), m"),
}

CU_ST_DOC = """Parents: tokamak family (spherical tokamak, IPB98 plasma) + Culham STPP copper centre rod (Voss 2000) + ARC FLiBe blanket (outboard only).
Mechanism: A steady spherical tokamak whose toroidal field comes from a single unshielded water-cooled copper centre post, cut out and recast every full-power year with the vacuum vessel, so the machine has no superconductor, no cryoplant and no inboard shield or blanket; the outboard FLiBe tank does all the breeding.
Why it could beat its parents: dropping the ~1 m inboard shield lets the plasma sit at A~1.5 and R0~2-4 m with high beta, and copper costs a few M$ against hundreds for HTS, so the overnight cost per net MW can fall even though 50-200 MW of Joule power is recirculated.
Least certain: tritium breeding with an outboard-only blanket (the post hides 10-25 % of the first wall) and copper life under ~4 MW/m^2 of 14 MeV neutrons; also solenoid-free start-up at reactor scale.

Model: tokamak.plasma in steady mode; centre-post Joule rho I_TF^2 h / A_cu (+30 % return limbs);
neutron load on the post and the outboard wall each <= 4 MW/m^2; TBR margin; post replacement
capitalised into C_driver at the ledger's fabricated-part price.
"""

# ================================================================ inv_small_cu_rfp
S_RFP_TAU = scaling("inv_small_rfp_confinement", "RFP energy confinement = H x ITER89-P L-mode scaling with B = edge "
                    "poloidal field (MST PPCD plasmas reached ~L-mode-comparable confinement)",
                    "YUSHMANOV1990,CHAPMAN2001", {"H": (0.0, 1.0), "Ip_MA": (0.2, 2.5)}, "S", 2.0,
                    "measured RFP confinement only to ~2 MA and transiently; citation unverified")
S_RFP_BETA = scaling("inv_small_rfp_beta", "Poloidal beta limit beta_theta <= 0.20 (MST/RFX range)", "CHAPMAN2001,TITAN",
                     {"Ip_MA": (0.2, 2.5)}, "S", 1.5,
                     "citation unverified; measured only up to the ~2 MA RFX-mod current")
S_RFP_OHM = scaling("inv_small_rfp_ohmic", "RFP loop power = f_anom x neoclassical-Spitzer ohmic power of the "
                    "toroidal current (f_anom covers dynamo and the poloidal current, ~2-3 measured, ~1 with PPCD)",
                    "TITAN,CHAPMAN2001", {"f_anom": (1.0, 10.0)}, "S", 2.0, "citation unverified")
S_RFP_SHELL = scaling("inv_small_rfp_wall_modes", "Resistive wall modes held by active feedback through a thick "
                      "blanket (RFX-mod feedback measured with a thin close shell only)", "TITAN,LAB", {}, "S", 2.0)
S_MFE_LIQ = scaling("inv_small_mfe_liquid_wall", "Thick flowing FLiBe first wall in a magnetised torus (MHD drag, "
                    "splash and evaporation into the edge unmeasured)", "APEX,HYLIFE", {}, "S", 2.0,
                    "citation unverified")


def cu_rfp_model(p, ctx):
    R0, A, Ip = p["R0"], p["A"], p["Ip"]
    a = R0 / A
    fuel = p.get("fuel", "DT")
    geom = Geometry("torus", R0=R0, a=a, kappa=1.0)
    V = 2 * math.pi ** 2 * R0 * a ** 2
    B_th = MU0 * Ip * 1e6 / (2 * math.pi * a)           # edge poloidal field, T
    nGW = Ip / (math.pi * a ** 2)
    n_avg = p["fGW"] * nGW                                # 1e20
    ctx.margin("greenwald", p["fGW"] / ctx.use(tk.S_GW, 1.0))
    beta_th = p["beta_theta"]
    ctx.margin("beta", beta_th / ctx.use(S_RFP_BETA, 0.20, Ip_MA=Ip))
    p_avg = beta_th * B_th ** 2 / (2 * MU0)              # Pa
    T = p_avg / (2 * n_avg * 1e20 * ph.KEV)               # keV, Te = Ti
    if not (0.05 < T < 500.0):
        raise ValueError(f"plasma: temperature {T:.3g} keV out of the model's range")
    nu_n, nu_T = 1.2, 1.5
    ne = ph.profile(n_avg * 1e20, nu_n - 1)
    Te = ph.profile(T, nu_T - 1)
    fp = ph.fuel_power(fuel, ne, Te, f_He=p.get("f_He", 0.05), Zimp=p.get("Zimp", 8), Zeff=p.get("Zeff", 1.6))
    ph.check_rates(ctx, fuel, float(Te[0]))
    MW = V / 1e6
    P_fus = ph.vol_avg(fp["p_fus"]) * MW
    P_n = ph.vol_avg(fp["p_n"]) * MW
    P_ch = P_fus - P_n
    W = 1.5 * ph.vol_avg(ne * Te + fp["n_i"] * Te) * ph.KEV * V / 1e6     # MJ
    Zeff = fp["Zeff"]
    P_br = ctx.use(ph.S_BREMS, ph.vol_avg(ph.brems(ne, Te, Zeff)) * MW, Te_keV=float(Te[0]))
    P_line = ctx.use(ph.S_LINE, ph.vol_avg(ph.line_rad(ne, Te, p.get("c_W", 1e-5))) * MW, Te_keV=T)
    P_syn = ctx.use(ph.S_SYN, float(ph.synchrotron(R0, a, 1.0, 1.3 * B_th, ne[0], Te[0], an=nu_n - 1,
                                                   aT=nu_T - 1)) / 1e6, Te0_keV=float(Te[0]), aspect=A)
    P_rad = P_br + P_line + P_syn
    eta = 1.65e-9 * Zeff * 17.0 / (1.3 * T) ** 1.5
    P_ohm = ctx.use(S_RFP_OHM, p["f_anom"] * eta * 2 * math.pi * R0 * (Ip * 1e6) ** 2 / (math.pi * a ** 2) / 1e6,
                    f_anom=p["f_anom"])
    P_aux = p["paux_frac"] * P_fus
    P_in = P_ch + P_ohm + P_aux
    ctx.margin("radiation_collapse", P_rad / P_in)
    P_loss = max(P_in - P_rad, 1e-3)
    tau_req = W / P_loss
    t89_0 = (0.048 * math.sqrt(fp["A_mean"]) * Ip ** 0.85 * R0 ** 1.2 * a ** 0.3 * max(n_avg, 1e-3) ** 0.1
             * B_th ** 0.2 * P_loss ** -0.5)
    t89 = ctx.use(S_RFP_TAU, t89_0, H=tau_req / t89_0, Ip_MA=Ip)
    H = tau_req / t89
    ctx.margin("confinement_H", H / 1.2)
    ctx.margin("divertor_Psep_R", P_loss / R0 / ctx.use(tk.S_PSEP, 32.0))
    ctx.use(S_RFP_SHELL, 1.0)
    # first wall
    S_fw = geom.surface(0.0)
    wl = P_n / S_fw
    if p["wall"] == "liquid":
        ctx.use(S_MFE_LIQ, 1.0)
        ctx.margin("neutron_wall_load", wl / ctx.use(pu.S_WALL_LIQ, 20.0))
    else:
        ctx.margin("neutron_wall_load", wl / ctx.use(tk.S_WALL, 4.0))
    # copper coils outside blanket + shield (minor radius b_c), steady during the flat-top
    J = p["J_coil"]
    b_c = a + CA.d_out
    NI_TF = 2 * math.pi * R0 * 0.15 * B_th / MU0          # reversed edge toroidal field, |F| ~ 0.15
    li = 0.5
    B_v = MU0 * Ip * 1e6 / (4 * math.pi * R0) * (math.log(8 * A) + beta_th + li / 2 - 1.5)
    R_ef = R0 + b_c
    NI_EF = 2 * R_ef * max(B_v, 0.0) / (0.7 * MU0)
    # air-core copper OH solenoid in the bore, swung +-B_OH; flux from tokamak's cs_flux form
    r_oh = R0 - a - CA.d_in - 0.1
    L_p = MU0 * R0 * (math.log(8 * A) - 2 + li / 2)
    V_loop = P_ohm / Ip                                   # V
    t_flat = p["t_flat"]
    psi_need = Ip * 1e6 * (L_p + 0.45 * MU0 * R0) + V_loop * t_flat
    B_oh = p["B_OH"]
    mi._coil_limit(ctx, "copper", B_oh)
    psi_av = ctx.use(tk.S_FLUX, 2 * B_oh * math.pi * 0.52 * max(r_oh, 0.0) ** 2 * 1.3)
    ctx.margin("cs_flux", psi_need / psi_av if psi_av > 0 else 99.0)
    h_oh = 2 * (a + CA.d_out)
    NI_OH = B_oh * h_oh / MU0
    r_oh_m = max(r_oh, 0.05) * 0.75
    joule = J * (NI_TF * 2 * math.pi * b_c + NI_EF * 2 * math.pi * R_ef + NI_OH * 2 * math.pi * r_oh_m / 3)
    P_coil = ctx.use(S_CU, RHO_CU * joule / 1e6, J_MA_m2=J / 1e6)
    kAm = (NI_TF * 2 * math.pi * b_c + NI_EF * 2 * math.pi * R_ef + NI_OH * 2 * math.pi * r_oh_m) / 1e3 * J_REF / J
    W_oh = B_oh ** 2 / (2 * MU0) * math.pi * max(r_oh, 0.05) ** 2 * h_oh
    E_CS = (0.5 * L_p * (Ip * 1e6) ** 2 + W_oh) / 1e9     # GJ swung through the supplies each pulse
    # ohmic power counts as heating (wall plug 0.9) so Q_sci = P_fus / (P_ohm + P_aux)
    P_heat = P_ohm + P_aux
    # every magnetic family keeps at least 1 % of P_fus as heating for burn control (ohmic counts here)
    ctx.margin("heating_floor", 0.01 * P_fus / max(P_heat, 1e-9))
    eta_heat = P_heat / (P_ohm / 0.9 + P_aux / heat_wallplug("ICRF")) if P_heat > 0 else 0.9
    t_ramp = Ip / p["dIdt"]
    d = Design(name=p.get("name", "cu RFP"), geom=geom, P_fus=P_fus, P_heat=P_heat, f_n=P_n / P_fus,
               eta_heat=eta_heat, heating={"ICRF": 1.0}, blanket="flibe", magnet="copper", B0=1.6 * B_th,
               coil_kAm=kAm, P_coil_el=P_coil / 0.95, t_flat=t_flat, t_dwell=p["t_dwell"],
               t_ramp_up=t_ramp, t_ramp_down=t_ramp, E_CS_GJ=E_CS, fuel=fuel)
    info = dict(a=a, Ip=Ip, B_theta_a=B_th, n_avg=n_avg, T=T, Te0=float(Te[0]), V=V, P_fus=P_fus, P_n=P_n,
                P_ch=P_ch, W=W, Zeff=Zeff, P_brems=P_br, P_line=P_line, P_sync=P_syn, P_rad=P_rad,
                P_ohm=P_ohm, P_aux=P_aux, P_loss=P_loss, tau_E=tau_req, H89_req=H, V_loop=V_loop,
                wall_load=wl, P_coil_joule=P_coil, psi_need=psi_need, psi_av=psi_av, E_CS_GJ=E_CS,
                Q_sci=P_fus / max(P_heat, 1e-6), nTtau=n_avg * T * tau_req)
    return d, info


CU_RFP_PARAMS = {
    "R0": Param(2.0, 8.0, log=True, doc="major radius, m"),
    "A": Param(3.5, 8.0, doc="aspect ratio"),
    "Ip": Param(4.0, 30.0, log=True, doc="plasma current, MA"),
    "fGW": Param(0.2, 1.0, doc="Greenwald fraction"),
    "beta_theta": Param(0.05, 0.3, doc="poloidal beta (sets the temperature)"),
    "f_anom": Param(1.0, 6.0, log=True, doc="loop power over neoclassical Spitzer"),
    "paux_frac": Param(0.0, 0.05, doc="burn-control heating, share of P_fus"),
    "t_flat": Param(30.0, 3600.0, log=True, doc="flat-top, s"),
    "t_dwell": Param(10.0, 120.0, log=True, doc="time between flat-tops, s"),
    "dIdt": Param(0.5, 5.0, log=True, doc="current ramp rate, MA/s"),
    "B_OH": Param(4.0, 18.0, doc="air-core copper OH peak field, T"),
    "J_coil": Param(2e6, 2.5e7, log=True, doc="copper coil current density, A/m^2"),
    "wall": Param(choices=("solid", "liquid")),
}

CU_RFP_DOC = """Parents: TITAN copper reversed-field pinch (Najmabadi 1990) + tokamak family's 0-D plasma and pulse ledger + HYLIFE/APEX thick FLiBe wall.
Mechanism: A pulsed reversed-field pinch heated only by its own ohmic current: the confining field is the plasma's poloidal field, so the copper coils carry ~10x less current than a tokamak's TF, sit outside a full FLiBe blanket, and need no cryoplant; an optional flowing FLiBe first wall takes TITAN-class 10-20 MW/m^2.
Why it could beat its parents: power density is set by Ip^2/a^2 rather than by a coil field, so a 2-4 m machine with copper coils reaches GW fusion power at near-ignition (Q_sci > 50 with ohmic heating only), while the tokamak needs a superconducting magnet and a shield and TITAN needed a steady current drive that was never shown.
Least certain: RFP energy confinement at 10-30 MA (measured only to ~2 MA, at best tokamak-L-mode-like), and holding resistive wall modes with the shell behind a thick blanket.

Model: n from f_GW, T from beta_theta and the edge poloidal field, fusion by fuel_power; ohmic
power f_anom x Spitzer; tau needed against H x ITER89-P (S); copper TF/EF/OH Joule from the
ampere-metres; inductive pulse with the tokamak cs_flux form and a copper air-core OH.
"""

FAMILIES = [
    Family("inv_small_cu_st", "Copper centre-post ST, outboard FLiBe, no cryoplant", cu_st_model, CU_ST_PARAMS,
           {"fuel": "DT"}, CU_ST_DOC),
    Family("inv_small_cu_rfp", "Ohmic copper-coil RFP, pulsed, FLiBe blanket", cu_rfp_model, CU_RFP_PARAMS,
           {"fuel": "DT"}, CU_RFP_DOC),
]
