import numpy as np
e=1.602176634e-19; me=9.1093837e-31; mp=1.67262192e-27; amu=1.66053907e-27
keV=1e3*e; MeV=1e6*e
# Bosch-Hale 1992 reactivities, T in keV, returns m^3/s
BH={'DT':(34.3827,1124656,1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5),
    'DHe3':(68.7508,1124572,5.51036e-10,6.41918e-3,-2.02896e-3,-1.91080e-5,1.35776e-4,0,0),
    'DDn':(31.3970,937814,5.43360e-12,5.85778e-3,7.68222e-3,0,-2.964e-6,0,0),
    'DDp':(31.3970,937814,5.65718e-12,3.41267e-3,1.99167e-3,0,1.05060e-5,0,0)}
def sv(r,T):
    BG,mrc2,C1,C2,C3,C4,C5,C6,C7=BH[r]; T=np.asarray(T,float)
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
def brems(ne,Te,Zeff):
    """W/m^3, Te keV; relativistic fit (Rider 1995 / Stott)"""
    x=Te/511.
    return 5.34e-37*ne**2*np.sqrt(Te)*(Zeff*(1+0.7936*x+1.874*x**2)+3/np.sqrt(2)*x*(1+1.1*x+x**2-1.25*x**2.5))
def psync_albajar(R,a,kap,B,ne0,Te0,Rw,alphan,alphat,tbeta=2.0):
    """Albajar, Johner, Granata NF 41 (2001) 665 fit as coded in PROCESS; MW. ne0 m^-3, Te0 keV central"""
    n20=ne0*1e-20
    pao=6040.0*a*n20/B
    G=0.93*(1+0.85*np.exp(-0.82*R/a))
    K=(alphan+3.87*alphat+1.46)**(-0.79)*(1.98+alphat)**1.36*tbeta**2.14*(tbeta**1.53+1.87*alphat-0.16)**(-1.33)
    dum=(1+0.12*(Te0/pao**0.41)*(1-Rw)**0.41)**(-1.51)
    return 3.84e-8*(1-Rw)**0.5*R*a**1.38*kap**0.79*B**2.62*n20**0.38*Te0*(16+Te0)**2.61*dum*G*K
def nu_eq_e(nj,Zj,Aj,Te,Tj,lnL=17.):
    """NRL energy-equilibration rate electrons<-species j (s^-1); T in keV"""
    me_g=9.109e-28; mj_g=Aj*1.6605e-24
    return 1.8e-19*np.sqrt(me_g*mj_g)*Zj**2*(nj*1e-6)*lnL/(me_g*Tj*1e3+mj_g*Te*1e3)**1.5
