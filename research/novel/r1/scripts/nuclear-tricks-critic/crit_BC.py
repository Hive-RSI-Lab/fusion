import numpy as np
# ---------- Concept B ----------
# Bosch-Hale D(d,p)T S-factor (CM keV), cross-section in mb
BG=31.3970; mrc2=937814.0
A=[5.5576e4,2.1054e2,-3.2638e-2,1.4987e-6,1.8181e-10]
def S(E): return A[0]+E*(A[1]+E*(A[2]+E*(A[3]+E*A[4])))
def sig(Ecm,Ue=0.0):  # cm^2
    return S(Ecm)/(Ecm*np.exp(BG/np.sqrt(Ecm)))*1e-27*np.exp(BG*Ue/(2*Ecm**1.5))
# low-energy electronic stopping (Lindhard ~ sqrt(E)); eps per atom in eV cm^2 at E_lab(D) keV
# anchors (approx SRIM-class, proton at same velocity, ~2.5-5 keV/u): eps_H ~3.5e-15*sqrt(E/10), Zr ~ 17e-15, Pd ~ 21e-15 at 10 keV D
def eps(Elab,host):
    k={'H':3.5e-15,'Zr':17e-15,'Pd':21e-15}[host]
    return k*np.sqrt(Elab/10.0)
def Ythick(E0,host,x,Ue=0.0):
    Es=np.linspace(1.5,E0,3000)
    e_per_D=eps(Es,host)/x+eps(Es,'H')   # eV cm^2 per D atom
    return np.trapezoid(sig(Es/2,Ue)/(e_per_D*1e-3),Es)  # eps in keV cm2
print("Thick-target D(d,p) yield per incident D, crude sqrt(E) stopping [N]")
print("E_lab  ZrD2      PdD0.7    PdD0.3   ratio Zr/Pd0.7  Zr/Pd0.3")
for E in [5,10,20,30]:
    z=Ythick(E,'Zr',2.0); p7=Ythick(E,'Pd',0.7); p3=Ythick(E,'Pd',0.3)
    print(f"{E:4d}  {z:.2e}  {p7:.2e}  {p3:.2e}   {z/p7:.2f}  {z/p3:.2f}")
I=50e-6/1.602e-19
prop={5:7.0e-14,10:9.7e-12}  # proposal ZrD2 Y with Ue=300 eV
for E in [5,10]:
    r7=Ythick(E,'Zr',2.0,0.31)/Ythick(E,'Pd',0.7,0.31); r3=Ythick(E,'Zr',2.0,0.31)/Ythick(E,'Pd',0.3,0.31)
    p7=prop[E]/r7; p3=prop[E]/r3
    print('E',E,'screened enhancement Pd0.7',Ythick(E,'Pd',0.7,0.31)/Ythick(E,'Pd',0.7))
    det=0.0354
    print(f"E={E}: PdD0.7 p/s {p7*I:.1f}, detected {p7*I*det:.2f}/s; PdD0.3 detected {p3*I*det:.2f}/s; "
          f"t(1%,5sig)= {2*(5/0.01)**2/(p7*I*det)/3600:.1f} h (x0.7) / {2*(5/0.01)**2/(p3*I*det)/3600:.1f} h (x0.3); t(15%)= {2*(5/0.15)**2/(p3*I*det)/3600:.2f} h (x0.3)")
# permeation gas load
nPd=6.8e22
for x,Dc in [(0.7,1e-7),(0.7,3e-7),(0.3,1e-7)]:
    J=Dc*x*nPd/50e-4   # D atoms/cm2/s, front surface at ~0
    Q=J/2/2.45e19      # mbar L /s per cm2 (295 K)
    print(f"x={x} D={Dc:.0e}: J={J:.1e} D/cm2/s -> {Q:.2e} mbar L/s per cm2; p(300 L/s)={Q/300:.1e} mbar")
# gas target contribution (beam traverses D2 at pressure p over path Lg at full energy)
for p_mbar in [1e-5,1e-4]:
    nD=2*p_mbar*100/(1.38e-23*295)*1e-6
    for E in [5,10]:
        Yg=nD*10*sig(E/2)
        Yt=Ythick(E,'Pd',0.7)
        print(f"p={p_mbar:.0e} mbar, 10 cm path, E={E}: Ygas/Ythick={Yg/Yt:.1e}")
