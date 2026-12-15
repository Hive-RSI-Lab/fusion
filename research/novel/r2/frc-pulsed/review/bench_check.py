"""Independent spot checks of README section 3 benchmarks B3, B4, B5 (reviewer, no frc import)."""
import numpy as np, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from recompute import tau_slough
mD = 2.01410178*1.66053907e-27; e = 1.602176634e-19
# B3: two CTs at v each, fraction eta of KE -> (3/2)(Ti+Te) per ion => T_tot = eta m v^2 / 3
for v, lab in ((250e3, 'C-2 250 km/s'), (500e3, 'C-2W 500 km/s each')):
    for eta in (0.6, 1.0):
        print(f'B3 {lab} eta {eta}: T_tot {eta*mD*v**2/3/e/1e3:.3f} keV (no pre-heat)')
for T in (1, 1.5, 3, 5):
    print(f'B3 speed per CT for T_tot {T} keV at eta 0.6: {np.sqrt(3*T*1e3*e/(0.6*mD))/1e3:.0f} km/s')
# B4: C-2 Slough tau
for x in (0.6, 0.8):
    for E in (2, 5):
        print(f'B4 rs 0.5 n 1e20 x {x} E {E}: tau_N {tau_slough(E, x, 0.5, 1e20)*1e3:.2f} ms')
# B5: series RLC ring-back
L, C = 60e-9, 10e-6
for R in (5e-3, 2e-3):
    Q = np.sqrt(L/C)/R; a = R/(2*L); w0 = 1/np.sqrt(L*C); wd = np.sqrt(w0**2-a**2)
    eta = np.exp(-2*a*np.pi/wd)
    print(f'B5 R {R*1e3:.0f} mOhm: Q {Q:.1f} eta {eta:.4f} t_half {np.pi/wd*1e6:.2f} us')
for eta in (0.8, 0.9, 0.95, 0.98):
    print(f'B5 Q needed for eta {eta}: {np.pi/(-np.log(eta)):.0f}')
