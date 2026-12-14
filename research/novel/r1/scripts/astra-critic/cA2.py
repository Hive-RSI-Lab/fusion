# Centrifugal-only optimisation over Mach at fixed (n,T,B,V), constraint M_A<=1, beta<=0.3; drive-limited ledger
import numpy as np
from cA import ledger, mi, mu0, keV
import contextlib, io
res=[]
for Bm in (3.0,4.0,5.0):
  for T in (10,15,20,30,40):
    for n in np.array([0.5,1,1.5,2,3,4])*1e20:
      beta=2*n*T*keV*2*mu0/Bm**2
      if beta>0.3: continue
      cs=np.sqrt(T*keV/mi)
      for M in np.arange(1.0,6.01,0.1):
        X=M*M/4*(1-1/8)
        for ed in (0.0,0.5):
          d=ledger(n=n,T=T,X=X,eta_dc=ed,Bmid=Bm,drive_limit=True,dr=0.3)
          if d['MA']>1.0: continue
          res.append((d['Qeng'],Bm,T,n,M,ed,d))
for ed in (0.0,0.5):
  sub=sorted([r for r in res if r[5]==ed],key=lambda r:-r[0])
  print(f"=== eta_dc={ed}: best points (V=20 m3, dr=0.3 m, M_A<=1, beta<=0.3) ===")
  for q,Bm,T,n,M,_,d in sub[:6]:
    print(f"B={Bm} T={T} n={n:.1e} M={M:.1f} MA={d['MA']:.2f} V={d['V']:.2f}MV tau_p={d['tp']:.2f}s Erot={d['Erot']:.0f}keV Pf={d['Pf']:.0f} Pin={d['Pin']:.0f} Qpl={d['Qpl']:.1f} Qeng={q:.2f} beta={d['beta']:.2f}")
