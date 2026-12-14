"""Critic re-derivation of C1 (recuperative SFS Z-pinch). Independent of proposer's c1_pinch.py except Bosch-Hale coeffs."""
import numpy as np
from bh import sv
mu0=4e-7*np.pi; e=1.602e-19; keV=1e3*e; me=9.109e-31; mp=1.6726e-27; c=2.998e8
E_DT=17.59e6*e; E_a=3.52e6*e; E_n=14.07e6*e
I0=2e6; T0=32.; a=120e-6; l=0.75; b=0.02; Lg=0.10e-6
N=mu0*I0**2/(16*np.pi*T0*keV); V=np.pi*a**2*l; n=N/(np.pi*a**2)
Lp=mu0/(2*np.pi)*np.log(b/a)*l
print(f"N={N:.3e} n={n:.3e} Lp={Lp*1e9:.0f} nH V={V:.3e} m3")
# --- quick checks
Ba=mu0*I0/(2*np.pi*a); rho=n*2.5*mp; vA=Ba/np.sqrt(mu0*rho)
wce=e*Ba/me; wpe=np.sqrt(n*e**2/(8.854e-12*me))
print(f"B(a)={Ba:.0f} T vA={vA:.2e} m/s wce={wce:.2e} wpe={wpe:.2e} wpe/wce={wpe/wce:.2f}")
va=np.sqrt(2*E_a/6.64e-27); rL=6.64e-27*va/(2*e*Ba)
lnL=24-np.log(np.sqrt(n*1e-6)/(T0*1e3))
tau_s=6.27e8*4*(T0*1e3)**1.5/(4*n*1e-6*lnL)    # NRL ion-electron slowing (s)
print(f"alpha v={va:.2e} rL(edge)={rL*1e6:.0f} um lnL={lnL:.1f} tau_s(e)={tau_s*1e6:.2f} us (energy e-fold ~ tau_s/2)")
for fr in (0.3,0.5,0.7):
    print(f"  axial drift {fr} v_a -> transit to electrode l/2: {l/2/(fr*va)*1e6:.3f} us")
tau_e=3.44e5*(T0*1e3)**1.5/(n*1e-6*lnL); tau_eq=tau_e*2.5*1836/2
print(f"tau_e={tau_e*1e12:.0f} ps, Te-Ti equilibration ~{tau_eq*1e6:.2f} us")
Pend=5*n*T0*keV*0.1*vA*np.pi*a**2
print(f"axial enthalpy loss at v=0.1 vA: {Pend/1e12:.3f} TW; column refresh time {l/(0.1*vA)*1e6:.1f} us")
fuelE=N*l/2*E_DT
print(f"total fuel energy (complete burn) {fuelE/1e6:.1f} MJ")
def brem(ne,T,Zeff=1.0):
    th=T/511.
    f=(1+0.7936*th+1.874*th**2)+ (3/np.sqrt(2))*th*(1+1.1*th+th**2-1.25*th**2.5)/Zeff
    return 5.35e-37*ne**2*Zeff*np.sqrt(T)*f
def sync(ne,T,B,m=10):
    thin=6.2e-17*ne*(B**2/2)*T*V            # Trubnikov optically thin, <B^2>=Ba^2/2
    wmax=m*e*B/me; Tj=T*keV
    thick=Tj*wmax**3/(24*np.pi**2*c**2)*2*np.pi*a*l   # Rayleigh-Jeans, one polarisation, to harmonic m
    return thin, min(thin,thick)
th0,s10=sync(n,T0,Ba,10); _,s20=sync(n,T0,Ba,20)
print(f"sync at 32 keV: thin {th0/1e12:.3f} TW; RJ to m=10 {s10/1e12:.3f} TW; m=20 {s20/1e12:.3f} TW; brem {brem(n,T0)*V/1e12:.4f} TW")
Pf0=(n/2)**2*sv('DT',T0)*E_DT*V
print(f"P_fus0={Pf0/1e12:.2f} TW P_alpha0={0.2*Pf0/1e12:.3f} TW")

