"""Stellarator: steady state, no plasma current, no current drive, no disruptions.

0-D with parabolic profiles, the same plasma bookkeeping as the tokamak family. The model
computes the fusion power, radiation and stored energy at (R0, A, B0, n, <T>), then the
confinement time the point *needs*, and reports the ISS04 renormalisation that needs (f_req).
ISS04 is fitted to W7-AS/LHD/... with f_ren ~ 1 for good-confinement configurations; W7-X held
f_ren 1.14 (peak 1.25) through a 1.9 s high-performance phase (BANNMANN2025, table 1). Anything
needing f_req > 1.15 has left what has been shown and is flagged speculative; above 1.6 it is
infeasible, the same ceiling as the tokamak's H98.

Engineering: the modular coils carry roughly twice the on-axis field at the winding, need about
1.6 times the conductor of a planar TF set of the same bore, and must sit a blanket-and-shield
distance from a twisted plasma, which current coil sets only do for coil gaps up to ~0.17 R0
(ARIES-CS 1.3 m at R0 7.75 m). All three are design-study numbers (trust E).
"""
from __future__ import annotations

import math

import numpy as np

from .. import physics as ph
from ..ledger import Design, Geometry, MU0, plant
from ..scaling import scaling
from ..sources import SOURCES
from .base import Family, Param

SOURCES.setdefault("ISS04", "Yamada H. et al., 'Characterization of energy confinement in net-current free plasmas "
                   "using the extended International Stellarator Database', Nucl. Fusion 45 (2005) 1684")
SOURCES.setdefault("SUDO", "Sudo S. et al., 'Scalings of energy confinement and density limit in stellarator/"
                   "heliotron devices', Nucl. Fusion 30 (1990) 11")
SOURCES.setdefault("BANNMANN2025", "Bannmann S. et al., 'Attaining tokamak level performance through plasma density "
                   "peaking in Wendelstein 7-X', IAEA FEC 2025 preprint IAEA-CN-392/3085, table 1 and table 2 "
                   "(https://conferences.iaea.org/event/392/papers/35682/files/13706-manuscript_preprint_bannmann.pdf)")
SOURCES.setdefault("ARIESCS", "Najmabadi F. et al., 'The ARIES-CS compact stellarator fusion power plant', "
                   "Fusion Sci. Technol. 54 (2008) 655")
SOURCES.setdefault("HELIAS", "Warmer F. et al., HELIAS 5-B systems studies, Fusion Eng. Des. (2015-2016)")

S_ISS04 = scaling("iss04", "ISS04 stellarator confinement: 0.134 f_ren a^2.28 R^0.64 P^-0.61 n19^0.54 B^0.84 "
                  "iota_2/3^0.41", "ISS04,BANNMANN2025",
                  {"f_ren": (0.0, 1.15), "a_m": (0.1, 2.0), "R_m": (0.5, 25.0), "B_T": (0.5, 6.0),
                   "n19": (0.5, 30.0)}, "M", 1.2,
                  "f_ren 1.14 (1.25 peak) is the best W7-X has held; database spans small machines only")
S_SUDO = scaling("sudo_density", "Stellarator density limit n_c = 0.25 sqrt(P B / (a^2 R)) 1e20 m^-3 "
                 "(radiative collapse; exceeded ~2x with pellets in LHD)", "SUDO",
                 {}, "M", 1.5, "soft limit")
S_BETA_ST = scaling("stell_beta", "Volume-average beta <= 5 % (W7-AS 3.4 %, LHD 5 % achieved, reactor designs 4-5 %)",
                    "ARIESCS,HELIAS", {}, "E", 1.25)
S_COIL_BPK = scaling("stell_coil_peak", "Modular coil peak field ~2.0 x B on axis (W7-X ~2.2, HELIAS 5-B ~2)",
                     "HELIAS,ARIESCS", {}, "E", 1.15)
S_COIL_LEN = scaling("stell_coil_conductor", "Modular-coil conductor ~1.6 x a planar TF set of the same bore",
                     "ARIESCS,LAB", {}, "E", 1.4)
S_COIL_GAP = scaling("stell_coil_gap", "Coil-plasma gap achievable with buildable coils <= 0.17 R0 "
                     "(ARIES-CS 1.3 m at 7.75 m)", "ARIESCS", {}, "E", 1.3)
S_PSEP_ST = scaling("stell_psep_over_R", "Island/divertor exhaust P_sep/R0 <= 32 MW/m: the tokamak ARC value borrowed; "
                    "no stellarator divertor has been designed for more (W7-X island divertor ~10 MW total)",
                    "ARC1,W7X,LAB", {}, "E", 1.5)
S_WALL = scaling("neutron_wall_load", "First-wall neutron load <= 4 MW/m^2 (blanket lifetime; ARC ~2.5)",
                 "ARC1,LAB", {}, "E", 1.3)
