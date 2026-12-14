import numpy as np
mu0=4e-7*np.pi; e=1.602e-19
def sv_dt(T):
    BG=34.3827; mrc2=1124656; C1,C2,C3,C4,C5,C6,C7=1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
print("=== Energy density of stores ===")
for B in [5,10,20,25]:
    print(" B=%2d T: B^2/2mu0 = %.0f MJ/m3"%(B,B**2/(2*mu0)/1e6))
# virial minimum structure mass
for sig,rho,name in [(700e6,8000,'steel 700 MPa'),(1500e6,8000,'Hastelloy substrate ~1.5 GPa (assumed)')]:
    print(" virial min structure mass %s: %.1f kg/MJ"%(name,rho/sig*1e6))
print()
print("=== Target: adiabatic 3-D compression of a CT, Lawson-at-dwell ===")
r0=0.5; 
for C in [8,10,12]:
  for v in [0.5e3,1.0e3,2.0e3]:
    rf=r0/C; T=10.0  # keV at peak
    T0=T/C**2; 
    tau=rf/v  # dwell ~ rf/v
    G_sci=10  # target Q_sci at peak = Efus/Eplasma
    svv=sv_dt(T); Ef=17.6e6*e
    # Q_sci = (n^2/4 sv Ef V tau)/(3 n T V) = n tau sv Ef /(12 T)
    n=G_sci*12*T*1e3*e/(tau*svv*Ef)
    V=4/3*np.pi*rf**3
    Ep=3*n*T*1e3*e*V; p=2*n*T*1e3*e
    EL=Ep/0.5   # liner KE needed with 50% compression efficiency (assumed)
    mass=2*EL/v**2
    print(" C=%2d v=%4.0f m/s: rf=%.1f cm dwell=%.0f us n=%.1e m^-3 p=%.0f kbar | n0=%.1e T0=%.0f eV | E_plasma=%.1f MJ E_liner=%.0f MJ (liner mass %.0f kg) E_fus=%.0f MJ G_liner=%.1f"%(C,v,rf*100,tau*1e6,n,p/1e8,n/C**3,T0*1e3,Ep/1e6,EL/1e6,mass,G_sci*Ep/1e6,G_sci*Ep/EL))
print()
print("=== Driver: SMES -> liner with recovery ===")
M=1.15; eta_th=0.45
def Qe(G,eta_d,eta_b,f_heat=1.0):
    # per unit liner KE. electrical drawn from SMES: 1/eta_d ; returned: eta_b*eta_d (rebound KE -> field -> SMES)
    Ein=1/eta_d-eta_b*eta_d
    heat=G*(0.8*M+0.2)+ (1-eta_b)*f_heat + (1/eta_d-1)*0.0   # liner dissipation appears as heat in Li
    Eg=eta_th*heat
    return Eg/Ein, Ein
print(" driver                          eta_d eta_b  E_in/E_KE  G for Q_eng=1  G for Q_eng=3")
for name,ed,eb in [("capacitor bank, no recovery",0.30,0.0),("capacitor bank, no recovery",0.50,0.0),("HTS SMES, no recovery",0.80,0.0),("HTS SMES + rebound recovery",0.80,0.4),("HTS SMES + rebound recovery",0.90,0.6),("pneumatic pistons (GF-like)",0.60,0.0)]:
    def solve(Qt):
        lo,hi=0.0,200.0
        for _ in range(80):
            g=0.5*(lo+hi)
            if Qe(g,ed,eb)[0]<Qt: lo=g
            else: hi=g
        return g
    print(" %-32s %.2f %.2f   %.2f        %5.2f          %5.2f"%(name,ed,eb,Qe(1,ed,eb)[1],solve(1),solve(3)))
print()
print("=== Switch/converter sizing ===")
for E,tau,V in [(100e6,1e-3,10e3),(100e6,2e-3,20e3),(30e6,1e-3,10e3)]:
    P=E/tau; I=P/V
    ndev=P/(4.5e3*3e3)   # 4.5 kV 3 kA press-pack, nominal
    print(" E=%.0f MJ in %.0f ms at %.0f kV: P=%.0f GW, I=%.1f MA, ~%.0f devices of 4.5kV/3kA (nominal, no pulse overrating)"%(E/1e6,tau*1e3,V/1e3,P/1e9,I/1e6,ndev))
print()
print("=== SMES volume for 100 MJ at 25 T vs capacitors ===")
E=100e6
print(" field volume at 25 T: %.2f m3"%(E/(25**2/(2*mu0))))
for d in [1e6,3e6]:
    print(" capacitor volume at %.0f MJ/m3 (assumed): %.0f m3"%(d/1e6,E/d))
print()
print("=== Plant: E_KE=60 MJ, G=5, 1 Hz ===")
for ed,eb in [(0.5,0.0),(0.8,0.4),(0.9,0.6)]:
    EKE=60e6; G=5; f=1.0
    q,Ein=Qe(G,ed,eb)
    Pin=Ein*EKE*f; Pg=q*Pin
    print(" eta_d=%.1f eta_b=%.1f: Pfus=%.0f MW, Pgross=%.0f MWe, P_driver=%.0f MWe, Q_eng(driver only)=%.2f, net=%.0f MWe (minus ~15 MWe BOP -> %.0f)"%(ed,eb,EKE*G*f/1e6,Pg/1e6,Pin/1e6,q,(Pg-Pin)/1e6,(Pg-Pin)/1e6-15))
print()
print("=== Garage bench: inductive store -> drive coil -> Al ring, energy round trip ===")
# LN2-cooled copper store: L=5 mH, I=300 A
L=5e-3; I=300; Es=0.5*L*I**2
print(" store L=%.0f mH at %.0f A: %.0f J"%(L*1e3,I,Es))
m_ring=0.02; 
for eff in [0.1,0.3]:
    v=np.sqrt(2*eff*Es/m_ring); print(" ring 20 g at %.0f%% coupling: v=%.1f m/s, rise height %.2f m"%(eff*100,v,v**2/(2*9.81)))
