"""Concept 1: recuperative, Bennett-clamped SFS Z-pinch. 0-D numbers."""
import numpy as np
from bh import sv
mu0=4e-7*np.pi; e=1.602e-19; keV=1e3*e
E_DT=17.59e6*e; E_a=3.52e6*e
def bennett_N(I,TkeV):            # Te=Ti=T: mu0 I^2/(8pi) = 2 N k T
    return mu0*I**2/(16*np.pi*TkeV*keV)
def brem(n,TkeV,Z=1): return 5.35e-37*n**2*Z*np.sqrt(TkeV)   # W/m^3, n=ne
print("=== C1.a Anchor: Shumlak 2 MA extrapolation (T=32 keV, a=120 um, l=0.75 m) ===")
I=2e6; T=32.; a=120e-6; l=0.75; b=0.02
N=bennett_N(I,T); n=N/(np.pi*a**2)
Pf=(n/2)**2*sv('DT',T)*E_DT*np.pi*a**2*l
Pb=brem(n,T)*np.pi*a**2*l
Lp=mu0/(2*np.pi)*np.log(b/a)*l
Emag_p=0.5*Lp*I**2; Eth=3*N*T*keV*l
cs=np.sqrt(2*T*keV/(2.5*1.6726e-27))
print(f"N={N:.3e} /m  n={n:.3e} m^-3  P_fus={Pf:.3e} W  P_alpha={0.2*Pf:.3e} W  P_brem={Pb:.3e} W")
print(f"L_pinch={Lp*1e9:.0f} nH  E_mag(pinch)={Emag_p/1e6:.2f} MJ  E_th={Eth/1e6:.3f} MJ  a/cs={a/cs*1e12:.0f} ps  cs={cs:.2e} m/s")
# alpha confinement: B*a must exceed alpha rigidity
Ba=mu0*I/(2*np.pi); rig_a=np.sqrt(2*6.64e-27*E_a)/(2*e)
print(f"B*a={Ba:.3f} T m, alpha rigidity={rig_a:.3f} T m -> I_min for alpha Larmor<a: {rig_a/2e-7/1e6:.2f} MA")
for name,m,q,E in [('p 3.02MeV',1.6726e-27,1,3.02),('T 1.01MeV',5.008e-27,1,1.01),('He3 0.82MeV',5.008e-27,2,0.82),('p 14.7MeV',1.6726e-27,1,14.7)]:
    r=np.sqrt(2*m*E*1e6*e)/(q*e); print(f"  {name}: rigidity {r:.3f} T m -> I_min {r/2e-7/1e6:.2f} MA")

print("\n=== C1.b Q_eng vs burn time and recovery (D-T, 2 MA) ===")
L_gun=0.10e-6           # new: coax gun + feed inductance assumption
Emag=0.5*(Lp+L_gun)*I**2
Ekin=Eth                 # new: gun kinetic/flow energy ~ thermal
Eres=0.10*Emag           # new: resistive/electrode loss during pulse
Edrv=Emag+Eth+Ekin+Eres
eta_ch=0.90; eta_th=0.40; M=1.15; eta_rt=0.85; aux=0.05
print(f"E_mag(total)={Emag/1e6:.2f} MJ  E_drive={Edrv/1e6:.2f} MJ")
def qeng(tau,f_rec,f_dc=0.0):
    Ef=Pf*tau; En=0.8*Ef; Ea=0.2*Ef
    Erec=f_rec*Emag*eta_rt          # magnetic energy returned to store
    Edc=f_dc*Ea*eta_rt              # alpha heat returned via clamp expansion
    heat=M*En+Ea*(1-f_dc)+(Edrv-f_rec*Emag)
    gross=eta_th*heat
    gross_e=eta_th*heat+Erec+Edc      # direct-recovered energy counted as gross electric output
    Ein=Edrv/eta_ch+aux*eta_th*heat   # recirculating: driver recharge + plant aux
    return gross_e/Ein, Ef
