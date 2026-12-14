# C1: 0-D tokamak power balance, peaked vs flat-Te (low-recycling Li wall) profiles
import numpy as np
def brentq(f,a,b,it=200):
    fa=f(a)
    for _ in range(it):
        c=np.sqrt(a*b); fc=f(c)
        if fa*fc<=0: b=c
        else: a,fa=c,fc
    return np.sqrt(a*b)
mu0=4e-7*np.pi; e=1.602e-19
def sv_dt(T):  # Bosch-Hale DT <sigma v> m^3/s, T keV
    BG=34.3827; mrc2=1124656; C1,C2,C3,C4,C5,C6,C7=1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
rho=np.linspace(0,1,401)[:-1]+0.5/400
def machine(R,B0,A=3.0,kap=1.8,dl=0.4,q95=4.5):
    a=R/A; eps=1/A
    Ip=5*a**2*B0/(R*q95)*(1+kap**2*(1+2*dl**2-1.2*dl**3))/2*(1.17-0.65*eps)/(1-eps**2)**2
    V=2*np.pi**2*R*a**2*kap; S=4*np.pi**2*R*a*np.sqrt((1+kap**2)/2)
    return dict(R=R,a=a,B0=B0,Ip=Ip,V=V,S=S,kap=kap,eps=eps)
def plasma(m,Tavg,fGW=0.9,an=0.5,aT=1.5,fdil=0.85,Zeff=1.6):
    nGW=m['Ip']/(np.pi*m['a']**2)*1e20; navg=fGW*nGW
    nprof=(1-rho**2)**an; nprof*=navg/np.average(nprof,weights=rho)
    Tprof=(1-rho**2)**aT; Tprof*=Tavg/np.average(Tprof,weights=rho)
    w=rho/np.sum(rho)  # volume weights ~ rho drho
    ni=fdil*nprof
    pf=np.sum(w*(ni/2)**2*sv_dt(Tprof))*17.6e6*e*m['V']  # W
    p=np.sum(w*(nprof+ni)*Tprof*1e3*e)       # Pa  (Te=Ti)
    W=1.5*p*m['V']
    beta=p/(m['B0']**2/(2*mu0)); betaN=beta*100*m['a']*m['B0']/m['Ip']
    Pbr=np.sum(w*5.35e-37*Zeff*(nprof)**2*np.sqrt(Tprof))*m['V']
    return dict(Pfus=pf,W=W,betaN=betaN,navg=navg,Pbr=Pbr)
def tau98(m,Ploss_MW,navg,H):
    return H*0.0562*m['Ip']**0.93*m['B0']**0.15*Ploss_MW**-0.69*(navg/1e19)**0.41*2.5**0.19*m['R']**1.97*m['eps']**0.58*m['kap']**0.78
def balance(m,Tavg,H,**kw):
    p=plasma(m,Tavg,**kw)
    # solve P_loss = W/tau(P_loss)
    f=lambda P: P-p['W']/1e6/tau98(m,P,p['navg'],H)
    Pl=brentq(f,1e-3,1e5)
    Pa=0.2*p['Pfus']/1e6
    Paux=Pl+p['Pbr']/1e6-Pa
    return dict(p,Ploss=Pl,Paux=Paux,Pfus_MW=p['Pfus']/1e6,Q=(p['Pfus']/1e6)/max(Paux,1e-9),T=Tavg)
def best(m,H,betaN_max=2.8,Qcap=40,**kw):
    out=None
    for T in np.arange(4,30,0.25):
        r=balance(m,T,H,**kw)
        if r['betaN']>betaN_max: break
        if r['Paux']<=0: r['Q']=np.inf
        if out is None or min(r['Q'],1e9)>min(out['Q'],1e9): out=r
    return out
def Qeng(r,m,eta_th=0.40,eta_aux=0.40,P_bop=20.0,M=1.10):
    Pth=0.8*r['Pfus_MW']*M+0.2*r['Pfus_MW']+max(r['Paux'],0)
    Pg=eta_th*Pth
    Prec=max(r['Paux'],5)/eta_aux+P_bop
    return Pg/Prec, Pg-Prec
prof={'peaked':dict(an=0.5,aT=1.5),'flatTe_peaked_n':dict(an=1.0,aT=0.1)}
print("=== Calibration: ARC-like R=3.3 B0=9.2 q95=7.2 (ARC Ip=7.8MA) ===")
m=machine(3.3,9.2,A=3.3/1.13,kap=1.84,q95=7.2)
print("Ip=%.2f MA V=%.0f m3"%(m['Ip'],m['V']))
for H in [1.0,1.4,1.8,2.0]:
    r=best(m,H,**prof['peaked'])
    print(" H98=%.1f  T=%.1f keV Pfus=%.0f MW Q=%.1f betaN=%.2f Paux=%.1f"%(H,r['T'],r['Pfus_MW'],r['Q'],r['betaN'],r['Paux']))
print()
print("=== Scan: min R with Q_p>=15 and Pfus>=150 MW (A=3, kappa 1.8, q95 4.5, fGW 0.9, betaN<=2.8) ===")
rows=[]
for B0 in [9.2,12.0,13.0]:
  for pn,pk in prof.items():
    for H in [1.0,1.5,2.0,3.0]:
      found=None
      for R in np.arange(0.8,4.01,0.05):
        m=machine(R,B0)
        r=best(m,H,**pk)
        if r and r['Q']>=15 and r['Pfus_MW']>=150:
            found=(R,m,r);break
      if found:
        R,m,r=found
        qe,pnet=Qeng(r,m)
        Pn=0.8*r['Pfus_MW']/m['S']; Psep=(r['Ploss'])/R
        print("B0=%5.1f %-16s H=%.1f -> R=%.2f a=%.2f Ip=%.1fMA T=%.1f Pfus=%4.0f Q=%5.1f Pn/S=%.1f MW/m2 Psep/R=%.0f MW/m Q_eng=%.1f Pnet=%.0f MWe"%(B0,pn,H,R,m['a'],m['Ip'],r['T'],r['Pfus_MW'],min(r['Q'],99),Pn,Psep,qe,pnet))
      else:
        print("B0=%5.1f %-16s H=%.1f -> none <=4 m"%(B0,pn,H))
print()
print("=== Same R, fixed design point R=1.6 m, B0=12.5 T ===")
m=machine(1.6,12.5)
print("a=%.2f Ip=%.1f MA V=%.1f m3 S=%.1f m2"%(m['a'],m['Ip'],m['V'],m['S']))
for pn,pk in prof.items():
  for H in [1.0,1.5,2.0,2.5,3.0]:
    r=best(m,H,**pk); qe,pnet=Qeng(r,m)
    print(" %-16s H=%.1f T=%.1f Pfus=%.0f Q=%.1f betaN=%.2f Paux=%.1f Pn/S=%.1f Psep/R=%.0f Q_eng=%.2f Pnet=%.0f"%(pn,H,r['T'],r['Pfus_MW'],min(r['Q'],99),r['betaN'],r['Paux'],0.8*r['Pfus_MW']/m['S'],r['Ploss']/1.6,qe,pnet))
