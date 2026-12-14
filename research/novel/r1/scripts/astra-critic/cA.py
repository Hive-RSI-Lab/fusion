# Critic: Concept A centrifugal mirror. Reproduce, then (1) drive-power limit of DC rotation drive,
# (2) Rubin-Fisch resonance geometry at reactor scale, (3) re-optimised centrifugal-only point.
import numpy as np
from fus import *
from rootf import brentq
amu=1.66053907e-27; mu0=4e-7*np.pi; mi=2.5*amu; qe=1.602176634e-19
def tii(n,T,lnL=17.0): return 2.09e7*(T*1e3)**1.5*np.sqrt(2.5)/(n*1e-6*lnL)
def taup(X,R,n,T): return np.sqrt(np.pi)/2*tii(n,T)*np.log(R)*X*np.exp(X)
def ledger(n=3e20,T=15.,V=20.,R=8,dXp=0.,eta_dc=0.,tgt=None,X=None,eta_in=0.85,eta_aux=0.4,other=8e6,
           Psyn=2e6,Pimp=2e6,fa=0.8,eta_th=0.42,Bmid=3.0,dr=0.6,drive_limit=False,visc=0.0):
    cs=np.sqrt(T*keV/mi)
    if X is None: X=brentq(lambda x: taup(x,R,n,T)-tgt,0.01,40)
    tp=taup(X,R,n,T)
    Xcf=max(X-dXp,0); M=np.sqrt(4*Xcf/(1-1/R)); u=M*cs
    Erot=0.5*mi*u*u
    Gam=n*V/tp
    Epair=Erot+(4*T+X*T)*keV
    Pend=Gam*Epair
    Pf=0.25*float(sigv(T,'DT'))*E['DT']*n*n*V
    Prad=pbrem(n,T)*V+Psyn+Pimp
    Pin=Pend+Prad-0.2*fa*Pf
    # DC drive can deposit at most torque*omega = Gam*m u^2 (+ viscous dissipation, fraction 'visc' of Pin extra)
    Pdc_max=Gam*mi*u*u*(1+visc)
    if drive_limit:
        Pdc=min(max(Pin,0),Pdc_max); Paux=max(Pin,0)-Pdc
        rec=Pdc/eta_in+Paux/eta_aux+other
    else:
        Pdc=Pin; Paux=0; rec=max(Pin,0)/eta_in+other
    gross=eta_th*(0.8*Pf+Prad+(1-eta_dc)*Pend+0.2*(1-fa)*Pf)+eta_dc*Pend
    vA=Bmid/np.sqrt(mu0*n*mi)
    return dict(X=X,M=M,u=u,MA=u/vA,V=u*Bmid*dr/1e6,Erot=Erot/keV,Pend=Pend/1e6,Pf=Pf/1e6,Pin=Pin/1e6,
                Pdcmax=Pdc_max/1e6,Paux=Paux/1e6,Qpl=Pf/max(Pin,1e-9),Qeng=gross/rec,beta=2*n*T*keV*2*mu0/Bmid**2,tp=tp)
print("tau_ii(3e20,15keV) = %.2f ms"%(tii(3e20,15)*1e3))
print("--- reproduce proposer (R=8, tau_p=0.65 s) ---")
for dXp in (0,2):
  for ed in (0,0.5,0.7):
    d=ledger(dXp=dXp,eta_dc=ed,tgt=0.65)
    print(f"dXp={dXp} eta_dc={ed}: M={d['M']:.2f} MA={d['MA']:.2f} V={d['V']:.2f}MV Erot={d['Erot']:.0f}keV Pend={d['Pend']:.0f} Pin={d['Pin']:.0f} Qpl={d['Qpl']:.2f} Qeng={d['Qeng']:.2f}")
