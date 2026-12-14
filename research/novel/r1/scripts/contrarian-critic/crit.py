# Critic script for contrarian.md (numpy only). All outputs are [N] unless noted.
import numpy as np
e=1.602176634e-19; mu0=4e-7*np.pi; amu=1.66054e-27
def sv_dt(T):  # Bosch-Hale thermal DT, T keV -> m^3/s
    C1,C2,C3,C4,C5,C6,C7=1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5
    BG,mrc2=34.3827,1124656.
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
def sig_dt(Ecm): # Bosch-Hale T(d,n) cross-section, Ecm keV -> m^2
    Ecm=np.asarray(Ecm,float)
    lo=(6.927e4,7.454e8,2.050e6,5.2002e4,0.,6.38e1,-9.95e-1,6.981e-5,1.728e-4)
    hi=(-1.4714e6,0.,0.,0.,0.,-8.4127e-3,4.7983e-6,-1.0748e-9,8.5184e-14)
    def S(E,p):
        A1,A2,A3,A4,A5,B1,B2,B3,B4=p
        return (A1+E*(A2+E*(A3+E*(A4+E*A5))))/(1+E*(B1+E*(B2+E*(B3+E*B4))))
    s=np.where(Ecm<=550,S(Ecm,lo),S(Ecm,hi))
    return s/(Ecm*np.exp(34.3827/np.sqrt(Ecm)))*1e-31
print("check sv_dt(10,20)=",sv_dt(10.),sv_dt(20.),"  sigma(64 keV cm) b=",sig_dt(64.)/1e-28)

# ---------- beam-target (Stix, cold target) ----------
def beam(Eb,Te,fT=0.85,fD=0.15,Zeff_extra=0.0,lnL=17.):
    """returns Q_bt and fast-ion energy content per unit injected power (s) for a D beam"""
    Ab=2.
    S=fD*1/2+fT*1/3          # sum n_j Z_j^2/(n_e A_j), H isotopes only
    Ec=14.8*Ab*Te*S**(2/3)
    E=np.linspace(1.5*Te,Eb,4000)  # stop counting at ~thermalisation
    v=np.sqrt(2*E*1e3*e/(Ab*amu))
    ne=1e20                    # result independent of ne
    taus=6.27e8*Ab*(Te*1e3)**1.5/(ne*1e-6*lnL)
    dEdt=(2*E/taus)*(1+(Ec/E)**1.5)   # keV/s
    nT=fT*ne
    rate=nT*sig_dt(0.6*E)*v            # fusions/s per beam ion (cold target, Ecm=0.6 Elab)
    N=np.trapezoid(rate/dEdt,E)
    tW=np.trapezoid(E/dEdt,E)/Eb       # W_fast = P_NB * tW
    return N*17.59e3/Eb, Ec, tW*(1e20/ne)
print("\nQ_bt cold target, 15/85 (compare proposer table):")
for Te in (5,10,12,20,30):
    print(f" Te={Te:2d}  Ec={beam(200,Te)[1]:5.0f} keV  Q_bt(100,200,500 keV)=",
          " ".join(f"{beam(Eb,Te)[0]:.2f}" for Eb in (100,200,500)))
print("\nQ_bt vs tritium fraction at Te=12, Eb=200:", [(fT,round(beam(200,12,fT,1-fT)[0],2)) for fT in (0.5,0.6,0.85)])

# ---------- proposer 0-D tokamak, reproduced, plus corrections ----------
def solve(f,lo,hi):
    for _ in range(200):
        m=np.sqrt(lo*hi)
        if f(lo)*f(m)<=0: hi=m
        else: lo=m
    return m
