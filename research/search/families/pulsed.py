"""Pulsed families: laser inertial fusion, MagLIF on a pulsed-power driver, and magnetised target
fusion with a mechanically compressed liquid liner.

All three are rep-rated: the Design carries cycle-averaged powers (P_fus = yield x rep rate,
t_flat None), the driver's wall-plug power net of any recovered energy (P_drv_el), the driver
energy that ends up in the chamber coolant (P_drv_heat), and the driver's capital (C_driver).
The chamber is a sphere of radius R_ch with a FLiBe blanket (D-T).

What is measured and what is not:
  laser_icf  target gain is measured only up to 4.13 at 2.08 MJ (NIF, April 2025). Gain is an
             input; the published gain curve (Lindl; LIFE ~60 at 2.2 MJ) is a hard ceiling on it,
             and any gain above 4.2 or laser energy outside 1.8-2.2 MJ is flagged (speculative).
             Direct drive has never ignited: always S.
  maglif     yield is measured to ~2e12 D-D neutrons at 19 MA (Gomez 2014), ~0.3 kJ D-T
             equivalent. Above that the yield follows Sandia's simulated design curve (Slutz 2010,
             Slutz & Vesey 2012) and every point above 21 MA is flagged.
  mtf        no measured scaling at reactor conditions: the whole model is S.

Consumables (targets, recyclable transmission lines, liners) have no account in the ledger. Their
annual cost is capitalised into C_driver at the ledger's own capital charge (crf, contingency,
owner's cost, interest during construction), so the COE is exact and the overnight cost is
inflated by the same amount; info reports C_shot and C_consumables separately.
"""
from __future__ import annotations

import math

from .. import physics as ph
from ..ledger import Design, Geometry, CostAssumptions
from ..scaling import scaling
from ..sources import SOURCES
from .base import Family, Param

SOURCES.setdefault("NIF2025", "LLNL, Achieving fusion ignition (lasers.llnl.gov/science/pursuit-of-ignition) "
                   "and LLNL annual report 2025: shot of 7 April 2025, 8.6 MJ from 2.08 MJ on target, "
                   "target gain 4.13. NIF draws ~300 MJ from the grid per shot.")
SOURCES.setdefault("SLUTZ2012", "S.A. Slutz and R.A. Vesey, High-gain magnetized inertial fusion, PRL 108 (2012) "
                   "025003: simulated yields above 1 GJ at ~60 MA with a cryogenic fuel layer.")
SOURCES.setdefault("STYGAR2015", "W.A. Stygar et al., Conceptual designs of two petawatt-class pulsed-power "
                   "accelerators for high-energy-density-physics experiments, PRSTAB 18 (2015) 110401: "
                   "Z 300 (47 MJ stored, 48 MA) and Z 800 (130 MJ, 65 MA), LTD based.")
SOURCES.setdefault("ZIFE", "C.L. Olson et al., Development path for Z-pinch IFE, Fusion Sci. Technol. 47 (2005) "
                   "633: recyclable transmission lines, ~0.1 Hz rep rate, thick liquid wall chamber.")
SOURCES.setdefault("HYLIFE", "R.W. Moir et al., HYLIFE-II: a molten-salt inertial fusion energy power plant "
                   "design - final report, Fusion Technol. 25 (1994) 5: 350 MJ at 6 Hz, FLiBe jet pocket.")

CA = CostAssumptions()
_IDC = ((1 + CA.interest) ** CA.construction_years - 1) / (CA.interest * CA.construction_years) - 1
_CAP_PER_ANNUAL = 1.0 / (CA.crf * (1 + CA.f_contingency) * (1 + CA.f_owner) * (1 + _IDC))
_SEC_PER_YR = 8760 * 3600 * CA.capacity_factor

# ---------------------------------------------------------------- shared chamber limits
S_WALL = scaling("neutron_wall_load", "First-wall neutron load <= 4 MW/m^2 (blanket lifetime; ARC ~2.5)",
                 "ARC1,LAB", {}, "E", 1.3)
S_WALL_LIQ = scaling("pulsed_liquid_wall_load", "Neutron load on a thick FLiBe jet pocket <= 20 MW/m^2: the "
                     "jets (~0.5 m FLiBe) cut the load on the structural wall behind them ~10x (HYLIFE-II)",
                     "HYLIFE,LAB", {}, "E", 2.0)
