import numpy as np
e=1.602e-19; mp=1.6726e-27
def bh(T,BG,mrc2,C):
    C1,C2,C3,C4,C5,C6,C7=C
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
sv_dt =lambda T: bh(T,34.3827,1124656,[1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5])
sv_ddp=lambda T: bh(T,31.3970,937814,[5.65718e-12,3.41267e-3,1.99167e-3,0,1.05060e-5,0,0])   # D(d,p)T
sv_ddn=lambda T: bh(T,31.3970,937814,[5.43360e-12,5.85778e-3,7.68222e-3,0,-2.964e-6,0,0])   # D(d,n)He3
sv_dhe3=lambda T: bh(T,68.7508,1124572,[5.51036e-10,6.41918e-3,-2.02896e-3,-1.9108e-5,1.35776e-4,0,-1.24e-8])
def sig_dt(E):  # E cm keV -> m^2
    S=(6.927e4+E*(7.454e8+E*(2.050e6+E*5.2002e4)))/(1+E*(63.8+E*(-0.995+E*(6.981e-5+E*1.728e-4))))
    return S/(E*np.exp(34.3827/np.sqrt(E)))*1e-31
print("check <sv>DT(10,20 keV)=",sv_dt(10.),sv_dt(20.)," sigma_DT(64 keV)=",sig_dt(64.)/1e-28,"b")
print("check DD total(20 keV)=",sv_ddp(20.)+sv_ddn(20.))

print("\n== 1. Beam-target multiplication Q_bt = E_fus/E_beam for one D ion slowing in 85% T plasma (cold target) ==")
def Qbt(Eb,Te,ne=1e20,fT=0.85,lnL=17,Ab=2):
    tau_s=6.27e8*Ab*(Te*1e3)**1.5/(ne*1e-6*lnL)
    Ec=14.8*Ab*Te*((1-fT)/2+fT/3)**(2/3)
    E=np.geomspace(1,Eb,4000); v=np.sqrt(2*E*1e3*e/(Ab*mp))
    dEdt=(2*E/tau_s)*(1+(Ec/E)**1.5)
    N=np.trapezoid(fT*ne*sig_dt(E*3/5)*v/dEdt,E)
    return N*17.6e3/Eb, Ec
res={}
for Te in [5,10,20,30,40]:
    row=[Qbt(Eb,Te)[0] for Eb in [100,200,500,1000]]; res[Te]=row
    print(f"Te={Te:2d} keV Ec={Qbt(100,Te)[1]:4.0f} keV Q_bt(Eb=100/200/500/1000 keV)= "+" / ".join(f"{x:.2f}" for x in row))
print("note: Q_bt independent of ne (both rates scale with ne). Thermal target motion ignored (conservative at Ti<<Eb).")

print("\n== 2. Q_eng vs Q_p for a driven plant (no current drive): eta_th=0.45, blanket M=1.15, 6% gross house load ==")
def Qeng(Qp,eta,eta_th=0.45,M=1.15,house=0.06):
    Pg=eta_th*(Qp*(0.8*M+0.2)+1); return Pg/(1/eta+house*Pg)
def solve(f,lo,hi):
    for _ in range(100):
        m=0.5*(lo+hi); lo,hi=(m,hi) if f(m)<0 else (lo,m)
    return m
for eta in [0.26,0.40,0.64]:
    print(f"eta_drv={eta:.2f}: "+", ".join(f"Qp={q}:{Qeng(q,eta):.2f}" for q in [2,3,5,10,20])+f"  -> Q_eng=1 at Qp={solve(lambda q:Qeng(q,eta)-1,0.01,200):.2f}, Q_eng=3 at Qp={solve(lambda q:Qeng(q,eta)-3,0.01,2000):.1f}")

print("\n   ARC published audit: P_th 708 MW, eta 0.40 -> gross 283 MWe; LHCD+ICRF wall-plug 89 MW = %.0f%% of gross; net 190 MWe"%(89/283*100))
print("   same plant without current drive, duty 0.85 (pulsed, CS recharge), dwell losses 5%% of gross: net(avg)= %.0f MWe"%(0.85*283-(283-190-89)-0.05*283))

