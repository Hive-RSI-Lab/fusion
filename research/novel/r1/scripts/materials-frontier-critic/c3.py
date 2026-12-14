import numpy as np, sys
sys.path.insert(0,'.')
from common import *
rhoLi=512.0
# ---- proposer table reproduce (spherical, rf=5cm, n=1.2e25, T=10 keV, dwell 50us)
rf=0.05; n=1.2e25; T=10.0
Vf=4/3*np.pi*rf**3
Pf=(n/2)**2*sv_DT(T)*EF*Vf
Ep=3*n*T*1e3*e*Vf
print(f"proposer spherical: Ep={Ep/1e6:.1f} MJ, Pfus={Pf:.2e} W, Efus(50us)={Pf*50e-6/1e6:.0f} MJ, Qsci={Pf*50e-6/Ep:.1f}")
ntau=10*12*T*1e3*e/(sv_DT(T)*EF); print(f"n*tau for Qsci=10 at 10 keV = {ntau:.2e} s/m3")
# ---- cylindrical drive at same C=10, T0=100 eV, n0=1.2e22, length L=1 m
for L in [1.0]:
    for C in [10,31.6]:
        Tf=0.1*C**(4/3); nf=1.2e22*C**2; Vc=np.pi*(0.5/C)**2*L
        Pc=(nf/2)**2*sv_DT(Tf)*EF*Vc; Epc=3*nf*Tf*1e3*e*Vc
        print(f"cylindrical C={C}: Tf={Tf:.2f} keV nf={nf:.1e} Ep={Epc/1e6:.2f} MJ Pfus={Pc:.2e} W Efus(50us)={Pc*50e-6/1e6:.3f} MJ, G_liner(50% coupling)={Pc*50e-6/(2*Epc):.3f}")
T0req=10/10**(4/3); n0req=1.2e25/100
p0=2*n0req*T0req*1e3*e; print(f"cyl C=10 to 10 keV at n_f=1.2e25: T0={T0req*1e3:.0f} eV, n0={n0req:.1e}, p0={p0:.2e} Pa, B(beta=1)={np.sqrt(2*mu0*p0):.1f} T")
p0s=2*1.2e22*100*e; print(f"spherical start: p0={p0s:.2e} Pa, B(beta=1)={np.sqrt(2*mu0*p0s):.2f} T; B(beta=0.1)={np.sqrt(2*mu0*p0s/0.1):.2f} T")
# ---- thick incompressible liner dynamics (spherical / cylindrical)
def run(geom, Etot_p, rmin_target=None, n0=1.2e22, T0=0.1, r0=0.5, mLi=120.0, L=1.0):
    # plasma energy adiabatic: spherical E~r^-2, cylindrical E~r^-4/3 ; liner KE = 1/2 m_eff(r) rdot^2
    if geom=='sph':
        V=lambda r:4/3*np.pi*r**3; VLi=mLi/rhoLi
        R=lambda r:(r**3+VLi*3/(4*np.pi))**(1/3)
        meff=lambda r:4*np.pi*rhoLi*r**3*(1-r/R(r)); expo=2.0
    else:
        V=lambda r:np.pi*r**2*L; VLi=mLi/rhoLi
        R=lambda r:np.sqrt(r**2+VLi/(np.pi*L))
        meff=lambda r:2*np.pi*rhoLi*L*r**2*np.log(R(r)/r); expo=4/3
    Ep0=3*n0*T0*1e3*e*V(r0)
    Ep=lambda r:Ep0*(r0/r)**expo
    Etot=Ep0+Etot_p
    # turning point
    rmin=r0*(Ep0/Etot)**(1/expo)
    def Tk(r): return T0*(r0/r)**expo
    def nn(r): return n0*(r0/r)**(3 if geom=='sph' else 2)
    def pf(r): return (nn(r)/2)**2*sv_DT(Tk(r))*EF*V(r)
    def rdot(r): return np.sqrt(max(2*(Etot-Ep(r))/meff(r),1e-30))
    # integrate dt=dr/rdot from rmin to r0, substitution to handle sqrt singularity
    # substitution r=rmin+u^2 removes 1/sqrt singularity
    u=np.linspace(0,np.sqrt(r0-rmin),200001)[1:]
    rr=rmin+u**2
    g=np.array([pf(x)/rdot(x) for x in rr[::50]])*2*u[::50]
    Y=2*np.trapezoid(g,u[::50])
    Pmax=pf(rmin); tau_eff=Y/Pmax
    return rmin, Tk(rmin), nn(rmin), Ep(rmin), Y, tau_eff, rdot(1.5*rmin)
