"""Field-reversed configurations (FRC): a compact, high-beta, simply connected plasma with no toroidal
field and no central column, held by an external solenoid field B_e.

Two families:
  frc_steady  beam-driven steady FRC (C-2U/C-2W style). NBI sustains the flux and heats the plasma;
              the energy confinement time is anchored on C-2W (W/P ~ 1 ms) and scaled with the C-2U
              electron-channel regression tau_E,e ~ Te^1.8 Be^-1.3 Rs^1.0. Inside the measured range
              (Te 0.1-1 keV, r_s 0.3-0.5 m, B_e 0.05-0.15 T) the scaling is trusted "E"; everywhere a
              reactor needs to be it is an extrapolation and the point is flagged.
  frc_pulsed  merged and magnetically compressed pulsed FRC (Helion style): form at (n1, T1), compress by
              the field ratio CR with the Spencer-Tuszewski-Linford adiabatic ratios, burn while the
              particle inventory decays with the Slough tau_N fit, then recover the coil field energy
              inductively. A closed-form 0-D port of the r2 frc-pulsed shot model (no ODE).

Shared: <beta> = 1 - x_s^2/2 (Tuszewski), pressure balance against B_e, coil cost by kA.m (mirror's
helpers), first-wall neutron load and He3 supply as in the tokamak family.

What is not in the model: fast-ion pressure (C-2W fast-ion pressure is >= the thermal one; here all the
pressure is thermal, which flatters the fusion power at fixed B), alpha self-heating in the pulsed FRC,
the end-loss / divertor physics of the steady FRC beyond tau_E.
"""
from __future__ import annotations

import math

from .. import physics as ph
from ..ledger import Design, Geometry
from ..scaling import scaling
from ..sources import SOURCES
from .base import Family, Param
from .mirror import _coil_kAm, _coil_limit, _radiation, _finish

MU0 = 4e-7 * math.pi

SOURCES.setdefault("TRASK2016", "E. Trask et al., C-2U overview, US-Japan Compact Torus Workshop 2016, talk 1.4 "
                   "(physics.uci.edu/US-JAPAN-CT2016): C-2 -> C-2U beam power 4.8 -> 10.8 MW, tau_E 0.65 -> 1.15 ms, "
                   "<Te> 90 -> 116 eV; regression tau_E,e ~ Te^(1.8+-0.12) Be^(-1.3+-0.3) Rs^(1.0+-0.15), R^2 0.68")
SOURCES.setdefault("GOTA2024", "H. Gota et al., C-2W overview (2024, sun.ps.uci.edu/zlin/bib/gota24.pdf): total "
                   "plasma energy ~13 kJ, excluded-flux radius ~0.45-0.5 m sustained ~40 ms, Te > 0.75 keV "
                   "inside the separatrix, NBI ~13 MW at 15 keV, confinement field ~0.1-0.13 T, wall radius ~0.8 m")
SOURCES.setdefault("MA2025", "Ma et al., tilt stability of magnetically compressed FRCs, arXiv:2506.20443 (2025): "
                   "compression ratio limit 1.6/3.0/3.6 at ramp rates 0.03/0.12/0.24 B_w0/us, ~5.3 with rotation")
SOURCES.setdefault("HELION", "Helion Energy public statements on inductive energy recovery (>95 %) and "
                   "rep-rated pulsed FRC compression (company claims, not peer reviewed)")

MW = 1e-6
KEV = ph.KEV

# ====================================================================== shared FRC physics
S_BETA = scaling("frc_beta_xs", "FRC average beta from radial pressure balance: <beta> = 1 - x_s^2/2",
                 "TUSZEWSKI", {"x_s": (0.3, 0.9)}, "M", 1.1,
                 "exact for an elongated FRC (Tuszewski 1988), checked across theta-pinch FRCs")


def _beta(ctx, x_s):
    return ctx.use(S_BETA, 1 - x_s ** 2 / 2, x_s=x_s)


