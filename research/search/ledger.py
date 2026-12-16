"""Whole-plant energy ledger and cost for any concept.

This is reactor/plant.py generalised. For a D-T tokamak with no direct conversion and no pulsed
driver it gives the same numbers as plant.power_ledger and plant.cost (tests/test_ledger.py checks
both ARC cases to 1e-9). What it adds:

  * any fuel: the neutron share f_n of fusion power comes from the fuel, not 14.07/17.59;
  * direct conversion: a share f_dc of the charged-particle and heating power leaves along open
    field lines (or as a pulse's expanding plasma) into a converter of efficiency eta_dc; the rest
    of that stream is heat;
  * pulsed drivers (pulsed power, lasers, liners): cycle-averaged wall-plug draw net of the energy
    recovered, and the share of driver energy that ends up as heat in the coolant;
  * magnets: HTS (20 K), LTS (4.5 K), copper (resistive power, no cryo) or none;
  * geometry: torus (plant.py's), cylinder (mirrors, pinches, FRCs) or sphere (ICF, IEC); the
    fusion-island masses scale from ARC's by first-wall area and blanket volume as in plant.py;
  * blanket: FLiBe (ARC), thin (aneutronic fuels: a coolant shell, no breeding) or none.

All powers MW, energies MJ, lengths m, costs M$ (2024).
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reactor"))
import plant  # noqa: E402

from plant import Assumptions, CostAssumptions, ARC_REF, MU0, RHO_W  # noqa: E402,F401

F_N_DT = plant.F_NEUTRON

# ------------------------------------------------------------------ the harness's plant assumptions
# Every concept in the search is scored on reactor/plant.py's ledger with plant.py's own house loads,
# cryoplant, dwell treatment and heating wall-plug efficiencies (Assumptions() defaults: ICRF 0.70,
# LHCD 0.36, ECRH 0.35, NBI 0.25), so a design's Q_eng sits beside the reactor design's. ETA_HEAT = 0.5
# switches every heating system to one wall-plug, the convention of reactor/benchmark.md; it is not the
# default because plant.py's ARC V0 figure (2.41) rests on ICRF at 0.70 and reads 2.00 at 0.5
# (calibrate.py prints both). Drivers that are not plasma heating (a centrifugal drive, a polywell's
# electron guns, pulsed-power banks) keep their own efficiencies.
ETA_HEAT = None

# A pulsed tokamak's cycle, from plant.PULSED_EXAMPLE: 300 s dwell, 60 s ramps up and down.
PULSE = dict(t_dwell=plant.PULSED_EXAMPLE.t_dwell, t_ramp_up=plant.PULSED_EXAMPLE.t_ramp_up,
             t_ramp_down=plant.PULSED_EXAMPLE.t_ramp_down)


def harness_assumptions(**kw) -> Assumptions:
    """plant.py's Assumptions with the harness's heating wall-plug (see ETA_HEAT)."""
    if ETA_HEAT is not None:
        kw.setdefault("eta_heat", ETA_HEAT)
    return Assumptions(**kw)


def heat_wallplug(system: str) -> float:
    """Wall-plug efficiency of one heating system under the harness (for families that build their own
    heating draw): ETA_HEAT, or plant.py's per-system value when ETA_HEAT is None."""
    return ETA_HEAT if ETA_HEAT is not None else plant.Assumptions().eta_wp[system]


