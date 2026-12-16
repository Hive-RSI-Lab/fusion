"""Plant energy ledger and cost model for a D-T tokamak power plant (rung R4).

One call turns an operating point into cycle-averaged net electric power, engineering gain
and cost of electricity:

    from plant import OperatingPoint, evaluate
    r = evaluate(OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2))
    r["P_net"], r["Q_eng"], r["COE"]          # MWe cycle average, -, $/MWh

    python reactor/plant.py                   # validation, Astra's cases, power-flow and cost tables
    python reactor/plant.py --P_fus 700 --P_heat 35 --t_flat 900 --t_dwell 60   # any point

Definitions (cycle = ramp-up + flat-top + ramp-down + dwell; steady state when t_flat is None):
    E_gross   electric energy from the turbine over one cycle
    E_recirc  electric energy the plant itself uses over one cycle (heating, cryo, pumps, CS recharge, ...)
    P_net   = (E_gross - E_recirc) / t_cycle      cycle-averaged net electric power
    Q_eng   = E_gross / E_recirc                  cycle-averaged engineering gain
    COE     = (capital recovery + O&M + replacements) / (8760 h * capacity factor * P_net)

Every assumption carries a tag and a source in its field metadata: [M] measured on a built system,
[E] extrapolated from a design study or a measured system, [A] an assumption with its reason.
Sources are keys in SOURCES. `assumption_table()` prints them all.
"""
from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, field, fields, replace, asdict

MU0 = 4e-7 * math.pi
F_NEUTRON = 14.07 / 17.59      # D-T: neutron share of fusion energy (14.07 MeV of 17.59 MeV)
RHO_W = 19300.0               # tungsten density, kg/m^3

SOURCES = {
    "ARC1": "Sorbom et al., Fusion Eng. Des. 100 (2015) 378, arXiv:1409.3540 (ARC V0).",
    "ARC3": "Hillesheim et al., J. Plasma Phys. 92 (2026) E69, doi:10.1017/S0022377826101706 (ARC 2026).",
    "PYFECONS": "PyFECONs costing code, Woodruff Scientific, github.com/Woodruff-Scientific-Ltd/PyFECONS "
                "commit be2d6ef (2026-01-20); FECONs framework arXiv:2601.21724.",
    "LEARN": "Experience rates for fusion cost, Nature Energy (2026), doi:10.1038/s41560-026-02023-8.",
    "ASTRA": "research/reviews/astra-concept-2026-12-14.md, calculation 1 (screening assumptions).",
    "MINUCCI": "Minucci et al., Electrical loads and power systems for the DEMO nuclear fusion project, "
               "Energies 13 (2020) 2269, doi:10.3390/en13092269 (Table 2, s.5).",
    "SICCINIO": "Siccinio et al., Development of a plasma scenario for the EU-DEMO, EUROfusion "
                "WPPMI-CPR(18) 19371 (2018 baseline: R0 8.94 m, 2 GW fusion, 500 MWe net, 2 h burn).",
    "BARUCCA": "Barucca et al., Pre-conceptual design of EU DEMO balance of plant systems: objectives and "
               "challenges (HCPB thermal 2366.2 MW, Table 1).",
    "FRANKE": "Franke et al., Heating & current drive efficiencies, TBR and RAMI considerations for DEMO, "
              "EUROfusion WPPMI-CP(16) 15725 (SOFT 2016).",
    "BOTTURA": "Bottura et al., HTS internally cooled cable for the Muon Collider target solenoid, "
               "arXiv:2410.16779 (cryoplant efficiency at 20 K).",
    "STROBRIDGE": "Strobridge, Cryogenic refrigerators: an updated survey, NBS Technical Note 655 (1974), "
                  "doi:10.6028/NBS.TN.655.",
    "KUANG": "Kuang et al., Conceptual design study for heat exhaust management in the ARC fusion pilot "
             "plant, Fusion Eng. Des. 137 (2018) 221, arXiv:1809.10555.",
    "GAIO": "Gaio and the EU DEMO WPPES team, Electrical power management, 8th IAEA DEMO Programme "
            "Workshop (2022) (CS/PF stored energy ~4 GJ).",
    "CPI": "US BLS CPI-U annual averages: 2014 236.736, 2024 313.689 (ratio 1.325).",
    "LAB": "Lab choice for this model; reason given in the field note.",
    "NEUTRONICS": "reactor/neutronics.md, region split from reactor/neutronics/region_split.py (OpenMC 0.16.0, "
                  "ENDF/B-VIII.0, coupled neutron-photon, 3-D Miller-D torus on ARC's build).",
    "BLANKETGAIN": "research/novel/r2/blanket-gain, results/geom_scan.json case torus__FLiBe90+Be20_t100 (OpenMC "
                   "0.16.0, ENDF/B-VIII.0, 1-D torus stack with no ports); 3-D TBR factor 0.92 from its benchmark B2.",
    "USGS": "U.S. Geological Survey, Mineral Commodity Summaries 2026, Beryllium (annual average unit value of "
            "beryllium-copper master alloy, $ per kg of contained Be: 1,500 in 2024, 1,600 in 2025e; US apparent "
            "consumption 230 t in 2025).",
}


def A(value, tag, src, why=""):
    """A dataclass field that carries its provenance."""
    return field(default=value, metadata=dict(tag=tag, src=src, why=why))


@dataclass
class OperatingPoint:
    """What the design scan hands over. Powers in MW, lengths in m, field in T, times in s."""
    P_fus: float                    # fusion power during flat-top
    P_heat: float                   # heating and current drive absorbed in the plasma
    R0: float = 3.3
    a: float = 1.13
    kappa: float = 1.84
    B0: float = 9.2                 # vacuum toroidal field on axis
    heating: dict = field(default_factory=lambda: {"ICRF": 1.0})   # absorbed-power share by system
    t_flat: float | None = None     # flat-top length; None = steady state (no cycle)
    t_dwell: float = 0.0            # time between pulses with no plasma
    t_ramp_up: float = 0.0          # current/power ramp-up, fusion power rises linearly
    t_ramp_down: float = 0.0
    E_CS_GJ: float | None = None    # CS/PF energy swing per pulse; None = scaled from R0 (see Assumptions)
    name: str = ""