print("\n== 3. Tritium numbers ==")
for P in [100,500]:
    kg=P*1e6/(17.6e6*e)*3.156e7*3.016*1.6605e-27
    print(f"D-T fusion {P} MW, full year: {kg:.1f} kg T burned")
print("Pure-D plasma: equilibrium n_T/n_D if T bred by D(d,p)T and burned in situ:  n_T/n_D = (sv_ddp/2)/sv_dt")
for T in [10,20,50,100]:
    r=(sv_ddp(T)/2)/sv_dt(T)
    # power per n_D^2: D-D both branches + burn of T and He3 (catalysed, all burned): per DD reaction avg energy
    E_ddp=4.03; E_ddn=3.27
    pcat=0.5*(sv_ddp(T)*(E_ddp+17.6)+sv_ddn(T)*(E_ddn+18.35))
    pdt=0.25*sv_dt(T)*17.6
    print(f"T={T:3d} keV: n_T/n_D={r:.4f}; p_cat-DD/p_DT at equal n and T = {pcat/pdt:.3f}; ratio of required n*tau (ignition-ish, same T) ~ {pdt/pcat:.0f}x")

print("\n== 4. 0-D tokamak size scan: smallest R0 with Q_eng>1 ==")
def tok(R,B=8.,A=3.,kap=1.8,q95=3.5,fGW=0.85,H=1.0,T=12.,pulsed=False,eta_drv=0.40,fbs=0.5,gcd=0.3,duty=0.85,bNmax=3.0):
    a=R/A; eps=1/A
    Ip=5*a**2*B/(R*q95)*(1+kap**2)/2*(1.17-0.65*eps)/(1-eps**2)**2
    n=fGW*Ip/(np.pi*a**2)*1e20
    # beta limit: cap density
    beta_lim=bNmax/100*Ip/(a*B); nmax=beta_lim*B**2/(2*4e-7*np.pi)/(2*T*1e3*e)
    n=min(n,nmax)
    V=2*np.pi**2*R*a**2*kap
    Pf=1.3*(n/2)**2*sv_dt(T)*17.6e6*e*V/1e6; Pa=Pf/5
    W=3*n*T*1e3*e*V/1e6
    tau=lambda P:0.0562*H*Ip**0.93*B**0.15*(n/1e19)**0.41*P**-0.69*R**1.97*eps**0.58*kap**0.78*2.5**0.19
    Ploss=solve(lambda P:P-W/tau(P),1e-3,1e5)
    Paux=max(Ploss-Pa,1.0)
    Pth=Pf*(0.8*1.15+0.2)+Paux; Pg=0.45*Pth
    Pcd=0 if pulsed else (n/1e20)*Ip*(1-fbs)*R/gcd
    Pdrv=max(Paux,Pcd)  # same launchers do heating and CD
    d=duty if pulsed else 1.0
    Prec=Pdrv/eta_drv+0.06*Pg
    Swall=4*np.pi**2*R*a*np.sqrt((1+kap**2)/2)
    return dict(R=R,a=a,Ip=Ip,n20=n/1e20,Pf=Pf,Paux=Paux,Pcd=Pcd,Qp=Pf/Paux,tauE=W/Ploss,Pg=Pg,Qe=d*Pg/Prec,Pnet=d*Pg-Prec,Wn=0.8*Pf/Swall)
cases=[("A steady-state, fGW 0.85, H 1.0, eta_drv 0.40",dict()),
       ("B pulsed (no CD),   fGW 0.85, H 1.0",dict(pulsed=True)),
       ("C steady, fGW 1.3, H 1.5",dict(fGW=1.3,H=1.5)),
       ("D pulsed, fGW 1.3, H 1.5",dict(pulsed=True,fGW=1.3,H=1.5)),
       ("E pulsed, fGW 1.3, H 2.0 (Li wall, extrapolated)",dict(pulsed=True,fGW=1.3,H=2.0)),
       ("F pulsed, fGW 1.3, H 2.0, eta_drv 0.64 (photoneutralizer)",dict(pulsed=True,fGW=1.3,H=2.0,eta_drv=0.64))]
