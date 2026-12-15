"""Z-pinches: a current I along a plasma column holds it by its own field, so there is no coil.

Two families:
  zpinch_sfs  sheared-flow-stabilised Z-pinch (FuZE / FuZE-Q, Zap style). The Bennett relation fixes the
              temperature from the current and the line density; the radius follows the adiabat through
              the FuZE point (3 mm, 1e23 m^-3 at 200 kA); the yield is the Bennett-ideal thermal yield
              times a measured shortfall y (FuZE neutrons are 0.003-0.15 of ideal). The pulsed-power
              driver delivers the column's magnetic energy, part of which can be recovered.
  dpf         dense plasma focus: the empirical neutron yield fit Y_DD ~ I^4.39 over eight devices
              (0.05-2.5 MA, 0.57 dex scatter), bank energy from the same table, D-T by a
              beam-target-dominated DT/DD ratio. The fit already contains the beam-target and thermal
              parts together; nothing here separates them, so the D-T number is an extrapolation.

Both are pulsed: Design.P_fus is the cycle average, the driver enters through P_drv_el, P_drv_heat and
C_driver as in the pulsed (ICF) families.
"""
from __future__ import annotations

import math

from .. import physics as ph
from ..ledger import Design, Geometry
from ..scaling import scaling
from ..sources import SOURCES
from .base import Family, Param
from .mirror import _radiation, _finish

MU0 = 4e-7 * math.pi
MW = 1e-6
KEV = ph.KEV

SOURCES.setdefault("ZHANG2019", "Y. Zhang et al., Sustained neutron production from a sheared-flow stabilized "
                   "Z pinch, Phys. Rev. Lett. 122, 135001 (2019), arXiv:1806.05894: 200 kA, radius ~3 mm, "
                   "n ~1e23 m^-3, Ti ~ Te ~1-2 keV, neutron yield (1.25 +- 0.45)e5 per pulse over ~5 us")
SOURCES.setdefault("FUZE370", "FuZE 370 kA neutron results, arXiv:2408.05171 (2024)")

# ====================================================================== SFS Z-pinch
N_FUZE = 2.83e18          # m^-1, Bennett line density at 200 kA and 2.21 keV (= mu0 I^2 / (16 pi kT))
A_FUZE = 3e-3             # m, FuZE pinch radius
T_FUZE = 2.21             # keV, Bennett temperature at the FuZE point

S_BENNETT = scaling("bennett_relation", "Bennett equilibrium: mu0 I^2 / (8 pi) = N k (Te + Ti), Te = Ti",
                    "BENNETT,ZHANG2019", {}, "M", 1.5,
                    "FuZE: Bennett gives 2.2 keV at 200 kA and 1e23 m^-3 x 3 mm; measured 1-2 keV")
S_ADIABAT = scaling("sfs_adiabatic_radius", "Pinch radius on the adiabat through the FuZE point: n ~ T^1.5, "
                    "a = 3 mm sqrt(N/N_FuZE) (T/2.21 keV)^-3/4 (Shumlak adiabatic-compression scaling)",
                    "SHUMLAK,ZHANG2019", {"I_MA": (0.15, 0.4)}, "E", 2.0,
                    "measured only at 200-400 kA; a reactor at MA currents is a 3-30x extrapolation in current")
S_SHORTFALL = scaling("sfs_yield_shortfall", "Measured neutron yield / model thermal yield at the Bennett "
                      "temperature y = 7.4e-5 (FuZE 200 kA: 1.25e5 measured vs 1.7e9 at 2.21 keV)",
                      "ZHANG2019,FUZE370", {"I_MA": (0.15, 0.4)}, "E", 10.0,
                      "calibrated on the same FuZE shot that validates it. Most of it (~50x) is that the "
                      "measured T (1-2 keV) is below the Bennett 2.2 keV and D-D reactivity is steep there; "
                      "the rest is the ideal-yield shortfall. At 370 kA the ratio is reported lower still")
S_QUIET = scaling("sfs_quiescent_duration", "Sheared flow keeps the pinch quiescent for <= ~1430 radial "
                  "Alfven times (FuZE ~5-20 us); longer pulses are unproven", "ZHANG2019,SHUMLAK",
                  {"n_tauA": (0.0, 1500.0)}, "E", 2.0, "demonstrated duration, not a known instability limit")
S_EPULSE = scaling("electrode_pulse_load", "End-electrode heat-flux factor E/(A sqrt(t)) per shot no worse "
                   "than FuZE's (~300 MJ m^-2 s^-1/2 in this model, above the ~50 at which tungsten melts)",
                   "ZHANG2019,LAB", {"F": (0.0, 300.0)}, "E", 2.0,
                   "FuZE runs with a surface-melting end electrode; erosion per shot at higher loads is unknown")
