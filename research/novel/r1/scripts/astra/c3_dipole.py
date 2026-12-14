# Concept C (replacement): levitated dipole with drift-resonant energy-gated ash exhaust
import numpy as np
from math import erfc,sqrt,pi,exp
from fus import *
from rootf import brentq
mu0=4e-7*np.pi
T=15.0; V=30.0; sv=float(sigv(T,'DT')); EDT=E['DT']; Ea=3.52e3  # keV
n0=3e20; p=2*n0*T*keV
tau_tr=0.65; eta_h=0.6; other=25e6; Psyn=2e6; Pimp=3e6
def state(f):
    ne=p/(T*keV*(2-f)); nDT=ne*(1-2*f); Pf=0.25*nDT**2*sv*EDT*V; W=1.5*p*V
    Pbr=5.35e-37*ne**2*(1+2*f)*np.sqrt(T)*V; return ne,nDT,Pf,W,Pbr
def ledger(f,fa,Ppump=0.0):
    ne,nDT,Pf,W,Pbr=state(f)
    Ph=W/tau_tr+Pbr+Psyn+Pimp-0.2*fa*Pf
    rec=max(Ph,0)/eta_h+other+Ppump; gross=0.42*(Pf+max(Ph,0))
    return Pf,Ph,gross/rec
def fsteady(rho,fa=0.9):
    def g(f):
        ne,nDT,Pf,W,Pbr=state(f); tauE=W/(W/tau_tr+Pbr+Psyn+Pimp)
        return f-0.25*nDT**2*sv*rho*tauE/ne
    return brentq(g,0,0.4999)
print("Astra point check, no ash:", [round(x/1e6,1) if i<2 else round(x,2) for i,x in enumerate(ledger(0,0.9))])
print("Dipole with inward pinch: ash dilution (fixed pressure)")
for rho in (1,3,5,10,20,40):
    f=fsteady(rho); Pf,Ph,Q=ledger(f,0.9); print(f"  rho={rho:3d} f_He={f:.3f} Pf={Pf/1e6:.0f} Qeng={Q:.2f}")
# Energy gate: magnetic (grad-B/curvature) drift frequency ~ E/(q B r^2): resonant species picks E/q.
# Exhausting He at energy Ex: He has E/q = Ex/2. D with same E/q has E_D = Ex/2 ; T with E_T=Ex/2 too (q=1).
print("\nEnergy gate: alpha exhausted at Ex; lost alpha heating fraction Ex/3520 keV; fuel tail at same E/q")
def tailfrac(x):  # fraction of 3D Maxwellian with E > x T
    return erfc(sqrt(x))+2*sqrt(x/pi)*exp(-x)
for Ex in (50,100,200,300,500,1000):
    fa=0.9*(1-Ex/Ea)
    Ed=Ex/2
    tf=tailfrac(Ed/T)
    # pump power if each He gets an RF kick of ~Ex (worst case, energy lost from plasma) -- He production rate
    f=fsteady(2.0,fa); ne,nDT,Pf,W,Pbr=state(f)
    S=Pf/(EDT); Ppump=S*Ex*keV/0.5   # 50% RF wall-plug
    Pf,Ph,Q=ledger(f,fa,Ppump)
    print(f"  Ex={Ex:5d} keV: f_alpha_eff={fa:.3f}  D/T tail above E/q match={tf:.2e}  He rate={S:.2e}/s  Ppump={Ppump/1e6:.2f} MW  Qeng(rho_eff=2)={Q:.2f}")
print(f"\nbeta at <B>=3 T: {p*2*mu0/9:.2f};  pressure {p:.2e} Pa")