# ------------------------------------------------------------------ geometry
@dataclass(frozen=True)
class Geometry:
    """Plasma boundary. torus: R0, a, kappa; cylinder: r (radius) and L (length); sphere: r."""
    kind: str
    R0: float = 0.0
    a: float = 0.0
    kappa: float = 1.0
    r: float = 0.0
    L: float = 0.0

    def surface(self, d):
        if self.kind == "torus":
            return plant._surface(self.R0, self.a, self.kappa, d)
        if self.kind == "cylinder":
            rr = self.r + d
            return 2 * math.pi * rr * self.L + 2 * math.pi * rr ** 2
        if self.kind == "sphere":
            return 4 * math.pi * (self.r + d) ** 2
        raise ValueError(self.kind)

    def shell_volume(self, d_in, d_out):
        if self.kind == "torus":
            return plant._shell_volume(self.R0, self.a, self.kappa, d_in, d_out)
        if self.kind == "cylinder":
            v = lambda d: math.pi * (self.r + d) ** 2 * (self.L + 2 * d)
            return v(d_out) - v(d_in)
        if self.kind == "sphere":
            return 4 / 3 * math.pi * ((self.r + d_out) ** 3 - (self.r + d_in) ** 3)
        raise ValueError(self.kind)

    @property
    def volume(self):
        if self.kind == "torus":
            return 2 * math.pi ** 2 * self.R0 * self.a ** 2 * self.kappa
        if self.kind == "cylinder":
            return math.pi * self.r ** 2 * self.L
        return 4 / 3 * math.pi * self.r ** 3

    @property
    def R_eq(self):
        """Size on plant.py's R0 scale (site loads, cryostat, labour scale with it): R0 for a torus,
        otherwise the ARC major radius scaled by the square root of the first-wall area."""
        if self.kind == "torus":
            return self.R0
        A_arc = plant._surface(ARC_REF["R0"], ARC_REF["a"], ARC_REF["kappa"], 0.0)
        return ARC_REF["R0"] * math.sqrt(self.surface(0.0) / A_arc)


ARC_GEOM = Geometry("torus", R0=ARC_REF["R0"], a=ARC_REF["a"], kappa=ARC_REF["kappa"])

# Blanket parts: thickness (m), FLiBe or not, energy multiplication on neutron power.
BLANKETS = {
    "flibe": dict(d=1.0, flibe=True, M_n=None),      # M_n from Assumptions (1.2) unless the design says
    "thin": dict(d=0.3, flibe=False, M_n=1.0),       # aneutronic: a cooled shell, no breeding
    "none": dict(d=0.0, flibe=False, M_n=1.0),       # experiment: no blanket at all
}
MAGNETS = {  # cold temperature (K), share of Carnot, conductor M$ per kA.m (A: lab estimates)
    "hts": dict(T=20.0, fc=0.20, c_kAm=50e-6),
    "lts": dict(T=4.5, fc=0.25, c_kAm=10e-6),
    "copper": dict(T=None, fc=None, c_kAm=2e-6),
    "none": dict(T=None, fc=None, c_kAm=0.0),
}


@dataclass
class Design:
    """What a family model hands to the ledger."""
    name: str
    geom: Geometry
    P_fus: float                       # MW, flat-top (pulsed-tokamak cycle) or cycle average (rep-rated)
    P_heat: float = 0.0                # MW absorbed in the plasma from continuous heating/drive
    f_n: float = F_N_DT                # neutron share of fusion power
    eta_heat: float | None = None      # wall plug of heating; None = plant.py's mix by `heating`
    heating: dict = field(default_factory=lambda: {"ICRF": 1.0})
    blanket: str = "flibe"
    M_n: float | None = None
    # direct conversion of charged-particle + heating power leaving the plasma
    f_dc: float = 0.0
    eta_dc: float = 0.6
    # pulsed driver, cycle-averaged
    P_drv_el: float = 0.0              # MW wall plug, net of recovered energy
    P_drv_heat: float = 0.0            # MW of driver energy deposited as heat in the coolant
    C_driver: float = 0.0              # M$ capital of the driver (banks, lasers, liner factory)
    # magnets
    magnet: str = "hts"
    B0: float = 0.0                    # torus: on-axis field (TF cost through plant.tf_coil)
    coil_kAm: float | None = None      # non-torus: conductor kA.m
    f_pf: float | None = None          # CS+PF share of coil cost; None = plant default (tori), 0.1 otherwise
    P_coil_el: float = 0.0             # MW resistive coil power (copper)
    P_extra: dict = field(default_factory=dict)   # other recirculating loads, MW
    # tokamak-style pulse (None = steady or rep-rated)
    t_flat: float | None = None
    t_dwell: float = 0.0
    t_ramp_up: float = 0.0
    t_ramp_down: float = 0.0
    E_CS_GJ: float | None = None
    fuel: str = "DT"