@dataclass
class Assumptions:
    # ---- thermal side
    M_n: float = A(1.2, "E", "ASTRA", "blanket energy multiplication on neutron power, counting only heat taken out at blanket temperature (it feeds the cycle); ARC V0 FLiBe implies 1.34 [ARC1], ARC 2026 1.11 [ARC3], EU-DEMO HCPB ~1.18 [BARUCCA]. BLANKETS holds modelled options; with_blanket() sets it from one")
    M_low: float = A(0.0, "A", "LAB", "nuclear heat on neutron power taken out below blanket temperature (shield, cold structure); it goes to the cooling water, not the cycle, and is reported as P_th_low. It is ~1 % of the heat, so no extra load is charged for it")
    eta_th: float = A(0.40, "E", "ARC1", "thermal-to-electric efficiency of the power cycle (ARC 2026 uses 0.42 [ARC3])")
    # ---- heating and current drive: wall-plug efficiency, electric in to power absorbed in plasma
    eta_wp: dict = field(default_factory=lambda: {"ICRF": 0.70, "ECRH": 0.35, "LHCD": 0.36, "NBI": 0.25},
                         metadata=dict(tag="E", src="ARC1, FRANKE",
                                       why="ICRF 13.6/19 MW and LHCD 25/69.6 MW from ARC V0; ECRH 35 % and NBI 25 % are the ITER-like system values (DEMO targets ~50 %)"))
    eta_heat: float | None = A(None, "A", "LAB", "override: one wall-plug efficiency for all heating")
    hcd_standby: float = A(0.0, "A", "LAB", "heating electric draw during dwell, fraction of burn draw; sources are off between pulses")
    # ---- cryogenics: 20 K magnet loop and 80 K thermal shield
    T_cold: float = A(20.0, "E", "ARC1", "HTS magnet operating temperature, K")
    T_amb: float = A(300.0, "A", "LAB", "heat rejection temperature, K (Carnot reference of STROBRIDGE)")
    f_carnot: float = A(0.20, "E", "BOTTURA, ARC1", "20 K cryoplant efficiency as a fraction of Carnot: ~19 % for a 20 K HTS plant, ~25 % in ARC's 20 K loop (57 W/W)")
    f_coil_nuc: float = A(3.3e-5, "E", "ARC1", "share of neutron power deposited in the cold mass: 14 kW at 420 MW of neutrons (Table 4)")
    q_static_kW: float = A(10.7, "E", "ARC1", "static heat at 20 K, kW at R0 = 3.3 m, scaled by R0^2: joints 10 + radiation 0.7 (Table 4)")
    E_AC_MJ: float = A(1.0, "A", "LAB", "AC loss into the cold mass per pulse, MJ; no source found, small next to the nuclear heat (~13 kW x 900 s = 12 MJ)")
    q_shield_kW: float = A(160.0, "E", "ARC1", "80 K thermal-shield heat, kW at R0 = 3.3 m, scaled by R0^2 (Table 4)")
    T_shield: float = A(80.0, "E", "ARC1", "thermal-shield temperature, K (LN2 loop)")
    f_carnot_shield: float = A(0.29, "E", "ARC1", "80 K loop efficiency as a fraction of Carnot: 1.5 MW for 160 kW = 9.4 W/W")
    P_cryo_override: float | None = A(None, "A", "LAB", "override: cryoplant electric power, MW")
    # ---- coolant pumping
    f_pump: float = A(0.01, "A", "KUANG", "primary FLiBe pumping power as a fraction of thermal power: ARC's in-vessel loops need 3.05 MW (0.43 % of 708 MW) without the heat-exchanger loop and piping, doubled to cover them. Helium would be ~7 % [MINUCCI]")
    f_pump_heat: float = A(0.9, "A", "LAB", "share of pump work that ends up as heat in the coolant")
    # ---- other plant loads (MW electric, run the whole cycle)
    p_fuel_cycle: float = A(15.2 / 2000, "E", "MINUCCI, SICCINIO", "tritium plant, fuelling, vacuum and tritium extraction per MW of fusion: 12.2 + 3.0 MW at EU-DEMO's 2000 MW")
    P_magnet_ps: float = A(2.0, "E", "ARC1", "magnet supplies and steady coil losses, MW (ARC's 2 MW AUX load in Table 4)")
    P_site_ref: float = A(70.6, "E", "MINUCCI", "EU-DEMO buildings 54.8 + site utilities 3.1 + plant control 3.6 + diagnostics 6.1 + radwaste 3.0 MW, scaled by (R0/8.94 m)^2 [SICCINIO]")
    R0_site_ref: float = A(8.94, "E", "SICCINIO", "EU-DEMO major radius for the site-load scaling, m")
    f_site: float = A(0.0435, "E", "MINUCCI", "loads that scale with thermal power: EU-DEMO auxiliaries 90.9 (cooling water, chilled water, compressed air; ITER-extrapolated) + balance of plant 12.0 MW over 2366 MW thermal [BARUCCA]")
    # ---- pulsed operation
    e_CS_GJ_per_m3: float = A(0.03, "A", "LAB", "CS/PF energy swing per pulse per R0^3 when E_CS_GJ is not given; EU-DEMO's coils swing ~4 GJ at R0^3 = 715 m^3 (0.006) [GAIO], 0.03 keeps margin for compact, high-field CS")
    eta_ps: float = A(0.9, "A", "LAB", "CS/PF power supply efficiency, each way; no source found")
    f_CS_return: float = A(0.0, "A", "LAB", "share of CS energy recovered at discharge; 0 = all lost (conservative)")
    dwell_mode: str = A("storage", "E", "MINUCCI", "'storage': a thermal store keeps the turbine running through the dwell (EU-DEMO's ESS); 'grid': turbine follows the burn and the grid covers the dwell")
    eta_store: float = A(0.95, "A", "LAB", "round-trip efficiency of the thermal store; no figure found, molten-salt stores lose a few % of heat")


@dataclass(frozen=True)
class Blanket:
    """One blanket choice. Multiplications are nuclear heat per source neutron (neutrons and photons) over
    14.06 MeV. M_hot is the heat taken out at blanket temperature (first wall, vessel and tank wall when FLiBe
    cools them, multiplier, breeder), which feeds the cycle; M_low is shield heat, a separate line. Coil heat is
    a cryoplant load (Assumptions.f_coil_nuc), not a gain. M_fw is the part of M_hot deposited in the first wall
    and the structure in front of the breeder: it sets the first wall's volumetric heating."""
    name: str
    M_hot: float
    M_low: float = 0.0
    M_fw: float | None = None
    TBR: float | None = None          # as computed by the source model
    TBR_3d: float | None = None       # 3-D estimate when the source model is 1-D; None = TBR is already 3-D
    t_be: float = 0.0                 # Be multiplier thickness behind the first wall, m (outboard; all round
                                      # when t_be_in is None)
    t_be_in: float | None = None      # inboard Be thickness (R < R0) when it differs from t_be, m
    d_in_add: float = 0.0             # extra inboard build over the design case (ARC build, 3 cm Be), m
    d_out_add: float = 0.0            # extra outboard build, m
    src: str = "LAB"
    note: str = ""
    provisional: bool = False         # True = not from this lab's own neutronics model; cannot pass R2


