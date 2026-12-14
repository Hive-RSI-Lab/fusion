import numpy as np
e=1.602e-19; mp=1.6726e-27; mD=2.014*1.6605e-27; mT=3.016*1.6605e-27
print("=== C1 Spin-Mirror: MCTrans++ Table 4/5 point (arXiv 2304.01496) ===")
Pin=20e6; Ppar=8.6e6; Pcx=2.1e6; Pvisc=9.0e6
R=1.6; Phi=5e6; Ekin=290e6; Wth=74e6
# v_rot from M=4.5 with T_e=56 keV: c_s ~ sqrt(Te/m_avg)
mavg=0.5*(mD+mT)
cs=np.sqrt(56e3*e/mavg); vrot=4.5*cs
print(f"c_s={cs:.3e} v_rot(M=4.5)={vrot:.3e} m/s  Omega={vrot/R:.3e}")
# ion loss rate from parallel loss
Gi=Ppar/(mavg*vrot**2)  # each lost ion carries ~ m v^2 (KE + potential work ~ m v^2)
print(f"natural ion loss rate ~ {Gi:.2e} /s")
for lab,mb in [("DT-mix",mavg),("pure D",mD)]:
    # torque balance: beam ions deposited at radius ~R with v_b tangential: torque per ion m_b v_b b; required torque T=Pin/Omega
    # per-ion: gives m_b (v_b b - vrot R) ~ m_b v_b R (b~R) minus spin-up; set rate <= Gi
    Om=vrot/R; T=Pin/Om
    # rate * mb*(v_b - vrot)*R = T  -> with rate=Gi: v_b = vrot + T/(Gi mb R)
    vb=vrot+T/(Gi*mb*R)
    Eb=0.5*mb*vb**2/e/1e6
    Pb=Gi*0.5*mb*vb**2
    print(f"{lab}: min v_b={vb:.3e} ({vb/vrot:.2f} v_rot) E_b={Eb:.2f} MeV  absorbed beam power={Pb/1e6:.1f} MW (vs electrode {Pin/1e6:.0f} MW)")
# proposer's 0.5 MeV D point
vb05=np.sqrt(2*0.5e6*e/mD)
rate=T/(mD*(vb05-vrot)*R) if vb05>vrot else np.inf
print(f"0.5 MeV D: v_b={vb05:.3e}; (v_b-v_rot)={vb05-vrot:.2e}; fuelling rate needed={rate:.2e}/s = {rate/Gi:.1f}x natural loss")
# stopping: lambda
n=6e19; sig=6e-21; lam=1/(n*sig)
print(f"stopping length at ~1.2 MeV/u: lambda={lam:.2f} m")
Rin,Rout=1.475,1.725
for b in [Rin,(Rin+Rout)/2]:
    L=2*np.sqrt(Rout**2-b**2) if b>=Rin else None
    # chord through annulus at impact b>=Rin: full chord minus nothing (b>=Rin means misses inner hole)
    fabs=1-np.exp(-L/lam)
    print(f" impact b={b:.3f}: chord={L:.2f} m f_abs={fabs:.2f}")
# Q_eng scan
Pfus=125e6; 
def Qeng(Pdrv, eta_drv, eta_th=0.4, Pfus=Pfus, Prec_th=True):
    Pth=Pfus*1.0+Pdrv  # blanket mult ~1 incl. heating; recirc
    Pe=eta_th*(Pth)
    return Pe/(Pdrv/eta_drv)
print("Q_eng (eta_th 0.4, P_fus 125 MW + absorbed drive recovered thermally):")
print(f" electrode baseline (eta 0.9 power supply, 20 MW): {Qeng(20e6,0.9):.2f}")
for eta in [0.3,0.4,0.6]:
    for fa in [0.4,0.6,0.9]:
        Pb_abs=25e6; Pinj=Pb_abs/fa
        Pe=0.4*(Pfus+Pinj)  # shine-through also ends as heat on dumps
        print(f"  NBI eta={eta} f_abs={fa}: P_inj={Pinj/1e6:.0f} MW wall={Pinj/eta/1e6:.0f} MW  Q_eng={Pe/(Pinj/eta):.2f}")
# garage bench
nb=1e18; sigl=1e-19*1.5  # 20 keV D on D2+ plasma, ~ stop sigma ~1.5e-19
L=0.03; print(f"garage 20 keV D beam, n=1e18, 3 cm: f_abs={1-np.exp(-nb*sigl*L):.4f}")

