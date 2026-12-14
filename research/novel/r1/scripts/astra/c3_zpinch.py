# Concept C: SFS Z-pinch -- Bennett current, inductive energy, enthalpy return, D-D bench
import numpy as np
from fus import *
from rootf import brentq
mu0=4e-7*np.pi; amu=1.66053907e-27
T=15.0; n=1e25; V=1e-6; L=0.5; tb=40e-6; fa=0.5
a=np.sqrt(V/(np.pi*L)); N=n*np.pi*a*a
I=np.sqrt(8*np.pi*N*2*T*keV/mu0)          # Bennett: mu0 I^2/(8 pi) = N k (Te+Ti)
Bth=mu0*I/(2*np.pi*a)
print(f"a={a*1e3:.2f} mm  N={N:.2e}/m  I_Bennett={I/1e6:.2f} MA  B_theta(a)={Bth:.0f} T")
for b in (5e-3,1e-2,2e-2):
    Lp=mu0/(2*np.pi)*L*np.log(b/a)+50e-9
    print(f"  return radius {b*1e3:.0f} mm: L={Lp*1e9:.0f} nH  LI^2/2={0.5*Lp*I*I/1e6:.3f} MJ")
Lp=mu0/(2*np.pi)*L*np.log(1e-2/a)+50e-9; EL=0.5*Lp*I*I
# ion transit (axial) for flow-through: SFS shear flow v_z ~ 0.1 v_A at edge (Shumlak); estimate end loss
mi=2.5*amu; rho=n*mi; vA=Bth/np.sqrt(mu0*rho); cs=np.sqrt(2*T*keV/mi)
print(f"  v_A={vA:.2e} m/s  c_s={cs:.2e}  axial transit L/c_s={L/cs*1e6:.2f} us (vs burn 40 us)")
# Astra ledger + magnetic energy
sv=float(sigv(T,'DT')); cPf=0.25*sv*E['DT']
Ef=cPf*n*n*V*tb; W=3*n*T*keV*V; Ebr=pbrem(n,T)*V*tb
def ledger(tau, eps_ret, etaL, Eflow=0.05e6, Eaux=0.02e6, eta_h=0.7):
    Etr=W*tb/tau*(1-eps_ret)
    Eh=W+Etr+Ebr+0.006e6-0.2*fa*Ef
    rec=max(Eh,0)/eta_h+Eflow+Eaux+(1-etaL)*EL
    gross=0.42*(Ef+max(Eh,0))
    return Ef/Eh if Eh>0 else np.inf, gross/rec
print(f"E_f={Ef/1e6:.3f} MJ  W={W/1e6:.3f}  E_brem={Ebr/1e6:.4f}  E_L={EL/1e6:.3f} MJ")
print("Astra (etaL=1 implicit, eps=0):", ledger(40e-6,0,1.0))
for etaL in (0.0,0.5,0.8,0.9):
    print(f" etaL={etaL}: Qpl,Qeng eps=0 -> {ledger(40e-6,0,etaL)[1]:.2f}; eps=0.5 -> {ledger(40e-6,0.5,etaL)[1]:.2f}")
eL=brentq(lambda x: ledger(40e-6,0,x)[1]-1,0,1); print(f"etaL needed for Qeng=1 (eps=0): {eL:.2f}")
# Realistic tau: transit-limited advective loss if no plug, tau ~ L/cs
print(f"if tau_tr = L/c_s ({L/cs*1e6:.2f} us): Qeng={ledger(L/cs,0,0.8)[1]:.3f}")
for tau in (2e-6,5e-6,10e-6,20e-6,40e-6):
    print(f"  tau={tau*1e6:.0f}us: eps=0 {ledger(tau,0,0.8)[1]:.2f}  eps=0.5 {ledger(tau,0.5,0.8)[1]:.2f}  eps=0.8 {ledger(tau,0.8,0.8)[1]:.2f}")
# FuZE-like measured scale: n~1e22? D-D neutron estimate for a garage bench
print()
for (nb,Tb,ab,Lb,tbb) in ((1e23,0.5,1e-3,0.3,5e-6),(1e23,1.0,1e-3,0.3,5e-6),(3e22,0.3,2e-3,0.3,5e-6)):
    Vb=np.pi*ab*ab*Lb; Y=0.5*nb*nb*float(sigv(Tb,'DDn'))*Vb*tbb
    Nb=nb*np.pi*ab*ab; Ib=np.sqrt(8*np.pi*Nb*2*Tb*keV/mu0)
    print(f"bench n={nb:.0e} T={Tb} keV a={ab*1e3} mm: I_Bennett={Ib/1e3:.0f} kA, D-D neutrons/pulse={Y:.2e}")
