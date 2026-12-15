"""Driver-assisted ignition hybrids: a steady confinement part paired with a beam or pulsed driver that
supplies the hard part of reaching burn.

inv_assist_hotion_tok  steady HTS tokamak held in a hot-ion state (Ti > Te) by high-power neutral beams
                       that also drive the current and add beam-target D-T fusion
inv_assist_magfi       cone-guided fast ignition of laser-compressed DT inside the steady field of an HTS
                       solenoid around a liquid-wall chamber; the field guides the ignitor electrons

Both reuse the tokamak, mirror, pulsed and hybrids parts; new physics is in the inv_assist_* scalings
below, each with a source and a trust level.
"""
from __future__ import annotations

import math

import numpy as np

from ... import physics as ph
from ...ledger import Design, Geometry
from ...scaling import scaling
from ...sources import SOURCES
from ..base import Family, Param
from .. import hybrids as hy
from .. import mirror as mr
from .. import pulsed as pu
from .. import tokamak as tk

KEV = ph.KEV
AMU = ph.AMU

# ---------------------------------------------------------------- sources (registered before scalings)
SOURCES.setdefault("INV_ASSIST_STIX", "T.H. Stix, Heating of toroidal plasmas by neutral injection, "
                   "Plasma Phys. 14 (1972) 367")
SOURCES.setdefault("INV_ASSIST_BHXS", "H.-S. Bosch, G.M. Hale, Improved formulas for fusion cross-sections "
                   "and thermal reactivities, Nucl. Fusion 32 (1992) 611, cross-section fit for T(d,n)4He "
                   "(0.5-550 keV CM)")
SOURCES.setdefault("INV_ASSIST_JANEV", "R.K. Janev, C.D. Boley, D.E. Post, Penetration of energetic neutral "
                   "beams into fusion plasmas, Nucl. Fusion 29 (1989) 2125")
SOURCES.setdefault("INV_ASSIST_TFTR", "J.D. Strachan et al., High-temperature plasmas in a tokamak fusion test "
                   "reactor, Phys. Rev. Lett. 58 (1987) 1004 (TFTR supershots, Ti/Te ~2-3 at low density) "
                   "(citation unverified)")
SOURCES.setdefault("INV_ASSIST_ATZENI99", "S. Atzeni, Inertial fusion fast ignitor: igniting pulse parameter "
                   "window vs the penetration depth of the heating particles and the density of the "
                   "precompressed fuel, Phys. Plasmas 6 (1999) 3316")
SOURCES.setdefault("INV_ASSIST_AMTV", "S. Atzeni, J. Meyer-ter-Vehn, The Physics of Inertial Fusion, "
                   "Oxford University Press (2004), ch. 3 (burn fraction), ch. 7 (hydrodynamic efficiency)")
SOURCES.setdefault("INV_ASSIST_SAKATA", "S. Sakata et al., Magnetized fast isochoric laser heating for "
                   "efficient creation of ultra-high-energy-density states, Nat. Commun. 9 (2018) 3937 "
                   "(citation unverified)")
SOURCES.setdefault("INV_ASSIST_STROZZI", "D.J. Strozzi et al., Fast-ignition transport studies: realistic "
                   "electron source, integrated particle-in-cell and hydrodynamic modeling, imposed magnetic "
                   "fields, Phys. Plasmas 19 (2012) 072711 (citation unverified)")
SOURCES.setdefault("INV_ASSIST_LAB", "Assumption made for the invented driver-assisted families in "
                   "search/families/invented/assist.py; no measurement or design study behind it")

# ================================================================ family 1: beam-held hot-ion tokamak
S_SLOW = scaling(
    "inv_assist_nbi_slowing",
    "Classical slowing-down of a D beam in a tokamak: dE/dt = -(2E/tau_s)(1 + (Ec/E)^1.5), tau_s from the "
    "NRL Spitzer time, Ec = 14.8 Te A_b/A_i^(2/3); orbit losses neglected",
    "INV_ASSIST_STIX,NRL", {"Eb_keV": (20.0, 1000.0), "Te_keV": (1.0, 40.0)}, "E", 1.3,
    "TFTR/JET neutron rates match classical slowing-down within ~20 % in quiet plasmas; fast-ion "
    "instabilities (Alfven eigenmodes) can remove beam ions early")
