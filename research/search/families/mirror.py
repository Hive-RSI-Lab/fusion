"""Open-field-line families: simple mirror, tandem mirror, centrifugal mirror.

Reduced 0-D steady-state models. Each limit goes through `ctx.use` so sensitivity
multipliers act on it, and each hard limit is a `ctx.margin` (> 1 = broken).

mirror       axisymmetric mirror sustained by neutral beams (GDT / WHAM / BEAM style): sloshing
             fast ions slow down on a warm target plasma (Spitzer drag, critical energy) and are
             lost by pitch-angle scattering into the loss cone; the warm plasma leaks out
             gas-dynamically; Te follows from the warm-plasma power balance.
tandem       tandem mirror with thermal-barrier end plugs: central-cell ions held by the plug
             potential (Pastukhov), electrons by the ambipolar potential; the plug power is a
             recirculating load scaled from the MINIMARS design (speculative, trust S).
centrifugal  supersonically rotating mirror (MCTrans++ physics of Schwartz et al.): the E x B
             rotation adds a centrifugal barrier to the mirror; ambipolar split of the barrier
             between ions and electrons; viscous heating and lost angular momentum are the drive
             power drawn from the electrodes; Te and Ti from two power balances.
"""
from __future__ import annotations

import math

import numpy as np

from .. import physics as ph
from ..ledger import Design, Geometry, MU0
from ..scaling import scaling
from ..sources import SOURCES
from .base import Family, Param
from .tokamak import S_WALL, S_HE3

SOURCES.setdefault("BAGRYANSKY", "P.A. Bagryansky et al., Threefold increase of the bulk electron temperature "
                   "of plasma discharges in a magnetic mirror device, Phys. Rev. Lett. 114 (2015) 205001 "
                   "(GDT, Te ~0.9 keV with ECRH).")
SOURCES.setdefault("BRAGINSKII", "S.I. Braginskii, Transport processes in a plasma, Rev. Plasma Phys. 1 "
                   "(1965) 205: perpendicular viscosity and heat conduction.")

MW = 1e-6
KEV = ph.KEV

# ------------------------------------------------------------------ shared limits
S_BETA = scaling("mirror_beta", "Mirror beta limit (plasma pressure / midplane field pressure) <= 0.6, the GDT "
                 "value", "GDT", {}, "E", 1.3, "GDT reached 0.6 locally; reactor designs assume 0.5-0.8")
S_BCOIL = {
    "hts": scaling("mirror_coil_hts", "Peak mirror-coil field with REBCO <= 25 T (WHAM 17 T built, CFS TFMC 20 T)",
                   "WHAM,LAB", {}, "E", 1.2),
    "lts": scaling("mirror_coil_lts", "Peak mirror-coil field with Nb3Sn <= 13 T", "LAB", {}, "M", 1.1),
    "copper": scaling("mirror_coil_cu", "Peak field of a water-cooled copper mirror coil <= 20 T", "LAB", {}, "E", 1.2),
}
S_ALPHA = scaling("mirror_alpha_conf", "Alpha heating retained in a mirror: outside the loss cone, "
                  "sqrt(1 - 1/R_m), minus the share whose gyro-orbit leaves the plasma, (1 - rho/a)",
                  "LAB", {}, "E", 1.3)
S_PAST = scaling("pastukhov", "Pastukhov confinement time in an electrostatic + magnetic well: "
                 "tau = sqrt(pi)/2 tau_c G(R) X e^X / (1 + 1/(2X))", "PASTUKHOV",
                 {"X": (1.0, 15.0)}, "M", 1.5, "below X ~1 the asymptotic form fails")


def _pastukhov(X, tau_c, R):
    X = np.maximum(X, 1e-3)
    G = 0.5 * (2 * R + 1) / (2 * R) * np.log(4 * R + 2)
    return math.sqrt(math.pi) / 2 * tau_c * G * X * np.exp(np.minimum(X, 60.0)) / (1 + 1 / (2 * X))


def _ambipolar_split(E_bar, Te, Ti, tau_ee, tau_ii, R, n=60):
    """Split a total barrier E_bar (keV) into e phi (electrons) and E_bar - e phi (ions) so the
    Pastukhov electron and ion loss rates are equal. Arrays allowed. Returns (X_e, X_i)."""
    lo = np.zeros_like(E_bar * Te * Ti)
    hi = lo + E_bar
    for _ in range(n):
        phi = 0.5 * (lo + hi)
        te = _pastukhov(phi / Te, tau_ee, R)
        ti = _pastukhov((E_bar - phi) / Ti, tau_ii, R)
        more = te < ti                     # electrons leak faster: potential must rise
        lo = np.where(more, phi, lo)
        hi = np.where(more, hi, phi)
    phi = 0.5 * (lo + hi)
    return phi / Te, (E_bar - phi) / Ti


def _alpha_frac(ctx, fuel, R_m, B, size):
    """Share of the charged fusion power that heats the plasma; rho of a 3.5 MeV alpha (or a
    3.6 MeV D-He3 alpha, 2.9 MeV p-B alphas) at field B against the plasma size."""
    E_a = {"DT": 3.5, "DDcat": 3.0, "DHe3": 3.6, "pB11": 2.9}[fuel] * ph.MEV
    rho = math.sqrt(2 * 4 * ph.AMU * E_a) / (2 * ph.E_CH * B)
    f = math.sqrt(max(0.0, 1 - 1 / R_m)) * min(1.0, max(0.0, 1 - rho / size))
    return ctx.use(S_ALPHA, f), rho


def _coil_kAm(B, r_bore, length):
    """Solenoid of field B, bore radius r, length L: N I = B L / mu0, conductor 2 pi r per turn."""
    return B * length / MU0 * 2 * math.pi * r_bore / 1e3


