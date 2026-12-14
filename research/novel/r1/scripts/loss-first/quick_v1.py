import numpy as np
# Bosch-Hale reactivity (m^3/s); T in keV
def bh(T,BG,mrc2,C):
    C1,C2,C3,C4,C5,C6,C7=C
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
DHe3=lambda T: bh(T,68.7508,1124572,(5.51036e-10,6.41918e-3,-2.02896e-3,-1.91080e-5,1.35776e-4,0,0))
# bremsstrahlung W/m^3: 5.35e-37 Zeff ne^2 sqrt(Te keV)  (NRL, relativistic corr ~ (1+1.78 (Te/511)^1.34)
def brems(ne,Zeff,Te): return 5.35e-37*Zeff*ne**2*np.sqrt(Te)*(1+1.78*(Te/511)**1.34)
# D-He3 50:50, ne=1e20 -> nD=nHe=ne/3
ne=1e20; nD=nHe=ne/3; Zeff=(nD+4*nHe)/ne
for Ti in [50,70,100]:
  Pf=nD*nHe*DHe3(Ti)*18.35e6*1.602e-19
  for r in [1.0,0.5,0.3]:
    Pb=brems(ne,Zeff,r*Ti)
    print(f"DHe3 Ti={Ti} Te/Ti={r}: Pfus={Pf/1e6:.2f} MW/m3 Pbrems={Pb/1e6:.2f} MW/m3 ratio={Pb/Pf:.2f}")
# Fetterman-Fisch 2010 ledger (measured=simulation): per fusion 1.38 MeV to potential, 1.0 MeV cost -> 0.38 MeV net
Pfus=9e6; Rf=Pfus/(17.6e6*1.602e-19)
print("fusion rate",Rf, "net alpha->potential W", Rf*0.38e6*1.602e-19, "loss W 110e3")
