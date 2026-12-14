# External stripper foil: stripping probability vs transmission of the freed muon. Model numbers are new estimates.
import numpy as np, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import lattice_mc as m
from stopping import range_um, MMU
nC=1.13e23; neC=6*nC
for S_au in [79,700]:
    print(f"Au mfp @3.5MeV S={S_au}: {1/(m.nAu*S_au*m.A*m.shape(3.5e6))*1e4:.2f} um")
for Ea in [1.0e6,2.0e6,3.0e6]:
    Emu=0.02836*Ea
    rC=range_um(Emu,MMU,1,neC,I=78)
    mfp=1/(nC*21*m.A*m.shape(Ea))*1e4
    best=(0,0)
    for t in np.linspace(0.005,1.0,400):
        # strip at depth d ~ exp(mfp); muon must cross (t-d)*1.5 < rC
        d=np.linspace(0,t,400); pd=np.exp(-d/mfp)/mfp
        ok=((t-d)*1.5<rC)
        P=np.trapezoid(pd*ok,d)
        if P>best[0]: best=(P,t)
    print(f"E_alpha={Ea/1e6:.1f} MeV: E_mu={Emu/1e3:.0f} keV, mu range C={rC:.2f} um, strip mfp C(S=21)={mfp:.2f} um, best P_strip&exit={best[0]:.2f} at t={best[1]:.2f} um")
# magnetic return: muon gyroradius
for Emu in [28e3,57e3,85e3]:
    p=np.sqrt(2*105.658*Emu/1e6)  # MeV/c
    for B in [1,5,10]:
        print(f"E_mu={Emu/1e3:.0f} keV B={B} T: r_gyro={p/(299.79*B)*1e3:.2f} mm", end="; ")
    print()
pA=np.sqrt(2*3.82e3*3.0); print(f"(alpha-mu)+ 3 MeV, B=5 T: r_gyro={pA/(299.79*5)*100:.1f} cm")
