import numpy as np
e=1.602e-19; eps0=8.854e-12; amu=1.6605e-27
mD=2.0141*amu; mT=3.0160*amu; k2=1.44e-9  # e^2/4pi eps0 in eV m
# 1) ion-ion stopping vs fusion generation, D beam on cold T ions (electron-free)
def sigDT(Ecm_keV):  # Bosch-Hale cross section (barn)
    A=[6.927e4,7.454e8,2.050e6,5.2002e4,0];B=[6.38e1,-9.95e-1,6.981e-5,1.728e-4]
    E=Ecm_keV; BG=34.3827
    S=(A[0]+E*(A[1]+E*(A[2]+E*(A[3]+E*A[4]))))/(1+E*(B[0]+E*(B[1]+E*(B[2]+E*B[3]))))
    return S/(E*np.exp(BG/np.sqrt(E)))*1e-3
for Eb in [100,150,300,500]:
    Ecm=Eb*mT/(mT+mD); s=sigDT(Ecm)*1e-28
    for L in [10,20]:
        R=s*17.6e6*(2*Eb*1e3*mT/mD)/(4*np.pi*k2**2*L)
        print(f"Eb={Eb} keV Ecm={Ecm:.0f} sigma={s/1e-28:.2f} b lnL={L} R_ii={R:.1f}")
# with electrons cold (Bethe-ish): electron stopping ~ ratio mT/me reduced by ln ratio; R_e ~ R_ii* (mD... ) quick: R_e ~ R_ii * (me/mT)*(Lii/Le)
# 2) alpha birth loss-cone fraction, mirror ratio Rm
for Rm in [5,10,20]:
    mu0=np.sqrt(1-1/Rm)
    iso=1-mu0
    # sin^2 theta distribution normalised: w=(3/4)(1-mu^2) over mu in [-1,1]
    f=lambda a,b:(3/4)*((b-a)-(b**3-a**3)/3)
    pol=2*f(mu0,1.0)
    print(f"Rm={Rm}: alphas born in loss cone iso={iso:.3f} sin2={pol:.4f} ratio={iso/pol:.0f}")
# 3) Landau-Zener spin flip per pass for D across NMR layer
gD=2*np.pi*6.536e6
for B1 in [1e-5,1e-4,1e-3]:
    vpar=2e6; dBds=5.0
    Om=gD*B1/2; rate=gD*vpar*dBds
    G=Om**2/rate; P=1-np.exp(-2*np.pi*G)
    fb=1e6/1.0  # passes per second through layer (~v/L, L~2 m, 2 layers)
    print(f"B1={B1*1e4:.2f} G: P/pass={P:.2e} depol rate~{P*fb:.2e}/s")
print("fNMR/fc D =",6.536/(e/(2*np.pi*mD)/1e6), " T:",45.414/(e/(2*np.pi*mT)/1e6))
# 4) Brillouin pure-ion column
for B in [1,5,20,40]:
    nB=eps0*B**2/(2*mT)
    Om=e*B/mT
    for phi in [1e5,1e6]:
        r=np.sqrt(8*e*phi/(mT*Om**2))
        Eb=107e3; v=np.sqrt(2*Eb*e/mD); s=sigDT(64)*1e-28
        nD=nT=nB/2
        p=nD*nT*s*v*17.6e6*e
        print(f"B={B} T nB={nB:.2e} phi={phi/1e3:.0f}kV r={r*100:.2f}cm P={p/1e6:.3g}MW/m3 P/L={p*np.pi*r**2/1e3:.3g} kW/m")
# 5) mirror 0-D: Q = P_fus/P_NBI with nTau from Pastukhov-like ion loss; Q_plasma ~ (nTau)*<sv>*Ef/(4*Eb) per two-species
def sv_beam(Eb):  # crude: mono-energetic D on T at rest
    v=np.sqrt(2*Eb*1e3*e/mD); return sigDT(Eb*mT/(mT+mD))*1e-28*v
for Rm in [10,20]:
    for Eb in [100,150]:
        nTau=1e17*Eb**1.5*np.log10(Rm)/ (100**1.5) * 1.0  # Post scaling nTau~1e17 m^-3 s at 100keV, log10 Rm (extrapolated)
        sv=sv_beam(Eb)*0.5  # angle/energy spread derate (new)
        Q=nTau*sv*17.6e3/(2*Eb)/2
        for pol,fch in [(1,0),(1.5,0),(1.5,0.5)]:
            Qp=Q*pol; Qc=Qp/(1-fch*0.2*Qp*Eb/Eb) if fch*0.2*Qp<1 else np.inf
            print(f"Rm={Rm} Eb={Eb} nTau={nTau:.2e} pol={pol} fch={fch}: Q={Qp:.2f} Q_with_ch={Qc:.2f}")
