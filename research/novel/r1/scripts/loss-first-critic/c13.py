# Concepts 1 and 3: D-He3 (50:50) spherical tokamak, two-temperature 0-D with parabolic profiles
import numpy as np
from common import *
np.set_printoptions(precision=3)
rho=np.linspace(0,1,401); w=2*rho  # cylindrical volume weight (normalized integral dV/V = 2 rho drho)
def avg(f): return np.trapezoid(f*w,rho)

def plasma(R=3.0,A=1.6,kap=2.5,B=None,ne0=2.0e20,Ti0=100.,tr=1.0,Rw=0.9,alphan=0.5,alphat=1.0,fHe=0.5,beta_t=None,lnL=18.):
    a=R/A; V=2*np.pi**2*R*a**2*kap
    ne=ne0*((1-rho**2)**alphan+0.02); Ti=Ti0*(1-rho**2)**alphat+0.5; Te=tr*Ti
    # 50:50 D:He3 by number: nD=nHe=n, ne=3n
    nD=ne/(1+2*fHe/(1-fHe)) ; nHe=nD*fHe/(1-fHe)
    Zeff=(nD+4*nHe)/ne
    pDHe=nD*nHe*sv('DHe3',Ti)*18.35*MeV
    # D-D side reactions (both branches) ; DD-n: 3.27 MeV (0.82 MeV charged He3), DD-p: 4.03 MeV all charged
    rDD=0.5*nD**2
    pDDn_ch=rDD*sv('DDn',Ti)*0.82*MeV; pDDn_n=rDD*sv('DDn',Ti)*2.45*MeV
    pDDp=rDD*sv('DDp',Ti)*4.03*MeV
    Pch=V*avg(pDHe+pDDn_ch+pDDp); Pn=V*avg(pDDn_n); Pf=Pch+Pn
    Pbr=V*avg(brems(ne,Te,Zeff))
    # P_ie: electrons <- D and He3
    Pie=V*avg(1.5*ne*(Ti-Te)*keV*(nu_eq_e(nD,1,2.014,Te,Ti,lnL)+nu_eq_e(nHe,2,3.016,Te,Ti,lnL)))
    W=V*avg(1.5*(ne*Te+(nD+nHe)*Ti)*keV)
    p_avg=avg((ne*Te+(nD+nHe)*Ti)*keV)
    if B is None: B=np.sqrt(2*4e-7*np.pi*p_avg/beta_t)
    beta=p_avg/(B**2/(2*4e-7*np.pi))
    Psyn=psync_albajar(R,a,kap,B,ne0,tr*Ti0,Rw,alphan,alphat)*1e6
    return dict(V=V,B=B,beta=beta,Pf=Pf,Pch=Pch,Pn=Pn,Pbr=Pbr,Psyn=Psyn,Pie=Pie,W=W,nebar=avg(ne),Teav=avg(Te),Tiav=avg(Ti))

print("=== Concept 3: P_ie/P_charged and P_rad/P_charged vs Te/Ti (density independent except lnL) ===")
print("Ti0  Te/Ti  Pie/Pch  Pbr/Pch  f_ch_needed(Pie/Pch - f_i,coll)")
# collisional ion share of charged power from Parisi App. C: ~0.2 at Te=60 keV; lower at lower Te? (higher at low Te since Ecrit ~ Te)
for Ti0 in [70,100,150]:
    for tr in [1.0,0.7,0.5,0.3]:
        p=plasma(Ti0=Ti0,tr=tr,B=6.0)
        print(f"{Ti0:4.0f} {tr:5.2f} {p['Pie']/p['Pch']:8.2f} {p['Pbr']/p['Pch']:8.2f}")

print()
print("=== Concept 1: D-He3 ST point (R=3, A=1.6, kappa=2.5), beta_t chosen, Albajar synchrotron ===")
for (ne0,Ti0,bt) in [(2.0e20,100.,0.3),(3.0e20,100.,0.3),(2.0e20,70.,0.3),(3.0e20,70.,0.4)]:
  for Rw in [0.8,0.9,0.95,0.99]:
    p=plasma(ne0=ne0,Ti0=Ti0,tr=1.0,Rw=Rw,beta_t=bt)
    net=p['Pch']-p['Pbr']-p['Psyn']
    tauE_need=p['W']/net if net>0 else np.inf
    print(f"ne0={ne0:.1e} Ti0={Ti0:.0f} beta={bt} B={p['B']:.2f}T Rw={Rw}: Pf={p['Pf']/1e6:.0f} MW Pbr={p['Pbr']/1e6:.0f} Psyn={p['Psyn']/1e6:.0f} net={net/1e6:.0f} MW, tauE_needed={tauE_need:.2f}s, W={p['W']/1e6:.0f} MJ")
