"""Whole-plant power ledger for any fusion concept, matched to reactor/plant.py.

Every invent mechanism scores itself with `evaluate(Concept(...))` so that all candidates and the
ARC-class tokamak bar are judged on the same loads. Load coefficients come from plant.py's
`Assumptions` (EU-DEMO / ARC sourced, tags E/A there); this file only adds the channels that
non-tokamak concepts need:

  * fuel neutron fraction (D-T 0.80, D-D ~0.35 with T burn-up, D-He3 ~0.02-0.05, p-B11 ~0.001)
  * direct conversion of charged-particle / end-loss / photon power (f_dc, eta_dc)
  * pulsed drivers with wall-plug efficiency and an energy-recovery fraction
  * resistive (copper) coils, and an "extra" dict for anything concept-specific

Q_eng = gross electric / recirculating electric, steady-state or cycle-averaged.
`test_ledger.py` checks this reproduces plant.py on the ARC V0 point (Q_eng within 1 %).

Rules for users (from the r1 critiques): every channel the mechanism itself creates must
appear here (driver power, converter losses, extra radiation, coil power, pumping of a liquid
wall...). If you leave one out the refuter will add it and its number stands.

Lesson from r1 for the bar: ARC's 13.6 MW of ICRF is current drive, not only heating
(Sorbom et al. 2015, sec. 3.3-3.4: it drives about 1.1 MA of the plasma current). A mechanism
that removes it must replace that current; three r1 mechanisms gained by dropping it as if it
were heating and were killed for it.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "..", "reactor")))
from plant import Assumptions  # noqa: E402  (load coefficients and their sources)

BAR_Q_ENG = 2.0   # ARC-class HTS tokamak on the full plant.py ledger: ARC 2015 1.97, ARC V0 2.41 nominal


@dataclass
class Concept:
    """Powers MW, energies MJ, frequencies Hz. Cycle-average values for pulsed concepts."""
    P_fus: float                       # fusion power, cycle average
    f_n: float = 14.07 / 17.59         # share of fusion energy carried by neutrons (D-T default)
    M_n: float | None = None           # blanket multiplication on neutron energy (None: plant default 1.2)
    # charged-particle / radiation side
    f_dc: float = 0.0                  # share of non-neutron power (fusion charged + heating) sent to a direct converter
    eta_dc: float = 0.0                # direct converter electric efficiency
    dc_waste_to_turbine: float = 1.0   # share of converter waste heat recovered in the thermal cycle
    # heating / current drive absorbed in plasma (steady)
    P_heat: float = 0.0
    eta_heat: float = 0.4              # wall-plug efficiency of the heating
    # pulsed driver (laser, pulsed power, compressor...), cycle average
    E_driver_MJ: float = 0.0           # energy delivered to the plasma/target per shot
    rep_Hz: float = 0.0
    eta_driver: float = 1.0            # wall plug -> delivered
    f_recover: float = 0.0             # share of delivered driver energy recovered back to the store as electricity
    driver_to_heat: float = 1.0        # share of delivered driver energy (not recovered) that ends as wall heat
    # magnets
    superconducting: bool = True
    cryo_size: float | None = None     # multiplies plant.py's static + shield cryo loads; None: (R_eq/3.3)^2
    P_coil_resistive: float = 0.0      # copper coil dissipation, MW electric
    P_magnet_ps: float | None = None   # None: plant default 2 MW (0 if no superconducting magnets)
    # size for site-load scaling
    R_eq: float = 3.3                  # equivalent major radius / device size, m (site load scales as R_eq^2)
    eta_th: float | None = None
    extra_recirc: dict = field(default_factory=dict)   # name -> MW electric, concept-specific loads
    extra_thermal: float = 0.0         # MW of other heat to the turbine (e.g. pump heat of a liquid wall)
    name: str = ""


def evaluate(c: Concept, asm: Assumptions | None = None) -> dict:
    asm = asm or Assumptions()
    M_n = asm.M_n if c.M_n is None else c.M_n
    eta_th = asm.eta_th if c.eta_th is None else c.eta_th

    P_n = c.f_n * c.P_fus
    P_ch = (1 - c.f_n) * c.P_fus
    P_drv = c.E_driver_MJ * c.rep_Hz                  # MW delivered by the driver
    P_drv_rec = c.f_recover * P_drv
    P_drv_heat = c.driver_to_heat * (P_drv - P_drv_rec)

    P_nonneutron = P_ch + c.P_heat + P_drv_heat       # all ends on walls or converter
    P_dc_in = c.f_dc * P_nonneutron
    P_dc_el = c.eta_dc * P_dc_in
    P_wall = M_n * P_n + (1 - c.f_dc) * P_nonneutron + c.dc_waste_to_turbine * (P_dc_in - P_dc_el) + c.extra_thermal
    P_pump = asm.f_pump * P_wall
    P_th = P_wall + asm.f_pump_heat * P_pump

    P_gross = eta_th * P_th + P_dc_el

    # loads
    P_hcd = c.P_heat / c.eta_heat if c.P_heat else 0.0
    P_driver = (P_drv - P_drv_rec) / c.eta_driver if P_drv else 0.0
    if c.superconducting:
        ww = (asm.T_amb - asm.T_cold) / asm.T_cold / asm.f_carnot
        ww_sh = (asm.T_amb - asm.T_shield) / asm.T_shield / asm.f_carnot_shield
        size = (c.R_eq / 3.3) ** 2 if c.cryo_size is None else c.cryo_size
        P_cryo = (asm.f_coil_nuc * P_n + asm.q_static_kW * 1e-3 * size) * ww + asm.q_shield_kW * 1e-3 * size * ww_sh
        P_mps = asm.P_magnet_ps if c.P_magnet_ps is None else c.P_magnet_ps
    else:
        P_cryo = 0.0
        P_mps = 0.0 if c.P_magnet_ps is None else c.P_magnet_ps
    P_fuel = asm.p_fuel_cycle * c.P_fus                # kept for every fuel, see note below
    P_site_fixed = asm.P_site_ref * (c.R_eq / asm.R0_site_ref) ** 2
    P_site_var = asm.f_site * P_wall
    loads = {
        "heating and current drive": P_hcd,
        "pulsed driver": P_driver,
        "cryoplant": P_cryo,
        "copper coils": c.P_coil_resistive,
        "magnet supplies": P_mps,
        "coolant pumps": P_pump,
        "fuel cycle, vacuum": P_fuel,
        "buildings, site, control": P_site_fixed,
        "cooling water, air, BOP": P_site_var,
    }
    loads.update(c.extra_recirc)
    P_recirc = sum(loads.values())
    return dict(name=c.name, P_fus=c.P_fus, P_n=P_n, P_th=P_th, P_dc_el=P_dc_el,
                P_gross=P_gross, P_recirc=P_recirc, P_net=P_gross - P_recirc,
                Q_eng=P_gross / P_recirc if P_recirc > 0 else float("inf"),
                loads=loads, beats_bar=P_gross / P_recirc > BAR_Q_ENG if P_recirc > 0 else True)
# note on P_fuel: plant.py's tritium-plant figure is kept for every fuel (vacuum and fuelling
# dominate it), a deliberately conservative choice for aneutronic fuels.


def report(r: dict) -> str:
    lines = [f"{r['name']}: Q_eng {r['Q_eng']:.2f} (bar {BAR_Q_ENG}), P_net {r['P_net']:.0f} MW, "
             f"gross {r['P_gross']:.0f} (direct {r['P_dc_el']:.0f}), recirc {r['P_recirc']:.0f}"]
    for k, v in sorted(r["loads"].items(), key=lambda kv: -kv[1]):
        if v:
            lines.append(f"    {k:28s} {v:8.1f} MW")
    return "\n".join(lines)


def arc_reference() -> Concept:
    """ARC V0 point (P_fus 525, 38.6 MW heating, R0 3.3) in Concept form, for the test and as the bar."""
    eta_h = 38.6 / (25 / 0.36 + 13.6 / 0.70)
    return Concept(P_fus=525, P_heat=38.6, eta_heat=eta_h, R_eq=3.3, name="ARC V0 bar")


if __name__ == "__main__":
    print(report(evaluate(arc_reference())))
