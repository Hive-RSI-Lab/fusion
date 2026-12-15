"""Invented hybrids, lens: advanced fuel with direct conversion (slug `aneutronic`).

Two families, each a composition of parts:

inv_aneutronic_cf_bypass
    confinement  centrifugal mirror (mirror.py MCTrans++ physics: Pastukhov + centrifugal barrier,
                 viscous drive heats the ions, so the machine runs hot-ion by construction)
    fuel         D-He3, catalysed D-D or p-11B
    products     species-resolved: each fusion-product group (14.7 MeV p, 3 MeV p, alphas, 1 MeV T,
                 0.8 MeV He3) is split into loss-cone (prompt end loss at birth energy), orbit loss
                 (side wall heat) and retained (heats electrons)
    recovery     two converters: the prompt 14.7 MeV protons go to a traveling-wave converter
                 (TWDEC, optional), the thermal end loss to a venetian blind; the fast alphas are
                 not converted (no venetian blind takes MeV ions)
    blanket      thin coolant shell unless the neutron share passes 0.2

inv_aneutronic_frc_twdec
    confinement  steady, neutral-beam-sustained high-beta FRC (C-2W lineage), <beta> = 1 - x_s^2/2,
                 confinement from the Slough particle-loss fit times a swept enhancement f_tau
    fuel         D-He3 (optionally spin-polarised) , p-11B or catalysed D-D, mix swept
    heating      NBI to the ions (Stix split at the beam's critical energy), ECH only if the
                 electrons need it; a beam floor holds the flux (current drive)
    products     large-orbit products: the share whose gyro-radius (at half the external field)
                 crosses the separatrix leaves along open lines to the ends
    recovery     escaping 14.7 MeV protons into a TWDEC (optional), the thermal exhaust on open lines
                 to a venetian blind (ARTEMIS-style split)
    blanket      thin coolant shell (neutron share < 0.2) else FLiBe

The fusion power always comes from physics.fuel_power at the solved or swept ion temperature;
Q_sci is P_fus over the power put into the plasma. Recovered converter power enters the ledger
only through f_dc / eta_dc on charged + heating power that really leaves along open lines.
"""
from __future__ import annotations

import math

import numpy as np

from ... import physics as ph
from ...ledger import Design, Geometry, MU0
from ...scaling import scaling
from ...sources import SOURCES
from ..base import Family, Param
from .. import mirror as mr
from ..hybrids import S_DC_OPEN
from ..tokamak import S_HE3

MW = 1e-6
KEV = ph.KEV

SOURCES.setdefault("INV_ANEUTRONIC_MOMOTA",
                   "H. Momota et al., Conceptual design of the D-3He reactor ARTEMIS, Fusion Technology 21 "
                   "(1992) 2307: FRC D-He3 reactor, 14.7 MeV protons to a traveling-wave direct energy "
                   "converter at a design efficiency ~0.7 (citation unverified for the exact efficiency).")
SOURCES.setdefault("INV_ANEUTRONIC_STIX",
                   "T.H. Stix, Heating of toroidal plasmas by neutral injection, Plasma Physics 14 (1972) 367: "
                   "fast-ion energy shared between ions and electrons through the critical energy "
                   "E_c = 14.8 A_b Te [sum n_j Z_j^2/(n_e A_j)]^(2/3).")
SOURCES.setdefault("INV_ANEUTRONIC_HOFFMAN",
                   "A.L. Hoffman, J.T. Slough et al., FRC tilt stability observed at s/E below ~3-4 in LSX and "
                   "FRX-C (via M. Tuszewski NF 28 (1988) 2033 review; citation unverified for the threshold).")

# ------------------------------------------------------------------ new scalings
S_TWDEC = scaling("inv_aneutronic_twdec",
                  "Traveling-wave direct converter for MeV fusion protons on open field lines (ARTEMIS design "
                  "0.7); only small low-energy test stands exist",
                  "INV_ANEUTRONIC_MOMOTA", {"eta": (0.3, 0.7)}, "S", 1.5,
                  "no converter has decelerated 14.7 MeV protons; separation from the thermal exhaust assumed "
                  "perfect; citation unverified")