def _ion_ratio(fuel, Zeff, Ti):
    """n_i/n_e for this fuel mix (fuel_power at unit density)."""
    r = ph.fuel_power(fuel, 1.0, Ti, Zeff=Zeff)
    return float(r["n_i"]), float(r["Zeff"])


# ====================================================================== steady beam-driven FRC
S_TAU_C2 = scaling("frc_c2_tau_E", "Steady beam-driven FRC energy confinement: tau_E = 1.0 ms (Te/0.75 keV)^1.8 "
                   "(r_s/0.45 m)^1.0 (B_e/0.12 T)^-1.3, anchored on the C-2W global W/P_NBI (13 kJ / 13 MW) "
                   "with the C-2U electron-channel exponents", "TRASK2016,GOTA2024",
                   {"Te_keV": (0.09, 1.0), "r_s": (0.3, 0.5), "B_e": (0.05, 0.15)}, "E", 3.0,
                   "the regression is for the electron channel of C-2/C-2U (R^2 0.68); applied to the global "
                   "tau_E. C-2U -> C-2W raised Te 6x while W/P stayed ~1 ms, i.e. the Te^1.8 law over-predicts "
                   "across that step. The anchor is my estimate from two published totals")
S_SUSTAIN = scaling("frc_nbi_sustain_floor", "Steady FRC needs neutral-beam current drive to hold the flux: "
                    "absorbed NBI >= 10 % of the transport loss even when alpha heating covers the rest",
                    "LAB", {}, "S", 3.0, "assumption: a burning FRC sustained by alphas alone is not demonstrated")
S_FRC_ALPHA = scaling("frc_alpha_confinement", "Share of charged fusion power that heats an FRC: "
                      "min(1, r_s/(2 rho_alpha(B_e)))", "LAB", {}, "E", 1.5,
                      "large-orbit fusion products in a field-null configuration; a 0-D geometric estimate")
S_FRC_S = scaling("frc_s_over_e", "Gross stability of a beam-supported FRC: s*/E <= 5 (kinetic parameter "
                  "s* = 0.3 r_s/rho_i over elongation)", "TUSZEWSKI,TRASK2016", {}, "E", 2.0,
                  "theta-pinch FRCs were tilt-stable for s*/E <~ 3-5 (Tuszewski review); C-2U/C-2W extend this "
                  "with fast ions, so 5 is a demonstrated bound, not a hard physics limit")


