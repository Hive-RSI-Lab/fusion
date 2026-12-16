"""End-plugging and linked-geometry hybrids: one confinement part closes the loss channel of another.

inv_endplug_cf_tandem      centrifugal (rotating) mirror whose ends carry tandem-mirror potential plugs
inv_endplug_linked_mirror  NBI sloshing-ion mirror cells linked by stellarator bends (racetrack), the
                           bends catching what leaves the mirror loss cone

Both reuse the mirror / tandem / centrifugal / stellarator parts in ..mirror and ..stellarator; the
new physics is in the inv_endplug_* scalings below, all trust S.
"""
from __future__ import annotations

import math

import numpy as np

from ... import physics as ph
from ...ledger import Design, Geometry, MU0, plant, heat_wallplug
from ...scaling import scaling
from ...sources import SOURCES
from ..base import Family, Param
from .. import mirror as mr
from .. import stellarator as st

MW = 1e-6
KEV = ph.KEV

# the plug NBI/ECRH draw at the harness's heating wall-plug (ledger.heat_wallplug) is blended with the
# DC drive (0.9) into one eta_heat for family 1

SOURCES.setdefault("INV_ENDPLUG_FOWLER", "T.K. Fowler, R.W. Moir, T.C. Simonen, A new simpler way to obtain "
                   "high fusion power gain in tandem mirrors, Nucl. Fusion 57 (2017) 056014 "
                   "(citation unverified)")
SOURCES.setdefault("INV_ENDPLUG_SFLM", "V.E. Moiseenko, K. Noack, O. Agren, Stellarator-mirror based fusion "
                   "driven fission reactor, J. Fusion Energy 29 (2010) 65; V.E. Moiseenko et al., "
                   "Stellarator-mirror hybrid (SFLM) papers, Plasma Phys. Rep. (citation unverified)")
SOURCES.setdefault("INV_ENDPLUG_LAB", "Assumption made for the invented end-plug families in "
                   "search/families/invented/endplug.py; no measurement or design study behind it")

# ================================================================ family 1: centrifugal + tandem plugs
S_PLUG_COMPAT = scaling(
    "inv_endplug_cf_plug_compat",
    "A tandem-mirror ion-confining plug potential X_p Te survives at the ends of a supersonically rotating, "
    "isorotating column and adds to the centrifugal barrier (ambipolar split of the sum)",
    "INV_ENDPLUG_LAB,MINIMARS,SCHWARTZ", {"X_p": (0.0, 1.5)}, "S", 3.0,
    "never tried: field lines are equipotentials in a rotating mirror, so a plug potential must be "
    "built by plug-local ions/ECRH without shorting the radial drive field; above X_p 1.5 is flagged")
S_PLUG_SPIN = scaling(
    "inv_endplug_cf_plug_spin",
    "Plug NBI ions (taken at 200 keV) must be spun up to the column velocity: extra drive power "
    "(P_plug_NBI / E_beam) m_i u^2",
    "INV_ENDPLUG_LAB", {"spin_over_beam": (0.0, 1.0)}, "S", 2.0,
    "beam energy and full co-rotation of plug ions are assumptions; flagged once the spin-up energy m_i u^2 "
    "exceeds the beam energy")
S_PLUG_POWER = scaling(
    "inv_endplug_cf_plug_power",
    "Plug power from the MINIMARS scaling n^2 A B phi with the annulus area A in place of pi a^2 and "
    "the plug potential X_p Te in place of phi_c",
    "MINIMARS,INV_ENDPLUG_LAB", {"phi_ratio": (0.1, 3.0), "n_ratio": (0.1, 10.0)}, "S", 3.0,
    "thermal-barrier plugs only shown at GAMMA-10/TMX-U scale; flagged when the plug potential or density "
    "is far from the MINIMARS point (132 kV)")
_E_PLUG_BEAM = 200.0     # keV