eta_ch=0.90; eta_th=0.40; M=1.15; eta_rt=0.85; aux=0.05
def run(tau, f_dep=1.0, smode='low', endloss=True, dt=1e-9):
    Eth=3*N*T0*keV*l; nf=n; Ef=0.; t=0.; Imax=I0; Vmax=0.; Iprev=I0
    while t<tau:
        T=Eth/(3*N*keV*l)
        I=np.sqrt(16*np.pi*N*T*keV/mu0); B=mu0*I/(2*np.pi*a)
        Pf=(nf/2)**2*sv('DT',T)*E_DT*V
        th,rj=sync(n,T,B,10)
        Ps={'none':0.,'low':rj,'high':th}[smode]
        Pl=brem(n,T)*V + Ps + (5*n*T*keV*0.1*(B/np.sqrt(mu0*rho))*np.pi*a**2 if endloss else 0)
        Eth=max(Eth+(f_dep*0.2*Pf-Pl)*dt, 3*N*1.0*keV*l)
        nf-= 2*(nf/2)**2*sv('DT',T)*dt
        Ef+=Pf*dt; t+=dt
        Vmax=max(Vmax,(Lp+Lg)*(I-Iprev)/dt); Iprev=I; Imax=max(Imax,I)
    T=Eth/(3*N*keV*l)
    return dict(Ef=Ef,T=T,Imax=Imax,Vmax=Vmax,burn=1-nf/n)
def qeng(r, f_rec):
    Ef=r['Ef']; Emag=0.5*(Lp+Lg)*r['Imax']**2
    Eth0=3*N*T0*keV*l; Edrv=1.1*Emag+2*Eth0
    heat=M*0.8*Ef+0.2*Ef+(Edrv-f_rec*Emag)
    return (eta_th*heat+f_rec*Emag*eta_rt)/(Edrv/eta_ch+aux*eta_th*heat), Edrv, Emag
print("\n--- consistent fixed-radius hold; driver builds peak field; proposer's Q_eng formula ---")
print("loss-case        tau f_dep  Efus  burn T_end I_peak Emag_pk Edrv Vpk   Q0   Q.8  Q.9")
for lab,sm,el in (('brem only',"none",False),('+end,sync low','low',True),('+end,sync high','high',True)):
  for tau in (1e-6,3e-6):
    for fd in (1.0,0.5):
        r=run(tau,fd,sm,el)
        q0,Ed,Em=qeng(r,0); q8=qeng(r,0.8)[0]; q9=qeng(r,0.9)[0]
        print(f"{lab:15s} {tau*1e6:3.0f} {fd:4.1f} {r['Ef']/1e6:6.2f} {r['burn']:4.2f} {r['T']:5.0f} {r['Imax']/1e6:5.2f} {Em/1e6:6.2f} {Ed/1e6:5.2f} {r['Vmax']/1e6:4.1f}MV {q0:4.2f} {q8:4.2f} {q9:4.2f}")
print("\n--- tau for Q_eng=1 ---")
for lab,sm,el in (('brem only',"none",False),('+end,sync low','low',True),('+end,sync high','high',True)):
  for fd in (1.0,0.5):
    out=[]
    for fr in (0,0.8,0.9):
        lo,hi=0.05e-6,10e-6
        if qeng(run(hi,fd,sm,el,dt=4e-9),fr)[0]<1: out.append('>10'); continue
        for _ in range(18):
            m=0.5*(lo+hi)
            if qeng(run(m,fd,sm,el,dt=4e-9),fr)[0]>1: hi=m
            else: lo=m
        out.append(f"{hi*1e6:.2f}")
    print(f"  {lab:15s} f_dep={fd}: tau(us) at f_rec 0/0.8/0.9 = {' / '.join(out)}")