S_ESTEADY = scaling("electrode_steady_load", "Cycle-averaged electrode heat removal <= 10 MW/m^2 "
                    "(actively cooled divertor-class target)", "LAB", {}, "M", 1.3,
                    "ITER divertor design value; the electrode face is pi r_el^2")
S_REC_PINCH = scaling("pinch_recovery", "Recovery of the column's magnetic energy back into the bank <= 50 %",
                      "PULSEDPOWER", {"f_rec": (0.0, 0.5)}, "E", 1.3,
                      "a pinch load ends with the plasma expanding into the electrodes; recovery above "
                      "half is flagged")


def model_zpinch_sfs(p, ctx):
    fuel = p.get("fuel", "DT")
    spin = p.get("spin", False)
    I, N_rel, L, t, f_rec, rep, r_ch = p["I_MA"], p["N_rel"], p["L"], p["t_pulse"], p["f_rec"], p["rep"], p["r_ch"]
    B_RET = p["r_el"]                    # outer electrode (return-current) radius, m; FuZE 0.05
    if not 0 <= f_rec < 1:
        raise ValueError("geometry: recovery fraction must be in [0, 1)")
    if rep * t >= 1:
        raise ValueError("geometry: pulse longer than the shot period")
    N = N_rel * N_FUZE
    Iamp = I * 1e6
    T = ctx.use(S_BENNETT, MU0 * Iamp ** 2 / (16 * math.pi * N * KEV))          # keV, Te = Ti
    if T > 500:
        raise ValueError("physics: Bennett temperature above the reactivity fits (> 500 keV)")
    a = ctx.use(S_ADIABAT, A_FUZE * math.sqrt(N_rel) * (T / T_FUZE) ** -0.75, I_MA=I)
    if not a < B_RET:
        raise ValueError("geometry: pinch radius exceeds the return-current radius")
    A_ion = 2.5 if fuel == "DT" else 2.0
    n_e = N / (math.pi * a ** 2) * 1.0                                          # quasi-neutral, Z ~ 1
    fp = ph.fuel_power(fuel, n_e, T, spin=spin)
    ph.check_rates(ctx, fuel, T)
    V = math.pi * a ** 2 * L
    y = ctx.use(S_SHORTFALL, 7.4e-5, I_MA=I)
    E_fus = float(fp["p_fus"]) * V * t * y
    E_n = float(fp["p_n"]) * V * t * y
    # pure-D neutron count for the FuZE check (info only)
    Y_DDn = 0.5 * n_e ** 2 * float(ph.sigv_bh("DDn", T)) * V * t * y
    # energy into the plasma: thermal content refreshed every axial flow-through time, plus radiation
    v_A = math.sqrt(4 * T * KEV / (A_ion * ph.AMU))
    t_E = L / (0.5 * v_A)
    W = 3 * N * T * KEV * L
    P_br, P_syn = _radiation(ctx, n_e, T, float(fp["Zeff"]), MU0 * Iamp / (2 * math.pi * a), a, L, V)
    E_rad = (P_br + P_syn) * t
    E_plasma = W * (1 + t / t_E) + E_rad
    ctx.margin("radiation_collapse", (P_br + P_syn) / max(W / t_E, 1e-30))
    n_tauA = t / (a / v_A)
    ctx.use(S_QUIET, 1.0, n_tauA=n_tauA)
    # electrode heat: convected plasma energy plus half the charged fusion products land on the electrode
    E_end = W * t / t_E + 0.5 * (E_fus - E_n)
    F = E_end / (math.pi * B_RET ** 2 * math.sqrt(t)) * 1e-6
    ctx.use(S_EPULSE, 1.0, F=F)
    q_el = E_end * rep / (math.pi * B_RET ** 2) * MW
    ctx.margin("electrode_heat_load", q_el / ctx.use(S_ESTEADY, 10.0))
    # driver: column inductance energy, partly recovered
    E_mag = MU0 / (4 * math.pi) * math.log(B_RET / a) * L * Iamp ** 2
    if f_rec > 0:
        f_rec = ctx.use(S_REC_PINCH, f_rec, f_rec=f_rec)
    E_drv = E_mag * (1 - f_rec) + E_plasma
    P_fus = E_fus * rep * MW
    P_n = E_n * rep * MW
    geom = Geometry("cylinder", r=r_ch, L=L + 1.0)
    f_n, wall = _finish(p, ctx, fuel, P_fus, P_n, V, geom)
    C_driver = 2.0 * 2 * (E_mag + E_plasma) * 1e-6        # M$: 2 $/J stored, stored = 2x delivered (assumed)
    blanket = "flibe" if fuel in ("DT", "DDcat") else "thin"
    d = Design(name=f"SFS Z-pinch {fuel} {I:.2f} MA", geom=geom, P_fus=P_fus, P_heat=0.0, f_n=f_n,
               blanket=blanket, magnet="copper", B0=0.0, coil_kAm=0.0, fuel=fuel,
               P_drv_el=E_drv * rep / 0.9 * MW, P_drv_heat=E_plasma * rep * MW, C_driver=C_driver)
    info = dict(T_keV=T, a_mm=a * 1e3, n_e=n_e, E_fus_J=E_fus, Y_DDn=Y_DDn, E_mag_MJ=E_mag * 1e-6,
                E_plasma_MJ=E_plasma * 1e-6, E_drv_MJ=E_drv * 1e-6, n_tauA=n_tauA, t_flow=t_E,
                heat_flux_factor=F, q_electrode=q_el, wall_load=wall, Q_sci=E_fus / max(E_plasma, 1e-30),
                fus_over_mag=E_fus / max(E_mag, 1e-30))
    return d, info


