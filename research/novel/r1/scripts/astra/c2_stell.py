# Concept B: ash-breathing QI stellarator. Steady ash dilution vs rho=tau_He*/tau_E, then a breathing cycle.
import numpy as np
from fus import *
from rootf import brentq
mu0=4e-7*np.pi
T=15.0; V=80.0; sv=float(sigv(T,'DT')); EDT=E['DT']
B=6.0; beta=0.05
p=beta*B**2/(2*mu0)
print(f"B={B} T beta={beta}: p={p:.3e} Pa -> clean n_e={p/(2*T*keV):.3e}")
fa=0.95; eta_h=0.6; other=20e6; Psyn=5e6; Pimp=3e6; tau_tr=1.0
def state(fHe):
    # quasineutral: n_DT = n_e(1-2f); n_i_total = n_e(1-f); pressure fixed: p = n_e T (2-f)
    ne=p/(T*keV*(2-fHe)); nDT=ne*(1-2*fHe)
    Pf=0.25*nDT**2*sv*EDT*V
    W=1.5*p*V
    Pbr=5.35e-37*ne**2*(1+2*fHe)*np.sqrt(T)*V   # Zeff=1+2f
    return ne,nDT,Pf,W,Pbr
def ledger(fHe,tau=tau_tr):
    ne,nDT,Pf,W,Pbr=state(fHe)
    Ph=W/tau+Pbr+Psyn+Pimp-0.2*fa*Pf
    rec=max(Ph,0)/eta_h+other; gross=0.42*(Pf+max(Ph,0))
    return Pf,Ph,gross/rec,W
def f_steady(rho,tau=tau_tr):
    # f = S*tauHe/ne, S = nDT^2/4 sv ; tauHe = rho*tau_E ; tau_E = W/(losses) approx tau_tr-limited
    def g(f):
        ne,nDT,Pf,W,Pbr=state(f)
        tauE=W/(W/tau+Pbr+Psyn+Pimp)
        return f - 0.25*nDT**2*sv*rho*tauE/ne
    return brentq(g,0,0.4999)
Pf0,Ph0,Q0,W0=ledger(0); print(f"clean plasma at beta=5%,B=6T: Pf={Pf0/1e6:.0f} MW Ph={Ph0/1e6:.1f} Qeng={Q0:.2f}")
print(" rho   f_He   P_f(MW)  P_h(MW)  Q_pl   Q_eng")
for rho in (0,1,2,3,5,7,10,15,20):
    f=f_steady(rho); Pf,Ph,Q,W=ledger(f)
    print(f" {rho:4.0f} {f:6.3f} {Pf/1e6:8.0f} {Ph/1e6:8.1f} {Pf/Ph if Ph>0 else np.inf:6.1f} {Q:6.2f}")
for Qt in (1.0,3.0):
    r=brentq(lambda r: ledger(f_steady(r))[2]-Qt,0.01,30); print(f"rho_max for Qeng={Qt}: {r:.2f}")
# Astra's own point at B=5T would have beta:
print(f"Astra point n=2e20 at 5T: beta={2*2e20*T*keV*2*mu0/25:.3f}")
# ---- Breathing cycle: accumulate (rho1, tau_tr) for t1 ; exhaust (rho2, tau_tr*kE) for t2 ; extra switching power Psw
def cycle(rho1,rho2,kE,t1,t2,Psw=5e6,dt=2e-3,ncyc=40):
    f=0.0; Ef=0;Eh=0;tt=0
    for c in range(ncyc):
        for (rho,k,tp) in ((rho1,1.0,t1),(rho2,kE,t2)):
            for _ in range(int(round(tp/dt))):
                ne,nDT,Pf,W,Pbr=state(f)
                tau=tau_tr*k
                tauE=W/(W/tau+Pbr+Psyn+Pimp)
                S=0.25*nDT**2*sv
                f+= dt*(S/ne - f/(rho*tauE))
                Ph=max(W/tau+Pbr+Psyn+Pimp-0.2*fa*Pf,0)
                if c>=ncyc//2: Ef+=Pf*dt; Eh+=Ph*dt; tt+=dt
    Pf=Ef/tt; Ph=Eh/tt
    rec=Ph/eta_h+other+Psw; gross=0.42*(Pf+Ph)
    return Pf/1e6,Ph/1e6,gross/rec,f
print("\nBreathing: static rho_static vs cycle (exhaust phase rho2=1, energy conf. kE during exhaust)")
for rs in (5,10,15):
    fs=f_steady(rs); Qs=ledger(fs)[2]
    print(f" static rho={rs}: f={fs:.3f} Qeng={Qs:.2f}")
    for kE in (1.0,0.7,0.5):
        for (t1,t2) in ((4.0,1.0),(2.0,0.5),(8.0,1.0)):
            Pf,Ph,Q,f=cycle(rs,1.0,kE,t1,t2)
            print(f"   kE={kE} t1={t1} t2={t2}: <Pf>={Pf:.0f} <Ph>={Ph:.1f} Qeng={Q:.2f}")