def tok(R,B=8.,A=3.,kap=1.8,q95=3.5,fGW=1.3,H=2.0,T=12.,eta_drv=0.64,duty=0.85,bNmax=3.0,
        fT=0.5,fast=False,brems=False,Eb=200.,Mi=2.5,Qbt_on=False,Te_bt=None,ret=False):
    a=R/A; eps=1/A
    Ip=5*a**2*B/(R*q95)*(1+kap**2)/2*(1.17-0.65*eps)/(1-eps**2)**2
    nGW=Ip/(np.pi*a**2)*1e20
    beta_lim=bNmax/100*Ip/(a*B)
    V=2*np.pi**2*R*a**2*kap
    pB=B**2/(2*mu0)
    nb=beta_lim*pB/(2*T*1e3*e)
    n=min(fGW*nGW,nb)
    Paux=30.
    Qbt,_,tW=beam(Eb,Te_bt if Te_bt else T,fT,1-fT)
    for it in range(200):
        nn=n
        if fast:   # fast-ion pressure (2/3 W_f / V) takes part of the beta budget
            ne_=n; tWn=tW*1e20/ne_
            pf=(2/3)*Paux*1e6*tWn/V
            nmaxf=max(beta_lim*pB-pf,0)/(2*T*1e3*e)
            nn=min(fGW*nGW,nmaxf)
        Pf=1.3*fT*(1-fT)*nn**2*sv_dt(T)*17.59e6*e*V/1e6
        Pa=Pf/5
        W=3*nn*T*1e3*e*V/1e6
        tau=lambda P:0.0562*H*Ip**0.93*B**0.15*(nn/1e19)**0.41*P**-0.69*R**1.97*eps**0.58*kap**0.78*Mi**0.19
        Ploss=solve(lambda P:P-W/tau(P),1e-3,1e5)
        Pbr=5.35e-37*1.5*nn**2*np.sqrt(T)*V/1e6*1.2 if brems else 0.   # Zeff 1.5, profile 1.2
        Pnew=max(Ploss+Pbr-Pa,1.0)
        if abs(Pnew-Paux)<1e-6: break
        Paux=0.5*Paux+0.5*Pnew
    Pbt=Qbt*Paux if Qbt_on else 0.
    Ptot=Pf+Pbt
    Pg=0.45*(Ptot*(0.8*1.15+0.2)+Paux)
    Prec=Paux/eta_drv+0.06*Pg
    Qe=duty*Pg/Prec
    out=dict(R=R,a=a,Ip=Ip,n20=nn/1e20,fGWact=nn/nGW,nGW20=nGW/1e20,Pf=Pf,Pbt=Pbt,Paux=Paux,Qth=Pf/Paux,
             Qtot=Ptot/Paux,Qe=Qe,Pnet=duty*Pg-Prec,V=V,W=W,Pbr=Pbr,Wfast=Paux*tW*1e20/nn if True else 0,
             Wn=0.8*Ptot/(4*np.pi**2*R*a*np.sqrt((1+kap**2)/2)))
    return out
def show(tag,r):
    print(f"{tag:58s} R0={r['R']:.2f} Ip={r['Ip']:.1f} n20={r['n20']:.2f} (fGW_act={r['fGWact']:.2f}) Pf_th={r['Pf']:.0f} Pbt={r['Pbt']:.0f} Paux={r['Paux']:.0f} Qth={r['Qth']:.2f} Qtot={r['Qtot']:.2f} Qeng={r['Qe']:.2f} Wfast={r['Wfast']:.1f}MJ Wth={r['W']:.1f}MJ")
print("\n=== C1 PBAT at R0=1.38, B0=8 ===")
show("proposer model (50/50, no fast ions, no brems, eta .64)",tok(1.38))
show("+ 15/85 fuel in thermal power, M=2.85",tok(1.38,fT=0.85,Mi=2.85))
show("+ brems (Zeff 1.5)",tok(1.38,fT=0.85,Mi=2.85,brems=True))
show("+ fast-ion beta share",tok(1.38,fT=0.85,Mi=2.85,brems=True,fast=True))
for Tb,lab in ((12,"flat Te=12"),(8,"deposition-weighted Te~8")):
    show(f"+ beam-target on, {lab}, eta .64",tok(1.38,fT=0.85,Mi=2.85,brems=True,fast=True,Qbt_on=True,Te_bt=Tb))
    show(f"+ beam-target on, {lab}, eta .49 (Siphore @200keV)",tok(1.38,fT=0.85,Mi=2.85,brems=True,fast=True,Qbt_on=True,Te_bt=Tb,eta_drv=0.49))
print("\nbest tritium fraction (all corrections, Te_bt=12, eta .64):")
for fT in (0.5,0.6,0.7,0.85):
    r=tok(1.38,fT=fT,Mi=2+fT,brems=True,fast=True,Qbt_on=True,Te_bt=12)
    print(f"  fT={fT:.2f} Qth={r['Qth']:.2f} Qtot={r['Qtot']:.2f} Qeng={r['Qe']:.2f}")
