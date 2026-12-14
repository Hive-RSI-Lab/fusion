# Concept 1: electron storage-ring current drive (ESR-CD), 0-D numbers
import numpy as np
e=1.602176634e-19; me=9.1093837e-31; c=2.99792458e8; eps0=8.8541878128e-12
mc2_MeV=0.51099895
def Ec(n,lnL=17.0):  # Connor-Hastie critical field, V/m
    return n*e**3*lnL/(4*np.pi*eps0**2*me*c**2)
print("== Connor-Hastie E_c ==")
for n in [0.5e20,1e20,1.3e20,2e20]:
    print(f" n={n:.2e}  E_c={Ec(n):.4f} V/m  drag={Ec(n)*c/1e6:.1f} MeV/s per electron")
# ARC-like
R=3.3; a=1.13; kap=1.84; n=1.3e20; B=9.2; Ip=7.8e6; fBS=0.63
lnL=17.0
E=Ec(n,lnL)
IP=1/(2*np.pi*R*E)
print(f"\n== ARC-like: R={R} n={n:.1e} ==")
print(f" ideal I/P = 1/(2 pi R E_c) = {IP:.3f} A/W")
# corrections: last stage v<c, pitch-angle scattering. integrate slowing from E0 to 0 with v||=v*<xi>, xi~1
def IP_eff(E0_MeV, Zeff=1.5, nE=4000):
    # dE/dt = -eE_c c * (gamma^2/(gamma^2-1)) (Connor-Hastie friction ~ 1/beta^2) ; current per electron e v/(2piR)
    Es=np.linspace(1e-3,E0_MeV,nE)
    g=1+Es/mc2_MeV; beta=np.sqrt(1-1/g**2)
    F=e*E/beta**2          # N, drag force (energy loss rate = F v)
    dEdt=F*beta*c          # J/s
    # pitch-angle: mean cos of pitch relaxes; crude factor xi_eff = 1/(1+(1+Zeff)/(2*gamma)) heuristic
    xi=1/(1+(1+Zeff)/(2*g))
    dt=(Es[1]-Es[0])*1e6*e/dEdt
    charge_time=np.sum(e*beta*c*xi/(2*np.pi*R)*dt)  # A*s per electron
    return charge_time/(E0_MeV*1e6*e)
for E0 in [1,2,5,10,20]:
    print(f" E0={E0:>4} MeV  I/P_eff={IP_eff(E0):.3f} A/W  slowing time={E0*1e6/(E*c):.3f} s")
IPe=IP_eff(5)
gam_RE=n/1e20*R*IPe
print(f" gamma_CD(ESR) = n20 R I/P = {gam_RE:.2f} e20 A/W/m^2  (LHCD ~0.3, ECCD ~0.2, NBCD ~0.3)")
Icd=(1-fBS)*Ip
P_RE=Icd/IPe; P_LH=Icd/(0.3e20/(n*R))
print(f" non-inductive current needed (1-fBS)Ip = {Icd/1e6:.2f} MA")
print(f" beam power needed = {P_RE/1e6:.1f} MW (5 MeV => {P_RE/5e6:.2f} A)   vs LHCD at gamma=0.3: {P_LH/1e6:.1f} MW")
# current amplification
tau_s=5e6/(E*c)
print(f" amplification I_p/I_beam = c tau_s/(2 pi R) = {c*tau_s/(2*np.pi*R):.2e} (ideal)")
nRE=Icd/(e*c*np.pi*a**2*kap)
print(f" n_RE ~ {nRE:.2e} m^-3, n_RE/n_e={nRE/n:.1e}")
NRE=Icd*2*np.pi*R/(e*c)
WK=NRE*2.5e6*e  # mean ~ half of 5 MeV
print(f" N_RE={NRE:.2e}, kinetic energy ~ {WK/1e6:.2f} MJ")
# synchrotron loss per electron at small pitch
sigT=6.6524587e-29; mu0=4e-7*np.pi
for th in [0.05,0.1,0.2]:
    g=1+5/mc2_MeV; b=np.sqrt(1-1/g**2)
    Ps=sigT*c*B**2/mu0*g**2*(b*np.sin(th))**2   # W
    print(f" pitch={th} rad  P_sync/electron={Ps/e/1e6:.2f} MeV/s  (drag {E*c/1e6:.1f} MeV/s)")
