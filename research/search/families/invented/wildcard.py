"""Wildcard pairings: each family joins two parents where a part of one removes the limit that binds
the other.

inv_wildcard_bs_stellamak: steady tokamak x stellarator. The steady tokamak is held by the current
  it must drive (recirculating CD power, bootstrap_overdrive) and the pulsed one by its CS flux; a
  partial set of 3D coils supplies the transform the bootstrap current does not, so there is no
  current drive and no central solenoid. In return the bootstrap current carries part of the
  transform, so the confinement is partly tokamak-like rather than all-ISS04.
inv_wildcard_liquid_stell: stellarator x HYLIFE thick FLiBe pocket (from the liquid-wall IFE
  chamber). The best stellarator points are held by the 4 MW/m^2 neutron wall load; a flowing FLiBe
  curtain moves that to the IFE liquid-pocket limit, and the stellarator removes what binds the IFE
  parent (target gain, driver efficiency, rep rate).
"""
from __future__ import annotations

import math

import numpy as np

from ... import physics as ph
from ...ledger import Design, Geometry, MU0, CostAssumptions, plant
from ...scaling import scaling
from ...sources import SOURCES
from ..base import Family, Param
from .. import tokamak as tk
from .. import stellarator as st
from .. import pulsed as pu

SOURCES.setdefault("INV_WILDCARD_CTH", "Pandya M.D. et al., 'Low edge safety factor operation and passive "
                   "disruption avoidance in current carrying plasmas by the addition of stellarator rotational "
                   "transform', Phys. Plasmas 22 (2015) 110702 (citation unverified)")
SOURCES.setdefault("INV_WILDCARD_NCSX", "Zarnstorff M.C. et al., 'Physics of the compact advanced stellarator "
                   "NCSX', Plasma Phys. Control. Fusion 43 (2001) A237 (citation unverified)")
SOURCES.setdefault("INV_WILDCARD_APEX", "Abdou M.A. et al., 'On the exploration of innovative concepts for fusion "
                   "chamber technology' (APEX), Fusion Eng. Des. 54 (2001) 181-247")

# ---------------------------------------------------------------- scalings: bootstrap stellamak
S_FEXT_MIN = scaling(
    "inv_wildcard_fext_floor", "Disruption immunity needs >= 15 % of the edge transform from external 3D coils "
    "(CTH: disruptions suppressed above a vacuum-transform share of roughly 0.1-0.15)", "INV_WILDCARD_CTH",
    {}, "S", 1.5, "citation unverified; small device, ohmic plasmas, never shown at reactor beta")
S_BETA_EQ = scaling(
    "inv_wildcard_beta_equiv_current", "Troyon beta_N limit applied with the equivalent current (the current "
    "that would give the same q95), i.e. the limit follows the total transform, not the plasma current",
    "TROYON,INV_WILDCARD_NCSX", {"f_ext": (0.0, 0.5)}, "S", 1.4,
    "no device has measured a beta limit with a mixed transform at these values")
S_CONF_BLEND = scaling(
    "inv_wildcard_conf_blend", "Confinement of a mixed-transform torus: (1 - f_ext) tau_IPB98(I_eq) + f_ext "
    "tau_ISS04(iota_eq); each share of the transform confines like the machine it comes from",
    "IPB98,ISS04,INV_WILDCARD_NCSX", {"f_ext": (0.1, 0.5)}, "S", 1.6,
    "an interpolation, no fit: no hybrid has an H-mode confinement database")
S_COIL_BLEND = scaling(
    "inv_wildcard_coil_blend", "3D coil cost and coil-plasma gap rise linearly with f_ext from a planar TF set "
    "(f_ext 0) to a full modular stellarator set (f_ext 1: 1.6x conductor, gap <= 0.17 R0)",
    "ARIESCS,INV_WILDCARD_NCSX", {"f_ext": (0.0, 1.0)}, "S", 1.4, "linear interpolation between two design points")

# ---------------------------------------------------------------- scalings: liquid-pocket stellarator
S_LIQ3D = scaling(
    "inv_wildcard_liquid_3d", "A thick FLiBe curtain (~0.5 m) can be made to follow a twisted stellarator first "
    "wall in a 3-12 T field with the same shielding as an IFE jet pocket; it needs ~0.2 m more coil gap for "
    "nozzles and the free surface", "HYLIFE,INV_WILDCARD_APEX", {"B_T": (0.0, 12.0)}, "S", 2.0,
    "liquid walls have only been designed for IFE chambers and axisymmetric (APEX) geometry")
