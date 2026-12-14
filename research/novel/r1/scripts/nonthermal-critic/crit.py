import numpy as np
def quad(f,a,b,n=20001):
    import numpy as np
    x=np.linspace(a,b,n); y=f(x); return (np.trapezoid(y,x),0)
from sympy.physics.quantum.cg import CG
from sympy import S, Rational
e=1.602176634e-19; eps0=8.8541878128e-12; mp=1.67262e-27
mD=3.3435837e-27; mT=5.0073567e-27; ma=6.6446573e-27; MeV=1e6*e; keV=1e3*e
print("=== 1. spin statistics D(I=1)+T(I=1/2) -> S=3/2 weight")
def w32(mD_,mT_):
    return sum(float(CG(S(1),S(mD_),Rational(1,2),Rational(mT_*2,2),Rational(3,2),M).doit())**2 for M in [Rational(3,2),Rational(1,2),Rational(-1,2),Rational(-3,2)])
def enh(pD,pT):  # vector pols, D populations with zero tensor-free choice
    # D populations: p+=(1+pD)/3+..., use p0=1/3 (no tensor) -> p+=1/3+pD/2, p-=1/3-pD/2
    pp=[1/3+pD/2,1/3,1/3-pD/2]; qq=[(1+pT)/2,(1-pT)/2]
    tot=0
    for i,m1 in enumerate([1,0,-1]):
        for j,m2 in enumerate([0.5,-0.5]):
            tot+=pp[i]*qq[j]*w32(m1,m2)
    return tot/(2/3)
for pD,pT in [(0,0),(1,0),(0,1),(2/3,1),(0.6,0.5),(0.6,0.8),(0.8,0.8)]:
    print(f" PD={pD:.2f} PT={pT:.2f}: sigma/sigma0={enh(pD,pT):.3f}  formula 1+PD*PT/2={1+pD*pT/2:.3f}")
print(" note PD vector max with p0=1/3 is 2/3; full PD=1 needs p+=1:",w32(1,0.5)/(2/3))
print("=== 2. angular distribution, loss cone fraction")
W=lambda mu: 1.5*(1-mu**2)/2*1.0  # normalized pdf in mu for sin^2: (3/4)(1-mu^2)
for Rm in [5,10,20]:
    muc=np.sqrt(1-1/Rm)
    iso=1-muc
    pol=quad(lambda m:0.75*(1-m**2),muc,1)[0]*2/1  # both hemispheres, pdf over [-1,1] is 0.75(1-m^2)
    pol=2*quad(lambda m:0.75*(1-m**2),muc,1)[0]/2*2/2
    pol=quad(lambda m:0.75*(1-m**2),muc,1)[0]*2/2*1
    # careful: pdf over mu in [-1,1]: f=0.75(1-mu^2), integral=1. loss cone |mu|>muc -> 2*int_muc^1 f
    pol=2*quad(lambda m:0.75*(1-m**2),muc,1)[0]
    print(f" Rm={Rm}: isotropic {iso*100:.2f}%  sin^2 {pol*100:.3f}%  -> alpha power saved = {(iso-pol)*0.2*100:.2f}% of Pfus")
print("=== 3. hyperfine dilution in low field (neutralizer/drift) time-avg nuclear pol retained, electron unpolarized")
def retained(I):
    J=0.5
    dI=int(2*I+1); dJ=2
    def ops(j):
        d=int(2*j+1); m=np.arange(j,-j-1,-1)
        jz=np.diag(m); jp=np.zeros((d,d))
        for k in range(1,d): jp[k-1,k]=np.sqrt(j*(j+1)-m[k]*(m[k]+1))
        return jz,jp,jp.T
    Iz,Ip,Im=ops(I); Jz,Jp,Jm=ops(J)
    H=np.kron(Iz,Jz)+0.5*(np.kron(Ip,Jm)+np.kron(Im,Jp))
    rhoI=np.zeros((dI,dI)); rhoI[0,0]=1.0  # fully polarized m=+I
    rho=np.kron(rhoI,np.eye(2)/2)
    w,v=np.linalg.eigh(H)
    # time average: keep only blocks of degenerate eigenvalues
    rt=v.T@rho@v
    mask=np.abs(w[:,None]-w[None,:])<1e-9
    rav=v@(rt*mask)@v.T
    Izf=np.kron(Iz,np.eye(2))
    return np.trace(rav@Izf)/I
