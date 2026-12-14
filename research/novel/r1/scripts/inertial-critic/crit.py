# Independent power balances for the inertial lens r1 critique. All SI unless noted.
import math as m
mu0=4e-7*m.pi; kB=1.602e-19; mp=1.6726e-27
QDT=17.6e6*kB/(5*mp)          # J per kg DT burned (3.38e14 J/kg)
eth,M,ech=0.45,1.1,0.9
print("DT specific yield MJ/mg", QDT*1e-6/1e6)
def cap(Y): return 0.1*Y*eth*M*0.06/3.6e6
print("\n=== Concept 1 LiquidLine ===")
I=60e6; rho,cp,eta=9500.,190.,1.3e-6
for r in (1.0,0.5,0.4,0.3,0.1):
    B=mu0*I/(2*m.pi*r); P=B**2/(2*mu0)
    print(f"r={r} m B={B:.1f} T P={P/1e6:.0f} MPa skin dT={P/(rho*cp):.0f} K  J/len={I/(2*m.pi*r):.2e} A/m")
print("diffusion depth 100 ns (mm):",1e3*m.sqrt(eta/mu0*100e-9))
Gam=0.79   # kg/m2, 100 um carbon steel (SAND2003-4551 frame)
for R in (3.0,1.0,0.5,0.4,0.3):
    print(f"RTL mass 2 pi Gam R^2 at R={R}: {2*m.pi*Gam*R**2:.2f} kg")
print("mass ratio 3 m / 0.4 m:", (3/0.4)**2)
for Y in (109e6,380e6,816e6,3e9): print(f"target cost cap at Y={Y/1e6:.0f} MJ: ${cap(Y):.2f}")
for Qf in (1.36,4.75,7.0):
    q=Qf*M*eth*ech
    print(f"Q_f={Qf}: Q_eng(1-D)={q:.2f}  with 0.6 2-D yield factor={0.6*q:.2f}  recirc={1/q:.0%}")
# aux loads per shot, per 80 MJ stored, 380 MJ yield: preheat laser 20 kJ at 5% wall plug, coils 1 MJ, pumps/cryo 3% of gross
Ygross=380e6*eth*M; aux=20e3/0.05+1e6+0.03*Ygross
print(f"aux per shot {aux/1e6:.1f} MJ; Q_eng with aux = {Ygross/(80e6/ech+aux):.2f}")
# PbLi vapour mass created by x-ray/debris deposit: 25% of 380 MJ into surface, 1.0 MJ/kg to heat+vaporize
print("vapour mass to recondense per shot (kg):", 0.25*380e6/1.0e6)
print("\n=== Concept 2 MagFuse ===")
print("drive per cm 60 MA CR20 (MJ/cm):",1e-7*I**2*m.log(20)/100/1e6)
def col(rhor,rho=100.):
    r=rhor/rho; mcm=m.pi*r**2*rho   # g/cm
    phi=rhor/(rhor+4); Y=mcm*1e-3*phi*QDT
    return r*1e4,mcm,phi,Y
Ecm=10.8e6
for rr in (0.5,0.67,1.0,1.5):
    rum,mcm,phi,Y=col(rr)
    Efuel=mcm*6.9e6  # J/cm at alpha=1, 6.9 MJ/g at 100 g/cc
    print(f"rhor={rr}: r={rum:.0f} um m={mcm*1e3:.1f} mg/cm phi={phi:.3f} Y={Y/1e6:.0f} MJ/cm Glocal={Y/Ecm:.0f} fuel/drive={Efuel/Ecm:.1%}")
Pdeg=2.17e11*100**(5/3); print("degenerate DT P at 100 g/cc (Gbar):",Pdeg/1e14)
n=1e3/(2.5*mp)*1e-6; print("spark 1 g/cc 8 keV P (Gbar):",2*n*1e6*8e3*kB/1e14)
def Tcs(T): return m.sqrt(5/3*2*T*1e3*kB/(2.5*mp))*100  # cm/s
for T in (10,20,40): print(f"c_s at {T} keV = {Tcs(T):.2e} cm/s; burn wave ~2c_s = {2*Tcs(T):.2e}")
Ycm=700e6; Esp=8e6
for ub in (1e8,3e8,5e8):
    for dw in (1e-9,2e-9):
        Lb=ub*dw
        print(f"u_b={ub:.0e} dwell={dw*1e9:.0f} ns: burned length {Lb:.2f} cm")
for L in (1,2,4,8):
    G=L*Ycm/(Esp+L*Ecm); Lb=min(L,0.6); Gd=Lb*Ycm/(Esp+L*Ecm)
    print(f"L={L} cm: G(full burn)={G:.0f}  G(dwell-limited 0.6 cm)={Gd:.1f}  Q_eng(G,liner/stored=0.1)={G*0.1*eth*M*ech:.2f} / dwell {Gd*0.1*eth*M*ech:.2f}")