print("\nsmallest R0 with Qeng>=1 and Pnet>0, all corrections, Qbt on (Te_bt 12):")
for eta in (0.49,0.64):
    for fT in (0.5,0.85):
        hit=None
        for R in np.arange(0.8,6,0.02):
            r=tok(R,fT=fT,Mi=2+fT,brems=True,fast=True,Qbt_on=True,Te_bt=12,eta_drv=eta)
            if r['Qe']>=1 and r['Pnet']>0: hit=r;break
        print(f"  eta={eta} fT={fT}: R0={hit['R']:.2f} Pf={hit['Pf']+hit['Pbt']:.0f} Qtot={hit['Qtot']:.2f}" if hit else "none")

# ---------- beam penetration and deposition-weighted Te ----------
print("\n=== NBI penetration, R0=1.38 a=0.46 n0 ===")
R0,a=1.38,0.46; nbar=2.42e20
for sig in (1.5e-20,2.0e-20):
  for prof,(an,aT) in (("flat n, peaked T",(0.0,1.0)),("n(1-r2)^0.5,T(1-r2)",(0.5,1.0))):
    n0=nbar*(1+an); T0=12*(1+aT)
    s=np.linspace(0,np.sqrt((R0+a)**2-R0**2),4000)[::-1]   # tangential, Rtan=R0
    Rr=np.sqrt(R0**2+s**2); r=np.abs(Rr-R0)/a
    m=r<1
    nn=n0*np.clip(1-r**2,0,1)**an; TT=T0*np.clip(1-r**2,0,1)**aT
    ds=np.abs(np.gradient(s))
    tau_=np.cumsum(nn*sig*ds); dep=nn*sig*np.exp(-tau_)*ds
    shine=np.exp(-tau_[-1])
    Tdep=np.sum(dep*TT)/np.sum(dep)
    Qdep=np.sum(dep*np.array([beam(200,max(t,1.0))[0] for t in TT]))/np.sum(dep)
    # perpendicular
    rp=np.linspace(1,0,2000); dsp=a/2000
    np_=n0*(1-rp**2)**an; tp=np.cumsum(np_*sig*dsp)
    print(f" sig={sig:.1e} {prof:22s}: tangential half-chord 1.22 m, shine-through-to-axis {shine:.3f}, mean Te at deposition {Tdep:.1f} keV, deposition-weighted Q_bt {Qdep:.2f}; perpendicular to axis transmission {np.exp(-tp[-1]):.2f}")

# ---------- Siphore rescale ----------
print("\n=== Siphore wall-plug efficiency ===")
def siph(P,N,T=0.8,Prec=0.37,Ps=1.,Psub=2.,eps=0.9): return P*N*T/(P*N/eps+Prec+Ps+Psub)
print(" 1 MeV 30 A (paper's point): eta=",round(siph(30.,0.875),3))
print(" 200 keV 30 A (6 MW), N=0.99, Prec scaled ~0.03 :",round(siph(6.,0.99,Prec=0.03),3))
print(" 200 keV 150 A (30 MW, if aux loads scaled x5):",round(siph(30.,0.99,Prec=0.15,Ps=5,Psub=10),3))

# ---------- plant thresholds ----------
def Qp_needed(Qe,eta,duty=0.85,eth=0.45,M=1.15):
    # Qe = duty*Pg/(1/eta+0.06Pg), Pg per unit Pin = eth*(Q(0.8M+0.2)+1)
    g=lambda Q:eth*(Q*(0.8*M+0.2)+1)
    return solve(lambda Q:duty*g(Q)/(1/eta+0.06*g(Q))-Qe,1e-3,1e4)
print("\nQ_total needed for Qeng=1 (duty .85):",{eta:round(Qp_needed(1,eta),2) for eta in (0.26,0.40,0.49,0.64)})
print("Q_total needed for Qeng=1 (duty 1):",{eta:round(Qp_needed(1,eta,1.0),2) for eta in (0.26,0.40,0.49,0.64)})