S_PROD_CF = scaling("inv_aneutronic_cf_product_split",
                    "Species-resolved fate of fusion products in a rotating mirror: isotropic birth, loss "
                    "cone 1 - sqrt(1 - 1/R_m) leaves at birth energy, orbit loss rho/size, rest slows down",
                    "LAB", {"R_m": (2.0, 12.0)}, "S", 1.4,
                    "lab closure (no published model or fit): same orbit-loss closure as mirror.py's alpha "
                    "share, applied per product group; rotation and the centrifugal potential are ignored "
                    "for MeV products")
S_STIX = scaling("inv_aneutronic_stix_split",
                 "Fast-ion (beam or fusion product) energy split ions/electrons through the critical energy",
                 "INV_ANEUTRONIC_STIX", {"E_over_Te": (3.0, 1e5)}, "E", 1.15,
                 "published slowing-down model (not a measured fit); needs the fast ion well above Te")
S_FRC_BETA = scaling("inv_aneutronic_frc_beta",
                     "FRC average beta <beta> = 1 - x_s^2/2 (elongated-FRC pressure balance)", "TUSZEWSKI",
                     {"x_s": (0.4, 0.9)}, "E", 1.15)
S_FRC_TAU = scaling("inv_aneutronic_frc_slough_tau",
                    "FRC particle (= energy) confinement tau_N = f_tau 3.2e-15 E^0.5 x_s^0.8 r_s^2.1 n^0.6 (SI)",
                    "SLOUGH,C2W", {"r_s": (0.02, 0.5), "n": (1e19, 3e21), "f_tau": (0.3, 3.0)}, "E", 3.0,
                    "fit to small FRCs; C-2 lifetimes sit at f_tau 1-3; reactor r_s is far outside the data")
S_FRC_ORBIT = scaling("inv_aneutronic_frc_product_orbit",
                      "Fusion products in an FRC: the share with gyro-radius at B_e/2 above r_s leaves along "
                      "open lines to the ends at birth energy, f_dep = 1 - rho/r_s",
                      "LAB", {}, "S", 2.0,
                      "betatron / figure-8 orbits through the field null are not gyro-orbits; ARTEMIS assumed "
                      "most protons exit, which this closure does not reproduce exactly")
S_FRC_SUSTAIN = scaling("inv_aneutronic_frc_beam_sustain",
                        "Beam floor for flux sustainment: absorbed NBI >= field energy / (f_tau tau_N), i.e. "
                        "current-drive efficiency 1 in field energy per confinement time",
                        "C2W,LAB", {}, "S", 3.0,
                        "C-2W sustained a ~0.4 m FRC for 30-40 ms with ~20 MW NBI; no reactor-scale "
                        "beam current drive exists")
S_FRC_EEXH = scaling("inv_aneutronic_frc_electron_exhaust",
                      "Electron power above the electron losses at the chosen Te/Ti leaves along open field lines "
                      "(FRC electron energy loss is anomalous and end-dominated), so Te stays at the swept value",
                      "C2W,LAB", {}, "S", 2.0,
                      "holds Te below its own power balance, which lowers bremsstrahlung; optimistic for p-11B")
S_FRC_TILT = scaling("inv_aneutronic_frc_tilt",
                     "Kinetic tilt stability s*/E <= 3.5 with s* = 0.35 r_s/rho_i(B_e); above it beam "
                     "stabilisation is assumed (C-2W claim)",
                     "INV_ANEUTRONIC_HOFFMAN,TUSZEWSKI", {"s_over_E": (0.0, 3.5)}, "S", 2.0,
                     "citation unverified for the threshold")

# fusion-product groups: share of charged power, A, Z, energy (MeV), proton-14.7 flag
_PRODUCTS = {
    "DHe3": [(0.80, 1, 1, 14.7, True), (0.20, 4, 2, 3.6, False)],
    "DDcat": [(0.55, 1, 1, 14.7, True), (0.11, 1, 1, 3.0, False), (0.27, 4, 2, 3.55, False),
              (0.04, 3, 1, 1.01, False), (0.03, 3, 2, 0.82, False)],
    "pB11": [(1.0, 4, 2, 2.9, False)],
    "DT": [(1.0, 4, 2, 3.5, False)],
}
_ADV = ("DHe3", "DDcat", "pB11")


def _rho(A, Z, E_MeV, B):
    return math.sqrt(2 * A * ph.AMU * E_MeV * ph.MEV) / (Z * ph.E_CH * max(B, 1e-3))


