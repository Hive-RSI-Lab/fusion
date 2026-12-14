import numpy as np
mu0=4e-7*np.pi; e=1.602e-19
def Q(G,eL,EL=1e6,f=10,eth=0.45,M=1.15,Paux=15e6):
    P=EL*f; return eth*(0.8*M+0.2)*G*P/(P/eL+Paux)
print("reproduce: G30 eL0.15 ->",round(Q(30,0.15),2))
# eta_L build-up for 2um Tm:YLF with optional harmonic conversion
for diode in [0.5,0.6]:
  for o2o in [0.3,0.4]:
    for conv,lab in [(1.0,'2um direct'),(0.6,'2w (1um)'),(0.45,'4w (0.5um)')]:
        eL=diode*o2o*0.9*conv
        print(f"diode {diode} o-o {o2o} {lab}: eta_L={eL:.3f}  G for Q_eng=1: {1/Q(1,eL):.0f}")
# critical density & coupling
for lam in [0.351,0.5,1.0,2.0]:
    nc=1.1e27/lam**2
    print(f"lambda={lam} um: n_c={nc:.2e} m^-3, Ilam^2 relative to 351nm: {(lam/0.351)**2:.1f}x, ablation pressure ~ (I/lam)^(2/3) rel: {(0.351/lam)**(2/3):.2f}")
# hot-spot field: flux-compression claim vs measured
B0=20; CR=25
print(f"claimed B_hs={B0*CR**2/1e3:.1f} kT; measured NIF 26 T seed -> 7.1 kT (Spiers 2025) i.e. amplification {7100/26:.0f}x; at 20 T expect ~{20*7100/26/1e3:.1f} kT")
# alpha Larmor radius at hot-spot field
ma=6.64e-27; Ea=3.5e6*e; p=np.sqrt(2*ma*Ea)
for B in [5e3,7e3,12.5e3]:
    print(f"  B={B/1e3:.1f} kT: alpha Larmor radius {p/(2*e*B)*1e6:.0f} um (hot-spot radius ~30-50 um)")
# chi_e scales linearly with B: chi at 5.5 kT vs claimed 12.5 kT
print(f"chi_e reduction factor {5.5/12.5:.2f} -> chi_e(30 g/cc) {5.3*5.5/12.5:.1f}, (100 g/cc) {1.6*5.5/12.5:.2f}")
# corona magnetisation: Te=3 keV, ne=1e27 (n_c at 2um=2.75e26) chi_e = omega_ce tau_e
def chi(B,Te_eV,ne,lnL=8):
    tau=3.44e5*Te_eV**1.5/(ne*1e-6*lnL)  # s (NRL)
    return 1.76e11*B*tau
for ne in [2.75e26,1e27,1e28]:
    print(f"  corona chi_e at 20 T, Te=3 keV, ne={ne:.1e}: {chi(20,3000,ne):.1f}")
# chamber/wall load: fusion 300-600 MW, neutrons 80%
for Pf in [300e6,600e6]:
    for wl in [4e6,10e6]:
        r=np.sqrt(0.8*Pf/(4*np.pi*wl))
        rb=r+1.0  # blanket+shield 1.0 m inside bore (proposer: 1 m FLiBe+WC)
        L=2.5*rb*2/1.5  # keep proposer aspect L/rbore=5/1.5
        E=20**2/(2*mu0)*np.pi*rb**2*L
        NI=20*L/mu0; kAm=NI*2*np.pi*rb/1e3
        print(f"Pfus {Pf/1e6:.0f} MW, wall {wl/1e6:.0f} MW/m2: chamber r={r:.2f} m, bore r={rb:.2f}, L={L:.1f} m, E={E/1e9:.0f} GJ, conductor {kAm:.2e} kA m = {kAm*50/1e6:.0f} M USD@50, {kAm*15/1e6:.0f}@15; virial steel >= {7900*E/0.6e9/1e3:.0f} t")
# proposer magnet: bore 1.5 m, 1 m shield/blanket -> chamber r=0.5
for Pf in [300e6]:
    print(f"proposer bore 1.5 m with 1 m blanket+shield: chamber 0.5 m -> wall load {0.8*Pf/(4*np.pi*0.25)/1e6:.0f} MW/m2")
# debris through ends: ~ 25% of yield as ions/x-rays; ions guided to two end dumps along flux
Pdeb=0.25*300e6
for Aend in [0.3,3,30]:
    print(f"  end dumps total area {Aend} m2: {Pdeb/Aend/1e6:.0f} MW/m2 (time-avg)")
# per shot energy on end dumps
print("per shot debris energy at G30, 1 MJ:",0.25*30,"MJ")
# Q_eng with realistic eta_L and gains
for G in [10,30,60]:
    for eL in [0.05,0.08,0.10,0.15]:
        print(f"G={G} eta_L={eL}: Q_eng={Q(G,eL):.2f}")