def _cfp_state(p, Te, Ti, fuel):
    """mirror._cf_state with the ion barrier raised by the plug: E_bar = E_c + X_p Te, split ambipolarly.
    The rotation speed u is the parameter; the drive voltage follows as V = u w B."""
    Bm, Rm = p["B_mid"], p["R_m"]
    r_in, w, L = p["r_in"], p["w"], p["L"]
    n_e = p["n20"] * 1e20
    Zeff = p.get("Zeff", 1.5)
    fp = ph.fuel_power(fuel, n_e, Ti, f_He=0.0, Zimp=8, Zeff=Zeff)
    A = float(np.asarray(fp["A_mean"]).ravel()[0])
    m_i = A * ph.AMU
    n_i = n_e
    V = math.pi * ((r_in + w) ** 2 - r_in ** 2) * L
    u = p["u6"] * 1e6
    E_c = 0.5 * m_i * u * u * (1 - 1 / Rm) / KEV
    E_p = p.get("X_p", 0.0) * Te
    lnL = ph.lnlambda(n_e, Te)
    t_ii = ph.tau_ii(n_i, Ti, A=A, lnL=lnL)
    t_ee = ph.tau_ee(n_e, Te, lnL=lnL)
    Xe, Xi = mr._ambipolar_split(E_c + E_p + 0 * Te * Ti, Te, Ti, t_ee, t_ii, Rm)
    tau = mr._pastukhov(Xi, t_ii, Rm)
    Gam = n_i * V / tau
    Qpi = Gam * (Xi + 1) * Ti * KEV
    Qpe = Gam * (Xe + 1) * Te * KEV
    Om = ph.E_CH * Bm / m_i
    eta = 0.3 * n_i * Ti * KEV / (Om ** 2 * t_ii)
    P_visc = mr.C_VISC * eta * (u / w) ** 2 * V
    rho2 = Ti * KEV / m_i / Om ** 2
    Qperp = mr.C_PERP * n_i * Ti * KEV * V * 2 * rho2 / t_ii / (w / 2) ** 2
    p_ie = ph.p_ie(n_e, Te, Ti, fp["ions"]) * V
    P_br = ph.brems(n_e, Te, fp["Zeff"]) * V
    return dict(fp=fp, A=A, m_i=m_i, V=V, u=u, E_c=E_c, Xe=Xe, Xi=Xi, tau=tau, Gam=Gam, Qpi=Qpi, Qpe=Qpe,
                P_visc=P_visc, Qperp=Qperp, p_ie=p_ie, P_br=P_br, t_ii=t_ii, Zeff=fp["Zeff"])


def _log_cross(r, Tg):
    """Hottest +->- crossing of r on the log grid Tg, or None."""
    s = np.where((r[:-1] > 0) & (r[1:] <= 0))[0]
    if not len(s):
        return None, None
    j = s[-1]
    wgt = r[j] / (r[j] - r[j + 1])
    return math.exp((1 - wgt) * math.log(Tg[j]) + wgt * math.log(Tg[j + 1])), j


def _cfp_solve(p, fuel):
    """Same two-temperature solve as mirror._cf_solve on the plugged state."""
    Rm, Bm, w, r_in = p["R_m"], p["B_mid"], p["w"], p["r_in"]
    E_a = {"DT": 3.5, "DDcat": 3.0, "DHe3": 3.6, "pB11": 2.9}[fuel] * ph.MEV
    rho_a = math.sqrt(2 * 4 * ph.AMU * E_a) / (2 * ph.E_CH * Bm)
    f_a = math.sqrt(1 - 1 / Rm) * max(0.0, 1 - rho_a / (r_in + w))

    def resid(Te, Ti):
        s = _cfp_state(p, Te, Ti, fuel)
        P_a = f_a * s["fp"]["p_ch"] * s["V"]
        ri = s["P_visc"] - s["p_ie"] - s["Qpi"] - s["Qperp"]
        re = P_a + s["p_ie"] - s["Qpe"] - s["P_br"]
        return ri, re

    Tg = np.exp(np.linspace(math.log(0.05), math.log(300.0), 64))
    TE, TI = np.meshgrid(Tg, Tg, indexing="ij")
    ri, _ = resid(TE, TI)
    Ti_star = np.full(len(Tg), np.nan)
    for k in range(len(Tg)):
        T, _j = _log_cross(ri[k], Tg)
        if T is not None:
            Ti_star[k] = T
    ok = ~np.isnan(Ti_star)
    if not ok.any():
        raise ValueError("no ion power balance")
    Te_ok = Tg[ok]
    _, re1 = resid(Te_ok, Ti_star[ok])
    Te, j = _log_cross(re1, Te_ok)
    if Te is None:
        raise ValueError("no electron power balance")
    Tg2 = np.exp(np.linspace(math.log(Ti_star[ok][j]) - 0.4, math.log(Ti_star[ok][j + 1]) + 0.4, 80))
    r2, _ = resid(np.full_like(Tg2, Te), Tg2)
    Ti, _k = _log_cross(r2, Tg2)
    if Ti is None:
        Ti = float(Ti_star[ok][j])
    return Te, Ti, f_a, rho_a


