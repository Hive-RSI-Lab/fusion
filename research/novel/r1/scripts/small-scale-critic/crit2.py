import numpy as np
exec(open('crit.py').read().split('print("check')[0])  # reuse bh, constants
def Qeng(Q,eh,eth=0.4,rec=0.0,Pfix_frac=0.0):
    out=eth*(1.08*Q+1); inp=(1-rec*(1-eh))/eh
    return out/(inp+0.05*out)
print("=== PolarPinch Q_eng at Shumlak path Q_ft values ===")
for Q in [1.17*0+0.566,1.0,2.37,5]:
    print(f" Q_ft={Q}: eta_h .3 norec {Qeng(Q,.3):.2f}; .3 rec.8 {Qeng(Q,.3,rec=.8):.2f}; .15 norec {Qeng(Q,.15):.2f}; .15 rec.8 {Qeng(Q,.15,rec=.8):.2f}")
print("\n=== B. MCTrans++ reactor consistency ===")
ne=6e19; Ti=45; Te=56
V=74e6/(1.5*ne*(Ti+Te)*kev)
print(f" volume from 74 MJ thermal: {V:.1f} m3 ; with L=20 m -> area {V/20:.2f} m2; annulus width .25 m -> R_mid {V/20/(2*np.pi*.25):.2f} m")
sv=bh(Ti,'DT')
for ffuel in [1.0,0.8,0.6]:
    nf=ffuel*ne; rate=(nf/2)**2*sv*V
    print(f" fuel frac {ffuel}: neutron rate {rate:.2e}/s, P_fus {rate*EDT/1e6:.0f} MW, alpha {rate*3.5e6*e/1e6:.0f} MW")
print(f" table: n-rate 2.4e19 -> P_fus {2.4e19*EDT/1e6:.0f} MW; Q_alpha 25 MW -> P_fus {25/0.199:.0f} MW; Q_sci 7 x 20 MW = 140 MW")
print(f" stored rotational energy 290 MJ ; 0.5*C*V^2 = {0.5*23e-6*(5e6)**2/1e6:.0f} MJ; I_drive = {20e6/5e6:.1f} A")
print("\n=== B2. short module with fixed loads ===")
eh=0.9
for PfL,lab in [(140/20,'Q_sci=7 (140 MW)'),(68/20,'n-rate (68 MW)')]:
    PinL=1.0
    for Pfix in [0,3,10]:
        row=[]
        for L in [2,3,4,8,20]:
            Pf=PfL*L; Pin=PinL*L
            Pth=0.4*(1.08*Pf+Pin)
            Pplug=Pin/eh+0.05*Pth+Pfix
            row.append(f"L={L}: {Pth/Pplug:.2f}")
        print(f" {lab}, P_fix={Pfix} MW: "+"; ".join(row))
print(" (fixed loads: cryo for two 18 T HTS throats, vacuum, HV standby, tritium plant, controls; my guess 3-10 MW)")
print("\n=== B3. voltage / insulator ===")
for Emv in [1,2,3]:
    print(f" 5 MV at {Emv} MV/m surface holding: insulator length {5/Emv:.1f} m (per end that holds full V) ; vs module 3 m")
print(" largest HVDC pole voltage 1.1 MV (pole-to-pole 2.2 MV) -> 5 MV is x4.5 pole voltage")
# voltage scaling: V ~ v_phi * B * a ; v_phi = M*c_s
mD=2.5*amu
cs=np.sqrt(Te*kev/mD)
print(f" c_s(Te=56)={cs:.2e} m/s ; v_phi=M c_s={4.5*cs:.2e} ; V~v B_mid (2a)={4.5*cs*3*0.25/1e6:.2f} MV (table 5 MV)")
print("\n=== B4. neutron angular fraction toward the ends ===")
th=np.linspace(0,np.pi,200001)
for thc_deg in [5,10,20,30]:
    thc=np.radians(thc_deg)
    m=(th<thc)|(th>np.pi-thc)
    iso=np.trapezoid(np.sin(th)[m],th[m])/np.trapezoid(np.sin(th),th)
    pol=np.trapezoid((np.sin(th)**3)[m],th[m])/np.trapezoid(np.sin(th)**3,th)
    # partial polarization: W = 1 + c*(3/2 sin^2 -1) normalised; full parallel W=9/4 sin^2 at E=1.5 -> relative shape 3/2 sin^2
    print(f" cone {thc_deg} deg: isotropic {iso*100:.2f}%  fully pol (sin^2) {pol*100:.3f}%")
# fraction of the line-source emission reaching an end throat of radius r_t at distance d along axis from the plasma end, L=3 m
def end_frac(L,rt,d,shape):
    z=np.linspace(0,L,3001); fr=[]
    for zz in z:
        dist=(L-zz)+d; thc=np.arctan(rt/dist)
        m=th<thc
        w=np.sin(th) if shape=='iso' else np.sin(th)**3
        fr.append(np.trapezoid(w[m],th[m])/np.trapezoid(w,th))
    return 2*np.mean(fr)  # two ends
for L in [3,20]:
    print(f" L={L} m, throat r=0.3 m at 0.5 m: iso {end_frac(L,0.3,0.5,'iso')*100:.2f}%, pol {end_frac(L,0.3,0.5,'pol')*100:.4f}%")
print("\n=== B5. polarized fuel feed for the mirror ===")
Ni=ne*V
print(f" ions {Ni:.2e}; particle confinement ~ tau_par 2.8 s -> feed {Ni/2.8:.2e} /s ; per-m for 3 m module {Ni/2.8*3/20:.2e}/s vs ABS 1e17")
print("\n=== B6. garage SpinBottle bench ===")
mD=2*amu
for B,a,V in [(0.3,0.04,2e3),(0.3,0.04,3e3)]:
    v=V/a/B
    civ=np.sqrt(2*15.47*e/mD)   # D2? use D atom 13.6 eV
    civD=np.sqrt(2*13.6*e/mD)
    rho=mD*v/(e*B)
    print(f" V={V/1e3} kV: E x B v={v:.2e} m/s ; CIV(D)={civD:.2e} m/s -> v/CIV={v/civD:.1f}; rotation energy at v {0.5*mD*v**2/e:.0f} eV; rho_i at v {rho*100:.2f} cm vs a 4 cm")
for n,T in [(1e18,5),(1e19,10),(1e18,20)]:
    lam=1.2e16*T**2/n
    print(f" n={n:.0e}, T={T} eV: ion mfp ~{lam*1e3:.2f} mm vs L~300 mm")
