exec(open('c1_scan.py').read().split('print("=== Calibration')[0])
print("Self-consistent B0 = Bcoil*(R-a-D)/R, A=3, kappa 1.8, q95 4.5, betaN 2.6; target Q_p>=20 (fuel-limited NBI counted), Pfus>=300 MW")
def Qeng_fuel(r,m,Rrec=0.7,tp_over=3):
    tauE=r['W']/1e6/r['Ploss']; N=r['navg']*m['V']
    S=N*(1-Rrec)/(tp_over*tauE); Pf=S*100e3*e/1e6
    Paux=max(r['Paux'],Pf,3.0)
    Pth=0.8*r['Pfus_MW']*1.1+0.2*r['Pfus_MW']+Paux
    Pg=0.4*Pth; Prec=Paux/0.35+20
    return r['Pfus_MW']/Paux,Pg/Prec,Pg-Prec,Paux
for Bc in [23.0,26.0]:
  for D in [0.6,0.9]:
    for pn,pk in prof.items():
      for H in [1.0,1.5,2.0,3.0]:
        hit=None
        for R in np.arange(1.0,6.01,0.05):
          a=R/3; B0=Bc*(R-a-D)/R
          if B0<=2: continue
          m=machine(R,B0); r=opt(m,H,Pmin=300,**pk)
          if not r: continue
          Qp,Qe,Pn,Pa=Qeng_fuel(r,m)
          if Qp>=20: hit=(R,B0,m,r,Qp,Qe,Pn,Pa);break
        if not hit: print("Bc=%.0f D=%.1f %-26s H=%.1f none<=6m"%(Bc,D,pn,H));continue
        R,B0,m,r,Qp,Qe,Pn,Pa=hit
        print("Bcoil=%.0f D=%.1f %-26s H=%.1f -> R=%.2f B0=%.1f V=%5.1f Ip=%4.1f <T>=%4.1f Pfus=%5.0f Paux=%3.0f Qp=%4.1f Pn/S=%4.1f Psep/R=%3.0f Qeng=%.1f Pnet=%4.0f MWe"%(Bc,D,pn,H,R,B0,m['V'],m['Ip'],r['T'],r['Pfus_MW'],Pa,Qp,0.8*r['Pfus_MW']/m['S'],r['Ploss']/R,Qe,Pn))
