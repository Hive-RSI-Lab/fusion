# Concept 2b: Q vs ion-heating share h_i (set by beta_i through Kawazura fit), self-consistent Te
import sys, numpy as np
from scipy.optimize import brentq
sys.argv=[sys.argv[0]]+sys.argv[1:]
exec(open('$TMPDIR/a8917-nov-cross-field/c2_hotion.py').read().split("for fuel,Tis in")[0])
e=1.602176634e-19
def plasma(fuel,Ti,Te,ne):
    if fuel=="pB":
        xB=0.15; npp=ne/(1+5*xB); nB=xB*npp
        ions=[(npp,1,1.007),(nB,5,11.0)]
        Pf=npp*nB*sv_pB(Ti)*8.68e6*e
        fi=ion_frac(2900,Te,4,ions)
    else:
        nD=ne/3; nHe=ne/3
        ions=[(nD,1,2.014),(nHe,2,3.016)]
        Pf=nD*nHe*sv_DHe3(Ti)*18.35e6*e + 0.5*nD**2*sv_DD(Ti)*(0.5*(4.03e6+0.0)+0.5*0.82e6*0)*e  # DD charged only: T+p branch 4.03 MeV
        fi=0.8*ion_frac(14700,Te,1,ions)+0.2*ion_frac(3600,Te,4,ions)
    Z2=sum(n*Z**2 for n,Z,A in ions); ni=sum(n for n,Z,A in ions)
    return Pf,Pbrem(ne,Z2,Te),Pie(ne,Te,Ti,ions),fi,ni
def solve(fuel,Ti,h,ne=1e20,tauE=np.inf):
    def parts(Te):
        Pf,Pb,P_ie,fi,ni=plasma(fuel,Ti,Te,ne)
        We=1.5*ne*Te*1e3*e; Wi=1.5*ni*Ti*1e3*e
        Paux=Pb+(We+Wi)/tauE-Pf
        g=P_ie+(1-fi)*Pf+(1-h)*Paux-Pb-We/tauE   # electron balance (fi = ion fraction of fusion power)
        return g,Pf,Pb,Paux,P_ie,fi
    Tes=np.linspace(3,Ti*0.999,400); gs=[parts(T)[0] for T in Tes]
    for i in range(len(Tes)-1):
        if gs[i]*gs[i+1]<0:
            Te=brentq(lambda T:parts(T)[0],Tes[i],Tes[i+1]); g,Pf,Pb,Paux,P_ie,fi=parts(Te)
            return Te,Pf,Pb,Paux,(Pf/Paux if Paux>0 else np.inf)
    return None
print("NOTE: in c2_hotion, fi was ion fraction; electron gets (1-fi). Re-derived here.")
print("\n== p-11B, zero transport (tauE=inf), brems only, ne=1e20 ==")
for rs in [1.0,0.43]:
    RSCALE=rs
    globals()['RSCALE']=rs
    print(f" reactivity scale {rs}")
    for h in [0.5,0.8,0.9,0.95,0.97,0.99,1.0]:
        row=[]
        for Ti in [200,300,400,600]:
            r=solve("pB",Ti,h)
            row.append("  Ti=%d: Te=%5.1f Q=%5.2f"%(Ti,r[0],r[4]) if r else f"  Ti={Ti}: none")
        b=beta_needed(h/(1-h),3) if h<1 else np.inf
        print(f"  h_i={h:4.2f} (beta_i~{b:6.1f})"+"".join(row))
globals()['RSCALE']=1.0
print("\n== D-3He 50:50 (ne=1e20), finite confinement, Ti=70 keV ==")
for tau in [1,3,10,30]:
    out=[]
    for h in [0.5,0.9,0.97]:
        r=solve("DHe3",70,h,tauE=tau)
        out.append("  h=%.2f: Te=%5.1f Q=%6.2f"%(h,r[0],r[4]) if r else f"  h={h}: none")
    print(f" n*tauE={1e20*tau:.0e}"+"".join(out))