def model_cf_tandem(p, ctx):
    fuel = p["fuel"]
    Bm, Rm, r_in, w, L, X_p = p["B_mid"], p["R_m"], p["r_in"], p["w"], p["L"], p["X_p"]
    V_MV = p["u6"] * w * Bm                                # drive voltage across the annulus, MV
    Te, Ti, f_a, rho_a = _cfp_solve(p, fuel)
    s = {k: (float(np.asarray(v).ravel()[0]) if k != "fp" else v)
         for k, v in _cfp_state(p, np.array([Te]), np.array([Ti]), fuel).items()}
    fp = s["fp"]
    ctx.use(mr.S_ALPHA, 1.0)
    ph.check_rates(ctx, fuel, Ti)
    V = s["V"]
    n_e = p["n20"] * 1e20
    P_fus = float(np.asarray(fp["p_fus"]).ravel()[0]) * V * MW
    P_ch = float(np.asarray(fp["p_ch"]).ravel()[0]) * V * MW
    P_n = P_fus - P_ch
    if not P_fus > 0:
        raise ValueError("no fusion power")
    ctx.use(mr.S_PAST, 1.0, X=s["Xi"])
    ctx.use(S_PLUG_COMPAT, 1.0, X_p=X_p)
    P_visc = ctx.use(mr.S_CF_VISC, s["P_visc"]) * MW
    Qperp = ctx.use(mr.S_CF_PERP, s["Qperp"]) * MW
    P_br = ctx.use(ph.S_BREMS, s["P_br"] * MW, Te_keV=Te)
    P_syn = 0.0
    if Te >= 1.0:
        P_syn = ctx.use(ph.S_SYN_LIN, float(ph.synchrotron(L / (2 * math.pi), w / 2, 1.0, Bm, n_e, Te,
                                                           an=0.0, aT=0.0)), Te0_keV=Te) * MW
    x = p.get("x_exh", 1.0)
    P_par = s["Gam"] * s["m_i"] * s["u"] ** 2 * x * MW
    P_cx = 0.25 * P_visc
    # plugs: MINIMARS-scaled NBI + ECRH power at potential X_p Te over the annulus area
    A_mid = math.pi * ((r_in + w) ** 2 - r_in ** 2)
    phi_p = X_p * Te                                       # kV
    P_plug = ctx.use(S_PLUG_POWER, mr._MM["P"] * (n_e / mr._MM["n"]) ** 2 * (A_mid / (math.pi * mr._MM["a"] ** 2))
                     * (Bm / mr._MM["B"]) * (phi_p / mr._MM["phi"]),
                     phi_ratio=phi_p / mr._MM["phi"], n_ratio=n_e / mr._MM["n"])
    P_plug_nbi, P_plug_ec = 0.196 * P_plug, 0.804 * P_plug
    P_spin = ctx.use(S_PLUG_SPIN, P_plug_nbi / (_E_PLUG_BEAM * KEV) * s["m_i"] * s["u"] ** 2,
                     spin_over_beam=s["m_i"] * s["u"] ** 2 / (_E_PLUG_BEAM * KEV))
    P_drive = P_visc + P_par + P_cx + P_spin
    P_endloss = (s["Qpi"] + s["Qpe"]) * MW + (1 - f_a) * P_ch
    q_end = (P_endloss + 0.5 * P_par + P_plug) / (2 * A_mid * x)
    ctx.margin("end_heat_flux", q_end / ctx.use(mr.S_CF_EXH, 10.0))

    cs = math.sqrt(Te * KEV / s["m_i"])
    mach = s["u"] / cs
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
    ctx.use(mr.S_TANDEM_MHD, 1.0)
    magnet = p.get("magnet", "hts")
    mr._coil_limit(ctx, magnet, Bm * Rm)

    r_w = r_in + w + 0.3 * w + 0.1
    L_plug = max(3.0, 0.1 * L)
    geom = Geometry("cylinder", r=r_w, L=L)
    f_n, wall = mr._finish(p, ctx, fuel, P_fus, P_n, V, geom)
    shield = 1.0 if f_n > 0.2 else 0.3
    kAm = (mr._coil_kAm(Bm, r_w + shield, L) + 2 * mr._coil_kAm(Bm, r_w + shield, L_plug)
           + 4 * mr._end_coil_kAm(Bm * Rm, r_w / math.sqrt(Rm) + shield))
    eta_d = ctx.use(mr.S_CF_DRIVE, 0.9)
    P_heat = P_drive + P_plug
    P_wp = P_drive / eta_d + P_plug_nbi / heat_wallplug("NBI") + P_plug_ec / heat_wallplug("ECRH")
    heating = {"ICRF": P_drive, "NBI": P_plug_nbi, "ECRH": P_plug_ec}
    d = Design(name=p.get("name", "cf_tandem"), geom=Geometry("cylinder", r=r_w, L=L + 2 * L_plug),
               P_fus=P_fus, P_heat=P_heat, f_n=f_n, eta_heat=P_heat / P_wp,
               heating={k: v / P_heat for k, v in heating.items() if v > 0},
               blanket="flibe" if f_n > 0.2 else "thin", magnet=magnet, B0=Bm, coil_kAm=kAm, fuel=fuel,
               **mr._dc(p, ctx, P_endloss - (1 - f_a) * P_ch + P_plug, P_ch, P_heat))
    W_th = 1.5 * n_e * (Te + Ti) * KEV * V
    loss = (s["Qpi"] + s["Qpe"]) * MW + Qperp + P_br + P_syn
    info = dict(P_fus=P_fus, P_n=P_n, P_ch=P_ch, Te=Te, Ti=Ti, V_MV=V_MV, Mach=mach, MachA=MA, beta=beta, u=s["u"],
                E_c_keV=s["E_c"], phi_plug_kV=phi_p, X_e=s["Xe"], X_i=s["Xi"], tau_p=s["tau"],
                Gamma=s["Gam"], P_visc=P_visc, P_drive_par=P_par, P_drive_cx=P_cx, P_plug=P_plug,
                P_plug_spin=P_spin, P_drive=P_drive, P_in=P_heat, P_alpha_heat=f_a * P_ch, P_brems=P_br,
                P_sync=P_syn, Q_perp_i=Qperp, W_th=W_th * MW, tau_E=W_th * MW / max(loss, 1e-12),
                Q_sci=P_fus / P_heat, eta_heat=P_heat / P_wp, q_end=q_end, rho_star=rho_i / w,
                wall_MWm2=wall, kAm=kAm, V_plasma=V)
    return d, info