print("\n=== C2 Square-well QI chain ===")
for a,Rr,fp in [(1.6,8,0.3),(1.6,8,0.5),(1.0,8,0.3),(1.6,16,0.3),(0.5,8,0.3)]:
    d=a/(fp*Rr)
    print(f"a={a} R={Rr} f_p(bend fraction of length)={fp}: kappa_avg={2*np.pi/(fp*2*np.pi*Rr):.3f}/m delta=a*kappa={d:.2f}")
Rm=2.5; print(f"trapping boundary 1-1/R_m={1-1/Rm:.2f}")
# bend-visiting trapped fraction for delta: particles with B_bounce in [Bmin, Bmin(1+delta)] region mirror ...
# fraction of trapped particles whose bounce point B/Bmin < 1+delta ... f ~ sqrt(1-1/(1+d)) / sqrt(1-1/Rm) (pitch-angle space, isotropic)
for d in [0.05,0.1,0.2,0.4,0.67]:
    f=(1-np.sqrt(1-(1-1/(1+d))))/ (1-np.sqrt(1/Rm))
    f2=np.sqrt(1-1/(1+d))/np.sqrt(1-1/Rm)
    print(f" delta={d}: fraction of trapped with turning B < Bmin(1+delta) ~ {min(f2,1):.2f}")
# aspect for delta 0.1
print(f"R/a needed for delta=0.1 at f_p=0.3: {1/(0.1*0.3):.0f}")
# throat coil energy
mu0=4e-7*np.pi; B=15; r=1.1; l=3.0
print(f"throat solenoid 15 T bore r=1.1 m length 3 m: E~{B**2/(2*mu0)*np.pi*r**2*l/1e9:.1f} GJ")
# ISS04 recheck
def iss04(a,R,P,n19,B,iota):
    return 0.134*a**2.28*R**0.64*P**-0.61*n19**0.54*B**0.84*iota**0.41
print(f"ISS04 W7-X-like (a=0.5,R=5.5,P=5MW,n=5,B=2.5,iota=0.9): tauE={iss04(0.5,5.5,5,5,2.5,0.9):.3f} s (W7-X reached ~0.2)")

print("\n=== C3 HTS cusp / Polywell ===")
n=1e20; T=15e3; B=1.1
vth=np.sqrt(8*T*e/(np.pi*mD))
rhoi=np.sqrt(2*mD*T*e)/(e*B)
hyb=np.sqrt(rhoi*np.sqrt(2*9.109e-31*T*e)/(e*B))
w=2*hyb
for Rr in [2,5]:
    V=4/3*np.pi*Rr**3; A=6*np.pi*Rr*w  # approx: 6 point cusps / line cusps -> use proposer form
    A=2*np.pi*Rr*w+2*np.pi*w**2
    tau=4*V/(A*vth)
    print(f"R={Rr} m: w={w*1e3:.1f} mm tau_ion={tau*1e3:.2f} ms n*tau={n*tau:.2e}")
# D-D Lawson-ish requirement at 15-50 keV: nTtau ~ 1e22-1e23 for ignition DD ; for Q~1 DD nτ ~ 1e21+
# Electron losses: electrons (more mobile) leak faster by sqrt(mi/me) for same hole width scaling with rho_e
me=9.109e-31; Te=15e3
ve=np.sqrt(8*Te*e/(np.pi*me)); rhoe=np.sqrt(2*me*Te*e)/(e*B)
Rr=2; V=4/3*np.pi*Rr**3
for lab,wh in [("w=2*rho_e",2*rhoe),("w=hybrid",w)]:
    A=2*np.pi*Rr*wh
    taue=4*V/(A*ve)
    Ploss=1.5*n*Te*e*V/taue  # energy carried (3/2 nT, ignoring potential)
    # DD fusion power at 15 keV: <sv>_DD total ~ 2e-25? use ~1.8e-25 m3/s at 15 keV (both branches), energy ~3.65 MeV avg incl. secondary? use primary only 3.65/2+... 
    sv=1.8e-25; Efus=(3.27+4.03)/2*1e6*e
    Pf=0.5*n**2*sv*Efus*V/2  # n_D^2/2
    print(f" electrons {lab}: hole={wh*1e3:.2f} mm tau_e={taue*1e6:.2f} us P_e,loss={Ploss/1e9:.1f} GW vs P_DD={Pf/1e6:.2f} MW ratio={Pf/Ploss:.1e}")
