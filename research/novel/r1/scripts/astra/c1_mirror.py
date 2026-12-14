# Concept A: rotating mirror + static ponderomotive end barrier + end-loss direct conversion
import numpy as np
from rootf import brentq
from fus import *
amu=1.66053907e-27; mu0=4e-7*np.pi
T=15.0; n=3e20; V=20.0; mi=2.5*amu
lnL=17.0
# NRL ion collision time tau_i = 2.09e7 T_eV^1.5 mu^0.5/(n_cm3 lnL)  [s]
tii=2.09e7*(T*1e3)**1.5*np.sqrt(2.5)/(n*1e-6*lnL)
print(f"tau_ii(n=3e20,T=15keV,DT)= {tii*1e3:.2f} ms")
# Pastukhov form used by MCTrans++ (Schwartz et al. JPP 2024, eq.21, ions Sigma=1):
#   tau_p = (sqrt(pi)/2) tau_ii ln(R) X exp(X)
def taup(X,R): return np.sqrt(np.pi)/2*tii*np.log(R)*X*np.exp(X)
cPf=0.25*float(sigv(T,'DT'))*E['DT']; Pf=cPf*n*n*V
Pbr=pbrem(n,T)*V; Psyn=2e6; Pimp=2e6; fa=0.8
cs=np.sqrt(T*keV/mi)   # cold-ion sound speed sqrt(Te/mi)
print(f"P_f={Pf/1e6:.1f} MW  c_s={cs:.3e} m/s")
def ledger(R,dXp=0.0,eta_dc=0.0,eta_in=0.9,other=8e6,tau_perp=np.inf,verbose=False,Bmid=3.0,dr=0.6):
    # find X_cf needed so that overall Q_eng is maximal? No: fix target tau_p, solve below
    pass
# Step 1: what confinement time is needed?  Astra assumed tau_tr=0.65 s (plus radiation) -> tau_E=0.58 s
for R in (4,6,8,12):
    for tgt in (0.27,0.65):
        X=brentq(lambda x: taup(x,R)-tgt,0.01,30)
        print(f"R={R:2d} need tau_p={tgt} s -> tau_p/tau_ii={tgt/tii:5.1f}, X={X:.2f}")
# Step 2: map X to Mach and voltage. Ions: X_i = (M^2/4)(1-1/R) - dXp? (Ti=Te,Z=1; MCTrans++ eq.)
# extra static ponderomotive barrier adds dXp (in units of T) directly to X.
print()
def needs(R,X,dXp,Bmid=3.0,dr=0.6):
    Xcf=max(X-dXp,0.0)
    M=np.sqrt(4*Xcf/(1-1/R)); u=M*cs
    Phi=u*Bmid*dr                     # E_r = u B integrated over annulus width dr (upper estimate)
    Erot_per_ion=0.5*mi*u*u/keV       # keV
    return M,u,Phi,Erot_per_ion
for R in (6,8):
    X=brentq(lambda x: taup(x,R)-0.65,0.01,30)
    for dXp in (0,1,2,3):
        M,u,Phi,Er=needs(R,X,dXp)
        print(f"R={R} X={X:.2f} dXp={dXp}: M={M:.2f} u={u/1e6:.2f}e6 m/s V~{Phi/1e6:.2f} MV  KE_rot/ion={Er:.0f} keV")
# Step 3: power ledger with rotation energy carried by each lost ion and end direct conversion
print()
def Qeng(R,dXp,eta_dc,eta_in=0.85,other=8e6,eta_th=0.42,tau_perp_E=np.inf,tgt=0.65):
    X=brentq(lambda x: taup(x,R)-tgt,0.01,30)
    M,u,Phi,Er=needs(R,X,dXp)
    Gam=n*V/tgt                     # ion (=pair) loss rate, 1/s
    Xe=X                            # electrons held by ambipolar potential of order X*Te
    Epair=(Er + 2*T + 2*T + Xe*T)*keV   # rot KE + ion thermal + electron thermal + ambipolar drop
    Pend=Gam*Epair
    Pperp=(3*n*T*keV*V)/tau_perp_E
    Prad=Pbr+Psyn+Pimp
    Pin=Pend+Pperp+Prad-0.2*fa*Pf   # supplied by the radial-current (DC) drive
    gross=eta_th*(0.8*Pf+Prad+Pperp+(1-eta_dc)*Pend+0.2*(1-fa)*Pf)+eta_dc*Pend
    rec=Pin/eta_in+other
    return dict(X=X,M=M,V=Phi,Pend=Pend/1e6,Pin=Pin/1e6,Qpl=Pf/Pin,Qeng=gross/rec,Pnet=(gross-rec)/1e6)
for R in (6,8):
  for dXp in (0,2):
    for eta_dc in (0.0,0.5,0.7):
        d=Qeng(R,dXp,eta_dc)
        print(f"R={R} dXp={dXp} eta_dc={eta_dc}: X={d['X']:.2f} M={d['M']:.2f} V~{d['V']/1e6:.2f}MV Pend={d['Pend']:.0f}MW Pin={d['Pin']:.1f}MW Qpl={d['Qpl']:.1f} Qeng={d['Qeng']:.2f} Pnet={d['Pnet']:.0f}MW")
# Sensitivity: radial (perpendicular) energy confinement time needed
print()
for tpe in (np.inf,5,2,1):
    d=Qeng(8,2,0.6,tau_perp_E=tpe)
    print(f"tau_perp_E={tpe}: Pin={d['Pin']:.1f} MW Qpl={d['Qpl']:.1f} Qeng={d['Qeng']:.2f}")
# Beta at midplane: thermal + note centrifugal
for B in (3,4,5):
    p=2*n*T*keV; print(f"Bmid={B} T: thermal beta={p*2*mu0/B**2:.2f}")
# Garage D-D bench: small rotating mirror, CMFX-like
print()
nb=5e18; Tb=0.5; Vb=2e-3
Ydd=0.5*nb*nb*(float(sigv(Tb,'DDn')))*Vb
print(f"bench n={nb:.0e} T={Tb} keV V={Vb*1e3:.0f} L: D-D neutron rate {Ydd:.2e} n/s")
for Tb in (0.3,1.0):
    print(f"  T={Tb}: {0.5*nb*nb*float(sigv(Tb,'DDn'))*Vb:.2e} n/s")
