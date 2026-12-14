# Centrifugal-only, corrected: mandatory DC drive = max(P_in, Gam*m*u^2); B_throat<=Bmax; M_A<=1; beta<=0.3
import numpy as np, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from cA import ledger, mi, mu0, keV, taup, tii
from fus import sigv,E,pbrem
def L2(n,T,M,R,Bm,ed,V=20.,eta_in=0.85,other=8e6,Psyn=2e6,Pimp=2e6,fa=0.8,eta_th=0.42,dr=0.3,dXp=0.0):
    cs=np.sqrt(T*keV/mi); u=M*cs; X=M*M/4*(1-1/R)+dXp
    tp=taup(X,R,n,T); Gam=n*V/tp
    Erot=0.5*mi*u*u; Pend=Gam*(Erot+(4*T+X*T)*keV)
    Pf=0.25*float(sigv(T,'DT'))*E['DT']*n*n*V
    Prad=pbrem(n,T)*V+Psyn+Pimp
    Pin=Pend+Prad-0.2*fa*Pf; Pmom=Gam*mi*u*u
    Pdc=max(Pin,Pmom)
    gross=eta_th*(0.8*Pf+Prad+(1-ed)*Pend+0.2*(1-fa)*Pf)+ed*Pend
    return dict(Qeng=gross/(Pdc/eta_in+other),Qpl=Pf/Pdc,tp=tp,Pf=Pf/1e6,Pdc=Pdc/1e6,Pmom=Pmom/1e6,Pin=Pin/1e6,
                MA=u/(Bm/np.sqrt(mu0*n*mi)),V=u*Bm*dr/1e6,Erot=Erot/keV,beta=4*mu0*n*T*keV/Bm**2,X=X)
if __name__=='__main__':
  for Bmax in (17.,25.):
    for ed in (0.0,0.5):
      res=[]
      for R in (4,6,8,10):
        Bm=Bmax/R
        for T in (10,15,20,30,40,60):
          for n in np.array([0.3,0.5,1,1.5,2,3,4])*1e20:
            for M in np.arange(1.0,6.01,0.1):
              d=L2(n,T,M,R,Bm,ed)
              if d['MA']>1 or d['beta']>0.3: continue
              res.append((d['Qeng'],R,Bm,T,n,M,d))
      res.sort(key=lambda r:-r[0])
      print(f"== Bmax={Bmax} T, eta_dc={ed}, V=20 m3 ==")
      for q,R,Bm,T,n,M,d in res[:4]:
        print(f"  R={R} Bmid={Bm:.2f} T={T} n={n:.1e} M={M:.1f} MA={d['MA']:.2f} V(dr=0.3m)={d['V']:.2f}MV tau_p={d['tp']:.2f}s Erot={d['Erot']:.0f}keV Pf={d['Pf']:.0f} Pdc={d['Pdc']:.0f}(mom {d['Pmom']:.0f}) Qpl={d['Qpl']:.2f} Qeng={q:.2f} beta={d['beta']:.2f}")
  print("== proposer point check with mandatory momentum drive, R=8,Bm=3,n=3e20,T=15 ==")
  for dXp in (0,2):
    for M in (1.48,3.37):
      for ed in (0,0.6):
        d=L2(3e20,15,M,8,3.0,ed,dXp=dXp if M<2 else 0, dr=0.6)
        print(f"  dXp={dXp if M<2 else 0} M={M} eta_dc={ed}: tau_p={d['tp']:.2f} Pin={d['Pin']:.0f} Pmom={d['Pmom']:.0f} Qeng={d['Qeng']:.2f} (DC-only, eta_in .85)")
