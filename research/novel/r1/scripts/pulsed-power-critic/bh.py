"""Bosch-Hale (NF 32 (1992) 611) Maxwellian reactivities, <sigma v> in m^3/s, T in keV."""
import numpy as np
P = {
 'DT':   (34.3827, 1124656., 1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5),
 'DHe3': (68.7508, 1124572., 5.51036e-10, 6.41918e-3, -2.02896e-3, -1.9108e-5, 1.35776e-4, 0., 0.),
 'DDn':  (31.3970, 937814., 5.43360e-12, 5.85778e-3, 7.68222e-3, 0., -2.964e-6, 0., 0.),
 'DDp':  (31.3970, 937814., 5.65718e-12, 3.41267e-3, 1.99167e-3, 0., 1.05060e-5, 0., 0.),
}
def sv(r, T):
    BG, mrc2, C1, C2, C3, C4, C5, C6, C7 = P[r]
    T = np.asarray(T, float)
    th = T / (1 - T*(C2 + T*(C4 + T*C6)) / (1 + T*(C3 + T*(C5 + T*C7))))
    xi = (BG**2 / (4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
if __name__ == '__main__':
    for r in P:
        print(r, ['%.3e' % sv(r, t) for t in (1, 2, 5, 10, 20, 32, 50, 100)])
