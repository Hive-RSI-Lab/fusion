"""Invented hybrids, lens "pulsed compression of magnetised targets": a field-reversed configuration
(FRC) formed, translated into a flux-conserving cylindrical liner and compressed self-similarly.

inv_compress_frc_zpinch   the liner is a thin metal shell imploded as a Z-pinch by a linear
                          transformer driver (LTD) at <= 0.1 Hz (FRCHX-style target on a Z-IFE driver).
inv_compress_frc_vortex   the liner is a slow rotating liquid-lithium vortex driven by pistons at
                          <= 1 Hz (MTF driver), the target a collision-merged hot FRC (C-2W style
                          formation) staged into the liner.

Shared physics (one 0-D model, two drivers):
  target     pressure balance n_m (Te+Ti) = B_w^2/2mu0, <beta> = 1 - x_s^2/2 (Tuszewski 1988).
  compress   flux-conserving liner, radial ratio C: B ~ C^2, n ~ C^2.4, T ~ C^1.6, l ~ C^-0.4 at fixed
             x_s (Spencer, Tuszewski & Linford 1983, the liner limit of their adiabatic laws).
  losses     particle lifetime from the Slough empirical fit (tau_N ~ E^0.5 x_s^0.8 r_s^2.1 n^0.6);
             energy leaves with the particles; bremsstrahlung during the burn.
  burn       0-D Euler burn over the dwell r_w2/v from physics.fuel_power with alpha self-heating at a
             deposited share set by r_s/rho_alpha and fuel burn-up; the yield is a fuel reaction rate.
  stability  tilt: kinetic s*/E <= 0.5 at the initial and the final state (empirical, trust S).
  energy     liner work = rise of plasma + field energy inside the whole liner length (field outside
             the FRC ends included); liner kinetic energy = work / 0.3 coupling (pulsed.S_MTF_COUPLE).
  Q_sci      yield / (liner kinetic energy + initial target energy); recovered energy never counts.
Every point is speculative: the coupling, the formation efficiency and the tilt criterion are S.
"""
from __future__ import annotations

import math

from ... import physics as ph
from ...ledger import Design, Geometry
from ...scaling import scaling
from ...sources import SOURCES
from ..base import Family, Param
from .. import pulsed

SOURCES.setdefault("INV_COMPRESS_SLOUGH_HOFFMAN",
                   "J.T. Slough and A.L. Hoffman, Stability of field-reversed configurations in the large s* "
                   "regime, Phys. Fluids B 5 (1993) 4366 (citation unverified).")
SOURCES.setdefault("INV_COMPRESS_DEGNAN2013",
                   "J.H. Degnan et al., Recent magneto-inertial fusion experiments on the field reversed "
                   "configuration heating experiment (FRCHX), Nucl. Fusion 53 (2013) 093003 (citation unverified).")

# ---------------------------------------------------------------- shared FRC scalings
S_LINER = scaling("inv_compress_frc_liner_adiabatic",
                  "Self-similar adiabatic compression of an FRC by a flux-conserving cylindrical liner at fixed "
                  "x_s: B ~ C^2, n ~ C^2.4, T ~ C^1.6, l ~ C^-0.4 (ends free). Compressions measured to a wall-"
                  "field ratio ~7 (C ~2.6); beyond that the law is extrapolated",
                  "SPENCER,TUSZEWSKI", {"C": (1.0, 2.6)}, "E", 1.5)
S_TAUN = scaling("inv_compress_frc_tauN",
                 "FRC particle lifetime, Slough empirical fit tau_N = 3.2e-15 E^0.5 x_s^0.8 r_s^2.1 n^0.6 "
                 "(s, m, m^-3); energy assumed to leave with the particles",
                 "SLOUGH", {"n_m": (1e19, 5e21), "r_s": (0.02, 0.6)}, "E", 2.0,
                 "validity range is the approximate span of the fitted experiments")