PARAMS_CF_TANDEM = {k: v for k, v in mr.PARAMS_CF.items() if k != "V"}
PARAMS_CF_TANDEM["u6"] = Param(0.5, 8.0, log=True, doc="E x B rotation speed, 1e6 m/s (drive voltage V = u w B)")
PARAMS_CF_TANDEM["X_p"] = Param(0.0, 3.0, doc="plug ion-confining potential above the column, in units of Te")

DOC_CF_TANDEM = """Parents: centrifugal (supersonically rotating) mirror + tandem mirror (thermal-barrier potential plugs).
Mechanism: A rotating annular column holds ions by the centrifugal barrier E_c = 1/2 m u^2 (1 - 1/R_m); tandem-style plug cells at each end (sloshing NBI ions + ECRH) add an electrostatic barrier X_p Te on top, so ions see E_c + X_p Te (split ambipolarly with the electrons). The plug closes the residual end-loss channel that drains particles, heat and angular momentum.
Why it could beat its parents: The centrifugal mirror needs ~5 MV of drive voltage (insulator gate) to make E_c >> Ti; the plug supplies part of the barrier electrostatically so the same Pastukhov confinement comes at lower voltage and lower angular-momentum loss, while the plug power (scaling as n^2 phi) stays small at centrifugal-mirror densities - the tandem's main cost - and the rotation shear replaces the tandem's high-beta MHD anchors.
Least certain: whether a tandem plug potential can be formed and held at the ends of an isorotating, radially-driven column without shorting the drive field (inv_endplug_cf_plug_compat, trust S).

Built from mirror._cf_state/_cf_solve (barrier raised by X_p Te), mirror.S_PLUG-form plug power on the
annulus area, mirror.model_centrifugal's margins, plus plug spin-up drive power. Q_sci = P_fus / (drive + plug).
"""