def _end_coil_kAm(B, r_bore):
    """Short mirror coil giving B on axis: N I ~ 2 B r / mu0 (single loop), conductor 2 pi r."""
    return 2 * B * r_bore / MU0 * 2 * math.pi * r_bore / 1e3


def _coil_limit(ctx, magnet, B_peak):
    ctx.margin("coil_peak_field", B_peak / ctx.use(S_BCOIL[magnet], {"hts": 25.0, "lts": 13.0, "copper": 20.0}[magnet]))


def _radiation(ctx, n_e, Te, Zeff, B, a, L, V):
    P_br = ctx.use(ph.S_BREMS, float(ph.brems(n_e, Te, Zeff)) * V, Te_keV=Te)
    P_syn = 0.0
    if Te >= 1.0:
        P_syn = ctx.use(ph.S_SYN_LIN, float(ph.synchrotron(L / (2 * math.pi), a, 1.0, B, n_e, Te,
                                                           an=0.0, aT=0.0)), Te0_keV=Te)
    return P_br, P_syn


def _dc(p, ctx, P_end, P_ch, P_heat):
    """Design kwargs for the end-loss direct converter. The ledger applies f_dc to P_ch + P_heat;
    only the end loss reaches the converter. Escaping MeV alphas are left out of P_end by the
    callers: a venetian blind at ~100 kV cannot decelerate them, they land on it as heat. The
    efficiency goes through dc_open so the sensitivity push reaches it (skeptic review C)."""
    f = p.get("f_dc", 0.0)
    if f <= 0:
        return {"f_dc": 0.0}
    from .hybrids import S_DC_OPEN                   # here: hybrids imports this module at load
    eta = ctx.use(S_DC_OPEN, 0.6, eta=0.6)
    return {"f_dc": min(1.0, f * P_end / max(P_ch + P_heat, 1e-9)), "eta_dc": eta}


def _finish(p, ctx, fuel, P_fus, P_n, V, geom):
    if fuel == "DHe3":
        ctx.use(S_HE3, 1.0)
    wall = P_n / geom.surface(0.0)               # MW/m^2
    ctx.margin("neutron_wall_load", wall / ctx.use(S_WALL, 4.0))
    f_n = P_n / P_fus if P_fus > 0 else 0.0
    return f_n, wall


# ====================================================================== simple mirror
S_FAST = scaling("nbi_fast_ions", "NBI fast ions in a mirror: Spitzer slowing-down on electrons with critical "
                 "energy 14.8 Te A_b/A_i^(2/3), loss by pitch-angle scattering at nu_d/ln(R_m)",
                 "NRL,GDT", {"Eb_keV": (10.0, 1000.0)}, "E", 1.5,
                 "classical slowing-down matches GDT fast-ion data; the loss-cone rate is a 0-D estimate")
S_GASDYN = scaling("gasdynamic_loss", "Warm-plasma end loss: gas-dynamic tau = R_m L/(2 c_s) plus the "
                   "collisionless tau_ii log10(R_m), about 8 Te carried out per ion-electron pair with an expander",
                   "GDT", {"Te_keV": (0.01, 1.0)}, "E", 1.5,
                   "the 8 Te per pair is the GDT expander value; reactor Te is far above what GDT reached")
S_FASTREACT = scaling("fast_ion_reactivity", "Sloshing-ion fusion rate taken as a Maxwellian at 2/3 of the "
                      "fast-ion mean energy", "LAB", {}, "E", 1.5,
                      "anisotropic beam-target distributions can be above or below this")
S_MIR_MHD = scaling("axisym_mirror_mhd", "Flute (interchange) stability of an axisymmetric mirror by "
                    "expander pressure / end-plate vortex, demonstrated in GDT up to Te ~0.9 keV, beta 0.6",
                    "GDT,BAGRYANSKY", {"Te_keV": (0.0, 1.0), "beta": (0.0, 0.6)}, "E", 1.5,
                    "beyond GDT's Te and beta this stabilisation is an extrapolation (flagged)")
S_DCLC = scaling("dclc_warm_fill", "DCLC/loss-cone micro-stability needs a warm-plasma fill >= ~5 % of the "
                 "hot-ion density", "GDT,LAB", {}, "E", 2.0)
S_FLR = scaling("mirror_flr", "Fast-ion radius a/rho_i >= 2 (GDT runs near 2-3)", "GDT,LAB", {}, "E", 1.5)

_NE = 120


def _fast_ion_table(Eb, Ec, E_end, lnRm):
    """Integrate a fast ion from Eb down to E_end in units of tau_s. Arrays over Ec (and E_end)
    broadcast on axis 0. Returns N1 (time per ion / tau_s), W1 (energy-time / tau_s, keV),
    fractions of Eb to electrons, to ions (incl. thermalised remainder), lost by scattering."""
    x = np.linspace(0.0, 1.0, _NE + 1)[None, :]
    lnE = np.log(Eb) + (np.log(E_end) - np.log(Eb))[:, None] * x
    E = np.exp(0.5 * (lnE[:, 1:] + lnE[:, :-1]))
    dlnE = (lnE[:, :-1] - lnE[:, 1:])
    r = (Ec[:, None] / E) ** 1.5
    g = 1 + r
    dt = dlnE / (2 * g)                         # in tau_s: dE/dt = -(2E/tau_s)(1 + (Ec/E)^1.5)
    nu = r / lnRm                               # pitch-angle loss rate x tau_s
    S = np.exp(-np.cumsum(nu * dt, axis=1))
    S_mid = np.exp(np.log(S) + 0.5 * nu * dt)
    N1 = np.sum(S_mid * dt, axis=1)
    W1 = np.sum(S_mid * E * dt, axis=1)
    fe = np.sum(S_mid * 2 * E * dt, axis=1) / Eb
    fi = np.sum(S_mid * 2 * E * r * dt, axis=1) / Eb + S[:, -1] * E_end / Eb
    fl = np.sum(S_mid * nu * E * dt, axis=1) / Eb
    return N1, W1, fe, fi, fl