S_FLUENCE = scaling("pulsed_fluence_per_shot", "Yield per shot over chamber area: dry wall with gas fill "
                    "<= 0.4 MJ/m^2 (LIFE 132 MJ in a 6 m chamber: 0.29); thick liquid jets <= 3 MJ/m^2 "
                    "(HYLIFE-II 350 MJ, ~3 MJ/m^2)", "ICFGAIN,HYLIFE", {}, "E", 1.5)
S_CLEAR = scaling("pulsed_chamber_clearing", "Chamber clearing and target injection between shots: dry wall "
                  "with Xe fill <= 16 Hz (LIFE), liquid jet pocket <= 6 Hz (HYLIFE-II)",
                  "ICFGAIN,HYLIFE", {"Y_MJ": (0.0, 400.0)}, "E", 1.3,
                  "designed for 132 MJ (LIFE) and 350 MJ (HYLIFE-II) shots; larger yields are refused (hard limit chamber_yield)")

# ---------------------------------------------------------------- laser ICF
S_ICF_MEAS = scaling("icf_target_gain_measured", "Target gain measured on NIF: 1.5 (Dec 2022) to 4.13 "
                     "(Apr 2025) at 2.05-2.08 MJ, indirect drive", "NIF,NIF2025",
                     {"G": (0.0, 4.2), "E_MJ": (1.8, 2.2)}, "M", 1.1,
                     "gain is an input; above 4.2 or away from ~2 MJ nothing is measured")
S_ICF_CURVE = scaling("icf_gain_curve", "Indirect-drive design gain curve, 60 (E/2.2 MJ)^1.5 below 2.2 MJ "
                      "and 60 (E/2.2)^0.4 above (Lindl ch. 3; LIFE ~60 at 2.2 MJ): a ceiling on the gain",
                      "ICFGAIN", {"E_MJ": (0.5, 5.0)}, "E", 1.5)
S_DIRECT = scaling("icf_direct_drive", "Direct drive at 2x the indirect gain curve (higher hydrodynamic "
                   "coupling): direct drive has never ignited", "ICFGAIN,LAB", {}, "S", 2.0)
S_ETA_FLASH = scaling("laser_eta_flashlamp", "Flashlamp-pumped Nd:glass wall plug to target 0.7 % "
                      "(NIF: 2.05 MJ from ~300 MJ)", "LASER,NIF2025", {}, "M", 1.2)
S_ETA_DPSSL = scaling("laser_eta_dpssl", "Diode-pumped solid-state laser wall plug 15 % at the third "
                      "harmonic (LIFE design 10-18 %; no MJ-class DPSSL exists)", "LASER",
                      {"eta": (0.10, 0.18)}, "E", 1.3)
S_REP_FLASH = scaling("laser_rep_flashlamp", "Flashlamp laser rep rate <= 1e-4 Hz (NIF fires a few shots a day; "
                      "glass slabs need hours to cool)", "NIF,LASER", {}, "M", 1.5)
S_REP_DPSSL = scaling("laser_rep_dpssl", "DPSSL beamline rep rate <= 16 Hz (LIFE design; HAPLS-class "
                      "lasers run at 10 Hz at the joule-to-kJ scale)", "LASER,ICFGAIN", {}, "E", 1.3)
S_TARGET = scaling("icf_target_cost", "Mass-produced hohlraum targets at >= $0.3 a shot (LIFE goal; NIF "
                   "targets are hand-made and cost orders of magnitude more)", "ICFGAIN,LAB",
                   {"C_target": (0.3, 1e6)}, "E", 3.0)
S_LASER_COST = scaling("laser_capital", "Laser capital per MJ on target: DPSSL 600 M$/MJ (lab estimate from "
                       "LIFE-era diode pricing), flashlamp 1900 M$/MJ (NIF ~3.5 B$ for 1.8 MJ)",
                       "NIF,LASER,LAB", {}, "E", 1.8)