P_SITE_FLOOR = 8.0    # MW; LAB judgment: a plant needs buildings and control however small (the EU-DEMO 70.6 MW scaled to a 3 m class plant gives ~8 MW; ARC at 3.3 m gets 9.6, above the floor)


def _times(d: Design):
    return plant._times(d)


def _eta_heat(d: Design, asm: Assumptions):
    if d.eta_heat is not None:
        return d.eta_heat
    return plant.heating_wallplug(d, asm)


def power_ledger(d: Design, asm: Assumptions | None = None) -> dict:
    asm = asm or Assumptions()
    t = _times(d)
    tc = t["t_cycle"]
    bl = BLANKETS[d.blanket]
    M_n = d.M_n if d.M_n is not None else (bl["M_n"] if bl["M_n"] is not None else asm.M_n)

    P_n = d.f_n * d.P_fus
    P_ch = d.P_fus - P_n
    P_dc_in = d.f_dc * (P_ch + d.P_heat)
    P_dc_el = d.eta_dc * P_dc_in
    P_dc_waste = P_dc_in - P_dc_el                     # converter loss: heat at the end tanks
    P_wall_heat = M_n * P_n + P_ch + d.P_heat - P_dc_in + P_dc_waste
    P_th_burn = P_wall_heat + d.P_drv_heat
    P_pump = asm.f_pump * P_th_burn
    E_th = ((M_n * P_n + P_ch - P_dc_in + P_dc_waste) * t["t_burn_eq"]
            + d.P_heat * t["t_heat"] + d.P_drv_heat * tc + asm.f_pump_heat * P_pump * tc)

    if t["steady"] or t["t_dwell"] == 0 or asm.dwell_mode == "grid":
        E_turb_th = E_th
        P_gross_burn = asm.eta_th * (P_th_burn + asm.f_pump_heat * P_pump)
    elif asm.dwell_mode == "storage":
        P_turb = E_th / (tc + (1 - asm.eta_store) / asm.eta_store * t["t_dwell"])
        E_turb_th = P_turb * tc
        P_gross_burn = asm.eta_th * P_turb
    else:
        raise ValueError(asm.dwell_mode)
    E_dc = P_dc_el * t["t_burn_eq"]
    E_gross = asm.eta_th * E_turb_th + E_dc

    eta_h = _eta_heat(d, asm) if d.P_heat > 0 else 1.0
    P_hcd = d.P_heat / eta_h
    E_hcd = P_hcd * t["t_heat"] + asm.hcd_standby * P_hcd * t["t_dwell"]

    R_eq = d.geom.R_eq
    size = (R_eq / 3.3) ** 2
    mag = MAGNETS[d.magnet]
    if mag["T"] is not None:
        T_cold = asm.T_cold if d.magnet == "hts" else mag["T"]
        f_c = asm.f_carnot if d.magnet == "hts" else mag["fc"]
        ww = (asm.T_amb - T_cold) / T_cold / f_c
        ww_sh = (asm.T_amb - asm.T_shield) / asm.T_shield / asm.f_carnot_shield
        q_nuc = asm.f_coil_nuc * P_n
        q_static = asm.q_static_kW * 1e-3 * size
        q_ac = 0.0 if t["steady"] else asm.E_AC_MJ / tc
        Q_cold = q_nuc + q_static + q_ac
        Q_shield = asm.q_shield_kW * 1e-3 * size
        P_cryo = asm.P_cryo_override if asm.P_cryo_override is not None else Q_cold * ww + Q_shield * ww_sh
        P_magnet_ps = asm.P_magnet_ps
    else:
        ww, Q_cold, Q_shield, P_cryo = 0.0, 0.0, 0.0, 0.0
        P_magnet_ps = asm.P_magnet_ps if d.magnet == "copper" else 0.0
    E_cryo = P_cryo * tc

    if t["steady"]:
        E_CS = 0.0
    else:
        E_CS = 1e3 * (d.E_CS_GJ if d.E_CS_GJ is not None else asm.e_CS_GJ_per_m3 * R_eq ** 3)
    E_cs_grid = E_CS / asm.eta_ps - asm.f_CS_return * E_CS * asm.eta_ps
    P_cs_charge = (E_CS / asm.eta_ps / t["t_dwell"]) if t["t_dwell"] > 0 else 0.0

    E_pump = P_pump * tc
    p_fuel = asm.p_fuel_cycle * (0.3 if d.fuel == "pB11" else 1.0)
    P_fuel = p_fuel * d.P_fus
    # Buildings, control and site services scale with plant size, but not below a floor: a compact
    # plant still needs its control room, tritium/vacuum building services and HVAC (skeptic review:
    # the bare R^2 law gave sub-MW site loads to metre-scale machines).
    P_site_fixed = max(P_SITE_FLOOR, asm.P_site_ref * (R_eq / asm.R0_site_ref) ** 2)
    # Cooling water, air and balance of plant follow the power handled; the direct-converter's
    # electric output needs its own inverters and cooling, so it carries the same share.
    P_site_var = asm.f_site * (P_th_burn + P_dc_el)
    P_extra = sum(d.P_extra.values())
    P_fixed = P_fuel + P_magnet_ps + P_site_fixed + P_site_var + d.P_coil_el + d.P_drv_el + P_extra
    E_fixed = P_fixed * tc

    E_recirc = E_hcd + E_cryo + E_pump + E_cs_grid + E_fixed
    P_gross = E_gross / tc
    P_recirc = E_recirc / tc
    P_net = P_gross - P_recirc
    breakdown = {
        "heating and current drive": E_hcd / tc,
        "cryoplant": E_cryo / tc,
        "coolant pumps": E_pump / tc,
        "CS/PF recharge": E_cs_grid / tc,
        "tritium, fuelling, vacuum": P_fuel,
        "magnet supplies": P_magnet_ps,
        "buildings, site, control": P_site_fixed,
        "cooling water, air, BOP": P_site_var,
        "coil resistive power": d.P_coil_el,
        "pulsed driver": d.P_drv_el,
    }
    breakdown.update(d.P_extra)
    return dict(
        name=d.name, steady=t["steady"], t_cycle=tc, duty=t["t_burn_eq"] / tc,
        Q_plasma=d.P_fus / d.P_heat if d.P_heat else math.inf,
        P_n=P_n, P_alpha=P_ch, P_ch=P_ch, P_th_burn=P_th_burn, P_th_avg=E_th / tc,
        P_dc_el=P_dc_el, eta_heat=eta_h, cryo_W_per_W=ww, Q_cold_kW=Q_cold * 1e3,
        Q_shield_kW=Q_shield * 1e3, P_cryo=P_cryo, E_CS_MJ=E_CS, P_cs_charge=P_cs_charge,
        P_pump=P_pump, P_gross_burn=P_gross_burn, P_gross=P_gross, P_recirc=P_recirc, P_net=P_net,
        Q_eng=E_gross / E_recirc if E_recirc > 0 else math.inf, breakdown=breakdown,
        E_th=E_th, E_gross=E_gross, E_recirc=E_recirc, M_n=M_n,
    )


