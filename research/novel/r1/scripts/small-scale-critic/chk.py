import math
mu0=4e-7*math.pi; e=1.602e-19; mD=2.014*1.6605e-27; mT=3.016*1.6605e-27; mi=(mD+mT)/2
def sv(T):
    BG=34.3827; mrc2=1124656
    C=[1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5]
    th=T/(1-T*(C[2]+T*(C[4]+T*C[6]))/(1+T*(C[3]+T*(C[5]))))
    xi=(BG**2/(4*th))**(1/3)
    return C[0]*th*math.sqrt(xi/(mrc2*T**3))*math.exp(-3*xi)*1e-6
def row(I,N,aref,Iref):
    kTtot=mu0*I**2/(8*math.pi)/N  # J per ion (Te+Ti)
    T=kTtot/2/e/1e3
    a=aref*(I/Iref)**-1.5
    n=N/(math.pi*a*a)
    Pf=(n/2)**2*sv(T)*17.6e6*e*math.pi*a*a
    W=7.5e-8*I**2
    vA=math.sqrt(2*kTtot/mi); vz=0.1*vA
    Q10=Pf*10e-6/W; Qft=Pf*1/(1.75e-7*I**2*vz)
    B=mu0*I/(2*math.pi*a)
    return T,a*1e3,B,Q10,Qft
# path A: N=2.83e18, a=3mm at 200kA ; path B anchored at 2MA a=120um
for I in [370e3,600e3,650e3,800e3,1000e3,1500e3]:
    A=row(I,2.83e18,3e-3,200e3); Bp=row(I,1.95e19,120e-6,2e6)
    print(int(I/1e3),"A T=%.1f Q10=%.3f Qft=%.3f | B T=%.1f a=%.2f B=%.0f Q10=%.3f Qft=%.3f"%(A[0],A[3],A[4],Bp[0],Bp[1],Bp[2],Bp[3],Bp[4]))
