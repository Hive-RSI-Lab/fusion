import numpy as np
# --- Concept A: muCF escape-and-return ---
lam0=4.55e5; ws0=0.00857
MeV=1.602e-13
def N(lc,R): return 1/(lam0/lc+ws0*(1-R))
def Qeng(N,Emu_GeV,M=1.15,eth=0.45,eacc=0.4):
    return N*17.59e-3*M*eth/(Emu_GeV/eacc)
print("homog N",N(1.375e8,0.35))
for lc in [1.375e8,2e8,4e8]:
    Nmax=lc/lam0
    print(f"lc={lc:.2e}: zero-sticking ceiling N={Nmax:.0f}; Qeng 5GeV {Qeng(Nmax,5):.2f} 3GeV {Qeng(Nmax,3):.2f} 2GeV {Qeng(Nmax,2):.2f}")
for E in [5,3,2,1]:
    print("N for Qeng=1 at",E,"GeV:",round(1/Qeng(1,E)))
# Bethe stopping, simple, for ion z, velocity beta, in medium with n_e, I
me=0.511; re=2.818e-13
def S_bethe(Tkin_MeV,Mmass_MeV,z,ne,I_eV):
    g=1+Tkin_MeV/Mmass_MeV; b2=1-1/g**2
    L=np.log(2*me*1e6*b2*g**2/I_eV)-b2
    L=np.maximum(L,0.05)
    return 4*np.pi*re**2*me*z**2*ne/b2*L  # MeV/cm
def rng(T0,M,z,ne,I,Tmin=0.05):
    Ts=np.linspace(Tmin,T0,4000)
    return np.trapezoid(1/S_bethe(Ts,M,z,ne,I),Ts)
Ma=3727.4; Mmu=105.66
ne_DT=1.25*4.25e22   # 1.25 LHD, 1 electron per atom
print("alpha 3.5 MeV range in DT at 1.25 LHD: %.0f um"%(rng(3.5,Ma,2,ne_DT,19.2)*1e4))
print("alpha 3.5 MeV range in DT at 1.00 LHD: %.0f um"%(rng(3.5,Ma,2,4.25e22,19.2)*1e4))
# carbon foil, rho 2.0 g/cc, ne=6*2.0/12*6.022e23
ne_C=6*2.0/12*6.022e23
print("alpha 3.4 MeV range in C (2.0 g/cc): %.1f um, areal %.2f mg/cm2"%(rng(3.4,Ma,2,ne_C,78)*1e4, rng(3.4,Ma,2,ne_C,78)*2000))
# D-D proxy: (3He mu)+ ~0.80 MeV, charge 1 (stuck), mass 2809+106; in solid D2 1.2 LHD
ne_D2=1.2*4.25e22
r=rng(0.80,2915,1,ne_D2,19.2)
print("(3He mu)+ 0.8 MeV range in solid D2: %.1f um (Bethe, z=1; low-E part approximate)"%(r*1e4))
# muon stopping-weighted areal density: fuel film vs carbon stack per cell
# use stopping per g for few-MeV muon: ratio of n_e/rho * log term
Tmu=2.0
S_H=S_bethe(Tmu,Mmu,1,1.0/2.5*6.022e23*1.0,19.2)   # per (g/cm3) DT: Z/A=1/2.5
S_C=S_bethe(Tmu,Mmu,1,0.5*6.022e23,78)
print("muon (2 MeV) mass stopping ratio DT/C = %.2f"%(S_H/S_C))
rho_DT=1.25*4.25e22*2.5*1.6605e-24
print("rho solid DT ~ %.3f g/cc"%rho_DT)
stack_areal=rng(2.5,Ma,2,ne_C,78)*2.0  # g/cm2 slowing from 2.5 MeV exit
for T_um in [50,100,200]:
    film=rho_DT*T_um*1e-4
    for nstack in [1,2]:
        f=film*S_H/(film*S_H+nstack*stack_areal*S_C)
        print(f"T={T_um}um film {film*1e3:.2f} mg/cm2, stacks/cell={nstack} ({stack_areal*1e3:.2f} mg/cm2 each): fraction of muons stopping in fuel {f:.2f}")
# best-case MC N net of stopping loss
for T_um,Nbest in [(50,211.6),(100,177.7),(200,145.8)]:
    film=rho_DT*T_um*1e-4
    f=film*S_H/(film*S_H+stack_areal*S_C)
    print(f"T={T_um}: N_best(eta=1) {Nbest} x f_fuel {f:.2f} = {Nbest*f:.0f} per injected muon vs 112.6 thick target; Qeng(3GeV)={Qeng(Nbest*f,3):.2f}")
# muon return: energy loss per 0.1 um foil for 50 keV muon (same velocity as 444 keV proton)
for Tm in [0.03,0.05,0.085]:
    S=S_bethe(Tm,Mmu,1,ne_C,78)
    print(f"muon {Tm*1e3:.0f} keV: dE/dx in C {S/1e4*1e3:.0f} keV/um, loss per 0.1um foil {S/1e4*1e3*0.1:.1f} keV, Bethe range {rng(Tm,Mmu,1,ne_C,78,Tmin=0.002)*1e4:.2f} um")
# gyroradii
for Tm in [0.03,0.1]:
    p=np.sqrt(2*Mmu*Tm); print(f"muon {Tm*1e3:.0f} keV p={p:.2f} MeV/c rho(5T)={p/(0.3*5)*1e3/1000*1000:.2f} mm")
p=np.sqrt(2*(Ma+Mmu)*3.0); print(f"(alpha mu)+ 3 MeV p={p:.0f} MeV/c, rho at 5T = {p/(0.3*5)/100:.2f} m")