# orbit shift and septum timing
q=3.5; Bsep=B; p=np.sqrt((5+mc2_MeV)**2-mc2_MeV**2)*1e6*e/c
D=q*p/(e*Bsep)
print(f"\n orbit shift Delta=q p/(eB) at 5 MeV, B={Bsep}, q={q}: {D*1e3:.1f} mm")
dDdt=q*E/Bsep
print(f" d(Delta)/dt = q E_c/B = {dDdt*1e3:.1f} mm/s (energy independent)")
for h in [0.01,0.003]:
    Lhit=4*np.pi**2*R*a/h
    print(f" septum blade extent {h*1e3:.0f} mm: mean hit length {Lhit:.2e} m, hit time {Lhit/c*1e6:.0f} us")
t_hit=4*np.pi**2*R*a/0.01/c
for wsep in [0.5e-3,0.1e-3]:
    T=wsep/dDdt; duty=t_hit/T
    print(f" septum thickness {wsep*1e3} mm: repeat period {T*1e3:.1f} ms, duty {duty:.1e}, peak current for {P_RE/5e6:.2f} A avg: {P_RE/5e6/duty:.0f} A")
# transit time and energy loss per poloidal transit
tt=2*np.pi*R*q/c
print(f" poloidal transit {tt*1e6:.2f} us, energy loss/transit {E*c*tt:.1f} eV")
# synchrotron pitch damping time
for g in [5,11,21]:
    tau=3*np.pi*eps0*me**3*c**3/(e**4*B**2)/g
    print(f" sync p_perp damping time at gamma={g}: {tau*1e3:.2f} ms")
# plant-level
def plant(Pfus=525e6, Mblanket=1.1, eta_th=0.4, P_aux=38.6e6, eta_wp=0.4, P_other_frac=0.05, P_heat_in=None):
    Pth=Pfus*Mblanket*0.8+Pfus*0.2+P_aux
    Pg=eta_th*Pth
    Prec=P_aux/eta_wp+P_other_frac*Pg+25e6  # 25 MW cryo/pumps/BoP fixed
    return Pg, Prec, Pg/Prec, Pg-Prec
print("\n== plant (new 0-D; 525 MW fusion, ARC-like) ==")
Pfus=525e6
for lab,Paux,eta in [("ARC baseline LHCD+ICRF 38.6 MW, eta_wp 0.4",38.6e6,0.4),
                     (f"ESR-CD {P_RE/1e6:.1f} MW @Rhodotron 0.55 + ICRF 13.6@0.6",None,None)]:
    if Paux is None:
        Pg,Prec,Qe,Pn=plant(Pfus,P_aux=P_RE+13.6e6,eta_wp=1.0)
        Prec=Prec-(P_RE+13.6e6)+P_RE/0.55+13.6e6/0.6
        Qe=Pg/Prec; Pn=Pg-Prec
    else:
        Pg,Prec,Qe,Pn=plant(Pfus,P_aux=Paux,eta_wp=eta)
    print(f" {lab}: Pgross={Pg/1e6:.0f} MWe Precirc={Prec/1e6:.0f} MWe Q_eng={Qe:.2f} Pnet={Pn/1e6:.0f} MWe")
# low-bootstrap scenario: fBS=0.3, more current needed
for fbs in [0.3,0.0]:
    Icd2=(1-fbs)*Ip
    print(f" fBS={fbs}: ESR power {Icd2/IPe/1e6:.1f} MW, LHCD power {Icd2/(0.3e20/(n*R))/1e6:.0f} MW")
