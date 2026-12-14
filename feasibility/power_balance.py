"""Power-balance check: can a personal-scale device give net fusion energy?
Units SI unless noted. Plain numbers, no fitting."""
import math
e = 1.602e-19; mu0 = 4e-7*math.pi
keV = 1e3*e

# 1. Hobby fusor (D-D, inertial electrostatic confinement)
V, I = 40e3, 10e-3                 # typical hobby fusor: 40 kV, 10 mA
P_in = V*I
for n_rate in (1e5, 1e6, 1e7):     # neutrons/s, hobby range (top amateur ~1e7)
    reactions = 2*n_rate            # D-D: ~half the reactions emit a neutron
    E_avg = 0.5*(3.27+4.03)*1e6*e   # J per reaction, mean of two branches
    P_fus = reactions*E_avg
    print(f"fusor {n_rate:.0e} n/s: P_in {P_in:.0f} W, P_fus {P_fus:.2e} W, Q {P_fus/P_in:.1e}")

# 2. Tabletop magnetic bottle, D-T at 10 keV (best fuel), Bohm-limited transport
T = 10*keV
need_ntau = 3e21*keV/T              # ignition triple product 3e21 keV s m^-3 -> n*tau
for a, B in ((0.1, 1.0), (0.3, 5.0), (0.5, 12.0)):
    D_B = (T/e)/(16*B)              # Bohm diffusion, m^2/s
    tau = a**2/(2*D_B)
    n = need_ntau/tau
    p_plasma = 2*n*T
    p_mag = B**2/(2*mu0)
    print(f"bottle a={a} m B={B} T: tau {tau:.1e} s, n needed {n:.1e} m^-3, "
          f"beta needed {p_plasma/p_mag:.1e} (must be < ~0.1)")

# 3. Bremsstrahlung floor: D-D can't beat radiation below ~ tens of keV in a thin plasma
def sv_dt(Tk):   # Bosch-Hale-free rough fit, m^3/s, fine for 5-30 keV
    return 1.1e-24*Tk**2 if Tk < 10 else 1.1e-22*(Tk/10)**0.5
print("D-T fusion vs bremsstrahlung per n^2 at 10 keV:",
      f"{0.25*sv_dt(10)*17.6e6*e:.1e} vs {5.35e-37*math.sqrt(10):.1e} W m^3")
