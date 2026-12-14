import numpy as np
mu0=4e-7*np.pi
print("C1: Hartmann and interaction numbers, film thickness h")
for name,sig,rho,nu,B,h,U in [("Li 400C reactor, 9.5 T",3.0e6,490,0.6e-6*1.0,9.5,2e-3,5.0),("Li 400C, cross-field comp 1 T",3.0e6,490,0.6e-6,1.0,2e-3,5.0),("Galinstan bench 1.0 T",3.46e6,6440,0.37e-6,1.0,2e-3,1.0),("Galinstan bench 0.3 T",3.46e6,6440,0.37e-6,0.3,2e-3,1.0)]:
    Ha=B*h*np.sqrt(sig/(rho*nu)); Re=U*h/nu; N=Ha**2/Re
    print(" %-32s Ha=%.0f Re=%.0f N(Stuart)=%.1f"%(name,Ha,Re,N))
print("C2 bench: beta=1 radius for laser ablation plasma")
for E in [0.01,0.05,0.2]:
  for B in [0.3,0.5,1.0]:
    R=(3*E/(4*np.pi*B**2/(2*mu0)))**(1/3)
    print(" E_plasma=%3.0f mJ, B=%.1f T -> R_b=%.1f mm"%(E*1e3,B,R*1e3))
print("C3 bench: 10 J store")
L=2e-3; I=100; Es=0.5*L*I**2; print(" L=2 mH I=100 A: %.1f J; L/R at 5 mOhm (LN2 Cu) = %.2f s"%(Es,L/5e-3))
m=0.02
for eff in [0.1,0.3]: print("  20 g ring, %d%%: v=%.1f m/s"%(eff*100,np.sqrt(2*eff*Es/m)))