def _mirror_state(p, Te, fp_fn):
    """Everything at warm-electron temperature Te (array)."""
    B0, Rm, a, L = p["B0"], p["R_m"], p["a"], p["L"]
    P_nbi, Eb, n_w = p["P_nbi"] * 1e6, p["E_b"], p["n_w"] * 1e20
    fuel = p["fuel"]
    A = fp_fn(n_w, 10.0)["A_mean"]
    V = math.pi * a * a * L
    V_h = 0.5 * V                                   # sloshing ions sit near their turning points [LAB]
    Te = np.asarray(Te, dtype=float)
    Ec = 14.8 * Te * A / A ** (2 / 3)
    E_end = np.minimum(1.5 * Te, 0.5 * Eb)
    N1, W1, fe, fi, fl = _fast_ion_table(Eb, Ec, E_end, math.log(Rm))
    lnL = ph.lnlambda(n_w, Te)
    taus1 = 6.27e14 * A * (Te * 1e3) ** 1.5 / lnL    # tau_s * n_e  (NRL, s m^-3)
    Gb = P_nbi / (Eb * KEV)
    K = Gb * N1 * taus1 / V_h
    n_h = 0.5 * (-n_w + np.sqrt(n_w * n_w + 4 * K))
    E_mean = W1 / N1
    n_e = n_w + n_h
    # fusion: hot-hot and hot-warm pairs at 2/3 E_mean, warm-warm at Te
    Tf = np.clip(2 / 3 * E_mean, 1.0, 1000.0)
    f_hot = 1 - (n_w / n_e) ** 2
    fp_h = fp_fn(n_e, Tf)
    fp_w = fp_fn(n_w, np.clip(Te, 0.5, 1000.0))
    p_fus = fp_h["p_fus"] * f_hot * V_h + fp_w["p_fus"] * V
    p_ch = fp_h["p_ch"] * f_hot * V_h + fp_w["p_ch"] * V
    # warm-plasma end loss
    m_i = A * ph.AMU
    cs = np.sqrt(2 * Te * KEV / m_i)
    tau_w = Rm * L / (2 * cs) + ph.tau_ii(n_w, Te, A=A, lnL=lnL) * math.log10(Rm)
    n_avg = n_w + n_h * V_h / V
    Gw = n_w * V / tau_w                            # only warm ions leak gas-dynamically; electrons follow
    P_end_w = Gw * 8 * Te * KEV
    return dict(Te=Te, n_h=n_h, n_e=n_e, n_avg=n_avg, E_mean=E_mean, fe=fe, fi=fi, fl=fl, Tf=Tf,
                P_fus=p_fus, P_ch=p_ch, P_end_w=P_end_w, tau_w=tau_w, V=V, V_h=V_h, A=A,
                taus=taus1 / n_e, Ec=Ec, Gw=Gw)