print(f" T/H (I=1/2): {retained(0.5):.3f};  D (I=1): {retained(1.0):.3f}")
print("=== 4. Bosch-Hale DT sigma, R_ii")
def sigDT(Ecm):  # keV -> m^2
    BG=34.3827;A=[6.927e4,7.454e8,2.050e6,5.2002e4,0];B=[6.38e1,-9.95e-1,6.981e-5,1.728e-4]
    Sx=(A[0]+Ecm*(A[1]+Ecm*(A[2]+Ecm*(A[3]+Ecm*A[4]))))/(1+Ecm*(B[0]+Ecm*(B[1]+Ecm*(B[2]+Ecm*B[3]))))
    return Sx/(Ecm*np.exp(BG/np.sqrt(Ecm)))*1e-31
ke2=e**2/(4*np.pi*eps0)
for Eb in [100,150,300,500]:
    Ecm=Eb*mT/(mD+mT); v=np.sqrt(2*Eb*keV/mD); s=sigDT(Ecm)
    for lnL in [20,10]:
        R=s*17.6*MeV*mT*v**2/(4*np.pi*ke2**2*lnL)
        print(f" D {Eb} keV on cold T: sigma={s*1e28:.2f} b, lnL={lnL}: R_ii={R:.1f}")
print("=== 5. Brillouin limit")
for B in [1,10,20,40]:
    nB=eps0*B**2/(2*mT); Om=e*B/mT
    r=np.sqrt(8*1e6*e/(mT*Om**2))  # 1 MV well
    nb=nT=nB/2  # beam+target share space charge
    Eb=150; Ecm=Eb*mT/(mD+mT); v=np.sqrt(2*Eb*keV/mD)
    P=nb*nT*sigDT(Ecm)*v*17.6*MeV
    print(f" B={B} T: nB(T)={nB:.2e}, r(1MV)={r*100:.2f} cm, P/V={P:.2e} W/m3 ({P/1e6:.1e} MW/m3), per length {P*np.pi*r**2:.2f} W/m; ARC-class ~ 5e6 W/m3 -> gap {5e6/P:.1e}")
# electrostatic (no B) column bounded by 1 MV
r=0.01; n_es=4*eps0*1e6/(e*r**2); print(f" electrostatic 1 MV, r=1 cm: n<= {n_es:.1e}; P/V ~ {(n_es/2)**2*sigDT(90)*np.sqrt(2*150*keV/mD)*17.6*MeV:.1e} W/m3")
print("=== 6. Penning stopping test (C3)")
nBD=eps0*1**2/(2*mD); print(f" nB(D,1T)={nBD:.2e}")
for E in [20,30,50]:
    v=np.sqrt(2*E*keV/mD); mtv2=mD*v**2
    for frac,L in [(1.0,1.0),(0.1,1.0)]:
        n=frac*nBD
        dEdx=4*np.pi*ke2**2*n*20/mtv2  # J/m
        print(f" E={E} keV n={n:.1e} L={L} m: dE per pass={dEdx*L/e:.2e} eV; ESA res 1e-4*E={1e-4*E*1e3:.1f} eV -> passes needed {1e-4*E*1e3/(dEdx*L/e):.1e}; slowing time {E*keV/(dEdx*v):.1e} s")
# residual gas: 1e-9 Torr D2/H2, electronic stopping ~ 5e-15 eV cm2/atom -> 5e-19 eV m2, 2 atoms/molecule
n0=1e-9*133.322/(1.380649e-23*300); Sg=5e-19*2
print(f" residual gas 1e-9 Torr: n0={n0:.1e} m^-3, gas stopping {Sg*n0:.1e} eV/m vs column {4*np.pi*ke2**2*nBD*20/(mD*2*30*keV/mD)/e:.1e} eV/m at 30 keV")
cx=1e-20; print(f" CX loss rate at 1e-9 Torr, 30 keV: {n0*cx*np.sqrt(2*30*keV/mD):.2f} /s")