def _stix_ion_frac(E_keV, Ec_keV):
    """Share of a slowing-down fast ion's energy that goes to the ions (Stix 1972)."""
    x = max(E_keV / max(Ec_keV, 1e-6), 1e-6)
    s = math.sqrt(x)
    g = (math.log((1 - s + x) / (1 + s) ** 2) / 3 + 2 / math.sqrt(3) * (math.atan((2 * s - 1) / math.sqrt(3))
                                                                         + math.pi / 6)) / x
    return min(1.0, max(0.0, g))


def _crit_energy(A_b, Te, ions, n_e):
    s = sum(float(np.asarray(n).ravel()[0]) * Z * Z / A for n, A, Z in ions) / n_e
    return 14.8 * A_b * Te * s ** (2 / 3)


def _dc_merge(P_tw, eta_tw, P_vb, eta_vb, P_ch, P_heat):
    """Two converters to the ledger's single (f_dc, eta_dc) on P_ch + P_heat."""
    P_in = P_tw + P_vb
    if P_in <= 0:
        return 0.0, 0.6
    f = min(1.0, P_in / max(P_ch + P_heat, 1e-9))
    return f, (eta_tw * P_tw + eta_vb * P_vb) / P_in


# ====================================================================== family A: centrifugal bypass
def _cf_solve(p, fuel, f_a):
    """mirror._cf_solve with the retained charged-power share f_a given (species-resolved)."""
    def resid(Te, Ti):
        s = mr._cf_state(p, Te, Ti, fuel)
        P_a = f_a * s["fp"]["p_ch"] * s["V"]
        ri = s["P_visc"] - s["p_ie"] - s["Qpi"] - s["Qperp"]
        re = P_a + s["p_ie"] - s["Qpe"] - s["P_br"]
        return ri, re

    Tg = np.exp(np.linspace(math.log(0.3), math.log(300.0), 56))
    TE, TI = np.meshgrid(Tg, Tg, indexing="ij")
    with np.errstate(all="ignore"):
        ri, _ = resid(TE, TI)
    Ti_star = np.full(len(Tg), np.nan)
    for k in range(len(Tg)):
        r = ri[k]
        s = np.where((r[:-1] > 0) & (r[1:] <= 0))[0]
        if len(s):
            j = s[-1]
            wgt = r[j] / (r[j] - r[j + 1])
            Ti_star[k] = math.exp((1 - wgt) * math.log(Tg[j]) + wgt * math.log(Tg[j + 1]))
    ok = ~np.isnan(Ti_star)
    if not ok.any():
        raise ValueError("no ion power balance")
    Te_ok = Tg[ok]
    with np.errstate(all="ignore"):
        _, re1 = resid(Te_ok, Ti_star[ok])
    s = np.where((re1[:-1] > 0) & (re1[1:] <= 0))[0]
    if not len(s):
        raise ValueError("no electron power balance")
    j = s[-1]
    wgt = re1[j] / (re1[j] - re1[j + 1])
    Te = math.exp((1 - wgt) * math.log(Te_ok[j]) + wgt * math.log(Te_ok[j + 1]))
    Tg2 = np.exp(np.linspace(math.log(Ti_star[ok][j]) - 0.4, math.log(Ti_star[ok][j + 1]) + 0.4, 80))
    with np.errstate(all="ignore"):
        r2, _ = resid(np.full_like(Tg2, Te), Tg2)
    s2 = np.where((r2[:-1] > 0) & (r2[1:] <= 0))[0]
    if len(s2):
        k = s2[-1]
        wgt = r2[k] / (r2[k] - r2[k + 1])
        Ti = math.exp((1 - wgt) * math.log(Tg2[k]) + wgt * math.log(Tg2[k + 1]))
    else:
        Ti = float(Ti_star[ok][j])
    return Te, Ti


def _product_split_cf(fuel, Rm, B, size):
    """Per-group shares of the charged power: retained, loss cone (prompt), orbit loss."""
    cone = 1 - math.sqrt(max(0.0, 1 - 1 / Rm))
    ret = cone_p = cone_other = orbit = 0.0
    for share, A, Z, E, is_p in _PRODUCTS[fuel]:
        lost_orb = min(1.0, _rho(A, Z, E, B) / size)
        ret += share * (1 - cone) * (1 - lost_orb)
        orbit += share * (1 - cone) * lost_orb
        if is_p:
            cone_p += share * cone
        else:
            cone_other += share * cone
    return ret, cone_p, cone_other, orbit


