#!/usr/bin/env python3
"""Critical-ionization-velocity (CIV) clamp and neutral control for the rotating plasma.

Alfven's CIV: a neutral gas flowing through a magnetized plasma at speed u is ionized
anomalously once (1/2) m_n u^2 exceeds the ionization energy; the pickup of every new ion costs
m u^2 of drive energy, so dense enough neutrals clamp u near v_CIV. MCX ran above v_CIV only by
~2x (HR mode) and attributed its ordinary-mode limit to neutrals at the end insulator. A reactor
needs u/v_CIV ~ 100-200, so the question is how low the neutral density must be held.

Three numbers per operating point (all from the MCTrans state; constants marked [A]):
 1. n_crit_core: neutral density in the core at which charge-exchange drag equals the rest of
    the drive power (drive doubles). MCTrans drag scales linearly with n_n, so
    n_crit = n_n_code * (P_drive - P_cx) / P_cx.
 2. f_back: fraction of the end-loss particle flux that may return as neutrals into the core
    before n_n reaches n_crit_core. Neutral influx needed to hold n_n: n_n v_n/4 * area.
 3. P_CIV: drive power spent re-accelerating recycled neutrals that are ionized inside the
    rotating exhaust flux tube near the electrodes: P_CIV = xi * P_par(R_e), where
    xi = R_rec * p1 / (p1 + p_pump), p1 = 1 - exp(-d/lambda) is the chance a recycled neutral
    is ionized/charge-exchanged in the exhaust before it is pumped, lambda = v_n / (n_ex <sv>).
"""
import os, json, math

HERE = os.path.dirname(os.path.abspath(__file__))
TRACK = os.path.dirname(HERE)
OUT = os.path.join(TRACK, 'results')

E = 1.602176634e-19
AMU = 1.66053907e-27
M_D = 2.014 * AMU
E_ION = 13.6                      # eV, hydrogen-isotope ionization energy
V_CIV = math.sqrt(2 * E * E_ION / M_D)   # ~3.6e4 m/s for D

CASES = {
    #           v_n m/s  sigv_tot m^3/s   d (m)  p_pump  R_rec
    'lo':  dict(v_n=3.0e4, sv=1.0e-13, d=3.0, p_pump=0.01, R_rec=1.0),
    'nom': dict(v_n=1.7e4, sv=5.0e-14, d=1.0, p_pump=0.03, R_rec=1.0),
    'hi':  dict(v_n=1.0e4, sv=3.0e-14, d=0.3, p_pump=0.10, R_rec=0.9),
}
# v_n: Franck-Condon D atoms ~3 eV -> 1.7e4 m/s [A, 1-3e4]. sv: electron-impact ionization
# ~3e-14 m^3/s at T_e > 100 eV plus ion-impact/CX on ~MeV-rotation-energy ions (sigma ~1-5e-20 m^2
# times u) [A]. d: exhaust path length near the electrode [A, 0.3-3 m]. p_pump: per-pass
# pumping probability [A, 0.01-0.1]. R_rec: wall recycling coefficient [A].
# 'lo' = worst for CIV (largest capture), 'hi' = best.


def civ_point(st, x=1.0, case='nom'):
    """st: dict with MCTrans keys (SI). x = B_mid/B_exhaust (exhaust flux expansion)."""
    c = CASES[case]
    u = st['u_ms']
    R_mid = st['R_mid']
    A_mid = 2 * math.pi * R_mid * st['width']
    A_e = A_mid * x
    u_e = u * math.sqrt(x)                       # isorotation: u = omega R, R_e^2 = R_mid^2 x
    G = st['fuel_rate']                          # ion loss rate, 1/s (steady state)
    v_par = math.sqrt(2 * E * 1e3 * (st['Ti_keV'] if st.get('Ti_keV') else st['Te_keV']) / (2.5 * AMU))
    n_ex = (G / 2) / (A_e * v_par)               # exhaust density per end
    lam = c['v_n'] / (n_ex * c['sv'])
    p1 = 1 - math.exp(-c['d'] / lam)
    xi = c['R_rec'] * p1 / (p1 + c['p_pump'])
    P_par_e = st['P_drive_par_code'] * x
    P_cx = st['P_drive_cx']
    P_rest = st['P_drive_visc'] + P_par_e
    n_n = st['n_neutral']
    n_crit = n_n * P_rest / P_cx if P_cx > 0 else float('inf')
    area_core = 2 * math.pi * st['R_outer'] * st['length']
    f_back = n_crit * c['v_n'] / 4 * area_core / G
    return dict(case=case, u_over_vCIV=u / V_CIV, u_exhaust_over_vCIV=u_e / V_CIV, n_exhaust_m3=n_ex,
                lambda_m=lam, p_capture=p1, xi=xi, P_CIV_W=xi * P_par_e,
                n_crit_core_m3=n_crit, p_crit_core_Pa=n_crit * 1.380649e-23 * 300.0, f_back_allowed=f_back,
                gas_puff_n_edge_m3=G / (c['v_n'] / 4 * area_core))


def main():
    ref = json.load(open(os.path.join(OUT, 'reference.json')))
    st = dict(ref['pristine_mid_exhaust'])
    st.update(R_mid=ref['inputs']['gap'] + ref['inputs']['width'] / 2, width=ref['inputs']['width'],
              length=ref['inputs']['length'])
    res = {}
    for xname, x in (('throat', 1 / 6.0), ('mid', 1.0)):
        res[xname] = {c: civ_point(st, x, c) for c in CASES}
    json.dump(dict(model=__doc__.strip(), v_CIV_D_ms=V_CIV, cases=CASES, reference_point=res,
                   note_fueling='f_back < 1 means that fuelling the core by gas puffing alone would exceed n_crit_core: '
                                'the fuel (rate = ion loss rate) must enter mostly as pellets or energetic beams.',
                   MCX_note='MCX HR mode exceeded v_CIV by >2x; reactor needs ~190x (u = 6.7e6 m/s).'),
              open(os.path.join(OUT, 'civ.json'), 'w'), indent=1)
    for xname in res:
        for c, r in res[xname].items():
            print(f"CIV ref {xname} {c}: u/vCIV {r['u_over_vCIV']:.0f}, n_ex {r['n_exhaust_m3']:.2e}, "
                  f"lambda {r['lambda_m']:.3g} m, xi {r['xi']:.3g}, P_CIV {r['P_CIV_W']/1e6:.3g} MW, "
                  f"n_crit_core {r['n_crit_core_m3']:.2e} ({r['p_crit_core_Pa']:.1e} Pa), f_back {r['f_back_allowed']:.3f}")


if __name__ == '__main__':
    main()