# ================================================================ family 2: stellarator-linked mirror
S_LINK_PASS = scaling(
    "inv_endplug_link_pass_loss",
    "Share of fast ions scattered out of the mirror-cell loss cone that is lost promptly in the stellarator "
    "bends (the rest thermalise there and heat the warm plasma): 0.3",
    "INV_ENDPLUG_SFLM,INV_ENDPLUG_LAB", {"R_m": (1.5, 5.0), "iota": (0.5, 1.2)}, "S", 2.0,
    "citation unverified; passing-particle confinement in bends joined to straight mirror cells is not "
    "omnigenous in general (r1: Fenchel objection to bent QI chains)")
S_LINK_ISS04 = scaling(
    "inv_endplug_link_iss04",
    "Warm-plasma energy confinement of the whole racetrack (mirror cells + stellarator bends) by ISS04 "
    "with equivalent major radius L_tot/2pi and line-averaged field, multiplier 1.0",
    "ISS04,INV_ENDPLUG_SFLM,INV_ENDPLUG_LAB", {"frac_straight": (0.0, 0.5)}, "S", 2.5,
    "citation unverified; ISS04 was fitted to compact stellarators, not to devices with long straight "
    "axisymmetric sections; straight share above 0.5 is flagged")
S_LINK_BETA = scaling(
    "inv_endplug_link_cell_beta",
    "Mirror-cell beta (sloshing ions at their turning points + warm plasma) <= 0.3 so the cell diamagnetism "
    "does not spoil the linked stellarator equilibrium",
    "INV_ENDPLUG_LAB", {}, "S", 1.6, "half the GDT 0.6; no linked device has been run at any beta")
_GAP = st.GAP


def _link_state(p, T, fp_fn):
    """Warm plasma at T (array, Te = Ti) plus NBI fast ions in the two mirror cells."""
    B0, Rm, a, L_m, R_b = p["B0"], p["R_m"], p["a"], p["L_m"], p["R_b"]
    P_nbi, Eb, n_w = p["P_nbi"] * 1e6, p["E_b"], p["n_w"] * 1e20
    A = float(np.asarray(fp_fn(n_w, 10.0)["A_mean"]).ravel()[0])
    L_tot = 2 * L_m + 2 * math.pi * R_b
    V = math.pi * a * a * L_tot
    V_h = 0.5 * math.pi * a * a * (2 * L_m)          # sloshing ions near their turning points
    T = np.asarray(T, dtype=float)
    Ec = 14.8 * T * A / A ** (2 / 3)
    E_end = np.minimum(1.5 * T, 0.5 * Eb)
    N1, W1, fe, fi, fl = mr._fast_ion_table(Eb, Ec, E_end, math.log(Rm))
    lnL = ph.lnlambda(n_w, T)
    taus1 = 6.27e14 * A * (T * 1e3) ** 1.5 / lnL
    Gb = P_nbi / (Eb * KEV)
    K = Gb * N1 * taus1 / V_h
    n_h = 0.5 * (-n_w + np.sqrt(n_w * n_w + 4 * K))
    E_mean = W1 / N1
    n_e = n_w + n_h
    Tf = np.clip(2 / 3 * E_mean, 1.0, 1000.0)
    f_hot = 1 - (n_w / n_e) ** 2
    fp_h = fp_fn(n_e, Tf)
    fp_w = fp_fn(n_w, np.clip(T, 0.5, 1000.0))
    P_hot = fp_h["p_fus"] * f_hot * V_h
    P_fus = P_hot + fp_w["p_fus"] * V
    P_ch = fp_h["p_ch"] * f_hot * V_h + fp_w["p_ch"] * V
    n_avg = n_w + n_h * V_h / V
    return dict(T=T, n_h=n_h, n_e=n_e, n_avg=n_avg, E_mean=E_mean, fe=fe, fi=fi, fl=fl, Tf=Tf, P_fus=P_fus,
                P_hot=P_hot, P_ch=P_ch, V=V, V_h=V_h, A=A, L_tot=L_tot, taus=taus1 / n_e)


