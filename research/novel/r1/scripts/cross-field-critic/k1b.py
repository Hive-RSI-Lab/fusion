import numpy as np
L=1.13; ts=0.148
def retained(D,x0=7e-3,tau=ts,N=4000):
    k=(np.arange(N)+0.5)*np.pi/L; cn=2/(L*k)*np.sin(k*x0)
    return np.sum(cn*(1-np.exp(-D*k**2*tau))/(D*k**2))/tau
for D in (1e-4,3e-4,1e-3,3e-3,1e-2):
    print("D=%.0e m2/s retained=%.2f rms spread=%.1f mm"%(D,retained(D),1e3*np.sqrt(2*D*ts)))
