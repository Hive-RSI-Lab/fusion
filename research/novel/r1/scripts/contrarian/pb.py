import numpy as np

def quad(f,a,b,limit=0):
    x=np.geomspace(a,b,4000); y=np.array([f(t) for t in x]); return np.trapezoid(y,x) if hasattr(np,'trapezoid') else np.trapz(y,x), 0
def brentq(f,a,b):
    fa=f(a)
    for _ in range(200):
        m=np.sqrt(a*b) if a>0 else (a+b)/2; fm=f(m)
        if (fm>0)==(fa>0): a,fa=m,fm
        else: b=m
    return m
# ---------- Bosch-Hale D-T cross section (NF 32 (1992) 611), E in keV (CM) -> sigma in mb
def sig_dt(E):
    BG=34.3827; A=[6.927e4,7.454e8,2.050e6,5.2002e4,0]; B=[6.38e1,-9.95e-1,6.981e-5,1.728e-4]
    S=(A[0]+E*(A[1]+E*(A[2]+E*(A[3]+E*A[4]))))/(1+E*(B[0]+E*(B[1]+E*(B[2]+E*B[3]))))
    return S/(E*np.exp(BG/np.sqrt(E)))  # mb
def sv_dt(T):  # Bosch-Hale reactivity m^3/s, T keV
    BG=34.3827; mrc2=1124656; C=[1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5]
    th=T/(1-T*(C[2]+T*(C[4]+T*C[6]))/(1+T*(C[3]+T*(C[5]))))
    xi=(BG**2/(4*th))**(1/3)
    return C[0]*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
mp=1.6726e-27; e=1.602e-19; me=9.109e-31
# ---------- 1. beam-target yield per injected D beam ion into T target (cold-target approx), Stix slowing down
def beam_target_Q(Eb, Te, ne=1e20, Ab=2, At=3, fT=0.85, lnL=17):
    # slowing down: dE/dt = -(2E/tau_s)(1 + (Ec/E)^1.5)
    tau_s = 6.27e14*Ab*(Te*1e3)**1.5/(ne*1e-6*lnL)   # s (Spitzer, Te in eV, ne cm^-3)
    # critical energy for mixed D/T target (Zeff=1)
    sumZA = (1-fT)/2 + fT/3
    Ec = 14.8*Ab*Te*sumZA**(2/3)
    nT = fT*ne
    def integrand(E):
        Ecm = E*At/(Ab+At)
        v = np.sqrt(2*E*1e3*e/(Ab*mp))
        sig = sig_dt(Ecm)*1e-31
        dEdt = (2*E/tau_s)*(1+(Ec/E)**1.5)
        return nT*sig*v/dEdt
    N,_ = quad(integrand, 1.0, Eb, limit=200)
    return N*17.6e3/Eb, Ec, tau_s
print("== 1. Beam-target energy multiplication (D beam into 85% T plasma, cold-target approx) ==")
for Te in [5,10,20,30,40]:
    row=[]
    for Eb in [100,200,500,1000]:
        q,Ec,ts=beam_target_Q(Eb,Te); row.append(q)
    print(f"Te={Te:3d} keV  Ec={Ec:6.0f} keV  Q_bt(Eb=100,200,500,1000 keV)= " + ", ".join(f"{x:5.2f}" for x in row))
# ---------- 2. Q_eng for driven vs steady-state
def Qeng(Qp, eta_drv, eta_th=0.45, M=1.15, f_other=0.06, P_cd_frac=0.0, eta_cd=0.4):
    Pin=1.0; Pf=Qp*Pin
    Pth = Pf*(0.8*M+0.2) + Pin
    Pg = eta_th*Pth
    Prec = Pin/eta_drv + f_other*Pg + P_cd_frac*Pf/eta_cd
    return Pg/Prec
print("\n== 2. Q_eng vs Q_p (no CD, pulsed/driven): eta_th=0.45, blanket M=1.15, other recirc 6% of gross ==")
for eta in [0.26,0.4,0.64]:
    qs=[1,2,3,5,10,20]
    print(f"eta_driver={eta:.2f}: " + ", ".join(f"Qp={q}:{Qeng(q,eta):.2f}" for q in qs))