S_BEAMTARGET = scaling(
    "inv_assist_beam_target",
    "Beam-target D-T fusion: Bosch-Hale sigma(E_cm = 0.6 E_D) v_D integrated over the classical "
    "slowing-down of each injected D ion on a cold tritium target",
    "INV_ASSIST_BHXS,INV_ASSIST_STIX", {"Eb_keV": (20.0, 900.0)}, "E", 1.3,
    "target ions taken at rest (Ti << Eb); 0.6 E_D above 550 keV CM leaves the cross-section fit")
S_STOP = scaling(
    "inv_assist_nbi_stopping",
    "Neutral-beam stopping cross-section 2e-20 (E/100 keV per amu)^-0.8 m^2 (power-law reading of the "
    "Janev-Boley-Post curves at n_e ~1e20); the path from the edge to the tangency point on the axis "
    "must be <= 3 e-folding lengths for core deposition",
    "INV_ASSIST_JANEV", {"E_amu_keV": (30.0, 600.0)}, "S", 1.6,
    "S: a lab power-law read from the published curves, coefficients not the paper's own fit (~30-50 % off at "
    "the ends); the 3 e-folds rule puts ITER's 1 MeV D beams at 1e20 at the limit")
S_BEAM_HOTION = scaling(
    "inv_assist_beam_hotion",
    "Ti/Te above 1.2 held in steady state at reactor density by beam ion heating, or ion energy "
    "confinement ion_conf times the global tau_E (reduced ion transport as in supershots)",
    "INV_ASSIST_TFTR,INV_ASSIST_LAB", {"ti_te": (1.0, 3.0), "ion_conf": (1.0, 3.0)}, "S", 2.0,
    "citation unverified: TFTR supershots reached Ti/Te 2-3 only transiently at low density with strong "
    "wall conditioning; no burning or high-density plasma has held it")

_ETA_NBI = 0.25          # reactor/plant.py eta_wp["NBI"]; set through heating={"NBI": 1}
_A_BEAM = 2.0            # deuterium beam
_E_ALPHA = 3520.0        # keV
_N_E = 160

# Bosch-Hale (1992) cross-section fit for T(d,n)4He: BG (keV^1/2), A1..A5, B1..B4, E in keV CM, sigma in mb
_BH_XS = (34.3827, (6.927e4, 7.454e8, 2.050e6, 5.2002e4, 0.0), (6.38e1, -9.95e-1, 6.981e-5, 1.728e-4))


def _sigma_dt(E_cm):
    """D-T fusion cross-section, m^2, E_cm in keV (clipped to the fit range 0.5-550 keV)."""
    BG, A, B = _BH_XS
    E = np.clip(np.asarray(E_cm, dtype=float), 0.5, 550.0)
    S = (A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))) / (1 + E * (B[0] + E * (B[1] + E * (B[2] + E * B[3]))))
    return S / (E * np.exp(BG / np.sqrt(E))) * 1e-31


def _beam_target(Eb, Te, Ti, f_T, A_i):
    """Per injected D ion at Eb (keV) in a plasma at Te, Ti (keV) with n_T/n_e = f_T.
    Returns reactions per ion and the NRL tau_s*n_e (s m^-3)."""
    Ec = 14.8 * Te * _A_BEAM / A_i ** (2 / 3)
    E_end = min(1.5 * Ti, 0.5 * Eb)
    lnE = np.linspace(math.log(Eb), math.log(E_end), _N_E + 1)
    E = np.exp(0.5 * (lnE[1:] + lnE[:-1]))
    dlnE = lnE[:-1] - lnE[1:]
    r = (Ec / E) ** 1.5
    dt1 = dlnE / (2 * (1 + r))                                   # dt / tau_s
    v = np.sqrt(2 * E * KEV / (_A_BEAM * AMU))
    lnL = float(ph.lnlambda(1e20, Te))
    taus_ne = 6.27e14 * _A_BEAM * (Te * 1e3) ** 1.5 / lnL
    react = f_T * taus_ne * float(np.sum(_sigma_dt(0.6 * E) * v * dt1))
    return react, taus_ne