PARAMS_SFS = {
    "fuel": Param(choices=("DT", "DDcat", "DHe3", "pB11"), doc="fuel"),
    "I_MA": Param(0.1, 5.0, log=True, doc="pinch current, MA (FuZE 0.2-0.4)"),
    "N_rel": Param(0.3, 30.0, log=True, doc="line density / FuZE's 2.83e18 m^-1"),
    "L": Param(0.3, 5.0, log=True, doc="pinch length, m (FuZE ~0.5)"),
    "t_pulse": Param(1e-6, 5e-5, log=True, doc="quiescent pinch duration per shot, s"),
    "f_rec": Param(0.0, 0.9, doc="share of the magnetic energy recovered"),
    "rep": Param(0.01, 10.0, log=True, doc="shots per second"),
    "r_ch": Param(0.3, 3.0, log=True, doc="chamber (first-wall) radius, m"),
    "r_el": Param(0.05, 0.5, log=True, doc="outer electrode radius, m (FuZE 0.05)"),
}

ZPINCH_SFS = Family("zpinch_sfs", "Sheared-flow-stabilised Z-pinch (FuZE style)", model_zpinch_sfs, PARAMS_SFS,
                    {"fuel": "DT"}, __doc__)


# ====================================================================== dense plasma focus
S_DPF_Y = scaling("dpf_yield_fit", "DPF D-D neutron yield Y = 1.48e10 (I/MA)^4.39 (8 devices, 0.05-2.5 MA, "
                  "exponent 3.6-4.9, rms 0.57 dex)", "DPF", {"I_MA": (0.05, 2.5)}, "E", 3.7,
                  "fit made in r2 focus-jets-ct from PF-50J ... MJOLNIR; above ~1-2 MA yields are known to "
                  "saturate below this law (PF-1000, SPEED-2)")
S_DPF_BANK = scaling("dpf_bank_energy", "DPF bank energy E = 78 kJ (I/MA)^2.43 (same 8 devices, rms 0.35 dex)",
                     "DPF", {"I_MA": (0.05, 2.5)}, "E", 2.3, "fit in r2 focus-jets-ct")
S_DPF_DT = scaling("dpf_dt_dd_ratio", "D-T/D-D neutron ratio in a beam-target-dominated focus ~100 (80-250)",
                   "DPF", {}, "S", 2.0, "citation unverified")
S_DPF_REP = scaling("dpf_rep_rate", "Rep-rated DPF operation: >= 1 Hz shown only on small (kJ) banks", "DPF",
                    {"rep_Hz": (0.0, 1.0)}, "E", 1.0, "MJ banks fire a few shots an hour")
S_DPF_REC = scaling("dpf_recovery", "Bank energy recovered after a DPF shot <= 30 %", "PULSEDPOWER",
                    {"f_rec": (0.0, 0.3)}, "E", 1.3,
                    "the pinch disrupts; most bank energy ends in the plasma, electrodes and switch")


