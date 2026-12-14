import numpy as np, math
rng=np.random.default_rng(1)
e=1.602176634e-19; mu0=4e-7*math.pi
def bh_dt(T):  # Bosch-Hale D-T <sigma v> m^3/s, T keV
    BG=34.3827; mrc2=1124656; C1,C2,C3,C4,C5,C6,C7=1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7)))); xi=(BG**2/(4*th))**(1/3)
    return C1*th*math.sqrt(xi/(mrc2*T**3))*math.exp(-3*xi)*1e-6
def qeng(Q, eta_d, eta_dc, g, f_c=0.2, eta_th=0.40, f_aux=0.05, M=1.1):
    Pin=1.0; Pf=Q*Pin; ch=Pin+f_c*Pf; neut=(1-f_c)*Pf*M
    Pe=eta_dc*g*ch+eta_th*((1-g)*ch+(1-eta_dc)*g*ch*0.8+neut)
    return Pe/((Pin/eta_d)*(1+f_aux))
def root(f,a,b):
    for _ in range(200):
        m=0.5*(a+b)
        if f(a)*f(m)<=0: b=m
        else: a=m
    return 0.5*(a+b)
print("=== C1 DCRM ===")
print("Forest classical scaling Q=1.3 sqrt(E/100) log10 R; CQL3D-m BEAM point 0.75 at E=100,R=10 -> knock-down k=%.2f"%(0.75/1.3))
for E in [100,200,400]:
    for R in [10,20,40]:
        Qc=1.3*math.sqrt(E/100)*math.log10(R)
        print(f" E={E:3d} keV R={R:2d}: Q_classical={Qc:.2f}  Q_CQL3D-like={Qc*0.75/1.3:.2f}  sigv_DT(T=2E/3)/sigv(67)={bh_dt(2*E/3)/bh_dt(66.7):.2f}")
for Qt in [1.8,2.2]:
    for k,lab in [(1.3,'classical'),(0.75,'CQL3D-like')]:
        x=Qt/k
        print(f" Q_p={Qt} needs sqrt(E/100)log10R={x:.2f} ({lab}): R=10->E={100*x**2:.0f} keV; E=100->R={10**x:.0f}")
print("Q_eng table (proposer formula):")
cases=[("proposer best (eta_d .65, dc .70, g .85)",.65,.70,.85),
       ("gas NBI+residual recovery .40, TMX-measured dc .48, g .75",.40,.48,.75),
       ("gas NBI .40, WHAM prelim dc .34, g .75",.40,.34,.75),
       ("gas NBI .45, Barr-Moir reactor 22-stage dc .63, g .80",.45,.63,.80),
       ("neg-ion+photoneutr .60 (if it existed at 100 keV), dc .60, g .80",.60,.60,.80)]
for n,ed,edc,g in cases:
    qs=[qeng(Q,ed,edc,g) for Q in (0.75,1.0,1.3,2.0)]
    qc=root(lambda Q: qeng(Q,ed,edc,g)-1,1e-3,1e3)
    print(f" {n:62s} Q_eng@Qp=.75/1/1.3/2: "+" ".join(f"{q:.2f}" for q in qs)+f"   Qp(Q_eng=1)={qc:.2f}")
# DC coupling: fraction of beam electrical demand covered by DEC
print("DC-bus coverage: DEC output / beam electrical demand")
for Q in (0.75,1.3):
    for ed,edc,g in [(.40,.48,.75),(.65,.70,.85)]:
        out=edc*g*(1+0.2*Q); dem=1/ed
        s=out/dem
        # saving: avoid 2 conversion legs of 0.95 each on DEC-fed share only (~10% of that share at best)
        ed_eff=1/((1/ed)*(1-0.10*s))
        print(f"  Q={Q} eta_d={ed} dc={edc} g={g}: coverage={s:.2f}; best-case eta_d gain {ed:.2f}->{ed_eff:.3f}; Q_eng {qeng(Q,ed,edc,g):.3f}->{qeng(Q,ed_eff,edc,g):.3f}")

print("\n=== C2 AFC ===")
L={'P_par_i':8.6,'P_CX':2.1,'Q_par_e':19,'Q_par_i':7.5,'Q_perp_i':2.3,'brems':2.2,'cyc':2.6,'CXheat':0.08}
Ltot=sum(L.values()); Pa_dep=25.0
print(f" MCTrans++ total loss L={Ltot:.1f} MW; P_e=L-P_alpha,dep={Ltot-Pa_dep:.1f} MW (paper: P_in=20)")
n_rate=2.4e19; MeV=1.602e-13
print(f" neutron rate 2.4e19/s -> P_fus={n_rate*17.59*MeV/1e6:.1f} MW, P_alpha={n_rate*3.52*MeV/1e6:.1f} MW (vs Q_sci 7*20=140, alpha heating 25)")
print(" proposer model energy deficit at fixed state: plasma in=(20-eta*28)+28, out=44.4 -> deficit = eta*28")
for Te in [56,40,30,22]:
    s=Te/56
    Lm=L['P_par_i']+L['P_CX']+L['Q_par_i']+L['Q_perp_i']+L['Q_par_e']*s+L['brems']*s**0.5+L['cyc']*s**2+L['CXheat']
    print(f"  Te={Te} keV (Ti 45): L_min={Lm:.1f} MW -> P_e(eta_ch=1)>= {Lm-25:.1f} MW (alpha dep 25), {Lm-28:.1f} MW (all 28 MW)")
def qeng_afc(Pe,Lp,Pf=140.):
    num=0.4*(0.8*Pf*1.1+Lp)
    return num/(max(Pe,0)/0.9+5+0.05*num)