def _chamber(ctx, Y_MJ, rep, P_n, R_ch, wall, info):
    """Shared chamber checks for single-shot yields Y_MJ at rep Hz in a sphere of radius R_ch."""
    A = 4 * math.pi * R_ch ** 2
    fl = Y_MJ / A
    wl = P_n / A
    # no published chamber takes more than HYLIFE-II's 350 MJ shots (LIFE 132 MJ): above 400 MJ is a hard
    # limit, not just a flag, so a speculative row cannot win by an unbuilt GJ-class chamber
    ctx.margin("chamber_yield", Y_MJ / 400.0)
    if wall == "dry":
        ctx.margin("chamber_fluence", fl / ctx.use(S_FLUENCE, 0.4))
        ctx.margin("neutron_wall_load", wl / ctx.use(S_WALL, 4.0))
        ctx.margin("chamber_clearing", rep / ctx.use(S_CLEAR, 16.0, Y_MJ=Y_MJ))
    elif wall == "liquid":
        ctx.margin("chamber_fluence", fl / ctx.use(S_FLUENCE, 3.0))
        ctx.margin("neutron_wall_load", wl / ctx.use(S_WALL_LIQ, 20.0))
        ctx.margin("chamber_clearing", rep / ctx.use(S_CLEAR, 6.0, Y_MJ=Y_MJ))
    else:
        raise ValueError(f"geometry: unknown wall {wall!r}")
    info.update(fluence_MJ_m2=fl, wall_load=wl)


def _consumables(C_shot, rep):
    """Annual consumable cost (M$/yr) and its capital equivalent (M$)."""
    annual = C_shot * rep * _SEC_PER_YR / 1e6
    return annual, annual * _CAP_PER_ANNUAL


def gain_curve(E):
    return 60.0 * (E / 2.2) ** (1.5 if E < 2.2 else 0.4)


def laser_model(p, ctx):
    E, G, rep = p["E_MJ"], p["G"], p["rep"]
    drive, laser, wall = p.get("drive", "indirect"), p.get("laser", "dpssl"), p.get("wall", "dry")
    R_ch = p.get("R_ch", 6.0)
    if min(E, G, rep, R_ch) <= 0:
        raise ValueError("geometry: non-positive laser energy, gain, rep rate or chamber")
    ctx.use(S_ICF_MEAS, 1.0, G=G, E_MJ=E)
    G_max = ctx.use(S_ICF_CURVE, gain_curve(E), E_MJ=E)
    if drive == "direct":
        G_max *= ctx.use(S_DIRECT, 2.0)
    ctx.margin("target_gain", G / G_max)
    if laser == "flashlamp":
        eta = ctx.use(S_ETA_FLASH, 0.007)
        ctx.margin("laser_rep_rate", rep / ctx.use(S_REP_FLASH, 1e-4))
        c_MJ = 1900.0
    elif laser == "dpssl":
        eta = p.get("eta_laser", 0.15)
        eta = ctx.use(S_ETA_DPSSL, eta, eta=eta)
        ctx.margin("laser_rep_rate", rep / ctx.use(S_REP_DPSSL, 16.0))
        c_MJ = 600.0
    else:
        raise ValueError(f"geometry: unknown laser {laser!r}")
    Y = G * E                                           # MJ per shot
    P_fus = Y * rep
    P_n = ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"] * P_fus
    info = dict(Y_MJ=Y, G=G, G_max=G_max, E_MJ=E, eta_laser=eta, E_wallplug_MJ=E / eta, rep=rep,
                Q_sci=G, Q_driver_wallplug=G * eta)
    _chamber(ctx, Y, rep, P_n, R_ch, wall, info)
    C_target = p.get("C_target", 1.0)
    ctx.use(S_TARGET, 1.0, C_target=C_target)
    annual, C_cons = _consumables(C_target, rep)
    C_laser = ctx.use(S_LASER_COST, c_MJ * E)
    d = Design(name=p.get("name", "laser_icf"), geom=Geometry("sphere", r=R_ch), P_fus=P_fus,
               blanket="flibe", magnet="none", B0=0.0, fuel="DT",
               P_drv_el=E * rep / eta, P_drv_heat=E * rep, C_driver=C_laser + C_cons)
    info.update(C_shot=C_target, C_consumables_yr=annual, C_consumables_cap=C_cons, C_laser=C_laser)
    return d, info