# depth sampled: projected range-ish (keV / (eps*n)) for D in PdD0.7
for E in [5,10,20]:
    Es=np.linspace(0.05,E,2000); n=nPd
    R=np.trapezoid(1/((eps(Es,'Pd')+0.7*eps(Es,'H'))*1e-3*n),Es)
    # depth where 50% of yield comes from: yield-weighted
    dEdx=(eps(Es,'Pd')+0.7*eps(Es,'H'))*1e-3*n
    w=sig(Es/2)/dEdx
    cumY=np.cumsum(w[::-1])/np.sum(w); depth=np.cumsum((1/dEdx)[::-1]*(Es[1]-Es[0]))
    d50=depth[np.searchsorted(cumY,0.5)]
    print(f"E={E} keV D in PdD0.7: electronic range ~{R*1e7:.0f} nm; 50% of yield from first {d50*1e7:.0f} nm")
# Gamow peak for DD plasma
for T in [10,20,50]:
    E0=(BG*T/2)**(2/3); f=np.exp(BG*0.3/(2*E0**1.5))
    print(f"kT={T}: Gamow peak {E0:.1f} keV CM; 300 eV screening factor there {f:.4f}")
# neutron dose at 1 m for 8e5 n/s
print("dose at 1 m, 8e5 n/s: %.2f uSv/h"%(8e5/(4*np.pi*1e4)*4e-10*3600*1e6))
# 300 um Si MIP deposit
print("MIP MPV in 300 um Si ~ %.0f keV"%(300*0.28))
# ---------- Concept C ----------
P=482e6; Ef=17.59*1.602e-13
rate=P/Ef; print(f"\nARC 482 MW: fusion rate {rate:.2e}/s; T burn {rate/6.022e23*3.016*86400:.0f} g/day")
for TBE in [0.005,0.02,0.1,0.3]:
    Tin=rate/TBE; gTs=Tin/6.022e23*3.016
    for dwell in [10,20]:
        inv=gTs*dwell*60
        print(f"TBE {TBE:.3f}: T fuelling {Tin:.1e}/s = {gTs*1e3:.1f} mg/s; T held in polarizer at {dwell} min dwell = {inv:.1f} g; decay heat {inv*0.324:.1f} W at 2 K")
def gain(PD,PT,fr): return 1+0.5*PD*PT*(1-fr)**2
for PD,PT in [(0.8,0.8),(0.4,0.8),(0.2,0.6),(0.4,0.4)]:
    print(f"PD={PD} PT={PT}: gain fr=0 {gain(PD,PT,0):.3f}, fr=0.3 {gain(PD,PT,0.3):.3f}, fr=0.5 {gain(PD,PT,0.5):.3f}")
# stray-field estimate: CS as dipole
for Bin,a,L,r in [(12,0.6,4,5),(12,0.6,4,8),(13,1.3,12,15)]:
    print(f"CS B={Bin} T a={a} L={L} m -> dipole field at r={r} m: {Bin*a**2*L/(4*r**3)*1e3:.0f} mT")
# Boltzmann (brute force) deuteron pol at 5 T, 2 K vs 12 mK/15 T
hb=1.0546e-34; kB=1.381e-23
gD=2*np.pi*6.536e6; gT=2*np.pi*45.41e6
for B,T in [(5,2),(5,1),(15,0.012)]:
    x=gD*hb*B/(kB*T); PD=4*np.tanh(x/2)/(3+np.cosh(x)) if False else (2*np.sinh(x))/(1+2*np.cosh(x))
    y=gT*hb*B/(2*kB*T); PT=np.tanh(y)
    print(f"B={B} T, T={T} K: thermal P_D={PD:.4f}, P_T={PT:.4f}")
print("\nAbsolute (my stopping anchors), screened Ue=0.31 keV, 50 uA, 4 PINs Omega/4pi=0.0354")
for E in [5,10]:
    for host,x in [('Zr',2.0),('Pd',0.7),('Pd',0.3)]:
        Y=Ythick(E,host,x,0.31); d=Y*I*0.0354
        print(f"E={E} {host}D{x}: Y={Y:.2e} emitted {Y*I:.1f}/s detected {d:.3f}/s; 5sig 1%: {2*(5/0.01)**2/d/86400:.1f} d; 15%: {2*(5/0.15)**2/d/3600:.1f} h")
print("author eps per ZrD2 formula unit at 10 keV: %.1e ; mine: %.1e"%(3*1.5e-15, eps(10,'Zr')+2*eps(10,'H')))