def hotion_model(p, ctx):
    ti_te, P_nbi, Eb = p["ti_te"], p["P_nbi"], p["E_b"]
    if min(ti_te, P_nbi, Eb) <= 0:
        raise ValueError("geometry: non-positive beam power, beam energy or Ti/Te")
    p2 = dict(p)
    p2.update(mode="steady", P_aux=P_nbi, ti_te=ti_te, fuel="DT")
    d, pl = tk.model(p2, ctx)
    V, a, R0 = pl["V"], pl["a"], p["R0"]
    n20 = pl["n_avg"]
    # density-weighted profiles as tokamak.plasma builds them
    ne = ph.profile(n20 * 1e20, p.get("nu_n", 1.3) - 1)
    Te = ph.profile(p["T"], p.get("nu_T", 2.0) - 1)
    Ti = Te * ti_te
    fp = ph.fuel_power("DT", ne, Ti, f_He=p.get("f_He", 0.05), Zimp=p.get("Zimp", 8), Zeff=p.get("Zeff", 1.6))
    Te_w = ph.vol_avg(ne * Te) / ph.vol_avg(ne)
    Ti_w = Te_w * ti_te
    f_T = ph.vol_avg(fp["n_fuel"]) / 2 / ph.vol_avg(ne)
    A_i = fp["A_mean"]

    # beam slowing-down: energy split and fast-ion inventory (mirror table with no loss cone)
    ctx.use(S_SLOW, 1.0, Eb_keV=Eb, Te_keV=Te_w)
    Ec_b = np.array([14.8 * Te_w * _A_BEAM / A_i ** (2 / 3)])
    E_end_b = np.array([min(1.5 * Ti_w, 0.5 * Eb)])
    N1, W1, fe_b, fi_b, _ = mr._fast_ion_table(Eb, Ec_b, E_end_b, 1e30)
    Ec_a = np.array([14.8 * Te_w * 4.0 / A_i ** (2 / 3)])
    _, _, fe_a, fi_a, _ = mr._fast_ion_table(_E_ALPHA, Ec_a, np.array([1.5 * Ti_w]), 1e30)
    fe_b, fi_b, fi_a = float(fe_b[0]), float(fi_b[0]), float(fi_a[0])

    # beam-target fusion from the D-T cross-section over the slowing-down
    react, taus_ne = _beam_target(Eb, Te_w, Ti_w, f_T, A_i)
    rate = P_nbi * 1e6 / (Eb * KEV)                               # injected ions per second
    P_bt = ctx.use(S_BEAMTARGET, rate * react * ph.Q_MEV["DT"] * ph.MEV / 1e6, Eb_keV=Eb)
    P_bt_n = P_bt * ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"]

    # fast-ion pressure adds to beta
    W_b = rate * float(W1[0]) * KEV * taus_ne / (n20 * 1e20) / 1e6   # MJ
    beta_N = pl["beta_N"] * (1 + W_b / max(pl["W"], 1e-9))
    bmax = ctx.use(tk.S_TROYON, tk.beta_n_max(p["A"]), A=p["A"])
    if p["A"] < 2.5:
        bmax = 3.5 + (bmax - 3.5) * ctx.use(tk.S_TROYON_ST, 1.0, A=p["A"])
    ctx.margin("beta", beta_N / bmax)

    # beam penetration to the tangency radius (R_tan = R0)
    E_amu = Eb / _A_BEAM
    sig_s = ctx.use(S_STOP, 2e-20 * (E_amu / 100.0) ** -0.8, E_amu_keV=E_amu)
    lam = 1.0 / (n20 * 1e20 * sig_s)
    L_path = math.sqrt(2 * R0 * a + a * a)
    ctx.margin("beam_penetration", L_path / lam / 3.0)

    # the beams are the only current drive
    ctx.margin("nbi_current_drive", pl["P_cd"] / P_nbi)

    # hot-ion state: ion heating must cover ion transport plus equilibration to electrons
    ctx.use(hy.S_HOTION, 1.0, ti_te=ti_te)
    P_alpha = pl["P_ch"]
    W_i = 1.5 * ph.vol_avg(fp["n_i"] * Ti) * KEV * V / 1e6
    P_ie = ph.vol_avg(ph.p_ie(ne, Te, Ti, fp["ions"])) * V / 1e6
    ion_in = fi_b * P_nbi + fi_a * (P_alpha + 0.2 * P_bt)
    ion_conf = p.get("ion_conf", 1.0)
    if ion_conf <= 0:
        raise ValueError("geometry: non-positive ion confinement ratio")
    ion_out = P_ie + W_i / max(ion_conf * pl["tau_E"], 1e-6)
    if ti_te > 1.0:
        ctx.margin("hot_ion_balance", ion_out / max(ion_in, 1e-9))
    if ti_te > 1.2 or ion_conf > 1.0:
        ctx.use(S_BEAM_HOTION, 1.0, ti_te=ti_te, ion_conf=ion_conf)

    P_fus = pl["P_fus"] + P_bt
    P_n = pl["P_n"] + P_bt_n
    d.name = p.get("name", "inv_assist_hotion_tok")
    d.P_fus = P_fus
    d.f_n = P_n / P_fus
    d.blanket = "flibe"
    d.heating = {"NBI": 1.0}
    d.P_heat = P_nbi
    pl.update(P_fus_thermal=pl["P_fus"], P_fus=P_fus, P_beam_target=P_bt, Q_beam_target=P_bt / P_nbi,
              Q_sci=P_fus / P_nbi, beta_N_total=beta_N, W_beam=W_b, f_beam_to_ions=fi_b,
              f_beam_to_e=float(fe_b), f_alpha_to_ions=fi_a, P_ie=P_ie, ion_heating=ion_in,
              ion_loss=ion_out, beam_lambda=lam, beam_path=L_path, ti_te=ti_te, ion_conf=ion_conf, P_nbi=P_nbi, E_b=Eb)
    return d, pl