LASER_PARAMS = {
    "E_MJ": Param(0.5, 5.0, log=True, doc="laser energy on target per shot, MJ"),
    "G": Param(0.5, 150.0, log=True, doc="target gain (yield / laser energy); measured <= 4.13"),
    "rep": Param(1e-5, 20.0, log=True, doc="shots per second"),
    "drive": Param(choices=("indirect", "direct")),
    "laser": Param(choices=("dpssl", "flashlamp")),
    "wall": Param(choices=("dry", "liquid")),
    "R_ch": Param(3.0, 12.0, log=True, doc="chamber (first wall) radius, m"),
    "C_target": Param(0.3, 1e4, log=True, doc="target cost per shot, $"),
}

# ---------------------------------------------------------------- MagLIF
S_MAGLIF_MEAS = scaling("maglif_yield_measured", "MagLIF yield on Z: 2e12 D-D neutrons at 19 MA (Gomez 2014), "
                        "converted to D-T at the measured ~2.5 keV with Bosch-Hale", "MAGLIF",
                        {"I_MA": (16.0, 21.0)}, "M", 2.0,
                        "above ~21 MA nothing is measured: the design curve takes over and the point is flagged")
S_MAGLIF_CURVE = scaling("maglif_design_yield", "MagLIF simulated yield curve: >100 kJ at ~27 MA (Slutz 2010), "
                         ">1 GJ at ~60 MA with a cryogenic layer (Slutz & Vesey 2012); log-interpolated, "
                         "I^3 above 60 MA", "MAGLIF,SLUTZ2012", {"I_MA": (16.0, 70.0)}, "E", 3.0,
                         "Z experiments have so far fallen short of pre-shot simulations")
S_BANK_MARX = scaling("maglif_bank_marx", "Marx-bank stored energy 20 MJ (I/19 MA)^2 (Z: ~20 MJ stored "
                      "for 19 MA into a MagLIF load)", "MAGLIF,PULSEDPOWER", {"I_MA": (14.0, 27.0)}, "M", 1.3)
S_BANK_LTD = scaling("maglif_bank_ltd", "LTD stored energy 0.025 I^2 MJ (Z 300 47 MJ/48 MA, Z 800 "
                     "130 MJ/65 MA; designs, LTD bricks tested at small scale)", "STYGAR2015",
                     {"I_MA": (20.0, 70.0)}, "E", 1.3)
S_LOAD_FRAC = scaling("maglif_load_fraction", "Share of stored energy reaching the load and the chamber: "
                      "0.15 (Z) / 0.3 (LTD designs)", "PULSEDPOWER", {}, "E", 1.4)
S_REP_MARX = scaling("maglif_rep_marx", "Marx/water-line driver rep rate <= 2e-5 Hz (Z fires ~1-2 shots a day)",
                     "MAGLIF,PULSEDPOWER", {}, "M", 1.5)
S_REP_LTD = scaling("maglif_rep_ltd", "LTD rep rate <= 0.1 Hz with a recyclable transmission line "
                    "changed every shot (Z-IFE design)", "ZIFE,PULSEDPOWER", {}, "E", 2.0)
S_RECOVER = scaling("maglif_energy_recovery", "Recovery of unspent bank energy after the shot: never "
                    "demonstrated on a pulsed-power driver", "LAB", {}, "S", 2.0)
S_RTL_COST = scaling("maglif_shot_cost", "Recyclable transmission line + liner + fuel per shot >= $30 "
                     "(Z-IFE recycled-steel RTL goal; lab floor)", "ZIFE,LAB", {"C_shot": (30.0, 1e7)}, "E", 3.0)

_MAGLIF_PTS = [(19.0, None), (27.0, 0.1), (60.0, 1000.0)]   # (MA, MJ D-T); 19 MA filled from the measurement


def dd_to_dt(ctx, N_DD, Ti):
    """D-T yield (MJ) of the same implosion with 50:50 D-T fuel instead of D2."""
    ph.check_rates(ctx, "DDcat", Ti)
    ratio = float(ph.sigv_bh("DT", Ti)) / (2 * float(ph.sigv_bh("DDn", Ti)))
    return N_DD * ratio * ph.Q_MEV["DT"] * ph.MEV / 1e6, ratio