def model_cf_bypass(p, ctx):
    fuel = p["fuel"]
    V_MV, Bm, Rm, r_in, w, L = p["V"], p["B_mid"], p["R_m"], p["r_in"], p["w"], p["L"]
    size = r_in + w
    f_ret, f_cone_p, f_cone_o, f_orb = _product_split_cf(fuel, Rm, Bm, size)
    f_ret = ctx.use(S_PROD_CF, f_ret, R_m=Rm)
    burning = True
    try:
        Te, Ti = _cf_solve(p, fuel, f_ret)
    except ValueError:
        burning = False                       # no hot balance: report the cold column as broken
        Te = Ti = 0.3
    with np.errstate(all="ignore"):
        st = mr._cf_state(p, np.array([Te]), np.array([Ti]), fuel)
    s = {k: (float(np.asarray(v).ravel()[0]) if k != "fp" else v) for k, v in st.items()}
    fp = s["fp"]
    ph.check_rates(ctx, fuel, Ti)
    V = s["V"]
    n_e = p["n20"] * 1e20
    P_fus = float(np.asarray(fp["p_fus"]).ravel()[0]) * V * MW
    P_ch = float(np.asarray(fp["p_ch"]).ravel()[0]) * V * MW
    P_n = P_fus - P_ch
    if not all(math.isfinite(x) for x in (Te, Ti, P_fus, s["Gam"], s["P_visc"])):
        raise ValueError("non-finite state")
    ctx.use(mr.S_PAST, 1.0, X=s["Xi"])
    P_visc = ctx.use(mr.S_CF_VISC, s["P_visc"]) * MW
    Qperp = ctx.use(mr.S_CF_PERP, s["Qperp"]) * MW
    P_br = ctx.use(ph.S_BREMS, s["P_br"] * MW, Te_keV=Te)
    P_syn = 0.0
    if Te >= 1.0:
        P_syn = ctx.use(ph.S_SYN_LIN, float(ph.synchrotron(L / (2 * math.pi), w / 2, 1.0, Bm, n_e, Te,
                                                           an=0.0, aT=0.0)), Te0_keV=Te) * MW
    x = p.get("x_exh", 1.0)
    P_par = s["Gam"] * s["m_i"] * s["u"] ** 2 * x * MW
    P_cx = 0.25 * P_visc                                     # mirror.py's MCTrans ratio [LAB]
    P_drive = max(P_visc + P_par + P_cx, 1e-6)

    # exhaust streams
    P_therm_end = (s["Qpi"] + s["Qpe"]) * MW                  # thermal end loss (to the venetian blind)
    P_prompt_p = f_cone_p * P_ch                              # 14.7 MeV protons at birth energy
    P_prompt_o = f_cone_o * P_ch                              # MeV alphas etc.: end heat, not converted
    P_orbit = f_orb * P_ch                                    # side-wall heat
    twdec = bool(p.get("twdec", True)) and P_prompt_p > 0
    P_tw = eta_tw = 0.0
    if twdec:
        eta_tw = ctx.use(S_TWDEC, p["eta_tw"], eta=p["eta_tw"])
        P_tw = P_prompt_p
    eta_vb = p["eta_vb"]
    P_vb = p["f_vb"] * P_therm_end
    if P_vb > 0:
        eta_vb = ctx.use(S_DC_OPEN, eta_vb, eta=eta_vb)
    f_dc, eta_dc = _dc_merge(P_tw, eta_tw, P_vb, eta_vb, P_ch, P_drive)

    A_mid = math.pi * ((r_in + w) ** 2 - r_in ** 2)
    q_end = (P_therm_end + P_prompt_p + P_prompt_o + 0.5 * P_par) / (2 * A_mid * x)
    ctx.margin("end_heat_flux", q_end / ctx.use(mr.S_CF_EXH, 10.0))
    ctx.margin("burning_balance", 1.0 if burning else 10.0)

    cs = math.sqrt(max(Te, 1e-3) * KEV / s["m_i"])
    vA = Bm / math.sqrt(MU0 * n_e * s["m_i"])
    MA = s["u"] / vA
    beta = 2 * MU0 * n_e * (Te + Ti) * KEV / Bm ** 2
    rho_i = math.sqrt(Ti * KEV * s["m_i"]) / (ph.E_CH * Bm)
    lim = ctx.use(mr.S_CF_RHO, 1.0)
    ctx.margin("rho_star", rho_i / w / (0.2 * lim))
    ctx.margin("alfven_mach", MA / (2.0 * lim))
    ctx.margin("beta", beta / ctx.use(mr.S_BETA, 0.6))
    ctx.margin("insulator_voltage", V_MV / ctx.use(mr.S_CF_VOLT, 3.0, V_MV=V_MV))
    ctx.use(mr.S_CF_STAB, 1.0)
    magnet = p.get("magnet", "hts")
    mr._coil_limit(ctx, magnet, Bm * Rm)

    r_w = r_in + w + 0.3 * w + 0.1
    geom = Geometry("cylinder", r=r_w, L=L)
    f_n, wall = mr._finish(p, ctx, fuel, P_fus, P_n, V, geom)
    shield = 1.0 if f_n > 0.2 else 0.3
    kAm = mr._coil_kAm(Bm, r_w + shield, L) + 2 * mr._end_coil_kAm(Bm * Rm, r_w / math.sqrt(Rm) + shield)
    eta_d = ctx.use(mr.S_CF_DRIVE, 0.9)
    d = Design(name=p.get("name", "inv_aneutronic_cf_bypass"), geom=geom, P_fus=P_fus, P_heat=P_drive, f_n=f_n,
               eta_heat=eta_d, heating={"ICRF": 1.0}, blanket="flibe" if f_n > 0.2 else "thin", magnet=magnet,
               B0=Bm, coil_kAm=kAm, fuel=fuel, f_dc=f_dc, eta_dc=eta_dc)
    W_th = 1.5 * n_e * (Te + Ti) * KEV * V * MW
    loss = P_therm_end + Qperp + P_br + P_syn
    info = dict(P_fus=P_fus, P_n=P_n, P_ch=P_ch, Te=Te, Ti=Ti, ti_te=Ti / Te, Mach=s["u"] / cs, MachA=MA,
                beta=beta, E_bar_keV=s["E_c"], X_i=s["Xi"], P_in=P_drive, P_visc=P_visc, P_drive_par=P_par,
                f_retained=f_ret, P_prompt_p=P_prompt_p, P_prompt_other=P_prompt_o, P_orbit_loss=P_orbit,
                P_therm_end=P_therm_end, P_twdec_in=P_tw, P_vb_in=P_vb,
                P_dc_el=eta_dc * f_dc * (P_ch + P_drive), f_dc_eff=f_dc, eta_dc_eff=eta_dc,
                P_brems=P_br, P_sync=P_syn, tau_E=W_th / max(loss, 1e-12), q_end=q_end, wall_MWm2=wall,
                Q_sci=P_fus / P_drive, burning=float(burning), V_plasma=V)
    return d, info