def model_linked(p, ctx):
    fuel = p["fuel"]
    B0, Rm, a, L_m, R_b = p["B0"], p["R_m"], p["a"], p["L_m"], p["R_b"]
    iota, f_ren = p.get("iota", 0.9), p.get("f_ren", 1.0)
    if R_b < a + _GAP + 0.5:
        raise ValueError("bend radius too small for plasma + blanket")
    P_nbi = p["P_nbi"]
    P_ecrh = p.get("f_ecrh", 0.0) * P_nbi
    Zeff = p.get("Zeff", 1.3)
    n_w = p["n_w"] * 1e20
    B_s = Rm * B0                                    # bend (and mirror-throat) field
    f_pl = ctx.use(S_LINK_PASS, 0.3, R_m=Rm, iota=iota)

    def fp_fn(n, T):
        return ph.fuel_power(fuel, n, T, f_He=0.0, Zimp=8, Zeff=Zeff)

    L_tot = 2 * L_m + 2 * math.pi * R_b
    R_eq = L_tot / (2 * math.pi)
    B_avg = (2 * L_m * B0 * (1 + Rm) / 2 + 2 * math.pi * R_b * B_s) / L_tot   # cells: mean of B0 and B_s
    E_a = {"DT": 3.5, "DDcat": 3.0, "DHe3": 3.6, "pB11": 2.9}[fuel] * ph.MEV
    rho_a = math.sqrt(2 * 4 * ph.AMU * E_a) / (2 * ph.E_CH * B0)
    f_lc = 1 - math.sqrt(1 - 1 / Rm)                 # alphas born into the loss cone enter the bends
    f_a = (1 - f_lc * f_pl) * max(0.0, 1 - rho_a / a)
    n19 = n_w / 1e19
    # sensitivity multiplier on the confinement scalings: it must reach the power balance itself,
    # not only the reported tau (skeptic review C, bug 2)
    m_tau = ctx.use(S_LINK_ISS04, ctx.use(st.S_ISS04, 1.0))
    C = st.tau_iss04(a, R_eq, 1.0, n19, B_avg, iota) * f_ren * m_tau   # tau = C P^-0.61 (s, MW)

    Tg = np.exp(np.linspace(math.log(0.05), math.log(300.0), 160))
    s = _link_state(p, Tg, fp_fn)
    W = 3 * n_w * Tg * KEV * s["V"] * MW             # warm plasma, MJ
    P_tr = (W / C) ** (1 / 0.39)
    P_br = 5.172e-37 * s["n_avg"] ** 2 * np.sqrt(Tg) * Zeff * s["V"] * MW
    P_in = (s["fe"] + s["fi"] + (1 - f_pl) * s["fl"]) * P_nbi + P_ecrh + f_a * s["P_ch"] * MW
    T, _j = _log_cross(P_in - P_tr - P_br, Tg)
    if T is None:
        raise ValueError("no warm-plasma power balance in 0.05-300 keV")
    s = {k: (float(np.asarray(v).ravel()[0]) if np.ndim(v) else float(v))
         for k, v in _link_state(p, np.array([T]), fp_fn).items()}
    V = s["V"]

    ctx.use(mr.S_FAST, 1.0, Eb_keV=p["E_b"])
    ph.check_rates(ctx, fuel, max(s["Tf"], 1.0))
    ph.check_rates(ctx, fuel, max(T, 1.0))
    P_fus = s["P_fus"] * MW
    P_hot = ctx.use(mr.S_FASTREACT, s["P_hot"] * MW)
    P_fus = P_fus - s["P_hot"] * MW + P_hot
    if not P_fus > 0:
        raise ValueError("no fusion power")
    P_ch = s["P_ch"] * MW * P_fus / (s["P_fus"] * MW)
    P_n = P_fus - P_ch
    ctx.use(mr.S_ALPHA, f_a)
    P_br, P_syn = mr._radiation(ctx, s["n_avg"], T, Zeff, B_avg, a, L_tot, V)
    P_br, P_syn = P_br * MW, P_syn * MW
    P_heat_in = (s["fe"] + s["fi"] + (1 - f_pl) * s["fl"]) * P_nbi + P_ecrh + f_a * P_ch
    W = 3 * n_w * T * KEV * V * MW
    P_loss = max(P_heat_in - P_br - P_syn, 1e-3)
    t0 = st.tau_iss04(a, R_eq, P_loss, n19, B_avg, iota)
    frac_straight = 2 * L_m / L_tot
    f_req = W / P_loss / (t0 * m_tau)               # renormalisation over the (pushed) scaling the balance needs (~f_ren)
    t = ctx.use(S_LINK_ISS04, ctx.use(st.S_ISS04, t0, f_ren=f_req, a_m=a, R_m=R_eq, B_T=B_avg, n19=n19),
                frac_straight=frac_straight)
    ctx.margin("confinement_fren", f_req / 1.2)   # 1.2: W7-X held 1.14 (peak 1.25)
    # exhaust: the warm plasma's loss power leaves through the bends' divertors; same P/R limit as the stellarator
    ctx.margin("divertor_Psep_R", P_loss / R_eq / ctx.use(st.S_PSEP_ST, 32.0))

    # limits: bend beta (stellarator), cell beta, fast-ion FLR, DCLC fill, Sudo density, radiation
    beta_s = 2 * MU0 * 2 * n_w * T * KEV / B_s ** 2
    ctx.margin("bend_beta", beta_s / ctx.use(st.S_BETA_ST, 0.05))
    B_t = min(2 * B0, B_s)
    p_hot = 2 / 3 * s["n_h"] * s["E_mean"] * KEV
    beta_c = 2 * MU0 * (p_hot / B_t ** 2 + 2 * s["n_e"] * T * KEV / B0 ** 2)
    ctx.margin("cell_beta", beta_c / ctx.use(S_LINK_BETA, 0.3))
    rho_h = math.sqrt(2 * s["A"] * ph.AMU * s["E_mean"] * KEV) / (ph.E_CH * B0)
    ctx.margin("fast_ion_flr", rho_h / a * ctx.use(mr.S_FLR, 2.0))
    ctx.margin("dclc_warm_fill", ctx.use(mr.S_DCLC, 0.05) * s["n_h"] / n_w)
    P_in_tot = P_nbi + P_ecrh + f_a * P_ch
    n_sudo = 0.25 * math.sqrt(P_in_tot * B_avg / (a ** 2 * R_eq))
    ctx.margin("sudo_density", p["n_w"] / ctx.use(st.S_SUDO, 2.0 * n_sudo))
    ctx.margin("radiation_collapse", (P_br + P_syn) / max(P_in_tot, 1e-6))
    magnet = p.get("magnet", "hts")
    mr._coil_limit(ctx, magnet, B_s * ctx.use(st.S_COIL_BPK, 2.0))
    ctx.margin("coil_gap", _GAP / ctx.use(st.S_COIL_GAP, 0.17 * R_b))

    r_w = 1.4 * a
    geom = Geometry("cylinder", r=r_w, L=L_tot)
    f_n, wall = mr._finish(p, ctx, fuel, P_fus, P_n, V, geom)
    # local wall load in the mirror cells, where the hot-ion fusion sits
    P_n_cell = (P_hot + (P_fus - P_hot) * 2 * L_m / L_tot) * (P_n / P_fus)
    wall_cell = P_n_cell / (2 * math.pi * r_w * 2 * L_m)
    ctx.margin("neutron_wall_load_cell", wall_cell / ctx.use(mr.S_WALL, 4.0))
    shield = 1.0 if f_n > 0.2 else 0.3
    kAm = (2 * mr._coil_kAm(B0, r_w + shield, L_m) + 4 * mr._end_coil_kAm(B_s, a / math.sqrt(Rm) * 1.4 + shield)
           + plant.tf_coil(R_b, a, 1.0, B_s, _GAP, _GAP)["kAm"] * ctx.use(st.S_COIL_LEN, 1.6))
    P_heat = P_nbi + P_ecrh
    # every magnetic family keeps at least 1 % of P_fus as heating for burn control
    ctx.margin("heating_floor", 0.01 * P_fus / max(P_heat, 1e-9))
    d = Design(name=p.get("name", "linked_mirror"), geom=geom, P_fus=P_fus, P_heat=P_heat, f_n=f_n,
               heating={"NBI": P_nbi / P_heat, "ECRH": P_ecrh / P_heat},
               blanket="flibe" if f_n > 0.2 else "thin", magnet=magnet, B0=B_s, coil_kAm=kAm, fuel=fuel,
               f_dc=0.0)
    info = dict(P_fus=P_fus, P_n=P_n, P_ch=P_ch, P_fus_hot=P_hot, Q_sci=P_fus / P_heat, T=T,
                E_mean=s["E_mean"], T_fast_eff=s["Tf"], n_hot=s["n_h"], n_warm=n_w, beta_bend=beta_s,
                beta_cell=beta_c, f_to_e=s["fe"], f_to_i=s["fi"], f_scatter=s["fl"], f_alpha=f_a,
                P_brems=P_br, P_sync=P_syn, W_MJ=W, tau_E=W / P_loss, tau_iss04=t, f_ren_req=f_req,
                L_tot=L_tot, R_eq=R_eq, B_avg=B_avg, B_bend=B_s, n_sudo=n_sudo, rho_fast=rho_h,
                wall_MWm2=wall, wall_cell_MWm2=wall_cell, kAm=kAm, V_plasma=V)
    return d, info


