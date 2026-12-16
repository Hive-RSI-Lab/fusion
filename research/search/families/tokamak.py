"""Tokamak and spherical tokamak: steady state (bootstrap + current drive) or pulsed (inductive).

0-D with parabolic profiles. The plasma point is set by (R0, A, kappa, B0, q95, f_GW, <Te>,
heating); the model computes the fusion power, the radiation, the stored energy and the
confinement time the point *needs*, and reports the H98 factor that needs (H_req). IPB98 is
validated to H98 ~ 1 (benchmarks.md, "H98 above 1 leaves the validated scaling"), so a point
needing H_req > 1.05 is flagged and so speculative; above 1.6 it is infeasible.

Loss power used in tau_98 excludes all core radiation (f_rad = 1, Creely 2020 p.10 for SPARC).
"""
from __future__ import annotations

import math

import numpy as np

from .. import physics as ph
from ..ledger import Design, Geometry, BLANKETS, MAGNETS, MU0, CostAssumptions, PULSE
from ..scaling import scaling
from .base import Family, Param

S_IPB98 = scaling("ipb98y2", "IPB98(y,2) H-mode confinement: 0.0562 H Ip^.93 B^.15 P^-.69 n19^.41 M^.19 "
                  "R^1.97 eps^.58 kappa^.78", "IPB98",
                  {"H": (0.0, 1.05), "Ip_MA": (0.3, 20.0), "B_T": (0.5, 13.0), "n19": (1.5, 40.0),
                   "R_m": (0.6, 8.5), "eps": (0.15, 0.72), "kappa": (1.0, 2.2)}, "M", 1.15,
                  "RMS error 0.13 on the database; H > 1.05 needed = leaves the database")
S_Q95 = scaling("q95_uckan", "Plasma current from q95, shaping and aspect ratio (ITER guideline)", "UCKAN",
                {"eps": (0.15, 0.7), "kappa95": (1.0, 2.6)}, "M", 1.1)
S_GW = scaling("greenwald", "Density limit n_GW = Ip / (pi a^2), 1e20 m^-3", "GREENWALD",
               {}, "M", 1.2, "hard limit f_GW <= 1")
S_TROYON = scaling("beta_N_limit", "No-wall/with-wall beta limit: beta_N <= 3.5 at A >= 2.5, rising "
                   "linearly to 5.5 at A = 1.5 (spherical tokamak designs)", "TROYON,MENARD",
                   {"A": (1.5, 5.0)}, "M", 1.15, "ST part (A < 2.5) is design-study level")
S_TROYON_ST = scaling("beta_N_limit_ST", "ST beta_N above 3.5 (NSTX-scale experiments, ST pilot designs)",
                      "MENARD", {"A": (1.5, 2.5)}, "E", 1.25)
S_KAPPA = scaling("kappa_limit", "Vertical stability: kappa_sep <= 1.7 + 0.6/(A-1) (lab envelope over ITER 1.85 at A 3.1, "
                  "SPARC 1.97 at 3.25, ARC 1.84 at 2.9, NSTX-U ~2.8 at 1.5)", "LAB,MENARD", {"A": (1.4, 5.0)}, "E", 1.1)
S_BS = scaling("bootstrap", "Bootstrap fraction 0.6 sqrt(eps) beta_p (Wesson; 0.57 reproduces ARC V0's 0.63)",
               "BOOTSTRAP,ARC1", {"beta_p": (0.1, 3.0)}, "E", 1.3)
S_CD = scaling("cd_efficiency", "Current drive efficiency gamma = n20 I R / P, 0.3e20 A/W/m^2 default "
               "(ITER ECCD ~0.2, ARC LHCD claims ~0.5)", "ARC1,ITER,LAB", {"gamma": (0.1, 0.5)}, "E", 1.4)
S_PSEP = scaling("psep_over_R", "Divertor exhaust limit P_sep/R0 <= 32 MW/m, ARC's by-design value and the highest "
                 "in any published reactor design (ITER ~15, EU-DEMO 17; ASDEX Upgrade ~10 detached); core seeding "
                 "(c_W) is the swept way to radiate the rest", "ITER,ARC1,LAB", {}, "E", 1.3)
S_LH = scaling("lh_threshold", "H-mode access: P_sep >= P_LH = 0.0488 n20^0.717 B^0.803 S^0.941 MW (Martin 2008, "
               "deuterium) x 2/A_mean for the isotope; S = 4 pi^2 R0 a sqrt((1+kappa^2)/2)", "MARTIN",
               {}, "M", 1.3, "fitted up to JET size; ITER-scale use is the published extrapolation, so no range")
S_WALL = scaling("neutron_wall_load", "First-wall neutron load <= 4 MW/m^2 (blanket lifetime; ARC ~2.5)",
                 "ARC1,LAB", {}, "E", 1.3)