PARAMS_CF_BYPASS = {
    "fuel": Param(choices=_ADV),
    "V": Param(0.5, 10.0, log=True, doc="drive voltage across the annulus, MV"),
    "B_mid": Param(1.0, 6.0, doc="midplane field, T"),
    "R_m": Param(2.0, 12.0, log=True, doc="mirror ratio (low R_m dumps more 14.7 MeV protons promptly)"),
    "r_in": Param(0.2, 3.0, log=True, doc="inner radius of the plasma annulus, m"),
    "w": Param(0.1, 1.5, log=True, doc="annulus width, m"),
    "L": Param(5.0, 100.0, log=True, doc="length, m"),
    "n20": Param(0.05, 3.0, log=True, doc="electron density, 1e20 m^-3"),
    "Zeff": Param(1.1, 3.0),
    "x_exh": Param(0.1, 3.0, log=True, doc="flux expansion where the exhaust leaves the column"),
    "f_vb": Param(0.0, 0.9, doc="share of the thermal end loss collected by the venetian blind"),
    "eta_vb": Param(0.4, 0.7, doc="venetian-blind efficiency"),
    "twdec": Param(choices=(True, False), doc="traveling-wave converter on the prompt 14.7 MeV protons"),
    "eta_tw": Param(0.4, 0.8, doc="TWDEC efficiency"),
    "magnet": Param(choices=("hts", "lts")),
}


