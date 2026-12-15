"""Inertial electrostatic confinement: gridded (Farnsworth-Hirsch) and magnetically shielded
grid (Polywell) devices.

gridded   ions fall through a high-voltage spherical cathode grid; nearly all fusion is beam on
          background gas. The neutron rate per ampere is anchored on the best published gridded
          device (HOMER, Wisconsin, 3.8e8 D-D n/s at 200 kV, 100 mA) and scaled with the D-D
          beam cross section in voltage and linearly in current; x_scale multiplies the neutron
          rate per ampere at fixed voltage (better transparency, density, recirculation). Above
          1.2x the best measured device the point uses Rider's non-equilibrium objections as an
          S scaling: no gridded device has gained more than ~1e-5 in input power. Hard limits:
          ion space charge (Child-Langmuir) and radiative cooling of the cathode grid, which takes
          essentially all of V*I.
polywell  electrons injected into a six-coil cusp form a potential well E_well that holds ions.
          Fusion uses Maxwellian reactivity at Ti = 2/3 E_well, bremsstrahlung, electron losses
          through the cusps, and Rider's (1995) power to hold the non-Maxwellian ion distribution
          against ion-ion collisions (1.5 n_i Ti V / tau_ii), charged as heating. Every polywell
          scaling is S: no polywell has published a fusion rate at reactor conditions.

Fuels: D-D (no catalysis: T and He3 leave), D-T, p-B11. Charged products are not confined and go
to the wall as heat. The vessel is a sphere: the anode for gridded devices, twice the coil radius
for a polywell.
"""
from __future__ import annotations

import math

import numpy as np

from .. import physics as ph
from ..ledger import Design, Geometry, MU0
from ..scaling import scaling
from ..sources import SOURCES
from .base import Family, Param

SOURCES.setdefault("RIDER95", "T.H. Rider, Fundamental limitations on plasma fusion systems not in "
                   "thermodynamic equilibrium, PhD thesis MIT 1995; Phys. Plasmas 2 (1995) 1853 "
                   "(IEC limits); Phys. Plasmas 4 (1997) 1039.")
SOURCES.setdefault("FANCHER2018", "A.N. Fancher, PhD dissertation, University of Wisconsin-Madison 2018: "
                   "HOMER gridded IEC 3.8e8 D-D n/s at 200 kV, 100 mA (earlier Michalak: 3.3e8 at "
                   "175 kV, 100 mA).")
SOURCES.setdefault("CHILDLANGMUIR", "C.D. Child, Phys. Rev. 32 (1911) 492; I. Langmuir, Phys. Rev. 2 "
                   "(1913) 450: space-charge-limited current J = (4 eps0/9) sqrt(2e/m) V^1.5 / d^2.")

DD_MEV = ph.Q_MEV["DDn"] + ph.Q_MEV["DDp"]          # both branches, equal rates at these energies

# ---------------------------------------------------------------- beam cross sections (Bosch-Hale 1992)
_BH_SIG = {   # BG (keV^1/2), A1..A5, B1..B4; E in keV (centre of mass), sigma in mb
    "DDn": (31.397, (5.3701e4, 3.3027e2, -1.2706e-1, 2.9327e-5, -2.5151e-9), (0.0, 0.0, 0.0, 0.0)),
    "DT": (34.3827, (6.927e4, 7.454e8, 2.050e6, 5.2002e4, 0.0), (6.38e1, -9.95e-1, 6.981e-5, 1.728e-4)),
}


def sigma_bh(reac, E):
    """Bosch-Hale cross section, m^2, E keV centre of mass (fit valid ~0.5-5000 keV)."""
    BG, A, B = _BH_SIG[reac]
    E = max(E, 0.5)
    S = (A[0] + E * (A[1] + E * (A[2] + E * (A[3] + E * A[4])))) / (1 + E * (B[0] + E * (B[1] + E * (B[2] + E * B[3]))))
    return S / (E * math.exp(BG / math.sqrt(E))) * 1e-31


def sigma_pb(E):
    """p-B11 cross section, m^2, E keV centre of mass (Nevins-Swain S factor, as physics.py)."""
    Em = max(E, 1.0) / 1e3
    return float(ph._S_pb(np.array([Em]))[0]) / Em * math.exp(-math.sqrt(22.589 / Em)) * 1e-28


