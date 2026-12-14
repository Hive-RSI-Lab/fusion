exec(open('c1_scan.py').read().split('print("=== Calibration')[0])
for (R,B0,H,pn) in [(1.45,12.5,2.0,'flat-Te, peaked n (LiWF)'),(1.45,12.5,1.5,'flat-Te, peaked n (LiWF)'),(1.45,12.5,2.0,'peaked (H-mode-like)'),(1.45,12.5,1.0,'peaked (H-mode-like)')]:
  m=machine(R,B0); r=opt(m,H,Pmin=300,**prof[pn])
  tauE=r['W']/1e6/r['Ploss']
  N=r['navg']*m['V']
  for Rrec in [0.5,0.8]:
    for tp_over in [2,5]:
      tp=tp_over*tauE
      S=N*(1-Rrec)/tp   # core fuelling needed (D+T+e count of ions ~ N)
      P_nbi_fuel=S*100e3*e/1e6   # MW of 100 keV beams
      P_aux=max(r['Paux'],P_nbi_fuel)
      Pth=0.8*r['Pfus_MW']*1.1+0.2*r['Pfus_MW']+P_aux
      Pg=0.4*Pth; Prec=P_aux/0.35+20
      print("%-26s R=%.2f B0=%.1f H=%.1f <T>=%.1f <n>=%.2e Pfus=%.0f tauE=%.2fs W=%.0fMJ | R_rec=%.1f tau_p=%d tauE: S=%.1e/s P_NBI,fuel(100keV)=%.0f MW -> Q_p=%.1f Q_eng=%.2f Pnet=%.0f MWe"%(pn,R,B0,H,r['T'],r['navg'],r['Pfus_MW'],tauE,r['W']/1e6,Rrec,tp_over,S,P_nbi_fuel,r['Pfus_MW']/P_aux,Pg/Prec,Pg-Prec))
  print()
# pellet fuelling alternative: pellet energy cost negligible; tritium throughput
Pf=320e6; burn=Pf/(17.6e6*e)
print("T burn rate at 320 MW: %.2e /s = %.3f g/day"%(burn,burn*3.016*1.66e-24*86400))
# magnet: B on coil for B0=12.5 at R=1.45, inboard leg radius R-a-gap(blanket+shield ~0.45 m? too small)
for R,a,gap in [(1.45,0.48,0.55),(1.6,0.53,0.6),(3.3,1.13,0.9)]:
  for B0 in [9.2,12.5]:
    Rc=R-a-gap
    print("R=%.2f a=%.2f inboard gap %.2f m -> coil leg at %.2f m, B_coil=%.1f T for B0=%.1f"%(R,a,gap,Rc,B0*R/Rc,B0))