S_SSTAR = scaling("inv_compress_frc_tilt_sstar",
                  "Tilt stability of a kinetic FRC: s*/E <= 0.5 with s* = r_s/(4 rho_i) at the wall field; "
                  "Ma et al. 2025 MHD runs find compression itself can trigger tilt at slow ramps",
                  "INV_COMPRESS_SLOUGH_HOFFMAN,LAB", {"C": (1.0, 2.6)}, "S", 2.0,
                  "citation unverified; threshold seen only in uncompressed or mildly compressed FRCs")
S_FORM = scaling("inv_compress_frc_formation",
                 "FRC formation + translation: wall-plug to initial target energy (plasma + field in the liner) "
                 "0.3 (lab estimate; theta-pinch and merging formation sections)", "C2W,LAB", {}, "S", 2.0)
S_FORM_COST = scaling("inv_compress_frc_former_cost",
                      "FRC formation and translation section 50 M$ + 20 M$ per MJ of formation bank (lab guess)",
                      "LAB", {}, "S", 3.0)
S_ALPHA = scaling("inv_compress_alpha_deposition",
                  "Alpha energy deposited in the compressed FRC: 1 - exp(-r_s/(2 rho_alpha)), rho_alpha at "
                  "the wall field (0-D estimate; FRC alpha orbits are large and not well confined at the null)",
                  "LAB", {}, "S", 2.0)
S_PULSE = scaling("inv_compress_zpinch_implosion_time",
                  "Pulsed-power liner implosion time <= 2 us on an LTD-class driver (LTD designs deliver ~0.1-1 "
                  "us pulses; FRCHX on Shiva Star used ~20 us with a capacitor bank)",
                  "STYGAR2015,INV_COMPRESS_DEGNAN2013,LAB", {}, "S", 2.0, "citation unverified")
S_LIQ_MIN = scaling("inv_compress_liquid_liner_min_radius",
                    "A rotating liquid liner stays coherent (Rayleigh-Taylor at stagnation) down to a final "
                    "radius of 3 cm (lab guess; General Fusion public claims only)", "MTF,LAB", {}, "S", 2.0)

_A_DT = 2.5            # mean D-T ion mass, amu
_N_BURN = 40           # Euler steps over the dwell


def _beta_avg(x):
    return 1.0 - 0.5 * x * x


def _tau_n(E, x, r_s, n_m):
    return 3.2e-15 * math.sqrt(E) * x ** 0.8 * r_s ** 2.1 * n_m ** 0.6


def _sstar_over_E(r_s, B, Ti, E):
    rho_i = math.sqrt(2 * _A_DT * ph.AMU * Ti * ph.KEV) / (ph.E_CH * B)
    return r_s / (4 * rho_i) / E


def _field_energy(B, r_w, r_s, x, l_s, L, T_tot, n_m):
    """Plasma + field energy inside a liner of length L (J): gap field over the FRC, internal field,
    plasma thermal energy, and the vacuum field filling the liner beyond the FRC ends."""
    pB = B * B / (2 * ph.MU0)
    b = _beta_avg(x)
    W_gap = pB * math.pi * (r_w ** 2 - r_s ** 2) * l_s
    W_int = pB * (1 - b) * math.pi * r_s ** 2 * l_s
    W_pl = 1.5 * b * n_m * T_tot * ph.KEV * math.pi * r_s ** 2 * l_s
    W_end = pB * math.pi * r_w ** 2 * max(L - l_s, 0.0)
    return W_gap + W_int + W_pl + W_end, W_pl