def model_frc_steady(p, ctx):
    fuel = p.get("fuel", "DT")
    spin = p.get("spin", False)
    r_s, elong, x_s, B_e, Te = p["r_s"], p["elong"], p["x_s"], p["B_e"], p["Te"]
    Ti = Te * p["ti_te"]
    Zeff = p["Zeff"]
    magnet = p["magnet"]
    r_w = r_s / x_s
    l_s = 2 * elong * r_s
    V = math.pi * r_s ** 2 * l_s
    beta = _beta(ctx, x_s)
    ni_ne, Zeff = _ion_ratio(fuel, Zeff, Ti)
    # pressure balance: n_e (Te + ni/ne Ti) keV = <beta> B_e^2 / 2 mu0
    p_th = beta * B_e ** 2 / (2 * MU0)
    n_e = p_th / ((Te + ni_ne * Ti) * KEV)
    fp = ph.fuel_power(fuel, n_e, Ti, Zeff=Zeff, spin=spin)
    ph.check_rates(ctx, fuel, Ti)
    P_fus = float(fp["p_fus"]) * V * MW
    P_n = float(fp["p_n"]) * V * MW
    P_ch = P_fus - P_n
    W = 1.5 * p_th * V                                    # J
    tau = ctx.use(S_TAU_C2, 1.0e-3 * (Te / 0.75) ** 1.8 * (r_s / 0.45) * (B_e / 0.12) ** -1.3,
                  Te_keV=Te, r_s=r_s, B_e=B_e)
    P_loss = W / tau * MW
    P_br, P_syn = _radiation(ctx, n_e, Te, Zeff, B_e, r_s, l_s, V)
    P_rad = (P_br + P_syn) * MW
    E_a = {"DT": 3.5, "DDcat": 3.0, "DHe3": 3.6, "pB11": 2.9}[fuel] * ph.MEV
    rho_a = math.sqrt(2 * 4 * ph.AMU * E_a) / (2 * ph.E_CH * B_e)
    f_abs = ctx.use(S_FRC_ALPHA, min(1.0, r_s / (2 * rho_a)))
    P_abs = f_abs * P_ch
    P_need = P_loss + P_rad - P_abs
    P_floor = 0.0
    if P_need < 0.1 * P_loss:
        P_floor = ctx.use(S_SUSTAIN, 0.1 * P_loss)
    P_nbi = max(P_need, P_floor)
    P_in = P_nbi + P_abs
    ctx.margin("radiation_collapse", P_rad / max(P_in, 1e-12))
    # stability: kinetic parameter s* = 0.3 r_s / rho_i (deuteron-ish ion at Ti)
    A_i = 2.5 if fuel == "DT" else 2.0
    rho_i = math.sqrt(2 * A_i * ph.AMU * Ti * KEV) / (ph.E_CH * B_e)
    s_star = 0.3 * r_s / rho_i
    ctx.margin("frc_tilt_s_over_E", (s_star / elong) / ctx.use(S_FRC_S, 5.0))
    _coil_limit(ctx, magnet, 1.15 * B_e)
    L_dev = 2.0 * l_s                                     # confinement + formation/divertor sections
    r_bore = r_w + 1.0                                    # blanket and shield inside the coil
    geom = Geometry("cylinder", r=r_w, L=L_dev)
    f_n, wall = _finish(p, ctx, fuel, P_fus, P_n, V, geom)
    blanket = "flibe" if fuel in ("DT", "DDcat") else "thin"
    d = Design(name=f"FRC steady {fuel} r_s{r_s:.2f} B{B_e:.2f}", geom=geom, P_fus=P_fus, P_heat=P_nbi,
               f_n=f_n, heating={"NBI": 1.0}, blanket=blanket, magnet=magnet, B0=B_e,
               coil_kAm=_coil_kAm(1.15 * B_e, r_bore, L_dev), fuel=fuel)
    info = dict(n_e=n_e, Te=Te, Ti=Ti, beta=beta, W_MJ=W * 1e-6, tau_E=tau, P_loss=P_loss, P_rad=P_rad,
                P_nbi=P_nbi, P_alpha_heat=P_abs, f_abs=f_abs, s_star=s_star, l_s=l_s, r_w=r_w,
                wall_load=wall, Q_sci=P_fus / max(P_nbi, 1e-9))
    return d, info


PARAMS_STEADY = {
    "fuel": Param(choices=ph.FUELS, doc="fuel"),
    "r_s": Param(0.3, 3.0, log=True, doc="separatrix radius, m (C-2W ~0.45-0.5)"),
    "elong": Param(1.5, 8.0, doc="elongation l_s / (2 r_s)"),
    "x_s": Param(0.4, 0.85, doc="r_s / wall radius"),
    "B_e": Param(0.05, 5.0, log=True, doc="external (confinement) field, T (C-2W ~0.1-0.13)"),
    "Te": Param(0.1, 150.0, log=True, doc="electron temperature, keV"),
    "ti_te": Param(1.0, 5.0, doc="Ti/Te"),
    "Zeff": Param(1.0, 3.0, doc="Zeff"),
    "magnet": Param(choices=("hts", "lts", "copper"), doc="solenoid conductor"),
}

FRC_STEADY = Family("frc_steady", "Beam-driven steady FRC (C-2W style)", model_frc_steady, PARAMS_STEADY,
                    {"fuel": "DT", "magnet": "copper"}, model_frc_steady.__doc__ or __doc__)


