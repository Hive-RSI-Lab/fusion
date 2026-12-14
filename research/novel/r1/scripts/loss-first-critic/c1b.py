import numpy as np
# two-stream wall model check: ratio (A+ - A-)/L_total vs single-pass absorption a
def model(sp,sm,a,P=1.0):
    F=lambda s:(P/2)/(1-(1-a)*s)
    Ap=a*sp*F(sp); Am=a*sm*F(sm); L=(1-sp)*F(sp)+(1-sm)*F(sm)
    return (Ap-Am)/L, L
for sp,sm in [(1.0,0.8),(0.95,0.85),(0.99,0.9),(1.0,0.98)]:
    print(sp,sm,"D'=",round((sp-sm)/(2-sp-sm),3),[ (round(a,2),round(model(sp,sm,a)[0],3)) for a in (1.0,0.5,0.2,0.05)])
# IPB98(y,2) tau_E for the ST points (H=1), and Fisch-Boozer CD need
def q95I(R,a,kap,B,q=4.0,delta=0.4):
    eps=a/R
    return 5*a**2*B/(R*q)*(1+kap**2*(1+2*delta**2-1.2*delta**3))/2*(1.17-0.65*eps)/(1-eps**2)**2
R,A,kap=3.0,1.6,2.5; a=R/A
for B,n19,P in [(4.30,13.,250.),(5.27,20.,420.),(3.82,20.,240.)]:
    I=q95I(R,a,kap,B)
    tau=0.0562*I**0.93*B**0.15*P**-0.69*n19**0.41*2.5**0.19*R**1.97*(a/R)**0.58*kap**0.78
    print(f"B={B} I={I:.1f} MA  tauE_IPB98(H=1)={tau:.2f}s at P_loss={P} MW")
