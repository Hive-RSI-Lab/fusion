import numpy as np
def brentq(f,a,b,n=200):
    fa=f(a); fb=f(b)
    if fa*fb>0: raise ValueError
    for _ in range(n):
        m=0.5*(a+b); fm=f(m)
        if fa*fm<=0: b,fb=m,fm
        else: a,fa=m,fm
    return 0.5*(a+b)
kev=1.602176634e-16; amu=1.66054e-27; mu0=4e-7*np.pi; e=1.602176634e-19
def bh(T,which):
    # Bosch-Hale 1992 reactivity, T in keV, returns m^3/s
    if which=='DT':
        BG=34.3827; mrc2=1124656; C=[1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5]
    elif which=='DDn':
        BG=31.3970; mrc2=937814; C=[5.43360e-12,5.85778e-3,7.68222e-3,0,-2.964e-6,0,0]
    elif which=='DDp':
        BG=31.3970; mrc2=937814; C=[5.65718e-12,3.41267e-3,1.99167e-3,0,1.05060e-5,0,0]
    C1,C2,C3,C4,C5,C6,C7=C
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
EDT=17.59e6*e
print("check <sv>DT 10,20,45 keV:",[f"{bh(T,'DT'):.3e}" for T in (10,20,45)])
print("DT <sv>/T^2 optimum T:", max(np.arange(3,60,0.1),key=lambda T:bh(T,'DT')/T**2))

print("\n=== A. PolarPinch: adiabatic Bennett path at fixed N ===")
def pinch(I,N,a_ref,I_ref,L=1.0,tau=None,vzfrac=0.1,polE=1.0,fimp=0.0,Limp=1e-31):
    Wb=mu0*I**2/(8*np.pi)          # N k (Te+Ti) J/m
    T=Wb/(2*N*kev)                 # Te=Ti keV
    a=a_ref*(I/I_ref)**-1.5
    n=N/(np.pi*a**2)
    Pf=(n/2)**2*bh(T,'DT')*polE*EDT*np.pi*a**2   # W/m, flat profile
    W=1.5*Wb
    Br=5.35e-37*n**2*np.sqrt(T)*np.pi*a**2      # W/m, Z=1
    Pimp=fimp*n*n*Limp*np.pi*a**2
    vA=np.sqrt(2*2*T*kev/(2.5*amu))
    vz=vzfrac*vA
    ttr=L/vz
    if tau is None: tau=ttr
    Qp=Pf*tau/W
    Qft=Pf*L/(1.75e-7*I**2*vz)     # fusion / (enthalpy+Poynting exhaust)
    B=mu0*I/(2*np.pi*a)
    return dict(T=T,a=a,n=n,B=B,Pf=Pf,W=W,Br=Br,Pimp=Pimp,vA=vA,ttr=ttr,Qp=Qp,Qft=Qft)