S_SURF = scaling(
    "inv_wildcard_flibe_surface_heat", "Free-surface FLiBe takes <= 2 MW/m^2 of surface (radiated) heat before "
    "evaporation fouls the edge plasma (APEX free-surface limits)", "INV_WILDCARD_APEX",
    {"B_T": (0.0, 12.0)}, "S", 2.0,
    "citation unverified: the 2 MW/m^2 figure is not traceable to a specific APEX table; free-surface "
    "flow under strong field (MHD drag) is outside the APEX designs")
S_PUMP = scaling(
    "inv_wildcard_liquid_pump", "FLiBe pumping: flow carries the wall heat at dT 100 K, head rho(v^2/2 + g h) "
    "plus MHD drag sigma v B^2 L (sigma 150 S/m, v 10 m/s, L = pi a + 2 m), pump efficiency 0.8",
    "HYLIFE,LAB", {}, "S", 3.0, "MHD drag on a free FLiBe jet across a 3D field is an estimate")


# ================================================================ family 1: bootstrap-only stellamak
def _stellamak_plasma(p, ctx):
    R0, A, kappa, B0, q95 = p["R0"], p["A"], p["kappa"], p["B0"], p["q95"]
    a = R0 / A
    eps = 1 / A
    kappa95 = kappa / 1.1
    fuel = p.get("fuel", "DT")
    I_eq = tk.ip_from_q95(a, R0, B0, q95, kappa95)          # current giving the same total edge transform
    ctx.use(tk.S_Q95, 1.0, eps=eps, kappa95=kappa95)
    n_avg = p["fGW"] * I_eq / (math.pi * a ** 2)            # density quoted against the equivalent current
    nu_n, nu_T = p.get("nu_n", 1.3), p.get("nu_T", 2.0)
    ne = ph.profile(n_avg * 1e20, nu_n - 1)
    Te = ph.profile(p["T"], nu_T - 1)
    Ti = Te * p.get("ti_te", 1.0)
    fp = ph.fuel_power(fuel, ne, Ti, f_He=p.get("f_He", 0.05), Zimp=p.get("Zimp", 8), Zeff=p.get("Zeff", 1.6),
                       mix=p.get("mix", 1.0), spin=p.get("spin", False))
    ph.check_rates(ctx, fuel, float(Ti[0]))
    kappa_a = 0.91 * kappa
    V = 2 * math.pi ** 2 * R0 * a ** 2 * kappa_a
    MW = V / 1e6
    P_fus = ph.vol_avg(fp["p_fus"]) * MW
    P_n = ph.vol_avg(fp["p_n"]) * MW
    P_ch = P_fus - P_n
    W = 1.5 * ph.vol_avg(ne * Te + fp["n_i"] * Ti) * ph.KEV * V / 1e6
    Zeff = fp["Zeff"]
    P_br = ctx.use(ph.S_BREMS, ph.vol_avg(ph.brems(ne, Te, Zeff)) * MW, Te_keV=float(Te[0]))
    P_line = ctx.use(ph.S_LINE, ph.vol_avg(ph.line_rad(ne, Te, p.get("c_W", 1e-5))) * MW, Te_keV=float(np.mean(Te)))
    P_syn = ctx.use(ph.S_SYN, float(ph.synchrotron(R0, a, kappa, B0, ne[0], Te[0], Rw=p.get("Rw", 0.6),
                                                   an=nu_n - 1, aT=nu_T - 1)) / 1e6,
                    Te0_keV=float(Te[0]), aspect=A)
    P_rad = P_br + P_line + P_syn
    p_avg = W * 1e6 / 1.5 / V
    beta_t = 2 * MU0 * p_avg / B0 ** 2
    # bootstrap current with the total poloidal field: its share of the transform
    L_pol = 2 * math.pi * a * math.sqrt((1 + kappa ** 2) / 2)
    Bp_eq = MU0 * I_eq * 1e6 / L_pol
    beta_p = 2 * MU0 * p_avg / Bp_eq ** 2
    f_bs = ctx.use(tk.S_BS, 0.6 * math.sqrt(eps) * beta_p, beta_p=beta_p)
    f_ext = 1.0 - f_bs                                       # the 3D coils make up the rest: no CD, no CS
    ctx.margin("external_transform_floor", ctx.use(S_FEXT_MIN, 0.15) / f_ext if f_ext > 1e-6 else 99.0)
    f_ext = min(max(f_ext, 1e-3), 1.0)
    I_pl = f_bs * I_eq
    beta_N = 100 * beta_t * a * B0 / I_eq
    bmax = ctx.use(S_BETA_EQ, ctx.use(tk.S_TROYON, tk.beta_n_max(A), A=A), f_ext=f_ext)
    ctx.margin("beta", beta_N / bmax)
    ctx.margin("vertical_stability", kappa / ctx.use(tk.S_KAPPA, 1.7 + 0.6 / (A - 1), A=A))
    P_aux = p.get("P_aux")
    if P_aux is None:
        P_aux = p.get("paux_frac", 0.02) * P_fus
    P_in = P_ch + P_aux
    ctx.margin("radiation_collapse", P_rad / max(P_in, 1e-6))
    P_loss = max(P_in - P_rad, 1e-3)
    # density: the better of Greenwald on the real plasma current and the stellarator (Sudo x2) limit
    n_gw = I_pl / (math.pi * a ** 2) * ctx.use(tk.S_GW, 1.0)
    n_sudo = ctx.use(st.S_SUDO, 2.0 * 0.25 * math.sqrt(P_in * B0 / (a ** 2 * R0)))
    ctx.margin("density_limit", n_avg / max(n_gw, n_sudo))
    tau_req = W / P_loss
    n19 = float(np.mean(ne)) / 1e19
    t98_0 = tk.tau98(I_eq, B0, P_loss, n19, fp["A_mean"], R0, eps, kappa_a)
    iota23 = 2.0 / q95                                       # q(2/3) ~ q95/2 for monotonic tokamak profiles
    tis_0 = st.tau_iss04(a, R0, P_loss, n19, B0, iota23)
    t98 = ctx.use(tk.S_IPB98, t98_0, H=tau_req / t98_0, Ip_MA=I_eq, B_T=B0, n19=n19, R_m=R0, eps=eps,
                  kappa=kappa_a)
    tis = ctx.use(st.S_ISS04, tis_0, f_ren=tau_req / tis_0, a_m=a, R_m=R0, B_T=B0, n19=n19)
    tau_hyb = ctx.use(S_CONF_BLEND, (1 - f_ext) * t98 + f_ext * tis, f_ext=f_ext)
    H = tau_req / tau_hyb
    ctx.margin("confinement_H", H / 1.2)   # 1.2: about the best H98 held in good shots; above 1.05 is flagged
    ctx.margin("divertor_Psep_R", P_loss / R0 / ctx.use(tk.S_PSEP, 32.0))
    return dict(a=a, V=V, I_eq=I_eq, I_plasma=I_pl, f_bs=f_bs, f_ext=f_ext, n_avg=n_avg, T=p["T"],
                Ti0=float(Ti[0]), Te0=float(Te[0]), P_fus=P_fus, P_n=P_n, P_ch=P_ch, W=W, Zeff=Zeff,
                P_brems=P_br, P_line=P_line, P_sync=P_syn, P_rad=P_rad, beta_t=beta_t, beta_N=beta_N,
                beta_p=beta_p, P_aux=P_aux, P_cd=0.0, P_loss=P_loss, tau_E=tau_req, tau98=t98, tau_iss04=tis,
                tau_hyb=tau_hyb, H_req=H, n_gw=n_gw, n_sudo=n_sudo, Q_sci=P_fus / max(P_aux, 1e-6),
                nTtau=n_avg * p["T"] * tau_req)


