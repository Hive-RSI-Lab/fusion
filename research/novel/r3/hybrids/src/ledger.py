"""Whole-plant steady ledger on reactor/plant.py conventions, with house loads HELD at design size.

plant.py (steady branch) is reproduced term by term:
  P_n = F_N P_fus,  P_th = M_n P_n + P_alpha + P_heat (+ driver heat - DC output)
  P_pump = f_pump P_th,  P_gross = eta_th (P_th + f_pump_heat P_pump) (+ eta_dc P_dc_in)
  P_recirc = P_heat/eta_h + P_drv/eta_drv + P_cryo + P_pump + P_fuel + P_magnet_ps + P_site_fixed + P_site_var
  P_cryo   = Q_cold ww + Q_shield ww_sh,  Q_cold = f_coil_nuc P_n + q_static size,  Q_shield = q_shield size
Generalisation to non-tokamaks [N]:
  size (cryo)      tokamak (R0/3.3)^2 (identity); otherwise A_cold / 342.6 m^2, where 342.6 m^2 = 4 pi^2 3.3 (1.13+1.5)
                   is the cold-surface measure of the plant.py reference tokamak (torus of minor radius a+1.5 m).
                   Machines with no superconductor: cryo = 1 MW floor [A] (cryopumps, tritium plant cold boxes).
  site_fixed       70.6 MW x (footprint / footprint_ref) with footprint_ref = pi (1.75 x 8.94)^2 = 769 m^2, i.e. the
                   plant.py rule (R0/8.94)^2 read as a footprint rule; floor 5 MW [A].
  magnet_ps        2 MW (plant.py) for magnet machines; pulsed-power machines carry 2 MW of trigger/controls [A].
'Held' = pump, fuel, site_var, cryo nuclear load and site loads are sized at the design (nominal) point and stay
at that size in the adverse corner (task rule).
"""
import os
import sys
import numpy as np

F_N = 14.07 / 17.59
A = dict(M_n=1.2, eta_th=0.40, T_cold=20.0, T_amb=300.0, f_carnot=0.20, f_coil_nuc=3.3e-5, q_static_kW=10.7,
         q_shield_kW=160.0, T_shield=80.0, f_carnot_shield=0.29, f_pump=0.01, f_pump_heat=0.9,
         p_fuel_cycle=15.2 / 2000, P_magnet_ps=2.0, P_site_ref=70.6, R0_site_ref=8.94, f_site=0.0435)
FOOT_REF = np.pi * (1.75 * A['R0_site_ref']) ** 2
COLD_REF = 4 * np.pi ** 2 * 3.3 * (1.13 + 1.5)
SITE_FLOOR = 5.0          # MW [A] smallest site/building/control load of any power plant
CRYO_FLOOR_NOSC = 1.0     # MW [A] cryo for a plant with no superconducting magnet
ETA_H_NOM, ETA_H_ADV = 0.5, 0.40   # heating wall-plug, lab gate nominal and plant.py r2_corner adverse
CRYO_ADV = 2.0                     # plant.py r2_corner: cryo power x2 in the adverse corner


def adverse_held(held, cryo_mult=CRYO_ADV):
    """House loads held at design size, with the r2_corner cryo penalty (x2) applied."""
    return dict(held, cryo=held['cryo'] * cryo_mult)


def ww():
    w = (A['T_amb'] - A['T_cold']) / A['T_cold'] / A['f_carnot']
    wsh = (A['T_amb'] - A['T_shield']) / A['T_shield'] / A['f_carnot_shield']
    return w, wsh


def footprint_tokamak(R0):
    return np.pi * (1.75 * R0) ** 2


def footprint_torus(R, a):
    return np.pi * (R + a + 3.0) ** 2


def footprint_linear(L, r_out):
    return (L + 6.0) * (2 * r_out + 6.0)


def cold_torus(R, a, complexity=1.0):
    return 4 * np.pi ** 2 * R * (a + 1.5) * complexity


def cold_solenoid(r_coil, L):
    return 2 * np.pi * r_coil * L


