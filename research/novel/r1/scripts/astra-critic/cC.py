# Critic: Concept C sheared-flow Z-pinch. Reproduce, then set tau by physics and scan length.
import numpy as np
from fus import sigv,E,keV,pbrem
from rootf import brentq
mu0=4e-7*np.pi; amu=1.66053907e-27; mi=2.5*amu
T=15.0; n=1e25; a=np.sqrt(1e-6/(np.pi*0.5)); tb=40e-6; fa=0.5
N=n*np.pi*a*a; I=np.sqrt(8*np.pi*N*2*T*keV/mu0); Bth=mu0*I/(2*np.pi*a)
vA=Bth/np.sqrt(mu0*n*mi); cs=np.sqrt(2*T*keV/mi)
sv=float(sigv(T,'DT')); cPf=0.25*sv*E['DT']
def ledger(L,tau,eps=0.0,etaL=0.8,eta_dc=None,tb=tb,b=1e-2,feed=50e-9,eta_h=0.7):
    V=np.pi*a*a*L
    Ef=cPf*n*n*V*tb; W=3*n*T*keV*V; Ebr=pbrem(n,T)*V*tb
    Lp=mu0/(2*np.pi)*L*np.log(b/a)+feed; EL=0.5*Lp*I*I
    Eflow=0.05e6*L/0.5; Eaux=0.02e6; Eign=0.006e6*L/0.5
    Eadv=W*tb/tau
    if eta_dc is None:   # proposer: fraction eps returned to plasma
        Etr=Eadv*(1-eps); Eh=W+Etr+Ebr+Eign-0.2*fa*Ef
        gross=0.42*(Ef+Eh); rec=Eh/eta_h+Eflow+Eaux+(1-etaL)*EL
    else:                # realistic: exhaust enthalpy to a direct converter, rest thermal
        Eh=W+Eadv+Ebr+Eign-0.2*fa*Ef
        gross=0.42*(Ef+Eh-Eadv)+eta_dc*Eadv+0.42*(1-eta_dc)*Eadv
        rec=Eh/eta_h+Eflow+Eaux+(1-etaL)*EL
    return gross/rec, dict(Ef=Ef,W=W,EL=EL,Eadv=Eadv)
if __name__=='__main__':
    print(f"a={a*1e3:.3f}mm I={I/1e6:.2f}MA Bth={Bth:.0f}T vA={vA:.3e} cs={cs:.3e}")
    print("repro L=0.5 tau=40us etaL=.8:",round(ledger(0.5,40e-6)[0],2), " tau=L/cs:",round(ledger(0.5,0.5/cs)[0],2))
    v01=0.1*vA
    print(f"SFS shear-flow estimate v_z~0.1 vA={v01:.2e} m/s; tau_adv=(3/5)L/v at L=0.5: {0.6*0.5/v01*1e6:.2f} us")
    print(" L(m)  tau_cs(us) Qeng_cs  tau_sfs(us) Qeng_sfs  Qeng_sfs(dc.6)  E_L(MJ) Ef(MJ)")
    for L in (0.3,0.5,1,2,3,5,10):
        t1=L/cs; t2=0.6*L/v01
        q1=ledger(L,t1)[0]; q2,d=ledger(L,t2); q3=ledger(L,t2,eta_dc=0.6)[0]
        print(f" {L:4.1f} {t1*1e6:8.2f} {q1:8.2f} {t2*1e6:10.2f} {q2:8.2f} {q3:10.2f} {d['EL']/1e6:9.3f} {d['Ef']/1e6:7.2f}")
    for et in (0.5,0.8,0.9):
        Lneed=brentq(lambda L: ledger(L,0.6*L/v01,etaL=et)[0]-1,0.05,200)
        Lneed2=brentq(lambda L: ledger(L,L/cs,etaL=et)[0]-1,0.05,2000)
        print(f"etaL={et}: L for Qeng=1: {Lneed:.2f} m (v=0.1vA), {Lneed2:.1f} m (c_s)")
    # tau -> infinity ceiling
    for et in (0.5,0.8,0.9,1.0):
        print(f"ceiling tau->inf etaL={et}: Qeng={ledger(0.5,1.0,etaL=et)[0]:.2f}")
    # equivalent eps of a direct converter
    for L in (0.5,):
        t2=0.6*L/v01; q3=ledger(L,t2,eta_dc=0.6)[0]
        e=brentq(lambda x: ledger(L,t2,eps=x)[0]-q3,0,0.999); print(f"DC eta .6 at L=.5 equivalent eps={e:.2f}")
    # alpha Larmor radius at B_theta(a)
    va=np.sqrt(2*3.5e3*keV/(4.0026*amu)); rL=4.0026*amu*va/(2*1.602e-19*Bth); print(f"alpha rL at a = {rL*1e3:.2f} mm vs a={a*1e3:.2f} mm")
    # rep rate for 300 MWth (Ef+Eh) at L=0.5
    q,d=ledger(0.5,40e-6); per=d['Ef']*1.0
    print(f"rep rate for 300 MW fusion at L=0.5: {300e6/d['Ef']:.0f} Hz -> {300e6/d['Ef']*3.15e7:.2e} shots/yr")
    # electrode end heat: Eadv per pulse onto area A over tb ; heat-flux factor q*sqrt(t)
    q,d=ledger(0.5,0.6*0.5/v01)
    for A in (1e-2,0.1,1.0):
        hf=d['Eadv']/2/A/tb*np.sqrt(tb)/1e6
        print(f"end heat flux factor (each end, area {A} m2): {hf:.0f} MJ m^-2 s^-0.5")
