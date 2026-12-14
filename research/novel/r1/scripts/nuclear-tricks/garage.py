# Garage D-D beam-target screening spectrometer: rates, screening enhancement, lock-in statistics, energy balance.
# Bosch-Hale D(d,p)T S-factor parametrization (well-known fit; numbers are from that fit, treat as extrapolated below 5 keV).
import numpy as np
BG=31.3970  # sqrt(keV)
def S_ddp(E): return 5.5576e4+2.1054e2*E-3.2638e-2*E**2+1.4987e-6*E**3+1.8181e-10*E**4  # keV*mb, E = CM keV
def sigma(E,Ue=0.0):  # barn; E CM keV; screening Ue in keV
    s=S_ddp(E)*1e-3/(E*np.exp(BG/np.sqrt(E)))
    return s*np.exp(0.5*BG/np.sqrt(E)*Ue/E)   # f = exp(pi*eta*Ue/E), 2*pi*eta = BG/sqrt(E)
# stopping of D in ZrD2: crude electronic stopping S = k*sqrt(E_lab) (new estimate, ~1.5e-15 eV cm2/atom at 10 keV)
def eps(Elab): return 1.5e-15*np.sqrt(Elab/10.0)   # eV cm^2 per target atom (Zr+2D counted as 3 atoms)
fD=2/3
def thick_yield(Elab,Ue):
    E=np.linspace(0.5,Elab,3000)
    integrand=fD*sigma(E/2,Ue)*1e-24/(eps(E)*1e-3*1)/1.0  # per keV -> eps in keV cm2
    return np.trapezoid(integrand,E)   # reactions (p branch) per incident deuteron
print("E_lab keV | Y(Ue=0) | Y(Ue=0.3keV) | enh | p/s at 50 uA | det p/s (Omega/4pi=2.2e-3)")
I=50e-6/1.602e-19
for El in [5,8,10,15,20,30]:
    y0=thick_yield(El,0); y1=thick_yield(El,0.3)
    print(f"{El:5.0f} | {y0:.2e} | {y1:.2e} | {y1/y0:5.2f} | {y1*I:.2e} | {y1*I*2.2e-3:.2e}")
# thin-layer differential enhancement sensitivity: d ln sigma / d Ue at E_cm
for E in [2.5,4,5,7.5,10]:
    print(f"E_cm={E} keV: f(Ue=0.3)={np.exp(0.5*BG/np.sqrt(E)*0.3/E):.3f}; dlnY/dUe ~ {0.5*BG/np.sqrt(E)/E:.3f} per keV -> 10 eV change gives {100*(np.exp(0.5*BG/np.sqrt(E)*0.01/E)-1):.2f}%")
# lock-in: counts needed for 5 sigma on fractional modulation eps
for e in [0.15,0.03,0.01,0.003]:
    Nc=2*(5/e)**2
    print(f"modulation {e*100:.1f}%: need {Nc:.1e} counts")
# energy balance at 10 keV lab, 50 uA
y=thick_yield(10,0.3); Pin=50e-6*10e3; Pout=2*y*I*(3.65e6+3.27e6)/2*1.602e-19   # both branches ~equal
print(f"10 keV beam: P_in={Pin:.2f} W, P_fus={Pout:.2e} W, gain={Pout/Pin:.1e}")
y=thick_yield(30,0.3); Pin=50e-6*30e3; Pout=2*y*I*(3.65e6+3.27e6)/2*1.602e-19
print(f"30 keV beam: P_in={Pin:.2f} W, P_fus={Pout:.2e} W, gain={Pout/Pin:.1e}")
# polarization with recycled-fuel dilution
for P0 in [0.6,0.8]:
    for fr in [0,0.3,0.5,0.7]:
        P=P0*(1-fr); print(f"P0={P0} recycle={fr}: sigma gain={1+0.5*P*P:.3f}", end="; ")
    print()