PARAMS_LINKED = {
    "fuel": Param(choices=ph.FUELS),
    "B0": Param(1.0, 6.0, doc="mirror-cell midplane field, T"),
    "R_m": Param(1.5, 5.0, doc="mirror ratio of the cells; the stellarator bends run at R_m B0"),
    "a": Param(0.3, 2.5, log=True, doc="plasma radius, m"),
    "L_m": Param(5.0, 100.0, log=True, doc="length of each of the two straight mirror cells, m"),
    "R_b": Param(4.0, 25.0, log=True, doc="radius of the stellarator bends, m"),
    "iota": Param(0.5, 1.2, doc="rotational transform of the bends"),
    "n_w": Param(0.1, 5.0, log=True, doc="warm (thermal) density, 1e20 m^-3"),
    "P_nbi": Param(1.0, 500.0, log=True, doc="absorbed NBI power into the cells, MW"),
    "E_b": Param(50.0, 1000.0, log=True, doc="beam energy, keV"),
    "f_ecrh": Param(0.0, 1.0, doc="ECRH power as a share of NBI"),
    "f_ren": Param(0.5, 1.3, doc="ISS04 renormalisation of the linked device"),
    "Zeff": Param(1.0, 2.0),
    "magnet": Param(choices=("hts", "lts")),
}

