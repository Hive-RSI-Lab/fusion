"""Bosch-Hale (1992) Maxwellian reactivities, NF 32 611, doi:10.1088/0029-5515/32/4/I07.
Copied from research/novel/r1/scripts/pulsed-power/bh.py (checked there:
DT at 10 keV = 1.136e-22 m^3/s, the tabulated Bosch-Hale value)."""
import numpy as np

P = {
    'DT':   (34.3827, 1124656., 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5),
    'DHe3': (68.7508, 1124572., 5.51036e-10, 6.41918e-3, -2.02896e-3, -1.9108e-5, 1.35776e-4, 0., 0.),
    'DDn':  (31.3970, 937814., 5.43360e-12, 5.85778e-3, 7.68222e-3, 0., -2.964e-6, 0., 0.),
    'DDp':  (31.3970, 937814., 5.65718e-12, 3.41267e-3, 1.99167e-3, 0., 1.05060e-5, 0., 0.),
}
# Fit validity: 0.2-100 keV (DT, DD), 0.5-190 keV (DHe3). Clamp low end to avoid
# overflow; below 0.2 keV the rate is negligible for every use in this folder
# except the garage bench, where we report it as an extrapolation.
TMIN = 0.05
TMAX = 150.0   # guard only; peak Ti in this folder stays far below


def sv(r, T_keV):
    """<sigma v> in m^3/s for reaction r at ion temperature T (keV)."""
    BG, mrc2, C1, C2, C3, C4, C5, C6, C7 = P[r]
    T = np.clip(np.asarray(T_keV, float), TMIN, TMAX)
    th = T / (1 - T*(C2 + T*(C4 + T*C6)) / (1 + T*(C3 + T*(C5 + T*C7))))
    xi = (BG**2 / (4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6


MeV = 1.602176634e-13
# reaction -> (reactants, neutron MeV, [(charged MeV, A, Z), ...])
PRODUCTS = {
    'DT':   (('D', 'T'),   14.07, [(3.52, 4, 2)]),
    'DHe3': (('D', 'He3'),  0.0,  [(3.67, 4, 2), (14.68, 1, 1)]),
    'DDn':  (('D', 'D'),    2.45, [(0.82, 3, 2)]),
    'DDp':  (('D', 'D'),    0.0,  [(1.01, 3, 1), (3.02, 1, 1)]),
}