def model_mirror(p, ctx):
    fuel = p["fuel"]
    B0, Rm, a, L = p["B0"], p["R_m"], p["a"], p["L"]
    P_nbi = p["P_nbi"] * 1e6
    P_ecrh = p.get("f_ecrh", 0.0) * P_nbi
    Zeff = p.get("Zeff", 1.3)

    def fp_fn(n, T):
        return ph.fuel_power(fuel, n, T, f_He=0.0, Zimp=8, Zeff=Zeff)

    # warm-plasma power balance, scanned in Te; alphas heat the warm plasma
    Tg = np.exp(np.linspace(math.log(0.01), math.log(300.0), 160))
    st = _mirror_state(p, Tg, fp_fn)
    rho_a = math.sqrt(2 * 4 * ph.AMU * 3.5 * ph.MEV) / (2 * ph.E_CH * B0)
    f_a = math.sqrt(1 - 1 / Rm) * max(0.0, 1 - rho_a / a)
    P_in = (st["fe"] + st["fi"]) * P_nbi + P_ecrh + f_a * st["P_ch"]
    P_rad = 5.172e-37 * st["n_avg"] ** 2 * np.sqrt(Tg) * Zeff * st["V"]
    res = P_in - st["P_end_w"] - P_rad
    s = np.where((res[:-1] > 0) & (res[1:] <= 0))[0]
    if len(s) == 0:
        raise ValueError("no warm-plasma power balance in 0.01-300 keV")
    i = s[-1]
    w = res[i] / (res[i] - res[i + 1])
    Te = float(math.exp((1 - w) * math.log(Tg[i]) + w * math.log(Tg[i + 1])))
    st = {k: (float(v) if np.ndim(v) == 0 else float(np.asarray(v).ravel()[0])) for k, v in
          _mirror_state(p, np.array([Te]), fp_fn).items()}

    ctx.use(S_FAST, 1.0, Eb_keV=p["E_b"])
    f_a = _alpha_frac(ctx, fuel, Rm, B0, a)[0]
    ph.check_rates(ctx, fuel, max(st["Tf"], 1.0))
    P_fus = ctx.use(S_FASTREACT, st["P_fus"]) * MW
    P_ch = st["P_ch"] * MW * (P_fus / max(st["P_fus"] * MW, 1e-30))
    P_n = P_fus - P_ch
    P_br, P_syn = _radiation(ctx, st["n_avg"], Te, Zeff, B0, a, L, st["V"])
    P_br, P_syn = P_br * MW, P_syn * MW
    P_end_w = ctx.use(S_GASDYN, st["P_end_w"], Te_keV=Te) * MW

    # sloshing ions injected at 45 deg turn at B = 2 B0, where their pressure peaks; warm plasma at B0
    B_t = min(2 * B0, B0 * Rm)
    p_hot = 2 / 3 * st["n_h"] * st["E_mean"] * KEV
    beta = 2 * MU0 * (p_hot / B_t ** 2 + 2 * st["n_e"] * Te * KEV / B0 ** 2)
    ctx.margin("beta", beta / ctx.use(S_BETA, 0.6))
    ctx.use(S_MIR_MHD, 1.0, Te_keV=Te, beta=beta)
    rho_h = math.sqrt(2 * st["A"] * ph.AMU * st["E_mean"] * KEV) / (ph.E_CH * B0)
    ctx.margin("fast_ion_flr", rho_h / a * ctx.use(S_FLR, 2.0))
    ctx.margin("dclc_warm_fill", ctx.use(S_DCLC, 0.05) * st["n_h"] / (p["n_w"] * 1e20))
    magnet = p.get("magnet", "hts")
    _coil_limit(ctx, magnet, B0 * Rm)

    f_wall = 1.4
    r_w = f_wall * a
    geom = Geometry("cylinder", r=r_w, L=L)
    f_n, wall = _finish(p, ctx, fuel, P_fus, P_n, st["V"], geom)
    shield = 1.0 if f_n > 0.2 else 0.3
    r_end = a / math.sqrt(Rm) * f_wall + shield
    kAm = _coil_kAm(B0, r_w + shield, L) + 2 * _end_coil_kAm(B0 * Rm, r_end)
    P_heat = (P_nbi + P_ecrh) * MW
    P_end = P_end_w + st["fl"] * P_nbi * MW + (1 - f_a) * P_ch
    d = Design(name=p.get("name", "mirror"), geom=geom, P_fus=P_fus, P_heat=P_heat, f_n=f_n,
               heating={"NBI": P_nbi / (P_nbi + P_ecrh), "ECRH": P_ecrh / (P_nbi + P_ecrh)},
               blanket="flibe" if f_n > 0.2 else "thin", magnet=magnet, B0=B0, coil_kAm=kAm, fuel=fuel,
               **_dc(p, ctx, P_end - (1 - f_a) * P_ch, P_ch, P_heat))
    info = dict(P_fus=P_fus, P_n=P_n, P_ch=P_ch, Q_sci=P_fus / P_heat, Te=Te, E_mean=st["E_mean"],
                T_fast_eff=st["Tf"], n_hot=st["n_h"], n_warm=p["n_w"] * 1e20, beta=beta,
                tau_s=st["taus"], E_crit=st["Ec"], f_to_e=st["fe"], f_to_i=st["fi"], f_scatter=st["fl"],
                tau_warm=st["tau_w"], P_end=P_end, P_end_warm=P_end_w, P_brems=P_br, P_sync=P_syn,
                f_alpha=f_a, rho_fast=rho_h, B_end=B0 * Rm, wall_MWm2=wall, kAm=kAm)
    return d, info


PARAMS_MIRROR = {
    "fuel": Param(choices=ph.FUELS),
    "B0": Param(0.3, 6.0, log=True, doc="midplane field, T"),
    "R_m": Param(4.0, 40.0, log=True, doc="mirror ratio B_end/B0"),
    "a": Param(0.1, 2.0, log=True, doc="midplane plasma radius, m"),
    "L": Param(5.0, 200.0, log=True, doc="mirror-to-mirror length, m"),
    "P_nbi": Param(1.0, 500.0, log=True, doc="absorbed neutral-beam power, MW"),
    "E_b": Param(20.0, 1000.0, log=True, doc="beam energy, keV (injected at ~45 deg)"),
    "n_w": Param(0.003, 3.0, log=True, doc="warm target density, 1e20 m^-3"),
    "f_ecrh": Param(0.0, 1.0, doc="ECRH power as a share of NBI power"),
    "Zeff": Param(1.0, 2.0),
    "f_dc": Param(0.0, 0.9, doc="share of the end loss sent to a direct converter"),
    "magnet": Param(choices=("hts", "lts")),
}


# ====================================================================== tandem mirror
S_PLUG = scaling("tandem_plug_power", "Thermal-barrier plug power (NBI + ECRH) scaled from MINIMARS "
                 "(39.6 MW at n 1.8e20, a 0.5 m, 2.67 T, phi_c 132 kV) as n^2 a^2 B phi_c",
                 "MINIMARS", {}, "S", 3.0,
                 "thermal barriers were shown only at GAMMA-10/TMX-U parameters, ~100x below a reactor")
S_TANDEM_MHD = scaling("tandem_mhd", "Central-cell MHD stability (axicell / quadrupole anchors) at reactor beta",
                       "MINIMARS", {}, "S", 2.0, "never demonstrated at high beta")

_MM = dict(n=None, a=0.5, B=2.67, phi=132.0, P=7.76 + 31.8, T=30.0, beta=0.6)
_MM["n"] = _MM["beta"] * _MM["B"] ** 2 / (2 * MU0) / (2 * _MM["T"] * KEV)


