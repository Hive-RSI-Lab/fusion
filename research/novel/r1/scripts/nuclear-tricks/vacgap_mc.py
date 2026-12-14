# Vacuum-gap external stripper with magnetic muon return. Fuel slab thickness T (um), free surfaces (any muon/mu-t reaching
# a surface is lost), stuck ions that exit carry the muon to an external stripper; returned muon re-enters at depth d_ret
# with overall efficiency eta_ext. Rates per 2606.07077; geometry/model new.
import numpy as np, sys
import lattice_mc as m
rng=m.rng
def stuck_slab(x,T,eta_ext,d_ret,ds=2.0):
    mu=rng.uniform(-1,1); amu=max(abs(mu),1e-3); E=3.5e6
    dwall=((T-x)/amu if mu>0 else x/amu); s=0.0
    while s<dwall and E>2e4:
        step=min(ds,dwall-s)
        if rng.random()<1-np.exp(-m.ne*m.A*m.shape(E)*step*1e-4):
            Emu=0.02836*E; xn=x+mu*(s+rng.random()*step)+mu*0.6*m.rf(Emu)
            return ('free',xn) if 0<xn<T else ('lost',None)
        E-=np.interp(E,m.Eg[::-1],m.dEdx_f[::-1])*step*1e-4; s+=step
    if E<=2e4: return 'stuck',None
    if rng.random()<eta_ext:
        return 'free',(d_ret if rng.random()<0.5 else T-d_ret)
    return 'lost',None
def run(T,delta,eta_ext,d_ret,lam_c,nmu):
    q=m.lam0/lam_c; sx=delta/np.sqrt(3); tot=0; lw=0; ls=0
    for i in range(nmu):
        x=rng.uniform(0,T); n=0
        while True:
            x+=rng.normal(0,sx)
            if not(0<x<T): lw+=1; break
            n+=1
            if rng.random()<m.w0:
                st,xn=stuck_slab(x,T,eta_ext,d_ret)
                if st=='free': x=xn
                else: ls+=1; break
            if rng.random()<q: break
        tot+=n
    return tot/nmu,lw/nmu,ls/nmu
if __name__=="__main__":
    nmu=int(sys.argv[1]) if len(sys.argv)>1 else 1500
    for lam_c,lab in [(1.375e8,'ordinary'),(1e10,'resonant')]:
        Nh=1/(m.lam0/lam_c+m.w0*(1-m.R_hom))
        print(f"--- {lab} cycling, homogeneous N={Nh:.1f}")
        print("  T_um delta eta_ext |   N   wall  stuck  gain")
        for delta in ([0.5,2.0] if lab=='ordinary' else [0.1,0.5]):
          for T in [50,100,200,400]:
            for eta in [0.0,0.3,0.6,1.0]:
              N,lw,ls=run(T,delta,eta,8.0,lam_c,nmu)
              print(f"{T:6.0f} {delta:5.1f} {eta:5.1f} | {N:6.1f} {lw:5.3f} {ls:5.3f} {N/Nh:5.2f}",flush=True)
