import numpy as np, importlib.util, io, contextlib
spec=importlib.util.spec_from_file_location("c","crit.py"); c=importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()): spec.loader.exec_module(c)
mu0=c.mu0
def fits(R,B,D,Bpk):
    a=R/3; ro=R-a-D; NI=2*np.pi*R*B/mu0; Aleg=NI/150e6/0.5
    ri2=ro**2-Aleg/np.pi
    if ri2<=0: return None
    ri=np.sqrt(ri2); rcs=max(ri-0.05,0)
    Bcs=min(Bpk,20.)
    return 2*np.pi*rcs**2*Bcs*0.67
print("REQUIRE flat-top>=30 min. build-constrained scan: B0 = Bpk*(R0-a-D)/R0, TF leg 150 MA/m2 + 50% steel, CS in the bore, pulse length from CS flux")
for target in ("Qe1","100MWe"):
  for D in (0.6,0.85):
    for H in (1.0,1.5,2.0):
      for fT,lab in ((0.5,"50/50"),):
        hit=None
        for R in np.arange(1.0,8,0.02):
            B=23*(R-R/3-D)/R
            if B<=1: continue
            r=c.tok(R,B=B,H=H,fT=fT,brems=True,fast=True,Qbt_on=True,Te_bt=11,eta_drv=0.64)
            ok=(r['Qe']>=1 and r['Pnet']>0) if target=="Qe1" else r['Pnet']>=100
            if not ok: continue
            psi=fits(R,B,D,23)
            if psi is None: continue
            ramp,V,_=c.flux(R,R/3,1.8,r['Ip'],12,fbs=0.5)
            tflat=(psi-0.5*ramp)/V/60 if psi>0.5*ramp else -1
            if tflat<30: continue
            hit=(R,B,r,psi,ramp,tflat);break
        if hit:
            R,B,r,psi,ramp,tf=hit
            print(f" {target:6s} D={D} H={H}: R0={R:.2f} B0={B:.1f} Pf={r['Pf']+r['Pbt']:.0f} Qtot={r['Qtot']:.1f} Qeng={r['Qe']:.2f} Pnet={r['Pnet']:.0f} CS {psi:.0f} Wb vs ramp {ramp:.0f} (PF gives half) -> flat-top {tf:.0f} min (fbs .5)")
        else: print(f" {target} D={D} H={H}: none <8 m")
