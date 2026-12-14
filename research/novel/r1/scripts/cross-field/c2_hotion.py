# Concept 2: zero-transport Q bound vs Ti, Te for p-11B and D-3He; required ion-heating share; Kawazura beta_i
import numpy as np
from scipy.integrate import quad
e=1.602176634e-19; me=9.1093837e-31; c=2.99792458e8; mc2=511.0
alpha=1/137.036; re=2.8179403e-15
K0=alpha*re**2*me*c**3   # W m^3
# check NR limit of e-i form: (32/3) sqrt(2/pi) K0 sqrt(t) vs 5.35e-37 sqrt(TkeV) W m^3
print("check NR brems prefactor:",(32/3)*np.sqrt(2/np.pi)*K0/np.sqrt(mc2), "W m^3 keV^-0.5 (textbook 5.35e-37)")
eta=0.5616
def Pbrem(ne,Z2sum,TekeV):
    # Z2sum = sum_j n_j Z_j^2 ; Svensson-type fits as quoted in arXiv 2201.12818 eqs 27-28 (coefficients reconstructed)
    t=TekeV/mc2
    if t<1:
        fei=(32/3)*np.sqrt(2*t/np.pi)*(1+1.78*t**1.34)
        fee=(20/(9*np.sqrt(np.pi)))*(44-3*np.pi**2)*t**1.5*(1+1.1*t+t**2-1.25*t**2.5)
    else:
        fei=12*t*(np.log(2*eta*t)+0.42+1.5)
        fee=24*t*(np.log(2*eta*t)+1.25)
    return K0*(ne*Z2sum*fei+ne**2*fee)
def bh(T,BG,mrc2,C):  # Bosch-Hale, T keV -> m^3/s
    C1,C2,C3,C4,C5,C6,C7=C
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
def sv_DHe3(T): return bh(T,68.7508,1124572,(5.51036e-10,6.41918e-3,-2.02896e-3,-1.91080e-5,1.35776e-4,0,0))
def sv_DT(T): return bh(T,34.3827,1124656,(1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5))
def sv_DD(T):  # both branches
    a=bh(T,31.3970,937814,(5.65718e-12,3.41267e-3,1.99167e-3,0,1.05060e-5,0,0))
    b=bh(T,31.3970,937814,(5.43360e-12,5.85778e-3,7.68222e-3,0,-2.964e-6,0,0))
    return a+b
import sys
RSCALE=float(sys.argv[1]) if len(sys.argv)>1 else 1.0
def sv_pB(T):  # Nevins-Swain 2000 fit (recalled, not checked against source)
    C1,C2,C3,C4,C5,C6,C7=4.4467e-14,-5.9357e-2,2.0165e-1,1.0404e-3,2.7621e-3,-9.1653e-6,9.8305e-7
    BG2=22589.; mc=859526.  # BG2 = B_G^2 in keV
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG2/(4*th))**(1/3)
    # empirical: non-resonant term as recalled evaluates directly to m^3/s (peak ~3.7e-22 near 500 keV); resonance term in cm^3/s
    s=C1*th*np.sqrt(xi/(mc*T**3))*np.exp(-3*xi)+5.41e-15*1e-6*T**-1.5*np.exp(-148/T)
    return s*RSCALE
print("sanity: DT(10)=%.3e DHe3(100)=%.3e DD(50)=%.3e pB(150)=%.3e pB(300)=%.3e pB(600)=%.3e m^3/s"%(sv_DT(10),sv_DHe3(100),sv_DD(50),sv_pB(150),sv_pB(300),sv_pB(600)))
def ion_frac(E0keV,TekeV,Afast,ions):  # Stix fraction of fast-ion energy to bulk ions
    s=sum(n*Z**2/A for n,Z,A in ions)/sum(n*Z for n,Z,A in ions)
    Ec=14.8*TekeV*Afast*s**(2/3)
    x=E0keV/Ec
    return quad(lambda u:1/(1+u**1.5),0,x)[0]/x