# anchor 1: FuZE-like N=2.83e18 (n=1e23,a=3mm), place a=3mm at 200 kA
# anchor 2: Shumlak sample: 2 MA, a=120um, T=32 keV -> N from Bennett
N2=mu0*(2e6)**2/(8*np.pi)/(64*kev)
print(f"Shumlak anchor N = {N2:.3e} /m")
r=pinch(2e6,N2,120e-6,2e6,L=0.75,tau=1e-6)
print(f"Shumlak 2MA check: T={r['T']:.1f} keV, Pf*0.75m={r['Pf']*0.75/1e12:.2f} TW (poster 3.1 TW), W'={r['W']:.2e} J/m, tau for Q=29: {29*r['W']/r['Pf']*1e6:.2f} us")
for lab,N,aref,Iref in [("FuZE-N",2.83e18,3e-3,2e5),("Shumlak-N",N2,120e-6,2e6)]:
    print(f"\n-- path {lab} --")
    print(" I[kA]  T[keV]  a[mm]   B[T]   n[m-3]   Pf[W/m]  Br/Pf  vA[m/s] t_tr(1m,0.1vA)[us]  Q(10us)  Q_ft")
    for I in [2e5,3.7e5,6e5,6.5e5,8e5,1e6,1.5e6,2e6]:
        r=pinch(I,N,aref,Iref,L=1.0,tau=10e-6)
        r2=pinch(I,N,aref,Iref,L=1.0)
        print(f" {I/1e3:5.0f} {r['T']:7.2f} {r['a']*1e3:7.3f} {r['B']:6.0f} {r['n']:.2e} {r['Pf']:.2e} {r['Br']/r['Pf']:.2e} {r['vA']:.2e} {r['ttr']*1e6:8.2f} {r['Qp']:9.3f} {r2['Qft']:7.3f}")
    for Qt in [1,2.2,2.65,5]:
        f=lambda I: pinch(I,N,aref,Iref,tau=10e-6)['Qp']-Qt
        g=lambda I: pinch(I,N,aref,Iref,L=1.0)['Qft']-Qt
        try: I1=brentq(f,1e5,5e6)
        except: I1=np.nan
        try: I2=brentq(g,1e5,5e6)
        except: I2=np.nan
        print(f"  Q={Qt}: I(tau=10us)={I1/1e3:.0f} kA ; I(flow-through, L=1m, vz=0.1vA)={I2/1e3:.0f} kA")
    # effective Q-vs-I exponent near Q=1
    I1=brentq(lambda I: pinch(I,N,aref,Iref,tau=10e-6)['Qp']-1,1e5,5e6)
    q1=pinch(I1,N,aref,Iref,tau=10e-6)['Qp']; q2=pinch(I1*1.3,N,aref,Iref,tau=10e-6)['Qp']
    print(f"  local exponent dlnQ/dlnI near Q=1 (tau fixed): {np.log(q2/q1)/np.log(1.3):.2f}")

print("\n=== A2. proposer's Q_eng formula, recovery check ===")
def Qeng(Q,eh,eth=0.4,rec=0.0):
    out=eth*(1.08*Q+1)
    inp=(1-rec*(1-eh))/eh   # wall-plug per unit plasma input
    return out/(inp+0.05*out)
for eh,rec in [(0.4,0),(0.3,0),(0.3,0.8),(0.9,0),(0.15,0),(0.15,0.8),(0.05,0.8)]:
    Qn=brentq(lambda Q: Qeng(Q,eh,rec=rec)-1,0,1e4)
    print(f" eta_h={eh} rec={rec}: Q_sci for Q_eng=1 -> {Qn:.2f}")
print(" FuZE coupling: thermal W' at 370kA =",f"{7.5e-8*(3.7e5)**2:.0f} J/m; 0.5 m column -> {0.5*7.5e-8*(3.7e5)**2/1e3:.1f} kJ vs ~100 kJ bank")

print("\n=== A3. Polarization factors ===")
for PD,PT in [(1,1),(0.6,0.6),(0.6,0),(0.8,0.5)]:
    print(f" P_D={PD},P_T={PT}: uniform-along-B E={1+0.5*PD*PT:.3f}; prepared along fixed axis into B_theta (sin^2 avg 1/2) E={1+0.25*PD*PT:.3f}")
# current saving along each path for E
for lab,N,aref,Iref in [("FuZE-N",2.83e18,3e-3,2e5),("Shumlak-N",N2,120e-6,2e6)]:
    for E in [1.5,1.18,1.09]:
        I0=brentq(lambda I: pinch(I,N,aref,Iref,tau=10e-6)['Qp']-2.2,1e5,5e6)
        Ip=brentq(lambda I: pinch(I,N,aref,Iref,tau=10e-6,polE=E)['Qp']-2.2,1e5,5e6)
        print(f" {lab}: E={E}: I(Q=2.2) {I0/1e3:.0f} -> {Ip/1e3:.0f} kA ({(1-Ip/I0)*100:.1f}% less)")