S_HE3 = scaling("he3_supply", "Helium-3 bought in reactor quantities at no cost: no such supply exists", "LAB",
                {}, "S", 3.0)

GAP = 1.2       # m blanket + shield between plasma and coil


def tau_iss04(a, R, P, n19, B, iota):
    return 0.134 * a ** 2.28 * R ** 0.64 * P ** -0.61 * n19 ** 0.54 * B ** 0.84 * iota ** 0.41


def plasma(p, ctx):
    R0, A, B0 = p["R0"], p["A"], p["B0"]
    a = R0 / A
    iota = p.get("iota", 0.9)
    fuel = p.get("fuel", "DT")
    n_avg = p["n_avg"]                                        # 1e20
    nu_n, nu_T = p.get("nu_n", 1.3), p.get("nu_T", 2.0)
    ne = ph.profile(n_avg * 1e20, nu_n - 1)
    Te = ph.profile(p["T"], nu_T - 1)
    Ti = Te * p.get("ti_te", 1.0)
    fp = ph.fuel_power(fuel, ne, Ti, f_He=p.get("f_He", 0.05), Zimp=p.get("Zimp", 8), Zeff=p.get("Zeff", 1.6),
                       mix=p.get("mix", 1.0), spin=p.get("spin", False))
    ph.check_rates(ctx, fuel, float(Ti[0]))
    V = 2 * math.pi ** 2 * R0 * a ** 2
    MW = V / 1e6
    P_fus = ph.vol_avg(fp["p_fus"]) * MW
    P_n = ph.vol_avg(fp["p_n"]) * MW
    P_ch = P_fus - P_n
    W = 1.5 * ph.vol_avg(ne * Te + fp["n_i"] * Ti) * ph.KEV * V / 1e6
    Zeff = fp["Zeff"]
    P_br = ctx.use(ph.S_BREMS, ph.vol_avg(ph.brems(ne, Te, Zeff)) * MW, Te_keV=float(Te[0]))
    P_line = ctx.use(ph.S_LINE, ph.vol_avg(ph.line_rad(ne, Te, p.get("c_W", 1e-5))) * MW, Te_keV=float(np.mean(Te)))
    P_syn = ctx.use(ph.S_SYN, float(ph.synchrotron(R0, a, 1.0, B0, ne[0], Te[0], Rw=p.get("Rw", 0.6),
                                                   an=nu_n - 1, aT=nu_T - 1)) / 1e6,
                    Te0_keV=float(Te[0]), aspect=min(A, 10.0))
    P_rad = P_br + P_line + P_syn
    p_avg = W * 1e6 / 1.5 / V
    beta = 2 * MU0 * p_avg / B0 ** 2
    ctx.margin("beta", beta / ctx.use(S_BETA_ST, 0.05))
    P_aux = p.get("P_aux")
    if P_aux is None:
        P_aux = p.get("paux_frac", 0.02) * P_fus
    P_in = P_ch + P_aux
    # hot-ion mode: the ions must be heated faster than they give energy to the electrons. Alpha power
    # goes mostly to electrons (Stix split); heating is credited wholly to the ions (generous).
    if p.get("ti_te", 1.0) > 1.0:
        P_ie = ph.vol_avg(ph.p_ie(ne, Te, Ti, fp["ions"])) * MW
        Te_n = ph.vol_avg(ne * Te) / ph.vol_avg(ne)
        f_i = ctx.use(ph.S_ALPHA_ION, ph.alpha_ion_fraction(ne, Te_n, fp["ions"]), Te_keV=Te_n)
        ctx.margin("ion_heating_balance", P_ie / max(f_i * P_ch + P_aux, 1e-6))
    ctx.margin("radiation_collapse", P_rad / max(P_in, 1e-6))
    P_loss = max(P_in - P_rad, 1e-3)
    ctx.margin("divertor_Psep_R", P_loss / R0 / ctx.use(S_PSEP_ST, 32.0))
    n_sudo = 0.25 * math.sqrt(P_in * B0 / (a ** 2 * R0))
    ctx.margin("sudo_density", n_avg / ctx.use(S_SUDO, 2.0 * n_sudo))   # 2x: pellet-fuelled LHD
    tau_req = W / P_loss
    n19 = float(np.mean(ne)) / 1e19
    t0 = tau_iss04(a, R0, P_loss, n19, B0, iota)
    t = ctx.use(S_ISS04, t0, f_ren=tau_req / t0, a_m=a, R_m=R0, B_T=B0, n19=n19)
    f_req = tau_req / t
    ctx.margin("confinement_fren", f_req / 1.2)   # 1.2: W7-X held 1.14 (peak 1.25)
    return dict(a=a, V=V, n_avg=n_avg, T=p["T"], Ti0=float(Ti[0]), Te0=float(Te[0]), P_fus=P_fus, P_n=P_n,
                P_ch=P_ch, W=W, Zeff=Zeff, P_brems=P_br, P_line=P_line, P_sync=P_syn, P_rad=P_rad,
                beta=beta, P_aux=P_aux, P_loss=P_loss, tau_E=tau_req, tau_iss04=t, f_ren_req=f_req,
                n_sudo=n_sudo, Q_sci=P_fus / max(P_aux, 1e-6), nTtau=n_avg * p["T"] * tau_req)