# ====================================================================== family B: beam-driven FRC + TWDEC
def model_frc_twdec(p, ctx):
    fuel = p["fuel"]
    r_s, E, x_s, B_e = p["r_s"], p["elong"], p["x_s"], p["B_e"]
    Ti = p["Ti"]
    Te = Ti * p["te_ti"]
    mix = p.get("mix", 1.0)
    spin = bool(p.get("spin", False)) and fuel == "DHe3"
    if spin:
        ctx.use(ph.S_SPIN, 1.0)
    L_s = 2 * E * r_s
    V = 0.8 * math.pi * r_s ** 2 * L_s                         # racetrack-ish separatrix volume [LAB]
    beta = ctx.use(S_FRC_BETA, 1 - x_s ** 2 / 2, x_s=x_s)
    p_avg = beta * B_e ** 2 / (2 * MU0)
    unit = ph.fuel_power(fuel, 1e20, Ti, f_He=0.03, Zimp=6, Zeff=p["Zeff"], mix=mix, spin=spin)
    r_i = float(np.asarray(unit["n_i"]).ravel()[0]) / 1e20
    n_e = p_avg / ((Te + r_i * Ti) * KEV)
    fp = ph.fuel_power(fuel, n_e, Ti, f_He=0.03, Zimp=6, Zeff=p["Zeff"], mix=mix, spin=spin)
    ph.check_rates(ctx, fuel, Ti)
    g = lambda v: float(np.asarray(v).ravel()[0])
    n_i = g(fp["n_i"])
    P_fus = g(fp["p_fus"]) * V * MW
    P_ch = g(fp["p_ch"]) * V * MW
    P_n = P_fus - P_ch
    if not (math.isfinite(P_fus) and P_fus > 0 and n_e > 0):
        raise ValueError("no fusion power")
    ions = fp["ions"]

    # fusion products: deposited share and its ion/electron split
    B_in = 0.5 * B_e
    dep_i = dep_e = P_esc_p = P_esc_o = 0.0
    for share, A, Z, Em, is_p in _PRODUCTS[fuel]:
        f_dep = max(0.0, 1 - _rho(A, Z, Em, B_in) / r_s)
        fi = _stix_ion_frac(Em * 1e3, _crit_energy(A, Te, ions, n_e))
        P_g = share * P_ch
        dep_i += P_g * f_dep * fi
        dep_e += P_g * f_dep * (1 - fi)
        if is_p:
            P_esc_p += P_g * (1 - f_dep)
        else:
            P_esc_o += P_g * (1 - f_dep)
    k = ctx.use(S_FRC_ORBIT, 1.0)
    dep_i, dep_e = dep_i * k, dep_e * k
    ctx.use(S_STIX, 1.0, E_over_Te=min(g_[3] for g_ in _PRODUCTS[fuel]) * 1e3 / Te)

    # confinement (Slough fit x f_tau); lost particles carry 5/3 of their thermal energy
    f_tau = p["f_tau"]
    tau = ctx.use(S_FRC_TAU, f_tau * 3.2e-15 * math.sqrt(E) * x_s ** 0.8 * r_s ** 2.1 * n_e ** 0.6,
                  r_s=r_s, n=n_e, f_tau=f_tau)
    W_i = 1.5 * n_i * Ti * KEV * V * MW
    W_e = 1.5 * n_e * Te * KEV * V * MW
    P_ti = 5 / 3 * W_i / tau
    P_te = 5 / 3 * W_e / tau
    P_ie = g(ph.p_ie(n_e, Te, Ti, ions)) * V * MW
    P_br = ctx.use(ph.S_BREMS, g(ph.brems(n_e, Te, fp["Zeff"])) * V * MW, Te_keV=Te)
    B_syn = B_e * math.sqrt(max(1 - beta, 0.05))
    P_syn = 0.0
    if Te >= 1.0:
        P_syn = ctx.use(ph.S_SYN_LIN, float(ph.synchrotron(L_s / (2 * math.pi), r_s, 1.0, B_syn, n_e, Te,
                                                           an=0.0, aT=0.0)) * MW, Te0_keV=Te)

    # beam: ion share by Stix at the beam's critical energy; floor for flux sustainment
    A_b = 1 if fuel == "pB11" else 2
    E_b = p["E_b"] * 1e3                                      # keV
    fi_b = ctx.use(S_STIX, _stix_ion_frac(E_b, _crit_energy(A_b, Te, ions, n_e)), E_over_Te=E_b / Te)
    fi_b = min(max(fi_b, 0.02), 1.0)
    W_B = B_e ** 2 / (2 * MU0) * V * MW
    P_floor = ctx.use(S_FRC_SUSTAIN, W_B / tau)
    P_nbi = max(P_floor, (P_ie + P_ti - dep_i) / fi_b, 0.0)
    surplus_i = P_nbi * fi_b + dep_i - P_ie - P_ti             # >= 0: dumped on open lines
    S_e = P_nbi * (1 - fi_b) + P_ie + dep_e - P_br - P_syn - P_te
    P_ech = max(0.0, -S_e)
    surplus_e = max(0.0, S_e)
    if surplus_e > 0.05 * (P_te + P_br + P_syn):
        ctx.use(S_FRC_EEXH, 1.0)
    P_heat = P_nbi + P_ech
    if P_heat <= 0:
        raise ValueError("no input power")

    # exhaust: thermal + surplus to the ends (venetian blind), escaping protons to the TWDEC
    P_therm_end = P_ti + P_te + surplus_i + surplus_e
    twdec = bool(p.get("twdec", True)) and P_esc_p > 0
    P_tw = eta_tw = 0.0
    if twdec:
        eta_tw = ctx.use(S_TWDEC, p["eta_tw"], eta=p["eta_tw"])
        P_tw = P_esc_p
    eta_vb = p["eta_vb"]
    # the electron surplus is heat the electrons cannot radiate or conduct away; it reaches the plates as
    # heat, not as an ion stream riding the end potential, so it goes to the thermal cycle (skeptic review)
    P_vb = p["f_vb"] * (P_therm_end - surplus_e)
    if P_vb > 0:
        eta_vb = ctx.use(S_DC_OPEN, eta_vb, eta=eta_vb)
    f_dc, eta_dc = _dc_merge(P_tw, eta_tw, P_vb, eta_vb, P_ch, P_heat)

    # limits
    r_w = r_s / x_s
    A_end = math.pi * r_s ** 2 * p["x_exh"]                   # expander area at each end
    q_end = (P_therm_end + P_esc_p + P_esc_o) / (2 * A_end)
    ctx.margin("end_heat_flux", q_end / ctx.use(mr.S_CF_EXH, 10.0))
    m_i = (2.0 if fuel != "pB11" else 1.0) * ph.AMU
    rho_i = math.sqrt(Ti * KEV * m_i) / (ph.E_CH * B_e)
    s_star = 0.35 * r_s / rho_i
    ctx.use(S_FRC_TILT, 1.0, s_over_E=s_star / E)
    rho_b = math.sqrt(2 * A_b * ph.AMU * E_b * KEV) / (ph.E_CH * B_in)
    ctx.margin("beam_orbit_in_separatrix", rho_b / r_s)
    magnet = p.get("magnet", "hts")
    mr._coil_limit(ctx, magnet, 1.2 * B_e)                    # coil peak / B_e ~1.2 [LAB]
    geom = Geometry("cylinder", r=r_w + 0.1, L=1.3 * L_s)
    f_n, wall = mr._finish(p, ctx, fuel, P_fus, P_n, V, geom)
    shield = 1.0 if f_n > 0.2 else 0.3
    kAm = mr._coil_kAm(B_e, r_w + 0.1 + shield, 1.3 * L_s) + 2 * mr._end_coil_kAm(2 * B_e, r_s + shield)
    tot = P_nbi + P_ech
    heating = {"NBI": P_nbi / tot, "ECRH": P_ech / tot} if P_ech > 0 else {"NBI": 1.0}
    d = Design(name=p.get("name", "inv_aneutronic_frc_twdec"), geom=geom, P_fus=P_fus, P_heat=P_heat, f_n=f_n,
               heating=heating, blanket="flibe" if f_n > 0.2 else "thin", magnet=magnet, B0=B_e, coil_kAm=kAm,
               fuel=fuel, f_dc=f_dc, eta_dc=eta_dc)
    info = dict(P_fus=P_fus, P_n=P_n, P_ch=P_ch, Te=Te, Ti=Ti, n_e=n_e, beta=beta, tau_E=tau, V_plasma=V,
                P_nbi=P_nbi, P_nbi_floor=P_floor, P_ech=P_ech, f_beam_ion=fi_b, P_dep_i=dep_i, P_dep_e=dep_e,
                P_esc_p=P_esc_p, P_esc_other=P_esc_o, P_ie=P_ie, P_brems=P_br, P_sync=P_syn,
                P_trans_i=P_ti, P_trans_e=P_te, surplus_i=surplus_i, surplus_e=surplus_e,
                P_twdec_in=P_tw, P_vb_in=P_vb, f_dc_eff=f_dc, eta_dc_eff=eta_dc,
                P_dc_el=eta_dc * f_dc * (P_ch + P_heat), s_star_over_E=s_star / E, q_end=q_end,
                wall_MWm2=wall, nTtau=n_e * Ti * tau, Q_sci=P_fus / P_heat)
    return d, info