def stellamak_model(p, ctx):
    pl = _stellamak_plasma(p, ctx)
    R0, A, kappa, B0 = p["R0"], p["A"], p["kappa"], p["B0"]
    a = pl["a"]
    fuel = p.get("fuel", "DT")
    f_ext = pl["f_ext"]
    geom = Geometry("torus", R0=R0, a=a, kappa=kappa)
    f_n = pl["P_n"] / pl["P_fus"]
    wall = pl["P_n"] / geom.surface(0.0)
    ctx.margin("neutron_wall_load", wall / ctx.use(tk.S_WALL, 4.0))
    magnet = p.get("magnet", "hts")
    ca = CostAssumptions()
    R1 = R0 - a - ca.d_in
    if R1 <= 0.05:
        raise ValueError("geometry: no room for the inboard build (R0 - a - d_in <= 0)")
    B_peak = B0 * R0 / R1
    ctx.margin("tf_peak_field", B_peak / ctx.use(tk.S_TF, 23.0 if magnet == "hts" else 13.0))
    J = ctx.use(tk.S_BUILD, 30e6 if magnet == "hts" else 20e6)
    t_tf = B_peak / (MU0 * J)
    r_in = R1 - t_tf - 0.1
    ctx.margin("radial_build", 0.1 / r_in if r_in > 0 else 99.0)     # no CS: only a bucking post
    # 3D coils: conductor and coil gap between planar TF and a full modular set
    blend = ctx.use(S_COIL_BLEND, f_ext, f_ext=f_ext)
    ctx.margin("coil_gap_3d", blend * st.GAP / ctx.use(st.S_COIL_GAP, 0.17 * R0))
    tf = plant.tf_coil(R0, a, kappa, B0, ca.d_in, ca.d_out)
    kAm = tf["kAm"] * (1.0 + (ctx.use(st.S_COIL_LEN, 1.6) - 1.0) * blend)
    if fuel == "DHe3":
        ctx.use(tk.S_HE3, 1.0)
    d = Design(name=p.get("name", "bootstrap stellamak"), geom=geom, P_fus=pl["P_fus"], P_heat=pl["P_aux"],
               f_n=f_n, heating={"ECRH": 1.0}, blanket="flibe" if f_n > 0.2 else "thin", magnet=magnet, B0=B0,
               coil_kAm=kAm, f_pf=0.05, fuel=fuel, f_dc=p.get("f_dc", 0.0))
    pl.update(B_peak=B_peak, wall_load=wall, coil_kAm=kAm, r_in=r_in)
    return d, pl


