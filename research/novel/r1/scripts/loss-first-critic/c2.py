import numpy as np
from common import *
# Fetterman & Fisch PoP 17 042112 (2010) example point
B=2.0; chi=0.046; r1,r0=0.8,1.0; L=40.; n=1.5e19; Ti,Te=40.,12.; Rm=5.
OmD=e*B/(2.014*amu); w=chi*OmD
V=np.pi*(r0**2-r1**2)*L
Er=88e5  # V/m quoted
print(f"Omega_D={OmD:.3e}, omega={w:.3e} rad/s, v_rot(r0)={w*r0:.3e} m/s, E=vB={w*r0*B/1e5:.1f} kV/cm (paper 88)")
Vpot=w*B*(r0**2-r1**2)/2
print(f"cross-plasma voltage ~ {Vpot/1e6:.2f} MV (new)")
WED=0.5*2.014*amu*(w*r0)**2/keV; print("W_ED(r0) keV =",round(WED,1),"(paper 200)")
nD=nT=n/2
Pf_dens=nD*nT*sv('DT',Ti)*17.6*MeV
print(f"V={V:.1f} m3, P_fus(flat)={Pf_dens*V/1e6:.2f} MW (paper 9 MW)")
Pf=9e6; rate=Pf/(17.6*MeV)
print(f"fusion rate {rate:.3e}/s; net potential surplus per fusion (1.38-1.0) MeV -> {rate*0.38*MeV/1e3:.0f} kW (paper says 150 kW)")
# tau_ii NRL
tii=2.09e7*(Ti*1e3)**1.5*np.sqrt(2.014)/(n*1e-6*20)
print(f"tau_ii(NRL)={tii:.2f}s (paper 1 s)")
x_paper=WED*(1-1/Rm)/Ti; x_amb=WED*(1-1/Rm)/(Ti+Te)
print(f"exponent paper {x_paper:.2f} -> {np.exp(x_paper):.0f}; ambipolar-corrected {x_amb:.2f} -> {np.exp(x_amb):.0f}; loss x{np.exp(x_paper-x_amb):.2f}")
print(f"axial loss 110 kW -> {110*np.exp(x_paper-x_amb):.0f} kW")
nu=nu_eq_e(nD,1,2.014,Te,Ti,18)+nu_eq_e(nT,1,3.016,Te,Ti,18)
Pie=1.5*n*(Ti-Te)*keV*nu*V
print(f"nu_eq={nu:.3f}/s  P_ie={Pie/1e6:.2f} MW (vs 110 kW ledger)")
Pbr=brems(n,Te,1.0)*V; print(f"P_brems={Pbr/1e3:.0f} kW")
# alpha slowing: critical energy
Ec=14.8*Te*(4.0)*( (0.5/2.014+0.5/3.016)*(1) )**(2/3)
print(f"alpha E_crit ~ {Ec:.0f} keV; fraction of 3.5 MeV to electrons for unchanneled alphas ~0.8 => {0.42*0.8*rate*3.5*MeV/1e6:.2f} MW to electrons (new, if 42% stay)")
I=rate*0.38*MeV/Vpot; print(f"generator current at net 0.38 MeV/fusion: {I*1e3:.0f} mA")
for Qp in [30,12.8]:
    print(f"Q_plasma={Qp}: alpha potential surplus/P_fus = {0.38/17.6*100:.1f}% ; ideal 3.5 MeV -> {(3.5+0.4-1.0)/17.6*100:.1f}%")
# Q_eng ceiling: thermal 0.4 on P_fus(+neutron multiplication 1.1), drive at Q_p=30 via electrodes eta=0.9, magnets/aux 5% of gross
for Qp,eta_th in [(30,0.4),(30,0.45),(100,0.45)]:
    Pf=1.0; Pin=Pf/Qp; gross=eta_th*(0.8*1.1+0.2)*Pf+eta_th*Pin
    recirc=Pin/0.9+0.05*gross
    print(f"Q_p={Qp} eta_th={eta_th}: Q_eng={gross/recirc:.1f}; with alpha-generator +2.2% P_f: {(gross+0.022)/recirc:.1f}")