PARAMS_FRC = {
    "fuel": Param(choices=_ADV),
    "spin": Param(choices=(False, True), doc="spin-polarised D-He3 (x1.5 reactivity)"),
    "mix": Param(0.1, 3.0, log=True, doc="n_He3/n_D or n_B/n_p (unused for cat. D-D)"),
    "r_s": Param(0.3, 3.0, log=True, doc="separatrix radius, m"),
    "elong": Param(2.0, 10.0, doc="elongation E = L_s / 2 r_s"),
    "x_s": Param(0.5, 0.9, doc="r_s / r_wall"),
    "B_e": Param(1.0, 8.0, doc="external (separatrix) field, T"),
    "Ti": Param(20.0, 400.0, log=True, doc="ion temperature, keV"),
    "te_ti": Param(0.15, 1.0, log=True, doc="Te / Ti"),
    "Zeff": Param(1.0, 3.0),
    "f_tau": Param(0.3, 30.0, log=True, doc="confinement over the Slough fit (data reach ~3; above is flagged)"),
    "E_b": Param(0.1, 3.0, log=True, doc="beam energy, MeV"),
    "x_exh": Param(3.0, 300.0, log=True, doc="end expander area over pi r_s^2 (B at the dump >= ~0.01 T)"),
    "f_vb": Param(0.0, 0.9, doc="share of the thermal open-line exhaust collected by the venetian blind"),
    "eta_vb": Param(0.4, 0.7, doc="venetian-blind efficiency"),
    "twdec": Param(choices=(True, False), doc="traveling-wave converter on the escaping 14.7 MeV protons"),
    "eta_tw": Param(0.4, 0.8, doc="TWDEC efficiency"),
    "magnet": Param(choices=("hts", "lts")),
}