STELLAMAK_PARAMS = {
    "R0": Param(3.0, 12.0, log=True, doc="major radius, m"),
    "A": Param(2.5, 5.0, doc="aspect ratio"),
    "kappa": Param(1.4, 2.2, doc="separatrix elongation"),
    "B0": Param(4.0, 12.0, doc="field on axis, T"),
    "q95": Param(3.0, 6.0, doc="edge safety factor from the total (bootstrap + 3D-coil) transform"),
    "fGW": Param(0.4, 1.5, doc="density over the Greenwald density of the equivalent current"),
    "T": Param(6.0, 25.0, doc="volume-average temperature, keV"),
    "paux_frac": Param(0.005, 0.1, log=True, doc="heating kept on for control, share of P_fus"),
    "magnet": Param(choices=("hts", "lts")),
}

STELLAMAK_DOC = """Parents: steady/pulsed tokamak (tokamak) x quasi-axisymmetric stellarator (stellarator)
Mechanism: Partial 3D coils supply exactly the share of the rotational transform that the bootstrap current does not, so the plasma current is 100 % bootstrap with no current drive and no central solenoid. The bootstrap current in turn carries the rest of the transform, so confinement is a blend of IPB98 and ISS04 instead of ISS04 alone.
Why it could beat its parents: the steady tokamak is bound by current-drive power and the pulsed one by CS flux and dwell; both vanish here. The stellarator is bound by ISS04 confinement and by a full set of twisted coils; here the bootstrap share confines like a tokamak and the coils are only partly 3D.
Least certain: the confinement and beta limit of a mixed-transform plasma (inv_wildcard_conf_blend, inv_wildcard_beta_equiv_current) have no database; disruption immunity at 15 % external transform is a small-device result.

The bootstrap fraction uses the tokamak bootstrap scaling with the poloidal field of the equivalent
current (the current giving the same q95). f_ext = 1 - f_bs is not a free knob: the 3D coils are
built to make up whatever the bootstrap does not. Density limit: the better of Greenwald on the real
plasma current and twice the Sudo limit. Fusion power from physics.fuel_power; Q_sci = P_fus/P_aux.
"""

# ================================================================ family 2: liquid-pocket stellarator
_FLIBE_RHO, _FLIBE_CP, _FLIBE_SIGMA = 1940.0, 2380.0, 150.0


