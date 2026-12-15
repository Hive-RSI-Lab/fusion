"""Reviewer's stand-alone recompute (no track code imported) of the verdict point
(1.5 MA, 0.75 m, 10 us flat-top, 32 keV, D-T 50/50) held on its formation adiabat versus
compressed to the 33 um the track reports. Constants from CODATA; D-T reactivity from
Bosch & Hale 1992 (Nucl. Fusion 32, 611), Table/eq. as published."""
import numpy as np

mu0 = 4e-7 * np.pi; e = 1.602176634e-19; kev = 1e3 * e
E_fus = 17.59e6 * e; E_n = 14.07e6 * e; E_a = 3.52e6 * e
m_dt = 2.5 * 1.66053907e-27


def sv_dt(T):  # Bosch-Hale D-T, cm^3/s -> m^3/s
    BG, mrc2 = 34.3827, 1124656.0
    C = [1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35e-2, -1.0675e-4, 1.366e-5]
    th = T / (1 - T * (C[1] + T * (C[3] + T * C[5])) / (1 + T * (C[2] + T * (C[4] + T * C[6]))))
    xi = (BG ** 2 / (4 * th)) ** (1 / 3)
    return C[0] * th * np.sqrt(xi / (mrc2 * T ** 3)) * np.exp(-3 * xi) * 1e-6


I, T, ell, tau = 1.5e6, 32.0, 0.75, 10e-6
N = mu0 * I ** 2 / (16 * np.pi * T * kev)          # Bennett, Te=Ti=T: mu0 I^2/8pi = 2 N k T
# formation adiabat, FuZE calibration: a=3 mm at 1 keV with N=6.2e18 /m; T a^(4/3) / N^(2/3) = const
K = 1.0 * (3e-3) ** (4 / 3) / 6.2e18 ** (2 / 3)
a_ad = (K * N ** (2 / 3) / T) ** 0.75
vA = np.sqrt(4 * T * kev / m_dt)
print(f'N = {N:.3e} /m, a_ad = {a_ad*1e6:.1f} um, v_A = {vA:.3e} m/s')
for lab, a in (('formation adiabat', a_ad), ('track a_min', 33.08e-6)):
    n = N / (np.pi * a ** 2)
    Pf = (n / 2) ** 2 * sv_dt(T) * E_fus * np.pi * a ** 2 * ell
    Ef = Pf * tau
    Pend = 5 * N * T * kev * 0.2 * vA            # end enthalpy loss at f_end = 0.2
    # crude flat-top-only Q: heat = 1.15 E_n + all other fusion/loss energy, driver = loss make-up + field energy
    Lam = mu0 * ell / (2 * np.pi)
    Emag = 0.5 * (20e-9 + mu0 * ell / (8 * np.pi) + Lam * np.log(0.05 / a)) * I ** 2
    E_heat = 1.15 * Ef * E_n / E_fus + Ef * E_a / E_fus
    print(f'{lab:18s} a={a*1e6:6.1f} um  n={n:.2e} m^-3  p={2*n*T*kev/1e12:6.2f} TPa  P_fus={Pf/1e12:7.3f} TW  '
          f'E_fus(10us)={Ef/1e6:7.2f} MJ  E_end(10us)={Pend*tau/1e6:5.2f} MJ  E_mag={Emag/1e6:5.2f} MJ  '
          f'E_fus/E_mag={Ef/Emag:6.2f}')
print('density ratio a_ad/a_min squared:', (a_ad / 33.08e-6) ** 2)