_DOC_CF = """Parents: centrifugal mirror (mirror.py), hybrids centrifugal+fuel+dc, MINIMARS-style venetian blind, ARTEMIS TWDEC.
Mechanism: A hot-ion rotating mirror burns D-He3 (or cat. D-D / p-11B); fusion products are tracked by species, the loss-cone share of 14.7 MeV protons leaves at birth energy into a traveling-wave converter while the thermal end loss goes to a venetian blind, and only the retained products heat the electrons.
Why it could beat its parents: the viscous drive heats ions directly (hot-ion D-He3 without alpha-to-electron penalty) and prompt protons are converted at ~0.6-0.7 instead of thermalising into radiating electrons; the parent dc hybrid instead credits MeV products to a venetian blind it cannot handle.
Least certain: flow-shear stability of a hot, high-beta rotating column (centrifugal_stability, S), then the TWDEC on 14.7 MeV protons and the MV end insulator.
"""

_DOC_FRC = """Parents: beam-sustained FRC (C-2W), ARTEMIS D-He3 FRC with TWDEC, spin-polarised fuel modifier, venetian-blind end converter.
Mechanism: A steady NBI-sustained FRC at <beta> = 1 - x_s^2/2 burns D-He3 (optionally spin-polarised) or p-11B with the beams heating ions (Stix split); large-orbit 14.7 MeV protons and the thermal open-line exhaust leave to the ends and are split between a TWDEC and a venetian blind.
Why it could beat its parents: near-unity beta makes the fusion power density per unit coil field the highest of any magnetic concept and cuts synchrotron loss, hot-ion beams suit D-He3, and the open-line exhaust plus escaping protons give direct conversion a large share of the charged power without a divertor.
Least certain: reactor-scale FRC confinement (Slough fit far outside its r_s range, f_tau swept) and beam flux sustainment / tilt stability at s*/E far above experiments.
"""

FAMILIES = [
    Family("inv_aneutronic_cf_bypass", "Hot-ion centrifugal mirror, advanced fuel, proton bypass to TWDEC + venetian blind",
           model_cf_bypass, PARAMS_CF_BYPASS, {"fuel": "DHe3", "magnet": "hts", "twdec": True}, _DOC_CF),
    Family("inv_aneutronic_frc_twdec", "Beam-sustained high-beta FRC, D-He3/p-11B, TWDEC + venetian blind",
           model_frc_twdec, PARAMS_FRC, {"fuel": "DHe3", "magnet": "hts", "twdec": True, "spin": False}, _DOC_FRC),
]
