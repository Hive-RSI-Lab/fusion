import numpy as np, sys
sys.path.insert(0,'.')
from common import *
# --- reproduce design point R=2, A=3, kappa 1.8, B0 9.5, Ip 7.1, betaN 2.6, LiWF profiles an=1, aT=0.1
R=2.0; a=R/3; k=1.8; B0=9.5; Ip=7.1; bN=2.6; an=1.0; aT=0.1; fdil=0.85; Zeff=1.6
V=2*np.pi**2*R*a**2*k
bt=bN/100*Ip/(a*B0); p=bt*B0**2/(2*mu0)
rho=np.linspace(0,1,2001); dV=2*rho  # normalized volume element (rho^2 proxy -> use x=rho^2)
x=rho**2
def avg(f): return np.trapezoid(f*2*rho,rho)
# n_e(1+fdil... ) pressure p = n_e T (1 + n_i/n_e) ; n_i ~ fdil n_e + impurities ~0.9 n_e
ni_ne=0.9
prof_n=(1-x)**an; prof_T=(1-x)**aT
# choose <T> such that... proposer: <T>=13.3 keV. solve n0 from p
Tavg=13.3
T0=Tavg/avg(prof_T)
ne_avg = p/((1+ni_ne)*e*1e3*avg(prof_n*prof_T*T0))*avg(prof_n)
n0=ne_avg/avg(prof_n)
ne=n0*prof_n; T=T0*prof_T
nD=fdil*ne
pf=(nD/2)**2*sv_DT(np.maximum(T,0.01))*EF
Pfus=avg(pf)*V
Pbr=avg(5.35e-37*ne**2*Zeff*np.sqrt(T))*V  # W (T keV)
W=avg(1.5*e*1e3*(ne*T+ni_ne*ne*T))*V
nGW=Ip/(np.pi*a**2)*1e20
print(f"V={V:.1f} m3 beta_t={bt*100:.2f}% <p>={p/1e6:.2f} MPa <ne>={ne_avg:.2e} fGW={ne_avg/nGW:.2f}")
print(f"Pfus={Pfus/1e6:.0f} MW Palpha={Pfus/5e6:.0f} Pbrem={Pbr/1e6:.1f} MW W={W/1e6:.1f} MJ")
# IPB98(y,2)
Pa=Pfus/5; Paux=14e6
Ploss=Pa+Paux-Pbr
M=2.5
tauE_98=0.0562*Ip**0.93*B0**0.15*(ne_avg/1e19)**0.41*(Ploss/1e6)**-0.69*R**1.97*(1/3)**0.58*k**0.78*M**0.19
tauE=W/Ploss
print(f"tauE needed={tauE:.2f}s tau98={tauE_98:.2f}s -> H98 required={tauE/tauE_98:.2f}")
# --- consistent low-recycling: T_sep ~ T_core, loss convective. N, required throughput
Ni=avg(ni_ne*ne)*V*fdil/ni_ne  # fuel ions
Ne=avg(ne)*V
print(f"N_e={Ne:.2e}, N_fuel={Ni:.2e}")
for Tsep in [1,3,5,13.3]:
    gam=7.0  # sheath heat transmission per ion-electron pair (in units of T)
    G=Ploss/(gam*Tsep*1e3*e)
    for Eb in [0.1,1.0]:
        Pnbi=G*Eb*1e6*e
        print(f"  Tsep={Tsep:5.1f} keV: throughput {G:.2e}/s (tau_p={Ni/G:.2f}s); NBI fuelling at {Eb*1e3:.0f} keV = {Pnbi/1e6:7.0f} MW -> Q_p<= {Pfus/Pnbi:6.2f}")
# Self-consistency: beam energy per particle Eb vs convective loss gam*T: need gam*T > Eb
print("min Tsep for beam-fuelled steady state: Eb/7 =",100/7,"keV (100 keV beam),",1000/7,"keV (1 MeV)")
# proposer's own assumption: Rrec=0.7, tau_p=3 tauE
G_prop=Ni*(1-0.7)/(3*tauE)
print(f"proposer fuelling: {G_prop:.2e}/s -> {G_prop*1e5*e/1e6:.1f} MW at 100 keV; implied tau_p={3*tauE:.2f}s")
# energy-balance implied T_sep if all loss convective at proposer's tau_p (Rrec=0, tau_p=3 tauE):
G0=Ni/(3*tauE); print(f"if Rrec=0 tau_p=3tauE: Gamma={G0:.2e}/s, convective capacity at 7T: T_sep={Ploss/(7*G0*e)/1e3:.1f} keV")
# --- beam penetration: lambda = 5.5e17 Eb[keV]/(A n) (Wesson)
for Eb in [100,300,1000]:
    lam=5.5e17*Eb/(2.5*ne_avg)
    print(f"  NBI {Eb} keV e-fold stopping length {lam:.2f} m vs a={a:.2f} m")
