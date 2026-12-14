import numpy as np, sys
sys.path.insert(0,'.')
from common import *
rho=np.linspace(0,1,1001); x=rho**2
def avg(f): return np.trapezoid(f*2*rho,rho)
def point(R,H,an,aT,Tavg,Bcoil=26,D=0.6,bN=2.6,Paux_min=3e6,fbs=0.6,gcd=0.3e20,Ipref=(7.1,2.0,9.5)):
    a=R/3;k=1.8; B0=Bcoil*(R-a-D)/R
    Ip=Ipref[0]*(R/Ipref[1])*(B0/Ipref[2])   # fixed q95, A
    V=2*np.pi**2*R*a**2*k
    p=bN/100*Ip/(a*B0)*B0**2/(2*mu0)
    pn=(1-x)**an; pT=(1-x)**aT; T0=Tavg/avg(pT)
    n0=p/(1.9*e*1e3*avg(pn*pT*T0)); ne=n0*pn; T=T0*pT
    nbar=avg(ne); fGW=nbar/(Ip/(np.pi*a**2)*1e20)
    Pf=avg((0.85*ne/2)**2*sv_DT(np.maximum(T,0.05))*EF)*V; Pb=avg(5.35e-37*ne**2*1.6*np.sqrt(T))*V
    W=avg(1.5*e*1e3*1.9*ne*T)*V
    C=0.0562*H*Ip**0.93*B0**0.15*(nbar/1e19)**0.41*R**1.97*(1/3)**0.58*k**0.78*2.5**0.19
    Ploss=((W/1e6)/C)**(1/0.31)*1e6  # W
    Pheat=Ploss-Pf/5+Pb
    Pcd=nbar*R*Ip*1e6*(1-fbs)/gcd
    Paux=max(Pheat,Pcd,Paux_min)
    Pth=1.1*0.8*Pf+0.2*Pf+Paux
    Qe=0.4*Pth/(Paux/0.35+20e6)
    return dict(R=R,B0=B0,Ip=Ip,fGW=fGW,Pf=Pf/1e6,Pheat=Pheat/1e6,Pcd=Pcd/1e6,Qp=Pf/Paux,Qe=Qe,Qe_noCD=0.4*(1.08*Pf+max(Pheat,Paux_min))/(max(Pheat,Paux_min)/0.35+20e6))
print("design point check (no CD, H=2, LiWF):")
d=point(2.0,2.0,1.0,0.1,13.3); print({k:round(v,2) for k,v in d.items()})
print("\nScan, max Q_eng over <T> in 6..20 keV subject to fGW<=0.9; fbs=0.6, gamma_CD=0.3e20 A/W/m2")
Tl=[6,7,8,9,10,11,12,13.3,15,17,20]
for prof,an,aT in [('LiWF',1.0,0.1),('flat-n',0.0,0.1),('peaked',0.5,1.5)]:
  for H in [1.0,1.3,1.5,2.0]:
    for R in [2.0,2.3,2.6,3.0]:
      c=[point(R,H,an,aT,T) for T in Tl]; c=[d for d in c if d['fGW']<=0.9 and d['Pheat']>-1e9]
      if not c: print(prof,H,R,'none'); continue
      b=max(c,key=lambda d:d['Qe']); bn=max(c,key=lambda d:d['Qe_noCD'])
      print(f"{prof:7s} H={H} R={R}: B0={b['B0']:.1f} Ip={b['Ip']:.1f} fGW={b['fGW']:.2f} Pfus={b['Pf']:.0f} Pheat={b['Pheat']:.0f} Pcd={b['Pcd']:.0f} Qp={b['Qp']:.1f} Qeng(with CD)={b['Qe']:.2f} | best noCD: Pfus={bn['Pf']:.0f} Qeng={bn['Qe_noCD']:.2f}")