S_TF = scaling("tf_peak_field", "Peak field on the TF winding: <= 23 T HTS (ARC; 20 T TFMC tested), "
               "<= 13 T Nb3Sn", "ARC1,LAB", {}, "E", 1.1)
S_BUILD = scaling("radial_build", "Inboard build: TF leg thickness B_peak/(mu0 J), J 30 (HTS) / 20 (LTS) A/mm^2 "
                  "averaged over the leg incl. steel; pulsed machines need a CS inside it", "LAB", {}, "E", 1.3)
S_FLUX = scaling("cs_flux", "Pulse flux: Ip (L_p + 0.45 mu0 R0) + V_loop t_flat against a thick CS swinging "
                 "+-B_cs, 30 % from PF", "LAB,ITER", {}, "E", 1.3)
S_HE3 = scaling("he3_supply", "Helium-3 bought in reactor quantities at no cost: no such supply exists", "LAB",
                {}, "S", 3.0)


def ip_from_q95(a, R0, B0, q95, kappa95, delta95=0.4):
    eps = a / R0
    shape = (1 + kappa95 ** 2 * (1 + 2 * delta95 ** 2 - 1.2 * delta95 ** 3)) / 2
    return 5 * a ** 2 * B0 / (R0 * q95) * shape * (1.17 - 0.65 * eps) / (1 - eps ** 2) ** 2


def beta_n_max(A):
    return 3.5 if A >= 2.5 else 3.5 + 2.0 * (2.5 - A)


def tau98(Ip, B, P, n19, M, R, eps, kappa):
    return 0.0562 * Ip ** 0.93 * B ** 0.15 * P ** -0.69 * n19 ** 0.41 * M ** 0.19 * R ** 1.97 * eps ** 0.58 * kappa ** 0.78