for eta in [0.26,0.4,0.64]:
    # find Qp where Qeng=1
    print(f"  breakeven Qp at eta_driver={eta}: {brentq(lambda q:Qeng(q,eta)-1,0.01,100):.2f}")
# ARC check with published numbers: Pfus 525, Pcd coupled 38.6 MW, wallplug 89 MW, eta_th 0.40, Pth 708
Pg=0.40*708; print(f"\nARC published: gross {Pg:.0f} MWe, CD wall-plug 89 MW = {89/Pg*100:.0f}% of gross; Qeng_pub=3.0")
# same ARC plant if inductive (no CD wallplug) but needing 10% storage/dwell penalty
print(f"ARC-like if CD not needed: Qe ~ {283/(283-190-89+0.0+1e-9):.0f}? (other loads only {283-190-89} MW -> not physical; use other=10% gross)")
print(f"   with other loads 10% gross: Qe={283/(0.1*283):.1f}; duty-cycle 0.85 -> time-avg net {(283*0.85-28):.0f} MWe vs steady {190} MWe")
# ---------- 3. fuel cycle numbers
print("\n== 3. Fuel numbers ==")
Pf=500e6; rate=Pf/(17.6e6*e); kg=rate*3.15e7*3*1.6605e-27
print(f"T burn at 500 MW D-T full year: {kg:.1f} kg/yr (CNL: civilian stock ~30 kg, few kg/yr)")
# self-sustained T fraction from D-D in pure-D plasma (T-branch), DD reactivity Bosch-Hale approx at 20,50 keV
def sv_dd_tot(T):  # Bosch-Hale DD(n)+DD(p)
    out=0
    for (BG,mrc2,C) in [(31.3970,937814,[5.65718e-12,3.41267e-3,1.99167e-3,0,1.05060e-5,0,0]),
                        (31.3970,937814,[5.43360e-12,5.85778e-3,7.68222e-3,0,-2.964e-6,0,0])]:
        th=T/(1-T*(C[2]+T*(C[4]+T*C[6]))/(1+T*(C[3]+T*C[5])))
        xi=(BG**2/(4*th))**(1/3)
        out+= C[0]*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
    return out
for T in [10,20,50,100]:
    svdd=sv_dd_tot(T); fT=(svdd/2/2)/sv_dt(T)
    # power density ratio catalyzed-DD (all T and He3 burned, ~ 43.2 MeV per 6 D) vs 50:50 DT at same total ion density
    p_cat = (1/2)*svdd*(43.2/ (3))  # per n^2: each DD (2 branches avg) eventually yields 21.6 MeV incl. T and He3 burn
    p_dt = 0.25*sv_dt(T)*17.6
    print(f"T={T:3d} keV: <sv>DT={sv_dt(T):.2e}, <sv>DD={svdd:.2e}, self-sustained n_T/n_D from DD={fT:.4f}, p(catDD)/p(DT) at equal n: {p_cat/p_dt:.3f}")
