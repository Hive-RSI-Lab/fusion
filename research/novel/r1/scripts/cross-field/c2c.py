import numpy as np
from scipy.optimize import brentq
exec(open('$TMPDIR/a8917-nov-cross-field/c2b.py').read().split('print("NOTE')[0])
def solve2(fuel,Ti,h,ne,tauEi,tauEe):
    def parts(Te):
        Pf,Pb,P_ie,fi,ni=plasma(fuel,Ti,Te,ne)
        We=1.5*ne*Te*1e3*e; Wi=1.5*ni*Ti*1e3*e
        Paux=Pb+We/tauEe+Wi/tauEi-Pf
        g=P_ie+(1-fi)*Pf+(1-h)*Paux-Pb-We/tauEe
        return g,Pf,Pb,Paux
    Tes=np.linspace(3,Ti*0.999,400); gs=[parts(T)[0] for T in Tes]
    for i in range(len(Tes)-1):
        if gs[i]*gs[i+1]<0:
            Te=brentq(lambda T:parts(T)[0],Tes[i],Tes[i+1]); g,Pf,Pb,Paux=parts(Te)
            return Te,Pf/Paux if Paux>0 else np.inf
    return None
print("D-3He Ti=70, ne=1e20, electron confinement worse than ion (tauEe=tauEi/3), as in FRC-like")
for tEi in [1,3,10]:
    s=f" tauEi={tEi} s:"
    for h in [0.3,0.5,0.9,0.97]:
        r=solve2("DHe3",70,h,1e20,tEi,tEi/3)
        s+=("  h=%.2f Te=%5.1f Q=%5.2f"%(h,r[0],r[1]) if r else f"  h={h} none")
    print(s)
print("\nQ_eng sketch (new): Q_eng = eta_th*(Q+1)*eta_aux / 1 , recirc = P_aux/eta_aux only (other loads ignored)")
for Q in [3,5,10]:
    for eta_aux,lab in [(0.35,"NBI"),(0.6,"RF"),(0.85,"compressional coil drive (new est.)")]:
        print(f"  Q={Q:2d} {lab:35s} eta_aux={eta_aux}: Q_eng={0.4*(Q+1)*eta_aux:.2f}")