def liquid_stell_model(p, ctx):
    p = dict(p)
    p.setdefault("Zeff", 1.8)          # F and Be from the FLiBe surface
    p.setdefault("Zimp", 9)
    pl = st.plasma(p, ctx)
    R0, B0 = p["R0"], p["B0"]
    a = pl["a"]
    fuel = p.get("fuel", "DT")
    geom = Geometry("torus", R0=R0, a=a, kappa=1.0)
    f_n = pl["P_n"] / pl["P_fus"]
    A_w = geom.surface(0.0)
    wall = pl["P_n"] / A_w
    adapt = ctx.use(S_LIQ3D, 1.0, B_T=B0)
    ctx.margin("neutron_wall_load", wall / (ctx.use(pu.S_WALL_LIQ, 20.0) * adapt))
    q_surf = pl["P_rad"] / A_w
    ctx.margin("liquid_surface_heat", q_surf / ctx.use(S_SURF, 2.0, B_T=B0))
    gap = st.GAP + 0.2
    magnet = p.get("magnet", "hts")
    B_peak = B0 * ctx.use(st.S_COIL_BPK, 2.0)
    ctx.margin("coil_peak_field", B_peak / (23.0 if magnet == "hts" else 13.0))
    ctx.margin("coil_gap", gap / ctx.use(st.S_COIL_GAP, 0.17 * R0))
    tf = plant.tf_coil(R0, a, 1.0, B0, gap, gap)
    kAm = tf["kAm"] * ctx.use(st.S_COIL_LEN, 1.6)
    # FLiBe pumping power
    P_wall = 0.9 * pl["P_n"] + pl["P_rad"]
    mdot = P_wall * 1e6 / (_FLIBE_CP * 100.0)
    v, L = 10.0, math.pi * a + 2.0
    dp = _FLIBE_RHO * (0.5 * v ** 2 + 9.81 * (2 * a + 2.0)) + _FLIBE_SIGMA * v * B0 ** 2 * L
    P_pump = ctx.use(S_PUMP, mdot / _FLIBE_RHO * dp / 0.8 / 1e6)
    if fuel == "DHe3":
        ctx.use(st.S_HE3, 1.0)
    d = Design(name=p.get("name", "liquid-pocket stellarator"), geom=geom, P_fus=pl["P_fus"], P_heat=pl["P_aux"],
               f_n=f_n, heating={"ECRH": 1.0}, blanket="flibe", magnet=magnet, B0=B0, coil_kAm=kAm, f_pf=0.05,
               fuel=fuel, f_dc=p.get("f_dc", 0.0), P_extra={"flibe_pump": P_pump})
    pl.update(B_peak=B_peak, wall_load=wall, q_surf=q_surf, coil_kAm=kAm, P_pump=P_pump, gap=gap)
    return d, pl


LIQ_PARAMS = {
    "R0": Param(4.0, 25.0, log=True, doc="major radius, m"),
    "A": Param(4.0, 12.0, doc="aspect ratio R0/a"),
    "B0": Param(3.0, 11.5, doc="field on axis, T"),
    "iota": Param(0.5, 1.2, doc="rotational transform at r/a = 2/3"),
    "n_avg": Param(0.5, 6.0, log=True, doc="volume-average density, 1e20 m^-3"),
    "T": Param(4.0, 25.0, doc="volume-average temperature, keV"),
    "paux_frac": Param(0.005, 0.1, log=True, doc="ECRH kept on for control, share of P_fus"),
    "magnet": Param(choices=("hts", "lts")),
}

LIQ_DOC = """Parents: stellarator (stellarator) x HYLIFE-II thick FLiBe jet pocket (laser_icf liquid-wall chamber)
Mechanism: A ~0.5 m flowing FLiBe curtain lines the stellarator first wall, as the jets line an IFE chamber, so neutrons hit renewable liquid and the solid structure behind sees ~10x less. The steady, driverless stellarator in turn removes the IFE parent's binding limits (target gain, laser efficiency, rep rate, chamber clearing).
Why it could beat its parents: the stellarator's best points are held by the 4 MW/m^2 neutron wall load; raising it to the 20 MW/m^2 liquid-pocket limit lets the field rise to the coil-peak limit, and P_fus grows as B^4 at fixed beta against fixed site and coil loads. The IFE parent pays laser recirculation and target cost that a stellarator does not have.
Least certain: whether a thick FLiBe curtain can follow a twisted 3D wall in a 3-12 T field (inv_wildcard_liquid_3d), and the MHD drag that sets its pumping power.

Plasma: the stellarator family's plasma (ISS04, Sudo, 5 % beta), Zeff 1.8 and Z_imp 9 for fluorine
from the liquid surface. Extra checks: radiated heat on the free surface <= 2 MW/m^2, coil gap +0.2 m.
Fusion power from physics.fuel_power; Q_sci = P_fus/P_aux.
"""

FAMILIES = [
    Family("inv_wildcard_bs_stellamak", "Bootstrap-only stellamak (3D coils replace current drive and CS)",
           stellamak_model, STELLAMAK_PARAMS, {"fuel": "DT"}, STELLAMAK_DOC),
    Family("inv_wildcard_liquid_stell", "Stellarator with an IFE-style thick FLiBe pocket wall",
           liquid_stell_model, LIQ_PARAMS, {"fuel": "DT"}, LIQ_DOC),
]
