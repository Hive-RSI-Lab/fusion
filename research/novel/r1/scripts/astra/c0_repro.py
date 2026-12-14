# Reproduce Astra's ledgers for concepts 1,2,3,4 with independent Bosch-Hale
import numpy as np
from fus import *
T=15.0
sv=float(sigv(T,'DT'))
print("sigv_DT(15keV)=%.4e m3/s (Astra rounded 2.7e-22)"%sv)
cPf=0.25*sv*E['DT']; print("P_f coeff n^2V: %.4e (Astra 1.903e-34)"%cPf)
cPf=1.903e-34  # use Astra's constant to check arithmetic
cW=3*T*keV; cbr=5.35e-37*np.sqrt(T)
def steady(n,V,tau,fa,extra,eta_h,other,label):
    Pf=cPf*n*n*V; W=cW*n*V; Ptr=W/tau; Pbr=cbr*n*n*V
    Ph=Ptr+Pbr+extra-0.2*fa*Pf; Pr=Ph/eta_h+other; Pg=0.42*(Pf+Ph)
    print(f"{label}: Pf={Pf/1e6:.1f}MW W={W/1e6:.2f}MJ Ptr={Ptr/1e6:.2f} Pbr={Pbr/1e6:.2f} Ph={Ph/1e6:.2f} Qpl={Pf/Ph:.2f} Qeng={Pg/Pr:.2f} Pnet={(Pg-Pr)/1e6:.1f}MW")
steady(3e20,20,0.65,0.8,4e6,0.65,50e6*0.2+8e6,"#1 mirror")
steady(2e20,80,1.0,0.95,8e6,0.60,20e6,"#2 stellarator")
# #3 Z-pinch pulse
n,V,tb,tau,fa=1e25,1e-6,40e-6,40e-6,0.5
Ef=cPf*n*n*V*tb; W=cW*n*V; Ebr=cbr*n*n*V*tb
Eh=W+(W*tb/tau+Ebr+0.002e6+0.004e6-0.2*fa*Ef); Er=Eh/0.7+0.05e6+0.02e6; Eg=0.42*(Ef+Eh)
print(f"#3 Zpinch: Ef={Ef/1e6:.4f}MJ W={W/1e6:.4f} Eh={Eh/1e6:.4f} Qpl={Ef/Eh:.2f} Qeng={Eg/Er:.2f}")
# #4 Nernst
n,V,tb,tau,fa=1e31,1e-12,100e-12,25e-12,0.8
Ef=cPf*n*n*V*tb; W=cW*n*V; Ebr=cbr*n*n*V*tb
Eh=W+(W*tb/tau+Ebr+0.001e6+0.005e6-0.2*fa*Ef); Er=Eh/0.15+0.05e6; Eg=0.42*(Ef+Eh)
print(f"#4 Nernst: Ef={Ef/1e6:.4f}MJ Eh={Eh/1e6:.4f} Qpl={Ef/Eh:.2f} Qeng={Eg/Er:.2f}")
# beta checks (pressure p = 2 n T, n=n_e=n_i)
mu0=4e-7*np.pi
for lab,n,B in [("#1 mirror @5T",3e20,5),("#2 stell @5T",2e20,5),("#6 dipole @3T",3e20,3)]:
    p=2*n*T*keV; print(f"{lab}: p={p:.3e} Pa beta={p*2*mu0/B**2:.3f}  B for beta=5%: {np.sqrt(p*2*mu0/0.05):.2f} T")