# ---------- 4. 0-D compact tokamak size scan
print("\n== 4. 0-D size scan (A=3, kappa=1.8, B0=12 T, q95=3.5, <T>=14 keV, peaking factor 1.3 on fusion) ==")
def tok(R, B=12., A=3., kap=1.8, q95=3.5, fGW=0.85, H=1.0, T=14., pulsed=False, eta_drv=0.4, fbs=0.6, eta_cd20=0.4):
    a=R/A; eps=1/A
    Ip = 5*a**2*B/(R*q95)*(1+kap**2)/2*(1.17-0.65*eps)/(1-eps**2)**2  # MA
    nGW = Ip/(np.pi*a**2)*1e20
    n = fGW*nGW
    V = 2*np.pi**2*R*a**2*kap
    Pf = 1.3*(n/2)**2*sv_dt(T)*17.6e6*e*V/1e6  # MW
    Pa = Pf/5
    W = 3*n*T*1e3*e*V/1e6  # MJ (Te=Ti)
    beta = 2*4e-7*np.pi*n*2*T*1e3*e/B**2; betaN = beta*100*a*B/Ip
    # IPB98(y,2): tau = 0.0562 H Ip^.93 B^.15 n19^.41 P^-.69 R^1.97 eps^.58 kap^.78 M^.19
    def tau(P): return 0.0562*H*Ip**0.93*B**0.15*(n/1e19)**0.41*P**-0.69*R**1.97*eps**0.58*kap**0.78*2.5**0.19
    # power balance: W/tau(Ploss)=Ploss, Ploss=Pa+Paux - Prad(ignore, fold in H)
    Ploss = brentq(lambda P: W/tau(P)-P, 1e-3, 1e5)
    Paux = max(Ploss-Pa, 0.5)  # min 0.5 MW control
    Qp = Pf/Paux
    Pth = Pf*(0.8*1.15+0.2)+Paux; Pg=0.45*Pth
    Pcd=0
    if not pulsed:
        Icd = Ip*(1-fbs)
        Pcd = Icd*1e6*(n/1e20)*R/(eta_cd20*1e20)  # MW coupled
        Pcd=Pcd/1e6
    Prec = max(Paux,Pcd)/eta_drv + 0.06*Pg + (0 if not pulsed else 0)
    duty = 0.85 if pulsed else 1.0
    Pnet = duty*Pg - Prec  # pulsed: recirc continuous (conservative)
    return dict(R=R,Ip=Ip,n=n,Pf=Pf,Ploss=Ploss,Paux=Paux,Qp=Qp,betaN=betaN,Pg=Pg,Pcd=Pcd,Qe=duty*Pg/Prec,Pnet=Pnet,Pwall=Pf*0.8/(4*np.pi**2*R*a*np.sqrt((1+kap**2)/2)))
cases = {
 "baseline: steady-state CD, fGW=0.85, H=1.0":dict(),
 "pulsed (no CD), fGW=0.85, H=1.0":dict(pulsed=True),
 "steady, fGW=1.3, H=1.5 (DIII-D 2024 regime)":dict(fGW=1.3,H=1.5),
 "pulsed, fGW=1.3, H=1.5":dict(pulsed=True,fGW=1.3,H=1.5),
 "pulsed, fGW=1.3, H=2.0 (Li-wall, extrapolated)":dict(pulsed=True,fGW=1.3,H=2.0),
}
for name,kw in cases.items():
    best=None
    for R in np.arange(0.8,4.01,0.05):
        r=tok(R,**kw)
        if r['Qe']>1 and r['Pnet']>0 and r['betaN']<3.5:
            best=r;break
    if best: print(f"{name:50s} min R={best['R']:.2f} m Ip={best['Ip']:.1f} MA Pf={best['Pf']:.0f} MW Qp={best['Qp']:.1f} bN={best['betaN']:.2f} Qe={best['Qe']:.2f} Pnet={best['Pnet']:.0f} MWe wall={best['Pwall']:.1f} MW/m2")
    else: print(name,"none <4 m")
print("check R=3.3 B=9.2 (ARC-ish) baseline:", {k:round(v,2) for k,v in tok(3.3,B=9.2,fGW=0.67,H=1.8).items()})
# ---------- 5. centrifugal mirror with alpha channeling -> rotation, DC extraction
print("\n== 5. Centrifugal mirror Q_eng (MCTrans++ reactor case: Pin=20 MW, Qsci=7, Pth=170 MW) ==")
Pin=20; Qsci=7; Pf=Qsci*Pin
for f_ch in [0.0,0.3,0.6]:
  for eta_in in [0.9,0.95]:
    for eta_th in [0.40]:
        Pa=Pf*0.2; Pn=Pf*0.8
        # channeled alpha power returns to rotation -> reduces external drive need
        Pdrive = max(Pin - f_ch*Pa, 0)
        Pth = Pn*1.15 + (Pa*(1-f_ch)) + Pin   # all non-channeled energy ends as heat
        Pg = eta_th*Pth
        Prec = Pdrive/eta_in + 0.06*Pg
        print(f"f_channel={f_ch:.1f} eta_supply={eta_in}: Pdrive={Pdrive:.0f} MW Pg={Pg:.0f} Prec={Prec:.0f} Qeng={Pg/Prec:.2f}")
# rotational energy storage/recovery: KE 290 MJ, recovered at end of pulse
for eta_rec in [0.8,0.9]:
    print(f"pulse end: rotational KE 290 MJ, recovery {eta_rec}: loss {290*(1-eta_rec):.0f} MJ; over 100 s pulse = {290*(1-eta_rec)/100:.2f} MW avg")
