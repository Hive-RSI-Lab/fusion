import numpy as np
eta_th,M,eta_ch=0.45,1.1,0.9
pe=0.06/3.6e6  # $/J electric
def gain_needed(eta_d,Qeng): return Qeng/(eta_d*eta_th*M)
print("G needed Qeng=1 / 4:")
for ed in (0.07,0.1,0.15,0.25): print(f" eta_d={ed}: {gain_needed(ed,1):.0f} / {gain_needed(ed,4):.0f}")
print("target cost cap (10% of electric value) vs yield:")
for Y in (1e7,5e7,1e8,4e8,1e9,3e9):
    print(f" Y={Y/1e6:.0f} MJ: f for 1 GW fusion={1e9/Y:.2f} Hz, cap=${0.1*Y*eta_th*M*pe:.3f}")
# Concept1 LiquidLine: jet field/heating
I=6e7; mu0=4e-7*np.pi; rho_e=1.4e-6; rho=9400; cp=190
for r in (0.05,0.1,0.3,0.5,1.0):
    B=mu0*I/(2*np.pi*r); P=B**2/(2*mu0)
    d=np.sqrt(2*rho_e*1e-7/mu0); j=I/(2*np.pi*r)/d
    dT=rho_e*j**2*1e-7/rho/cp
    print(f" r={r} m B={B:.0f} T P={P/1e6:.0f} MPa skin={d*1e3:.2f} mm dT~{dT:.0f} K")
# Pacific 65 MA Al: Y=816MJ, Qf~7 (stored)
for Qf in (4.75,7,10):
    print(f" Qf={Qf}: Qeng={Qf*M*eta_th*eta_ch:.2f}")
# RTL consumable cost/shot
print(" Z-IFE steel RTL 1kg @$3/kg + reprocess; LiquidLine cartridge 0.05 kg")
# Concept2 MagFuse: per-length economics at 60 MA
CR=20; W=1e-7*I**2*np.log(CR)*100 # J/cm... per m -> per cm /100
W=1e-7*I**2*np.log(CR)/100
k=2*2.17e11*1.5/1e3  # J/g at rho=1 with alpha=2: E/m=1.5*alpha*P/rho, P=2.17e11 rho^(5/3) Pa(rho g/cc)->
def eint(rho): return 1.5*2*2.17e11*rho**(5/3)/(rho*1e3)  # J/kg
for rhoR in (0.5,1.0,1.5):
  for rho in (50,100,200):
    m=np.pi*rhoR**2/rho  # g/cm
    E=m*1e-3*eint(rho); phi=rhoR/(rhoR+4.0)
    Y=m*1e3*3.4e8*phi
    print(f" rhor={rhoR} rho={rho}: m={m*1e3:.1f} mg/cm Efuel={E/1e3:.0f} kJ/cm Y={Y/1e6:.0f} MJ/cm drive={W/1e6:.1f} MJ/cm G_local={Y/W:.0f} hydro_eff={E/W*100:.1f}%")
# spark: MagLIF ignition ~ 8 MJ to target at 60 MA for ~0.6 cm (Pacific) -> spark overhead
for L in (1,2,4,8):
    Y=L*700e6; E=8e6+L*W
    print(f" L={L} cm column: Y={Y/1e9:.1f} GJ E_target={E/1e6:.0f} MJ G={Y/E:.0f}")
# Concept3: UV fast ignition critical density
for lam in (1.053,0.351,0.248,0.193):
    nc=1.1e21/lam**2; print(f" lam={lam}um nc={nc:.1e} rho_c(DT)={nc*2.5*1.66e-24:.3f} g/cc; Th(1e20)={0.511*(np.sqrt(1+1e20*lam**2/1.37e18)-1):.2f} MeV")
# FI gain: Atzeni Eig=140*(rho/100)^-1.85 kJ deposited
rho=300; Eig=140*(rho/100)**-1.85; print(f" Eig(300g/cc)={Eig:.0f} kJ deposited")
mf=0.5; Ecomp=mf*21.7e3*1e-3 # kJ? 21.7 kJ/mg
Ecomp=mf*21.7; Ylas=Ecomp/0.05; R=(3*mf*1e-3/(4*np.pi*rho))**(1/3); rR=rho*R; phi=rR/(rR+6)
Yf=mf*340*phi
for eff_ig in (0.1,0.2,0.3):
    Ed=Ylas+Eig/eff_ig
    print(f" FI: m={mf}mg rhoR={rR:.2f} Y={Yf:.0f} MJ Ecomp_laser={Ylas:.0f} kJ ign_laser={Eig/eff_ig:.0f} kJ G={Yf*1e3/Ed:.0f} Qeng(eta_d=0.1)={0.1*Yf*1e3/Ed*eta_th*M:.1f}")