print("tau[us]  E_fus[MJ]  Qsci=Ef/Edrv  Qeng(no rec)  Qeng(80% mag rec)  Qeng(80% rec+50% alpha clamp)")
for tau in [0.1,0.3,1,2,3]:
    q0,Ef=qeng(tau*1e-6,0); q1,_=qeng(tau*1e-6,0.8); q2,_=qeng(tau*1e-6,0.8,0.5)
    print(f"{tau:5.1f}  {Ef/1e6:8.2f}  {Ef/Edrv:8.2f}  {q0:8.2f}  {q1:8.2f}  {q2:8.2f}")
# breakeven tau
def brentq(f,lo,hi):
    for _ in range(200):
        m=np.sqrt(lo*hi)
        if f(lo)*f(m)<=0: hi=m
        else: lo=m
    return m
for fr in (0,0.5,0.8,0.9):
    t=brentq(lambda t: qeng(t,fr)[0]-1,1e-9,1e-4); print(f"  Q_eng=1 needs tau={t*1e6:.2f} us at f_rec={fr}")

print("\n=== C1.c Bennett clamp: constant-I burn law e^{2x}=1+2 P_c0 t / W' ===")
Wp=mu0*I**2*l/(4*np.pi)
Pc0=0.2*Pf
for t in [1e-6,3e-6,10e-6]:
    x=0.5*np.log(1+2*Pc0*t/Wp)
    Ef=Pf*Wp/Pc0*x                   # integral of Pf e^{-2x} dt  = (Pf/Pc0) W' x
    print(f"t={t*1e6:4.0f} us: a/a0={np.exp(x):.2f}  E_fus={Ef/1e6:.2f} MJ (fixed-a: {Pf*t/1e6:.1f} MJ)  alpha work to circuit={Wp*x/1e6:.2f} MJ, circuit receives {2*Wp*x/1e6:.2f} MJ")
print(f"W'={Wp:.3e} J")
# adiabatic end-of-burn expansion recovery of thermal energy, 2-D cylinder gamma=5/3: T ~ a^{-4/3}
for r in (2,3,5,10): print(f"  expand a1/a0={r}: thermal fraction recovered = {1-r**(-4/3):.2f}")

print("\n=== C1.d D-D and D-He3 at the same Bennett point (thermal rates, no burn-up) ===")
for T in (32,50,70,100):
    N=bennett_N(I,T); n=N/(np.pi*a**2)
    Pdd=0.5*n**2*(sv('DDn',T)*3.27e6+sv('DDp',T)*4.03e6)*e*np.pi*a**2*l
    Pdhe=(n/2)**2*sv('DHe3',T)*18.35e6*e*np.pi*a**2*l   # n_e=n(1+...) ignored
    print(f"T={T}: D-D {Pdd:.2e} W  D-He3(50:50) {Pdhe:.2e} W  brem {brem(n,T)*np.pi*a**2*l:.2e} W (Z=1)")

print("\n=== C1.e Garage D-D micro-pinch yields scaled from FuZE (measured 1.25e5 n at ~200 kA, 20% D) ===")
Y0=1.25e5/0.2**2   # pure D2
for Ika in (50,100,150,200,300):
    print(f"I={Ika} kA: Y(I^11) = {Y0*(Ika/200)**11:.2e} n/shot")
# Energy budget of a 10 kJ bench recovery test
C=100e-6; V=14e3; Eb=0.5*C*V**2
Lb=50e-9+40e-9  # bank+feed, gun
Ipk=V*np.sqrt(C/Lb)
print(f"\nBench: C={C*1e6:.0f} uF V={V/1e3:.0f} kV E={Eb/1e3:.1f} kJ, L={Lb*1e9:.0f} nH -> Ipk(no load R)={Ipk/1e3:.0f} kA, quarter period={np.pi/2*np.sqrt(Lb*C)*1e6:.1f} us")
print(f"Gun magnetic energy at 150 kA in 40 nH: {0.5*40e-9*150e3**2:.0f} J")