HOTION_PARAMS = {
    "R0": Param(2.0, 9.0, log=True, doc="major radius, m"),
    "A": Param(2.2, 4.5, doc="aspect ratio"),
    "kappa": Param(1.5, 2.4, doc="separatrix elongation"),
    "B0": Param(4.0, 12.0, doc="field on axis, T"),
    "q95": Param(3.5, 7.0),
    "fGW": Param(0.4, 1.0, doc="Greenwald fraction"),
    "T": Param(5.0, 20.0, doc="volume-average electron temperature, keV"),
    "ti_te": Param(1.0, 2.5, doc="ion over electron temperature held by beam ion heating"),
    "P_nbi": Param(10.0, 400.0, log=True, doc="neutral-beam power absorbed, MW"),
    "E_b": Param(60.0, 1000.0, log=True, doc="D beam energy, keV"),
    "ion_conf": Param(1.0, 3.0, doc="ion energy confinement over global tau_E (1 = no supershot-like gain)"),
    "magnet": Param(choices=("hts", "lts")),
}

_HOTION_DOC = """Parents: tokamak (steady HTS, bootstrap + current drive), hybrids tokamak+hot_ion, mirror NBI fast-ion physics.
Mechanism: High-power D neutral beams into a steady D-T tokamak do three jobs at once: they drive the non-bootstrap current, they heat the ions above the electrons (Ti/Te > 1, so more fusion per unit pressure and less radiation and equilibration loss per unit fusion), and each beam ion fuses with the tritium as it slows down (beam-target Q ~1 at Te ~10 keV). Fusion power is the thermal D-T rate at the beam-held Ti plus the beam-target rate from the D-T cross-section.
Why it could beat its parents: the plain tokamak buys its current drive with LHCD that adds no fusion and runs at Ti = Te, so the beta limit caps fusion power; here the same recirculating power returns beam-target fusion and lifts fusion per unit beta, so a smaller or lower-field machine can reach the same P_fus and the beam does the work H98 would otherwise have to.
Least certain: holding Ti/Te > 1.2 in steady state at reactor density, where ion-electron equilibration is fast (seen only transiently in low-density TFTR supershots with ion confinement better than tau_E); also NBI wall-plug 0.25 and the beam stopping power-law.

Model: tokamak.model at Ti = ti_te Te with P_aux = P_nbi (current drive gamma 0.3); classical slowing-down
(mirror table, no loss cone) gives the beam's ion/electron split and fast-ion pressure; margins added for
beam penetration, beams covering the current drive, fast-ion beta and the ion power balance.
"""