def _burn(ctx, fuel, n0, Ti0, V, t_dwell, tau, f_dep, Zeff):
    """0-D burn at fixed volume: particles leak at tau (taking their energy), alphas heat at f_dep,
    bremsstrahlung cools, fuel burns up. Returns (yield J, peak Ti, fuel burn-up fraction)."""
    dt = t_dwell / _N_BURN
    n, W = n0, 3 * n0 * Ti0 * ph.KEV                    # J/m^3, Te = Ti
    Y, Tmax, burned = 0.0, Ti0, 0.0
    q = ph.Q_MEV["DT"] * ph.MEV
    for _ in range(_N_BURN):
        Ti = min(max(W / (3 * n * ph.KEV), 0.05), 300.0)
        Tmax = max(Tmax, Ti)
        r = ph.fuel_power(fuel, n, Ti, f_He=0.0, Zeff=Zeff)
        p_fus, p_ch = float(r["p_fus"]), float(r["p_ch"])
        p_br = float(ph.brems(n, Ti, Zeff))
        Y += p_fus * V * dt
        dn_burn = 2 * p_fus / q * dt                    # two fuel ions per reaction
        burned += dn_burn
        W += (f_dep * p_ch - p_br - W / tau) * dt
        n = n * math.exp(-dt / tau) - dn_burn
        if n <= n0 * 1e-3 or W <= 0:
            break
    ph.check_rates(ctx, fuel, Tmax)
    ctx.use(ph.S_BREMS, 1.0, Te_keV=Tmax)
    return Y, Tmax, burned / n0


def _frc_shot(p, ctx, v, t_trans):
    """Target formation, liner compression and burn shared by both drivers. Returns a dict (SI, J)."""
    r_w0, x, B0, T0, E0, C = p["r_w0"], p["x_s"], p["B_w0"], p["T0_keV"], p["elong"], p["C"]
    L_over = p.get("L_liner_over_l", 1.5)
    fuel, Zeff = p.get("fuel", "DT"), p.get("Zeff", 1.3)
    if fuel != "DT":
        raise ValueError("geometry: these families burn D-T only (liquid FLiBe wall, D-T yield bookkeeping)")
    if min(r_w0, B0, T0, E0, v) <= 0 or not 0.3 <= x < 1 or C <= 1 or L_over < 1:
        raise ValueError("geometry: non-positive target, x_s outside [0.3, 1), C <= 1 or short liner")
    # initial target
    n_m0 = B0 ** 2 / (2 * ph.MU0) / (T0 * ph.KEV)
    r_s0 = x * r_w0
    l_s0 = 2 * E0 * r_s0
    L = L_over * l_s0
    W0, Wp0 = _field_energy(B0, r_w0, r_s0, x, l_s0, L, T0, n_m0)
    # compression (self-similar, x_s fixed)
    ctx.use(S_LINER, 1.0, C=C)
    B2, r_w2, r_s2 = B0 * C ** 2, r_w0 / C, r_s0 / C
    l_s2 = l_s0 * C ** -0.4
    n_m2_ad, T2 = n_m0 * C ** 2.4, T0 * C ** 1.6
    E2 = l_s2 / (2 * r_s2)
    tau0 = ctx.use(S_TAUN, _tau_n(E0, x, r_s0, n_m0), n_m=n_m0, r_s=r_s0)
    tau_c = min(tau0, tau0 * C ** -0.36)                  # tau_N ~ C^-0.36 along the compression
    t_c = r_w0 * (1 - 1 / C) / v
    ctx.margin("frc_lifetime", (t_trans + t_c) / tau_c)
    f_N = math.exp(-(t_trans + t_c) / tau_c)
    n_m2 = n_m2_ad * f_N
    W2, Wp2 = _field_energy(B2, r_w2, r_s2, x, l_s2, L, T2, n_m2_ad)
    W_comp = max(W2 - W0, 1e-9)
    # tilt (kinetic s*/E), initial and final
    sE = max(_sstar_over_E(r_s0, B0, T0 / 2, E0), _sstar_over_E(r_s2, B2, T2 / 2, E2))
    ctx.margin("frc_tilt_sstar", sE / ctx.use(S_SSTAR, 0.5, C=C))
    # burn over the dwell at peak compression
    t_dwell = r_w2 / v
    tau2 = _tau_n(E2, x, r_s2, n_m2)
    tau2 = ctx.use(S_TAUN, tau2, n_m=n_m2, r_s=r_s2)
    rho_a = math.sqrt(2 * 4.0 * ph.AMU * 3.5 * ph.MEV) / (2 * ph.E_CH * B2)
    f_dep = ctx.use(S_ALPHA, 1 - math.exp(-r_s2 / (2 * rho_a)))
    f_dep = min(max(f_dep, 0.0), 1.0)
    n_avg2 = _beta_avg(x) * n_m2
    V2 = math.pi * r_s2 ** 2 * l_s2
    Y, Tmax, f_burn = _burn(ctx, fuel, n_avg2, T2 / 2, V2, t_dwell, tau2, f_dep, Zeff)
    return dict(Y=Y, W0=W0, Wp0=Wp0, W2=W2, W_comp=W_comp, n_m0=n_m0, n_m2=n_m2, T2_keV=T2, Ti_max=Tmax,
                B2=B2, r_w2=r_w2, r_s2=r_s2, l_s2=l_s2, V2=V2, t_c=t_c, t_dwell=t_dwell, tau0=tau0, tau2=tau2,
                f_N=f_N, sstar_E=sE, f_alpha=f_dep, f_burn=f_burn, L_liner=L, fuel=fuel)