def model_tandem(p, ctx):
    fuel = p["fuel"]
    Bc, a, Lc, beta, T, Xi = p["B_c"], p["a"], p["L_c"], p["beta"], p["T"], p["X_i"]
    Bch = p["B_choke"]
    Rch = Bch / Bc
    if Rch < 1.5:
        raise ValueError("choke field below 1.5 B_c")
    Zeff = p.get("Zeff", 1.3)
    pres = beta * Bc ** 2 / (2 * MU0)
    fp = ph.fuel_power(fuel, 1e20, T, f_He=0.05, Zimp=8, Zeff=Zeff)
    ri = float(fp["n_i"]) / 1e20
    n_e = pres / ((1 + ri) * T * KEV)
    fp = ph.fuel_power(fuel, n_e, T, f_He=0.05, Zimp=8, Zeff=Zeff)
    ph.check_rates(ctx, fuel, T)
    V = math.pi * a * a * Lc
    P_fus = float(fp["p_fus"]) * V * MW
    P_ch = float(fp["p_ch"]) * V * MW
    P_n = P_fus - P_ch
    A = float(fp["A_mean"])
    lnL = float(ph.lnlambda(n_e, T))
    t_ii = float(ph.tau_ii(float(fp["n_fuel"]), T, A=A, lnL=lnL))
    t_ee = float(ph.tau_ee(n_e, T, lnL=lnL))
    tau_i = ctx.use(S_PAST, float(_pastukhov(Xi, t_ii, Rch)), X=Xi)
    # electrons: ambipolar, tau_e(X_e) = tau_i
    lo, hi = 0.01, 60.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if _pastukhov(m, t_ee, Rch) < tau_i:
            lo = m
        else:
            hi = m
    Xe = 0.5 * (lo + hi)
    Gam = float(fp["n_i"]) * V / tau_i
    P_end = Gam * ((Xi + 1) * T + (Xe + 1) * T) * KEV * MW
    f_a, rho_a = _alpha_frac(ctx, fuel, Rch, Bc, a)
    P_br, P_syn = _radiation(ctx, n_e, T, float(fp["Zeff"]), Bc, a, Lc, V)
    P_br, P_syn = P_br * MW, P_syn * MW
    P_cc = max(0.0, P_end + P_br + P_syn - f_a * P_ch)
    phi_c = Xi * T
    P_plug = ctx.use(S_PLUG, _MM["P"] * (n_e / _MM["n"]) ** 2 * (a / _MM["a"]) ** 2 * (Bc / _MM["B"])
                     * (phi_c / _MM["phi"]))
    ctx.use(S_TANDEM_MHD, 1.0)
    ctx.margin("beta", beta / ctx.use(S_BETA, 0.6))
    magnet = p.get("magnet", "hts")
    _coil_limit(ctx, magnet, Bch)
    r_w = 1.4 * a
    geom = Geometry("cylinder", r=r_w, L=Lc)
    f_n, wall = _finish(p, ctx, fuel, P_fus, P_n, V, geom)
    shield = 1.0 if f_n > 0.2 else 0.3
    L_plug = max(5.0, 0.1 * Lc)
    kAm = (_coil_kAm(Bc, r_w + shield, Lc) + 2 * _coil_kAm(Bc, r_w + shield, L_plug)
           + 4 * _end_coil_kAm(Bch, a / math.sqrt(Rch) * 1.4 + shield))
    P_heat = P_plug + P_cc
    W = pres * V * 1.5 * MW
    heating = {"NBI": 0.196 * P_plug, "ECRH": 0.804 * P_plug, "ICRF": P_cc}
    tot = sum(heating.values())
    d = Design(name=p.get("name", "tandem"), geom=Geometry("cylinder", r=r_w, L=Lc + 2 * L_plug),
               P_fus=P_fus, P_heat=P_heat, f_n=f_n,
               heating={k: v / tot for k, v in heating.items() if v > 0},
               blanket="flibe" if f_n > 0.2 else "thin", magnet=magnet, B0=Bc, coil_kAm=kAm, fuel=fuel,
               **_dc(p, ctx, P_end + P_plug, P_ch, P_heat))
    info = dict(P_fus=P_fus, P_n=P_n, P_ch=P_ch, Q_sci=P_fus / max(P_heat, 1e-9), n_e=n_e, T=T, W=W,
                tau_i=tau_i, tau_E=W / max(P_end + P_br + P_syn, 1e-9), X_i=Xi, X_e=Xe, phi_c_kV=phi_c,
                phi_e_kV=Xe * T, P_plug=P_plug, P_cc_heat=P_cc, P_end=P_end, P_brems=P_br, P_sync=P_syn,
                f_alpha=f_a, beta=beta, wall_MWm2=wall, kAm=kAm)
    return d, info


PARAMS_TANDEM = {
    "fuel": Param(choices=ph.FUELS),
    "B_c": Param(1.0, 6.0, doc="central-cell field, T"),
    "a": Param(0.3, 2.0, log=True, doc="central-cell plasma radius, m"),
    "L_c": Param(20.0, 200.0, log=True, doc="central-cell length, m"),
    "beta": Param(0.1, 0.7),
    "T": Param(5.0, 100.0, log=True, doc="central-cell temperature (Te = Ti), keV"),
    "X_i": Param(1.0, 5.0, doc="ion-confining plug potential over Ti"),
    "B_choke": Param(8.0, 30.0, doc="choke-coil field, T"),
    "Zeff": Param(1.0, 2.0),
    "f_dc": Param(0.0, 0.9),
    "magnet": Param(choices=("hts", "lts")),
}


# ====================================================================== centrifugal mirror
S_CF_STAB = scaling("centrifugal_stability", "Interchange stabilised by supersonic E x B velocity shear at "
                    "reactor temperature (MCX/CMFX ran at tens of eV)", "SCHWARTZ", {}, "S", 2.0,
                    "flow-shear stabilisation of a hot, high-beta rotating column is undemonstrated")
S_CF_VISC = scaling("centrifugal_viscosity", "Classical (Braginskii eta_1) perpendicular viscosity: viscous "
                    "heating and torque eta (u/w)^2 V", "BRAGINSKII,SCHWARTZ", {}, "E", 1.5,
                    "coefficient set so the MCTrans++ reference point gives its 9 MW; turbulence could raise it")