# ================================================================ family 2: magnetised fast ignition
S_ASSEMBLY = scaling(
    "inv_assist_fi_assembly",
    "Direct-drive fuel assembly: fuel mass = eta_h E_laser / (alpha 3.26e5 rho^(2/3) J/g), the DT "
    "Fermi energy at isentrope alpha, compressed to a uniform isochoric sphere at density rho",
    "INV_ASSIST_AMTV,ICFGAIN", {"eta_h": (0.04, 0.10), "rho": (50.0, 300.0), "alpha": (1.5, 3.0)}, "E", 1.5,
    "eta_h above 0.10 and rho above 300 g/cc (cryogenic direct drive reaches ~100-200) are flagged; real "
    "fast-ignition assemblies are not isochoric")
S_BURNUP = scaling(
    "inv_assist_fi_burnup",
    "Burn fraction rhoR / (rhoR + H_B), H_B = 8 m_f c_s / <sigma v>(T_burn), with <sigma v> from the D-T "
    "fusion rate at T_burn",
    "INV_ASSIST_AMTV,BOSCH", {"rhoR": (0.5, 10.0), "T_burn": (20.0, 80.0)}, "E", 1.3,
    "uniform-burn model; H_B ~7 g/cm^2 at 30 keV")
S_FI_IGN = scaling(
    "inv_assist_fi_ignition",
    "Ideal fast-ignition energy deposited in the fuel: 140 kJ (rho / 100 g/cc)^-1.85 for a 0.6 g/cm^2 "
    "particle range (Atzeni 1999 2-D simulations)",
    "INV_ASSIST_ATZENI99,INV_ASSIST_AMTV", {"rho": (100.0, 1000.0)}, "E", 1.5,
    "ideal deposition; real electron spectra are hotter than the 0.6 g/cm^2 range")
S_FI_COUPLE = scaling(
    "inv_assist_magfi_coupling",
    "Ignitor laser to hot-spot coupling 0.06 unmagnetised (0.4 to fast electrons x 0.15 reaching the "
    "dense core through a ~50 degree cone), raised 1 + 2 min(1, B_seed/30 T) by the compressed seed "
    "field guiding the electrons",
    "INV_ASSIST_SAKATA,INV_ASSIST_STROZZI,INV_ASSIST_LAB", {"B_seed": (0.0, 30.0)}, "S", 2.5,
    "citation unverified; kJ-scale experiments with kT fields reach ~5-8 % coupling; the 3x guiding gain at "
    "reactor scale is not shown")
S_SHORTPULSE = scaling(
    "inv_assist_shortpulse_laser",
    "Picosecond ignitor laser (diode-pumped, chirped-pulse amplified): wall plug half the ns DPSSL value and "
    "twice its capital per MJ (compressor gratings, pulse stretching losses), same rep-rate limit",
    "LASER,INV_ASSIST_LAB", {}, "S", 2.0, "no MJ-class or rep-rated petawatt laser exists")

_E_PER_G = ph.Q_MEV["DT"] * ph.MEV / ((2.014 + 3.016) * AMU * 1e3)     # J per gram of DT burnt
_M_F = 2.5 * AMU