def _info(s):
    keys = ("n_m0", "n_m2", "T2_keV", "Ti_max", "B2", "r_w2", "r_s2", "l_s2", "t_c", "t_dwell", "tau0", "tau2",
            "f_N", "sstar_E", "f_alpha", "f_burn", "L_liner")
    out = {k: s[k] for k in keys}
    out.update(Y_MJ=s["Y"] / 1e6, W_target0_MJ=s["W0"] / 1e6, W_compressed_MJ=s["W2"] / 1e6,
               W_work_MJ=s["W_comp"] / 1e6)
    return out


# ---------------------------------------------------------------- family A: Z-pinch liner on an LTD
def zpinch_model(p, ctx):
    v, rep, R_ch = p["v_liner"], p["rep"], p["R_ch"]
    if min(rep, R_ch) <= 0:
        raise ValueError("geometry: non-positive rep rate or chamber")
    t_trans = 2 * 2 * p["elong"] * p["x_s"] * p["r_w0"] / p.get("v_trans", 2e5)
    s = _frc_shot(p, ctx, v, t_trans)
    Y = s["Y"] / 1e6                                              # MJ
    ctx.margin("implosion_time", s["t_c"] / ctx.use(S_PULSE, 2e-6))
    ctx.margin("liner_final_radius", 1e-3 / s["r_w2"])           # a metal shell cannot close below ~1 mm
    eta_c = ctx.use(pulsed.S_MTF_COUPLE, 0.3)
    E_KE = s["W_comp"] / eta_c / 1e6                              # liner kinetic energy, MJ
    f_load = ctx.use(pulsed.S_LOAD_FRAC, 0.3)
    E_need = E_KE / f_load
    I = math.sqrt(E_need / 0.025)
    E_bank = ctx.use(pulsed.S_BANK_LTD, 0.025 * I ** 2, I_MA=I)
    ctx.margin("driver_rep_rate", rep / ctx.use(pulsed.S_REP_LTD, 0.1))
    f_rec = p.get("f_rec", 0.0)
    if f_rec > 0:
        f_rec = ctx.use(pulsed.S_RECOVER, f_rec)
    if not 0 <= f_rec < 1:
        raise ValueError("geometry: recovered share must be in [0, 1)")
    eta_f = ctx.use(S_FORM, 0.3)
    W0 = s["W0"] / 1e6
    E_form = W0 / eta_f
    P_fus = Y * rep
    P_n = ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"] * P_fus
    info = _info(s)
    info.update(rep=rep, E_liner_MJ=E_KE, E_bank_MJ=E_bank, I_MA=I, E_form_MJ=E_form,
                m_liner_kg=2 * E_KE * 1e6 / v ** 2, Q_sci=Y / (E_KE + W0))
    pulsed._chamber(ctx, Y, rep, P_n, R_ch, "liquid", info)
    C_shot = p.get("C_shot", 100.0)
    ctx.use(pulsed.S_RTL_COST, 1.0, C_shot=C_shot)
    annual, C_cons = pulsed._consumables(C_shot, rep)
    C_form = ctx.use(S_FORM_COST, 50.0 + 20.0 * E_form)
    C_drv = 10.0 * E_bank + C_form + C_cons
    unspent = (1 - f_load) * E_bank
    d = Design(name=p.get("name", "inv_compress_frc_zpinch"), geom=Geometry("sphere", r=R_ch), P_fus=P_fus,
               blanket="flibe", magnet="none", B0=0.0, fuel="DT",
               P_drv_el=((E_bank - f_rec * unspent) / 0.9 + E_form) * rep,
               P_drv_heat=(f_load * E_bank + W0) * rep, C_driver=C_drv)
    info.update(C_shot=C_shot, C_consumables_yr=annual, C_driver=C_drv, f_rec=f_rec)
    return d, info