DOC_LINKED = """Parents: NBI sloshing-ion mirror (GDT/WHAM) + stellarator (QI/helias), linked as a racetrack (SFLM-style stellarator-mirror).
Mechanism: Two straight mirror cells with NBI sloshing ions are joined end to end by stellarator bends at the throat field R_m B0, so a particle scattered into a cell's loss cone passes into a closed stellarator flux surface instead of the end wall; the warm plasma and the scattered fast ions are held by stellarator transport (ISS04 on the whole racetrack).
Why it could beat its parents: The open mirror loses its whole loss-cone flux and needs R_m >~ 10 and huge end-loss power; here the loss cone feeds a confined volume, so low R_m (1.5-5) cells work, beam energy scattered out is recycled as heat, and the mirror cells add a dense hot-ion fusion source and a simple straight blanket section that a pure stellarator lacks.
Least certain: confinement of passing and scattered fast ions in bends joined to axisymmetric straight sections (inv_endplug_link_pass_loss, S, citation unverified) and whether ISS04 transfers to such a device (inv_endplug_link_iss04, S).

Built from mirror._fast_ion_table / the _mirror_state pattern for the cells, stellarator.tau_iss04 for the
warm balance, the stellarator beta / Sudo / coil limits for the bends and the mirror FLR / DCLC limits for
the cells. Q_sci = P_fus / (P_NBI + P_ECRH).
"""

FAMILIES = [
    Family("inv_endplug_cf_tandem", "Centrifugal mirror with tandem potential end plugs", model_cf_tandem,
           PARAMS_CF_TANDEM, {"fuel": "DT", "magnet": "hts"}, DOC_CF_TANDEM),
    Family("inv_endplug_linked_mirror", "Sloshing-ion mirror cells linked by stellarator bends", model_linked,
           PARAMS_LINKED, {"fuel": "DT", "magnet": "hts"}, DOC_LINKED),
]