# ---------------------------------------------------------------- gridded
S_HOMER = scaling("iec_gridded_rate", "Gridded IEC neutron rate 3.8e8 D-D n/s at 200 kV, 100 mA (HOMER), "
                  "linear in current, D-D beam cross section in voltage", "FANCHER2018,IEC",
                  {"V_kV": (50.0, 200.0), "I_A": (0.03, 0.1), "x_scale": (0.2, 1.2)}, "M", 1.3,
                  "beyond 0.1 A or 200 kV nothing has been run in this class of device")
S_SCALEUP = scaling("iec_scaleup_rider", "Gridded IEC neutron rate per ampere above the best device ever run: "
                    "Rider (1995) shows grid losses and ion thermalisation keep gain far below 1", "RIDER95",
                    {}, "S", 10.0)
S_BEAM_FUEL = scaling("iec_beam_fuel_ratio", "D-T or p-B11 rate from the D-D one by beam-on-gas cross sections "
                      "at the same voltage (Bosch-Hale, Nevins-Swain)", "BOSCH,PB11,LAB", {}, "E", 2.0,
                      "no gridded device has run D-T or p-B11 at these currents")
S_PB_BEAM = scaling("iec_pb11_beam", "p-B11 in a gridded device: boron ions, multiple charge states and "
                    "beam-gas mixing are untested", "LAB", {}, "S", 3.0)
S_CHILD = scaling("iec_child_langmuir", "Ion space-charge limit across the cathode-anode gap "
                  "(planar Child-Langmuir over the mean sphere area)", "CHILDLANGMUIR", {}, "E", 1.5)
S_GRID = scaling("iec_grid_radiative", "Cathode grid cooled by radiation only: tungsten wires at 3000 K, "
                 "emissivity 0.3, 95 % transparency; nearly all of V*I lands on the grid", "IEC,LAB",
                 {}, "E", 2.0)

# ---------------------------------------------------------------- polywell
S_PW_ION = scaling("polywell_ion_energy", "Ions in a polywell well are Maxwellian at Ti = 2/3 E_well", "IEC,RIDER95",
                   {}, "S", 2.0)
S_PW_CUSP = scaling("polywell_cusp_loss", "Electron loss through 14 cusps of area pi*rho_e*rho_i each (hybrid "
                    "gyroradius); wiffle-ball trapping claims are unpublished in refereed form",
                    "IEC,LAB", {}, "S", 10.0)
S_RIDER = scaling("rider_nonequilibrium", "Power to hold a non-Maxwellian ion distribution against ion-ion "
                  "collisions, 1.5 n_i Ti V / tau_ii (Rider 1995)", "RIDER95", {}, "E", 2.0)
S_PW_BETA = scaling("polywell_beta", "Electron pressure below the cusp field pressure B^2/2mu0", "IEC", {}, "S", 1.5)