for geom in ['sph','cyl']:
    for Ein in [30e6]:
        for mLi in [120,1000,1e4]:
            rmin,Tm,nm,Epm,Y,te,v15=run(geom,Ein,mLi=mLi)
            print(f"{geom} mLi={mLi:6.0f} kg: rmin={rmin*100:.1f} cm Tmax={Tm:.2f} keV nmax={nm:.1e} Ep={Epm/1e6:.1f} MJ  Yfus={Y/1e6:.2f} MJ  burn-weighted dwell={te*1e6:.1f} us  v(1.5rmin)={v15:.0f} m/s  G(Ep/E_KE=0.5)={Y/(2*Ein):.3f}")
# what n0 needed (spherical, thick liner, fixed T0=100eV, C=10) for G=5 at 50% coupling? scan n0 (rmin fixed by energy ratio: C=10 when Ein=99*Ep0)
print("spherical thick-liner scan, C=10 fixed (Ein=99 Ep0):")
for n0 in [1.2e22,1e23,1e24]:
    Ep0=3*n0*100*e*4/3*np.pi*0.125
    rmin,Tm,nm,Epm,Y,te,v15=run('sph',99*Ep0,n0=n0,mLi=1000)
    print(f"  n0={n0:.1e}: Ein={99*Ep0/1e6:.1f} MJ  Y={Y/1e6:.1f} MJ  dwell={te*1e6:.1f} us  G(50%)={Y/(2*99*Ep0):.2f}")
# ---- SMES AC loss + cryo, and BOP in Q_eng
def Qeng(G,ed,eb,M=1.15,eth=0.45,extra=0.0,PBOP_perKE=0.0):
    return eth*(G*(0.8*M+0.2)+(1-eb))/(1/ed-eb*ed+extra+PBOP_perKE)
EKE=60e6; f=1.0
for G,ed,eb in [(5,0.5,0),(5,0.8,0.4),(5,0.9,0.6),(0.5,0.8,0.4),(1.0,0.8,0.4)]:
    bop=15e6/(EKE*f)
    for acf,cryo in [(0,0),(0.003,40),(0.01,40)]:
        extra=acf*cryo*(1/ed)  # AC loss fraction of cycled energy x cryo W/W
        print(f"G={G} ed={ed} eb={eb} ACfrac={acf} cryo={cryo}: Q_eng driver-only={Qeng(G,ed,eb,extra=extra):.2f}  with 15 MWe BOP={Qeng(G,ed,eb,extra=extra,PBOP_perKE=bop):.2f}")
# liner Joule loss estimate
rho_e=2.4e-7; t=1e-3; om=np.pi/t; d=np.sqrt(2*rho_e/(mu0*om))
pd=60e6/(np.pi*0.25*1.0); Bd=np.sqrt(2*mu0*pd)
q=Bd**2*rho_e/(mu0**2*d); A=2*np.pi*0.5*1.0
print(f"skin depth {d*100:.1f} cm, mean drive pressure {pd:.2e} Pa -> B_drive={Bd:.1f} T, Joule {q:.2e} W/m2 -> ~{0.5*q*A*0.5e-3/1e6:.1f} MJ per stroke ({0.5*q*A*0.5e-3/60e6*100:.0f}% of KE)")
print(f"peak converter power ~ {60e6/0.5e-3/1e9:.0f} GW for 0.5 ms stroke")