S_CF_PERP = scaling("centrifugal_perp_heat", "Classical perpendicular ion heat conduction across the annulus",
                    "BRAGINSKII,SCHWARTZ", {}, "E", 2.0, "coefficient set to the MCTrans++ reference 2.3 MW")
S_CF_VOLT = scaling("centrifugal_insulator", "End insulator holds the drive voltage: <= 3 MV assumed (MITICA's "
                    "1 MV bushing is the largest built; r2 kill rule)", "LAB", {"V_MV": (0.0, 1.0)}, "E", 1.5,
                    "above 1 MV, under neutron and gamma dose, is an extrapolation (flagged)")
S_CF_EXH = scaling("end_heat_flux", "Steady heat flux on the end collectors <= 10 MW/m^2 normal to B",
                   "LAB", {}, "E", 1.5)
S_CF_DRIVE = scaling("hv_drive_eff", "Wall-plug efficiency of the DC high-voltage drive supply 0.9",
                     "LAB", {}, "E", 1.1)
S_CF_RHO = scaling("centrifugal_rho_star", "0-D validity: ion gyroradius / annulus width <= 0.2, Alfven Mach <= 2",
                   "SCHWARTZ,LAB", {}, "E", 1.3)

C_VISC = 1.0      # set below from the reference point
C_PERP = 1.0


def _cf_state(p, Te, Ti, fuel):
    V_MV, Bm, Rm = p["V"], p["B_mid"], p["R_m"]
    r_in, w, L = p["r_in"], p["w"], p["L"]
    n_e = p["n20"] * 1e20
    Zeff = p.get("Zeff", 1.5)
    fp = ph.fuel_power(fuel, n_e, Ti, f_He=0.0, Zimp=8, Zeff=Zeff)
    if not p.get("dilute", True):                   # MCTrans++ convention: impurities radiate, fuel n_i = n_e
        k = (n_e / fp["n_fuel"]) ** 2
        fp = dict(fp, p_fus=fp["p_fus"] * k, p_ch=fp["p_ch"] * k, p_n=fp["p_n"] * k)
    A = float(np.asarray(fp["A_mean"]).ravel()[0])
    m_i = A * ph.AMU
    n_i = n_e                                       # MCTrans convention for mass and pressure
    V = math.pi * ((r_in + w) ** 2 - r_in ** 2) * L
    u = V_MV * 1e6 / (w * Bm)
    E_c = 0.5 * m_i * u * u * (1 - 1 / Rm) / KEV    # keV
    lnL = ph.lnlambda(n_e, Te)
    t_ii = ph.tau_ii(n_i, Ti, A=A, lnL=lnL)
    t_ee = ph.tau_ee(n_e, Te, lnL=lnL)
    Xe, Xi = _ambipolar_split(E_c + 0 * Te * Ti, Te, Ti, t_ee, t_ii, Rm)
    tau = _pastukhov(Xi, t_ii, Rm)
    Gam = n_i * V / tau
    Qpi = Gam * (Xi + 1) * Ti * KEV
    Qpe = Gam * (Xe + 1) * Te * KEV
    Om = ph.E_CH * Bm / m_i
    eta = 0.3 * n_i * Ti * KEV / (Om ** 2 * t_ii)
    P_visc = C_VISC * eta * (u / w) ** 2 * V
    rho2 = Ti * KEV / m_i / Om ** 2
    Qperp = C_PERP * n_i * Ti * KEV * V * 2 * rho2 / t_ii / (w / 2) ** 2
    p_ie = ph.p_ie(n_e, Te, Ti, fp["ions"]) * V
    P_br = ph.brems(n_e, Te, fp["Zeff"]) * V
    return dict(fp=fp, A=A, m_i=m_i, V=V, u=u, E_c=E_c, Xe=Xe, Xi=Xi, tau=tau, Gam=Gam, Qpi=Qpi, Qpe=Qpe,
                P_visc=P_visc, Qperp=Qperp, p_ie=p_ie, P_br=P_br, t_ii=t_ii, Zeff=fp["Zeff"])


def _cf_solve(p, fuel):
    """Te, Ti on a log grid, then the hottest crossing of the two balances."""
    Rm, Bm, w, r_in = p["R_m"], p["B_mid"], p["w"], p["r_in"]
    E_a = {"DT": 3.5, "DDcat": 3.0, "DHe3": 3.6, "pB11": 2.9}[fuel] * ph.MEV
    rho_a = math.sqrt(2 * 4 * ph.AMU * E_a) / (2 * ph.E_CH * Bm)
    f_a = math.sqrt(1 - 1 / Rm) * max(0.0, 1 - rho_a / (r_in + w))

    def resid(Te, Ti):
        s = _cf_state(p, Te, Ti, fuel)
        P_a = f_a * s["fp"]["p_ch"] * s["V"]
        ri = s["P_visc"] - s["p_ie"] - s["Qpi"] - s["Qperp"]
        re = P_a + s["p_ie"] - s["Qpe"] - s["P_br"]
        return ri, re, s

    Tg = np.exp(np.linspace(math.log(0.3), math.log(300.0), 56))
    TE, TI = np.meshgrid(Tg, Tg, indexing="ij")
    ri, re, _ = resid(TE, TI)
    # for each Te: the hottest Ti where the ion balance crosses from heating to loss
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
    _, re1, _ = resid(Te_ok, Ti_star[ok])
    s = np.where((re1[:-1] > 0) & (re1[1:] <= 0))[0]
    if not len(s):
        raise ValueError("no electron power balance")
    j = s[-1]
    wgt = re1[j] / (re1[j] - re1[j + 1])
    Te = math.exp((1 - wgt) * math.log(Te_ok[j]) + wgt * math.log(Te_ok[j + 1]))
    # refine Ti at this Te
    Tg2 = np.exp(np.linspace(math.log(Ti_star[ok][j]) - 0.4, math.log(Ti_star[ok][j + 1]) + 0.4, 80))
    r2, _, _ = resid(np.full_like(Tg2, Te), Tg2)
    s2 = np.where((r2[:-1] > 0) & (r2[1:] <= 0))[0]
    if len(s2):
        k = s2[-1]
        wgt = r2[k] / (r2[k] - r2[k + 1])
        Ti = math.exp((1 - wgt) * math.log(Tg2[k]) + wgt * math.log(Tg2[k + 1]))
    else:
        Ti = float(Ti_star[ok][j])
    return Te, Ti, f_a, rho_a


