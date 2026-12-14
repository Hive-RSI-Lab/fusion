import numpy as np
k=1.380649e-23
print("Jet-liner MagLIF fill: gas pressure vs liquid-sheet Laplace pressure")
for gas,m in [('D2',4.028*1.6605e-27),('DT',5.03*1.6605e-27)]:
    for rho in (0.7,1.0,3.0):   # kg/m^3 = mg/cc
        print(f"  {gas} {rho} mg/cc at 300 K: {rho/m*k*300/1e5:.2f} bar")
sig=0.55; R=2.5e-3   # tin surface tension (assumed), liner radius (assumed)
print(f"  annular sheet, two surfaces: 4 sigma/R = {4*sig/R:.0f} Pa -> ratio {2.06e5/(4*sig/R):.0f}x")
print("Isochoric neutron heating of a liquid blanket -> elastic work fraction = Gamma^2 rho e / (2K)")
for G,rho,K,e in [(2.0,9500,3.5e10,2.4e4),(2.0,9500,3.5e10,2.4e5),(1.2,500,1e10,1e5)]:
    print(f"  Gamma={G} rho={rho} K={K:.1e} e={e:.1e} J/kg: fraction {G**2*rho*e/(2*K):.4f}")
print("kHz D-D micro-pinch: 100 kA, 1.5e3 n/shot, ~1 kJ/shot")
E=1.5e3*(3.65e6*1.602e-19)*2/1.0  # rough: 2 DD reactions per neutron, ~3.65 MeV avg
print(f"  fusion energy/shot ~{E:.1e} J -> Q ~ {E/1e3:.1e}")