def maglif_yield(I, Y19):
    pts = [(19.0, Y19)] + _MAGLIF_PTS[1:]
    if I <= pts[0][0]:
        return Y19 * (I / 19.0) ** 4             # weak extrapolation below the anchor
    for (I0, Y0), (I1, Y1) in zip(pts, pts[1:]):
        if I <= I1:
            return Y0 * (Y1 / Y0) ** (math.log(I / I0) / math.log(I1 / I0))
    return pts[-1][1] * (I / pts[-1][0]) ** 3


def maglif_model(p, ctx):
    I, rep = p["I_MA"], p["rep"]
    driver, wall = p.get("driver", "ltd"), p.get("wall", "liquid")
    R_ch = p.get("R_ch", 5.0)
    Ti = p.get("Ti_keV", 2.5)
    if min(I, rep, R_ch) <= 0:
        raise ValueError("geometry: non-positive current, rep rate or chamber")
    N_DD19 = ctx.use(S_MAGLIF_MEAS, 2e12, I_MA=I)
    Y19, ratio = dd_to_dt(ctx, N_DD19, Ti)
    Y = maglif_yield(I, Y19)
    if I > 21.0:
        Y = ctx.use(S_MAGLIF_CURVE, Y, I_MA=I)
    N_DD = Y * 1e6 / (ratio * ph.Q_MEV["DT"] * ph.MEV)           # same implosion with D2 fuel
    if driver == "marx":
        E_bank = ctx.use(S_BANK_MARX, 20.0 * (I / 19.0) ** 2, I_MA=I)
        f_load = ctx.use(S_LOAD_FRAC, 0.15)
        ctx.margin("driver_rep_rate", rep / ctx.use(S_REP_MARX, 2e-5))
        c_MJ = 15.0
    elif driver == "ltd":
        E_bank = ctx.use(S_BANK_LTD, 0.025 * I ** 2, I_MA=I)
        f_load = ctx.use(S_LOAD_FRAC, 0.3)
        ctx.margin("driver_rep_rate", rep / ctx.use(S_REP_LTD, 0.1))
        c_MJ = 10.0
    else:
        raise ValueError(f"geometry: unknown driver {driver!r}")
    f_rec = p.get("f_rec", 0.0)
    if f_rec > 0:
        f_rec = ctx.use(S_RECOVER, f_rec)
    if not 0 <= f_rec < 1:
        raise ValueError("geometry: recovered share must be in [0, 1)")
    P_fus = Y * rep
    P_n = ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"] * P_fus
    info = dict(Y_MJ=Y, N_DD=N_DD, DT_over_DD=ratio, I_MA=I, E_bank_MJ=E_bank, f_load=f_load, rep=rep,
                Q_sci=Y / E_bank, Q_load=Y / (f_load * E_bank))
    _chamber(ctx, Y, rep, P_n, R_ch, wall, info)
    C_shot = p.get("C_shot", 100.0)
    ctx.use(S_RTL_COST, 1.0, C_shot=C_shot)
    annual, C_cons = _consumables(C_shot, rep)
    C_bank = c_MJ * E_bank          # M$/MJ stored: Z refurbishment ~ 60 M$ for 20 MJ, LTD designs lower (lab)
    d = Design(name=p.get("name", "maglif"), geom=Geometry("sphere", r=R_ch), P_fus=P_fus,
               blanket="flibe", magnet="none", B0=0.0, fuel="DT",
               P_drv_el=E_bank * rep / 0.9 * (1 - f_rec), P_drv_heat=f_load * E_bank * rep,
               C_driver=C_bank + C_cons)
    info.update(C_shot=C_shot, C_consumables_yr=annual, C_consumables_cap=C_cons, C_bank=C_bank)
    return d, info


MAGLIF_PARAMS = {
    "I_MA": Param(16.0, 70.0, log=True, doc="peak load current, MA"),
    "rep": Param(1e-5, 1.0, log=True, doc="shots per second"),
    "driver": Param(choices=("ltd", "marx")),
    "f_rec": Param(0.0, 0.5, doc="share of the bank's energy recovered after the shot"),
    "wall": Param(choices=("liquid", "dry")),
    "R_ch": Param(2.0, 10.0, log=True, doc="chamber radius, m"),
    "C_shot": Param(30.0, 1e4, log=True, doc="transmission line + liner + fuel per shot, $"),
}