BLANKETS = {
    "assumed": Blanket("assumed M 1.2", M_hot=1.2, src="ASTRA",
                       note="screening value; no Be inventory or build change"),
    # afbeb's design case (neutronics.md): ARC build, 3 cm Be, 51 cm WC+B4C inboard shield, 90 % Li-6.
    # Regions: first wall (W) 0.019, vessel (Inconel VV + tank wall) 0.252, blanket (FLiBe + Be) 0.919,
    # shield 0.011, coils 2e-6; total 1.201 +- 0.001. FLiBe cools the first wall and vessel as in ARC.
    "design": Blanket("design 3 cm Be (own neutronics)", M_hot=0.019 + 0.252 + 0.919, M_low=0.011,
                      M_fw=0.019 + 0.252, TBR=1.186, t_be=0.03, src="NEUTRONICS",
                      note="3-D; first wall and vessel at blanket temperature (FLiBe-cooled, as ARC); 0.919 "
                           "if the vessel is cooled some other way"),
    # blanket-gain track, torus FLiBe90+Be20_t100 (MeV per source neutron): armour 1.500, fw 3.295,
    # multiplier 9.392, breeder 8.248, back plate 0.011, shield 0.019; TBR 1.1765 +- 0.0042.
    "be20_provisional": Blanket("FLiBe90 + 20 cm Be (blanket-gain, provisional)",
                                M_hot=(1.500 + 3.295 + 9.392 + 8.248 + 0.011) / 14.06, M_low=0.019 / 14.06,
                                M_fw=(1.500 + 3.295) / 14.06, TBR=1.1765, TBR_3d=1.1765 * 0.92, t_be=0.20,
                                d_in_add=0.17, d_out_add=0.17, src="BLANKETGAIN", provisional=True,
                                note="1-D stack with no ports or vessel; 3-D TBR estimate 1.08 is under 1.10; "
                                     "not benchmarked beyond ~5 cm of solid Be; 20 cm all round moves the "
                                     "inboard coil 17 cm inward of the design case"),
    # blanket-gain track, torus with Be20 outboard and Be10 inboard fitted into ARC's 82.97 cm inboard space
    # (results/review_torus_fit.csv): M_bb 1.5323, M_all 1.5366, TBR 1.2690. The lead's design choice is 20 cm
    # out and 3 cm in; afbeb's 3-D case of that choice is "be20out" below. Kept for comparison.
    "be20out_provisional": Blanket("FLiBe90 + 20 cm Be out / 10 cm in (blanket-gain, provisional)",
                                   M_hot=1.5323, M_low=1.5366 - 1.5323, M_fw=(1.500 + 3.295) / 14.06,
                                   TBR=1.2690, TBR_3d=1.2690 * 0.94, t_be=0.20, t_be_in=0.10,
                                   d_in_add=0.0, d_out_add=0.17, src="BLANKETGAIN", provisional=True,
                                   note="torus stack with no ports or vessel; a 4 % port takes M and TBR down "
                                        "~6 %; first-wall share taken from the Be20 stack; 10 cm inboard where "
                                        "the design choice is 3 cm, so M is on the high side"),
    # afbeb's 3-D cases (neutronics.md, "Energy multiplication by region"; runs/scan/summary.csv, e96bbca):
    # ARC build, 90 % Li-6 FLiBe, 51 cm WC+B4C inboard shield, port-free, errors +-0.001 (1 sigma).
    # be20out_wcb4c: 20 cm Be outboard, 3 cm inboard (the lead's design choice); FW 0.019, VV 0.246,
    # blanket 1.169, shield 0.011; TBR 1.404. Inboard build as the design case.
    "be20out": Blanket("20 cm Be out / 3 cm in (own neutronics)", M_hot=0.019 + 0.246 + 1.169, M_low=0.011,
                       M_fw=0.019 + 0.246, TBR=1.404, t_be=0.20, t_be_in=0.03, d_in_add=0.0, d_out_add=0.17,
                       src="NEUTRONICS",
                       note="3-D, port-free; FW and vessel at blanket temperature (1.169 for FLiBe + Be alone); "
                            "Be-sphere C/E 0.97-1.04 adds ~4 %; coil life 9.3 FPY as the design case"),
    # be20_wcb4c: 20 cm Be all round; FW 0.019, VV 0.245, blanket 1.281, shield 0.003; TBR 1.465; +17 cm inboard.
    "be20": Blanket("20 cm Be all round (own neutronics)", M_hot=0.019 + 0.245 + 1.281, M_low=0.003,
                    M_fw=0.019 + 0.245, TBR=1.465, t_be=0.20, d_in_add=0.17, d_out_add=0.17, src="NEUTRONICS",
                    note="3-D, port-free; 17 cm more inboard build; coil life 63 FPY"),
    # 4 % port open area, factors from the blanket-gain review (TBR x0.93-0.955, M x0.93-0.94; not checked by
    # the neutronics model). Each row takes the end that makes its answer decisive: be20out the high end (if it
    # fails there it fails over the whole range), be20 the low end (if it passes there it passes throughout).
    "be20out_ports4": Blanket("20 cm Be out / 3 cm in, 4 % ports, M x0.94 (own neutronics)",
                              M_hot=(0.019 + 0.246 + 1.169) * 0.94, M_low=0.011, M_fw=(0.019 + 0.246) * 0.94,
                              TBR=1.404 * 0.955, t_be=0.20, t_be_in=0.03, d_in_add=0.0, d_out_add=0.17,
                              src="NEUTRONICS",
                              note="port factors from the blanket-gain review, high end; 0.93 gives M 1.334"),
    "be20_ports4": Blanket("20 cm Be all round, 4 % ports, M x0.93 (own neutronics)",
                           M_hot=(0.019 + 0.245 + 1.281) * 0.93, M_low=0.003, M_fw=(0.019 + 0.245) * 0.93,
                           TBR=1.465 * 0.93, t_be=0.20, d_in_add=0.17, d_out_add=0.17, src="NEUTRONICS",
                           note="port factors from the blanket-gain review, low end; 0.94 gives M 1.452"),
}


def with_blanket(blanket: Blanket | str, asm: Assumptions | None = None, ca: CostAssumptions | None = None):
    """(Assumptions, CostAssumptions) with a blanket option applied: its multiplications in the ledger, its
    Be layer in the cost, and its extra radial build in the TF coil size."""
    b = BLANKETS[blanket] if isinstance(blanket, str) else blanket
    asm = replace(asm or Assumptions(), M_n=b.M_hot, M_low=b.M_low)
    ca = ca or CostAssumptions()
    ca = replace(ca, t_be=b.t_be, t_be_in=b.t_be_in, d_in=ca.d_in + b.d_in_add, d_out=ca.d_out + b.d_out_add)
    return asm, ca


def blanket_summary(b: Blanket | str, op: OperatingPoint, ca: CostAssumptions | None = None) -> dict:
    """What a blanket choice means at one operating point: tritium breeding, Be inventory and cost, first-wall
    nuclear heat."""
    b = BLANKETS[b] if isinstance(b, str) else b
    ca = ca or CostAssumptions()
    P_n = F_NEUTRON * op.P_fus
    area = _surface(op.R0, op.a, op.kappa, 0.0)
    m_be = be_mass(op, b.t_be, ca, b.t_be_in)
    fw = None if b.M_fw is None else b.M_fw * P_n
    return dict(name=b.name, M_hot=b.M_hot, M_low=b.M_low, TBR=b.TBR, TBR_3d=b.TBR_3d if b.TBR_3d else b.TBR,
                be_t=m_be / 1e3, be_M=m_be * ca.c_be_kg * ca.m_be, P_fw_nuc=fw,
                q_fw_nuc=None if fw is None else fw / area, provisional=b.provisional, src=b.src)


# ----------------------------------------------------------------------------- energy ledger

def _times(op: OperatingPoint):
    """Cycle timing. Steady state is a 1 s 'cycle' that is all flat-top."""
    if op.t_flat is None:
        return dict(t_cycle=1.0, t_heat=1.0, t_burn_eq=1.0, t_dwell=0.0, steady=True)
    t_cycle = op.t_ramp_up + op.t_flat + op.t_ramp_down + op.t_dwell
    return dict(t_cycle=t_cycle,
                t_heat=op.t_ramp_up + op.t_flat + op.t_ramp_down,          # heating on whenever plasma is
                t_burn_eq=op.t_flat + 0.5 * (op.t_ramp_up + op.t_ramp_down),  # linear fusion-power ramps
                t_dwell=op.t_dwell, steady=False)


def heating_wallplug(op: OperatingPoint, asm: Assumptions) -> float:
    if asm.eta_heat is not None:
        return asm.eta_heat
    share = sum(op.heating.values())
    inv = sum(s / asm.eta_wp[k] for k, s in op.heating.items()) / share
    return 1.0 / inv