for B in [5.3,8.0]:
  print(f"-- B0={B} T, A=3, kappa=1.8, q95=3.5, <T>=12 keV, betaN<=3.0, Pnet>=0 --")
  for name,kw in cases:
    hit=None
    for R in np.arange(0.6,8.01,0.02):
        r=tok(R,B=B,**kw)
        if r['Qe']>=1 and r['Pnet']>0: hit=r;break
    if hit: print(f"{name:58s} R0={hit['R']:.2f} m Ip={hit['Ip']:.1f} MA n20={hit['n20']:.2f} Pf={hit['Pf']:.0f} MW Paux={hit['Paux']:.0f} Pcd={hit['Pcd']:.0f} Qp={hit['Qp']:.1f} Qe={hit['Qe']:.2f} wall={hit['Wn']:.2f} MW/m2")
    else: print(name,"none < 8 m")
  # also R needed for Pnet >= 100 MWe
  print("   R0 for time-avg net >=100 MWe:")
  for name,kw in cases:
    hit=None
    for R in np.arange(0.6,8.01,0.02):
        r=tok(R,B=B,**kw)
        if r['Pnet']>=100: hit=r;break
    if hit: print(f"   {name:58s} R0={hit['R']:.2f} m Pf={hit['Pf']:.0f} MW Qp={hit['Qp']:.1f} Qe={hit['Qe']:.2f} wall={hit['Wn']:.2f} MW/m2")
r=tok(3.3,B=9.2,A=3.3/1.13,kap=1.84,q95=7.2,fGW=0.67,H=1.8,T=14,fbs=0.63)
print("\nsanity vs ARC (R 3.3, B 9.2): model Ip=%.1f MA (q95 tuned), Pf=%.0f MW, Pcd=%.0f MW (published 525 MW, 38.6 MW)"%(r['Ip'],r['Pf'],r['Pcd']))

print("\n== 5. Centrifugal mirror (MCTrans++ reactor case, extrapolated: Pin 20 MW, Q_sci 7, alpha 25 MW) ==")
Pin=20.; Pa=25.; Pf=5*Pa  # use alpha power to set fusion power
for fch in [0,0.3,0.6]:
  for eta_s in [0.90,0.97]:
    Pdrv=max(Pin-fch*Pa,0)
    Pth=0.8*Pf*1.15+Pa*(1-fch)+Pin; Pg=0.40*Pth
    Prec=Pdrv/eta_s+0.06*Pg
    print(f"f_channel={fch:.1f} eta_supply={eta_s:.2f}: Pdrive={Pdrv:5.1f} MW gross={Pg:5.1f} MWe recirc={Prec:5.1f} Q_eng={Pg/Prec:.2f} net={Pg-Prec:5.1f} MWe")
print("Rotational KE 290 MJ (extrapolated); capacitive recovery 0.8-0.9 at shutdown -> 29-58 MJ lost per pulse")

print("\n== 6. Kill checks ==")
# compression oscillation: P_fus ~ C^(14/3) at fixed tauE scaling; time-average of sinusoidal C(t)
C0=1.0
for amp in [0.1,0.2,0.3]:
    t=np.linspace(0,2*np.pi,2001); C=1+amp*np.sin(t)
    avg=np.mean(C**(14/3)); peak=(1+amp)**(14/3)
    print(f"oscillating compression amp {amp}: <P>/P(C=1)={avg:.2f}, but static at C={1+amp:.1f} gives {peak:.2f} -> oscillation loses")
# beam into solid: D beam into TiD2 / ErT2 target, cold-target stopping ~ electronic stopping in solid
# use range energy: Q per ion = int n_t sigma dE / S(E); S for D in Ti ~ 2e-14 eV cm2/atom-ish -> use stopping 50 keV/um, n_T 4.5e22 cm^-3 (ErT2-like)
E=np.geomspace(1,1000,3000); n_t=4.5e28; S=lambda E: 50e3/1e-6*np.ones_like(E)  # keV/m ~ 50 keV/um (order of mag)
for Eb in [100,300,1000]:
    m=E<=Eb; N=np.trapezoid(n_t*sig_dt(E[m]*3/5)/S(E[m])*1e3,E[m])  # S in eV/m -> keV/m
    print(f"D at {Eb} keV into tritide solid: fusions/ion={N:.2e}, Q={N*17.6e3/Eb:.2e}")