def cost(d: Design, led: dict, ca: CostAssumptions | None = None, *, c_dc_MWe=1.0) -> dict:
    """Overnight cost (M$) and COE, plant.cost's accounts with the geometry generalised.
    c_dc_MWe: direct converter, M$ per MWe of converter output [A: lab estimate, no built
    converter at scale; TWDEC/venetian-blind studies quote 0.5-2 $/W]."""
    ca = ca or CostAssumptions()
    fab = ca.basis == "fabricated"
    P_et = led["P_gross_burn"] + led["P_dc_el"]
    P_net = led["P_net"]
    r = ARC_REF
    g = d.geom
    bl = BLANKETS[d.blanket]
    d_bl = ca.d_blanket if d.blanket == "flibe" else bl["d"]
    ref = ARC_GEOM
    s_vv = g.surface(0.0) / ref.surface(0.0)
    s_tank = g.surface(d_bl) / ref.surface(r["d_blanket"]) if d.blanket != "none" else 0.0
    v_bl = g.shell_volume(0.0, d_bl) / ref.shell_volume(0.0, r["d_blanket"]) if d_bl > 0 else 0.0
    V_sh = g.shell_volume(d_bl, d_bl + ca.d_shield) if d.blanket != "none" else 0.0
    v_sh = V_sh / ref.shell_volume(r["d_blanket"], r["d_blanket"] + r["d_shield"])
    m_vv, m_tank = r["m_vv_t"] * s_vv * 1e3, r["m_tank_t"] * s_tank * 1e3
    m_flibe = ((r["V_flibe_tank"] * v_bl + r["V_flibe_hx"] * led["P_th_burn"] / r["P_th"]) * ca.rho_flibe
               if bl["flibe"] else 0.0)
    m_shield = r["m_shield_t"] * v_sh * 1e3 * (1.0 if d.f_n > 0.05 else 0.3)
    if ca.divertor == "arc":
        m_div = ca.t_divertor * ca.f_divertor_area * g.surface(0.0) * RHO_W
    else:
        m_div = ca.f_divertor_vol * 8 * math.pi * g.R_eq * (g.a or g.r) * 0.5 * RHO_W
    metal = (lambda m: m / 1e3 * ca.c_fab_t) if fab else (lambda m: m * ca.c_inconel_kg * ca.m_inconel)

    mag = MAGNETS[d.magnet]
    if g.kind == "torus" and d.coil_kAm is None and d.magnet != "none":
        tf = plant.tf_coil(g.R0, g.a, g.kappa, d.B0, ca.d_in, ca.d_out)
        kAm = tf["kAm"]
        M_struct = ca.k_virial * 7900 * tf["W_TF_GJ"] * 1e9 / ca.sigma_struct
    else:
        tf = None
        kAm = d.coil_kAm or 0.0
        M_struct = 0.0
    c_kAm = ca.c_hts_kAm if d.magnet == "hts" else mag["c_kAm"]
    tape = kAm * c_kAm
    coil = tape + M_struct / 1e3 * ca.c_fab_t if fab else tape * ca.mfr_coil * (1 + ca.f_coil_struct)
    f_pf = d.f_pf if d.f_pf is not None else (ca.f_pf if g.kind == "torus" else 0.1)

    acc = {}
    acc["22.01.01 vacuum vessel and first wall"] = metal(m_vv)
    acc["22.01.01 blanket tank"] = metal(m_tank)
    acc["22.01.02 shield"] = m_shield * ca.c_tih2_kg
    acc["22.01.03 TF coils"] = coil
    acc["22.01.03 CS and PF coils"] = f_pf * coil
    acc["22.01.04 heating and current drive"] = d.P_heat * ca.c_hcd_MW
    acc["22.01.05 pulsed driver"] = d.C_driver
    acc["22.01.06 cryostat and vacuum pumping"] = ca.c_cryostat_vac * (g.R_eq / 3.3) ** 2
    acc["22.01.07 power supplies"] = (ca.c_power_supplies_MW * d.P_fus
                                      + ca.c_coil_ps_MW * (led["breakdown"]["magnet supplies"]
                                                           + led["P_cs_charge"] + d.P_coil_el))
    acc["22.01.08 divertor"] = (m_div / 1e3 * ca.c_fab_t) if fab else m_div * ca.c_w_kg * ca.m_w * ca.k_div_complexity
    acc["22.01.09 direct converter"] = c_dc_MWe * led["P_dc_el"]
    acc["22.01.11 installation"] = ca.labour_rate * (6000 * ca.construction_years + 6700 * g.R_eq)
    acc["22.03 cryoplant"] = led["P_cryo"] * ca.c_cryo_MWe
    acc["22.05 fuel handling"] = ca.c_fuel_handling * (0.3 if d.fuel == "pB11" else 1.0)
    acc["22.07 instrumentation and control"] = ca.c_ic
    acc["21 buildings"] = ca.c21_buildings * P_et
    acc["23 turbine plant"] = ca.c23_turbine * led["P_gross_burn"]
    acc["24 electrical plant"] = ca.c24_electric * P_et
    acc["25 miscellaneous plant"] = ca.c25_misc * P_et
    acc["26 heat rejection"] = ca.c26_heat_rej * led["P_gross_burn"]
    acc["27 FLiBe inventory"] = m_flibe * ca.c_flibe_kg
    for k in ("22.01.05 pulsed driver", "22.01.09 direct converter"):
        if acc[k] == 0:
            del acc[k]
    direct = sum(acc.values())
    acc["29 contingency"] = ca.f_contingency * direct
    cas20 = direct + acc["29 contingency"]
    p = max(P_net, 0.0)
    acc["30 indirect services"] = ca.c30_per_yr * ca.construction_years * math.sqrt(150 * p)
    acc["40 owner's costs"] = ca.f_owner * cas20
    cas23_28 = sum(v for k, v in acc.items() if k[:2] in ("23", "24", "25", "26", "27", "28"))
    acc["50 supplementary"] = (1 + ca.f50_contingency) * (ca.c50_fixed + ca.f50_spares * cas23_28
                                                          + ca.c50_fuel_per_MW * p)
    overnight = cas20 + acc["30 indirect services"] + acc["40 owner's costs"] + acc["50 supplementary"]
    T = ca.construction_years
    idc = overnight * (((1 + ca.interest) ** T - 1) / (ca.interest * T) - 1)
    total_capital = overnight + idc
    replaceable = acc["22.01.01 vacuum vessel and first wall"] + acc["22.01.08 divertor"]
    annual = dict(capital=ca.crf * total_capital, om=ca.om_kW_yr * p * 1e3 / 1e6,
                  replacement=replaceable * ca.capacity_factor / ca.vv_life_fpy)
    MWh = 8760 * ca.capacity_factor * P_net
    coe = (sum(annual.values()) * 1e6 / MWh) if P_net > 0 else math.inf
    return dict(accounts=acc, overnight=overnight, idc=idc, total_capital=total_capital,
                per_kWe_net=overnight * 1e3 / P_net if P_net > 0 else math.inf,
                annual=annual, COE=coe, tf=tf, kAm=kAm,
                masses_t=dict(vacuum_vessel=m_vv / 1e3, blanket_tank=m_tank / 1e3, flibe=m_flibe / 1e3,
                              shield=m_shield / 1e3, divertor=m_div / 1e3, tf_structure=M_struct / 1e3),
                V_shield=V_sh)


def evaluate(d: Design, asm: Assumptions | None = None, ca: CostAssumptions | None = None) -> dict:
    led = power_ledger(d, asm)
    c = cost(d, led, ca)
    return dict(led, cost=c, COE=c["COE"], overnight=c["overnight"])


def from_operating_point(op: plant.OperatingPoint) -> Design:
    """A plant.py tokamak operating point as a Design (used by the equivalence test)."""
    return Design(name=op.name, geom=Geometry("torus", R0=op.R0, a=op.a, kappa=op.kappa), P_fus=op.P_fus,
                  P_heat=op.P_heat, heating=dict(op.heating), B0=op.B0, t_flat=op.t_flat, t_dwell=op.t_dwell,
                  t_ramp_up=op.t_ramp_up, t_ramp_down=op.t_ramp_down, E_CS_GJ=op.E_CS_GJ)