def model_centrifugal(p, ctx):
    fuel = p["fuel"]
    V_MV, Bm, Rm, r_in, w, L = p["V"], p["B_mid"], p["R_m"], p["r_in"], p["w"], p["L"]
    Te, Ti, f_a, rho_a = _cf_solve(p, fuel)
    s = {k: (float(np.asarray(v).ravel()[0]) if k not in ("fp",) else v)
         for k, v in _cf_state(p, np.array([Te]), np.array([Ti]), fuel).items()}
    fp = s["fp"]
    ctx.use(S_ALPHA, 1.0)
    ph.check_rates(ctx, fuel, Ti)
    V = s["V"]
    n_e = p["n20"] * 1e20
    P_fus = float(np.asarray(fp["p_fus"]).ravel()[0]) * V * MW
    P_ch = float(np.asarray(fp["p_ch"]).ravel()[0]) * V * MW
    P_n = P_fus - P_ch
    ctx.use(S_PAST, 1.0, X=s["Xi"])
    P_visc = ctx.use(S_CF_VISC, s["P_visc"]) * MW
    Qperp = ctx.use(S_CF_PERP, s["Qperp"]) * MW
    P_br = ctx.use(ph.S_BREMS, s["P_br"] * MW, Te_keV=Te)
    P_syn = 0.0
    if Te >= 1.0:
        P_syn = ctx.use(ph.S_SYN_LIN, float(ph.synchrotron(L / (2 * math.pi), w / 2, 1.0, Bm, n_e, Te,
                                                           an=0.0, aT=0.0)), Te0_keV=Te) * MW
    x = p.get("x_exh", 1.0)
    P_par = s["Gam"] * s["m_i"] * s["u"] ** 2 * x * MW       # angular momentum carried out by lost ions
    P_cx = 0.25 * P_visc                                     # [LAB] ~ MCTrans reference 2.1 vs 9.0 MW
    P_drive = P_visc + P_par + P_cx
    P_endloss = (s["Qpi"] + s["Qpe"]) * MW + (1 - f_a) * P_ch
    A_mid = math.pi * ((r_in + w) ** 2 - r_in ** 2)
    q_end = (P_endloss + 0.5 * P_par) / (2 * A_mid * x)
    ctx.margin("end_heat_flux", q_end / ctx.use(S_CF_EXH, 10.0))

    cs = math.sqrt(Te * KEV / s["m_i"])
    mach = s["u"] / cs
    rho_m = n_e * s["m_i"]
    vA = Bm / math.sqrt(MU0 * rho_m)
    MA = s["u"] / vA
    beta = 2 * MU0 * n_e * (Te + Ti) * KEV / Bm ** 2
    rho_i = math.sqrt(Ti * KEV * s["m_i"]) / (ph.E_CH * Bm)
    lim = ctx.use(S_CF_RHO, 1.0)
    ctx.margin("rho_star", rho_i / w / (0.2 * lim))
    ctx.margin("alfven_mach", MA / (2.0 * lim))
    ctx.margin("beta", beta / ctx.use(S_BETA, 0.6))
    ctx.margin("insulator_voltage", V_MV / ctx.use(S_CF_VOLT, 3.0, V_MV=V_MV))
    ctx.use(S_CF_STAB, 1.0)
    magnet = p.get("magnet", "hts")
    _coil_limit(ctx, magnet, Bm * Rm)

    r_w = r_in + w + 0.3 * w + 0.1
    geom = Geometry("cylinder", r=r_w, L=L)
    f_n, wall = _finish(p, ctx, fuel, P_fus, P_n, V, geom)
    shield = 1.0 if f_n > 0.2 else 0.3
    kAm = _coil_kAm(Bm, r_w + shield, L) + 2 * _end_coil_kAm(Bm * Rm, r_w / math.sqrt(Rm) + shield)
    W_th = 1.5 * n_e * (Te + Ti) * KEV * V
    E_kin = 0.5 * n_e * s["m_i"] * s["u"] ** 2 * V
    eta_d = ctx.use(S_CF_DRIVE, 0.9)
    d = Design(name=p.get("name", "centrifugal"), geom=geom, P_fus=P_fus, P_heat=P_drive, f_n=f_n,
               eta_heat=eta_d, heating={"ICRF": 1.0},
               blanket="flibe" if f_n > 0.2 else "thin", magnet=magnet, B0=Bm, coil_kAm=kAm, fuel=fuel,
               **_dc(p, ctx, P_endloss, P_ch, P_drive))
    loss = (s["Qpi"] + s["Qpe"]) * MW + Qperp + P_br + P_syn
    info = dict(P_fus=P_fus, P_n=P_n, P_ch=P_ch, Te=Te, Ti=Ti, Mach=mach, MachA=MA, beta=beta,
                u=s["u"], E_bar_keV=s["E_c"], X_e=s["Xe"], X_i=s["Xi"], phi_kV=s["Xe"] * Te,
                Gamma=s["Gam"], tau_p=s["tau"], Q_par_i=s["Qpi"] * MW, Q_par_e=s["Qpe"] * MW,
                Q_perp_i=Qperp, P_visc=P_visc, P_drive_par=P_par, P_drive_cx=P_cx, P_in=P_drive,
                P_alpha_heat=f_a * P_ch, P_brems=P_br, P_sync=P_syn, W_th=W_th * MW, E_kin=E_kin * MW,
                tau_E=W_th * MW / max(loss, 1e-12), Q_sci=P_fus / P_drive, rho_star=rho_i / w,
                q_end=q_end, wall_MWm2=wall, kAm=kAm, V_plasma=V)
    return d, info