def power_ledger(op: OperatingPoint, asm: Assumptions | None = None) -> dict:
    """Cycle-integrated energy ledger. Returns flat-top powers (MW), cycle energies (MJ) and averages."""
    asm = asm or Assumptions()
    t = _times(op)
    tc = t["t_cycle"]

    P_n = F_NEUTRON * op.P_fus
    P_alpha = op.P_fus - P_n
    P_th_burn = asm.M_n * P_n + P_alpha + op.P_heat      # all heating ends up on the walls
    P_th_low = asm.M_low * P_n                            # shield heat: cooling water, not the cycle
    P_pump = asm.f_pump * P_th_burn                       # sized for the flat-top rating, runs all cycle
    # thermal energy into the coolant over one cycle
    E_th = ((asm.M_n * P_n + P_alpha) * t["t_burn_eq"] + op.P_heat * t["t_heat"]
            + asm.f_pump_heat * P_pump * tc)

    # turbine
    if t["steady"] or t["t_dwell"] == 0 or asm.dwell_mode == "grid":
        E_turb_th = E_th
        P_gross_burn = asm.eta_th * (P_th_burn + asm.f_pump_heat * P_pump)
    elif asm.dwell_mode == "storage":
        # turbine at constant power P; the store must take in P*t_dwell/eta to give back P*t_dwell
        P_turb = E_th / (tc + (1 - asm.eta_store) / asm.eta_store * t["t_dwell"])
        E_turb_th = P_turb * tc
        P_gross_burn = asm.eta_th * P_turb
    else:
        raise ValueError(f"dwell_mode {asm.dwell_mode!r}")
    E_gross = asm.eta_th * E_turb_th

    # heating and current drive
    eta_h = heating_wallplug(op, asm)
    P_hcd = op.P_heat / eta_h
    E_hcd = P_hcd * t["t_heat"] + asm.hcd_standby * P_hcd * t["t_dwell"]

    # cryoplant: heat at T times W/W = (T_amb - T) / T / f_carnot, for the 20 K loop and the 80 K shield
    ww = (asm.T_amb - asm.T_cold) / asm.T_cold / asm.f_carnot
    ww_sh = (asm.T_amb - asm.T_shield) / asm.T_shield / asm.f_carnot_shield
    size = (op.R0 / 3.3) ** 2
    q_nuc_MW = asm.f_coil_nuc * P_n                         # during burn only
    q_static_MW = asm.q_static_kW * 1e-3 * size
    q_ac_MW = 0.0 if t["steady"] else asm.E_AC_MJ / tc
    Q_cold_peak = q_nuc_MW + q_static_MW + q_ac_MW
    Q_shield = asm.q_shield_kW * 1e-3 * size
    if asm.P_cryo_override is not None:
        P_cryo = asm.P_cryo_override
    else:
        P_cryo = Q_cold_peak * ww + Q_shield * ww_sh       # plant sized for the peak, run at full power
    E_cryo = P_cryo * tc

    # central solenoid / PF energy per pulse
    if t["steady"]:
        E_CS = 0.0
    else:
        E_CS = 1e3 * (op.E_CS_GJ if op.E_CS_GJ is not None else asm.e_CS_GJ_per_m3 * op.R0 ** 3)
    E_cs_grid = E_CS / asm.eta_ps - asm.f_CS_return * E_CS * asm.eta_ps   # MJ drawn per cycle, net
    P_cs_charge = (E_CS / asm.eta_ps / t["t_dwell"]) if t["t_dwell"] > 0 else 0.0

    E_pump = P_pump * tc
    P_fuel = asm.p_fuel_cycle * op.P_fus                  # sized for the flat-top, runs all cycle
    P_site_fixed = asm.P_site_ref * (op.R0 / asm.R0_site_ref) ** 2
    P_site_var = asm.f_site * P_th_burn                   # cooling water, air, BOP: sized for the rating
    P_fixed = P_fuel + asm.P_magnet_ps + P_site_fixed + P_site_var
    E_fixed = P_fixed * tc

    E_recirc = E_hcd + E_cryo + E_pump + E_cs_grid + E_fixed
    P_gross = E_gross / tc
    P_recirc = E_recirc / tc
    P_net = P_gross - P_recirc

    # grid exchange during dwell (what the connection must carry)
    dwell_gross = 0.0 if (asm.dwell_mode == "grid" or t["steady"]) else P_gross_burn
    dwell_load = asm.hcd_standby * P_hcd + P_cryo + P_pump + P_fixed + P_cs_charge
    P_dwell_net = dwell_gross - dwell_load if not t["steady"] and t["t_dwell"] > 0 else None

    breakdown = {          # cycle-averaged electric loads, MW
        "heating and current drive": E_hcd / tc,
        "cryoplant": E_cryo / tc,
        "coolant pumps": E_pump / tc,
        "CS/PF recharge": E_cs_grid / tc,
        "tritium, fuelling, vacuum": P_fuel,
        "magnet supplies": asm.P_magnet_ps,
        "buildings, site, control": P_site_fixed,
        "cooling water, air, BOP": P_site_var,
    }
    return dict(
        name=op.name, steady=t["steady"], t_cycle=tc, duty=t["t_burn_eq"] / tc,
        Q_plasma=op.P_fus / op.P_heat if op.P_heat else math.inf,
        P_n=P_n, P_alpha=P_alpha, P_th_burn=P_th_burn, P_th_low=P_th_low, P_th_avg=E_th / tc,
        eta_heat=eta_h, cryo_W_per_W=ww, Q_cold_kW=Q_cold_peak * 1e3, Q_shield_kW=Q_shield * 1e3, P_cryo=P_cryo,
        E_CS_MJ=E_CS, P_cs_charge=P_cs_charge, P_pump=P_pump,
        P_gross_burn=P_gross_burn, P_gross=P_gross, P_recirc=P_recirc, P_net=P_net,
        Q_eng=E_gross / E_recirc, P_dwell_net=P_dwell_net,
        breakdown=breakdown,
        E_th=E_th, E_gross=E_gross, E_recirc=E_recirc,
    )


# ----------------------------------------------------------------------------- cost

CPI_2014_2024 = 313.689 / 236.736   # US CPI-U annual averages [CPI]; ARC 2015 prices are 2014 dollars

# ARC V0 reference geometry and Table 11 masses: the fusion-island masses below scale from these.
ARC_REF = dict(R0=3.3, a=1.13, kappa=1.84, d_blanket=1.0, d_shield=0.4,
               m_vv_t=86.5, m_tank_t=97.1, V_flibe_tank=241.0, V_flibe_hx=241.0, m_shield_t=380.0,
               m_struct_t=4350.0, P_th=708.0)