# ---------------------------------------------------------------- MTF
S_MTF_TARGET = scaling("mtf_target", "Magnetised target (spheromak/CT) formed at n0, T0 and kept for tau_target "
                       "against losses: no target has been kept for ms at keV", "MTF", {}, "S", 3.0)
S_MTF_COMPRESS = scaling("mtf_adiabatic_compression", "Spherical adiabatic compression of the target by the liner: "
                         "n ~ CR^3, T ~ CR^2, energy decaying as exp(-t_c/tau) on the way", "MTF", {}, "S", 3.0)
S_MTF_COUPLE = scaling("mtf_liner_coupling", "30 % of the liner's kinetic energy goes into the target "
                       "(the rest heats the liquid metal)", "MTF,LAB", {}, "S", 2.0)
S_MTF_DRIVE = scaling("mtf_piston_drive", "Pistons/pneumatic drive wall plug to liner kinetic energy 50 %, "
                      "recovery of the liner's rebound energy at f_rec", "MTF,LAB", {}, "S", 1.5)
S_MTF_DWELL = scaling("mtf_dwell", "Burn dwell 0.1 r_f/v: a liner turned round by the target's own pressure "
                      "spends 3-12 % of r_f/v near peak compression (skeptic D's trajectory integral, lithium "
                      "to lead liners)", "LAB", {}, "S", 3.0)
S_MTF_REP = scaling("mtf_rep_rate", "Liquid liner re-forms and a new target is injected at <= 1 Hz "
                    "(General Fusion public design)", "MTF", {}, "S", 2.0)
S_MTF_COST = scaling("mtf_driver_cost", "Compression system (pistons, valves, pumps) 40 M$ per MJ of liner "
                     "energy plus 50 M$ for the target injector (lab guess)", "LAB", {}, "S", 3.0)


def mtf_model(p, ctx):
    r0, n0, T0, CR = p["r0"], p["n0"], p["T0_keV"], p["CR"]
    v, tau, rep = p["v_liner"], p["tau_target"], p["rep"]
    if min(r0, n0, T0, v, tau, rep) <= 0 or CR <= 1:
        raise ValueError("geometry: non-positive target or CR <= 1")
    ctx.use(S_MTF_TARGET, 1.0)
    rf = r0 / CR
    t_c = (r0 - rf) / v
    f_surv = math.exp(-t_c / tau)
    ctx.margin("target_lifetime", t_c / tau)
    n = n0 * CR ** 3
    T = ctx.use(S_MTF_COMPRESS, T0 * CR ** 2 * f_surv)
    ph.check_rates(ctx, "DT", T)
    Vf = 4 / 3 * math.pi * rf ** 3
    V0 = 4 / 3 * math.pi * r0 ** 3
    t_dwell = ctx.use(S_MTF_DWELL, 0.1) * rf / v
    sv = float(ph.sigv_bh("DT", min(T, 100.0)))
    Y = n ** 2 / 4 * sv * ph.Q_MEV["DT"] * ph.MEV * Vf * t_dwell / 1e6       # MJ
    beta0 = p.get("beta0", 0.1)
    W0 = 3 * n0 * T0 * ph.KEV * V0 / 1e6                                      # MJ, ions + electrons
    E_form = W0 * (1 + 1 / beta0) / 0.3                                       # target formation, wall plug
    Wf = 3 * n * T * ph.KEV * Vf / 1e6
    eta_c = ctx.use(S_MTF_COUPLE, 0.3)
    # The liner also does work on the target's frozen-in field: with the flux conserved B ~ CR^2, so the
    # field energy B^2 V/2mu0 grows ~CR (skeptic review: it was left out). W_B0 = W0 / (1.5 beta0).
    W_B0 = W0 / (1.5 * beta0)
    E_liner = max(Wf - W0 * f_surv + W_B0 * (CR - 1), 0.0) / eta_c
    E_liner = max(E_liner, 1e-6)
    f_rec = p.get("f_rec", 0.0)
    eta_drv = ctx.use(S_MTF_DRIVE, 0.5)
    if not 0 <= f_rec <= eta_c + 1e-12:
        raise ValueError("geometry: recovered share must be in [0, coupled share]")
    ctx.margin("rep_rate", rep / ctx.use(S_MTF_REP, 1.0))
    R_ch = p.get("R_ch_over_r0", 3.0) * r0
    P_fus = Y * rep
    P_n = ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"] * P_fus
    info = dict(Y_MJ=Y, n_f=n, T_f=T, r_f=rf, t_c=t_c, t_dwell=t_dwell, E_liner_MJ=E_liner, E_form_MJ=E_form,
                W_target_MJ=Wf, W_field_MJ=W_B0 * CR, Q_sci=Y / (E_liner + E_form), rep=rep,
                P_plasma_in=(E_liner + E_form) * rep)   # gross: recovery on rebound is plant-side
    _chamber(ctx, Y, rep, P_n, R_ch, "liquid", info)
    C_drv = ctx.use(S_MTF_COST, 40.0 * E_liner + 50.0)
    d = Design(name=p.get("name", "mtf"), geom=Geometry("sphere", r=R_ch), P_fus=P_fus,
               blanket="flibe", magnet="none", B0=0.0, fuel="DT",
               P_drv_el=(E_liner / eta_drv * (1 - f_rec) + E_form) * rep,
               P_drv_heat=E_liner * (1 - f_rec) * rep, C_driver=C_drv)
    info.update(C_driver=C_drv)
    return d, info


