"""Shared fusion helpers (ported from round-1 scripts/astra/fus.py).
Bosch-Hale reactivities, NF 32 (1992) 611. Valid 0.2-100 keV for DT."""
import numpy as np
keV = 1.602176634e-16
MeV = 1e3 * keV
mu0 = 4e-7 * np.pi
BH = {
    'DT':   (34.3827, 1124656, [1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5]),
    'DHe3': (68.7508, 1124572, [5.51036e-10, 6.41918e-3, -2.02896e-3, -1.91080e-5, 1.35776e-4, 0, 0]),
    'DDp':  (31.3970, 937814, [5.65718e-12, 3.41267e-3, 1.99167e-3, 0, 1.05060e-5, 0, 0]),
    'DDn':  (31.3970, 937814, [5.43360e-12, 5.85778e-3, 7.68222e-3, 0, -2.964e-6, 0, 0]),
}
E = {'DT': 17.59 * MeV, 'DHe3': 18.35 * MeV, 'DDp': 4.03 * MeV, 'DDn': 3.27 * MeV}


def sigv(T, r='DT'):
    """<sigma v> in m^3/s, T in keV."""
    BG, mrc2, C = BH[r]
    T = np.asarray(T, float)
    th = T / (1 - T * (C[1] + T * (C[3] + T * C[5])) / (1 + T * (C[2] + T * (C[4] + T * C[6]))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C[0] * th * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6


if __name__ == '__main__':
    # Bosch-Hale Table VIII check values: DT 10 keV 1.136e-22, 20 keV 4.330e-22 m^3/s
    print(float(sigv(10)), float(sigv(20)))
