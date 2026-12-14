# Simple electronic stopping model (new estimate): Bethe high-velocity, velocity-proportional low-velocity, harmonic blend.
import numpy as np
re2=(2.8179e-13)**2; mec2=0.511e6
MP=938.272e6; MMU=105.658e6; MA=3727.38e6
def beta(E,M): g=1+E/M; return np.sqrt(1-1/g**2)
def S_e(E,M,z,I,K):
    """stopping per electron, eV cm^2; E,M in eV"""
    b=beta(E,M); b2=b*b
    L=np.log(1+2*mec2*b2/I)
    Sh=4*np.pi*re2*mec2*z*z/b2*L
    Sl=K*(1.0 if z==1 else 1.8)*b  # velocity-proportional; He/H ratio ~1.8 at equal velocity (assumed)
    return 1/(1/Sl+1/Sh)
# calibrate K for hydrogen so proton peak ~2.5e-15 eV cm2/electron near 70-100 keV (PSTAR-like; approximate)
I_H=19.2; Ks=np.linspace(1e-14,1e-12,4000)
Eg=np.logspace(3,7,2000)
best=None
for K in Ks:
    s=S_e(Eg,MP,1,I_H,K); pk=s.max()
    if best is None or abs(pk-2.5e-15)<abs(best[1]-2.5e-15): best=(K,pk,Eg[s.argmax()])
K_H=best[0]
def range_um(E0,M,z,ne,I=I_H,K=K_H,Emin=1e3):
    E=np.logspace(np.log10(Emin),np.log10(E0),3000)
    S=S_e(E,M,z,I,K)*ne  # eV/cm
    return np.trapezoid(1/S,E)*1e4
if __name__=="__main__":
    print(f"K_H={K_H:.3e}, proton peak {best[1]:.2e} at {best[2]/1e3:.0f} keV")
    ne=4.25e22
    for E in [3.5e6,2e6,1e6,0.5e6]:
        print(f"alpha {E/1e6} MeV range in DT@LHD: {range_um(E,MA,2,ne):.1f} um")
    for Emu in [99e3,50e3,28e3,10e3]:
        print(f"muon {Emu/1e3:.0f} keV range in DT@LHD: {range_um(Emu,MMU,1,ne):.2f} um")
    # Au: n_e=79*5.9e22, I=790 eV; low-v K scaled same (crude)
    neAu=79*5.9e22
    for Emu in [99e3,50e3,28e3]:
        print(f"muon {Emu/1e3:.0f} keV range in Au: {range_um(Emu,MMU,1,neAu,I=790):.3f} um")
    for E in [3.5e6,1e6]:
        s=S_e(E,MA,2,790,K_H)*neAu/1e10
        print(f"alpha {E/1e6} MeV stopping in Au: {s:.3f} MeV/um")
    print("alpha 3.5 MeV range in Au:",round(range_um(3.5e6,MA,2,neAu,I=790),2),"um")