MTF_PARAMS = {
    "r0": Param(0.1, 1.0, log=True, doc="initial target radius, m"),
    "n0": Param(1e19, 1e21, log=True, doc="initial target density, m^-3"),
    "T0_keV": Param(0.05, 0.5, log=True, doc="initial target temperature, keV"),
    "CR": Param(3.0, 20.0, log=True, doc="radial compression ratio"),
    "v_liner": Param(100.0, 3000.0, log=True, doc="liner implosion speed, m/s"),
    "tau_target": Param(1e-4, 1e-2, log=True, doc="target energy lifetime, s"),
    "f_rec": Param(0.0, 0.3, doc="share of the liner energy recovered as work on rebound; at most the 30 % "
                                 "that coupled to the target, the rest is heat in the liquid metal"),
    "rep": Param(0.05, 2.0, log=True, doc="shots per second"),
}

FAMILIES = [
    Family("laser_icf", "Laser inertial fusion (indirect / direct drive)", laser_model, LASER_PARAMS,
           {"fuel": "DT"}, __doc__),
    Family("maglif", "MagLIF on a pulsed-power driver", maglif_model, MAGLIF_PARAMS,
           {"fuel": "DT", "Ti_keV": 2.5}, __doc__),
    Family("mtf", "Magnetised target fusion, liquid liner (speculative throughout)", mtf_model, MTF_PARAMS,
           {"fuel": "DT"}, __doc__),
]

VALIDATION = [
    dict(name="NIF N221204 (Dec 2022)", family="laser_icf", src="NIF",
         params=dict(E_MJ=2.05, G=3.15 / 2.05, rep=3e-5, drive="indirect", laser="flashlamp", wall="dry",
                     R_ch=5.0, C_target=1e5),
         published={"Y_MJ": (3.15, 0.02), "E_wallplug_MJ": (300.0, 0.3)},
         note="gain is an input, so the yield is bookkeeping; the wall-plug energy checks the 0.7 % laser efficiency"),
    dict(name="NIF 7 April 2025", family="laser_icf", src="NIF2025",
         params=dict(E_MJ=2.08, G=4.13, rep=3e-5, drive="indirect", laser="flashlamp", wall="dry",
                     R_ch=5.0, C_target=1e5),
         published={"Y_MJ": (8.6, 0.02), "E_wallplug_MJ": (300.0, 0.3)},
         note="bookkeeping for the yield; the gain-curve ceiling must not cut this measured shot"),
    dict(name="MagLIF on Z, Gomez 2014", family="maglif", src="MAGLIF",
         params=dict(I_MA=19.0, rep=1e-5, driver="marx", f_rec=0.0, wall="dry", R_ch=2.0, C_shot=1e5,
                     Ti_keV=2.5),
         published={"N_DD": (2e12, 0.05)},
         note="calibration: this shot is the anchor of the measured yield; checks the bookkeeping, not a prediction"),
]