def Pie(ne,TekeV,TikeV,ions,lnL=18.):
    # NRL: nu = 1.8e-19 sqrt(me mi) Z^2 n_i lnL/(mi Te)^1.5 (cgs, eV); P = 1.5 ne nu (Ti-Te)
    meg=9.109e-28; mpg=1.6726e-24; tot=0
    for n,Z,A in ions:
        mi=A*mpg
        nu=1.8e-19*np.sqrt(meg*mi)*Z**2*(n*1e-6)*lnL/(mi*TekeV*1e3+meg*TikeV*1e3)**1.5
        tot+=1.5*ne*nu*(TikeV-TekeV)*1e3*e
    return tot
def scan(fuel,Ti,ne=1e20):
    out=[]
    for Te in np.linspace(5,Ti,300):
        if fuel=="pB":
            xB=0.15; npp=ne/(1+5*xB); nB=xB*npp
            ions=[(npp,1,1.007),(nB,5,11.0)]
            Pf=npp*nB*sv_pB(Ti)*8.68e3*1e3*e
            fi=ion_frac(2900,Te,4,ions)  # alphas ~2.9 MeV mean
        else:
            nD=ne/3; nHe=ne/3  # ne = nD + 2 nHe
            ions=[(nD,1,2.014),(nHe,2,3.016)]
            Pf=nD*nHe*sv_DHe3(Ti)*18.35e3*1e3*e + 0.5*nD**2*sv_DD(Ti)*3.65e3*1e3*e*0.6  # DD w/o neutron energy share approx
            fi=ion_frac(14700,Te,1,[(nD,1,2.0),(nHe,2,3.0)])*0.8+ion_frac(3600,Te,4,ions)*0.2
        Z2=sum(n*Z**2 for n,Z,A in ions)
        Pb=Pbrem(ne,Z2,Te)
        P_ie=Pie(ne,Te,Ti,ions)
        Paux=Pb-Pf
        Q=Pf/Paux if Paux>0 else np.inf
        Pai=P_ie-fi*Pf; Pae=Paux-Pai
        out.append((Te,Q,Pf,Pb,P_ie,fi,Pai,Pae))
    return np.array(out)
def kaw(beta,TiTe): return 35/(1+(beta/15)**-1.4*np.exp(-0.1/TiTe))
def beta_needed(ratio,TiTe):
    from scipy.optimize import brentq
    if ratio>=35: return np.inf
    if ratio<=kaw(1e-4,TiTe): return 0
    return brentq(lambda b:kaw(b,TiTe)-ratio,1e-4,1e6)
for fuel,Tis in [("pB",[150,200,300,400,600]),("DHe3",[50,70,100])]:
    print(f"\n== {fuel}: zero-transport, brems only (no sync), ne=1e20 ==")
    for Ti in Tis:
        r=scan(fuel,Ti)
        # feasible: need Pai>=0 and Pae>=0 (aux split nonnegative); pick max Q
        best=None
        for row in r:
            Te,Q,Pf,Pb,P_ie,fi,Pai,Pae=row
            if Pb<=Pf: Q=np.inf
            if Pai>=-1e-9 and Pae>=-1e-9:
                if best is None or Q>best[1]: best=row
        if best is None:
            print(f' Ti={Ti}: no feasible split'); continue
        Te,Q,Pf,Pb,P_ie,fi,Pai,Pae=best
        share=Pai/(Pai+Pae) if (Pai+Pae)>0 else np.nan
        ratio=Pai/max(Pae,1e-30)
        bn=beta_needed(ratio,Ti/Te)
        print(f" Ti={Ti:4.0f} best Te={Te:6.1f} Ti/Te={Ti/Te:4.2f} Q_bound={Q:6.2f} Pf={Pf/1e6:7.2f} Pbrem={Pb/1e6:7.2f} Pie={P_ie/1e6:7.2f} MW/m3 ion-share={share:5.3f} Qi/Qe={ratio:8.2f} beta_i(Kawazura)={bn:8.2f}")
    # also: equal-temperature reference
    for Ti in Tis:
        r=scan(fuel,Ti); row=r[-1]
        print(f"  Te=Ti={Ti}: Q_bound={row[1]:.3f}")
print("\nKawazura Qi/Qe table (Ti/Te=1):")
for b in [0.01,0.1,0.3,1,3,10,30,100]:
    print(f" beta_i={b:6.2f}  Qi/Qe={kaw(b,1):7.3f}   (Ti/Te=3: {kaw(b,3):7.3f})")