# ====================================================================== pulsed compressed FRC
S_SLOUGH = scaling("frc_slough_tau_N", "FRC particle confinement tau_N = 3.2e-15 E^0.5 x_s^0.8 r_s^2.1 n^0.6 "
                   "(SI) from the MSNW theta-pinch database; tau_E taken as 3/5 tau_N (convective loss)", "SLOUGH",
                   {"r_s": (0.02, 0.4), "n": (1e20, 3e22), "T_keV": (0.05, 1.5)}, "E", 2.5,
                   "fit to theta-pinch and translated FRCs, mostly below 1 keV and below 0.3 m; the reactor "
                   "peak state (multi-keV, 1e23+) is outside it")
S_SPENCER = scaling("frc_spencer_compression", "Adiabatic flux-conserving magnetic compression of an elongated "
                    "FRC (Spencer-Tuszewski-Linford ratios with eps = 0.25)", "SPENCER,TUSZEWSKI",
                    {"CR": (1.0, 7.0)}, "E", 1.3,
                    "FRX-C/LSM compressed by CR ~6-7 in agreement with the adiabatic ratios")
S_TILT = scaling("frc_tilt_compression", "Magnetic compression ratio limit set by tilt: ~5.3 with rotation "
                 "(3.6 without at the fastest ramp)", "MA2025", {}, "E", 1.5,
                 "hybrid simulation; FRX-C/LSM reached ~6-7 experimentally")
S_FORM = scaling("frc_formation_efficiency", "Bank energy to FRC thermal energy at formation/merging: 30 %",
                 "LAB", {}, "S", 2.0, "assumption from r2 (eta_form 0.3); no published wall-plug measurement")
S_REC_E = scaling("frc_recovery_lowmid", "Inductive recovery of coil field energy into the bank, <= 80 %",
                  "PULSEDPOWER", {"f_rec": (0.0, 0.8)}, "E", 1.2,
                  "resonant capacitor-coil round trips reach this in ordinary pulsed-power circuits")
S_REC_S = scaling("frc_recovery_high", "Inductive recovery of coil field energy above 80 % (Helion claims >95 %)",
                  "HELION", {"f_rec": (0.8, 0.99)}, "S", 1.2, "company claim, not published with data")
S_REP_FRC = scaling("frc_rep_rate", "Rep-rated pulsed FRC operation", "HELION,LAB", {"rep_Hz": (0.0, 1.0)}, "E", 1.0,
                    "single-shot experiments run minutes apart; Helion reports ~1 Hz class pulsing; "
                    "faster than 1 Hz is flagged")
S_LR = scaling("frc_coil_lr_decay", "Copper pulsed coil L/R decay time 20 ms at the field-holding dwell",
               "LAB", {}, "E", 2.0, "r2 assumption tau_LR 20 ms")


def _spencer(CR, x1, eps=0.25):
    """Peak/initial ratios for a field compression ratio CR = B2/B1 (r2 frc-pulsed physics.py)."""
    a = 3 + eps
    xr = CR ** (-1 / a)
    x2 = x1 * xr
    br = (1 - x2 ** 2 / 2) / (1 - x1 ** 2 / 2)
    return dict(x2=x2, xr=xr, p=xr ** (-2 * a), n=xr ** (-6 * a / 5) * br ** (-2 * (1 - eps) / 5),
                T=xr ** (-4 * a / 5) * br ** (2 * (1 - eps) / 5),
                l=xr ** (2 * (4 + 3 * eps) / 5) * br ** (-(3 + 2 * eps) / 5))