@dataclass
class CostAssumptions:
    """Overnight cost in 2024 US$ by FECONs account (CAS). Per-kW and material rules come from
    PyFECONs; masses of the fusion island scale from ARC's Table 11 by surface area or volume."""
    year: int = 2024
    basis: str = A("lean", "A", "LAB", "'lean' = PyFECONs material x manufacturing factor; 'fabricated' = "
                   "ARC's 1.06 M$/t (2014$) on every machined part, a high-side sensitivity")
    # balance of plant, M$ per MW gross electric [PYFECONS cas21-26]
    c21_buildings: float = A(0.7143, "E", "PYFECONS", "CAS21 buildings, sum of 17 per-kWe coefficients (cas21_buildings.py)")
    c23_turbine: float = A(0.219 * 1.22, "E", "PYFECONS", "CAS23 turbine plant, 0.219 M$/MWe (2019$) x 1.22")
    c24_electric: float = A(0.054 * 1.22, "E", "PYFECONS", "CAS24 electrical plant")
    c25_misc: float = A(0.038 * 1.22, "E", "PYFECONS", "CAS25 miscellaneous plant")
    c26_heat_rej: float = A(0.107 * 1.22, "E", "PYFECONS", "CAS26 heat rejection")
    # radial build
    d_blanket: float = A(1.0, "E", "ARC1", "first wall + FLiBe blanket thickness, m")
    d_shield: float = A(0.4, "A", "LAB", "shield thickness beyond the blanket, m; sets the shield volume only")
    d_in: float = A(0.85, "E", "ARC1", "plasma edge to TF winding on the inboard side, m: ARC's 23 T peak at "
                    "9.2 T on axis puts the winding at R0/2.5 = 1.32 m")
    d_out: float = A(1.75, "E", "ARC1", "plasma edge to TF winding outboard and above, m (ARC cross-section)")
    # materials [ARC1 Table 10 at 2014$ x CPI; PYFECONS materials.py]
    c_inconel_kg: float = A(46e-6, "E", "PYFECONS", "Inconel raw, M$/kg (materials.py)")
    m_inconel: float = A(3.0, "E", "PYFECONS", "Inconel manufacturing factor (materials.py)")
    c_flibe_kg: float = A(154e-6 * CPI_2014_2024, "E", "ARC1", "FLiBe, M$/kg: $154/kg 2014 (Table 10); the quote "
                          "does not say whether Li-7 enrichment is included")
    t_be: float = A(0.0, "A", "LAB", "Be multiplier layer behind the first wall, m, all round; set by "
                    "with_blanket(). 0 = no Be account (the screening case)")
    t_be_in: float | None = A(None, "A", "LAB", "inboard Be layer, m, when it differs from t_be; None = t_be all round")
    rho_be: float = A(0.9 * 1850.0, "E", "BLANKETGAIN", "Be layer density, kg/m^3: 1850 at 90 % packing, "
                      "10 % coolant (the blanket-gain stack)")
    c_be_kg: float = A(1600e-6, "E", "USGS", "Be, M$/kg: $1,600/kg of contained Be, the 2025 unit value of "
                       "Be-Cu master alloy. Fabricated Be metal costs more, so this is the low side")
    m_be: float = A(1.0, "A", "LAB", "Be manufacturing factor; 1 = raw price only (no source found for "
                    "fusion-grade blocks). The Be is charged once and assumed recycled at each vessel change")
    rho_flibe: float = A(1971.0, "E", "ARC1", "FLiBe density, kg/m^3 (Table 11: 475 t in 241 m^3)")
    c_tih2_kg: float = A(26.4e-6 * CPI_2014_2024, "E", "ARC1", "TiH2 shield, M$/kg: $26.4/kg 2014 (Table 10)")
    c_hts_kAm: float = A(50e-6, "E", "PYFECONS", "REBCO tape, M$ per kA.m (inputs/coils.py m_cost_ybco); ARC's "
                         "5730 km at $18-36/m is $34-67 per kA.m of TF")
    mfr_coil: float = A(3.0, "E", "PYFECONS", "coil manufacturing factor on conductor (cas220103_coils.py)")
    f_coil_struct: float = A(0.5, "E", "PYFECONS", "coil structure as share of coil cost (cas220103_coils.py)")
    f_pf: float = A(0.5, "A", "LAB", "CS + PF coils as share of TF cost; ARC gives no split and the CS size "
                    "depends on the pulse, which R2 sets")
    c_fab_t: float = A(1.06 * CPI_2014_2024, "E", "ARC1", "'fabricated' basis, M$ per tonne of machined part "
                       "(s.6.2: FIRE, BPX, PCAST5, ARIES-RS average)")
    sigma_struct: float = A(500e6, "E", "ARC1", "TF structure stress, Pa (s.4.2.3)")
    k_virial: float = A(13.5, "E", "ARC1", "TF structure mass over rho*W/sigma, fitted to ARC's 4350 t "
                        "(Table 11) at this model's 20.4 GJ; used by the 'fabricated' basis")
    # systems
    c_hcd_MW: float = A(4.149, "E", "PYFECONS", "heating and current drive, M$ per MW absorbed (ARIES/ITER ICRF average, 2023$)")
    c_cryo_MWe: float = A(165.1 * 1.43 * 0.5 / (0.047 * (300 - 4.2) / 4 / 0.1), "E", "PYFECONS",
                          "cryoplant, M$ per MW of cryoplant input: ITER 4 K plant scaled (thermal.py, "
                          "learning credit 0.5); applied to peak cryo power")
    c_cryostat_vac: float = A(50.0, "A", "LAB", "cryostat + vacuum pumping, M$ at R0 = 3.3 m, scaled R0^2; "
                              "PyFECONs' ITER-mass vessel rule does not fit a demountable compact machine")
    divertor: str = A("arc", "A", "LAB", "'arc' = ARC's own estimate, 2 cm of W over 20% of the first-wall area "
                      "(s.6.3); 'pyfecons' = PyFECONs' volume rule 8*pi*R0*a*0.5 m * 0.2, a high-side "
                      "sensitivity that gives about twice ARC's whole replaceable vessel mass")
    t_divertor: float = A(0.02, "E", "ARC1", "divertor tungsten thickness, m (s.6.3)")
    f_divertor_area: float = A(0.20, "E", "ARC1", "divertor area as share of the first-wall area (s.6.3)")
    f_divertor_vol: float = A(0.2, "E", "PYFECONS", "'pyfecons' divertor: W volume 8*pi*R0*a*0.5 m * 0.2 "
                              "(cas220108_divertor.py)")
    c_w_kg: float = A(100e-6, "E", "PYFECONS", "tungsten raw, M$/kg (materials.py)")
    m_w: float = A(3.0, "E", "PYFECONS", "tungsten manufacturing factor (materials.py)")
    k_div_complexity: float = A(3.0, "E", "PYFECONS", "divertor complexity factor (cas220108_divertor.py)")
    c_fuel_handling: float = A(130.1 * 1.43, "E", "PYFECONS", "CAS2205 fuel handling and storage, ITER-based 2010 M$ x 1.43")
    c_ic: float = A(85.0, "E", "PYFECONS", "CAS2207 instrumentation and control, M$")
    c_power_supplies_MW: float = A(269.6 / 500 * 1.55224 / 0.920015 * 0.5, "E", "PYFECONS",
                                   "CAS220107 power supplies, M$ per MW fusion: 269.6 kIUA per 500 MW, "
                                   "1.55224 EUR per kIUA, learning credit 0.5 (cas220107_power_supplies.py, "
                                   "CATF inputs); EUR to USD as /0.920015, since 0.920015 is EUR per USD "
                                   "(PyFECONs conversions.py multiplies by it, which converts the wrong way)")
    c_coil_ps_MW: float = A(1.0, "E", "PYFECONS", "coil power supplies, M$ per MW of coil supply rating "
                            "($1/W rule of thumb, CATF inputs); rating = magnet supplies + CS recharge")
    labour_rate: float = A(1600e-6, "E", "PYFECONS", "CAS220111 installation: M$ per worker-day, "
                           "x (6000 x years + 6700 x R0) worker-days (CATF inputs, cas220111)")
    f_contingency: float = A(0.10, "E", "PYFECONS", "CAS29 contingency on CAS21-28, first of a kind")
    c30_per_yr: float = A(0.02 + 0.05 + 0.03, "E", "PYFECONS", "CAS30 indirect services: (P_net/150)^-0.5 * "
                          "P_net * 0.10 * construction years, M$ (cas30_capitalized_indirect_service.py)")
    f_owner: float = A(0.12, "E", "PYFECONS", "CAS40 owner's cost as share of CAS20: fac_91 at LSA 2 "
                       "(lsa_levels.py, CATF inputs; cas40_capitalized_owner.py)")
    c50_fixed: float = A(8 + 100 + 1 + 200, "E", "PYFECONS", "CAS50 fixed parts, M$: shipping 8, taxes 100, "
                         "insurance 1, decommissioning 200 (cas50_capitalized_supplementary.py)")
    f50_spares: float = A(0.10, "E", "PYFECONS", "CAS52 spare parts as share of CAS23-28")
    c50_fuel_per_MW: float = A(34 / 150, "E", "PYFECONS", "CAS55 initial fuel load, M$ per MW net")
    f50_contingency: float = A(0.10, "E", "PYFECONS", "CAS59 contingency on CAS51-58, first of a kind")
    construction_years: float = A(6.0, "E", "PYFECONS", "construction time (CATF MFE inputs)")
    interest: float = A(0.07, "A", "LAB", "annual interest for capital during construction")
    # annual
    crf: float = A(0.09, "E", "PYFECONS", "capital recovery factor (inputs/financial.py default)")
    capacity_factor: float = A(0.80, "E", "ASTRA", "share of the year at full power")
    om_kW_yr: float = A(60.0, "E", "PYFECONS", "O&M, $ per kW net per year (cas70)")
    vv_life_fpy: float = A(1.0, "E", "ARC1", "vacuum vessel + divertor life, full-power years: 'at least "
                           "6-12 months' (s.5.6); the upper end")
    learning_n: int = A(10, "A", "LAB", "unit number for the n-th of a kind cost")
    learning_rates: tuple = A((0.02, 0.05, 0.08), "E", "LEARN", "experience rates per doubling to report")


def _ellipse_perimeter(a, b):
    return math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))


def _surface(R0, a, kappa, d):
    """Area of the elliptical torus d outside the plasma edge, m^2."""
    return 2 * math.pi * R0 * _ellipse_perimeter(a + d, kappa * a + d)


def _shell_volume(R0, a, kappa, d_in, d_out):
    """Volume of an elliptical toroidal shell from d_in to d_out outside the plasma edge."""
    area = lambda d: math.pi * (a + d) * (kappa * a + d)
    return 2 * math.pi * R0 * (area(d_out) - area(d_in))


def tf_coil(R0, a, kappa, B0, d_in, d_out):
    """TF ampere-turns, conductor kA.m and stored energy for an elliptical bore from R0-a-d_in to
    R0+a+d_out, half-height kappa*a + d_out."""
    NI = 2 * math.pi * R0 * B0 / MU0
    R1, R2 = R0 - a - d_in, R0 + a + d_out
    Rc, wb = (R1 + R2) / 2, (R2 - R1) / 2
    hb = kappa * a + d_out
    L_turn = _ellipse_perimeter(wb, hb)
    W = MU0 * NI ** 2 * (hb / wb) * (Rc - math.sqrt(Rc ** 2 - wb ** 2)) / 2
    return dict(NI_MA=NI / 1e6, kAm=NI * L_turn / 1e3, W_TF_GJ=W / 1e9, B_peak=B0 * R0 / R1, R_inboard=R1,
                L_turn=L_turn)


