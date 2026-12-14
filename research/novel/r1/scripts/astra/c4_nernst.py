# Check Astra #4 (Nernst jacket) burn: inertial consistency
import numpy as np
from fus import *
n=1e31; V=1e-12; T=15.0; mDT=2.5*1.6605e-27
rho=n*mDT; r=(3*V/(4*np.pi))**(1/3)
rhoR=rho*1e-3*r*1e2  # g/cm^2
cs=np.sqrt(2*T*keV/mDT)
Nfull=n*V/2*E['DT']
fb=rhoR/(rhoR+6.0)
sv=float(sigv(T,'DT'))
print(f"rho={rho/1e3:.1f} g/cc r={r*1e6:.1f} um rhoR={rhoR:.3f} g/cm2")
print(f"c_s={cs:.2e} m/s, r/c_s={r/cs*1e12:.0f} ps, r/(4c_s)={r/(4*cs)*1e12:.0f} ps")
print(f"full-burn energy={Nfull/1e6:.2f} MJ, burn fraction={fb:.3f}, E_f={fb*Nfull/1e6:.2f} MJ (Astra 1.90)")
# naive 100 ps constant-density burn exceeds full depletion?
Pf=0.25*n**2*sv*E['DT']*V
print(f"Astra P_f={Pf:.3e} W, 100ps -> {Pf*1e-10/1e6:.2f} MJ; depletion fraction implied={Pf*1e-10/Nfull:.3f}")