def plasma(p, ctx):
    """The plasma point. Returns a dict of physics numbers (MW, m, s, keV, 1e20 m^-3)."""
    R0, A, kappa, B0 = p["R0"], p["A"], p["kappa"], p["B0"]
    a = R0 / A
    eps = 1 / A
    kappa95 = kappa / 1.1
    fuel = p.get("fuel", "DT")
    Ip = p.get("Ip") or ip_from_q95(a, R0, B0, p["q95"], kappa95)
    ctx.use(S_Q95, 1.0, eps=eps, kappa95=kappa95)
    nGW = Ip / (math.pi * a ** 2)
    n_avg = p.get("n_avg") or p["fGW"] * nGW            # 1e20
    fGW = n_avg / nGW
    ctx.margin("greenwald", fGW / ctx.use(S_GW, 1.0))
    nu_n, nu_T = p.get("nu_n", 1.3), p.get("nu_T", 2.0)
    ne = ph.profile(n_avg * 1e20, nu_n - 1)
    Te = ph.profile(p["T"], nu_T - 1)
    Ti = Te * p.get("ti_te", 1.0)
    fp = ph.fuel_power(fuel, ne, Ti, f_He=p.get("f_He", 0.05), Zimp=p.get("Zimp", 8), Zeff=p.get("Zeff", 1.6),
                       mix=p.get("mix", 1.0), spin=p.get("spin", False))
    ph.check_rates(ctx, fuel, float(Ti[0]))
    kappa_a = p.get("kappa_a") or 0.91 * kappa      # area elongation: ITER 1.70/1.85, SPARC 1.75/1.97, ARC 1.70/1.84
    V = 2 * math.pi ** 2 * R0 * a ** 2 * kappa_a
    MW = V / 1e6
    P_fus = ph.vol_avg(fp["p_fus"]) * MW
    P_n = ph.vol_avg(fp["p_n"]) * MW
    P_ch = P_fus - P_n
    W = 1.5 * ph.vol_avg(ne * Te + fp["n_i"] * Ti) * ph.KEV * V / 1e6          # MJ
    Zeff = fp["Zeff"]
    P_br = ctx.use(ph.S_BREMS, ph.vol_avg(ph.brems(ne, Te, Zeff)) * MW, Te_keV=float(Te[0]))
    P_line = ctx.use(ph.S_LINE, ph.vol_avg(ph.line_rad(ne, Te, p.get("c_W", 1e-5))) * MW, Te_keV=float(np.mean(Te)))
    P_syn = ctx.use(ph.S_SYN, float(ph.synchrotron(R0, a, kappa, B0, ne[0], Te[0], Rw=p.get("Rw", 0.6),
                                                   an=nu_n - 1, aT=nu_T - 1)) / 1e6,
                    Te0_keV=float(Te[0]), aspect=A)
    P_rad = P_br + P_line + P_syn
    # pressure, beta
    p_avg = W * 1e6 / 1.5 / V
    beta_t = 2 * MU0 * p_avg / B0 ** 2
    beta_N = 100 * beta_t * a * B0 / Ip
    bmax = ctx.use(S_TROYON, beta_n_max(A), A=A)
    if A < 2.5:
        bmax = 3.5 + (bmax - 3.5) * ctx.use(S_TROYON_ST, 1.0, A=A)
    ctx.margin("beta", beta_N / bmax)
    ctx.margin("vertical_stability", kappa / ctx.use(S_KAPPA, 1.7 + 0.6 / (A - 1), A=A))
    L_pol = 2 * math.pi * a * math.sqrt((1 + kappa ** 2) / 2)
    Bp = MU0 * Ip * 1e6 / L_pol
    beta_p = 2 * MU0 * p_avg / Bp ** 2
    f_bs = ctx.use(S_BS, 0.6 * math.sqrt(eps) * beta_p, beta_p=beta_p)
    # current drive or inductive flux
    mode = p.get("mode", "steady")
    T_eff = 1.3 * p["T"]
    lnL = 17.0
    eta = 1.65e-9 * Zeff * lnL / T_eff ** 1.5 / (1 - math.sqrt(eps)) ** 2     # neoclassical, Ohm m
    if mode == "steady":
        gamma = p.get("gamma_cd", 0.3)
        P_cd = ctx.use(S_CD, max(0.0, 1 - f_bs) * Ip * n_avg * R0 / gamma, gamma=gamma)
        P_ohm = 0.0
        ctx.margin("bootstrap_overdrive", f_bs)
    else:
        P_cd = 0.0
        V_loop = eta * Ip * 1e6 * max(0.0, 1 - min(f_bs, 1.0)) / (math.pi * a ** 2 * kappa) * 2 * math.pi * R0
        P_ohm = V_loop * Ip
    P_aux = max(P_cd, p.get("paux_frac", 0.03) * P_fus)
    if p.get("P_aux") is not None:
        P_aux = p["P_aux"]
    P_in = P_ch + P_aux + P_ohm
    # hot-ion mode: the ions must be heated faster than they give energy to the electrons. Alpha power
    # goes mostly to electrons (Stix split); heating is credited wholly to the ions (generous).
    if p.get("ti_te", 1.0) > 1.0:
        P_ie = ph.vol_avg(ph.p_ie(ne, Te, Ti, fp["ions"])) * MW
        Te_n = ph.vol_avg(ne * Te) / ph.vol_avg(ne)
        f_i = ctx.use(ph.S_ALPHA_ION, ph.alpha_ion_fraction(ne, Te_n, fp["ions"]), Te_keV=Te_n)
        ctx.margin("ion_heating_balance", P_ie / max(f_i * P_ch + P_aux, 1e-6))
    ctx.margin("radiation_collapse", P_rad / P_in)
    P_loss = max(P_in - P_rad, 1e-3)
    tau_req = W / P_loss
    n19 = float(np.mean(ne)) / 1e19                     # line average
    t98_0 = tau98(Ip, B0, P_loss, n19, fp["A_mean"], R0, eps, kappa_a)
    t98 = ctx.use(S_IPB98, t98_0, H=tau_req / t98_0, Ip_MA=Ip, B_T=B0, n19=n19, R_m=R0, eps=eps,
                  kappa=kappa_a)
    H = tau_req / t98
    ctx.margin("confinement_H", H / 1.2)   # 1.2: about the best H98 held in good shots; above 1.05 is flagged
    P_sep = P_loss
    ctx.margin("divertor_Psep_R", P_sep / R0 / ctx.use(S_PSEP, 32.0))
    # IPB98 holds only in H-mode: the power crossing the separatrix must stay above the L-H threshold
    S_plasma = 4 * math.pi ** 2 * R0 * a * math.sqrt((1 + kappa ** 2) / 2)
    P_LH = ctx.use(S_LH, 0.0488 * (n19 / 10) ** 0.717 * B0 ** 0.803 * S_plasma ** 0.941 * 2 / fp["A_mean"])
    ctx.margin("LH_threshold", P_LH / P_sep)
    return dict(Ip=Ip, a=a, V=V, n_avg=n_avg, fGW=fGW, T=p["T"], Ti0=float(Ti[0]), Te0=float(Te[0]),
                P_fus=P_fus, P_n=P_n, P_ch=P_ch, W=W, Zeff=Zeff, P_brems=P_br, P_line=P_line, P_sync=P_syn,
                P_rad=P_rad, beta_N=beta_N, beta_p=beta_p, f_bs=f_bs, P_cd=P_cd, P_ohm=P_ohm, P_aux=P_aux,
                P_loss=P_loss, P_LH=P_LH, tau_E=tau_req, H_req=H, eta=eta, Q_sci=P_fus / max(P_aux + P_ohm, 1e-6),
                nTtau=n_avg * p["T"] * tau_req)


