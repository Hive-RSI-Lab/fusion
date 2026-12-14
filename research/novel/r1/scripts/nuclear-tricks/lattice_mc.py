# Monte Carlo: stripping-lattice muCF (high-Z lamellae between DT fuel cells). All model parameters are new estimates
# except w0, R_hom, lam0, lam_c (arXiv 2606.07077 inputs). 1-D slab geometry, periodic cells of fuel width L, wall width w.
import numpy as np, sys
from stopping import S_e, MA, MMU, range_um
rng=np.random.default_rng(1)
ne=4.25e22; nAu=5.9e22; neAu=79*nAu
w0=8.57e-3; R_hom=0.35; lam0=4.55e5; lam_c=1.1e8*1.25
q_decay=lam0/lam_c            # per-cycle decay probability (~0.0033)
E0=0.397e6                    # alpha energy at which v_alpha = v_orbit(alpha-mu 1s)
def shape(E):
    x=E/E0; return np.log1p(x)/x * x**2/(1+x**2)
# alpha energy vs path in fuel: tabulate
Eg=np.linspace(3.5e6,2e4,4000)
dEdx_f=S_e(Eg,MA,2,19.2,2.925e-13)*ne          # eV/cm
dEdx_Au=S_e(Eg,MA,2,790,2.925e-13)*neAu
# calibrate A so that P_strip over full slowing in fuel = R_hom
from numpy import trapezoid as tz
I_shape=tz(shape(Eg)/dEdx_f, -Eg)               # integral sigma/A * n dx = n * int shape dE/S
A=-np.log(1-R_hom)/(ne*I_shape)
print(f"calibrated sigma_H peak-scale A={A:.2e} cm^2; mfp at 3.5 MeV = {1/(ne*A*shape(3.5e6))*1e4:.0f} um")
def mu_range_fuel(Emu): return range_um(Emu,MMU,1,ne)
def mu_range_au(Emu): return range_um(Emu,MMU,1,neAu,I=790)
Emu_tab=np.linspace(5e3,1.0e5,60)
rf_tab=np.array([mu_range_fuel(e) for e in Emu_tab]); ra_tab=np.array([mu_range_au(e) for e in Emu_tab])
rf=lambda e: np.interp(e,Emu_tab,rf_tab); ra=lambda e: np.interp(e,Emu_tab,ra_tab)
def stuck_alpha(x,L,w,S_au,ds=2.0):
    """follow one stuck (alpha-mu)+ from x (um). return (status,newx): status 'free' or 'lost' or 'stuck'."""
    mu=rng.uniform(-1,1); amu=max(abs(mu),1e-3); E=3.5e6
    while E>2e4:
        # path to wall along direction
        dwall=((L-x)/amu if mu>0 else x/amu)
        s=0.0
        while s<dwall and E>2e4:
            step=min(ds,dwall-s)
            p=1-np.exp(-ne*A*shape(E)*step*1e-4)
            if rng.random()<p:
                # stripped in fuel: muon flies forward with E_mu, range in fuel
                Emu=0.02836*E; xn=x+mu*(s+rng.random()*step) + mu*0.6*rf(Emu)
                if 0<xn<L: return 'free',xn
                return 'lost',None
            E-= np.interp(E,Eg[::-1],dEdx_f[::-1])*step*1e-4; s+=step
        if E<=2e4: return 'stuck',None
        # reached wall; cross path w/amu (cap)
        pw=min(w/amu,20*w); sig=S_au*A*shape(E)
        lam_mfp=1/(nAu*sig)*1e4  # um
        d=rng.exponential(lam_mfp)
        if d<pw:
            Emu=0.02836*max(E-np.interp(E,Eg[::-1],dEdx_Au[::-1])*d*1e-4,2e4)
            rem=(pw-d)*1.5     # detour/multiple-scattering penalty (assumed)
            if rem<ra(Emu):
                # exits into next cell; depth in fuel
                Erem=Emu*(1-rem/ra(Emu)); depth=amu*0.6*rf(max(Erem,5e3))
                return 'free',(depth if mu>0 else L-depth)
            return 'lost',None
        E-= np.interp(E,Eg[::-1],dEdx_Au[::-1])*pw*1e-4
        x = 0.0 if mu>0 else L
    return 'stuck',None
def run(L,w,delta,S_au,nmu=4000,maxc=20000):
    # injection loss into walls: stopping-power-weighted volume fraction (Au/fuel per-length stopping ~55x, estimate)
    f_inj=55*w/(55*w+L)
    tot=0; lost_wall=0; lost_stick=0; lost_inj=0; freed=0
    sx=delta/np.sqrt(3)
    for i in range(nmu):
        if rng.random()<f_inj: lost_inj+=1; continue
        x=rng.uniform(0,L); n=0
        while True:
            x=x+rng.normal(0,sx)
            if not(0<x<L): lost_wall+=1; break
            n+=1
            if rng.random()<w0:
                st,xn=stuck_alpha(x,L,w,S_au)
                if st=='free': freed+=1; x=xn
                else: lost_stick+=1; break
            if rng.random()<q_decay: break
        tot+=n
    return tot/nmu, lost_inj/nmu, lost_wall/nmu, lost_stick/nmu, freed/nmu
if __name__=="__main__":
    nmu=int(sys.argv[1]) if len(sys.argv)>1 else 3000
    # homogeneous check (no walls)
    print("homogeneous reference N =",round(1/(q_decay+w0*(1-R_hom)),1))
    Nh=run(1e7,0.0,1.0,0.0,nmu)[0]; print(f"MC homogeneous (L=10 m): N={Nh:.1f}")
    print(" L_um  w_um  delta_um S_au |  N    inj  wall  stuck  freed/mu")
    for S_au in [79,500]:
      for delta in [0.5,2,5]:
        for L in [50,100,200,400]:
          for w in [0.1,0.3]:
            N,li,lw,ls,fr=run(L,w,delta,S_au,nmu)
            print(f"{L:5.0f} {w:5.2f} {delta:6.1f} {S_au:5d} | {N:6.1f} {li:5.3f} {lw:5.3f} {ls:5.3f} {fr:5.2f}",flush=True)