def model_frc_pulsed(p, ctx):
    fuel = p.get("fuel", "DT")
    spin = p.get("spin", False)
    n1, T1, x1, E1, r_w, CR = p["n1"], p["T1"], p["x_s1"], p["elong"], p["r_w"], p["CR"]
    t_d, f_rec, rep, magnet = p["t_dwell"], p["f_rec"], p["rep"], p["magnet"]
    ti_te = p["ti_te"]
    Zeff = 1.2
    if not 0 <= f_rec < 1:
        raise ValueError("geometry: recovery fraction must be in [0, 1)")
    if rep * 2 * t_d >= 1.0:
        raise ValueError("geometry: dwell longer than the shot period")
    # formation state; T1 is Te + Ti
    beta1 = _beta(ctx, x1)
    r_s1 = x1 * r_w
    l_s1 = 2 * E1 * r_s1
    V1 = math.pi * r_s1 ** 2 * l_s1
    p1 = n1 * T1 * KEV                       # n1 is the ion=electron density, T1 the summed temperature
    B1 = math.sqrt(2 * MU0 * p1 / beta1)
    W1 = 1.5 * p1 * V1
    # compression
    s = _spencer(CR, x1)
    ctx.use(S_SPENCER, 1.0, CR=CR)
    ctx.margin("frc_tilt_compression", CR / ctx.use(S_TILT, 5.3))
    B2 = CR * B1
    _coil_limit(ctx, magnet, 1.1 * B2)
    x2 = s["x2"]
    r_s2 = x2 * r_w
    l_s2 = s["l"] * l_s1
    if r_s2 <= 0 or l_s2 <= 0:
        raise ValueError("geometry: compressed FRC collapsed")
    n2 = n1 * s["n"]
    T2 = T1 * s["T"]
    Ti2 = T2 * ti_te / (1 + ti_te)
    Te2 = T2 - Ti2
    V2 = math.pi * r_s2 ** 2 * l_s2
    W2 = 1.5 * n2 * T2 * KEV * V2
    fp = ph.fuel_power(fuel, n2, Ti2, Zeff=Zeff, spin=spin)
    ph.check_rates(ctx, fuel, Ti2)
    tau_N = ctx.use(S_SLOUGH, 3.2e-15 * math.sqrt(l_s2 / (2 * r_s2)) * x2 ** 0.8 * r_s2 ** 2.1 * n2 ** 0.6,
                    r_s=r_s2, n=n2, T_keV=T2)
    tau_E = 0.6 * tau_N
    tau_b = tau_N / 2                        # fusion ~ n^2, inventory decays with tau_N
    burn = tau_b * (1 - math.exp(-t_d / tau_b))
    E_fus = float(fp["p_fus"]) * V2 * burn   # J per shot (temperature held; no self-heating)
    E_n = float(fp["p_n"]) * V2 * burn
    E_br, E_syn = _radiation(ctx, n2, Te2, Zeff, 0.3 * B2, r_s2, l_s2, V2)
    E_rad = (E_br + E_syn) * burn
    ctx.margin("radiation_collapse", (E_br + E_syn) / max(W2 / tau_E, 1e-30))
    # energy ledger per shot (r2 frc-pulsed ledger in closed form)
    L_c = 1.2 * l_s1
    E_circ = B2 ** 2 / (2 * MU0) * max(math.pi * r_w ** 2 * L_c - V2, 0.1 * math.pi * r_w ** 2 * L_c)
    tau_LR = ctx.use(S_LR, 20e-3)
    E_dwell = E_circ * (1 - math.exp(-2 * t_d / tau_LR))
    eta_form = ctx.use(S_FORM, 0.3)
    E_form = W1 / eta_form
    if f_rec > 0.8:
        f_rec = ctx.use(S_REC_S, f_rec, f_rec=f_rec)
    elif f_rec > 0:
        f_rec = ctx.use(S_REC_E, f_rec, f_rec=f_rec)
    f_rec = min(f_rec, 0.999)
    W_ret = W2 * math.exp(-t_d / tau_E) * (W1 / W2)      # what is left expands back adiabatically
    E_plasma = E_form + (W2 - W1) - W_ret                # driver energy that ends as plasma loss
    E_drv = E_plasma + (1 - f_rec) * E_circ + E_dwell
    ctx.use(S_REP_FRC, 1.0, rep_Hz=rep)
    P_fus = E_fus * rep * MW
    P_n = E_n * rep * MW
    geom = Geometry("cylinder", r=r_w, L=L_c)
    f_n, wall = _finish(p, ctx, fuel, P_fus, P_n, V2, geom)
    C_driver = 1.0 * (E_circ + E_form) * 1e-6             # M$: slow (10-100 us) banks ~1 $/J stored
    blanket = "flibe" if fuel in ("DT", "DDcat") else "thin"
    d = Design(name=f"FRC pulsed {fuel} B{B2:.1f}T CR{CR:.1f}", geom=geom, P_fus=P_fus, P_heat=0.0, f_n=f_n,
               blanket=blanket, magnet=magnet, B0=B2, coil_kAm=_coil_kAm(1.1 * B2, r_w + 0.1, L_c), fuel=fuel,
               P_drv_el=E_drv * rep / 0.9 * MW, P_drv_heat=(E_plasma + E_dwell) * rep * MW, C_driver=C_driver)
    info = dict(B1=B1, B2=B2, n2=n2, T2=T2, Ti2=Ti2, r_s2=r_s2, l_s2=l_s2, tau_N=tau_N, E_fus_MJ=E_fus * 1e-6,
                E_circ_MJ=E_circ * 1e-6, E_drv_MJ=E_drv * 1e-6, W1_MJ=W1 * 1e-6, W2_MJ=W2 * 1e-6,
                E_rad_MJ=E_rad * 1e-6, wall_load=wall, Q_sci=E_fus / max(E_plasma, 1e-12),
                fus_over_circ=E_fus / max(E_circ, 1e-12))
    return d, info


