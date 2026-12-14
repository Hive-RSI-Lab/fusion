import numpy as np, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from cA3 import L2
for Vcap,MAcap in ((3,0.8),(5,0.8),(5,1.0)):
  for Bmax in (17.,25.):
    res=[];ign=0
    for R in (4,6,8,10):
      Bm=Bmax/R
      for T in (10,15,20,30,40):
        for n in np.array([0.3,0.5,1,1.5,2,3,4])*1e20:
          for M in np.arange(1.0,6.01,0.1):
            d=L2(n,T,M,R,Bm,0.5)
            if d['MA']>MAcap or d['beta']>0.3 or d['V']>Vcap: continue
            if d['Pin']<=0: ign+=1; continue
            res.append((d['Qeng'],R,Bm,T,n,M,d))
    res.sort(key=lambda r:-r[0])
    q,R,Bm,T,n,M,d=res[0]
    print(f"Vcap={Vcap}MV MAcap={MAcap} Bmax={Bmax}: ignited-in-0D points={ign}; best driven: R={R} Bm={Bm:.2f} T={T} n={n:.1e} M={M:.1f} MA={d['MA']:.2f} V={d['V']:.2f} tau_p={d['tp']:.2f} Pf={d['Pf']:.0f} Pin={d['Pin']:.0f} Pmom={d['Pmom']:.0f} Qeng={q:.2f}")