ZPINCH_PARAMS = {
    "r_w0": Param(0.02, 0.3, log=True, doc="initial liner radius, m"),
    "x_s": Param(0.5, 0.85, doc="separatrix / liner radius"),
    "B_w0": Param(0.5, 5.0, log=True, doc="initial wall field, T"),
    "T0_keV": Param(0.2, 2.0, log=True, doc="initial Te + Ti, keV (theta-pinch formation ~0.3-0.5)"),
    "elong": Param(2.0, 10.0, doc="FRC elongation l_s / 2 r_s"),
    "C": Param(2.0, 30.0, log=True, doc="radial liner compression ratio"),
    "v_liner": Param(3e3, 1e5, log=True, doc="liner implosion speed, m/s"),
    "rep": Param(1e-3, 0.3, log=True, doc="shots per second"),
    "f_rec": Param(0.0, 0.5, doc="share of the unspent bank energy recovered after the shot"),
    "R_ch": Param(2.0, 12.0, log=True, doc="chamber radius, m"),
    "C_shot": Param(30.0, 1e4, log=True, doc="transmission line + liner + target per shot, $"),
}


# ---------------------------------------------------------------- family B: slow liquid vortex liner
def vortex_model(p, ctx):
    v, rep, f_rec = p["v_liner"], p["rep"], p["f_rec"]
    if rep <= 0:
        raise ValueError("geometry: non-positive rep rate")
    if not 0 <= f_rec < 1:
        raise ValueError("geometry: recovered share must be in [0, 1)")
    t_trans = 2 * 2 * p["elong"] * p["x_s"] * p["r_w0"] / p.get("v_trans", 2e5)
    s = _frc_shot(p, ctx, v, t_trans)
    Y = s["Y"] / 1e6
    ctx.margin("liquid_liner_final_radius", ctx.use(S_LIQ_MIN, 0.03) / s["r_w2"])
    eta_c = ctx.use(pulsed.S_MTF_COUPLE, 0.3)
    E_liner = s["W_comp"] / eta_c / 1e6
    eta_drv = ctx.use(pulsed.S_MTF_DRIVE, 0.5)
    ctx.margin("rep_rate", rep / ctx.use(pulsed.S_MTF_REP, 1.0))
    eta_f = ctx.use(S_FORM, 0.3)
    W0 = s["W0"] / 1e6
    E_form = W0 / eta_f
    R_ch = p.get("R_ch_over_r0", 3.0) * max(p["r_w0"], s["L_liner"] / 2)
    P_fus = Y * rep
    P_n = ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"] * P_fus
    info = _info(s)
    info.update(rep=rep, E_liner_MJ=E_liner, E_form_MJ=E_form, Q_sci=Y / (E_liner + W0), R_ch=R_ch)
    pulsed._chamber(ctx, Y, rep, P_n, R_ch, "liquid", info)
    C_drv = ctx.use(pulsed.S_MTF_COST, 40.0 * E_liner + 50.0) + ctx.use(S_FORM_COST, 20.0 * E_form)
    d = Design(name=p.get("name", "inv_compress_frc_vortex"), geom=Geometry("sphere", r=R_ch), P_fus=P_fus,
               blanket="flibe", magnet="none", B0=0.0, fuel="DT",
               P_drv_el=(E_liner / eta_drv * (1 - f_rec) + E_form) * rep,
               P_drv_heat=(E_liner * (1 - f_rec) + W0) * rep, C_driver=C_drv)
    info.update(C_driver=C_drv)
    return d, info