# halide impurity: iodine radiation; one I per D in DI source
for T in [5,10,20]:
    Pfn=0.25*bh(T,'DT')*EDT   # per n_fuel^2 (50/50)
    for LI in [3e-32,1e-31,3e-31]:
        print(f" T={T} keV, L_I={LI:.0e} W m3: P_rad/P_fus = {LI/Pfn:.0f} x f_I (f_I=n_I/n_e); f_I for P_rad=P_fus: {Pfn/LI:.1e}")
# Z_eff dilution check: f_I=0.5 of fuel by atoms, iodine Z~45 ionized at 10 keV
fI=1.0; Z=45
ne=1+fI*Z
print(f" DI fuel: per fuel ion {fI} I ions, n_e/n_fuel={ne}; Bennett pressure shared: fuel fraction of N k T = {1/(1+fI+ne):.3f}")
# nuclear Larmor frequencies & axis
gD=6.536e6; gT=45.41e6 # Hz/T
for B in [0.1,1,10,200]:
    print(f" B={B} T: f_D={gD*B/1e6:.2f} MHz (period {1/(gD*B)*1e9:.1f} ns), f_T={gT*B/1e6:.1f} MHz")
# adiabaticity near axis: ion crossing axis at thermal speed sees B changing on time r/v; need f_D*B(r) * (r/v) >> 1/(2pi)
for lab,N,aref,Iref,I in [("FuZE-N 600kA",2.83e18,3e-3,2e5,6e5),("Shumlak-N 650kA",N2,120e-6,2e6,6.5e5)]:
    r=pinch(I,N,aref,Iref,tau=10e-6)
    vth=np.sqrt(2*r['T']*kev/(2*amu))
    # B(r)=B_a r/a ; adiabatic param = 2pi f_D B(r) * r / v = 2pi gD B_a r^2/(a v)
    rc=np.sqrt(r['a']*vth/(2*np.pi*gD*r['B']))
    print(f" {lab}: a={r['a']*1e3:.3f} mm, B_a={r['B']:.0f} T, v_thD={vth:.2e}; non-adiabatic core r<{rc*1e3:.3f} mm ({(rc/r['a'])**2*100:.0f}% of area)")
# fuel throughput
print("\n=== A4. polarized fuel throughput ===")
for lab,N,aref,Iref,I in [("FuZE-N",2.83e18,3e-3,2e5,7.1e5),("Shumlak-N",N2,120e-6,2e6,7.1e5)]:
    r=pinch(I,N,aref,Iref,L=1.0)
    vz=0.1*r['vA']
    print(f" {lab} @710kA: ions through column during pulse = N*vz = {N*vz:.2e} /s; per 10us pulse {N*vz*1e-5+N:.2e}; P_fus per pulse(1m,10us)={r['Pf']*1e-5/1e6:.2f} MJ")
    # for 100 MW average fusion
    Ep=r['Pf']*1e-5
    rate=1e8/Ep
    print(f"   rep rate for 100 MW fusion: {rate:.0f} Hz -> polarized atoms/s = {rate*(N*vz*1e-5+N):.2e} vs ABS ~1e17/s => x{rate*(N*vz*1e-5+N)/1e17:.0e}")
# electrode exhaust energy
print("\n=== A5. end electrode heat ===")
for lab,N,aref,Iref,I in [("FuZE-N",2.83e18,3e-3,2e5,7.1e5),("Shumlak-N",N2,120e-6,2e6,7.1e5)]:
    r=pinch(I,N,aref,Iref,L=1.0); vz=0.1*r['vA']
    P=1.75e-7*I**2*vz; E=P*10e-6
    for A in [1e-2,1e-1]:
        print(f" {lab}@710kA: exhaust {P:.2e} W, {E/1e3:.0f} kJ per 10us; area {A} m2 heat-flux factor {E/A/np.sqrt(10e-6)/1e6:.0f} MJ m-2 s-1/2 (W melt ~50)")
