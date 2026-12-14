import numpy as np
mu0=4e-7*np.pi; e=1.602e-19
print("=== C2 SteadyMag IFE: engineering gain ===")
# Q_eng = P_gross/P_recirc ; P_gross = eta_th*(M*0.8+0.2)*G*E_L*f ; P_recirc = E_L f/eta_L + P_mag+P_tgt+P_bop
M=1.15; eta_th=0.45
for eta_L in [0.07,0.10,0.15,0.20]:
    Gb=1/(eta_L*(0.8*M+0.2)*eta_th)
    print(" eta_L=%.2f: G for Q_eng=1 (driver only) = %.1f ; Q_eng=4 -> G=%.0f"%(eta_L,Gb,4*Gb))
print()
def plant(E_L,f,G,eta_L,P_aux=15e6):
    Pf=E_L*G*f; Pth=(0.8*M+0.2)*Pf; Pg=eta_th*Pth; Pd=E_L*f/eta_L; Prec=Pd+P_aux
    return Pf,Pg,Prec,Pg/Prec,Pg-Prec
print(" E_L  f   G   eta_L -> Pfus  Pgross Precirc Q_eng Pnet (MW)")
for E_L,f,G,eta_L in [(1.0e6,10,30,0.15),(1.0e6,10,60,0.15),(1.5e6,10,60,0.10),(0.5e6,20,30,0.15),(0.5e6,20,60,0.20),(2.0e6,5,100,0.10)]:
    Pf,Pg,Pr,Q,Pn=plant(E_L,f,G,eta_L)
    print(" %.1fMJ %2d %3d %.2f -> %5.0f %6.0f %6.0f %5.2f %6.0f"%(E_L/1e6,f,G,eta_L,Pf/1e6,Pg/1e6,Pr/1e6,Q,Pn/1e6))
print()
print("=== Magnetisation: seed field from steady coil, compressed by convergence ===")
for B0 in [10,20,30]:
  for CR in [15,25]:
    for geo,p in [('sph',2),('cyl',2)]:
      pass
    Bh=B0*CR**2   # flux conservation, B ~ R^-2 (cylindrical along axis; spherical equator approx)
    Te=5000.0
    for rho_hs in [30.0,100.0]:   # g/cc hot-spot density
        ne=rho_hs/(2.5*1.66e-24)   # DT, electrons per cm^3
        lam=7.0
        chi=6.05e16*Te**1.5*Bh/(ne*lam)
        print(" B_seed=%2d T CR=%2d -> B_hs=%.1f kT ; hot spot %3.0f g/cc Te=5 keV: Hall chi_e=%.1f"%(B0,CR,Bh/1e3,rho_hs,chi))
print()
print("=== Field energy and REBCO for a steady bore solenoid around the chamber ===")
for B,Rb,L in [(10,1.5,5.0),(20,1.5,5.0),(20,2.0,6.0),(30,1.5,5.0)]:
    Eb=B**2/(2*mu0)*np.pi*Rb**2*L
    NI=B*L/mu0
    kAm=NI*2*np.pi*Rb/1e3
    hoop=B**2/(2*mu0)*Rb/600e6  # thickness of 600 MPa structure
    print(" B=%2d T bore R=%.1f m L=%.0f m: E=%.1f GJ, NI=%.0f MA-turn, conductor %.2e kA*m -> $%.0f M at $50/kA*m, $%.0f M at $15/kA*m; hoop-structure ~%.2f m @600MPa"%(B,Rb,L,Eb/1e9,NI/1e6,kAm,kAm*50/1e6,kAm*15/1e6,hoop))
print()
print("=== Magnetic intervention: beta=1 stopping radius of debris plasma ===")
for B in [5,10,20,30]:
  for Ed in [20e6,50e6]:
    Rb=(3*Ed/(4*np.pi*B**2/(2*mu0)))**(1/3)
    Vb=4/3*np.pi*Rb**3
    print(" B=%2d T, debris %2.0f MJ -> R_beta1=%.2f m (excluded %.2f m3)"%(B,Ed/1e6,Rb,Vb))
print()
print("=== Diode capital: Nd:glass-like storage (0.3 ms) vs Tm:YLF BAT (15 ms) ===")
for name,tau_store,E_L,f in [("Nd:glass-like, tau=0.3ms",0.3e-3,1.0e6,10),("Tm:YLF BAT, pump 10 ms",10e-3,1.0e6,10),("Tm:YLF BAT, CW pump (f>=67Hz equiv)",None,1.0e6,10)]:
    eta_pump_to_laser=0.3   # assumed optical-to-optical incl. extraction (new estimate)
    E_pump=E_L/eta_pump_to_laser
    if tau_store: Ppk=E_pump/tau_store
    else: Ppk=E_pump*f
    for usd in [0.1,0.01]:
        print(" %-38s pump energy %.1f MJ -> diode peak %.2f GW -> $%.0f M at $%.2f/W"%(name,E_pump/1e6,Ppk/1e9,Ppk*usd/1e6,usd))