def _outboard_share(R0, a, kappa, n=720):
    """Share of the plasma-edge area of an elliptical torus that lies outboard (R > R0)."""
    out = tot = 0.0
    for i in range(n):
        t = 2 * math.pi * (i + 0.5) / n
        x = a * math.cos(t)
        w = (R0 + x) * math.hypot(a * math.sin(t), kappa * a * math.cos(t))
        tot += w
        out += w if x > 0 else 0.0
    return out / tot


def be_mass(op: OperatingPoint, t_be: float, ca: CostAssumptions, t_be_in: float | None = None) -> float:
    """Be multiplier mass, kg: first-wall area (plasma edge) x thickness x packed density. With t_be_in the
    inboard half (R < R0) takes t_be_in and the outboard half t_be."""
    area = _surface(op.R0, op.a, op.kappa, 0.0)
    if t_be_in is None:
        return area * t_be * ca.rho_be
    f_out = _outboard_share(op.R0, op.a, op.kappa)
    return area * (f_out * t_be + (1 - f_out) * t_be_in) * ca.rho_be


def cost(op: OperatingPoint, led: dict, ca: CostAssumptions | None = None) -> dict:
    """Overnight cost by account (M$, 2024) and cost of electricity ($/MWh)."""
    ca = ca or CostAssumptions()
    if ca.basis not in ("lean", "fabricated"):
        raise ValueError(f"basis must be 'lean' or 'fabricated', not {ca.basis!r}")
    fab = ca.basis == "fabricated"
    P_et, P_net = led["P_gross_burn"], led["P_net"]
    g, r = (op.R0, op.a, op.kappa), ARC_REF
    gr = (r["R0"], r["a"], r["kappa"])
    s_vv = _surface(*g, 0.0) / _surface(*gr, 0.0)
    s_tank = _surface(*g, ca.d_blanket) / _surface(*gr, r["d_blanket"])
    v_bl = _shell_volume(*g, 0.0, ca.d_blanket) / _shell_volume(*gr, 0.0, r["d_blanket"])
    V_sh = _shell_volume(*g, ca.d_blanket, ca.d_blanket + ca.d_shield)
    v_sh = V_sh / _shell_volume(*gr, r["d_blanket"], r["d_blanket"] + r["d_shield"])
    m_vv, m_tank = r["m_vv_t"] * s_vv * 1e3, r["m_tank_t"] * s_tank * 1e3            # kg
    m_flibe = (r["V_flibe_tank"] * v_bl + r["V_flibe_hx"] * led["P_th_burn"] / r["P_th"]) * ca.rho_flibe
    m_shield = r["m_shield_t"] * v_sh * 1e3
    if ca.divertor == "arc":
        m_div = ca.t_divertor * ca.f_divertor_area * _surface(*g, 0.0) * RHO_W
    elif ca.divertor == "pyfecons":
        m_div = ca.f_divertor_vol * 8 * math.pi * op.R0 * op.a * 0.5 * RHO_W
    else:
        raise ValueError(f"divertor must be 'arc' or 'pyfecons', not {ca.divertor!r}")
    tf = tf_coil(op.R0, op.a, op.kappa, op.B0, ca.d_in, ca.d_out)
    M_struct = ca.k_virial * 7900 * tf["W_TF_GJ"] * 1e9 / ca.sigma_struct                # kg
    metal = (lambda m: m / 1e3 * ca.c_fab_t) if fab else (lambda m: m * ca.c_inconel_kg * ca.m_inconel)

    acc = {}
    acc["22.01.01 vacuum vessel and first wall"] = metal(m_vv)
    acc["22.01.01 blanket tank"] = metal(m_tank)
    acc["22.01.02 shield"] = m_shield * ca.c_tih2_kg
    tape = tf["kAm"] * ca.c_hts_kAm
    if fab:
        tf_cost = tape + M_struct / 1e3 * ca.c_fab_t
    else:
        tf_cost = tape * ca.mfr_coil * (1 + ca.f_coil_struct)
    acc["22.01.03 TF coils"] = tf_cost
    acc["22.01.03 CS and PF coils"] = ca.f_pf * tf_cost
    acc["22.01.04 heating and current drive"] = op.P_heat * ca.c_hcd_MW
    acc["22.01.06 cryostat and vacuum pumping"] = ca.c_cryostat_vac * (op.R0 / 3.3) ** 2
    acc["22.01.07 power supplies"] = (ca.c_power_supplies_MW * op.P_fus
                                      + ca.c_coil_ps_MW * (led["breakdown"]["magnet supplies"] + led["P_cs_charge"]))
    acc["22.01.08 divertor"] = ((m_div / 1e3 * ca.c_fab_t) if fab
                                else m_div * ca.c_w_kg * ca.m_w * ca.k_div_complexity)
    acc["22.01.11 installation"] = ca.labour_rate * (6000 * ca.construction_years + 6700 * op.R0)
    acc["22.03 cryoplant"] = led["P_cryo"] * ca.c_cryo_MWe
    acc["22.05 fuel handling"] = ca.c_fuel_handling
    acc["22.07 instrumentation and control"] = ca.c_ic
    acc["21 buildings"] = ca.c21_buildings * P_et
    acc["23 turbine plant"] = ca.c23_turbine * P_et
    acc["24 electrical plant"] = ca.c24_electric * P_et
    acc["25 miscellaneous plant"] = ca.c25_misc * P_et
    acc["26 heat rejection"] = ca.c26_heat_rej * P_et
    acc["27 FLiBe inventory"] = m_flibe * ca.c_flibe_kg
    m_be = be_mass(op, ca.t_be, ca, ca.t_be_in)
    if m_be > 0:
        acc["27 Be multiplier inventory"] = m_be * ca.c_be_kg * ca.m_be
    direct = sum(acc.values())
    acc["29 contingency"] = ca.f_contingency * direct
    cas20 = direct + acc["29 contingency"]
    # CAS30-50 as PyFECONs computes them; its (P_net/150)^-0.5 * P_net term is sqrt(150 P_net)
    p = max(P_net, 0.0)
    acc["30 indirect services"] = ca.c30_per_yr * ca.construction_years * math.sqrt(150 * p)
    acc["40 owner's costs"] = ca.f_owner * cas20
    cas23_28 = sum(v for k, v in acc.items() if k[:2] in ("23", "24", "25", "26", "27", "28"))
    acc["50 supplementary"] = (1 + ca.f50_contingency) * (ca.c50_fixed + ca.f50_spares * cas23_28
                                                          + ca.c50_fuel_per_MW * p)
    overnight = cas20 + acc["30 indirect services"] + acc["40 owner's costs"] + acc["50 supplementary"]
    # interest during construction: spend spread evenly over the build
    T = ca.construction_years
    idc = overnight * (((1 + ca.interest) ** T - 1) / (ca.interest * T) - 1)
    total_capital = overnight + idc

    replaceable = acc["22.01.01 vacuum vessel and first wall"] + acc["22.01.08 divertor"]
    annual = dict(
        capital=ca.crf * total_capital,
        om=ca.om_kW_yr * max(P_net, 0) * 1e3 / 1e6,
        replacement=replaceable * ca.capacity_factor / ca.vv_life_fpy,
    )
    MWh = 8760 * ca.capacity_factor * P_net
    coe = (sum(annual.values()) * 1e6 / MWh) if P_net > 0 else math.inf
    nth = {}
    for lr in ca.learning_rates:
        f = ca.learning_n ** math.log2(1 - lr)
        a2 = dict(annual, capital=annual["capital"] * f)
        nth[lr] = (sum(a2.values()) * 1e6 / MWh) if P_net > 0 else math.inf
    return dict(accounts=acc, overnight=overnight, idc=idc, total_capital=total_capital,
                per_kWe_net=overnight * 1e3 / P_net if P_net > 0 else math.inf,
                annual=annual, COE=coe, COE_nth=nth, basis=ca.basis,
                tf=dict(tf, M_struct_t=M_struct / 1e3, tape_M=tape),
                masses_t=dict(vacuum_vessel=m_vv / 1e3, blanket_tank=m_tank / 1e3, flibe=m_flibe / 1e3,
                              shield=m_shield / 1e3, divertor=m_div / 1e3, tf_structure=M_struct / 1e3,
                              beryllium=m_be / 1e3),
                V_shield=V_sh)