def model(p, ctx):
    pl = plasma(p, ctx)
    R0, A, B0 = p["R0"], p["A"], p["B0"]
    a = pl["a"]
    fuel = p.get("fuel", "DT")
    geom = Geometry("torus", R0=R0, a=a, kappa=1.0)
    f_n = pl["P_n"] / pl["P_fus"]
    blanket = "flibe" if f_n > 0.2 else "thin"
    wall = pl["P_n"] / geom.surface(0.0)
    ctx.margin("neutron_wall_load", wall / ctx.use(S_WALL, 4.0))
    magnet = p.get("magnet", "hts")
    B_peak = B0 * ctx.use(S_COIL_BPK, 2.0)
    ctx.margin("coil_peak_field", B_peak / (23.0 if magnet == "hts" else 13.0))
    ctx.margin("coil_gap", GAP / ctx.use(S_COIL_GAP, 0.17 * R0))
    tf = plant.tf_coil(R0, a, 1.0, B0, GAP, GAP)
    kAm = tf["kAm"] * ctx.use(S_COIL_LEN, 1.6)
    if fuel == "DHe3":
        ctx.use(S_HE3, 1.0)
    d = Design(name=p.get("name", "stellarator"), geom=geom, P_fus=pl["P_fus"], P_heat=pl["P_aux"], f_n=f_n,
               heating={"ECRH": 1.0}, blanket=blanket, magnet=magnet, B0=B0, coil_kAm=kAm, f_pf=0.05,
               fuel=fuel, f_dc=p.get("f_dc", 0.0))
    pl.update(B_peak=B_peak, wall_load=wall, coil_kAm=kAm)
    return d, pl


PARAMS = {
    "R0": Param(4.0, 25.0, log=True, doc="major radius, m"),
    "A": Param(4.0, 12.0, doc="aspect ratio R0/a (a = effective minor radius)"),
    "B0": Param(3.0, 11.0, doc="field on axis, T"),
    "iota": Param(0.5, 1.2, doc="rotational transform at r/a = 2/3"),
    "n_avg": Param(0.5, 5.0, log=True, doc="volume-average density, 1e20 m^-3"),
    "T": Param(4.0, 25.0, doc="volume-average temperature, keV"),
    "paux_frac": Param(0.01, 0.1, log=True, doc="ECRH kept on for control, share of P_fus (same floor as the tokamak)"),
    "c_W": Param(1e-5, 3e-4, log=True, doc="tungsten-equivalent core radiator concentration (seeding)"),
    "magnet": Param(choices=("hts", "lts")),
}

FAMILY = Family("stellarator", "Stellarator (quasi-isodynamic / helias class)", model, PARAMS, {"fuel": "DT"},
                __doc__)

# W7-X #20241204.072, FMM* configuration, high-performance phase (BANNMANN2025 tables 1 and 2):
# P_H = 3.4 MW NBI + 3.5 MW ECRH, a = 0.55 m, iota_2/3 = 0.94, tau_E = 260 ms, tau_ISS04 = 227 ms.
# R0 = 5.5 m and B0 = 2.5 T are W7-X's nominal values (not in the paper). The paper does not give
# the line density; 0.98e20 is the value at which ISS04 returns the paper's 227 ms, so this case
# checks the ISS04 implementation and the f_ren bookkeeping, not a density prediction.
# T is set so that the profile-integrated W matches tau_E * P_H = 1.79 MJ; the check is then that
# the model's required f_ren equals the paper's 1.14.
VALIDATION = [
    dict(name="W7-X #20241204.072 (stellarator)", family="stellarator", src="BANNMANN2025",
         params=dict(R0=5.5, A=10.0, B0=2.5, iota=0.94, n_avg=0.98, nu_n=1.0001, nu_T=2.0, T=1.15,
                     P_aux=6.9, fuel="DDcat", Zeff=1.3, Zimp=6, c_W=0.0, f_He=0.0, magnet="lts"),
         published={"tau_iss04": (0.227, 0.05), "f_ren_req": (1.14, 0.15)},
         note="ISS04 + f_ren bookkeeping check; density backed out from the paper's ISS04 value"),
]