def _fi_yield(ctx, E_c, rho, alpha, eta_h, T_burn, info):
    """Yield (MJ) of a compressed DT sphere from the D-T reaction rate at T_burn."""
    eps_F = ctx.use(S_ASSEMBLY, 3.26e5 * rho ** (2 / 3), eta_h=eta_h, rho=rho, alpha=alpha)   # J/g
    M = eta_h * E_c * 1e6 / (alpha * eps_F)                       # g
    R = (3 * M / (4 * math.pi * rho)) ** (1 / 3)                  # cm
    rhoR = rho * R
    n_e = rho * 1e3 / _M_F                                        # m^-3 (DT, Z = 1)
    fp = ph.fuel_power("DT", n_e, T_burn, f_He=0.0, Zimp=6, Zeff=1.0)
    ph.check_rates(ctx, "DT", T_burn)
    nf = float(fp["n_fuel"])
    sigv = float(fp["p_fus"]) / ((nf / 2) ** 2 * ph.Q_MEV["DT"] * ph.MEV)
    c_s = math.sqrt(2 * T_burn * KEV / _M_F)
    H_B = 8 * _M_F * c_s / sigv * 0.1                            # g/cm^2
    phi = ctx.use(S_BURNUP, rhoR / (rhoR + H_B), rhoR=rhoR, T_burn=T_burn)
    phi = min(phi, 1.0)
    Y = phi * M * _E_PER_G / 1e6
    info.update(M_fuel_mg=M * 1e3, rhoR=rhoR, H_B=H_B, burn_fraction=phi, R_fuel_um=R * 1e4)
    return Y, rhoR


def magfi_model(p, ctx):
    E_c, E_ig, rho, rep = p["E_c"], p["E_ig"], p["rho"], p["rep"]
    alpha, eta_h, B_seed, R_ch = p["alpha"], p["eta_h"], p["B_seed"], p["R_ch"]
    T_burn = p.get("T_burn", 30.0)
    wall = p.get("wall", "liquid")
    if min(E_c, E_ig, rho, rep, alpha, eta_h, R_ch) <= 0 or B_seed < 0:
        raise ValueError("geometry: non-positive driver, fuel or chamber parameter")
    info = dict(E_c=E_c, E_ig=E_ig, rho=rho, B_seed=B_seed, rep=rep)
    Y, rhoR = _fi_yield(ctx, E_c, rho, alpha, eta_h, T_burn, info)
    ctx.margin("fuel_rhoR", 1.0 / rhoR)                          # >= 1 g/cm^2 to burn past the hot spot
    # ignition by the short-pulse ignitor, guided by the compressed seed field
    E_req = ctx.use(S_FI_IGN, 140.0 * (rho / 100.0) ** -1.85, rho=rho) / 1e3     # MJ into the fuel
    eta_cpl = ctx.use(S_FI_COUPLE, 0.06 * (1 + 2 * min(1.0, B_seed / 30.0)), B_seed=B_seed)
    ctx.margin("fi_ignition", E_req / (E_ig * eta_cpl))
    # lasers
    eta = p.get("eta_laser", 0.15)
    eta = ctx.use(pu.S_ETA_DPSSL, eta, eta=eta)
    eta_ig = eta * ctx.use(S_SHORTPULSE, 0.5)
    ctx.margin("laser_rep_rate", rep / ctx.use(pu.S_REP_DPSSL, 16.0))
    C_c = ctx.use(pu.S_LASER_COST, 600.0 * E_c)
    C_ig = ctx.use(pu.S_LASER_COST, 600.0 * E_ig) * 2.0
    # chamber
    P_fus = Y * rep
    f_n = ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"]
    P_n = f_n * P_fus
    pu._chamber(ctx, Y, rep, P_n, R_ch, wall, info)
    # steady HTS solenoid around chamber + blanket; a short solenoid needs ~sqrt(2) more amp-turns
    r_bore = R_ch + 1.0
    kAm = math.sqrt(2) * mr._coil_kAm(B_seed, r_bore, 2 * r_bore)
    mr._coil_limit(ctx, "hts", 1.15 * B_seed)
    # targets
    C_target = p.get("C_target", 1.0)
    ctx.use(pu.S_TARGET, 1.0, C_target=C_target)
    annual, C_cons = pu._consumables(C_target, rep)
    E_drv = E_c + E_ig
    d = Design(name=p.get("name", "inv_assist_magfi"), geom=Geometry("sphere", r=R_ch), P_fus=P_fus, f_n=f_n,
               blanket="flibe", magnet="hts", B0=B_seed, coil_kAm=kAm, fuel="DT",
               P_drv_el=E_c * rep / eta + E_ig * rep / eta_ig, P_drv_heat=E_drv * rep,
               C_driver=C_c + C_ig + C_cons)
    info.update(Y_MJ=Y, G=Y / E_drv, Q_sci=Y / E_drv, E_ig_req_MJ=E_req, eta_couple=eta_cpl,
                eta_laser=eta, eta_ignitor=eta_ig, Q_driver_wallplug=Y / (E_c / eta + E_ig / eta_ig),
                C_laser=C_c + C_ig, C_consumables_cap=C_cons, C_consumables_yr=annual, coil_kAm=kAm)
    return d, info