PARAMS_CF = {
    "fuel": Param(choices=ph.FUELS),
    "V": Param(0.5, 10.0, log=True, doc="drive voltage across the annulus, MV"),
    "B_mid": Param(1.0, 6.0, doc="midplane field, T"),
    "R_m": Param(3.0, 12.0, log=True, doc="mirror ratio"),
    "r_in": Param(0.2, 3.0, log=True, doc="inner radius of the plasma annulus, m"),
    "w": Param(0.1, 1.5, log=True, doc="annulus width, m"),
    "L": Param(5.0, 100.0, log=True, doc="length, m"),
    "n20": Param(0.05, 3.0, log=True, doc="electron density, 1e20 m^-3"),
    "Zeff": Param(1.1, 3.0),
    "x_exh": Param(0.1, 3.0, log=True, doc="flux expansion where the exhaust leaves the column (1/R_m = throat)"),
    "f_dc": Param(0.0, 0.9),
    "magnet": Param(choices=("hts", "lts")),
}

# MCTrans++ reference point (Schwartz et al. Table 4); r_in 1.5 m is r2's reading of the annulus
REF_CF = dict(fuel="DT", V=5.0, B_mid=3.0, R_m=6.0, r_in=1.5, w=0.25, L=20.0, n20=0.6, Zeff=3.0, x_exh=1 / 6,
              dilute=False)


def _calibrate():
    """Set the classical viscosity and perpendicular-conduction coefficients so the reference
    point at its published Te 56 / Ti 45 keV gives 9.0 and 2.3 MW (Schwartz Table 5)."""
    global C_VISC, C_PERP
    s = _cf_state(REF_CF, np.array([56.0]), np.array([45.0]), "DT")
    C_VISC = 9.0e6 / float(s["P_visc"][0])
    C_PERP = 2.3e6 / float(s["Qperp"][0])


_calibrate()


FAMILIES = [
    Family("mirror", "Axisymmetric NBI-sustained mirror (GDT / WHAM style)", model_mirror, PARAMS_MIRROR,
           {"fuel": "DT", "magnet": "hts"}, __doc__),
    Family("tandem", "Tandem mirror with thermal-barrier plugs", model_tandem, PARAMS_TANDEM,
           {"fuel": "DT", "magnet": "hts"}, __doc__),
    Family("centrifugal", "Supersonically rotating (centrifugal) mirror", model_centrifugal, PARAMS_CF,
           {"fuel": "DT", "magnet": "hts"}, __doc__),
]

VALIDATION = [
    dict(name="GDT with ECRH (2015-16)", family="mirror", src="GDT,BAGRYANSKY",
         params=dict(fuel="DDcat", B0=0.35, R_m=35.0, a=0.14, L=7.0, P_nbi=2.5, E_b=25.0, n_w=0.2,
                     f_ecrh=0.28, Zeff=1.3, magnet="copper"),
         published={"E_mean": (10.0, 0.4)},
         note="fast-ion mean energy ~10 keV from 25 keV beams at 45 deg. Inputs: 5 MW injected of which ~2.5 MW "
              "taken as trapped [assumption], 0.7 MW ECRH, warm density 2e19 [typical, not from the shot]. "
              "Te is NOT reproduced: the model gives ~0.4 keV against the measured ~0.9 keV on axis (0-D "
              "average vs peak, and the warm-plasma balance is bistable: at n_w < ~1.7e19 it has no root)"),
    dict(name="MINIMARS central cell", family="tandem", src="MINIMARS",
         params=dict(fuel="DT", B_c=2.67, a=0.5, L_c=82.0, beta=0.6, T=30.0, X_i=4.4, B_choke=26.0, Zeff=1.3),
         published={"P_fus": (1219.0, 0.4)},
         note="B, beta, size and phi_c 132 kV from UCRL-92631; T 30 keV is an assumption (not printed). The "
              "flat-profile 0-D gives ~0.64 of the published power (r2 needed a 1.28 calibration), hence 40 %"),
    dict(name="MCTrans++ centrifugal reactor point", family="centrifugal", src="SCHWARTZ",
         params=dict(REF_CF),
         published={"Te": (56.0, 0.25), "Ti": (45.0, 0.25), "Mach": (4.5, 0.15), "beta": (0.27, 0.25),
                    "P_in": (20.0, 0.3), "Q_sci": (7.0, 0.3), "P_alpha_heat": (25.0, 0.35)},
         note="Schwartz et al. Tables 4-5 (inputs 5 MV, 3/18 T, n_e 6e19, 25 cm annulus at r 1.5 m, 20 m, "
              "Zeff 3, exhaust at the throat, fuel n_i = n_e as in MCTrans++). Viscosity and perpendicular "
              "conduction coefficients are calibrated to this point (9.0, 2.3 MW), so P_in is not independent; "
              "Te, Ti, P_alpha_heat and Q_sci test the Pastukhov + ambipolar + radiation parts"),
]
