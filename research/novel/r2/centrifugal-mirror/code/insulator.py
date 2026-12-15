#!/usr/bin/env python3
"""End insulator under DC voltage and neutron/gamma dose: length, leakage power, RIED margin.

The end insulator must hold the full drive voltage V between the central electrode and the
grounded end wall, while seeing the 14 MeV neutron and gamma field from the plasma column.

Model (all inputs are cited or marked as assumptions; the lo/nom/hi set is scanned):
  L_ins  = V / E_hold                          axial insulator length
  Gamma  = (P_n/L) / (4 pi) * (1/d - 1/(d+L))  neutron energy flux on axis at distance d from
                                               the end of a uniform line source of length L
  Ddot   = Gamma * k_dose * g_gamma / S         ionizing dose rate in alumina, S = shield factor
  sigma  = sigma0 + K * Ddot                    radiation-induced conductivity (RIC), linear in Ddot
  P_ins  = sigma * V^2 * A / L_ins  per end     ohmic leakage, A = 2 pi R_ins t (annular wall)
  q_vol  = sigma * (V/L_ins)^2                  volumetric heating in the insulator
  RIED   : E = V/L_ins compared with the reported RIED threshold field (if hot, 300-550 C)
  Arc    : stored energy 1/2 C V^2 (C from MCTrans) that a flashover would dump.
"""
import os, json, csv, math

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(HERE)
OUT = os.path.join(TRACK, 'results')

E14 = 14.1e6 * 1.602176634e-19        # J per DT neutron

# Parameter sets. Sources: see README footnotes. [A] = assumption with the scanned range.
CASES = {
    #             E_hold V/m  d (m) kerma Gy m^2  gamma  shield  K (S/m)/(Gy/s)  sigma0 S/m  t (m)
    'lo':  dict(E_hold=2.0e6, d=10.0, kerma=3e-15, g=1.0, S=1e3, K=2e-12,  sigma0=1e-15, t=0.05),
    'nom': dict(E_hold=1.0e6, d=3.0,  kerma=4e-15, g=1.5, S=10.0, K=1.4e-10, sigma0=1e-12, t=0.10),
    'hi':  dict(E_hold=0.5e6, d=1.5,  kerma=6e-15, g=2.0, S=1.0, K=1.4e-9,  sigma0=1e-7,  t=0.30),
}
# kerma: 14 MeV neutron kerma in Al2O3 ~ 3-6e-11 Gy cm^2 = 3-6e-15 Gy m^2 [A, order of standard
#   kerma tables]; g = (neutron + gamma)/neutron dose ratio 1-2 [A].
# K: from Hodgson & Morono: 1e-7..1e-6 S/m at 700 Gy/s -> 1.4e-10..1.4e-9; low end from
#   ~1e-8 S/m at 6000 Gy/s -> 2e-12 [cited, search snippet level].
# sigma0: 1e-15 S/m (room temperature) up to ~1e-7 S/m (~1000 K) [cited range].
# E_hold: 0.5-2 MV/m along a graded, multi-stage vacuum bushing [A; MITICA holds 1 MV over a
#   5-stage, 200 kV/stage bushing].
RIED_FIELD = 0.07e6      # V/m: RIED reported above ~700 V/cm at 300-550 C [cited, snippet]


def neutron_flux_W(P_n, L, d):
    """Neutron energy flux (W/m^2) on axis at distance d beyond the end of a line source."""
    return (P_n / L) / (4 * math.pi) * (1.0 / d - 1.0 / (d + L))


def insulator(V, P_n, L, R_ins, C=None, case='nom'):
    c = CASES[case]
    L_ins = V / c['E_hold']
    G = neutron_flux_W(P_n, L, c['d'])
    phi = G / E14                                      # n/m^2/s
    Ddot = phi * c['kerma'] * c['g'] / c['S']          # Gy/s
    sigma = c['sigma0'] + c['K'] * Ddot
    A = 2 * math.pi * R_ins * c['t']
    E = V / L_ins
    out = dict(case=case, V=V, L_ins_m=L_ins, E_field_Vpm=E, neutron_flux_Wm2=G,
               dose_rate_Gys=Ddot, sigma_Spm=sigma, area_m2=A,
               P_leak_W_per_end=sigma * V ** 2 * A / L_ins, q_vol_Wm3=sigma * E ** 2,
               E_over_RIED=E / RIED_FIELD, L_ins_for_RIED_m=V / RIED_FIELD)
    if C is not None:
        out['E_stored_J'] = 0.5 * C * V ** 2
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    ref = json.load(open(os.path.join(OUT, 'reference.json')))['pristine_mid_exhaust']
    # Reference point of arXiv 2304.01496 (5 MV) and the same column at lower voltages.
    # P_n is scaled ~V^2 only as an illustration; the ledger calls insulator() per scan point.
    R_ins = ref['r_throat_outer'] + 0.3      # insulator sits just outside the throat flux tube [A]
    rows = []
    for V in (1e6, 2e6, 3e6, 4e6, 5e6):
        for case in CASES:
            for P_n in (25e6, 100e6, 400e6):
                rows.append(insulator(V, P_n, 20.0, R_ins, ref['capacitance'], case))
    keys = list(rows[0])
    with open(os.path.join(OUT, 'insulator_table.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    refrow = {c: insulator(5e6, ref['P_neutron'], 20.0, R_ins, ref['capacitance'], c) for c in CASES}
    at3 = {c: insulator(3e6, ref['P_neutron'], 20.0, R_ins, ref['capacitance'], c) for c in CASES}
    json.dump(dict(model=__doc__.strip(), cases=CASES, RIED_field_Vpm=RIED_FIELD, R_ins_m=R_ins,
                   reference_point_5MV=refrow, reference_column_at_3MV=at3,
                   CMFX_voltage_held_V=70e3, ratio_3MV_to_CMFX=3e6 / 70e3,
                   note='Leakage power is small in every case but hi; the decisive insulator issues are '
                        'holding V at all (no device has held >~1 MV DC against a rotating plasma), RIED at '
                        'E >> 0.07 MV/m if the insulator runs hot, and the arc energy 1/2 C V^2.'),
              open(os.path.join(OUT, 'insulator.json'), 'w'), indent=1)
    for c in CASES:
        r = at3[c]
        print(f"insulator 3 MV {c}: L_ins {r['L_ins_m']:.1f} m, dose {r['dose_rate_Gys']:.3g} Gy/s, "
              f"sigma {r['sigma_Spm']:.2e} S/m, P_leak {r['P_leak_W_per_end']/1e3:.3g} kW/end, "
              f"E/E_RIED {r['E_over_RIED']:.1f}, stored {r['E_stored_J']/1e6:.0f} MJ")


if __name__ == '__main__':
    main()