def model_dpf(p, ctx):
    fuel = p.get("fuel", "DT")
    I, rep, f_rec, r_ch = p["I_MA"], p["rep"], p["f_rec"], p["r_ch"]
    if fuel not in ("DT", "DDcat"):
        raise ValueError(f"geometry: DPF model has no yield law for {fuel}")
    if not 0 <= f_rec < 1:
        raise ValueError("geometry: recovery fraction must be in [0, 1)")
    Y_DD = ctx.use(S_DPF_Y, 10 ** 10.17 * I ** 4.39, I_MA=I)
    E_bank = ctx.use(S_DPF_BANK, 78.3e3 * I ** 2.434, I_MA=I)                 # J
    if fuel == "DT":
        Y = Y_DD * ctx.use(S_DPF_DT, 100.0)
        E_fus = Y * ph.Q_MEV["DT"] * ph.MEV
        E_n = Y * 14.06 * ph.MEV
    else:                                         # pure D: one D-D neutron per two reactions
        E_fus = Y_DD * (ph.Q_MEV["DDn"] + ph.Q_MEV["DDp"]) * ph.MEV
        E_n = Y_DD * 2.45 * ph.MEV
    ctx.use(S_DPF_REP, 1.0, rep_Hz=rep)
    if f_rec > 0:
        f_rec = ctx.use(S_DPF_REC, f_rec, f_rec=f_rec)
    E_drv = E_bank * (1 - f_rec)
    P_fus = E_fus * rep * MW
    P_n = E_n * rep * MW
    geom = Geometry("cylinder", r=r_ch, L=2 * r_ch)
    V = math.pi * 0.01 ** 2 * 0.02
    f_n, wall = _finish(p, ctx, fuel, P_fus, P_n, V, geom)
    C_driver = 5.0 * E_bank * 1e-6               # M$: 5 $/J for a us-class capacitor bank (assumed)
    blanket = "flibe"
    d = Design(name=f"DPF {fuel} {I:.2f} MA", geom=geom, P_fus=P_fus, P_heat=0.0, f_n=f_n, blanket=blanket,
               magnet="copper", B0=0.0, coil_kAm=0.0, fuel=fuel, P_drv_el=E_drv * rep / 0.9 * MW,
               P_drv_heat=E_drv * rep * MW, C_driver=C_driver)
    # the unrecovered bank energy ends as heat in the plasma, electrodes and chamber
    info = dict(Y_DD=Y_DD, E_bank_kJ=E_bank * 1e-3, E_fus_J=E_fus, wall_load=wall, Q_sci=E_fus / E_bank)
    return d, info


PARAMS_DPF = {
    "fuel": Param(choices=("DT", "DDcat"), doc="fuel; DDcat here is pure deuterium, no catalysis credited"),
    "I_MA": Param(0.05, 5.0, log=True, doc="peak current, MA (fit range 0.05-2.5)"),
    "rep": Param(0.1, 100.0, log=True, doc="shots per second"),
    "f_rec": Param(0.0, 0.5, doc="bank energy recovered per shot"),
    "r_ch": Param(0.3, 3.0, log=True, doc="chamber radius, m"),
}

DPF = Family("dpf", "Dense plasma focus (empirical I^4.4 yield law)", model_dpf, PARAMS_DPF, {"fuel": "DT"},
             __doc__)

FAMILIES = [ZPINCH_SFS, DPF]

VALIDATION = [
    dict(name="FuZE 200 kA (Zhang 2019)", family="zpinch_sfs", src="ZHANG2019",
         params=dict(fuel="DDcat", I_MA=0.2, N_rel=1.0, L=0.5, t_pulse=5e-6, f_rec=0.0, rep=0.01, r_ch=0.3, r_el=0.05),
         published={"T_keV": (1.5, 0.5), "Y_DDn": (1.25e5, 0.8)},
         note="T: Bennett 2.2 keV vs measured 1-2 keV (independent of any fit). Y_DDn is circular: the "
              "shortfall y = 7.4e-5 was set from this same shot, so it only checks the bookkeeping"),
    dict(name="PF-1000 (2 MA, 1 MJ)", family="dpf", src="DPF",
         params=dict(fuel="DDcat", I_MA=2.0, rep=0.001, f_rec=0.0, r_ch=1.0),
         published={"Y_DD": (1.7e11, 1.0)},
         note="published range 1e11-2.8e11; PF-1000 is one of the 8 fit points (in-sample), the fit "
              "over-predicts it 1.8x (saturation at MA currents). The bank fit gives 423 kJ against the real 1 MJ bank (inside its 0.35 dex scatter, not checked here)"),
    dict(name="FN-II (0.35 MA, 4.6 kJ)", family="dpf", src="DPF",
         params=dict(fuel="DDcat", I_MA=0.35, rep=0.001, f_rec=0.0, r_ch=1.0),
         published={"Y_DD": (1.66e8, 0.5)},
         note="(1.66 +- 0.14)e8 average of 65 shots; in-sample"),
]