MAGFI_PARAMS = {
    "E_c": Param(0.3, 4.0, log=True, doc="compression laser energy on target per shot, MJ"),
    "E_ig": Param(0.02, 1.0, log=True, doc="short-pulse ignitor laser energy per shot, MJ"),
    "rho": Param(100.0, 600.0, log=True, doc="compressed fuel density, g/cc"),
    "alpha": Param(1.5, 3.0, doc="fuel isentrope (pressure over Fermi pressure)"),
    "eta_h": Param(0.04, 0.12, doc="laser to compressed-fuel energy (hydrodynamic efficiency)"),
    "B_seed": Param(2.0, 40.0, log=True, doc="steady seed field at the target from the HTS solenoid, T"),
    "rep": Param(0.5, 16.0, log=True, doc="shots per second"),
    "R_ch": Param(3.0, 10.0, log=True, doc="chamber (first wall) radius, m"),
    "wall": Param(choices=("liquid", "dry")),
    "C_target": Param(0.5, 30.0, log=True, doc="cone-in-shell target cost per shot, $"),
}

_MAGFI_DOC = """Parents: pulsed laser ICF (DPSSL, FLiBe chamber), MagLIF (pre-magnetised fuel), mirror solenoid coils (steady HTS field).
Mechanism: A DPSSL compresses a cone-in-shell DT target to a dense cold sphere inside the steady field of an HTS solenoid around a liquid-wall chamber; the seed field is compressed with the fuel and guides the relativistic electrons from a picosecond ignitor laser into the core, which ignites and burns at a rate set by the D-T reactivity (burn fraction rhoR/(rhoR+H_B)).
Why it could beat its parents: hot-spot laser ICF must reach ignition with the compression laser alone (gain capped near 60 at 2 MJ); separating compression from ignition lets a cold, low-isentrope fuel mass burn for gains of 100+ at ~1 MJ, and the steady field (cheap to hold, no pulsed-power per shot) is what turns the unguided ~6 % ignitor coupling into something usable.
Least certain: ignitor-to-core coupling with field guiding at reactor scale (kJ experiments only, citation unverified), then the isochoric fuel assembly at rho >= 300 g/cc and eta_h ~0.1.

Model: fuel mass from eta_h E_c over the Fermi energy at rho and alpha; yield from the D-T rate burn
fraction at T_burn 30 keV; margins for Atzeni's ignition energy, fuel rhoR >= 1, laser rep, chamber
fluence/wall load/clearing, coil peak field.
"""

FAMILIES = [
    Family("inv_assist_hotion_tok", "Beam-held hot-ion steady tokamak (NBI current drive + beam-target)",
           hotion_model, HOTION_PARAMS, {"fuel": "DT", "mode": "steady", "gamma_cd": 0.3}, _HOTION_DOC),
    Family("inv_assist_magfi", "Magnetised fast ignition in a steady HTS solenoid, liquid-wall chamber",
           magfi_model, MAGFI_PARAMS, {"T_burn": 30.0, "eta_laser": 0.15}, _MAGFI_DOC),
]