def evaluate(op: OperatingPoint, asm: Assumptions | None = None, ca: CostAssumptions | None = None) -> dict:
    """Plant result for one operating point: the ledger plus cost; the three headline numbers
    are P_net (MWe, cycle average), Q_eng (cycle average) and COE ($/MWh)."""
    led = power_ledger(op, asm)
    c = cost(op, led, ca)
    return dict(led, cost=c, COE=c["COE"])


# ----------------------------------------------------------------------------- old interface

@dataclass
class Plant:
    """Steady-state interface kept for reactor/benchmark.py. Same keys as the first cut."""
    P_fus: float
    P_aux: float
    M_blanket: float = 1.2
    eta_th: float = 0.40
    eta_aux: float = 0.50
    P_cryo: float | None = None

    def balance(self):
        asm = Assumptions(M_n=self.M_blanket, eta_th=self.eta_th, eta_heat=self.eta_aux,
                          P_cryo_override=self.P_cryo)
        r = power_ledger(OperatingPoint(P_fus=self.P_fus, P_heat=self.P_aux), asm)
        return dict(Q_plasma=r["Q_plasma"], P_thermal=r["P_th_avg"], P_gross=r["P_gross"],
                    P_recirc=r["P_recirc"], P_net=r["P_net"], Q_eng=r["Q_eng"])


# ----------------------------------------------------------------------------- tables

def assumption_table(*objs) -> str:
    rows = ["| Parameter | Value | Tag | Source | Note |", "|---|---|---|---|---|"]
    for o in objs:
        for f in fields(o):
            m = f.metadata
            if not m:
                continue
            rows.append(f"| `{f.name}` | {getattr(o, f.name)} | {m['tag']} | {m['src']} | {m['why']} |")
    return "\n".join(rows)


def ledger_table(results: list[dict]) -> str:
    keys = [("Fusion power, flat-top (MW)", lambda r: r["P_n"] + r["P_alpha"]),
            ("Heating absorbed (MW)", lambda r: r["P_fus_heat"]),
            ("Q plasma", lambda r: r["Q_plasma"]),
            ("Duty (burn-equivalent / cycle)", lambda r: r["duty"]),
            ("Thermal, flat-top (MW)", lambda r: r["P_th_burn"]),
            ("Thermal, cycle average (MW)", lambda r: r["P_th_avg"]),
            ("Gross electric, cycle average (MWe)", lambda r: r["P_gross"])]
    keys += [(f"  {k} (MWe)", (lambda k: lambda r: r["breakdown"][k])(k)) for k in results[0]["breakdown"]]
    keys += [("Recirculating, cycle average (MWe)", lambda r: r["P_recirc"]),
             ("**Net electric, cycle average (MWe)**", lambda r: r["P_net"]),
             ("**Q_eng, cycle average**", lambda r: r["Q_eng"]),
             ("Net during dwell (MWe, negative = import)", lambda r: r["P_dwell_net"])]
    head = "| Quantity | " + " | ".join(r["name"] for r in results) + " |"
    out = [head, "|---" * (len(results) + 1) + "|"]
    for label, fn in keys:
        cells = []
        for r in results:
            v = fn(r)
            cells.append("-" if v is None else f"{v:.2f}" if abs(v) < 10 else f"{v:.1f}")
        out.append(f"| {label} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def cost_table(results: list[dict]) -> str:
    accs = list(results[0]["cost"]["accounts"])
    out = ["| Account (M$ 2024) | " + " | ".join(r["name"] for r in results) + " |",
           "|---" * (len(results) + 1) + "|"]
    for k in accs:
        out.append(f"| {k} | " + " | ".join(f"{r['cost']['accounts'][k]:.0f}" for r in results) + " |")
    rows = [("**Overnight cost (M$)**", lambda c: f"{c['overnight']:.0f}"),
            ("Interest during construction (M$)", lambda c: f"{c['idc']:.0f}"),
            ("Overnight $/kWe net", lambda c: f"{c['per_kWe_net']:.0f}"),
            ("**COE, first of a kind ($/MWh)**", lambda c: f"{c['COE']:.0f}")]
    for lr in results[0]["cost"]["COE_nth"]:
        rows.append((f"COE, unit {CostAssumptions().learning_n} at {lr:.0%} learning ($/MWh)",
                     (lambda lr: lambda c: f"{c['COE_nth'][lr]:.0f}")(lr)))
    for label, fn in rows:
        out.append(f"| {label} | " + " | ".join(fn(r["cost"]) for r in results) + " |")
    return "\n".join(out)


def _with_heat(r, op):
    r["P_fus_heat"] = op.P_heat
    return r


# ----------------------------------------------------------------------------- reference cases

def _arc2015():
    """ARC V0 [ARC1]: steady state, 525 MW, LHCD 25 + ICRF 13.6 MW absorbed, P_th 708 MW,
    eta 0.40, wall plug LHCD 69.6 MWe and ICRF 19 MWe (Table 2, s.3.6), magnet cooling and
    supplies 5.1 MWe (Table 4: LN2 loop 1.5, LH2 loops ~1.4, AUX coils load 2 MW). The paper counts
    only those loads, so its recirculating power is compared with the same three items of the
    ledger; the full ledger's net is in the power-flow table."""
    op = OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2,
                        heating={"LHCD": 25.0, "ICRF": 13.6}, name="ARC 2015")
    M_n = (708 - (1 - F_NEUTRON) * 525 - 38.6) / (F_NEUTRON * 525)     # 1.344, from P_th = 708 MW
    phys = dict(M_n=M_n, eta_th=0.40, eta_wp={"LHCD": 25 / 69.6, "ICRF": 13.6 / 19.0})
    scope_phys = dict(f_pump=0.0)          # ARC 2015 gives no FLiBe pump power; validation only
    pub = dict(P_th_burn=708, P_gross=283, P_recirc=93, P_net=190, Q_eng=3.0)
    return dict(op=op, phys=phys, scope_phys=scope_phys, pub=pub,
                scope=("heating and current drive", "cryoplant", "magnet supplies"),
                note="Sorbom 2015 Tables 1, 2, 4; published loads are heating, magnet cooling and coil supplies only")


def _arc2026():
    """ARC 2026 [ARC3]: 1133 MW flat-top 900 s, 60 s between flat-tops, ~21.5 MW ICRF absorbed
    (Table 4), 100 MW of blanket lithium reactions, Rankine 42 %, ~500 MWe gross, ~100 MWe used,
    400 MWe net (pp. 12-13). Their 1180 MW time-averaged thermal equals 1260 x 900/960, so the 60 s
    carry no heat: the grid case of this model with no ramps. Loads are not itemised, so the
    ledger's own load model is what is tested here."""
    op = OperatingPoint(P_fus=1133, P_heat=21.5, R0=4.62, a=1.18, kappa=1.8, B0=11.4,
                        heating={"ICRF": 1.0}, t_flat=900, t_dwell=60, name="ARC 2026")
    M_n = 1 + 100 / (F_NEUTRON * 1133)
    phys = dict(M_n=M_n, eta_th=0.42, dwell_mode="grid")
    pub = dict(P_th_burn=1260, P_th_avg=1180, P_gross=500, P_recirc=100, P_net=400, Q_eng=5.0)
    return dict(op=op, phys=phys, pub=pub, scope=None,
                note="Hillesheim 2026 pp. 11-13, Tables 2 and 4; the ~100 MWe of loads is not itemised")


VALIDATION = (_arc2015, _arc2026)
# Tolerance: thermal and gross test the physics side and must be close; loads are estimates
# and Q_eng is a ratio of two uncertain numbers, so they get more room.
TOL = dict(P_th_burn=0.05, P_th_avg=0.05, P_gross=0.05, P_recirc=0.20, P_net=0.10, Q_eng=0.20)