# ---------- radial build ----------
print("\n=== radial build: B_peak on TF inner leg = B0 R0/(R0-a-D) ===")
for tag,R0,a,B0,Pf in (("C1 case F",1.38,0.46,8,97),("C3 case E",1.56,0.52,8,141),("C3 100 MWe",1.94,0.647,8,270),("ARC",3.3,1.13,9.2,525)):
    row=[]
    for D in (0.5,0.6,0.85):
        ro=R0-a-D
        row.append(f"D={D}: r_TF={ro:.2f} m, Bpk={B0*R0/ro:.0f} T" if ro>0.05 else f"D={D}: no room")
    NI=2*np.pi*R0*B0/mu0
    print(f" {tag:11s} NI={NI/1e6:.0f} MA-t ; "+" | ".join(row))
# HTS neutron lifetime scaling from ARC: 0.85 m -> attenuation 9e-5 -> >=9 FPY at ARC wall load
lam=0.85/np.log(1/9e-5)
Wn_arc=0.8*525/(4*np.pi**2*3.3*1.13*np.sqrt((1+1.84**2)/2))
print(f" ARC: e-fold length {lam*100:.1f} cm, wall load {Wn_arc:.2f} MW/m2")
for tag,Wn in (("C1 F",2.1),("C3 E",2.4),("C3 100MWe",3.0)):
    for D in (0.5,0.6):
        print(f"  {tag} with shield {D} m: TF life ~ {9*Wn_arc/Wn*np.exp(-(0.85-D)/lam):.2f} FPY (ARC-scaled)")
# TF leg cross-section at fixed B_peak 23 T: ro set by NI/(2 pi ro)=Bpk/mu0
print(" TF inner leg needed (J_wp 150 MA/m2 winding, 50% steel):")
for tag,R0,a,B0 in (("C1 F",1.38,0.46,8),("C3 E",1.56,0.52,8)):
    NI=2*np.pi*R0*B0/mu0; Aleg=NI/150e6/0.5
    for D in (0.5,0.85):
        ro=R0-a-D
        ri2=ro**2-Aleg/np.pi
        print(f"  {tag} D={D}: r_o={ro:.2f}, leg area {Aleg:.2f} m2 -> r_i={'none' if ri2<=0 else round(np.sqrt(ri2),2)}")
# smallest R0 at A=3 with Bpk=23 T, build D
print(" smallest R0 with Qeng>=1 if B0 = 23 T*(R0-a-D)/R0 (proposer physics + H2, fGW1.3, eta .64, 50/50):")
for D in (0.5,0.85):
    for H in (1.0,1.5,2.0):
        hit=None
        for R in np.arange(1.0,8,0.02):
            B=23*(R-R/3-D)/R
            if B<=1: continue
            r=tok(R,B=B,H=H)
            if r['Qe']>=1 and r['Pnet']>0: hit=(R,B,r);break
        print(f"  D={D} H={H}: "+(f"R0={hit[0]:.2f} B0={hit[1]:.1f} T Pf={hit[2]['Pf']:.0f}" if hit else "none<8 m"))

# ---------- CS flux ----------
print("\n=== inductive flux ===")
def flux(R0,a,kap,Ip,Te,Zeff=1.5,li=0.8,CE=0.4,fbs=0.0,hours=1.0):
    Lp=mu0*R0*(np.log(8*R0/(a*np.sqrt(kap)))+li/2-2)
    ramp=Lp*Ip*1e6+CE*mu0*R0*Ip*1e6
    eta_sp=1.65e-9*17*Zeff*0.6/Te**1.5*2.0   # neoclassical x2
    Rp=eta_sp*2*np.pi*R0/(np.pi*a**2*kap)
    V=Rp*Ip*1e6*(1-fbs)
    return ramp,V,V*3600*hours
for tag,R0,a,Ip in (("C1 F",1.38,0.46,4.5),("C3 E",1.56,0.52,5.1),("C3 100MWe",1.94,0.647,6.4)):
    for fbs in (0,0.5):
        ramp,V,ft=flux(R0,a,1.8,Ip,12,fbs=fbs)
        print(f" {tag:9s} fbs={fbs}: ramp {ramp:.1f} Wb, Vloop {V*1e3:.0f} mV, flat-top {ft:.0f} Wb/hour")
