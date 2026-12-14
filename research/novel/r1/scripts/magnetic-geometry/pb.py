import numpy as np
e=1.602e-19; mp=1.673e-27; mu0=4e-7*np.pi
def sv_dt(T): # Bosch-Hale fit approx m^3/s, T keV
    BG=34.3827; mrc2=1124656; C=[1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5]
    th=T/(1-(T*(C[1]+T*(C[3]+T*C[5])))/(1+T*(C[2]+T*(C[4]+T*C[6]))))
    xi=(BG**2/(4*th))**(1/3)
    return 1e-6*C[0]*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)
print("== C1 beam-torqued centrifugal mirror (MCTrans++ reactor point as base)")
Te=56; mi=2.5*mp
cs=np.sqrt(Te*1e3*e/mi); M=4.5; vrot=M*cs
for Eb in [0.5,1.0,2.0]:
    vb=np.sqrt(2*Eb*1e6*e/(2*mp))
    print(f" E_beam={Eb} MeV D: v_b={vb:.2e}, v_rot={vrot:.2e}, P_beam/P_electrode(torque)={vb/vrot:.2f}")
Pin=20; Psci=7; Pfus=Pin*Psci; Pvisc=9
for eta_dec in [0.0,0.5,0.6]:
  for etaNBI in [0.4,0.6]:
    # rotation by beam: extra beam power = Pvisc*(vb/vrot) - but beam energy not used for torque heats ions -> assume counts toward Pin
    eta_th=0.4
    # power out: neutrons 80% + alpha 20% end up as heat/end-loss; end-loss ions fraction to DEC: assume all charged-particle + heating power leaves via ends
    Pch=Pfus*0.2+Pin
    Pel=eta_th*(Pfus*0.8*1.15)+ (eta_dec*Pch if eta_dec>0 else eta_th*Pch)
    Precirc=Pin/etaNBI+10  # +10 MW cryo/aux
    print(f"  eta_DEC={eta_dec} eta_NBI={etaNBI}: Pfus={Pfus} Pel={Pel:.0f} Precirc={Precirc:.0f} Q_eng={Pel/Precirc:.2f}")
# scaling Q_sci needed for Q_eng=1 at eta_th .4, eta_NBI .5
for Q in [3,5,7,10,15,20]:
    Pf=Q; Pel=0.4*(0.8*1.15*Pf)+0.6*(0.2*Pf+1); Prec=1/0.5
    print(f"  Q_sci={Q}: Q_eng(no aux)={Pel/Prec:.2f}")
print("== C2 square-well QI chain 0-D (ISS04)")
def iss04(a,R,P,n19,B,iota): return 0.134*a**2.28*R**0.64*P**-0.61*n19**0.54*B**0.84*iota**0.41
for (R,a,Bmin,Rm) in [(8,1.6,5.0,2.0),(8,1.6,6.0,2.5),(10,1.6,6.0,2.5)]:
    for fren in [1.0,1.5]:
        # straight-section B=Bmin occupies ~80% of length; average B weighted
        Bavg=0.8*Bmin+0.2*Bmin*Rm
        V=2*np.pi**2*R*a**2
        T=12; best=None
        for n20 in np.linspace(0.5,4,36):
            n=n20*1e20; W=3*n*T*1e3*e*V/1e6  # MJ ~ MW*s
            sv=sv_dt(T); Pf=(n/2)**2*sv*17.6e6*e*V/1e6; Pa=0.2*Pf
            # find heating power P s.t. W/tau = Pa+Paux ; tau depends on Ptot
            for Paux in np.linspace(0,300,601):
                Ptot=Pa+Paux
                if Ptot<=0: continue
                tau=fren*iss04(a,R,Ptot,n20*10,Bavg,0.9)
                if W/tau<=Ptot: break
            beta=2*n*T*1e3*e/(Bmin**2/(2*mu0))
            Q=Pf/Paux if Paux>0 else np.inf
            if beta<0.05 and (best is None or Q>best[0]): best=(Q,n20,Pf,Paux,beta,tau)
        Q,n20,Pf,Paux,beta,tau=best
        print(f" R={R} a={a} Bmin={Bmin} Rm={Rm} Bavg={Bavg:.1f} f_ren={fren}: n20={n20:.2f} Pfus={Pf:.0f}MW Paux={Paux:.1f} Q={Q:.1f} beta={beta:.3f} tauE={tau:.2f}s")
print("== C3 HTS wiffle-ball cusp, beta=1, ion holes")
for R in [1,2,5]:
  for n in [1e20,1e21,1e22]:
    T=15; p=2*n*T*1e3*e; B=np.sqrt(2*mu0*p)
    rhoi=np.sqrt(2*2*mp*T*1e3*e)/(e*B); rhoe=np.sqrt(2*9.11e-31*T*1e3*e)/(e*B)
    vbar=np.sqrt(8*T*1e3*e/(np.pi*2.5*mp)); V=4/3*np.pi*R**3
    for lab,w in [("2rho_i",2*rhoi),("hybrid",2*np.sqrt(rhoi*rhoe))]:
        A=2*np.pi*R*w+2*np.pi*w**2  # ring + 2 point cusps
        tau=4*V/(A*vbar)
        Pf=(n/2)**2*sv_dt(T)*17.6e6*e*V; wall=Pf/(4*np.pi*R**2)
        print(f" R={R} n={n:.0e} B={B:.2f}T {lab} w={w*1e3:.2f}mm tau={tau:.2e}s ntau={n*tau:.1e} Pfus={Pf/1e6:.0f}MW wall={wall/1e6:.1f}MW/m2")