def validate():
    """Model with each design's published plasma and thermal inputs and this model's own load
    estimates, against the published plant numbers. Returns rows (design, quantity, published,
    model, error, tolerance, pass). Where a paper counts only some loads (`scope`), the ledger's
    recirculating power, net and Q_eng are taken over the same loads."""
    rows = []
    for case in VALIDATION:
        c = case()
        op, pub = c["op"], c["pub"]
        r = dict(power_ledger(op, Assumptions(**{**c["phys"], **c.get("scope_phys", {})})))
        label = op.name
        if c["scope"]:
            r["P_recirc"] = sum(r["breakdown"][k] for k in c["scope"])
            r["P_net"] = r["P_gross"] - r["P_recirc"]
            r["Q_eng"] = r["P_gross"] / r["P_recirc"]
            label += " (paper's load scope)"
        for k, v in pub.items():
            err = (r[k] - v) / v
            rows.append((label, k, v, r[k], err, TOL[k], abs(err) <= TOL[k]))
    return rows


def astra_cases():
    """Astra's three cases (review 2026-12-14, calc 1) rerun with the full ledger. Astra set
    eta_heat and P_cryo by hand; everything else uses this model's defaults."""
    base = dict(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2)
    out = []
    for name, opk, ak, astra in (
            ("Astra default", {}, dict(eta_heat=0.50, P_cryo_override=10.0), (149.9, 2.30)),
            ("Astra adverse", dict(P_heat=105.0), dict(eta_heat=0.40, P_cryo_override=20.0), (-21.0, 0.93)),
            ("Astra target", dict(P_fus=700, P_heat=35.0), dict(eta_heat=0.50, P_cryo_override=10.0), (230.4, 2.99))):
        op = OperatingPoint(**dict(base, **opk), name=name)
        r = evaluate(op, Assumptions(**ak))
        r["P_fus_heat"] = op.P_heat
        r["astra"] = astra
        out.append(r)
    return out


def r2_corner(op: OperatingPoint, asm: Assumptions | None = None, P_fus_adverse=None, P_heat_adverse=None):
    """R2's adverse engineering corner on one point: heating wall-plug 40 %, cryoplant power x2.
    The plasma side (peaking, H98, Z_eff) is R2's to apply; pass its fusion and heating power."""
    asm = asm or Assumptions()
    nominal = power_ledger(op, asm)
    op2 = replace(op, P_fus=P_fus_adverse or op.P_fus, P_heat=P_heat_adverse or op.P_heat,
                  name=(op.name + " adverse").strip())
    asm2 = replace(asm, eta_heat=0.40,
                   P_cryo_override=2 * (asm.P_cryo_override if asm.P_cryo_override is not None else nominal["P_cryo"]))
    return nominal, power_ledger(op2, asm2)


def report() -> str:
    out = ["## Validation", "",
           "| Design | Quantity | Published | Model | Error | Tolerance | Pass |", "|---|---|---|---|---|---|---|"]
    for d, k, v, m, e, t, ok in validate():
        out.append(f"| {d} | {k} | {v:.4g} | {m:.4g} | {e:+.1%} | ±{t:.0%} | {'yes' if ok else 'NO'} |")
    designs = []
    for case in VALIDATION:
        c = case()
        designs.append(_with_heat(evaluate(c["op"], Assumptions(**c["phys"])), c["op"]))
    astra = astra_cases()
    out += ["", "## Power flow (cycle averages)", "", ledger_table(designs + astra),
            "", "## Astra's cases: old screening model against this ledger", "",
            "| Case | Astra P_net | Ledger P_net | Astra Q_eng | Ledger Q_eng |", "|---|---|---|---|---|"]
    for r in astra:
        out.append(f"| {r['name']} | {r['astra'][0]:.1f} | {r['P_net']:.1f} | {r['astra'][1]:.2f} | {r['Q_eng']:.2f} |")
    out += ["", "## Cost, lean basis (default)", "", cost_table(designs + astra)]
    fab = CostAssumptions(basis="fabricated")
    out += ["", "## Cost sensitivity: ARC's fabricated basis (1.06 M$/t 2014 on every machined part)", "",
            "| Design | TF structure (t) | TF coils lean (M$) | TF coils fabricated (M$) | Overnight lean (M$) "
            "| Overnight fabricated (M$) | COE lean ($/MWh) | COE fabricated ($/MWh) |", "|---|---|---|---|---|---|---|---|"]
    for d in designs:
        op = next(c()["op"] for c in VALIDATION if c()["op"].name == d["name"])
        f = cost(op, d, fab)
        out.append(f"| {d['name']} | {f['tf']['M_struct_t']:.0f} | {d['cost']['accounts']['22.01.03 TF coils']:.0f} "
                   f"| {f['accounts']['22.01.03 TF coils']:.0f} | {d['cost']['overnight']:.0f} | {f['overnight']:.0f} "
                   f"| {d['COE']:.0f} | {f['COE']:.0f} |")
    out += ["", "## TF coil check", "",
            "| Design | NI (MA-turns) | Conductor (kA.km) | Stored energy (GJ) | Published (GJ) | B at inboard winding (T) |",
            "|---|---|---|---|---|---|"]
    for d, pub in zip(designs, ("~18 [ARC1 s.4]", "not given")):
        t = d["cost"]["tf"]
        out.append(f"| {d['name']} | {t['NI_MA']:.0f} | {t['kAm'] / 1e3:.0f} | {t['W_TF_GJ']:.1f} | {pub} | {t['B_peak']:.1f} |")
    out += ["", "## Pulsed example: 700 MW, 1800 s flat-top, 60 s ramps, 300 s dwell, ARC-sized machine", "",
            ledger_table([_with_heat(evaluate(PULSED_EXAMPLE, Assumptions(dwell_mode=m)), PULSED_EXAMPLE)
                          | dict(name=f"dwell on {m}") for m in ("storage", "grid")])]
    nom, adv = r2_corner(R2_EXAMPLE, P_fus_adverse=525, P_heat_adverse=105)
    out += ["", "## R2 adverse corner on ARC V0 geometry (plasma side from Astra's adverse case: 525 MW, 105 MW heating)", "",
            "| Case | P_net (MWe) | Q_eng | Gate |", "|---|---|---|---|",
            f"| nominal | {nom['P_net']:.1f} | {nom['Q_eng']:.2f} | Q_eng >= 3: {'pass' if nom['Q_eng'] >= 3 else 'FAIL'} |",
            f"| adverse corner | {adv['P_net']:.1f} | {adv['Q_eng']:.2f} | Q_eng > 1: {'pass' if adv['Q_eng'] > 1 else 'FAIL'} |"]
    return "\n".join(out)


PULSED_EXAMPLE = OperatingPoint(P_fus=700, P_heat=35, R0=3.3, a=1.13, kappa=1.84, B0=9.2,
                                t_flat=1800, t_dwell=300, t_ramp_up=60, t_ramp_down=60, name="pulsed")
R2_EXAMPLE = OperatingPoint(P_fus=525, P_heat=38.6, R0=3.3, a=1.13, kappa=1.84, B0=9.2, name="ARC V0 point")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--P_fus", type=float)
    ap.add_argument("--P_heat", type=float)
    for k in ("R0", "a", "kappa", "B0", "t_flat", "t_dwell", "t_ramp_up", "t_ramp_down", "E_CS_GJ"):
        ap.add_argument(f"--{k}", type=float)
    ap.add_argument("--eta_heat", type=float)
    ap.add_argument("--P_cryo", type=float)
    ap.add_argument("--dwell_mode", choices=("storage", "grid"))
    ap.add_argument("--assumptions", action="store_true", help="print the assumption table")
    a = ap.parse_args(argv)
    if a.assumptions:
        print(assumption_table(Assumptions(), CostAssumptions()))
        return
    if a.P_fus is not None:
        kw = {k: getattr(a, k) for k in ("R0", "a", "kappa", "B0", "t_flat", "t_dwell", "t_ramp_up",
                                         "t_ramp_down", "E_CS_GJ") if getattr(a, k) is not None}
        op = OperatingPoint(P_fus=a.P_fus, P_heat=a.P_heat or 0.0, name="point", **kw)
        asm = Assumptions()
        if a.eta_heat is not None:
            asm.eta_heat = a.eta_heat
        if a.P_cryo is not None:
            asm.P_cryo_override = a.P_cryo
        if a.dwell_mode:
            asm.dwell_mode = a.dwell_mode
        r = _with_heat(evaluate(op, asm), op)
        print(ledger_table([r]))
        print()
        print(cost_table([r]))
        return
    print(report())


if __name__ == "__main__":
    main()
