import numpy as np
eps0=8.854e-12
print("== C3: metasurface ratchet wall, synchrotron passive CD ==")
def R_HR(f,sigma): return 1-2*np.sqrt(2*eps0*2*np.pi*f/sigma)
for name,s in [("Cu 300K",5.8e7),("W 300K",1.8e7),("W ~800K",4.0e6)]:
    print(f" Hagen-Rubens R at 1 THz, {name}: {R_HR(1e12,s):.4f}; at 3 THz {R_HR(3e12,s):.4f}")
def Psyn(n20,T,B,Rw,a,R0,kap):   # MW, formula (30) of arXiv 2201.12818 (Albajar/Kukushkin-type)
    aeff=a*np.sqrt(kap); V=2*np.pi*R0*np.pi*aeff**2
    return 4.14e-7*n20**0.5*T**2.5*B**1.5*(1-Rw)**0.5*aeff**-0.5*(1+2.5*T/511)*V
# compact high-field advanced-fuel tokamak (new design point)
R0,a,kap,B,n20=4.0,1.3,1.8,10.0,1.5
for T in [15,40,60]:
    for Rw in [0.9,0.98,0.99,0.995]:
        Pn=Psyn(n20,T,B,Rw,a,R0,kap); Pinc=Pn/(1-Rw)
        for A in [0.05,0.1]:
            gam=0.3 if T<30 else 0.45   # e20 A/W/m2 (ECCD-like; higher at high Te - new estimate)
            I=gam/(n20*R0)*A*Pinc*Rw*1e6
            if A==0.05: s=f" T={T} Rw={Rw}: P_net={Pn:6.1f} MW, wall-incident={Pinc:7.0f} MW,"
            s+=f" A={A}: I={I/1e6:5.1f} MA"
        print(s)
# loss sensitivity: metasurface adds loss; required R for I = 5 MA at T=60, A=0.1
print("\n== Kills ==")
# (a) Kapitza / Paul-trap vertical stabilisation, ARC-like
Ip=7.8e6; R=3.3; n_idx=1.5; Bv=0.8   # decay index and vertical field (new estimates)
K=2*np.pi*R*Ip*n_idx*Bv/R  # N/m: dF/dz ~ 2piR Ip dBr/dz , dBr/dz ~ n Bv/R
m=6e-5
gam=np.sqrt(K/m)
print(f" vertical stiffness K~{K:.2e} N/m, plasma mass {m} kg, ideal no-wall growth ~ {gam:.2e} /s")
Kosc=7*K; dBdz=Kosc/(2*np.pi*R*Ip)
print(f" Kapitza needs oscillating stiffness ~7K: field gradient {dBdz:.2f} T/m at f >> {gam/2/np.pi:.1e} Hz")
f=3e6; Vol=2*np.pi*R*1.0  # m^3 per m^2 cross section ~ torus with 1 m^2 region
Bosc=dBdz*1.0
U=Bosc**2/(2*4e-7*np.pi)*Vol
print(f" stored field energy ~ {U:.2e} J, reactive power ~ 2 pi f U = {2*np.pi*f*U:.1e} VAR")
# (b) stochastic cooling: rate ~ W/N
W=1e12; N=1e22
print(f" stochastic cooling rate ~ W/(2N) = {W/2/N:.1e} /s for N={N:.0e}, W={W:.0e} Hz")