VORTEX_PARAMS = {
    "r_w0": Param(0.2, 1.5, log=True, doc="initial liner (vortex) radius, m"),
    "x_s": Param(0.5, 0.85, doc="separatrix / liner radius"),
    "B_w0": Param(0.2, 3.0, log=True, doc="initial wall field, T"),
    "T0_keV": Param(0.5, 4.0, log=True, doc="initial Te + Ti after merging, keV (C-2W > 1.5)"),
    "elong": Param(2.0, 8.0, doc="FRC elongation l_s / 2 r_s"),
    "C": Param(2.0, 30.0, log=True, doc="radial liner compression ratio"),
    "v_liner": Param(100.0, 3000.0, log=True, doc="liner implosion speed, m/s"),
    "f_rec": Param(0.0, 0.9, doc="share of the liner energy recovered on rebound"),
    "rep": Param(0.05, 2.0, log=True, doc="shots per second"),
    "R_ch_over_r0": Param(2.0, 10.0, log=True, doc="chamber radius over the liner size max(r_w0, L/2)"),
}

_DOC_A = """Parents: FRC (C-2W / FRX-L targets, Slough confinement fit) + MagLIF (LTD-driven Z-pinch liner, recyclable transmission line, liquid-wall chamber)
Mechanism: An FRC is formed by a theta pinch, translated into a thin metal liner, and the liner is imploded as a Z-pinch by an LTD so the trapped flux compresses the FRC self-similarly (B ~ C^2, T ~ C^1.6) to burn conditions; alphas self-heat the target over the liner dwell.
Why it could beat its parents: The FRC is a closed-flux, high-beta, pre-heated, pre-magnetised target, so the liner need not supply laser preheat (MagLIF) and the field energy is put only where the plasma is, not over a whole coil bore (the killed pulsed coil-compression FRC).
Least certain: Whether the FRC stays tilt-stable and keeps its particles (Slough tau_N extrapolated to n ~1e23-1e24) through a radial compression of 10-30; plus the liner coupling (30 %) and formation efficiency.

""" + __doc__

_DOC_B = """Parents: MTF (liquid liner, piston drive, rebound recovery) + C-2W FRC (collision-merging formation, keV target)
Mechanism: Two FRCs are collision-merged into a keV target (stage 1, kinetic merging heating, as on C-2W), translated into the axis of a rotating liquid-lithium vortex, and the pistons collapse the vortex over a millisecond (stage 2), compressing the FRC self-similarly until it burns with alpha self-heating.
Why it could beat its parents: MTF's spheromak target loses its energy in microseconds at keV; a large, high-beta merged FRC has tau_N of milliseconds at r_s ~0.3-1 m, so the slow, cheap, recyclable liquid liner and rebound recovery can work without consumables.
Least certain: FRC particle lifetime and tilt stability through a millisecond compression (Slough fit extrapolated, s*/E criterion uncited), and the liquid surface staying coherent to a few cm.

""" + __doc__

FAMILIES = [
    Family("inv_compress_frc_zpinch", "FRC compressed by an LTD-driven Z-pinch metal liner (invented)",
           zpinch_model, ZPINCH_PARAMS, {"fuel": "DT", "Zeff": 1.3, "L_liner_over_l": 1.5, "v_trans": 2e5},
           _DOC_A),
    Family("inv_compress_frc_vortex", "Merged FRC compressed by a slow liquid-lithium vortex liner (invented)",
           vortex_model, VORTEX_PARAMS, {"fuel": "DT", "Zeff": 1.3, "L_liner_over_l": 1.5, "v_trans": 2e5,
                                         "R_ch_over_r0": 3.0}, _DOC_B),
]