def model(p, ctx):
    pl = plasma(p, ctx)
    R0, A, kappa, B0 = p["R0"], p["A"], p["kappa"], p["B0"]
    a = pl["a"]
    fuel = p.get("fuel", "DT")
    geom = Geometry("torus", R0=R0, a=a, kappa=kappa)
    f_n = pl["P_n"] / pl["P_fus"]
    blanket = "flibe" if f_n > 0.2 else "thin"
    wall = pl["P_n"] / geom.surface(0.0)
    ctx.margin("neutron_wall_load", wall / ctx.use(S_WALL, 4.0))
    magnet = p.get("magnet", "hts")
    ca = CostAssumptions()
    R1 = R0 - a - p.get("d_in", ca.d_in)
    if R1 <= 0.05:
        raise ValueError("geometry: no room for the inboard build (R0 - a - d_in <= 0)")
    B_peak = B0 * R0 / R1 if R1 > 0 else math.inf
    ctx.margin("tf_peak_field", B_peak / ctx.use(S_TF, 23.0 if magnet == "hts" else 13.0))
    J = ctx.use(S_BUILD, 30e6 if magnet == "hts" else 20e6)
    t_tf = B_peak / (MU0 * J)
    r_cs = R1 - t_tf - 0.1
    mode = p.get("mode", "steady")
    t_flat = None
    if mode == "steady":
        ctx.margin("radial_build", 0.3 / r_cs if r_cs > 0 else 99.0)
    else:
        t_flat = p.get("t_flat", 1800.0)
        Ip = pl["Ip"] * 1e6
        L_p = MU0 * R0 * (math.log(8 * R0 / (a * math.sqrt(kappa))) - 2 + 0.4)
        V_loop = pl["P_ohm"] / pl["Ip"]
        psi_need = Ip * (L_p + 0.45 * MU0 * R0) + V_loop * t_flat
        B_cs = 18.0 if magnet == "hts" else 13.0
        psi_av = 2 * B_cs * math.pi * 0.52 * max(r_cs, 0.0) ** 2 * 1.3
        psi_av = ctx.use(S_FLUX, psi_av)
        ctx.margin("cs_flux", psi_need / psi_av if psi_av > 0 else 99.0)
        pl["psi_need"], pl["psi_av"] = psi_need, psi_av
    if fuel == "DHe3":
        ctx.use(S_HE3, 1.0)
    if pl["P_cd"] > 0 and pl["P_aux"] > 0:
        share = min(pl["P_cd"] / pl["P_aux"], 1.0)
        heating = {"LHCD": share, "ICRF": 1 - share} if share < 1 else {"LHCD": 1.0}
    else:
        heating = {"ICRF": 1.0}
    heating = p.get("heating", heating)      # calibrate.py pins a reference machine's own mix; never swept
    d = Design(name=p.get("name", "tokamak"), geom=geom, P_fus=pl["P_fus"], P_heat=pl["P_aux"], f_n=f_n,
               heating=heating, blanket=blanket, magnet=magnet, B0=B0, fuel=fuel,
               P_extra={"ohmic": pl["P_ohm"] / 0.9} if pl["P_ohm"] > 0 else {},
               t_flat=t_flat, t_dwell=p.get("t_dwell", PULSE["t_dwell"]) if t_flat else 0.0,
               t_ramp_up=PULSE["t_ramp_up"] if t_flat else 0.0, t_ramp_down=PULSE["t_ramp_down"] if t_flat else 0.0,
               f_dc=p.get("f_dc", 0.0))
    pl.update(B_peak=B_peak, wall_load=wall, t_tf=t_tf, r_cs=r_cs)
    return d, pl


PARAMS = {
    "R0": Param(1.5, 8.5, log=True, doc="major radius, m (8.5: IPB98's database edge)"),
    "A": Param(1.5, 4.5, doc="aspect ratio"),
    "kappa": Param(1.5, 3.0, doc="separatrix elongation"),
    "B0": Param(3.0, 13.0, doc="field on axis, T"),
    "q95": Param(3.0, 8.0),
    "fGW": Param(0.4, 1.0, doc="Greenwald fraction"),
    "T": Param(5.0, 30.0, doc="volume-average electron temperature, keV"),
    "paux_frac": Param(0.01, 0.3, log=True, doc="heating floor as a share of P_fus"),
    "c_W": Param(1e-5, 3e-4, log=True, doc="tungsten-equivalent core radiator concentration (seeding)"),
    "mode": Param(choices=("steady", "pulsed")),
    "t_flat": Param(300.0, 7200.0, log=True, doc="pulsed flat-top, s"),
    "magnet": Param(choices=("hts", "lts")),
}

FAMILY = Family("tokamak", "Tokamak / spherical tokamak", model, PARAMS, {"fuel": "DT"}, __doc__)