def house(P_fus_d, P_th_d, footprint, size=None, sc=True, M_n=None, cryo_mult=1.0):
    """Held house loads (MW) at the design point. size = cryo size factor (tokamak (R0/3.3)^2)."""
    w, wsh = ww()
    P_n = F_N * P_fus_d
    if sc:
        Q_cold = A['f_coil_nuc'] * P_n + A['q_static_kW'] * 1e-3 * size
        Q_sh = A['q_shield_kW'] * 1e-3 * size
        cryo = (Q_cold * w + Q_sh * wsh) * cryo_mult
    else:
        cryo = CRYO_FLOOR_NOSC * cryo_mult + 0 * P_fus_d
    site_fixed = np.maximum(SITE_FLOOR, A['P_site_ref'] * footprint / FOOT_REF)
    return dict(cryo=cryo, pump=A['f_pump'] * P_th_d, fuel=A['p_fuel_cycle'] * P_fus_d,
                magnet_ps=A['P_magnet_ps'] + 0 * P_fus_d, site_fixed=site_fixed + 0 * P_fus_d,
                site_var=A['f_site'] * P_th_d)


def thermal(P_fus, P_heat, M_n=None, P_extra_th=0.0):
    M_n = A['M_n'] if M_n is None else M_n
    P_n = F_N * P_fus
    return M_n * P_n + (P_fus - P_n) + P_heat + P_extra_th


def balance(P_fus, P_heat, eta_h, held, M_n=None, eta_th=None, P_drv_elec=0.0, P_extra_th=0.0,
            P_dc_out=0.0, P_other=0.0):
    """Steady plant balance (MW).
    P_heat: power absorbed by the plasma from heating systems (ends on the wall as heat).
    P_drv_elec: other electric drives (wall-plug), e.g. rotation drive, CT guns, plug drivers.
    P_extra_th: extra heat to the coolant not in M_n P_n + P_alpha + P_heat (drive heat, DC waste heat ...).
    P_dc_out: electric output of a direct converter (not via the turbine)."""
    eta_th = A['eta_th'] if eta_th is None else eta_th
    th = thermal(P_fus, P_heat, M_n, P_extra_th)
    gross = eta_th * (th + A['f_pump_heat'] * held['pump']) + P_dc_out
    loads = dict(heating=P_heat / eta_h, drive=P_drv_elec + 0 * P_fus, other=P_other + 0 * P_fus, **held)
    recirc = sum(loads.values())
    return dict(P_th=th, P_gross=gross, P_recirc=recirc, P_net=gross - recirc, Q_eng=gross / recirc, loads=loads)


def identity_test():
    """Ledger == reactor/plant.py power_ledger on the ARC-class reference (steady, eta_heat 0.5)."""
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, '..', '..', '..', '..', '..'))
    sys.path.insert(0, os.path.join(root, 'reactor'))
    import plant
    out = []
    for P_fus, P_heat, R0, eh in ((525.0, 38.6, 3.3, 0.5), (1133.0, 25.0, 4.2, 0.4), (300.0, 60.0, 6.0, 0.7)):
        ref = plant.power_ledger(plant.OperatingPoint(P_fus=P_fus, P_heat=P_heat, R0=R0), plant.Assumptions(eta_heat=eh))
        th = thermal(P_fus, P_heat)
        h = house(P_fus, th, footprint_tokamak(R0), size=(R0 / 3.3) ** 2)
        b = balance(P_fus, P_heat, eh, h)
        out.append(dict(P_fus=P_fus, P_heat=P_heat, R0=R0, eta_heat=eh, plant_Q_eng=ref['Q_eng'], ours_Q_eng=float(b['Q_eng']),
                        plant_P_net=ref['P_net'], ours_P_net=float(b['P_net']), plant_P_cryo=ref['P_cryo'],
                        ours_P_cryo=float(h['cryo']), rel_err=abs(float(b['Q_eng']) / ref['Q_eng'] - 1)))
    return out


if __name__ == '__main__':
    for r in identity_test():
        print(r)