# --- pellet penetration: NGS ablation (Parks-Turnbull) for D2 pellet, rate atoms/s
def ablate(rp0_mm, v, Tprof_keV, nprof):
    nD2=6.0e28  # atoms/m3 solid DT approx
    rp=rp0_mm*1e-3; r=a; dt=1e-6; depth=0
    while rp>0 and r>0:
        xr=(r/a)**2
        Te=max(Tprof_keV(xr)*1e3,10); ne_=nprof(xr)
        dNdt=1.12e16*(ne_/1e6)**0.333*Te**1.64*(rp*100)**1.33*(2.5)**-0.333
        dV=dNdt*dt/nD2
        vol=4/3*np.pi*rp**3-dV
        rp=(max(vol,0)*3/(4*np.pi))**(1/3) if vol>0 else 0
        r-=v*dt
    return (a-r)
for Tsep in [0.2,1,13.3*0.95]:
    Tp=lambda xr,Ts=Tsep: Ts+(T0-Ts)*(1-xr)  # crude
    if Tsep>10: Tp=lambda xr: T0*(1-xr)**0.1+0.3
    d=ablate(3.0,1000,Tp,lambda xr:n0*(1-xr)**an+0.3*n0)
    print(f"  3 mm pellet at 1 km/s, edge T~{Tsep} keV: penetration {d*100:.1f} cm of a={a*100:.0f} cm")
# --- TF inner leg build: R_coil=R-a-0.6
Rc=R-a-0.6; NI=2*np.pi*R*B0/mu0
print(f"R_coil front={Rc:.3f} m, TF NI={NI/1e6:.0f} MA-turns, B at coil={mu0*NI/(2*np.pi*Rc):.1f} T")
Rout=R+a+1.2+0.3
Fz=np.pi*(R*B0)**2/mu0*np.log(Rout/(Rc-0.15))
print(f"TF vertical separating force ~{Fz/1e9:.2f} GN; inner legs carry ~half -> {Fz/2/0.8e9:.2f} m2 steel at 800 MPa")
for Jwp in [100e6,150e6,200e6]:
    Awp=NI/Jwp
    print(f"  WP area at {Jwp/1e6:.0f} A/mm2: {Awp:.2f} m2; WP+structure {Awp+Fz/2/0.8e9:.2f} m2 vs disc inside Rc {np.pi*Rc**2:.2f} m2")
# CD power if fully non-inductive (no room for CS)
for fbs in [0.5,0.7]:
    gCD=0.3e20  # A/(W m^2)
    Pcd=ne_avg*R*Ip*1e6*(1-fbs)/gCD
    print(f"  f_bs={fbs}: P_CD={Pcd/1e6:.0f} MW at gamma_CD=0.3e20")
# --- neutron fluence REBCO
S=4*np.pi**2*R*a*np.sqrt((1+k**2)/2)
Pn=Pfus*0.8; wl=Pn/S
phi14=wl/(14.1e6*e)  # n/m2/s
print(f"S={S:.0f} m2, neutron wall load {wl/1e6:.2f} MW/m2, 14MeV flux {phi14*1e-4:.2e} n/cm2/s")
for tshield,lam in [(0.45,0.06),(0.45,0.08),(0.45,0.10)]:
    fast=phi14*3*1e-4*np.exp(-tshield/lam)*3.15e7
    print(f"  shield {tshield} m, e-fold {lam} m: fast fluence at coil {fast:.1e} n/cm2/FPY -> life to 3e18: {3e18/fast:.1f} FPY")
# --- Li film thermal
q=0.5e6; L=3; h=0.002; v=5; rho_li=510; cp=4200; kli=45
print(f"Li film dT_bulk={q*L/(rho_li*cp*h*v):.0f} K, dT_film={q*h/kli:.0f} K at q=0.5 MW/m2")
