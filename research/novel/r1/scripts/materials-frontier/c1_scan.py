exec(open('c1_tok.py').read().split('prof={')[0])
prof={'peaked (H-mode-like)':dict(an=0.5,aT=1.5),'flat-Te, peaked n (LiWF)':dict(an=1.0,aT=0.1)}
def at_betaN(m,H,betaN,fGW,**kw):
    # find Tavg giving betaN
    lo,hi=1.0,60.0
    for _ in range(50):
        T=0.5*(lo+hi); r=plasma(m,T,fGW=fGW,**kw)
        if r['betaN']>betaN: hi=T
        else: lo=T
    return balance(m,T,H,fGW=fGW,**kw)
def opt(m,H,betaN=2.6,Pmin=0,**kw):
    best=None
    for f in np.arange(0.3,1.001,0.05):
        r=at_betaN(m,H,betaN,f,**kw); r['fGW']=f
        q=50 if r['Paux']<=0 else min(r['Q'],50); r['Qc']=q
        if r['Pfus_MW']<Pmin: continue
        if best is None or q>best['Qc'] or (q==best['Qc'] and r['Pfus_MW']>best['Pfus_MW']): best=r
    return best
print("=== Calibration: ARC (R=3.3, a=1.13, B0=9.2, kappa 1.84, q95 7.2) at betaN=2.6? report Pfus,Q ===")
m=machine(3.3,9.2,A=3.3/1.13,kap=1.84,q95=7.2)
for bN in [1.6,2.0,2.6]:
  for H in [1.0,1.5,1.8]:
    r=opt(m,H,betaN=bN,**prof['peaked (H-mode-like)'])
    print(" betaN=%.1f H98=%.1f fGW=%.2f <T>=%.1f keV <n>=%.2e Pfus=%.0f MW Q=%.1f"%(bN,H,r['fGW'],r['T'],r['navg'],r['Pfus_MW'],r['Qc']))
print()
print("=== min R (A=3,kap1.8,q95 4.5,betaN 2.6) for Q_p>=20 and Pfus>=300 MW ===")
res=[]
for B0 in [9.2,12.5]:
  for pn,pk in prof.items():
    for H in [1.0,1.5,2.0,3.0]:
      hit=None
      for R in np.arange(0.8,5.01,0.05):
        m=machine(R,B0); r=opt(m,H,Pmin=300,**pk)
        if r and r['Qc']>=20: hit=(R,m,r);break
      if not hit: print("B0=%.1f %-26s H=%.1f none"%(B0,pn,H));continue
      R,m,r=hit; qe,pn_=Qeng(r,m)
      print("B0=%4.1f %-26s H=%.1f R=%.2f a=%.2f V=%5.1f Ip=%4.1f fGW=%.2f <T>=%4.1f Pfus=%4.0f Q=%4.1f Pn/S=%4.1f Psep/R=%3.0f Qeng=%.1f Pnet=%3.0f"%(B0,pn,H,R,m['a'],m['V'],m['Ip'],r['fGW'],r['T'],r['Pfus_MW'],r['Qc'],0.8*r['Pfus_MW']/m['S'],r['Ploss']/R,qe,pn_))