PARAMS_PULSED = {
    "fuel": Param(choices=("DT", "DHe3", "DDcat", "pB11"), doc="fuel"),
    "n1": Param(1e20, 3e22, log=True, doc="density after formation/merging, m^-3 (r2 base 5e21)"),
    "T1": Param(0.1, 5.0, log=True, doc="Te + Ti after merging, keV (measured merged FRCs <= ~1.5)"),
    "ti_te": Param(1.0, 6.0, doc="Ti/Te (FRCs run hot ions, ~4.5 in r2)"),
    "x_s1": Param(0.5, 0.9, doc="r_s / r_w at formation"),
    "elong": Param(2.0, 10.0, doc="elongation at formation"),
    "r_w": Param(0.1, 1.5, log=True, doc="compression coil (flux conserver) radius, m"),
    "CR": Param(1.0, 15.0, log=True, doc="field compression ratio B2/B1"),
    "t_dwell": Param(1e-5, 1e-2, log=True, doc="hold time at peak field, s"),
    "f_rec": Param(0.0, 0.98, doc="fraction of coil field energy recovered to the bank"),
    "rep": Param(0.1, 20.0, log=True, doc="shots per second"),
    "magnet": Param(choices=("copper",), doc="pulsed coil conductor"),
}

FRC_PULSED = Family("frc_pulsed", "Merged, magnetically compressed pulsed FRC with recovery", model_frc_pulsed,
                    PARAMS_PULSED, {"fuel": "DT"}, model_frc_pulsed.__doc__ or __doc__)

FAMILIES = [FRC_STEADY, FRC_PULSED]

VALIDATION = [
    dict(name="C-2W sustained FRC (2024 overview)", family="frc_steady", src="GOTA2024",
         params=dict(fuel="DDcat", r_s=0.47, elong=3.0, x_s=0.47 / 0.8, B_e=0.12, Te=0.75, ti_te=1.0, Zeff=1.5,
                     magnet="copper"),
         published={"W_MJ": (0.013, 0.5), "P_nbi": (13.0, 0.5)},
         note="Gota 2024: total energy ~13 kJ, r_s ~0.45-0.5 m, wall 0.8 m, B ~0.1-0.13 T, Te > 0.75 keV, NBI "
              "~13 MW. elong 3 is an assumption (separatrix length not read). The model pressure is all "
              "thermal; in C-2W fast ions carry >= half of it, so W tests pressure balance, not the thermal "
              "split. P_nbi is NOT independent: the tau_E anchor (1 ms) is 13 kJ / 13 MW from the same source "
              "(C-2W ran hydrogen and deuterium; the fuel only changes the negligible fusion power here)"),
]
