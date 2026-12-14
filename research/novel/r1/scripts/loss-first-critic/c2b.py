import numpy as np
from common import *
n=1.5e19; Ti=40.; V=45.2; W=202.7*(1-1/5.); tii=0.79; nD=nT=n/2
def bal(Te):
    tauD=tii*np.exp(W/(Ti+Te)); tauT=tauD*np.exp((1.5-1)*W/(Ti+Te))  # triton barrier 1.5x (mass)
    Gam=nD*V/tauD+nT*V/tauT
    ephi=W*Te/(Ti+Te)
    Pe_loss=Gam*(ephi+2*Te)*keV+brems(n,Te,1.0)*V
    nu=nu_eq_e(nD,1,2.014,Te,Ti,18)+nu_eq_e(nT,1,3.016,Te,Ti,18)
    Pie=1.5*n*(Ti-Te)*keV*nu*V
    Pi_loss=Gam*(W*Ti/(Ti+Te)+Ti)*keV
    return Pie,Pe_loss,Pi_loss,tauD
for Te in [12,20,25,30,35]:
    Pie,Pe,Pi,t=bal(Te); print(f"Te={Te}: Pie={Pie/1e3:.0f} kW, e-endloss+brems={Pe/1e3:.0f} kW, ion end-loss={Pi/1e3:.0f} kW, tau_parD={t:.1f}s")
f=lambda T: bal(T)[0]-bal(T)[1]
lo,hi=12.,39.9
for _ in range(60):
    mid=(lo+hi)/2
    if f(lo)*f(mid)<=0: hi=mid
    else: lo=mid
Te_sc=mid
Pie,Pe,Pi,t=bal(Te_sc)
print(f"self-consistent Te (no alpha-e heating) = {Te_sc:.1f} keV; total plasma loss = {(Pi+Pe)/1e3:.0f} kW vs alpha net 150-194 kW")