def _gridded(p, ctx, fuel, info):
    V, I, x = p.get("V_kV", 200.0), p.get("I_A", 0.1), p.get("x_scale", 1.0)
    r_c = p.get("r_c", 0.1)
    r_a = p.get("r_a_over_r_c", 2.5) * r_c
    if min(V, I, x, r_c) <= 0 or r_a <= r_c:
        raise ValueError("geometry: non-positive voltage, current or grid, or anode inside cathode")
    rate = ctx.use(S_HOMER, 3.8e8, V_kV=V, I_A=I, x_scale=x)
    N_DD = rate * (I / 0.1) * sigma_bh("DDn", V / 2) / sigma_bh("DDn", 100.0) * x
    if x > 1.2:
        N_DD = ctx.use(S_SCALEUP, N_DD)
    if fuel == "DD":
        P_fus = N_DD * DD_MEV * ph.MEV / 1e6
        f_n = ph.NEUTRON_MEV["DDn"] / DD_MEV
        N_n = N_DD
    elif fuel == "DT":
        ratio = ctx.use(S_BEAM_FUEL, 0.25 * (sigma_bh("DT", 0.6 * V) + sigma_bh("DT", 0.4 * V))
                        / sigma_bh("DDn", 0.5 * V))
        N_n = N_DD * ratio
        P_fus = N_n * ph.Q_MEV["DT"] * ph.MEV / 1e6
        f_n = ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"]
    elif fuel == "pB11":
        ratio = ctx.use(S_BEAM_FUEL, 0.5 * sigma_pb(11 / 12 * V) / sigma_bh("DDn", 0.5 * V))
        ctx.use(S_PB_BEAM, 1.0)
        P_fus = N_DD * ratio * ph.Q_MEV["pB"] * ph.MEV / 1e6
        f_n, N_n = 0.0, 0.0
    else:
        raise ValueError(f"geometry: unknown fuel {fuel!r}")
    P_in = V * I / 1e3                                                        # MW
    d_gap = r_a - r_c
    m_ion = (2.014 if fuel != "pB11" else 1.007) * ph.AMU
    J_cl = 4 * ph.EPS0 / 9 * math.sqrt(2 * ph.E_CH / m_ion) * (V * 1e3) ** 1.5 / d_gap ** 2
    I_cl = ctx.use(S_CHILD, J_cl * 4 * math.pi * r_c * r_a)
    ctx.margin("space_charge", I / I_cl)
    A_wire = (1 - 0.95) * 4 * math.pi * r_c ** 2 * math.pi
    P_grid = ctx.use(S_GRID, 0.3 * 5.670e-8 * 3000.0 ** 4 * A_wire) / 1e6     # MW
    ctx.margin("grid_heat", P_in / P_grid)
    info.update(V_kV=V, I_A=I, n_rate=N_n, N_DD=N_DD, n_per_W=N_n / (P_in * 1e6), I_child_A=I_cl,
                P_grid_max=P_grid, Q_sci=P_fus / P_in)
    d = Design(name=p.get("name", "iec_gridded"), geom=Geometry("sphere", r=r_a), P_fus=P_fus, f_n=f_n,
               blanket="flibe" if fuel == "DT" else "thin", magnet="none", B0=0.0, fuel=fuel,
               P_drv_el=P_in / 0.9, P_drv_heat=P_in, C_driver=1.0 + 0.5 * P_in)
    return d


def _polywell(p, ctx, fuel, info):
    r, B, n_e, E_w = p.get("r_coil", 1.0), p.get("B_T", 2.0), p.get("n_e", 1e20), p.get("E_well_kV", 100.0)
    magnet = p.get("magnet", "copper")
    if min(r, B, n_e, E_w) <= 0:
        raise ValueError("geometry: non-positive polywell parameter")
    Ti = ctx.use(S_PW_ION, 2 / 3 * E_w)
    Te = E_w / 3
    V = 4 / 3 * math.pi * r ** 3
    if fuel == "DD":
        ctx.use(ph.S_BH["DDn"], 1.0, T_keV=Ti)
        n_i = n_e
        p_fus = 0.5 * n_i ** 2 * (float(ph.sigv_bh("DDn", Ti)) * ph.Q_MEV["DDn"]
                                 + float(ph.sigv_bh("DDp", Ti)) * ph.Q_MEV["DDp"]) * ph.MEV
        p_n = 0.5 * n_i ** 2 * float(ph.sigv_bh("DDn", Ti)) * ph.NEUTRON_MEV["DDn"] * ph.MEV
        Zeff, A, Z = 1.0, 2.0, 1.0
    elif fuel == "DT":
        ph.check_rates(ctx, "DT", Ti)
        n_i = n_e
        p_fus = 0.25 * n_i ** 2 * float(ph.sigv_bh("DT", Ti)) * ph.Q_MEV["DT"] * ph.MEV
        p_n = p_fus * ph.NEUTRON_MEV["DT"] / ph.Q_MEV["DT"]
        Zeff, A, Z = 1.0, 2.5, 1.0
    elif fuel == "pB11":
        ph.check_rates(ctx, "pB11", Ti)
        n_p = n_e / 1.75                                  # n_B / n_p = 0.15
        n_B = 0.15 * n_p
        n_i = n_p + n_B
        p_fus = n_p * n_B * float(ph.sigv_pb(Ti)) * ph.Q_MEV["pB"] * ph.MEV
        p_n = 0.0
        Zeff, A, Z = (n_p + 25 * n_B) / n_e, 1.0, 1.0
    else:
        raise ValueError(f"geometry: unknown fuel {fuel!r}")
    P_fus = p_fus * V / 1e6
    if not P_fus > 0:
        raise ValueError("geometry: no fusion")
    P_br = ctx.use(ph.S_BREMS, float(ph.brems(n_e, Te, Zeff)) * V / 1e6, Te_keV=Te)
    v_e = math.sqrt(2 * E_w * ph.KEV / ph.ME)
    v_i = math.sqrt(2 * Ti * ph.KEV / (A * ph.AMU))
    rho_e = ph.ME * v_e / (ph.E_CH * B)
    rho_i = A * ph.AMU * v_i / (Z * ph.E_CH * B)
    A_loss = ctx.use(S_PW_CUSP, 14 * math.pi * rho_e * rho_i)
    P_e = 0.25 * n_e * v_e * A_loss * E_w * ph.KEV / 1e6
    tau = float(ph.tau_ii(n_i, Ti, A=A, Z=Z))
    P_rider = ctx.use(S_RIDER, 1.5 * n_i * Ti * ph.KEV * V / tau / 1e6)
    ctx.margin("rider_nonequilibrium", P_rider / P_fus)
    ctx.margin("polywell_beta", n_e * E_w * ph.KEV / ctx.use(S_PW_BETA, B ** 2 / (2 * MU0)))
    NI = 2 * B * r / MU0
    kAm = 6 * NI / 1e3 * 2 * math.pi * r
    P_coil = 6 * 0.34 * NI * 2 * math.pi * r / 1e6 if magnet == "copper" else 0.0
    P_heat = P_e + P_br + P_rider
    info.update(Ti_keV=Ti, n_e=n_e, P_brems=P_br, P_cusp=P_e, P_rider=P_rider, tau_ii=tau,
                Q_sci=P_fus / P_heat, n_rate=p_n * V / (ph.NEUTRON_MEV["DT" if fuel == "DT" else "DDn"] * ph.MEV)
                if p_n > 0 else 0.0)
    d = Design(name=p.get("name", "polywell"), geom=Geometry("sphere", r=2 * r), P_fus=P_fus,
               P_heat=P_heat, eta_heat=0.9, f_n=p_n / p_fus,
               blanket="flibe" if fuel == "DT" else "thin", magnet=magnet, B0=B, coil_kAm=kAm,
               P_coil_el=P_coil, fuel=fuel)
    return d


