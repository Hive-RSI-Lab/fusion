import numpy as np
def Qfuel(Eb,Rm): return (Eb/100)**0.5*np.log10(Rm)/1.27   # BEAM scaling (Forest 2024), 17.6 MeV basis
def Qeng(Q,eI,eD,eE,M=1.13,waste_heat=False,pbop=0.0):
    Pin=1.0; Pf=Q*Pin
    Pn=0.8*Pf*M; Pend=Pin+0.2*Pf
    Pel=eE*Pn+eD*Pend+(eE*(1-eD)*Pend if waste_heat else 0)
    return Pel/(Pin/eI+pbop)
cases={'proposal (eI.6 eD.6 eE.4)':(0.6,0.6,0.4),'good (eI.8 eD.8 eE.45)':(0.8,0.8,0.45),'BEAM-optimistic (eI.9 eD.85 eE.45)':(0.9,0.85,0.45)}
for name,(eI,eD,eE) in cases.items():
    # Q needed for Qeng=1
    Qs=np.linspace(0,20,200001); q=Qeng(Qs,eI,eD,eE); Qn=Qs[np.argmax(q>=1)]
    qw=Qeng(Qs,eI,eD,eE,waste_heat=True); Qnw=Qs[np.argmax(qw>=1)]
    print(f"{name}: Q_fuel needed for Q_eng=1: {Qn:.2f} (with DC waste heat to cycle: {Qnw:.2f})")
    for Eb,Rm in [(100,10),(150,20),(100,25)]:
        Q0=Qfuel(Eb,Rm)
        for f,lbl in [(1.0,'unpol'),(1.2,'P~0.6/0.7'),(1.5,'P=1')]:
            print(f"   Eb={Eb} Rm={Rm}: Q={Q0*f:.2f} [{lbl}] Q_eng={Qeng(Q0*f,eI,eD,eE):.2f}")
# injector-efficiency break-even: polarized injector eff eIp s.t. Qeng(fQ,eIp)=Qeng(Q,eI)
print("break-even polarized-injector efficiency ratio eIp/eI:")
for name,(eI,eD,eE) in cases.items():
  for f in [1.2,1.5]:
    Q0=Qfuel(100,10); target=Qeng(Q0,eI,eD,eE)
    r=np.linspace(0.3,1,70001); v=Qeng(Q0*f,eI*r,eD,eE); rb=r[np.argmax(v>=target)]
    print(f"  {name} f={f}: {rb:.3f}")
# alpha gyroradius
e=1.602e-19; ma=6.6447e-27; v=np.sqrt(2*3.5e6*e/ma)
for B in [3,5]: print(f"alpha rho at {B} T: {ma*v/(2*e*B):.3f} m")
# Redfield depolarization: 1/T1 ~ (gamma dB)^2 / dw, gamma_D=2pi*6.536e6 rad/s/T
g=2*np.pi*6.536e6; B=3.0; OmD=e*B/3.3436e-27
for dBB in [1e-5,3e-5,1e-4,1e-3]:
    dB=dBB*B; dw=0.1*OmD
    print(f"dB/B={dBB:.0e} in-band (width 0.1 Omega_cD): 1/T1={(g*dB)**2/dw:.2e} /s  vs 1/tau_p~4/s")
# LZ per pass
for B1 in [1e-4,1e-3]:
    vpar=2e6; dBds=5; Om=g*B1; alpha=g*vpar*dBds
    print(f"LZ B1={B1*1e4:.0f} G: P/pass={np.pi*Om**2/(2*alpha):.2e}; bounce rate ~{vpar/2/2:.0e}/s (L~2 m) -> {np.pi*Om**2/(2*alpha)*vpar/4:.2e}/s")
# polarized source gap
print("50 A T NBI vs best polarized H- source ~4-10 mA: gap", 50/0.01, "-", 50/0.004)