print("--- (1) DC drive limited to Gam*m*u^2; rest by aux heating at 0.4 wall-plug ---")
for dXp in (0,1,2):
  for ed in (0,0.6):
    d=ledger(dXp=dXp,eta_dc=ed,tgt=0.65,drive_limit=True)
    print(f"dXp={dXp} eta_dc={ed}: Pin={d['Pin']:.0f} MW, DC max={d['Pdcmax']:.0f} MW, aux={d['Paux']:.0f} MW -> Qeng={d['Qeng']:.2f}")
# (2) Rubin-Fisch resonance geometry: need k*u ~ Omega_ci in the frame of the flow
print("--- (2) resonance wavenumber and thermal Doppler smearing ---")
for lab,B,u,T,r in (("reactor midplane 3T, dXp=2 point",3.0,ledger(dXp=2,tgt=0.65)['u'],15,0.6),
                   ("reactor throat 24T",24.0,ledger(dXp=2,tgt=0.65)['u'],15,0.6/np.sqrt(8)),
                   ("bench 0.5T midplane",0.5,4e5,0.3,0.05)):
    Om=qe*B/mi if 'bench' not in lab else qe*B/(2*amu)
    m_i = mi if 'bench' not in lab else 2*amu
    k=Om/u; vti=np.sqrt(T*keV/m_i)
    print(f"{lab}: Omega={Om:.2e}/s u={u:.2e} k_res={k:.1f}/m lambda={2*np.pi/k*100:.1f} cm  m_az=k r={k*r:.0f}; Doppler width k*v_ti/Omega={k*vti/Om:.2f}; decay over 1 m blanket gap e^-k={np.exp(-k):.1e}, over 0.3 m {np.exp(-0.3*k):.1e}")
# perturbation flow needed: Phi ~ (1/2) m v1^2 /(2|alpha+1|) (cold-fluid near-resonance, Rubin-Fisch X-wave), set Phi=2T, detuning >= Doppler width
d=ledger(dXp=2,tgt=0.65); u=d['u']; vti=np.sqrt(15*keV/mi)
for det in (0.67,0.3,0.1):
    v1=np.sqrt(4*det*2*15*keV/mi*1.0/1.0)  # m v1^2/(4|a||a+1|)=2T, |a|~1
    print(f"detuning {det}: v1 needed = {v1:.2e} m/s = {v1/u:.2f} of u  (dE/E0 ~ {v1/u:.2f})")
print("--- (3) centrifugal-only re-optimisation: V<=5 MV, beta<=0.3 at Bmid, R=8, eta_dc=0.5, drive-limited ---")
best=[]
for Bm in (3.0,4.0):
  for T in (15,20,30,40,50):
    for n in np.array([0.5,1,1.5,2,3])*1e20:
      if 2*n*T*keV*2*mu0/Bm**2>0.3: continue
      # max Mach from voltage limit 5 MV with dr=0.6
      for Vlim in (3.0,5.0):
        u=Vlim*1e6/(Bm*0.6); cs=np.sqrt(T*keV/mi); M=u/cs; X=M*M/4*(1-1/8)
        d=ledger(n=n,T=T,X=X,eta_dc=0.5,Bmid=Bm,drive_limit=True)
        best.append((d['Qeng'],Bm,T,n,Vlim,d))
best.sort(key=lambda x:-x[0])
for q,Bm,T,n,Vl,d in best[:8]:
    print(f"B={Bm} T={T} n={n:.1e} Vmax={Vl}MV: M={d['M']:.2f} MA={d['MA']:.2f} X={d['X']:.2f} tau_p={d['tp']:.2f}s Pf={d['Pf']:.0f} Pin={d['Pin']:.0f} Qpl={d['Qpl']:.1f} Qeng={q:.2f} beta={d['beta']:.2f}")
for Vl in (3.0,):
  sub=[b for b in best if b[4]==Vl][:3]
  for q,Bm,T,n,Vl,d in sub: print(f"[3 MV cap] B={Bm} T={T} n={n:.1e}: Qeng={q:.2f} Qpl={d['Qpl']:.1f} MA={d['MA']:.2f}")