def model(p, ctx):
    fuel, kind = p.get("fuel", "DD"), p.get("kind", "gridded")
    info = {}
    if kind == "gridded":
        d = _gridded(p, ctx, fuel, info)
    elif kind == "polywell":
        d = _polywell(p, ctx, fuel, info)
    else:
        raise ValueError(f"geometry: unknown kind {kind!r}")
    return d, info


PARAMS = {
    "kind": Param(choices=("gridded", "polywell")),
    "fuel": Param(choices=("DD", "DT", "pB11")),
    # gridded
    "V_kV": Param(10.0, 300.0, log=True, doc="cathode voltage, kV"),
    "I_A": Param(0.01, 100.0, log=True, doc="cathode current, A"),
    "x_scale": Param(0.2, 1e6, log=True, doc="neutrons per ampere relative to HOMER at the same voltage"),
    "r_c": Param(0.05, 2.0, log=True, doc="cathode grid radius, m (anode 2.5x)"),
    # polywell
    "r_coil": Param(0.3, 3.0, log=True, doc="polywell coil radius, m"),
    "B_T": Param(0.5, 10.0, log=True, doc="field at the coil centres, T"),
    "n_e": Param(1e18, 1e22, log=True, doc="electron density in the well, m^-3"),
    "E_well_kV": Param(10.0, 300.0, log=True, doc="potential well depth, kV"),
    "magnet": Param(choices=("copper", "hts")),
}

FAMILY = Family("iec", "Inertial electrostatic confinement (gridded / polywell)", model, PARAMS,
                {}, __doc__)

VALIDATION = [
    dict(name="HOMER gridded IEC (Fancher 2018)", family="iec", src="FANCHER2018",
         params=dict(kind="gridded", fuel="DD", V_kV=200.0, I_A=0.1, x_scale=1.0, r_c=0.1),
         published={"n_rate": (3.8e8, 0.05), "n_per_W": (1.9e4, 0.05)},
         note="calibration point: the anchor of the gridded rate"),
    dict(name="HOMER at 175 kV (Michalak)", family="iec", src="FANCHER2018",
         params=dict(kind="gridded", fuel="DD", V_kV=175.0, I_A=0.1, x_scale=1.0, r_c=0.1),
         published={"n_rate": (3.3e8, 0.2)},
         note="checks the voltage scaling through the D-D cross section against a second measured point"),
]
