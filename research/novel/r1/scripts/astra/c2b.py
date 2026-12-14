import numpy as np
src=open('c2_stell.py').read().split('print("\\nBreathing')[0]
src=src.replace('for Qt in (1.0,3.0):','for Qt in (1.0,1.5):')
exec(src)
for Bv in (6.0,7.0,8.0):
    p=0.05*Bv**2/(2*mu0)
    f=f_steady(5); Pf,Ph,Q,W=ledger(f); print(f"B={Bv}: rho=5 f={f:.3f} Pf={Pf/1e6:.0f} Qeng={Q:.2f}")
p=0.05*36/(2*mu0)
for tt in (0.5,0.7,1.0,1.5):
    tau_tr=tt; f=f_steady(5,tau=tt); Pf,Ph,Q,W=ledger(f,tau=tt); print(f"B=6 tau_tr={tt}: rho=5 Qeng={Q:.2f}")