print(f"  Q_eng baseline (Pe=20,L=44.4): {qeng_afc(20,44.4):.2f}; channelled bound (Pe=4.9,L=29.9): {qeng_afc(4.9,29.9):.2f}")
print(f"  baseline if P_fus=68 MW (neutron-rate reading): Pe=L-13.5*0.9 -> {qeng_afc(44.4-12.2,44.4,68):.2f}")
# alpha orbits
Bra=math.sqrt(2*6.644e-27*3.52*MeV)/(2*e)
va=math.sqrt(2*3.52*MeV/6.644e-27)
print(f" alpha B*rho={Bra:.3f} T m, rho(3T)={Bra/3*100:.1f} cm, v_alpha={va:.2e} m/s")
for dphi,w in [(5e6,0.25)]:
    vE=dphi/w/3
    print(f"  E/B with {dphi/1e6} MV over {w} m at 3 T: {vE:.2e} m/s = {vE/va:.2f} v_alpha; 1/2 m_a vE^2={0.5*6.644e-27*vE**2/MeV:.2f} MeV")
# Monte Carlo prompt loss: slab width w, uniform birth, isotropic pitch, gyro orbit of radius rho*sin(pitch)
for w in [0.25]:
  for B in [3.0,1.5]:
    N=400000; x=rng.uniform(0,w,N); mu=rng.uniform(-1,1,N); ph=rng.uniform(0,2*math.pi,N)
    r=Bra/B*np.sqrt(1-mu**2); xc=x-r*np.cos(ph)
    lost=(xc-r<0)|(xc+r>w)
    # profile-weighted: birth ~ parabolic peaked center
    wgt=1-((x-w/2)/(w/2))**2
    print(f"  slab {w*100:.0f} cm, B={B} T: prompt orbit-loss fraction uniform={lost.mean():.2f}, peaked-profile={np.sum(lost*wgt)/np.sum(wgt):.2f}")
Rm=6.0; print(f" loss-cone fraction (R=6, isotropic, no centrifugal help): {1-math.sqrt(1-1/Rm):.3f}")
print(f" electrode hold-off ratio 5 MV / 62.5 kV = {5e6/62.5e3:.0f}")

print("\n=== C3 RZP ===")
for ba in [5,10,100,417,1000]:
    print(f" b/a={ba}: W_th/W_B={3/(4*math.log(ba)):.3f}  field fraction={1/(1+3/(4*math.log(ba))):.3f}")
I=2e6; T=32.; l=0.75; a=120e-6
N=mu0*I**2/(8*math.pi*2*T*1e3*e); n=N/(math.pi*a**2)
Pf=0.25*n**2*bh_dt(T)*17.59*MeV*math.pi*a**2*l
Wth=3*mu0*I**2*l/(16*math.pi); Bedge=mu0*I/(2*math.pi*a)
print(f" Shumlak 2 MA point: N={N:.2e}/m n={n:.2e} m^-3 P_f={Pf/1e12:.2f} TW W_th={Wth/1e3:.0f} kJ B(a)={Bedge:.0f} T rho_a/a={Bra/Bedge/a:.2f}")
b=0.05
Lp=2e-7*l*math.log(b/a); WB=0.5*Lp*I**2
print(f"  b=5 cm: b/a={b/a:.0f}, L_pinch={Lp*1e9:.0f} nH, W_B,pinch={WB/1e6:.2f} MJ; P_loss=P_f/29={Pf/29/1e9:.0f} GW")
print(f" alpha-confinement current I>2pi*Brho/mu0 = {2*math.pi*Bra/mu0/1e6:.2f} MA (breakeven claim 0.65 MA)")
def qd_req(r,eta_r,fB,eta_tr=0.9,eta_th=0.4,Mf=0.8*1.1+0.2):
    return (1/eta_tr-eta_r*r*fB-eta_th*(1-r*fB))/(eta_th*Mf)
print(" Required Q_d=E_fus/E_delivered for Q_eng=1 (D-T, eta_tr .9, eta_th .4):")
for fB in [0.68,0.9,0.5,0.2]:
    print(f"  f_B={fB}: r=0 {qd_req(0,0,fB):.2f} | r=.3,eta .9 {qd_req(.3,.9,fB):.2f} | r=.8,eta .9 {qd_req(.8,.9,fB):.2f} | r=.95,.95 {qd_req(.95,.95,fB):.2f}")
print(" Pulse-length dependence with Shumlak 2 MA numbers (W_B=%.2f MJ + gun 30%%, P_loss=%.0f GW, P_f=%.2f TW):"%(WB/1e6,Pf/29/1e9,Pf/1e12))
WBt=WB*1.3
for tau in [0.3e-6,1e-6,3e-6,10e-6,30e-6]:
    Ed=WBt+Pf/29*tau; Ef=Pf*tau; fB=WBt/Ed; Qd=Ef/Ed
    print(f"  tau={tau*1e6:5.1f} us: E_d={Ed/1e6:6.2f} MJ E_f={Ef/1e6:7.2f} MJ Q_d={Qd:5.2f} f_B={fB:.2f}  req r=0:{qd_req(0,0,fB):.2f} r=.8:{qd_req(.8,.9,fB):.2f}")
# switch requirements
for tr in [2e-6,10e-6]:
    V=WBt*2/I/(tr)  # approx L I / t_r
    print(f" ramp-down {tr*1e6:.0f} us of {WBt/1e6:.1f} MJ at 2 MA: V~L I/t = {V/1e3:.0f} kV; peak power {WBt/tr/1e12:.2f} TW")