for rcs in (0.15,0.25,0.35):
    print(f"  CS r={rcs}: double swing at 20 T ~ {2*np.pi*rcs**2*20*0.67:.1f} Wb (0.67 thick-solenoid factor)")

# ---------- tritium ----------
print("\n=== tritium throughput C1 ===")
r=tok(1.38,fT=0.85,Mi=2.85,brems=True,fast=True,Qbt_on=True,Te_bt=12)
burn=(r['Pf']+r['Pbt'])*1e6/(17.59e6*e)
NT=0.85*r['n20']*1e20*r['V']
for taup in (0.4,1.0,2.0):
    fuel=NT/taup
    print(f" tau_p={taup}: T inventory in plasma {NT*3*amu*1e3:.2f} g, T throughput {fuel*3*amu*1e6:.0f} mg/s = {fuel*3*amu*86400:.2f} kg/day, burn {burn:.2e}/s, burn fraction {burn/fuel*100:.2f}%")
print(f" beam D input {r['Paux']*1e6/(200e3*e):.2e}/s vs plasma D content {0.15*r['n20']*1e20*r['V']:.2e}")

# ---------- C2 centrifugal mirror ----------
print("\n=== C2: MCTrans++ reactor energy books (inputs [E] from Table 5) ===")
Pin=20; Pa=25
mom={'par_i':8.6,'CX':2.1}; visc=9.0
heat={'brem':2.2,'cyc':2.6,'perp_i':2.3,'par_i':7.5,'par_e':19,'CX':0.081}
Pout=sum(mom.values())+sum(heat.values())
print(f" momentum loss incl. viscous: {sum(mom.values())+visc:.1f} MW vs Pin {Pin}")
print(f" heat sources alpha+visc {Pa+visc:.1f} vs heat losses {sum(heat.values()):.1f}")
print(f" energy leaving plasma {Pout:.1f} MW = Pin + Palpha -> {Pout-Pa:.1f} MW supply (indep. of channel fraction f)")
print(" proposer: Pdrv = Pin - f*Palpha, double counts Palpha already in the Pin solution")
# neutron-rate cross-check
Pf_n=2.4e19*17.59e6*e/1e6
print(f" neutron rate 2.4e19/s -> Pf {Pf_n:.0f} MW, Palpha {Pf_n/5:.1f} MW (vs table 25 MW -> Pf 125, Qsci 7 -> Pf 140)")
def qe_mirror(Pf,Pin=20,eth=0.40,eta=0.9,M=1.15,house=0.06):
    Pg=eth*(Pf*(0.8*M+0.2)+Pin); Pr=Pin/eta+house*Pg; return Pg/Pr, Pg-Pr
for Pf in (Pf_n,125,140):
    q,net=qe_mirror(Pf); print(f"  Pf={Pf:.0f}: Qeng={q:.2f} net={net:.0f} MWe")
# best honest channeling gain: cooling electrons 56->45 keV
for x_par in (-0.5,0.0,1.0):
    dcyc=2.6*(1-(45/56)**2.5); dbr=2.2*(1-(45/56)**0.5); dpe=19*(1-(45/56)**x_par)
    print(f"  Te 56->45 keV, par_e ~ Te^{x_par}: loss change {-(dcyc+dbr+dpe):+.1f} MW -> effective f = {(dcyc+dbr+dpe)/Pa:+.2f}")
# stored energy and RC
C=23e-6; Rr=1.3e6; V=5e6
print(f" rotational energy 0.5CV^2 = {0.5*C*V**2/1e6:.0f} MJ ; plasma RC = {Rr*C:.0f} s ; spin-up W/Pin = {290/20:.1f} s ; current {Pin*1e6/V:.1f} A")
for pulse_h in (0.1,1,8):
    print(f"  pulse {pulse_h} h: unrecovered 290 MJ/pulse = {290/(pulse_h*3600):.3f} MW average (vs gross ~64 MWe)")
# garage bench rotation energy
for gas,A in (("H",1),("Ar",40)):
    for u in (1e4,5e4):
        Wk=0.5*1e18*A*amu*u**2*1e-3
        print(f" bench {gas} n=1e18 u={u:.0e} m/s V=1 L: kinetic {Wk*1e3:.2f} mJ")