print("asymptotic G at 700 MJ/cm:",Ycm/Ecm)
r=67e-4; CR=20; r0=r*CR
print("seed B0 for Br=0.5 MG cm (T):",0.5e6/(r0*CR)/1e4, " r0(mm)=",r0*10)
etaS=5.2e-5*2/(100**1.5); print("Spitzer eta 100 eV lnL=2:",etaS, "diff length 1 ns (um):",1e6*m.sqrt(etaS/mu0*1e-9))
T=30; rl=1.5e-2*T**1.25/(1+8.2e-3*T**1.25); print("alpha range at 30 keV g/cm2:",rl)
print("stored energy for 8 cm at liner/stored 0.1 (MJ):",(Esp+8*Ecm)/0.1/1e6)
print("\n=== Concept 3 UV-FI ===")
mf=0.5e-6; rho=300e3
R=(3*mf/(4*m.pi*rho))**(1/3); rR=rho*R/10; phi=rR/(rR+6); Y=mf*phi*QDT
print(f"R={R*1e6:.1f} um rhoR={rR:.2f} g/cm2 phi={phi:.3f} Y={Y/1e6:.1f} MJ  cap=${cap(Y):.3f} rep for 1 GW={1e9/Y:.0f} Hz")
Ec=mf*1e3*14.6e6; print(f"compression internal energy alpha=1: {Ec/1e3:.1f} kJ, alpha=2: {2*Ec/1e3:.1f} kJ; hydro eff vs 217 kJ: {Ec/217e3:.1%} / {2*Ec/217e3:.1%}")
def Th(I,lum): return 0.511*(m.sqrt(1+I*lum**2/1.37e18)-1)
for lam in (1.053,0.248,0.193):
    print(f"lam={lam}: T_h(1e20)={Th(1e20,lam):.2f}  T_h(3.2e20)={Th(3.2e20,lam):.2f} MeV")
rh=100/300; Eig=140*rh**1.85; tig=54*rh**0.85; rs=60*rh**0.97; Pig=2.6e15*rh
print(f"Atzeni at 300 g/cc: E_ig={Eig:.1f} kJ t={tig:.0f} ps r_spot={rs:.1f} um P={Pig:.2e} W I_dep={Pig/(m.pi*(rs*1e-4)**2):.2e} W/cm2")
def rng(E): return 0.8*0.412*E**(1.265-0.0954*m.log(E))
for E in (0.69,1.5,2.0): print(f"electron range {E} MeV ~ {rng(E):.2f} g/cm2 (DT, Katz-Penfold x0.8)")
d=100e-4; rsp=10e-4
for th in (15,22,30):
    rb=rsp+d*m.tan(m.radians(th)); f=min(1,(rs*1e-4)**2/rb**2)
    print(f"cone-free geometric fraction half-angle {th} deg standoff 100 um: {f:.3f}")
Ecomp=217e3
cases={"proposal (no Brillouin loss), 30%":(1.0,0.30),"proposal, 10%":(1.0,0.10),
       "Brillouin 20%, coupling 30%":(0.2,0.30),"Brillouin 20%, coupling 20%":(0.2,0.20),"Brillouin 20%, coupling 10%":(0.2,0.10),
       "Brillouin 20%, cone-free 0.4x0.093":(0.2,0.4*0.093),"Brillouin 20%, cone-free 0.4x0.168":(0.2,0.4*0.168),"Brillouin 40%, coupling 20%":(0.4,0.20)}
for k,(eb,ec) in cases.items():
    Ep=Eig*1e3/(eb*ec); Et=Ecomp+Ep; G=Y/Et
    print(f"{k}: ignitor pump {Ep/1e3:.0f} kJ total {Et/1e6:.2f} MJ G={G:.0f} Qeng(0.07)={G*0.07*eth*M:.2f} Qeng(0.10)={G*0.10*eth*M:.2f}")
print("ignitor laser power at 90 kJ/21 ps (PW):",90e3/21e-12/1e15, " final optic area at 1 J/cm2 (m2):",90e3/1e4, " diameter (m):",2*m.sqrt(9/m.pi))
rl=210.; rd=(3*mf/(4*m.pi*rl))**(1/3); A=4*m.pi*rd**2
Pw=5.67e-8*1773**4*A; Lv=0.25e3*mf*1e3  # 0.25 J/mg? -> J
Lv=0.25*mf*1e6
print(f"droplet r={rd*1e3:.2f} mm, black-body absorbed {Pw:.2f} W, latent {Lv:.3f} J, time to boil {Lv/Pw*1e3:.0f} ms; transit 6.5 m at 100/400 m/s: {6.5/100*1e3:.0f}/{6.5/400*1e3:.0f} ms")
